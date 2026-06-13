from commerce_one.core.db import connect, initialize_schema
from commerce_one.core.executor import TaskExecutor
from commerce_one.dashboard.summary import build_dashboard_summary
from commerce_one.importers.delimited import import_delimited_text
from commerce_one.promotion.market import promote_market_rows


def test_build_dashboard_summary_reports_fact_store_counts(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = (
        "商品标题,店铺名,展示价,销量,商品链接\n"
        "烧烤纸 42克 500张,纸品店,12.8,100+,https://example.com/a\n"
    )

    with connect(db_path) as conn:
        initialize_schema(conn)
        executor = TaskExecutor(conn)
        task_id = executor.create_task("fixture_import", {"source": "market.csv"})
        executor.run_task(task_id, lambda _run: {"rows": 1})
        import_delimited_text(
            conn,
            source_name="market.csv",
            text=text,
            data_kind="market",
        )
        promote_market_rows(conn, source_name="market.csv")

        summary = build_dashboard_summary(conn)

    assert summary.as_dict() == {
        "counts": {
            "tasks": 1,
            "runs": 1,
            "events": 2,
            "staging_rows": 1,
            "product_snapshots": 1,
            "backend_metrics": 0,
            "sku_snapshots": 0,
        },
        "recent_products": [
            {
                "title": "烧烤纸 42克 500张",
                "shop_name": "纸品店",
                "display_price": "12.8",
                "sales_text": "100+",
            }
        ],
    }
