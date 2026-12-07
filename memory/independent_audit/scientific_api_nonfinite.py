"""Transport-level confirmation of accepted nonfinite scientific configuration."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
OUT = Path(__file__).parent
os.environ["PHEROMONE_RUNS_DIR"] = str(OUT / "nonfinite_runs")

from api.main import create_app
from fastapi.testclient import TestClient


def main():
    report = {}
    with TestClient(create_app(runs_dir=OUT/"nonfinite_runs"),raise_server_exceptions=False) as client:
        resp = client.post("/runs",json={"instance_id":"tiny-6","config":{"algorithm":"as","ants":2,"iterations":1,"tau0":"Infinity"}})
        report["create_status"] = resp.status_code
        report["create_body"] = resp.json()
        rid = resp.json()["run_id"]
        for _ in range(100):
            status = client.get(f"/runs/{rid}")
            if status.status_code==500 or status.json().get("done"):
                break
            time.sleep(.1)
        result = client.get(f"/runs/{rid}/result")
        export = client.get(f"/runs/{rid}/export")
        report.update(result_status=result.status_code,result_body=result.text,export_status=export.status_code,export_contains_infinity="Infinity" in export.text)
        try:
            json.loads(export.text,parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"Nonstandard JSON constant: {value}")))
            report["export_standard_json"] = True
        except ValueError as exc:
            report["export_standard_json"] = False
            report["export_parse_error"] = str(exc)
    (OUT/"scientific_api_nonfinite.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
