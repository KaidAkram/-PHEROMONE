from __future__ import annotations

import asyncio
import csv
import io
import json
import math
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sse_starlette.sse import EventSourceResponse

from api.instances import InstanceRegistry, sanitize_instance_payload
from api.storage import RunStorage, sanitize_run_id
from api.worker import (
    MAX_ANTS,
    MAX_BUFFERED_EVENTS,
    MAX_CUSTOMERS,
    MAX_ITERATIONS,
    MAX_WALL_CLOCK_SEC,
    WorkerPoolManager,
)
from solver.schemas import SCHEMA_VERSION, Instance, RunConfig

SOLVER_VERSION = "0.1.0"
MAX_REQUEST_BODY_BYTES = 2 * 1024 * 1024  # 2 MiB guard

LOCAL_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


class APIError(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


def _sanitize_for_json(value: Any) -> Any:
    """Convert Pydantic/exception objects and non-finite floats into strict JSON-safe values."""
    encoded = jsonable_encoder(
        value,
        custom_encoder={
            BaseException: lambda exc: str(exc),
        },
    )

    def _clean_nan_inf(obj: Any) -> Any:
        if isinstance(obj, float):
            return obj if math.isfinite(obj) else str(obj)
        if isinstance(obj, list):
            return [_clean_nan_inf(v) for v in obj]
        if isinstance(obj, dict):
            return {str(k): _clean_nan_inf(v) for k, v in obj.items()}
        return obj

    return _clean_nan_inf(encoded)


def _error_envelope(code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": _sanitize_for_json(details) if details is not None else None,
        }
    }


class CreateRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instance_id: str | None = None
    instance: dict[str, Any] | None = None
    config: dict[str, Any] = Field(default_factory=dict)


def _validate_run_id_or_400(run_id: str) -> str:
    try:
        return sanitize_run_id(run_id)
    except ValueError as exc:
        raise APIError(
            status_code=400,
            code="INVALID_RUN_ID",
            message=str(exc),
            details={"run_id": run_id},
        ) from exc


def create_app(
    *,
    runs_dir: str | Path | None = None,
    data_dir: str | Path | None = None,
    artifacts_dir: str | Path | None = None,
) -> FastAPI:
    resolved_runs_dir = runs_dir or os.environ.get("PHEROMONE_RUNS_DIR", "artifacts/runs")
    resolved_data_dir = data_dir or os.environ.get("PHEROMONE_DATA_DIR", "data")
    resolved_artifacts_dir = Path(
        artifacts_dir or os.environ.get("PHEROMONE_ARTIFACTS_DIR", "artifacts")
    ).resolve()

    storage = RunStorage(runs_dir=resolved_runs_dir, max_runs=100)
    registry = InstanceRegistry(data_dir=resolved_data_dir)
    worker_pool = WorkerPoolManager(storage=storage)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.storage = storage
        app.state.registry = registry
        app.state.worker_pool = worker_pool
        app.state.artifacts_dir = resolved_artifacts_dir
        try:
            yield
        finally:
            worker_pool.shutdown()

    app = FastAPI(
        title="PHEROMONE CVRP Solver API",
        version=SOLVER_VERSION,
        description="Local FastAPI + ProcessPoolExecutor + SSE telemetry server for PHEROMONE CVRP solver.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=LOCAL_CORS_ORIGINS,
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d{1,5})?$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Last-Event-ID"],
    )

    @app.middleware("http")
    async def enforce_request_size_limit(request: Request, call_next):
        content_len = request.headers.get("content-length")
        if content_len is not None:
            try:
                if int(content_len) > MAX_REQUEST_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content=_error_envelope(
                            "PAYLOAD_TOO_LARGE",
                            f"Request payload exceeds {MAX_REQUEST_BODY_BYTES} bytes limit.",
                            {"max_bytes": MAX_REQUEST_BODY_BYTES},
                        ),
                    )
            except ValueError:
                pass
        return await call_next(request)

    @app.exception_handler(APIError)
    async def api_error_handler(_request: Request, exc: APIError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_envelope(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_envelope(
                "REQUEST_VALIDATION_ERROR",
                "Request body or query parameters failed schema validation.",
                exc.errors(),
            ),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_envelope(
                f"HTTP_{exc.status_code}",
                str(exc.detail),
                None,
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content=_error_envelope(
                "INTERNAL_SERVER_ERROR",
                f"Unexpected server error: {type(exc).__name__}",
                None,
            ),
        )

    @app.get("/health")
    async def health() -> dict[str, Any]:
        pool_stats = worker_pool.stats()
        bench_path = resolved_artifacts_dir / "benchmarks" / "summary.json"
        return {
            "status": "ok",
            "solver_version": SOLVER_VERSION,
            "schema_version": SCHEMA_VERSION,
            "queue_depth": pool_stats["queue_depth"],
            "active_workers": pool_stats["active_workers"],
            "max_workers": pool_stats["max_workers"],
            "uptime_sec": round(worker_pool.uptime_sec, 3),
            "limits": {
                "max_customers": MAX_CUSTOMERS,
                "max_ants": MAX_ANTS,
                "max_iterations": MAX_ITERATIONS,
                "max_wall_clock_sec": MAX_WALL_CLOCK_SEC,
                "max_buffered_events": MAX_BUFFERED_EVENTS,
            },
            "benchmarks_available": bench_path.is_file(),
        }

    @app.get("/instances")
    async def list_instances() -> dict[str, Any]:
        items = registry.list_instances()
        return {"schema_version": SCHEMA_VERSION, "count": len(items), "instances": items}

    @app.get("/instances/{instance_id}")
    async def get_instance(instance_id: str) -> dict[str, Any]:
        if any(sep in instance_id for sep in ("/", "\\", "..")):
            raise APIError(
                status_code=400,
                code="INVALID_INSTANCE_ID",
                message="Instance ID must not contain path separators.",
                details={"instance_id": instance_id},
            )
        try:
            inst = registry.get_instance(instance_id)
        except Exception as exc:
            raise APIError(
                status_code=500,
                code="INSTANCE_PARSE_ERROR",
                message=f"Failed to parse instance {instance_id!r}: {exc}",
            ) from exc
        if inst is None:
            raise APIError(
                status_code=404,
                code="INSTANCE_NOT_FOUND",
                message=f"Unknown instance {instance_id!r}.",
                details={"instance_id": instance_id},
            )
        return inst.model_dump()

    @app.get("/benchmarks")
    async def get_benchmarks() -> dict[str, Any]:
        summary_path = resolved_artifacts_dir / "benchmarks" / "summary.json"
        if not summary_path.is_file():
            raise APIError(
                status_code=404,
                code="BENCHMARKS_NOT_FOUND",
                message="Benchmark summary artifact has not been generated yet.",
                details={"expected_path": "artifacts/benchmarks/summary.json"},
            )
        try:
            return json.loads(summary_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise APIError(
                status_code=500,
                code="BENCHMARKS_READ_ERROR",
                message=f"Failed to read benchmark summary artifact: {exc}",
            ) from exc

    @app.get("/runs")
    async def list_runs(limit: int = Query(50, ge=1, le=200)) -> dict[str, Any]:
        runs = storage.list_runs(limit=limit)
        return {"schema_version": SCHEMA_VERSION, "count": len(runs), "runs": runs}

    @app.post("/runs", status_code=202)
    async def create_run(payload: CreateRunRequest) -> dict[str, Any]:
        if payload.instance is None and not payload.instance_id:
            raise APIError(
                status_code=422,
                code="MISSING_INSTANCE",
                message="Provide either `instance_id` or a custom `instance` object.",
            )

        if payload.instance is not None:
            try:
                sanitized = sanitize_instance_payload(payload.instance)
                inst = Instance.model_validate(sanitized)
            except (ValidationError, ValueError) as exc:
                raise APIError(
                    status_code=422,
                    code="INVALID_INSTANCE",
                    message="Custom instance failed schema validation.",
                    details=exc.errors() if isinstance(exc, ValidationError) else str(exc),
                ) from exc
            if payload.instance_id and payload.instance_id != inst.id:
                raise APIError(
                    status_code=422,
                    code="INSTANCE_ID_MISMATCH",
                    message="`instance_id` does not match `instance.id`.",
                    details={"instance_id": payload.instance_id, "instance.id": inst.id},
                )
        else:
            assert payload.instance_id is not None
            inst = registry.get_instance(payload.instance_id)
            if inst is None:
                raise APIError(
                    status_code=404,
                    code="INSTANCE_NOT_FOUND",
                    message=f"Unknown instance {payload.instance_id!r}.",
                    details={"instance_id": payload.instance_id},
                )

        if inst.n_customers > MAX_CUSTOMERS:
            raise APIError(
                status_code=422,
                code="LIMIT_EXCEEDED_CUSTOMERS",
                message=f"Customer count {inst.n_customers} exceeds API limit {MAX_CUSTOMERS}.",
                details={"n_customers": inst.n_customers, "max_customers": MAX_CUSTOMERS},
            )

        cfg_raw = dict(payload.config)
        if "instance_id" not in cfg_raw or not cfg_raw["instance_id"]:
            cfg_raw["instance_id"] = inst.id
        elif cfg_raw["instance_id"] != inst.id:
            raise APIError(
                status_code=422,
                code="CONFIG_INSTANCE_MISMATCH",
                message="`config.instance_id` must match resolved instance ID.",
                details={"config.instance_id": cfg_raw["instance_id"], "instance.id": inst.id},
            )

        try:
            config = RunConfig.model_validate(cfg_raw)
        except (ValidationError, ValueError) as exc:
            raise APIError(
                status_code=422,
                code="INVALID_CONFIG",
                message="RunConfig failed schema validation.",
                details=exc.errors() if isinstance(exc, ValidationError) else str(exc),
            ) from exc

        if config.ants > MAX_ANTS:
            raise APIError(
                status_code=422,
                code="LIMIT_EXCEEDED_ANTS",
                message=f"Ant count {config.ants} exceeds API limit {MAX_ANTS}.",
                details={"ants": config.ants, "max_ants": MAX_ANTS},
            )
        if config.iterations > MAX_ITERATIONS:
            raise APIError(
                status_code=422,
                code="LIMIT_EXCEEDED_ITERATIONS",
                message=f"Iteration count {config.iterations} exceeds API limit {MAX_ITERATIONS}.",
                details={"iterations": config.iterations, "max_iterations": MAX_ITERATIONS},
            )
        if config.time_budget_sec is not None and config.time_budget_sec > MAX_WALL_CLOCK_SEC:
            raise APIError(
                status_code=422,
                code="LIMIT_EXCEEDED_TIME_BUDGET",
                message=f"time_budget_sec {config.time_budget_sec} exceeds API limit {MAX_WALL_CLOCK_SEC}s.",
                details={
                    "time_budget_sec": config.time_budget_sec,
                    "max_wall_clock_sec": MAX_WALL_CLOCK_SEC,
                },
            )

        run_id = str(uuid.uuid4())
        try:
            state = worker_pool.submit_run(run_id=run_id, instance=inst, config=config)
        except RuntimeError as exc:
            raise APIError(
                status_code=429,
                code="QUEUE_FULL",
                message=str(exc),
            ) from exc

        return {
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "status": state.status,
            "instance_id": inst.id,
            "stream_url": f"/runs/{run_id}/events",
            "result_url": f"/runs/{run_id}/result",
            "export_url": f"/runs/{run_id}/export",
        }

    @app.get("/runs/{run_id}")
    async def get_run(run_id: str) -> dict[str, Any]:
        clean_id = _validate_run_id_or_400(run_id)
        active = worker_pool.get_active_state(clean_id)
        if active is not None:
            with active.lock:
                res = active.result_dict
                ev_count = len(active.events)
                downsampled = active.detail_downsampled
                status = active.status
                done = active.done
            summary = None
            if res is not None:
                summary = {
                    "run_id": clean_id,
                    "status": res.get("status"),
                    "instance_id": res.get("instance_id"),
                    "validation": res.get("validation"),
                    "best_solution": res.get("best_solution"),
                    "metrics": res.get("metrics"),
                    "error_message": res.get("error_message"),
                }
            return {
                "schema_version": SCHEMA_VERSION,
                "run_id": clean_id,
                "instance_id": active.instance_dict["id"],
                "algorithm": active.config_dict["algorithm"],
                "status": status,
                "done": done,
                "detail_downsampled": downsampled,
                "event_count": ev_count,
                "config": active.config_dict,
                "result_summary": summary,
                "error_message": res.get("error_message") if res else None,
            }

        stored = storage.get_run(clean_id)
        if stored is None:
            raise APIError(
                status_code=404,
                code="RUN_NOT_FOUND",
                message=f"Run {clean_id!r} not found.",
                details={"run_id": clean_id},
            )
        return {
            "schema_version": SCHEMA_VERSION,
            **stored,
            "done": stored["status"] in ("feasible", "no_feasible_found", "invalid_input", "proven_infeasible", "cancelled", "error"),
        }

    @app.get("/runs/{run_id}/events")
    async def stream_run_events(
        run_id: str,
        request: Request,
        after_seq: int = Query(0, ge=0),
        last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    ):
        clean_id = _validate_run_id_or_400(run_id)
        resume_seq = after_seq
        if last_event_id is not None and last_event_id.strip():
            try:
                resume_seq = max(resume_seq, int(last_event_id.strip()))
            except ValueError:
                pass

        try:
            missed_events, already_done, sub_queue = worker_pool.subscribe(
                clean_id, after_seq=resume_seq
            )
        except KeyError as exc:
            raise APIError(
                status_code=404,
                code="RUN_NOT_FOUND",
                message=f"Run {clean_id!r} not found.",
                details={"run_id": clean_id},
            ) from exc

        async def event_generator():
            last_sent_seq = resume_seq
            try:
                for ev in missed_events:
                    seq_val = int(ev.get("seq", 0))
                    if seq_val <= last_sent_seq:
                        continue
                    last_sent_seq = seq_val
                    yield {
                        "id": str(seq_val),
                        "event": str(ev.get("event_type", "message")),
                        "data": json.dumps(ev, separators=(",", ":")),
                    }
                    if ev.get("event_type") in ("run_finished", "cancelled", "run_failed"):
                        return

                if already_done or sub_queue is None:
                    yield {"event": "stream_end", "data": json.dumps({"run_id": clean_id})}
                    return

                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        item = await asyncio.wait_for(sub_queue.get(), timeout=5.0)
                    except asyncio.TimeoutError:
                        yield {
                            "event": "heartbeat",
                            "data": json.dumps(
                                {
                                    "run_id": clean_id,
                                    "last_seq": last_sent_seq,
                                    "ts": datetime.now(timezone.utc).isoformat(),
                                }
                            ),
                        }
                        continue

                    if item is None:
                        yield {"event": "stream_end", "data": json.dumps({"run_id": clean_id})}
                        break
                    seq_val = int(item.get("seq", 0))
                    if seq_val <= last_sent_seq:
                        continue
                    last_sent_seq = seq_val
                    yield {
                        "id": str(seq_val),
                        "event": str(item.get("event_type", "message")),
                        "data": json.dumps(item, separators=(",", ":")),
                    }
            finally:
                worker_pool.unsubscribe(clean_id, sub_queue)

        return EventSourceResponse(event_generator(), ping=10)

    @app.post("/runs/{run_id}/cancel")
    async def cancel_run(run_id: str) -> dict[str, Any]:
        clean_id = _validate_run_id_or_400(run_id)
        try:
            cancel_requested, current_status = worker_pool.cancel_run(clean_id)
        except KeyError as exc:
            raise APIError(
                status_code=404,
                code="RUN_NOT_FOUND",
                message=f"Run {clean_id!r} not found.",
                details={"run_id": clean_id},
            ) from exc
        return {
            "schema_version": SCHEMA_VERSION,
            "run_id": clean_id,
            "cancel_requested": cancel_requested,
            "status": current_status,
        }

    @app.get("/runs/{run_id}/result")
    async def get_run_result(run_id: str) -> dict[str, Any]:
        clean_id = _validate_run_id_or_400(run_id)
        active = worker_pool.get_active_state(clean_id)
        if active is not None:
            with active.lock:
                if not active.done or active.result_dict is None:
                    raise APIError(
                        status_code=409,
                        code="RUN_IN_PROGRESS",
                        message=f"Run {clean_id!r} is still {active.status}.",
                        details={"run_id": clean_id, "status": active.status},
                    )
                return active.result_dict

        stored = storage.get_run(clean_id)
        if stored is None:
            raise APIError(
                status_code=404,
                code="RUN_NOT_FOUND",
                message=f"Run {clean_id!r} not found.",
                details={"run_id": clean_id},
            )
        bundle = storage.load_bundle(clean_id)
        if bundle is None or "result" not in bundle:
            raise APIError(
                status_code=409,
                code="RUN_IN_PROGRESS",
                message=f"Run {clean_id!r} result not yet finalized (status={stored['status']}).",
                details={"run_id": clean_id, "status": stored["status"]},
            )
        return bundle["result"]

    @app.get("/runs/{run_id}/export")
    async def export_run(
        run_id: str,
        format: Literal["json", "csv"] = Query("json"),
    ) -> Response:
        clean_id = _validate_run_id_or_400(run_id)
        bundle = storage.load_bundle(clean_id)
        if bundle is None:
            active = worker_pool.get_active_state(clean_id)
            if active is not None:
                with active.lock:
                    if not active.done or active.result_dict is None:
                        raise APIError(
                            status_code=409,
                            code="RUN_IN_PROGRESS",
                            message=f"Run {clean_id!r} has not completed yet.",
                            details={"run_id": clean_id, "status": active.status},
                        )
                    bundle = {
                        "schema_version": SCHEMA_VERSION,
                        "run_id": clean_id,
                        "detail_downsampled": active.detail_downsampled,
                        "instance": active.instance_dict,
                        "config": active.config_dict,
                        "result": active.result_dict,
                        "events": list(active.events),
                    }
            else:
                raise APIError(
                    status_code=404,
                    code="RUN_NOT_FOUND",
                    message=f"Run {clean_id!r} not found.",
                    details={"run_id": clean_id},
                )

        if format == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "run_id",
                    "instance_id",
                    "algorithm",
                    "iteration",
                    "best_cost",
                    "iter_best_cost",
                    "iter_mean_cost",
                    "failed_ants",
                    "unique_edges",
                    "normalized_entropy",
                    "elapsed_ms",
                ]
            )
            res = bundle["result"]
            cfg = bundle["config"]
            history = res.get("history") or []
            if history:
                for row in history:
                    writer.writerow(
                        [
                            clean_id,
                            res.get("instance_id"),
                            cfg.get("algorithm"),
                            row.get("iteration"),
                            row.get("best_cost"),
                            row.get("iter_best_cost"),
                            row.get("iter_mean_cost"),
                            row.get("failed_ants"),
                            row.get("unique_edges"),
                            row.get("normalized_entropy"),
                            row.get("elapsed_ms"),
                        ]
                    )
            else:
                # Single-row summary for deterministic baselines without multi-iteration history
                sol = res.get("best_solution") or {}
                metrics = res.get("metrics") or {}
                writer.writerow(
                    [
                        clean_id,
                        res.get("instance_id"),
                        cfg.get("algorithm"),
                        1,
                        sol.get("cost"),
                        sol.get("cost"),
                        sol.get("cost"),
                        metrics.get("failed_constructions", 0),
                        "",
                        "",
                        metrics.get("elapsed_ms"),
                    ]
                )
            return Response(
                content=buf.getvalue(),
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": f'attachment; filename="pheromone-{clean_id}-metrics.csv"'
                },
            )

        export_payload = {
            "schema_version": SCHEMA_VERSION,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "run_id": clean_id,
            "detail_downsampled": bool(bundle.get("detail_downsampled", False)),
            "instance": bundle["instance"],
            "config": bundle["config"],
            "result": bundle["result"],
            "events": bundle.get("events", []),
        }
        return Response(
            content=json.dumps(export_payload, indent=2, allow_nan=False),
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="pheromone-{clean_id}.json"'
            },
        )

    return app


app = create_app()
