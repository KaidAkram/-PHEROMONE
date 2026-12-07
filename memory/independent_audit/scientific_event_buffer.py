"""Bounded worker/export/reconnect terminal-event probe through production methods."""
from __future__ import annotations

import asyncio
import json
import os
import queue
import sys
import threading
import uuid
from concurrent.futures import Future
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
OUT = Path(__file__).parent
os.environ["PHEROMONE_RUNS_DIR"] = str(OUT/"buffer_import_runs")
from api.main import create_app
from api.storage import RunStorage
from api.worker import ActiveRunState, WorkerPoolManager, _worker_solve_task
from experiments.common import load_instance
from fastapi.testclient import TestClient
from solver.schemas import RunConfig

TERMINALS = {"run_finished","run_failed","cancelled"}


class RecordingQueue(queue.Queue):
    def __init__(self):
        super().__init__()
        self.items = []

    def put(self,item,*args,**kwargs):
        self.items.append(item)
        return super().put(item,*args,**kwargs)


def run_case(cap):
    inst = load_instance("tiny-6")
    cfg = RunConfig(instance_id=inst.id,algorithm="as",seed=4,ants=4,iterations=200,telemetry_mode="teaching")
    rid = str(uuid.uuid4())
    storage_dir = OUT/f"buffer_cap_{cap}"
    storage = RunStorage(runs_dir=storage_dir)
    storage.create_run(run_id=rid,instance_id=inst.id,algorithm=cfg.algorithm,config=cfg.model_dump())
    manager = WorkerPoolManager(storage=storage,max_buffered_events=cap)
    event_queue = RecordingQueue()
    cancel = threading.Event()
    payload = _worker_solve_task(rid,inst.model_dump(),cfg.model_dump(),event_queue,cancel,60,cap)
    future = Future()
    future.set_result(payload)
    state = ActiveRunState(run_id=rid,instance_dict=inst.model_dump(),config_dict=cfg.model_dump(),cancel_event=cancel,event_queue=event_queue,future=future)
    manager._runs[rid] = state
    manager._watch_run(state)
    sent = [item["event"] for item in event_queue.items if item["type"]=="event"]
    saved = storage.load_bundle(rid)
    async def get_reconnect():
        missed,done,sub = manager.subscribe(rid,after_seq=0)
        return {"events":len(missed),"terminal_count":sum(ev["event_type"] in TERMINALS for ev in missed),"done":done,"subscription_queue_is_none":sub is None}
    with TestClient(create_app(runs_dir=storage_dir),raise_server_exceptions=False) as client:
        export = client.get(f"/runs/{rid}/export")
        export_json = export.json()
        sse = client.get(f"/runs/{rid}/events")
    return {"configured_cap":cap,"run_id":rid,"solver_status":payload["result"]["status"],"validation_valid":payload["result"]["validation"]["valid"],"worker_sent_events":len(sent),"worker_sent_terminal_types":[ev["event_type"] for ev in sent if ev["event_type"] in TERMINALS],"worker_sent_last_seq":sent[-1]["seq"],"buffered_events":len(state.events),"buffered_terminal_count":sum(ev["event_type"] in TERMINALS for ev in state.events),"buffered_last_type":state.events[-1]["event_type"],"buffered_last_seq":state.events[-1]["seq"],"persisted_events":len(saved["events"]),"persisted_terminal_count":sum(ev["event_type"] in TERMINALS for ev in saved["events"]),"reconnect":asyncio.run(get_reconnect()),"http_export_status":export.status_code,"http_export_terminal_count":sum(ev["event_type"] in TERMINALS for ev in export_json["events"]),"http_sse_status":sse.status_code,"http_sse_solver_terminal_present":any(f"event: {typ}" in sse.text for typ in TERMINALS),"http_sse_stream_end_present":"event: stream_end" in sse.text,"detail_downsampled":saved["detail_downsampled"]}


def main():
    results = [run_case(cap) for cap in (200,20000)]
    Path(__file__).with_suffix(".json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(results,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
