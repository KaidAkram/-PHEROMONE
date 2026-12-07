from __future__ import annotations

import json
import tempfile
import time
import uuid
from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from api.storage import RunStorage, sanitize_run_id
from solver.schemas import Instance
from solver.validator import validate_solution


@pytest.fixture
def tmp_path() -> Iterator[Path]:
    """Workspace-local temp directory avoiding Windows %LOCALAPPDATA%/Temp sandbox ACL restrictions."""
    base = Path(__file__).resolve().parent / ".tmp_test_runs"
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(base)) as tmp_dir:
        yield Path(tmp_dir)


def _parse_sse_lines(raw_text: str) -> list[dict]:
    """Parse SSE frames from raw response text into structured dicts."""
    frames: list[dict] = []
    cur_id: str | None = None
    cur_event: str | None = None
    data_lines: list[str] = []

    for line in raw_text.splitlines():
        if line == "":
            if data_lines:
                raw_data = "\n".join(data_lines)
                try:
                    parsed = json.loads(raw_data)
                except json.JSONDecodeError:
                    parsed = raw_data
                frames.append(
                    {
                        "id": cur_id,
                        "event": cur_event,
                        "data": parsed,
                    }
                )
            cur_id = None
            cur_event = None
            data_lines = []
            continue
        if line.startswith(":"):
            continue
        if line.startswith("id:"):
            cur_id = line[3:].strip()
        elif line.startswith("event:"):
            cur_event = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].strip())

    if data_lines:
        raw_data = "\n".join(data_lines)
        try:
            parsed = json.loads(raw_data)
        except json.JSONDecodeError:
            parsed = raw_data
        frames.append({"id": cur_id, "event": cur_event, "data": parsed})

    return frames


def test_health_and_instances_endpoints(tmp_path: Path) -> None:
    app = create_app(
        runs_dir=tmp_path / "runs",
        artifacts_dir=tmp_path / "artifacts",
    )
    with TestClient(app) as client:
        r_health = client.get("/health")
        assert r_health.status_code == 200
        h = r_health.json()
        assert h["status"] == "ok"
        assert h["schema_version"] == "1.0"
        assert h["max_workers"] == 2
        assert h["limits"]["max_customers"] == 250
        assert h["limits"]["max_ants"] == 100
        assert h["limits"]["max_iterations"] == 500
        assert h["limits"]["max_wall_clock_sec"] == 60.0
        assert h["benchmarks_available"] is False

        r_list = client.get("/instances")
        assert r_list.status_code == 200
        items = r_list.json()["instances"]
        ids = {item["id"] for item in items}
        assert "tiny-6" in ids
        assert "synthetic-city-18" in ids
        assert "E-n13-k4" in ids
        assert "A-n32-k5" in ids
        assert "synthetic-worked-6" in ids

        # Verify EXPLICIT and EUC_2D CVRPLIB instance retrieval
        r_e13 = client.get("/instances/E-n13-k4")
        assert r_e13.status_code == 200
        inst_e13 = Instance.model_validate(r_e13.json())
        assert inst_e13.edge_weight_type == "EXPLICIT"
        assert inst_e13.n_customers == 12
        assert inst_e13.bks.cost == 247

        r_a32 = client.get("/instances/A-n32-k5")
        assert r_a32.status_code == 200
        inst_a32 = Instance.model_validate(r_a32.json())
        assert inst_a32.edge_weight_type == "EUC_2D"
        assert inst_a32.n_customers == 31

        # Verify fixture retrieval (with provenance.notes sanitized)
        r_tiny = client.get("/instances/tiny-6")
        assert r_tiny.status_code == 200
        inst_tiny = Instance.model_validate(r_tiny.json())
        assert inst_tiny.n_customers == 6

        # Unknown instance returns 404 JSON error envelope
        r_missing = client.get("/instances/does-not-exist")
        assert r_missing.status_code == 404
        err = r_missing.json()
        assert err["error"]["code"] == "INSTANCE_NOT_FOUND"


def test_full_run_lifecycle_sse_validation_reconnect_and_export(tmp_path: Path) -> None:
    app = create_app(
        runs_dir=tmp_path / "runs",
        artifacts_dir=tmp_path / "artifacts",
    )
    with TestClient(app) as client:
        inst_payload = client.get("/instances/tiny-6").json()
        inst_obj = Instance.model_validate(inst_payload)

        r_post = client.post(
            "/runs",
            json={
                "instance_id": "tiny-6",
                "config": {
                    "instance_id": "tiny-6",
                    "algorithm": "as",
                    "seed": 4,
                    "ants": 4,
                    "iterations": 5,
                    "alpha": 1.0,
                    "beta": 2.0,
                    "rho": 0.1,
                    "telemetry_mode": "teaching",
                },
            },
        )
        assert r_post.status_code == 202
        created = r_post.json()
        run_id = created["run_id"]
        assert sanitize_run_id(run_id) == run_id
        assert created["stream_url"] == f"/runs/{run_id}/events"

        # Stream live SSE events until completion
        with client.stream("GET", created["stream_url"]) as sse_resp:
            assert sse_resp.status_code == 200
            raw_sse = sse_resp.read().decode("utf-8")

        frames = _parse_sse_lines(raw_sse)
        trace_events = [
            f["data"]
            for f in frames
            if isinstance(f["data"], dict) and "event_type" in f["data"]
        ]
        assert len(trace_events) > 5
        assert trace_events[0]["event_type"] == "run_started"
        assert trace_events[-1]["event_type"] == "run_finished"
        seqs = [int(ev["seq"]) for ev in trace_events]
        assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)

        # Verify teaching events captured candidates_scored
        scored = [e for e in trace_events if e["event_type"] == "candidates_scored"]
        assert len(scored) > 0

        # Reconnect with after_seq=mid_seq and verify only remaining events arrive
        mid_seq = seqs[len(seqs) // 2]
        with client.stream("GET", f"{created['stream_url']}?after_seq={mid_seq}") as r_resync:
            assert r_resync.status_code == 200
            resync_raw = r_resync.read().decode("utf-8")
        resync_frames = _parse_sse_lines(resync_raw)
        resync_events = [
            f["data"]
            for f in resync_frames
            if isinstance(f["data"], dict) and "event_type" in f["data"]
        ]
        assert len(resync_events) == len([s for s in seqs if s > mid_seq])
        assert all(int(e["seq"]) > mid_seq for e in resync_events)
        assert resync_events[-1]["event_type"] == "run_finished"

        # Fetch result and independently validate via solver.validator
        r_res = client.get(f"/runs/{run_id}/result")
        assert r_res.status_code == 200
        res = r_res.json()
        assert res["status"] == "feasible"
        assert res["validation"]["valid"] is True
        raw_routes = [route["stops"] for route in res["best_solution"]["routes"]]
        val_report, val_sol = validate_solution(inst_obj, raw_routes)
        assert val_report.valid is True
        assert val_sol is not None
        assert val_sol.cost == res["best_solution"]["cost"]

        # Check status endpoint
        r_status = client.get(f"/runs/{run_id}")
        assert r_status.status_code == 200
        status_json = r_status.json()
        assert status_json["done"] is True
        assert status_json["status"] == "feasible"

        # Check JSON and CSV exports
        r_exp_json = client.get(f"/runs/{run_id}/export?format=json")
        assert r_exp_json.status_code == 200
        bundle = r_exp_json.json()
        assert bundle["run_id"] == run_id
        assert bundle["instance"]["id"] == "tiny-6"
        assert bundle["result"]["best_solution"]["cost"] == res["best_solution"]["cost"]
        assert len(bundle["events"]) == len(trace_events)

        r_exp_csv = client.get(f"/runs/{run_id}/export?format=csv")
        assert r_exp_csv.status_code == 200
        csv_lines = [ln for ln in r_exp_csv.text.splitlines() if ln.strip()]
        assert csv_lines[0].startswith("run_id,instance_id,algorithm,iteration")
        assert len(csv_lines) == 1 + len(res["history"])


def test_custom_instance_submission_and_solve(tmp_path: Path) -> None:
    app = create_app(
        runs_dir=tmp_path / "runs",
        artifacts_dir=tmp_path / "artifacts",
    )
    custom_instance = {
        "schema_version": "1.0",
        "id": "custom-quad-4",
        "name": "Custom Quad 4",
        "source": "custom",
        "edge_weight_type": "EUC_2D",
        "objective_unit": "integer_tsplib",
        "depot_id": "D0",
        "nodes": [
            {"index": 0, "original_id": "D0", "x": 0.0, "y": 0.0, "demand": 0, "is_depot": True},
            {"index": 1, "original_id": "C1", "x": 3.0, "y": 4.0, "demand": 5, "is_depot": False},
            {"index": 2, "original_id": "C2", "x": 6.0, "y": 8.0, "demand": 5, "is_depot": False},
            {"index": 3, "original_id": "C3", "x": -3.0, "y": 4.0, "demand": 6, "is_depot": False},
            {"index": 4, "original_id": "C4", "x": -6.0, "y": 8.0, "demand": 4, "is_depot": False},
        ],
        "capacity": 10.0,
        "fleet_policy": {"mode": "unrestricted", "max_vehicles": None},
    }
    with TestClient(app) as client:
        r_post = client.post(
            "/runs",
            json={
                "instance": custom_instance,
                "config": {
                    "algorithm": "hybrid_aco",
                    "seed": 7,
                    "ants": 6,
                    "iterations": 8,
                    "local_search": "2opt_relocate_swap",
                    "telemetry_mode": "teaching",
                },
            },
        )
        assert r_post.status_code == 202
        run_id = r_post.json()["run_id"]

        for _ in range(50):
            st = client.get(f"/runs/{run_id}").json()
            if st["done"]:
                break
            time.sleep(0.05)

        res = client.get(f"/runs/{run_id}/result").json()
        assert res["status"] == "feasible"
        assert res["validation"]["valid"] is True
        assert res["best_solution"]["cost"] == 40.0


def test_cancel_active_run(tmp_path: Path) -> None:
    app = create_app(
        runs_dir=tmp_path / "runs",
        artifacts_dir=tmp_path / "artifacts",
    )
    with TestClient(app) as client:
        r_post = client.post(
            "/runs",
            json={
                "instance_id": "A-n32-k5",
                "config": {
                    "instance_id": "A-n32-k5",
                    "algorithm": "hybrid_aco",
                    "seed": 42,
                    "ants": 60,
                    "iterations": 300,
                    "local_search": "2opt_relocate_swap",
                    "telemetry_mode": "benchmark",
                },
            },
        )
        assert r_post.status_code == 202
        run_id = r_post.json()["run_id"]

        r_cancel = client.post(f"/runs/{run_id}/cancel")
        assert r_cancel.status_code == 200
        assert r_cancel.json()["run_id"] == run_id

        final_status = None
        for _ in range(300):
            st = client.get(f"/runs/{run_id}").json()
            if st["done"]:
                final_status = st["status"]
                break
            time.sleep(0.05)

        assert final_status == "cancelled"
        r_res = client.get(f"/runs/{run_id}/result")
        assert r_res.status_code == 200
        assert r_res.json()["status"] == "cancelled"


def test_validation_bounds_and_error_envelopes(tmp_path: Path) -> None:
    app = create_app(
        runs_dir=tmp_path / "runs",
        artifacts_dir=tmp_path / "artifacts",
    )
    with TestClient(app) as client:
        # 1. Path-traversal / invalid UUID
        r_bad_id = client.get("/runs/not-a-uuid")
        assert r_bad_id.status_code == 400
        assert r_bad_id.json()["error"]["code"] == "INVALID_RUN_ID"

        r_missing_id = client.get(f"/runs/{uuid.uuid4()}")
        assert r_missing_id.status_code == 404
        assert r_missing_id.json()["error"]["code"] == "RUN_NOT_FOUND"

        # 2. Exceeds ants > 100
        r_ants = client.post(
            "/runs",
            json={
                "instance_id": "tiny-6",
                "config": {"instance_id": "tiny-6", "algorithm": "as", "ants": 150, "iterations": 5},
            },
        )
        assert r_ants.status_code == 422
        assert r_ants.json()["error"]["code"] == "LIMIT_EXCEEDED_ANTS"

        # 3. Exceeds iterations > 500
        r_iters = client.post(
            "/runs",
            json={
                "instance_id": "tiny-6",
                "config": {"instance_id": "tiny-6", "algorithm": "as", "ants": 10, "iterations": 600},
            },
        )
        assert r_iters.status_code == 422
        assert r_iters.json()["error"]["code"] == "LIMIT_EXCEEDED_ITERATIONS"

        # 4. Exceeds time_budget_sec > 60
        r_budget = client.post(
            "/runs",
            json={
                "instance_id": "tiny-6",
                "config": {
                    "instance_id": "tiny-6",
                    "algorithm": "as",
                    "ants": 10,
                    "iterations": 10,
                    "time_budget_sec": 90.0,
                },
            },
        )
        assert r_budget.status_code == 422
        assert r_budget.json()["error"]["code"] == "LIMIT_EXCEEDED_TIME_BUDGET"

        # 5. Exceeds customers > 250
        too_big = {
            "id": "too-big-251",
            "name": "Too Big",
            "depot_id": 0,
            "capacity": 100,
            "nodes": [
                {"index": 0, "original_id": 0, "x": 0.0, "y": 0.0, "demand": 0, "is_depot": True}
            ]
            + [
                {"index": i, "original_id": i, "x": float(i), "y": 1.0, "demand": 1, "is_depot": False}
                for i in range(1, 252)
            ],
        }
        r_big = client.post(
            "/runs",
            json={"instance": too_big, "config": {"algorithm": "nearest_neighbor"}},
        )
        assert r_big.status_code == 422
        assert r_big.json()["error"]["code"] == "LIMIT_EXCEEDED_CUSTOMERS"

        # 6. Malformed custom instance + ValueError model validators return 422 (never 500)
        r_bad_inst = client.post(
            "/runs",
            json={"instance": {"id": "broken"}, "config": {"algorithm": "as"}},
        )
        assert r_bad_inst.status_code == 422
        assert r_bad_inst.json()["error"]["code"] == "INVALID_INSTANCE"

        r_bad_depot = client.post(
            "/runs",
            json={
                "instance": {
                    "id": "bad-depot-id",
                    "name": "Bad Depot",
                    "depot_id": 0,
                    "capacity": 10.0,
                    "nodes": [
                        {"index": 0, "original_id": 1, "x": 0.0, "y": 0.0, "demand": 0, "is_depot": True}
                    ],
                },
                "config": {"algorithm": "as"},
            },
        )
        assert r_bad_depot.status_code == 422
        assert r_bad_depot.json()["error"]["code"] == "INVALID_INSTANCE"

        r_bad_hybrid = client.post(
            "/runs",
            json={
                "instance_id": "tiny-6",
                "config": {"instance_id": "tiny-6", "algorithm": "hybrid_aco", "local_search": "none"},
            },
        )
        assert r_bad_hybrid.status_code == 422
        assert r_bad_hybrid.json()["error"]["code"] == "INVALID_CONFIG"

        r_nonfinite = client.post(
            "/runs",
            content='{"instance_id":"tiny-6","config":{"instance_id":"tiny-6","algorithm":"as","beta":Infinity,"tau0":Infinity}}',
            headers={"Content-Type": "application/json"},
        )
        assert r_nonfinite.status_code == 422
        assert r_nonfinite.json()["error"]["code"] == "INVALID_CONFIG"

        # 7. Benchmarks endpoint clean 404 when absent, 200 when present
        r_bench_missing = client.get("/benchmarks")
        assert r_bench_missing.status_code == 404
        assert r_bench_missing.json()["error"]["code"] == "BENCHMARKS_NOT_FOUND"

        bench_dir = tmp_path / "artifacts" / "benchmarks"
        bench_dir.mkdir(parents=True, exist_ok=True)
        (bench_dir / "summary.json").write_text(
            json.dumps({"schema_version": "1.0", "suite": "test", "runs": 10}),
            encoding="utf-8",
        )
        r_bench_ok = client.get("/benchmarks")
        assert r_bench_ok.status_code == 200
        assert r_bench_ok.json()["suite"] == "test"


def test_storage_bounded_retention_and_sanitization(tmp_path: Path) -> None:
    store = RunStorage(runs_dir=tmp_path / "runs", max_runs=3)
    for idx in range(5):
        rid = str(uuid.uuid4())
        store.create_run(
            run_id=rid,
            instance_id="tiny-6",
            algorithm="as",
            config={"algorithm": "as"},
        )
        store.save_completed_run(
            run_id=rid,
            instance={"id": "tiny-6"},
            config={"algorithm": "as"},
            result={"status": "feasible", "instance_id": "tiny-6"},
            events=[{"seq": idx + 1, "event_type": "run_finished"}],
            detail_downsampled=False,
        )
        time.sleep(0.01)

    remaining = store.list_runs(limit=10)
    assert len(remaining) == 3
    json_files = list((tmp_path / "runs").glob("*.json"))
    assert len(json_files) == 3

    for bad in ("../secret", "1234", "00000000-0000-0000-0000-00000000000g"):
        try:
            sanitize_run_id(bad)
            raise AssertionError(f"Expected ValueError for {bad!r}")
        except ValueError:
            pass


def test_runs_list_and_downsampling_cap(tmp_path: Path) -> None:
    app = create_app(
        runs_dir=tmp_path / "runs",
        artifacts_dir=tmp_path / "artifacts",
    )
    with TestClient(app) as client:
        # Lower worker event buffer cap to exercise downsampling guard deterministically
        app.state.worker_pool.max_buffered_events = 200
        r_post = client.post(
            "/runs",
            json={
                "instance_id": "synthetic-city-18",
                "config": {
                    "instance_id": "synthetic-city-18",
                    "algorithm": "acs",
                    "seed": 42,
                    "ants": 6,
                    "iterations": 12,
                    "telemetry_mode": "teaching",
                },
            },
        )
        assert r_post.status_code == 202
        run_id = r_post.json()["run_id"]

        for _ in range(80):
            st = client.get(f"/runs/{run_id}").json()
            if st["done"]:
                break
            time.sleep(0.05)

        st_final = client.get(f"/runs/{run_id}").json()
        assert st_final["done"] is True
        assert st_final["status"] == "feasible"
        assert st_final["detail_downsampled"] is True
        assert st_final["event_count"] <= 200
        exp = client.get(f"/runs/{run_id}/export?format=json")
        assert exp.status_code == 200
        exp_json = exp.json()
        assert any(ev.get("event_type") == "run_finished" for ev in exp_json["events"])
        assert exp_json["events"][-1]["event_type"] == "run_finished"

        r_runs = client.get("/runs")
        assert r_runs.status_code == 200
        runs_list = r_runs.json()["runs"]
        assert any(r["run_id"] == run_id for r in runs_list)

        # Verify SSE Last-Event-ID header resume works as well as ?after_seq
        with client.stream(
            "GET",
            f"/runs/{run_id}/events",
            headers={"Last-Event-ID": "1"},
        ) as sse_resp:
            assert sse_resp.status_code == 200
            frames = _parse_sse_lines(sse_resp.read().decode("utf-8"))
        evs = [f["data"] for f in frames if isinstance(f["data"], dict) and "seq" in f["data"]]
        assert all(int(e["seq"]) > 1 for e in evs)
        assert evs[-1]["event_type"] == "run_finished"
        assert evs[-1]["payload"].get("detail_downsampled") is True

