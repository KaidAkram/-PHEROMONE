"""Minimal invalid-input error envelope audit; no worker solves are submitted."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
OUT = Path(__file__).parent
os.environ["PHEROMONE_RUNS_DIR"] = str(OUT/"invalid_runs")
from api.main import create_app
from fastapi.testclient import TestClient


def main():
    invalid = json.loads((ROOT/"data/fixtures/tiny-6.json").read_text(encoding="utf-8"))
    invalid["depot_id"] = 999
    cases = [
        ("custom_depot_mismatch",{"instance":invalid,"config":{"algorithm":"as"}}),
        ("hybrid_no_local_search",{"instance_id":"tiny-6","config":{"algorithm":"hybrid_aco","local_search":"none"}}),
        ("beta_nan",{"instance_id":"tiny-6","config":{"algorithm":"as","beta":"NaN"}}),
        ("beta_infinity",{"instance_id":"tiny-6","config":{"algorithm":"as","beta":"Infinity"}}),
        ("missing_algorithm",{"instance_id":"tiny-6","config":{}}),
    ]
    rows = []
    with TestClient(create_app(runs_dir=OUT/"invalid_runs"),raise_server_exceptions=False) as client:
        for name,payload in cases:
            response = client.post("/runs",json=payload)
            rows.append({"case":name,"status_code":response.status_code,"response_body":response.text})
    (OUT/"scientific_api_invalid.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(rows,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
