"""Check explicit matrix indexing when demand records arrive out of node-ID order."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from solver.distances import parse_vrp_text, compute_cost_matrix
from solver.runner import solve_instance
from solver.schemas import RunConfig


def main():
    template = """NAME : explicit-order
TYPE : CVRP
DIMENSION : 3
EDGE_WEIGHT_TYPE : EXPLICIT
EDGE_WEIGHT_FORMAT : FULL_MATRIX
CAPACITY : 1
EDGE_WEIGHT_SECTION
0 1 100
1 0 5
100 5 0
DEMAND_SECTION
{demands}
DEPOT_SECTION
1
-1
EOF
"""
    rows = []
    for label,demands in [("ascending","1 0\n2 1\n3 1"),("permuted","3 1\n1 0\n2 1")]:
        inst = parse_vrp_text(template.format(demands=demands))
        res,_ = solve_instance(inst,RunConfig(instance_id=inst.id,algorithm="exact_dp"))
        rows.append({"order":label,"node_original_ids":[n.original_id for n in inst.nodes],"matrix":compute_cost_matrix(inst).tolist(),"status":res.status,"cost":res.best_solution.cost,"routes":[r.original_stops for r in res.best_solution.routes],"validation_valid":res.validation.valid})
    path = Path(__file__).with_suffix(".json")
    path.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(rows,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
