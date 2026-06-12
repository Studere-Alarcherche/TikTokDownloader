from commerce_one.core.db import connect, initialize_schema


def test_initialize_schema_creates_core_tables(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    table_names = {row["name"] for row in rows}
    assert {"tasks", "runs", "events", "raw_assets", "staging_rows"} <= table_names
