from commerce_one.core.db import connect, initialize_schema


def table_names(conn):
    rows = conn.execute(
        "select name from sqlite_master where type = 'table' order by name"
    ).fetchall()
    return {row["name"] for row in rows}


def test_initialize_schema_creates_commerce_os_tables(tmp_path):
    conn = connect(tmp_path / "commerce-os.sqlite3")

    initialize_schema(conn)

    assert {
        "commerce_stores",
        "commerce_listings",
        "commerce_skus",
        "commerce_orders",
        "commerce_refunds",
        "commerce_ads_spend",
        "commerce_sku_costs",
        "commerce_inventory",
        "commerce_competitors",
        "commerce_market_signals",
        "commerce_source_imports",
        "commerce_metric_dictionary",
        "commerce_agent_tasks",
        "commerce_confirmation_actions",
        "commerce_report_candidates",
    }.issubset(table_names(conn))
