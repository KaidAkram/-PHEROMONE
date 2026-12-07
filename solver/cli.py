from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from solver.distances import parse_sol_text, parse_vrp_file
from solver.fixtures import _BUILTIN_BUILDERS, get_builtin_instance
from solver.runner import solve_instance
from solver.schemas import (
    SCHEMA_VERSION,
    BKSInfo,
    FleetPolicy,
    Instance,
    Provenance,
    RunConfig,
    RunResult,
    Solution,
)
from solver.validator import validate_solution


def _resolve_repo_instance(name: str) -> Instance:
    """Resolve builtin:<name> across solver fixtures, JSON fixtures, and CVRPLIB manifest."""
    if name in _BUILTIN_BUILDERS:
        return get_builtin_instance(name)

    repo_root = Path(__file__).resolve().parent.parent
    fixture_json = repo_root / "data" / "fixtures" / f"{name}.json"
    if fixture_json.is_file():
        return Instance.model_validate_json(fixture_json.read_text(encoding="utf-8"))

    manifest_path = repo_root / "data" / "manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("instances", []):
            if entry.get("id") == name:
                return parse_vrp_file(
                    repo_root / entry["path"],
                    instance_id=name,
                    source="cvrplib",
                    provenance=Provenance(
                        url=entry.get("source_url"),
                        sha256=entry.get("sha256"),
                        license=entry.get("license"),
                        snapshot_date=entry.get("bks_snapshot_date"),
                        fleet_policy_source=entry.get("fleet_convention"),
                    ),
                    fleet_policy=FleetPolicy(
                        mode=entry["fleet_policy"]["mode"],
                        max_vehicles=entry["fleet_policy"]["max_vehicles"],
                    ),
                    bks=BKSInfo(
                        cost=entry.get("bks_cost"),
                        min_vehicles=entry.get("bks_min_vehicles"),
                        proven_optimal=bool(entry.get("proven_optimal", False)),
                        comparable=bool(entry.get("comparable", True)),
                        source=entry.get("bks_source"),
                    ),
                )

    return get_builtin_instance(name)


def load_instance_arg(
    spec: str,
    *,
    fleet_mode: str | None = None,
    max_vehicles: int | None = None,
) -> Instance:
    if spec.startswith("builtin:"):
        inst = _resolve_repo_instance(spec.split(":", 1)[1])
    else:
        p = Path(spec)
        if not p.exists():
            raise FileNotFoundError(f"Instance path not found: {spec}")
        if p.suffix.lower() == ".json":
            inst = Instance.model_validate_json(p.read_text(encoding="utf-8"))
        else:
            inst = parse_vrp_file(p)

    if fleet_mode is not None:
        policy = FleetPolicy(
            mode=fleet_mode,  # type: ignore[arg-type]
            max_vehicles=max_vehicles if fleet_mode != "unrestricted" else None,
        )
        inst = inst.model_copy(update={"fleet_policy": policy})
    elif max_vehicles is not None:
        inst = inst.model_copy(
            update={"fleet_policy": FleetPolicy(mode="fixed_max", max_vehicles=max_vehicles)}
        )
    return inst


def _write_json_output(data: Any, out_path: str | None) -> None:
    text = json.dumps(data, indent=2)
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


def _cmd_solve(args: argparse.Namespace) -> int:
    inst = load_instance_arg(
        args.instance,
        fleet_mode=args.fleet_mode,
        max_vehicles=args.max_vehicles,
    )
    cfg_kwargs: dict[str, Any] = {
        "instance_id": inst.id,
        "algorithm": args.algorithm,
        "seed": args.seed,
        "ants": args.ants,
        "iterations": args.iterations,
        "alpha": args.alpha,
        "beta": args.beta,
        "rho": args.rho,
        "q0": args.q0,
        "xi": args.xi,
        "telemetry_mode": args.telemetry,
        "allow_generalized_alpha": args.allow_generalized_alpha,
        "aco_variant": args.aco_variant,
    }
    if args.local_search is not None:
        cfg_kwargs["local_search"] = args.local_search
    if args.candidate_list_size is not None:
        cfg_kwargs["candidate_list_size"] = args.candidate_list_size
    if args.time_budget is not None:
        cfg_kwargs["time_budget_sec"] = args.time_budget
    for field in ("tau0", "tau_min", "tau_max", "mmas_p_best", "ls_top_k", "stagnation_restart_limit"):
        value = getattr(args, field)
        if value is not None:
            cfg_kwargs[field] = value

    cfg = RunConfig(**cfg_kwargs)
    result, events = solve_instance(inst, cfg)
    payload: dict[str, Any] = result.model_dump()
    if args.include_events:
        payload["events"] = [e.model_dump() for e in events]
    _write_json_output(payload, args.out)
    return 0 if result.status in ("feasible", "no_feasible_found", "proven_infeasible") else 1


def _cmd_validate(args: argparse.Namespace) -> int:
    inst = load_instance_arg(
        args.instance,
        fleet_mode=args.fleet_mode,
        max_vehicles=args.max_vehicles,
    )
    sol_path = Path(args.solution)
    if not sol_path.exists():
        raise FileNotFoundError(f"Solution path not found: {args.solution}")

    raw_text = sol_path.read_text(encoding="utf-8")
    claimed_cost: float | None = None
    routes: list[list[int]]

    if sol_path.suffix.lower() == ".json":
        obj = json.loads(raw_text)
        if isinstance(obj, list):
            routes = [[int(x) for x in r] for r in obj]
        elif isinstance(obj, dict) and "best_solution" in obj:
            rr = RunResult.model_validate(obj)
            if rr.best_solution is None:
                routes = []
            else:
                routes = [r.stops for r in rr.best_solution.routes]
                claimed_cost = rr.best_solution.cost
        elif isinstance(obj, dict) and "routes" in obj:
            if obj["routes"] and isinstance(obj["routes"][0], dict):
                sol_obj = Solution.model_validate(obj)
                routes = [r.stops for r in sol_obj.routes]
                claimed_cost = sol_obj.cost
            else:
                routes = [[int(x) for x in r] for r in obj["routes"]]
                claimed_cost = float(obj["cost"]) if obj.get("cost") is not None else None
        else:
            raise ValueError("Unsupported JSON structure for --solution")
    else:
        parsed_routes, claimed_cost = parse_sol_text(raw_text, inst, indexing=args.indexing)
        routes = [[int(x) for x in r] for r in parsed_routes]

    report, sol = validate_solution(inst, routes, claimed_cost=claimed_cost)
    out = {
        "instance_id": inst.id,
        "validation": report.model_dump(),
        "solution": sol.model_dump() if sol is not None else None,
    }
    _write_json_output(out, args.out)
    return 0 if report.valid else 2


def _cmd_benchmark(args: argparse.Namespace) -> int:
    inst_specs: list[str] = []
    for item in args.instance:
        inst_specs.extend([s.strip() for s in item.split(",") if s.strip()])
    algos = [a.strip() for a in args.algorithms.split(",") if a.strip()]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    rows: list[dict[str, Any]] = []
    for spec in inst_specs:
        inst = load_instance_arg(
            spec,
            fleet_mode=args.fleet_mode,
            max_vehicles=args.max_vehicles,
        )
        for algo in algos:
            algo_seeds = [seeds[0]] if algo in ("nearest_neighbor", "clarke_wright", "exact_dp") else seeds
            for seed in algo_seeds:
                cfg_kwargs: dict[str, Any] = {
                    "instance_id": inst.id,
                    "algorithm": algo,
                    "seed": seed,
                    "ants": args.ants,
                    "iterations": args.iterations,
                    "telemetry_mode": args.telemetry,
                }
                if args.local_search is not None:
                    cfg_kwargs["local_search"] = args.local_search
                cfg = RunConfig(**cfg_kwargs)
                res, _ = solve_instance(inst, cfg)
                rows.append(
                    {
                        "instance_id": inst.id,
                        "n_customers": inst.n_customers,
                        "algorithm": algo,
                        "seed": seed,
                        "status": res.status,
                        "valid": res.validation.valid,
                        "cost": res.best_solution.cost if res.best_solution else None,
                        "vehicle_count": res.best_solution.vehicle_count if res.best_solution else None,
                        "evaluations": res.metrics.evaluations,
                        "elapsed_ms": round(res.metrics.elapsed_ms, 3),
                        "gap_to_bks_pct": res.metrics.gap_to_bks_pct,
                    }
                )

    if args.out and Path(args.out).suffix.lower() == ".csv":
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(rows[0].keys()) if rows else []
        with p.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
    else:
        _write_json_output({"schema_version": SCHEMA_VERSION, "runs": rows}, args.out)
    return 0


def _cmd_replay_export(args: argparse.Namespace) -> int:
    inst = load_instance_arg(
        args.instance,
        fleet_mode=args.fleet_mode,
        max_vehicles=args.max_vehicles,
    )
    cfg_kwargs: dict[str, Any] = {
        "instance_id": inst.id,
        "algorithm": args.algorithm,
        "seed": args.seed,
        "ants": args.ants,
        "iterations": args.iterations,
        "alpha": args.alpha,
        "beta": args.beta,
        "rho": args.rho,
        "q0": args.q0,
        "xi": args.xi,
        "telemetry_mode": args.telemetry,
        "allow_generalized_alpha": args.allow_generalized_alpha,
        "aco_variant": args.aco_variant,
    }
    if args.local_search is not None:
        cfg_kwargs["local_search"] = args.local_search
    if args.candidate_list_size is not None:
        cfg_kwargs["candidate_list_size"] = args.candidate_list_size
    if args.time_budget is not None:
        cfg_kwargs["time_budget_sec"] = args.time_budget
    for field in ("tau0", "tau_min", "tau_max", "mmas_p_best", "ls_top_k", "stagnation_restart_limit"):
        value = getattr(args, field)
        if value is not None:
            cfg_kwargs[field] = value
    cfg = RunConfig(**cfg_kwargs)
    result, events = solve_instance(inst, cfg)
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "instance": inst.model_dump(),
        "result": result.model_dump(),
        "events": [e.model_dump() for e in events],
    }
    _write_json_output(bundle, args.out)
    return 0 if result.status in ("feasible", "no_feasible_found", "proven_infeasible") else 1


def _add_common_solve_args(parser: argparse.ArgumentParser, default_telemetry: str) -> None:
    parser.add_argument("--instance", required=True, help=".vrp/.json path or builtin:<name>")
    parser.add_argument(
        "--algorithm",
        default="acs",
        choices=["nearest_neighbor", "clarke_wright", "as", "acs", "mmas", "hybrid_aco", "exact_dp"],
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--ants", type=int, default=16)
    parser.add_argument("--iterations", type=int, default=60)
    parser.add_argument("--time-budget", type=float, default=None)
    parser.add_argument("--alpha", type=float, default=1.0)
    parser.add_argument("--beta", type=float, default=2.5)
    parser.add_argument("--rho", type=float, default=0.1)
    parser.add_argument("--q0", type=float, default=0.9)
    parser.add_argument("--xi", type=float, default=0.1)
    parser.add_argument(
        "--local-search",
        default=None,
        choices=["none", "2opt", "2opt_relocate", "2opt_relocate_swap", "2opt_relocate_swap_star"],
    )
    parser.add_argument("--candidate-list-size", type=int, default=None)
    parser.add_argument("--allow-generalized-alpha", action="store_true")
    parser.add_argument("--aco-variant", default="acs", choices=["acs", "as", "mmas"])
    parser.add_argument("--tau0", type=float, default=None)
    parser.add_argument("--tau-min", type=float, default=None)
    parser.add_argument("--tau-max", type=float, default=None)
    parser.add_argument("--mmas-p-best", type=float, default=None)
    parser.add_argument("--ls-top-k", type=int, default=None)
    parser.add_argument("--stagnation-restart-limit", type=int, default=None)
    parser.add_argument(
        "--telemetry",
        default=default_telemetry,
        choices=["teaching", "benchmark"],
    )
    parser.add_argument(
        "--fleet-mode",
        default=None,
        choices=["unrestricted", "fixed_max", "min_fleet_check"],
    )
    parser.add_argument("--max-vehicles", type=int, default=None)
    parser.add_argument("--out", default=None)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m solver.cli",
        description="PHEROMONE CVRP Pure-Python Scientific Solver CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_solve = sub.add_parser("solve", help="Solve a CVRP instance")
    _add_common_solve_args(p_solve, default_telemetry="benchmark")
    p_solve.add_argument("--include-events", action="store_true")
    p_solve.set_defaults(func=_cmd_solve)

    p_val = sub.add_parser("validate", help="Validate a CVRP solution (.sol or .json)")
    p_val.add_argument("--instance", required=True, help=".vrp/.json path or builtin:<name>")
    p_val.add_argument("--solution", required=True, help=".sol or .json solution file")
    p_val.add_argument(
        "--indexing",
        default="auto",
        choices=["auto", "internal_1_to_n", "original_id"],
    )
    p_val.add_argument(
        "--fleet-mode",
        default=None,
        choices=["unrestricted", "fixed_max", "min_fleet_check"],
    )
    p_val.add_argument("--max-vehicles", type=int, default=None)
    p_val.add_argument("--out", default=None)
    p_val.set_defaults(func=_cmd_validate)

    p_bench = sub.add_parser("benchmark", help="Run multi-algorithm/multi-seed benchmark")
    p_bench.add_argument(
        "--instance",
        required=True,
        action="append",
        help="Instance path(s) or builtin:<name> (repeatable or comma-separated)",
    )
    p_bench.add_argument(
        "--algorithms",
        default="nearest_neighbor,clarke_wright,as,acs,hybrid_aco",
    )
    p_bench.add_argument("--seeds", default="1,2,3")
    p_bench.add_argument("--ants", type=int, default=16)
    p_bench.add_argument("--iterations", type=int, default=30)
    p_bench.add_argument(
        "--local-search",
        default=None,
        choices=["none", "2opt", "2opt_relocate", "2opt_relocate_swap", "2opt_relocate_swap_star"],
    )
    p_bench.add_argument("--telemetry", default="benchmark", choices=["teaching", "benchmark"])
    p_bench.add_argument(
        "--fleet-mode",
        default=None,
        choices=["unrestricted", "fixed_max", "min_fleet_check"],
    )
    p_bench.add_argument("--max-vehicles", type=int, default=None)
    p_bench.add_argument("--out", default=None)
    p_bench.set_defaults(func=_cmd_benchmark)

    p_rep = sub.add_parser("replay-export", help="Solve and export full replay JSON bundle")
    _add_common_solve_args(p_rep, default_telemetry="teaching")
    p_rep.set_defaults(func=_cmd_replay_export)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
