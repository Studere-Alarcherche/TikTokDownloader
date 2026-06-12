from commerce_one.core.db import connect, initialize_schema
from commerce_one.core.executor import TaskExecutor


def test_executor_records_successful_run_and_events(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        executor = TaskExecutor(conn)
        task_id = executor.create_task("fixture_import", {"file": "sample.csv"})

        run_id = executor.run_task(task_id, lambda run: {"rows": 3})

        run = conn.execute("select * from runs where id = ?", (run_id,)).fetchone()
        events = conn.execute(
            "select type from events where ref_kind = 'run' and ref_id = ? order by id",
            (run_id,),
        ).fetchall()

    assert run["status"] == "succeeded"
    assert run["result_summary_json"] == '{"rows":3}'
    assert [event["type"] for event in events] == ["run.started", "run.succeeded"]
