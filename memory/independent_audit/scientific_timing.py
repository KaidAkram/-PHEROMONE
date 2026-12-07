"""Sequential wall-clock probes. Run only with competing audit processes idle."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.common import load_instance
from solver.runner import solve_instance
from solver.schemas import RunConfig
from solver.validator import validate_solution


def main():
    output = Path(__file__).with_suffix(".json")
    rows = []
    for iid,budget in [("M-n101-k10",1.8),("X-n101-k25",1.8),("X-n200-k36",4.0),("ORTEC-n242-k12",4.0)]:
        inst = load_instance(iid)
        for algorithm in ["as","acs","hybrid_aco"]:
            cfg = RunConfig(instance_id=iid,algorithm=algorithm,seed=0,ants=16,iterations=500 if budget==1.8 else 200,time_budget_sec=budget,telemetry_mode="benchmark")
            start = time.perf_counter()
            result,events = solve_instance(inst,cfg)
            external_elapsed_ms = (time.perf_counter()-start)*1000
            independently_valid = False
            if result.best_solution:
                val,_ = validate_solution(inst,[r.stops for r in result.best_solution.routes],claimed_cost=result.best_solution.cost)
                independently_valid = val.valid
            row = {"instance_id":iid,"algorithm":algorithm,"seed":0,"budget_sec":budget,"status":result.status,"validation_valid":result.validation.valid,"has_best_solution":result.best_solution is not None,"independently_valid":independently_valid,"cost":result.best_solution.cost if result.best_solution else None,"gap_pct":result.metrics.gap_to_bks_pct,"history_count":len(result.history),"feasible_constructions":result.metrics.feasible_constructions,"evaluations":result.metrics.evaluations,"reported_elapsed_ms":result.metrics.elapsed_ms,"external_elapsed_ms":external_elapsed_ms,"time_to_first_feasible_ms":result.metrics.time_to_first_feasible_ms,"time_to_best_ms":result.metrics.time_to_best_ms,"terminal_event":events[-1].event_type,"error_message":result.error_message}
            rows.append(row)
            output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(row),flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
