import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RunContext:
    task_id: int
    run_id: int
    attempt_no: int


class TaskExecutor:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def create_task(self, task_type: str, params: dict[str, Any]) -> int:
        cursor = self.conn.execute(
            """
            insert into tasks (task_type, params_json, status)
            values (?, ?, 'queued')
            """,
            (task_type, _json(params)),
        )
        self.conn.commit()
        return int(cursor.lastrowid)

    def emit_event(
        self,
        event_type: str,
        ref_kind: str,
        ref_id: int,
        payload: dict[str, Any] | None = None,
    ) -> int:
        cursor = self.conn.execute(
            """
            insert into events (type, ref_kind, ref_id, payload_json)
            values (?, ?, ?, ?)
            """,
            (event_type, ref_kind, ref_id, _json(payload or {})),
        )
        return int(cursor.lastrowid)

    def run_task(
        self,
        task_id: int,
        handler: Callable[[RunContext], dict[str, Any] | None],
    ) -> int:
        attempt_no = self._next_attempt_no(task_id)
        cursor = self.conn.execute(
            """
            insert into runs (task_id, attempt_no, status, started_at)
            values (?, ?, 'running', current_timestamp)
            """,
            (task_id, attempt_no),
        )
        run_id = int(cursor.lastrowid)
        self.conn.execute(
            "update tasks set status = 'running', latest_run_id = ? where id = ?",
            (run_id, task_id),
        )
        self.emit_event("run.started", "run", run_id, {"task_id": task_id})
        self.conn.commit()

        context = RunContext(task_id=task_id, run_id=run_id, attempt_no=attempt_no)
        try:
            result = handler(context) or {}
        except Exception as exc:
            self.conn.execute(
                """
                update runs
                set status = 'failed',
                    finished_at = current_timestamp,
                    error_message = ?
                where id = ?
                """,
                (str(exc), run_id),
            )
            self.conn.execute(
                "update tasks set status = 'queued' where id = ?",
                (task_id,),
            )
            self.emit_event("run.failed", "run", run_id, {"error": str(exc)})
            self.conn.commit()
            raise

        self.conn.execute(
            """
            update runs
            set status = 'succeeded',
                finished_at = current_timestamp,
                result_summary_json = ?
            where id = ?
            """,
            (_json(result), run_id),
        )
        self.conn.execute(
            "update tasks set status = 'queued' where id = ?",
            (task_id,),
        )
        self.emit_event("run.succeeded", "run", run_id, result)
        self.conn.commit()
        return run_id

    def _next_attempt_no(self, task_id: int) -> int:
        row = self.conn.execute(
            "select coalesce(max(attempt_no), 0) + 1 as attempt_no from runs where task_id = ?",
            (task_id,),
        ).fetchone()
        return int(row["attempt_no"])


def _json(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
