"""Read-only PHEROMONE audit probes; generated evidence only, no production edits."""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.common import load_instance
from solver.distances import compute_cost_matrix, parse_vrp_text
from solver.exact import solve_cvrp_milp_exact, solve_exact_dp
from solver.runner import solve_instance
from solver.schemas import Instance, RunConfig
from solver.validator import validate_solution

OUT = Path(__file__).parent


def trace_audit():
    path = ROOT / "artifacts/traces/tiny6_as_teaching.json"
    b = json.loads(path.read_text(encoding="utf-8"))
    inst, cfg = b["instance"], b["result"]["config"]
    nodes = inst["nodes"]
    d = [[math.floor(math.hypot(a["x"]-z["x"], a["y"]-z["y"])+0.5) for z in nodes] for a in nodes]
    n = len(nodes)-1
    start = b["events"][0]["payload"]
    tau = np.full((n+1,n+1), start["tau0"])
    np.fill_diagonal(tau, 0)
    root_ss = np.random.SeedSequence(cfg["seed"])
    seeds = {it: root_ss.spawn(1)[0].spawn(cfg["ants"]) for it in range(1,cfg["iterations"]+1)}
    rngs = {(it,a): np.random.Generator(np.random.PCG64(seeds[it][a])) for it in seeds for a in range(cfg["ants"])}
    seen = {}
    ant_routes = {}
    max_prob_error = 0.0
    max_tau_error = 0.0
    decisions = masks = 0
    errors = []
    selected_junction = None
    for ev in b["events"]:
        typ, p, it, ant = ev["event_type"], ev["payload"], ev["iteration"], ev["ant_id"]
        key = (it,ant)
        if typ == "ant_started":
            seen[key] = set()
        elif typ == "candidates_scored":
            decisions += 1
            cs = p["candidates"]
            feasible = [c for c in cs if c["feasible"]]
            ws = [c["tau"]**cfg["alpha"] * c["eta"]**cfg["beta"] for c in feasible]
            total = math.fsum(ws)
            for c in cs:
                expect = c["node"] not in seen[key] and c["demand"] <= p["remaining_capacity"] + 1e-9
                if c["feasible"] != expect:
                    errors.append([ev["seq"],"mask",c["node"]])
                expected_eta = 1/max(d[p["current_node"]][c["node"]], cfg["epsilon"])
                if not math.isclose(c["eta"],expected_eta, rel_tol=1e-12):
                    errors.append([ev["seq"],"eta",c["node"]])
                target = c["tau"]**cfg["alpha"] * c["eta"]**cfg["beta"] / total if expect else 0.0
                max_prob_error = max(max_prob_error,abs(c["prob"]-target))
                if not expect:
                    masks += 1
                    if c["prob"] != 0 or c["score"] != 0:
                        errors.append([ev["seq"],"nonzero_mask",c["node"]])
            u = float(rngs[key].random())
            if u != p["rng_draw"]:
                errors.append([ev["seq"],"rng",u,p["rng_draw"]])
            cumulative = 0.0
            choice = feasible[-1]["node"]
            for c,w in zip(feasible,ws):
                cumulative += w/total
                if u < cumulative:
                    choice = c["node"]
                    break
            if choice != p["chosen_node"]:
                errors.append([ev["seq"],"choice",choice,p["chosen_node"]])
            if ev["seq"] == 7:
                selected_junction = p
            seen[key].add(choice)
        elif typ == "ant_finished" and p["feasible"]:
            ant_routes.setdefault(it,[]).append(p)
        elif typ == "pheromone_delta":
            tau *= 1-cfg["rho"]
            for ap in ant_routes[it]:
                edges = set()
                independent_cost = 0
                for route in ap["routes"]:
                    seq = [0,*route,0]
                    independent_cost += sum(d[a][z] for a,z in zip(seq,seq[1:]))
                    edges.update(tuple(sorted((a,z))) for a,z in zip(seq,seq[1:]))
                if independent_cost != ap["cost"]:
                    errors.append([it,"cost",independent_cost,ap["cost"]])
                for a,z in edges:
                    tau[a,z] += start["deposit_constant"]/max(independent_cost,cfg["epsilon"])
                    tau[z,a] = tau[a,z]
            np.maximum(tau,1e-300,out=tau)
            np.fill_diagonal(tau,0)
        elif typ == "pheromone_snapshot" and p["matrix"] is not None:
            max_tau_error = max(max_tau_error,float(np.max(np.abs(tau-np.array(p["matrix"])))))
    instance = Instance.model_validate(inst)
    fresh, fresh_events = solve_instance(instance,RunConfig.model_validate(cfg),run_id=b["result"]["run_id"])
    def semantic(ev):
        ev = ev.model_dump() if hasattr(ev,"model_dump") else dict(ev)
        ev.pop("monotonic_ts_ms",None)
        ev["payload"] = {k:v for k,v in ev["payload"].items() if k!="elapsed_ms"}
        return ev
    mismatches = [i+1 for i,(a,z) in enumerate(zip(b["events"],fresh_events)) if semantic(a)!=semantic(z)]
    return {"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"events":len(b["events"]),"decisions":decisions,"masked_records":masks,"max_probability_abs_error":max_prob_error,"max_pheromone_abs_error":max_tau_error,"errors":errors,"fresh_events":len(fresh_events),"fresh_semantic_mismatch_seqs":mismatches,"fresh_cost":fresh.best_solution.cost,"seq7":selected_junction}


def main():
    report = {"source_sha256":{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/"solver").glob("*.py"))}}
    report["trace"] = trace_audit()
    report["exact_checks"] = []
    for iid in ["tiny-6","stress-packing-trap"]:
        inst = load_instance(iid)
        dp = solve_exact_dp(inst)
        milp = solve_cvrp_milp_exact(inst)
        report["exact_checks"].append({"id":iid,"dp_status":dp[2],"dp_cost":dp[1].cost if dp[1] else None,"milp_status":milp[2],"milp_cost":milp[1].cost if milp[1] else None})
    z = Instance.from_raw(instance_id="zero-demand-counterexample",name="Audit zero-demand",raw_nodes=[{"original_id":i,"demand":0} for i in range(3)],depot_id=0,capacity=1,edge_weight_type="EXPLICIT",explicit_matrix=[[0,100,100],[100,0,1],[100,1,0]])
    dp = solve_exact_dp(z)
    milp = solve_cvrp_milp_exact(z)
    x = np.zeros((3,3,2),dtype=int)
    x[1,2,0] = x[2,1,0] = 1
    u = np.zeros((3,2))
    documented_checks = {
        "each_customer_once":all(sum(x[i,j,k] for i in range(3) if i!=j for k in range(2))==1 for j in (1,2)),
        "flow_conservation":all(sum(x[j,i,k]-x[i,j,k] for j in range(3) if j!=i)==0 for i in range(3) for k in range(2)),
        "at_most_one_depot_departure":all(sum(x[0,j,k] for j in (1,2))<=1 for k in range(2)),
        "load_mtz":all(u[i,k]-u[j,k]+x[i,j,k]<=1 for i in (1,2) for j in (1,2) if i!=j for k in range(2)),
        "load_bounds":bool(np.all((u>=0)&(u<=1))),
        "binary_x":bool(np.all((x==0)|(x==1))),
    }
    report["zero_demand_formulation"] = {"dp_status":dp[2],"dp_cost":dp[1].cost if dp[1] else None,"implemented_milp_status":milp[2],"implemented_milp_cost":milp[1].cost if milp[1] else None,"documented_constraint_checks":{k:bool(v) for k,v in documented_checks.items()},"documented_arc_feasible_disconnected_assignment":{"x_1_2_1":1,"x_2_1_1":1,"all_other_x":0,"u_1_1":0,"u_2_1":0,"objective":2}}
    report["nonfinite_config"] = []
    for field in ["tau0","deposit_constant","tau_min","tau_max"]:
        try:
            cfg = RunConfig(instance_id="tiny-6",algorithm="as",ants=2,iterations=1,**{field:float("inf")})
            entry = {"field":field,"accepted":True}
            with warnings.catch_warnings(record=True) as ws:
                try:
                    res,_ = solve_instance(load_instance("tiny-6"),cfg)
                    entry.update(status=res.status,validation_valid=res.validation.valid,result_json_has_nonfinite=any(not math.isfinite(e.tau) for e in res.final_pheromone_top_edges))
                except Exception as exc:
                    entry.update(solve_exception=f"{type(exc).__name__}: {exc}")
                entry["warnings"] = [str(w.message) for w in ws]
        except Exception as exc:
            entry = {"field":field,"accepted":False,"exception":f"{type(exc).__name__}: {exc}"}
        report["nonfinite_config"].append(entry)
    inst = load_instance("tiny-6")
    original_n = inst.n_customers
    inst.nodes.pop()
    inst.id_map.to_internal["corruption"] = 999
    report["mutable_frozen_instance"] = {"original_customers":original_n,"mutated_customers":inst.n_customers,"mutated_id_map_value":inst.id_map.to_internal["corruption"],"in_place_mutation_rejected":False}
    z.explicit_matrix[1][2] = 999
    val,sol = validate_solution(z,[[1,2]])
    report["mutable_explicit_matrix"] = {"asymmetric_after_mutation":bool(compute_cost_matrix(z)[1,2]!=compute_cost_matrix(z)[2,1]),"validation_valid":val.valid,"returned_cost":sol.cost if sol else None}
    text = """NAME : audit-side-constraint
TYPE : CVRP
DIMENSION : 2
EDGE_WEIGHT_TYPE : EUC_2D
CAPACITY : 10
DISTANCE : 1
SERVICE_TIME : 50
NODE_COORD_SECTION
1 0 0
2 3 4
DEMAND_SECTION
1 0
2 1
DEPOT_SECTION
1
-1
EOF
"""
    inst = parse_vrp_text(text)
    res,_ = solve_instance(inst,RunConfig(instance_id=inst.id,algorithm="exact_dp"))
    report["unsupported_side_constraints"] = {"parser_accepted":True,"distance_limit_header":1,"service_time_header":50,"status":res.status,"returned_route_distance":res.best_solution.cost}
    (OUT/"scientific_probes.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
