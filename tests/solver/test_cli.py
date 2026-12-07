from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from solver.cli import main as cli_main


def test_cli_solve_validate_benchmark_and_replay_export() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        _run_cli_checks(tmp_path)


def test_cli_mmas_and_elite_replay_preserve_configuration() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        output = Path(tmp_dir) / "mmas.json"
        assert cli_main([
            "solve", "--instance", "builtin:tiny-6", "--algorithm", "mmas",
            "--ants", "2", "--iterations", "3", "--out", str(output),
        ]) == 0
        assert json.loads(output.read_text())["validation"]["valid"] is True
        assert cli_main([
            "replay-export", "--instance", "builtin:tiny-6",
            "--algorithm", "hybrid_aco", "--aco-variant", "mmas",
            "--local-search", "2opt_relocate_swap_star", "--ls-top-k", "2",
            "--candidate-list-size", "3", "--tau-min", "0.0001",
            "--tau-max", "0.05", "--mmas-p-best", "0.1",
            "--stagnation-restart-limit", "2", "--ants", "3",
            "--iterations", "3", "--out", str(output),
        ]) == 0
        bundle = json.loads(output.read_text())
        config = bundle["result"]["config"]
        assert bundle["result"]["validation"]["valid"] is True
        assert config["aco_variant"] == "mmas"
        assert config["local_search"] == "2opt_relocate_swap_star"
        assert config["ls_top_k"] == 2
        assert config["candidate_list_size"] == 3
        assert config["tau_min"] == 0.0001
        assert config["tau_max"] == 0.05
        assert config["mmas_p_best"] == 0.1
        assert config["stagnation_restart_limit"] == 2


def _run_cli_checks(tmp_path: Path) -> None:
    solve_out = tmp_path / "solve.json"
    rc = cli_main(
        [
            "solve",
            "--instance",
            "builtin:worked-6",
            "--algorithm",
            "acs",
            "--seed",
            "42",
            "--ants",
            "6",
            "--iterations",
            "5",
            "--telemetry",
            "teaching",
            "--out",
            str(solve_out),
        ]
    )
    assert rc == 0
    solve_data = json.loads(solve_out.read_text(encoding="utf-8"))
    assert solve_data["status"] == "feasible"
    assert solve_data["validation"]["valid"] is True

    # Validate returned RunResult JSON -> exit 0
    val_out = tmp_path / "val.json"
    rc_val = cli_main(
        [
            "validate",
            "--instance",
            "builtin:worked-6",
            "--solution",
            str(solve_out),
            "--out",
            str(val_out),
        ]
    )
    assert rc_val == 0
    assert json.loads(val_out.read_text(encoding="utf-8"))["validation"]["valid"] is True

    # Invalid .sol file -> exit 2
    bad_sol = tmp_path / "bad.sol"
    bad_sol.write_text("Route #1: 1 2 3\nRoute #2: 4 5\nCost 10\n", encoding="utf-8")
    rc_bad = cli_main(
        [
            "validate",
            "--instance",
            "builtin:worked-6",
            "--solution",
            str(bad_sol),
        ]
    )
    assert rc_bad == 2

    # Benchmark CSV export
    bench_csv = tmp_path / "bench.csv"
    rc_bench = cli_main(
        [
            "benchmark",
            "--instance",
            "builtin:worked-6",
            "--algorithms",
            "nearest_neighbor,clarke_wright,acs",
            "--seeds",
            "1,2",
            "--ants",
            "4",
            "--iterations",
            "4",
            "--out",
            str(bench_csv),
        ]
    )
    assert rc_bench == 0
    with bench_csv.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 4  # NN (1) + CW (1) + ACS (2 seeds)

    # Replay export bundle
    replay_out = tmp_path / "replay.json"
    rc_rep = cli_main(
        [
            "replay-export",
            "--instance",
            "builtin:worked-6",
            "--algorithm",
            "hybrid_aco",
            "--seed",
            "7",
            "--ants",
            "4",
            "--iterations",
            "4",
            "--telemetry",
            "teaching",
            "--out",
            str(replay_out),
        ]
    )
    assert rc_rep == 0
    bundle = json.loads(replay_out.read_text(encoding="utf-8"))
    assert bundle["schema_version"] == "1.0"
    assert bundle["result"]["status"] == "feasible"
    assert len(bundle["events"]) > 5

    # Subprocess module execution smoke test: python -m solver.cli ...
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "solver.cli",
            "solve",
            "--instance",
            "builtin:single-1",
            "--algorithm",
            "exact_dp",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    parsed = json.loads(proc.stdout)
    assert parsed["status"] == "feasible"
    assert parsed["best_solution"]["cost"] == 10.0

    # Documented repo fixture and CVRPLIB aliases via builtin:<id>
    for builtin_id, algo, expected_cost in (
        ("builtin:tiny-6", "exact_dp", 59.0),
        ("builtin:E-n13-k4", "clarke_wright", 275.0),
    ):
        alias_out = tmp_path / f"{builtin_id.replace(':', '_')}.json"
        rc_alias = cli_main(
            [
                "solve",
                "--instance",
                builtin_id,
                "--algorithm",
                algo,
                "--out",
                str(alias_out),
            ]
        )
        assert rc_alias == 0
        alias_data = json.loads(alias_out.read_text(encoding="utf-8"))
        assert alias_data["status"] == "feasible"
        assert alias_data["best_solution"]["cost"] == expected_cost
