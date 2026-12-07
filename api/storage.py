from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
import threading
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

TERMINAL_STATUSES = {
    "feasible",
    "no_feasible_found",
    "invalid_input",
    "proven_infeasible",
    "cancelled",
    "error",
}


def sanitize_run_id(run_id: str) -> str:
    """Validate and canonicalize a UUID string; reject path traversal or non-UUID inputs."""
    if not isinstance(run_id, str) or not _UUID_RE.match(run_id):
        raise ValueError(f"Invalid run_id format (expected canonical UUID): {run_id!r}")
    try:
        parsed = uuid.UUID(run_id)
    except ValueError as exc:
        raise ValueError(f"Invalid run_id UUID: {run_id!r}") from exc
    return str(parsed)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class RunStorage:
    """Local SQLite metadata store + atomic JSON run/trace persistence with bounded retention."""

    def __init__(
        self,
        runs_dir: str | Path | None = None,
        *,
        max_runs: int = 100,
    ) -> None:
        default_dir = os.environ.get("PHEROMONE_RUNS_DIR", "artifacts/runs")
        self.runs_dir = Path(runs_dir or default_dir).resolve()
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.runs_dir / "pheromone.db"
        self.max_runs = max(1, int(max_runs))
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=DELETE;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS runs (
                        run_id TEXT PRIMARY KEY,
                        instance_id TEXT NOT NULL,
                        algorithm TEXT NOT NULL,
                        status TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        config_json TEXT NOT NULL,
                        result_summary_json TEXT,
                        detail_downsampled INTEGER NOT NULL DEFAULT 0,
                        event_count INTEGER NOT NULL DEFAULT 0,
                        trace_file TEXT,
                        error_message TEXT
                    );
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at DESC);"
                )

    def _safe_bundle_path(self, run_id: str) -> Path:
        clean_id = sanitize_run_id(run_id)
        candidate = (self.runs_dir / f"{clean_id}.json").resolve()
        if candidate.parent != self.runs_dir:
            raise ValueError("Resolved trace path escapes runs directory")
        return candidate

    def create_run(
        self,
        *,
        run_id: str,
        instance_id: str,
        algorithm: str,
        config: dict[str, Any],
        status: str = "queued",
    ) -> None:
        clean_id = sanitize_run_id(run_id)
        now = _utc_now_iso()
        with self._lock:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    """
                    INSERT INTO runs (
                        run_id, instance_id, algorithm, status, created_at, updated_at,
                        config_json, result_summary_json, detail_downsampled, event_count,
                        trace_file, error_message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 0, 0, NULL, NULL)
                    """,
                    (
                        clean_id,
                        instance_id,
                        algorithm,
                        status,
                        now,
                        now,
                        json.dumps(config, separators=(",", ":")),
                    ),
                )

    def update_status(
        self,
        run_id: str,
        status: str,
        *,
        error_message: str | None = None,
    ) -> None:
        clean_id = sanitize_run_id(run_id)
        now = _utc_now_iso()
        with self._lock:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    """
                    UPDATE runs
                    SET status = ?, updated_at = ?, error_message = COALESCE(?, error_message)
                    WHERE run_id = ?
                    """,
                    (status, now, error_message, clean_id),
                )

    def save_completed_run(
        self,
        *,
        run_id: str,
        instance: dict[str, Any],
        config: dict[str, Any],
        result: dict[str, Any],
        events: list[dict[str, Any]],
        detail_downsampled: bool,
    ) -> None:
        clean_id = sanitize_run_id(run_id)
        target_path = self._safe_bundle_path(clean_id)
        bundle = {
            "schema_version": "1.0",
            "run_id": clean_id,
            "saved_at": _utc_now_iso(),
            "detail_downsampled": bool(detail_downsampled),
            "instance": instance,
            "config": config,
            "result": result,
            "events": events,
        }
        payload_bytes = json.dumps(bundle, separators=(",", ":")).encode("utf-8")

        # Atomic temp-write-then-rename inside self.runs_dir
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.runs_dir),
            prefix=f".{clean_id}.",
            suffix=".tmp",
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload_bytes)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, target_path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

        summary = {
            "run_id": clean_id,
            "status": result.get("status"),
            "instance_id": result.get("instance_id"),
            "validation": result.get("validation"),
            "best_solution": result.get("best_solution"),
            "metrics": result.get("metrics"),
            "error_message": result.get("error_message"),
        }
        now = _utc_now_iso()
        with self._lock:
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    """
                    UPDATE runs
                    SET status = ?,
                        updated_at = ?,
                        result_summary_json = ?,
                        detail_downsampled = ?,
                        event_count = ?,
                        trace_file = ?,
                        error_message = ?
                    WHERE run_id = ?
                    """,
                    (
                        str(result.get("status", "error")),
                        now,
                        json.dumps(summary, separators=(",", ":")),
                        1 if detail_downsampled else 0,
                        len(events),
                        target_path.name,
                        result.get("error_message"),
                        clean_id,
                    ),
                )
            self._enforce_retention_locked()

    def _enforce_retention_locked(self) -> None:
        with closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM runs").fetchone()
            total = int(row["cnt"]) if row else 0
            if total <= self.max_runs:
                return
            excess = total - self.max_runs
            placeholders = ",".join("?" for _ in TERMINAL_STATUSES)
            old_rows = conn.execute(
                f"""
                SELECT run_id, trace_file
                FROM runs
                WHERE status IN ({placeholders})
                ORDER BY created_at ASC
                LIMIT ?
                """,
                (*sorted(TERMINAL_STATUSES), excess),
            ).fetchall()
            for r in old_rows:
                rid = str(r["run_id"])
                conn.execute("DELETE FROM runs WHERE run_id = ?", (rid,))
                try:
                    bundle_path = self._safe_bundle_path(rid)
                    bundle_path.unlink(missing_ok=True)
                except ValueError:
                    pass

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        clean_id = sanitize_run_id(run_id)
        with self._lock:
            with closing(self._connect()) as conn, conn:
                row = conn.execute(
                    "SELECT * FROM runs WHERE run_id = ?", (clean_id,)
                ).fetchone()
        if row is None:
            return None
        return {
            "run_id": row["run_id"],
            "instance_id": row["instance_id"],
            "algorithm": row["algorithm"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "config": json.loads(row["config_json"]),
            "result_summary": (
                json.loads(row["result_summary_json"])
                if row["result_summary_json"]
                else None
            ),
            "detail_downsampled": bool(row["detail_downsampled"]),
            "event_count": int(row["event_count"]),
            "error_message": row["error_message"],
        }

    def load_bundle(self, run_id: str) -> dict[str, Any] | None:
        clean_id = sanitize_run_id(run_id)
        path = self._safe_bundle_path(clean_id)
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def list_runs(self, limit: int = 50) -> list[dict[str, Any]]:
        capped = max(1, min(int(limit), 200))
        with self._lock:
            with closing(self._connect()) as conn, conn:
                rows = conn.execute(
                    """
                    SELECT run_id, instance_id, algorithm, status, created_at, updated_at,
                           detail_downsampled, event_count, error_message, result_summary_json
                    FROM runs
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (capped,),
                ).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            summary = (
                json.loads(row["result_summary_json"])
                if row["result_summary_json"]
                else None
            )
            best_sol = summary.get("best_solution") if isinstance(summary, dict) else None
            out.append(
                {
                    "run_id": row["run_id"],
                    "instance_id": row["instance_id"],
                    "algorithm": row["algorithm"],
                    "status": row["status"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "detail_downsampled": bool(row["detail_downsampled"]),
                    "event_count": int(row["event_count"]),
                    "best_cost": best_sol.get("cost") if isinstance(best_sol, dict) else None,
                    "vehicle_count": (
                        best_sol.get("vehicle_count") if isinstance(best_sol, dict) else None
                    ),
                    "error_message": row["error_message"],
                }
            )
        return out
