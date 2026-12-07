from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from solver.distances import parse_vrp_file
from solver.fixtures import _BUILTIN_BUILDERS, get_builtin_instance
from solver.schemas import BKSInfo, FleetPolicy, Instance, Provenance

_ALLOWED_PROVENANCE_KEYS = {
    "url",
    "sha256",
    "license",
    "snapshot_date",
    "fleet_policy_source",
}


def sanitize_instance_payload(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize fixture metadata so strict Instance validation accepts repository fixtures cleanly."""
    data = json.loads(json.dumps(raw))
    if isinstance(data.get("provenance"), dict):
        data["provenance"] = {
            k: v for k, v in data["provenance"].items() if k in _ALLOWED_PROVENANCE_KEYS
        }
    if isinstance(data.get("bks"), dict):
        if data["bks"].get("min_vehicles") == 0:
            data["bks"]["min_vehicles"] = None
    return data


def _extract_notes(raw: dict[str, Any]) -> str | None:
    prov = raw.get("provenance")
    if isinstance(prov, dict) and isinstance(prov.get("notes"), str):
        return prov["notes"]
    return None


class InstanceRegistry:
    """Discovers verified CVRPLIB instances, JSON fixtures, and solver built-in fixtures."""

    def __init__(self, data_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir or "data").resolve()
        self.root_dir = self.data_dir.parent

    def _summarize(
        self,
        inst: Instance,
        *,
        notes: str | None = None,
        category: str = "fixture",
    ) -> dict[str, Any]:
        total_demand = float(sum(n.demand for n in inst.nodes[1:]))
        lb_k = int(math.ceil(total_demand / inst.capacity)) if inst.capacity > 0 and total_demand > 0 else 0
        return {
            "id": inst.id,
            "name": inst.name,
            "category": category,
            "source": inst.source,
            "edge_weight_type": inst.edge_weight_type,
            "objective_unit": inst.objective_unit,
            "customer_count": inst.n_customers,
            "total_nodes": inst.n_nodes,
            "capacity": inst.capacity,
            "total_demand": total_demand,
            "capacity_lower_bound_k": lb_k,
            "fleet_policy": inst.fleet_policy.model_dump(),
            "bks": inst.bks.model_dump(),
            "comparable": inst.bks.comparable,
            "provenance": inst.provenance.model_dump(),
            "notes": notes,
        }

    def list_instances(self) -> list[dict[str, Any]]:
        summaries: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        # 1. JSON fixtures in data/fixtures/*.json
        fixtures_dir = self.data_dir / "fixtures"
        if fixtures_dir.is_dir():
            for path in sorted(fixtures_dir.glob("*.json")):
                raw = json.loads(path.read_text(encoding="utf-8"))
                notes = _extract_notes(raw)
                inst = Instance.model_validate(sanitize_instance_payload(raw))
                if inst.id not in seen_ids:
                    seen_ids.add(inst.id)
                    summaries.append(
                        self._summarize(
                            inst,
                            notes=notes,
                            category="stress" if inst.id.startswith("stress-") else "fixture",
                        )
                    )

        # 2. CVRPLIB manifest instances in data/manifest.json
        manifest_path = self.data_dir / "manifest.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for entry in manifest.get("instances", []):
                iid = str(entry["id"])
                if iid in seen_ids:
                    continue
                seen_ids.add(iid)
                summaries.append(
                    {
                        "id": iid,
                        "name": iid,
                        "category": "cvrplib",
                        "source": "cvrplib",
                        "edge_weight_type": entry.get("edge_weight_type", "EUC_2D"),
                        "objective_unit": "integer_tsplib",
                        "customer_count": int(entry["customer_count"]),
                        "total_nodes": int(entry["total_nodes"]),
                        "capacity": float(entry["capacity"]),
                        "total_demand": float(entry.get("total_demand", 0.0)),
                        "capacity_lower_bound_k": int(entry.get("capacity_lower_bound_k", 0)),
                        "fleet_policy": entry.get("fleet_policy", {"mode": "unrestricted", "max_vehicles": None}),
                        "bks": {
                            "cost": entry.get("bks_cost"),
                            "min_vehicles": entry.get("bks_min_vehicles"),
                            "proven_optimal": bool(entry.get("proven_optimal", False)),
                            "comparable": bool(entry.get("comparable", True)),
                            "source": entry.get("bks_source"),
                        },
                        "comparable": bool(entry.get("comparable", True)),
                        "provenance": {
                            "url": entry.get("source_url"),
                            "sha256": entry.get("sha256"),
                            "license": entry.get("license"),
                            "snapshot_date": entry.get("bks_snapshot_date"),
                            "fleet_policy_source": entry.get("fleet_convention"),
                        },
                        "notes": entry.get("notes"),
                    }
                )

        # 3. Built-in programmatic fixtures from solver.fixtures
        for key in sorted(_BUILTIN_BUILDERS):
            inst = get_builtin_instance(key)
            if inst.id not in seen_ids:
                seen_ids.add(inst.id)
                summaries.append(
                    self._summarize(
                        inst,
                        notes=f"Built-in solver fixture ({key})",
                        category="builtin",
                    )
                )

        return summaries

    def get_instance(self, instance_id: str) -> Instance | None:
        # 1. Check JSON fixtures
        fixtures_dir = self.data_dir / "fixtures"
        if fixtures_dir.is_dir():
            for path in sorted(fixtures_dir.glob("*.json")):
                raw = json.loads(path.read_text(encoding="utf-8"))
                if raw.get("id") == instance_id or path.stem == instance_id:
                    return Instance.model_validate(sanitize_instance_payload(raw))

        # 2. Check CVRPLIB manifest (.vrp)
        manifest_path = self.data_dir / "manifest.json"
        if manifest_path.is_file():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for entry in manifest.get("instances", []):
                if entry.get("id") == instance_id:
                    rel_path = Path(entry["path"])
                    vrp_path = (self.root_dir / rel_path).resolve()
                    if not vrp_path.is_file():
                        vrp_path = (self.data_dir / "cvrplib" / rel_path.name).resolve()
                    if not vrp_path.is_file():
                        raise FileNotFoundError(f"CVRPLIB file missing for {instance_id}: {vrp_path}")
                    return parse_vrp_file(
                        vrp_path,
                        instance_id=entry["id"],
                        source="cvrplib",
                        provenance=Provenance(
                            url=entry.get("source_url"),
                            sha256=entry.get("sha256"),
                            license=entry.get("license"),
                            snapshot_date=entry.get("bks_snapshot_date"),
                            fleet_policy_source=entry.get("fleet_convention"),
                        ),
                        fleet_policy=FleetPolicy.model_validate(entry.get("fleet_policy", {})),
                        bks=BKSInfo(
                            cost=entry.get("bks_cost"),
                            min_vehicles=entry.get("bks_min_vehicles"),
                            proven_optimal=bool(entry.get("proven_optimal", False)),
                            comparable=bool(entry.get("comparable", True)),
                            source=entry.get("bks_source"),
                        ),
                    )

        # 3. Check built-in fixtures (either by builtin key or instance.id)
        if instance_id in _BUILTIN_BUILDERS:
            return get_builtin_instance(instance_id)
        for key in _BUILTIN_BUILDERS:
            inst = get_builtin_instance(key)
            if inst.id == instance_id:
                return inst

        return None
