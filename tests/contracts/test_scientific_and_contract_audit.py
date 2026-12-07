"""Independent scientific and contract verification suite (G6)."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from solver.schemas import Instance, RunResult, TraceEvent

ROOT = Path(__file__).resolve().parents[2]


def _independent_euc2d(ax: float, ay: float, bx: float, by: float) -> int:
    return int(math.floor(math.hypot(ax - bx, ay - by) + 0.5))


def test_cvrplib_manifest_sha256_integrity() -> None:
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["count"] >= 7
    for entry in manifest["instances"]:
        fpath = ROOT / entry["path"]
        assert fpath.is_file(), f"Missing dataset file {fpath}"
        digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
        assert digest == entry["sha256"], f"SHA256 mismatch for {entry['id']}"
        if entry.get("sol_path"):
            spath = ROOT / entry["sol_path"]
            assert spath.is_file(), f"Missing .sol file {spath}"
            sdigest = hashlib.sha256(spath.read_bytes()).hexdigest()
            assert sdigest == entry["sol_sha256"], f"SOL SHA256 mismatch for {entry['id']}"


def test_offline_bundles_schema_objectives_probabilities_and_pheromone() -> None:
    inst_bundle = json.loads((ROOT / "web" / "src" / "data" / "instances.json").read_text(encoding="utf-8"))
    trace_bundle = json.loads((ROOT / "web" / "src" / "data" / "offline_traces.json").read_text(encoding="utf-8"))

    parsed_instances: dict[str, Instance] = {}
    for iid, raw_inst in inst_bundle["instances"].items():
        parsed_instances[iid] = Instance.model_validate(raw_inst)

    for key, t in trace_bundle["traces"].items():
        inst = parsed_instances[t["instance_id"]]
        res = RunResult.model_validate(t["result"])
        assert res.status == "feasible", f"{key} not feasible"
        assert res.validation.valid is True
        sol = res.best_solution
        assert sol is not None

        # 1. Independently recompute objective & capacity & coverage without solver.validator
        seen_customers: list[int] = []
        total_cost = 0.0
        for r in sol.routes:
            assert len(r.stops) >= 1
            assert all(1 <= c <= inst.n_customers for c in r.stops)
            load = sum(inst.nodes[c].demand for c in r.stops)
            assert load <= inst.capacity + 1e-9, f"{key} route load {load} > Q {inst.capacity}"
            assert abs(load - r.load) <= 1e-9
            full = [0, *r.stops, 0]
            route_dist = 0.0
            for a, b in zip(full[:-1], full[1:]):
                if inst.edge_weight_type == "EUC_2D":
                    na, nb = inst.nodes[a], inst.nodes[b]
                    assert na.x is not None and na.y is not None and nb.x is not None and nb.y is not None
                    d = float(_independent_euc2d(na.x, na.y, nb.x, nb.y))
                else:
                    assert inst.explicit_matrix is not None
                    d = float(inst.explicit_matrix[a][b])
                route_dist += d
            assert abs(route_dist - r.distance) <= 1e-9, f"{key} route dist mismatch"
            total_cost += route_dist
            seen_customers.extend(r.stops)

        assert sorted(seen_customers) == list(range(1, inst.n_customers + 1)), f"{key} coverage mismatch"
        assert abs(total_cost - sol.cost) <= 1e-9, f"{key} total cost {total_cost} != {sol.cost}"

        # 2. Check non-increasing best_cost across history
        prev_best = float("inf")
        for h in res.history:
            if h.best_cost is not None:
                assert h.best_cost <= prev_best + 1e-12
                prev_best = h.best_cost

        # 3. Independently verify every candidates_scored probability equation & RNG draw
        alpha = float(res.config.alpha)
        beta = float(res.config.beta)
        for raw_ev in t["events"]:
            ev = TraceEvent.model_validate(raw_ev)
            if ev.event_type == "candidates_scored":
                p = ev.payload
                cands = p["candidates"]
                feas = [c for c in cands if c["feasible"]]
                infeas = [c for c in cands if not c["feasible"]]
                assert len(feas) >= 1
                for c in infeas:
                    assert c["prob"] == 0.0, f"{key} masked candidate had nonzero prob"
                prob_sum = sum(c["prob"] for c in feas)
                assert abs(prob_sum - 1.0) <= 1e-6, f"{key} probabilities sum={prob_sum}"

                # Recompute tau^alpha * eta^beta ratios when not uniform fallback
                if not p["used_uniform_fallback"]:
                    raw_w = [
                        (max(c["tau"], 1e-300) ** alpha) * (max(c["eta"], 1e-300) ** beta)
                        for c in feas
                    ]
                    w_sum = sum(raw_w)
                    if w_sum > 0 and math.isfinite(w_sum):
                        for c, w in zip(feas, raw_w):
                            expected_p = w / w_sum
                            assert abs(expected_p - c["prob"]) <= 1e-6, (
                                f"{key} seq={ev.seq} prob mismatch: {expected_p} vs {c['prob']}"
                            )

                # Verify selection matches q0 greedy or roulette RNG draw
                chosen = p["chosen_node"]
                if p["q0_used"]:
                    max_p = max(c["prob"] for c in feas)
                    chosen_cand = next(c for c in feas if c["node"] == chosen)
                    assert abs(chosen_cand["prob"] - max_p) <= 1e-12
                else:
                    u = float(p["rng_draw"])
                    cdf = 0.0
                    picked = feas[-1]["node"]
                    for c in feas:
                        cdf += c["prob"]
                        if u < cdf:
                            picked = c["node"]
                            break
                    assert picked == chosen, f"{key} seq={ev.seq} roulette pick {picked} != {chosen}"

        # 4. Verify AS pheromone update equation on tiny_as_teaching
        if key == "tiny_as_teaching":
            tau0 = float(res.metrics.tau0 or 0.0)
            assert tau0 > 0.0
            first_delta = next(e for e in t["events"] if e["event_type"] == "pheromone_delta")
            rho = float(first_delta["payload"]["rho"])
            for ed in first_delta["payload"]["edges"]:
                assert abs(ed["tau_before"] - tau0) <= 1e-12
                assert ed["tau_after"] > (1.0 - rho) * ed["tau_before"]
                assert abs((ed["tau_after"] - ed["tau_before"]) - ed["delta"]) <= 1e-12
