from commerce_one.core.db import connect, initialize_schema
from commerce_one.importers.delimited import import_delimited_text
from commerce_one.promotion.sku import promote_sku_rows


def test_promote_sku_rows_creates_sku_snapshots(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "规格名称,尺寸,张数,克重,价格,库存\n30x20cm 500张,30x20cm,500,42,12.8,有货\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        import_delimited_text(
            conn,
            source_name="sku.csv",
            text=text,
            data_kind="sku",
        )

        result = promote_sku_rows(conn, source_name="sku.csv")
        snapshots = conn.execute("select * from sku_snapshots").fetchall()

    assert result.promoted_count == 1
    assert result.skipped_count == 0
    assert snapshots[0]["sku_label"] == "30x20cm 500张"
    assert snapshots[0]["size"] == "30x20cm"
    assert snapshots[0]["sheets_count"] == "500"
    assert snapshots[0]["gsm"] == "42"
    assert snapshots[0]["sku_price"] == "12.8"
    assert snapshots[0]["stock_text"] == "有货"
    assert snapshots[0]["source_staging_row_id"] == 1


def test_promote_sku_rows_skips_rows_without_price(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "规格名称,价格\n30x20cm 500张,\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        import_delimited_text(
            conn,
            source_name="sku.csv",
            text=text,
            data_kind="sku",
        )

        result = promote_sku_rows(conn, source_name="sku.csv")
        snapshots = conn.execute("select * from sku_snapshots").fetchall()

    assert result.promoted_count == 0
    assert result.skipped_count == 1
    assert snapshots == []
