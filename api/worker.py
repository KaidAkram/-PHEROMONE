from __future__ import annotations

import asyncio
import multiprocessing as mp
import os
import threading
import time
from concurrent.futures import Future, ProcessPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from solver.runner import solve_instance
from solver.schemas import Instance, RunConfig, TraceEvent

MAX_CUSTOMERS = 250
MAX_ANTS = 100
MAX_ITERATIONS = 500
MAX_WALL_CLOCK_SEC = 60.0
MAX_BUFFERED_EVENTS = 25_000
MAX_WORKERS = 2
MAX_QUEUE_DEPTH = 32

_TERMINAL_EVENT_TYPES = {
    "run_finished",
    "run_failed",
    "cancelled",
}

_SUMMARY_EVENT_TYPES = {
    "run_started",
    "iteration_finished",
    "pheromone_snapshot",
    "best_updated",
    *_TERMINAL_EVENT_TYPES,
}


class _DeadlineOrCancelFlag:
    """Thread-safe flag combining external cancellation Event (throttled IPC poll) and worker wall-clock limit."""

    def __init__(self, cancel_event: Any, deadline_monotonic: float) -> None:
        self._cancel_event = cancel_event
        self._deadline = deadline_monotonic
        self.timed_out = False
        self._cached_cancelled = False
        self._next_poll = 0.0

    def is_set(self) -> bool:
        if self._cached_cancelled:
            return True
        now = time.monotonic()
        if now >= self._deadline:
            self.timed_out = True
            self._cached_cancelled = True
            return True
        if self._cancel_event is not None and now >= self._next_poll:
            self._next_poll = now + 0.025
            if self._cancel_event.is_set():
                self._cached_cancelled = True
                return True
        return False


def _worker_solve_task(
    run_id: str,
    instance_dict: dict[str, Any],
    config_dict: dict[str, Any],
    event_queue: Any,
    cancel_event: Any,
    max_wall_clock_sec: float,
    max_buffered_events: int,
) -> dict[str, Any]:
    """Top-level picklable worker entry point executed inside ProcessPoolExecutor."""
    sent_count = 0
    detail_downsampled = False
    wall_limit = min(
        float(max_wall_clock_sec),
        float(config_dict.get("time_budget_sec") or max_wall_clock_sec),
    )
    # Give solver's own time_budget_sec its exact configured value while enforcing hard worker cap
    deadline = time.monotonic() + float(max_wall_clock_sec)
    flag = _DeadlineOrCancelFlag(cancel_event, deadline)

    if config_dict.get("telemetry_mode") == "benchmark":
        detail_downsampled = True

    def trace_sink(ev: TraceEvent) -> None:
        nonlocal sent_count, detail_downsampled
        is_essential = ev.event_type in _SUMMARY_EVENT_TYPES
        # Keep headroom below max_buffered_events so summary/terminal events are never dropped
        soft_granular_cap = max(100, max_buffered_events - 500)
        if not is_essential and sent_count >= soft_granular_cap:
            detail_downsampled = True
            return
        if sent_count >= max_buffered_events:
            detail_downsampled = True
            if ev.event_type not in ("run_finished", "run_failed", "cancelled"):
                return
        ev_dict = ev.model_dump()
        if ev.event_type == "run_started":
            ev_dict.setdefault("payload", {})
        event_queue.put({"type": "event", "event": ev_dict})
        sent_count += 1

    try:
        instance = Instance.model_validate(instance_dict)
        config = RunConfig.model_validate(config_dict)
        result, _ = solve_instance(
            instance,
            config,
            run_id=run_id,
            trace_sink=trace_sink,
            cancel_flag=flag,
        )
        res_dict = result.model_dump()
        if flag.timed_out and res_dict.get("status") == "cancelled":
            res_dict["error_message"] = (
                f"Run stopped after reaching worker wall-clock cap ({wall_limit:.1f}s)"
            )
        return {
            "result": res_dict,
            "detail_downsampled": detail_downsampled,
            "timed_out": flag.timed_out,
        }
    except Exception as exc:
        return {
            "error": f"{type(exc).__name__}: {exc}",
            "detail_downsampled": detail_downsampled,
            "timed_out": flag.timed_out,
        }
    finally:
        event_queue.put({"type": "sentinel"})


@dataclass
class ActiveRunState:
    run_id: str
    instance_dict: dict[str, Any]
    config_dict: dict[str, Any]
    cancel_event: Any
    event_queue: Any
    status: str = "queued"
    detail_downsampled: bool = False
    events: list[dict[str, Any]] = field(default_factory=list)
    result_dict: dict[str, Any] | None = None
    done: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)
    subscribers: list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any] | None]]] = (
        field(default_factory=list)
    )
    future: Future[Any] | None = None
    watcher: threading.Thread | None = None


class WorkerPoolManager:
    """Manages bounded ProcessPoolExecutor workers, IPC queues, cancellation, and SSE fan-out."""

    def __init__(
        self,
        storage: Any,
        *,
        max_workers: int = MAX_WORKERS,
        max_queue_depth: int = MAX_QUEUE_DEPTH,
        max_wall_clock_sec: float = MAX_WALL_CLOCK_SEC,
        max_buffered_events: int = MAX_BUFFERED_EVENTS,
    ) -> None:
        self.storage = storage
        self.max_workers = max_workers
        self.max_queue_depth = max_queue_depth
        self.max_wall_clock_sec = max_wall_clock_sec
        self.max_buffered_events = max_buffered_events

        self._init_lock = threading.Lock()
        self._mp_manager: Any = None
        self._executor: ProcessPoolExecutor | None = None
        self._runs: dict[str, ActiveRunState] = {}
        self._runs_lock = threading.Lock()
        self._started_at = time.monotonic()
        self._shutting_down = False

    def ensure_started(self) -> None:
        with self._init_lock:
            if self._executor is None and not self._shutting_down:
                ctx = mp.get_context("spawn")
                self._mp_manager = ctx.Manager()
                self._executor = ProcessPoolExecutor(
                    max_workers=self.max_workers,
                    mp_context=ctx,
                )

    def shutdown(self) -> None:
        self._shutting_down = True
        with self._runs_lock:
            watchers: list[threading.Thread] = []
            for state in self._runs.values():
                if not state.done:
                    try:
                        state.cancel_event.set()
                    except Exception:
                        pass
                if state.watcher is not None and state.watcher.is_alive():
                    watchers.append(state.watcher)
        with self._init_lock:
            if self._executor is not None:
                self._executor.shutdown(wait=True, cancel_futures=True)
                self._executor = None
            for t in watchers:
                t.join(timeout=3.0)
            if self._mp_manager is not None:
                try:
                    self._mp_manager.shutdown()
                except Exception:
                    pass
                self._mp_manager = None

    @property
    def uptime_sec(self) -> float:
        return max(0.0, time.monotonic() - self._started_at)

    def stats(self) -> dict[str, int]:
        with self._runs_lock:
            queued = sum(1 for r in self._runs.values() if not r.done and r.status == "queued")
            running = sum(1 for r in self._runs.values() if not r.done and r.status == "running")
        return {
            "queue_depth": queued,
            "active_workers": running,
            "max_workers": self.max_workers,
        }

    def submit_run(
        self,
        *,
        run_id: str,
        instance: Instance,
        config: RunConfig,
    ) -> ActiveRunState:
        self.ensure_started()
        assert self._executor is not None and self._mp_manager is not None

        with self._runs_lock:
            pending = sum(1 for r in self._runs.values() if not r.done)
            if pending >= self.max_queue_depth:
                raise RuntimeError(
                    f"Worker queue saturated ({pending} active/queued runs >= {self.max_queue_depth})"
                )

        inst_dict = instance.model_dump()
        cfg_dict = config.model_dump()
        cancel_ev = self._mp_manager.Event()
        ev_queue = self._mp_manager.Queue()

        state = ActiveRunState(
            run_id=run_id,
            instance_dict=inst_dict,
            config_dict=cfg_dict,
            cancel_event=cancel_ev,
            event_queue=ev_queue,
            status="queued",
            detail_downsampled=(config.telemetry_mode == "benchmark"),
        )
        self.storage.create_run(
            run_id=run_id,
            instance_id=instance.id,
            algorithm=config.algorithm,
            config=cfg_dict,
            status="queued",
        )

        with self._runs_lock:
            self._runs[run_id] = state

        fut = self._executor.submit(
            _worker_solve_task,
            run_id,
            inst_dict,
            cfg_dict,
            ev_queue,
            cancel_ev,
            self.max_wall_clock_sec,
            self.max_buffered_events,
        )
        state.future = fut

        watcher = threading.Thread(
            target=self._watch_run,
            args=(state,),
            name=f"pheromone-watch-{run_id[:8]}",
            daemon=True,
        )
        state.watcher = watcher
        watcher.start()
        return state

    def _broadcast_event(self, state: ActiveRunState, item: dict[str, Any] | None) -> None:
        with state.lock:
            if item is not None:
                ev_type = item.get("event_type")
                is_terminal = ev_type in _TERMINAL_EVENT_TYPES
                # Keep the final buffer slot reserved so a terminal event can always be stored
                ceiling = self.max_buffered_events if is_terminal else max(1, self.max_buffered_events - 1)
                if len(state.events) < ceiling:
                    state.events.append(item)
                else:
                    state.detail_downsampled = True
                    if is_terminal and self.max_buffered_events > 0:
                        drop_idx = next(
                            (
                                idx
                                for idx in range(len(state.events) - 1, -1, -1)
                                if state.events[idx].get("event_type") not in _SUMMARY_EVENT_TYPES
                            ),
                            None,
                        )
                        if drop_idx is None:
                            drop_idx = next(
                                (
                                    idx
                                    for idx in range(len(state.events) - 1, -1, -1)
                                    if state.events[idx].get("event_type") not in _TERMINAL_EVENT_TYPES
                                    and state.events[idx].get("event_type") != "run_started"
                                ),
                                len(state.events) - 1 if state.events else None,
                            )
                        if drop_idx is not None:
                            state.events.pop(drop_idx)
                        state.events.append(item)
            subs = list(state.subscribers)
        for loop, q in subs:
            try:
                loop.call_soon_threadsafe(q.put_nowait, item)
            except Exception:
                pass

    def _watch_run(self, state: ActiveRunState) -> None:
        # Transition status to running once worker begins emitting or executing
        state.status = "running"
        self.storage.update_status(state.run_id, "running")

        saw_sentinel = False
        while not saw_sentinel:
            try:
                msg = state.event_queue.get(timeout=0.1)
                if isinstance(msg, dict) and msg.get("type") == "sentinel":
                    saw_sentinel = True
                    break
                if isinstance(msg, dict) and msg.get("type") == "event":
                    ev = msg["event"]
                    self._broadcast_event(state, ev)
            except Exception:
                # Queue.Empty or manager teardown
                if state.future is not None and state.future.done():
                    # Drain any remaining queued items quickly
                    for _ in range(100):
                        try:
                            msg = state.event_queue.get_nowait()
                            if isinstance(msg, dict) and msg.get("type") == "sentinel":
                                saw_sentinel = True
                                break
                            if isinstance(msg, dict) and msg.get("type") == "event":
                                self._broadcast_event(state, msg["event"])
                        except Exception:
                            break
                    break

        worker_payload: dict[str, Any] = {}
        try:
            assert state.future is not None
            worker_payload = state.future.result(timeout=5.0)
        except Exception as exc:
            worker_payload = {"error": f"Worker process failed: {type(exc).__name__}: {exc}"}

        if "result" in worker_payload:
            res_dict = worker_payload["result"]
            downsampled = bool(
                worker_payload.get("detail_downsampled") or state.detail_downsampled
            )
        else:
            err_msg = str(worker_payload.get("error", "Unknown worker error"))
            downsampled = state.detail_downsampled
            res_dict = {
                "schema_version": "1.0",
                "run_id": state.run_id,
                "status": "error",
                "instance_id": state.instance_dict["id"],
                "config": state.config_dict,
                "validation": {
                    "valid": False,
                    "errors": [err_msg],
                    "recomputed_cost": None,
                    "customer_coverage_ok": False,
                    "capacity_ok": False,
                    "fleet_ok": False,
                },
                "best_solution": None,
                "metrics": {
                    "tau0": None,
                    "deposit_constant": None,
                    "effective_alpha": None,
                    "evaluations": 0,
                    "feasible_constructions": 0,
                    "failed_constructions": 0,
                    "elapsed_ms": 0.0,
                    "time_to_first_feasible_ms": None,
                    "time_to_best_ms": None,
                    "improvement_over_baseline_pct": None,
                    "baseline_name": None,
                    "baseline_cost": None,
                    "gap_to_bks_pct": None,
                    "reproducibility_level": "error",
                },
                "history": [],
                "final_pheromone_top_edges": [],
                "final_pheromone_matrix": None,
                "error_message": err_msg,
            }
            # Ensure a terminal run_failed event is delivered if worker crashed before emitting
            with state.lock:
                next_seq = (state.events[-1]["seq"] + 1) if state.events else 1
            fail_ev = {
                "schema_version": "1.0",
                "run_id": state.run_id,
                "seq": next_seq,
                "seed": int(state.config_dict.get("seed", 0)),
                "iteration": 0,
                "ant_id": None,
                "event_type": "run_failed",
                "monotonic_ts_ms": 0.0,
                "payload": {"status": "error", "errors": [err_msg]},
            }
            self._broadcast_event(state, fail_ev)

        with state.lock:
            state.detail_downsampled = downsampled
            events_copy = list(state.events)
            # Enforce strict buffered ceiling + snapshot annotation if exceeded
            if len(events_copy) > self.max_buffered_events:
                summary_events = [
                    e for e in events_copy if e.get("event_type") in _SUMMARY_EVENT_TYPES
                ]
                if len(summary_events) > self.max_buffered_events:
                    summary_events = summary_events[-self.max_buffered_events :]
                events_copy = summary_events
                state.events = summary_events
                state.detail_downsampled = True
                downsampled = True

            # Stamp detail_downsampled flag onto final terminal payload if downsampled
            if downsampled and events_copy:
                last_ev = dict(events_copy[-1])
                last_payload = dict(last_ev.get("payload", {}))
                last_payload["detail_downsampled"] = True
                last_ev["payload"] = last_payload
                events_copy[-1] = last_ev
                state.events[-1] = last_ev

            state.result_dict = res_dict
            state.status = str(res_dict.get("status", "error"))
            state.done = True

        self.storage.save_completed_run(
            run_id=state.run_id,
            instance=state.instance_dict,
            config=state.config_dict,
            result=res_dict,
            events=events_copy,
            detail_downsampled=downsampled,
        )

        # Wake up any active SSE subscribers to terminate cleanly
        self._broadcast_event(state, None)

        # Keep recent finished states cached briefly, evict old in-memory states cleanly
        with self._runs_lock:
            if len(self._runs) > 25:
                finished_ids = [rid for rid, st in self._runs.items() if st.done and rid != state.run_id]
                for rid in finished_ids[:-10]:
                    self._runs.pop(rid, None)

    def get_active_state(self, run_id: str) -> ActiveRunState | None:
        with self._runs_lock:
            return self._runs.get(run_id)

    def cancel_run(self, run_id: str) -> tuple[bool, str]:
        state = self.get_active_state(run_id)
        if state is None:
            stored = self.storage.get_run(run_id)
            if stored is None:
                raise KeyError(run_id)
            return False, str(stored["status"])
        if state.done:
            return False, state.status
        state.cancel_event.set()
        return True, state.status

    def subscribe(
        self, run_id: str, after_seq: int = 0
    ) -> tuple[list[dict[str, Any]], bool, asyncio.Queue[dict[str, Any] | None] | None]:
        """Atomically snapshot events with seq > after_seq and register an asyncio subscriber queue if active."""
        state = self.get_active_state(run_id)
        if state is None:
            bundle = self.storage.load_bundle(run_id)
            if bundle is None:
                raise KeyError(run_id)
            events = [e for e in bundle.get("events", []) if int(e.get("seq", 0)) > after_seq]
            return events, True, None

        loop = asyncio.get_running_loop()
        q: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        with state.lock:
            missed = [e for e in state.events if int(e.get("seq", 0)) > after_seq]
            if state.done:
                return missed, True, None
            state.subscribers.append((loop, q))
            return missed, False, q

    def unsubscribe(
        self, run_id: str, q: asyncio.Queue[dict[str, Any] | None] | None
    ) -> None:
        if q is None:
            return
        state = self.get_active_state(run_id)
        if state is None:
            return
        with state.lock:
            state.subscribers = [(lp, sub_q) for (lp, sub_q) in state.subscribers if sub_q is not q]
