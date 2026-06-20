from commerce_one.core.db import connect, initialize_schema
from commerce_one.commerce_os.agents import detect_agents
from commerce_one.commerce_os.dashboard import build_dashboard_entry
from commerce_one.commerce_os.mart import build_commerce_mart_rows
from commerce_one.commerce_os.metrics import metric_by_id


def test_commerce_os_mvp_surfaces_are_importable_and_coherent(tmp_path):
    conn = connect(tmp_path / "commerce-os.sqlite3")
    initialize_schema(conn)

    entry = build_dashboard_entry()

    assert metric_by_id("contribution_profit") is not None
    assert "commerce_mart" in entry["database_tables"]
    assert build_commerce_mart_rows(conn) == []
    assert detect_agents(path_env="") == []
