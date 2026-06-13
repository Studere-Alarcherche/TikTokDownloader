from commerce_one.core.db import connect, initialize_schema
from commerce_one.importers.delimited import import_delimited_text
from commerce_one.promotion.backend import promote_backend_rows


def test_promote_backend_rows_creates_backend_metrics(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "日期,曝光,点击,访客,订单,GMV,ROI\n2026-06-12,1000,50,40,3,300,2.5\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        import_delimited_text(
            conn,
            source_name="backend.csv",
            text=text,
            data_kind="backend",
        )

        result = promote_backend_rows(conn, source_name="backend.csv")
        metrics = conn.execute("select * from backend_metrics").fetchall()

    assert result.promoted_count == 1
    assert result.skipped_count == 0
    assert metrics[0]["metric_date"] == "2026-06-12"
    assert metrics[0]["impressions"] == "1000"
    assert metrics[0]["clicks"] == "50"
    assert metrics[0]["visitors"] == "40"
    assert metrics[0]["orders"] == "3"
    assert metrics[0]["gmv"] == "300"
    assert metrics[0]["roi"] == "2.5"
    assert metrics[0]["source_staging_row_id"] == 1


def test_promote_backend_rows_skips_rows_without_date(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "日期,曝光,点击,GMV\n,1000,50,300\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        import_delimited_text(
            conn,
            source_name="backend.csv",
            text=text,
            data_kind="backend",
        )

        result = promote_backend_rows(conn, source_name="backend.csv")
        metrics = conn.execute("select * from backend_metrics").fetchall()

    assert result.promoted_count == 0
    assert result.skipped_count == 1
    assert metrics == []
