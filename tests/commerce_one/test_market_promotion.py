from commerce_one.core.db import connect, initialize_schema
from commerce_one.importers.delimited import import_delimited_text
from commerce_one.promotion.market import promote_market_rows


def test_promote_market_rows_creates_product_snapshots(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = (
        "商品标题,店铺名,展示价,销量,商品链接\n"
        "烧烤纸 42克 500张,纸品店,12.8,100+,https://example.com/a\n"
    )

    with connect(db_path) as conn:
        initialize_schema(conn)
        import_delimited_text(
            conn,
            source_name="market.csv",
            text=text,
            data_kind="market",
        )

        result = promote_market_rows(conn, source_name="market.csv")
        snapshots = conn.execute("select * from product_snapshots").fetchall()

    assert result.promoted_count == 1
    assert result.skipped_count == 0
    assert snapshots[0]["title"] == "烧烤纸 42克 500张"
    assert snapshots[0]["shop_name"] == "纸品店"
    assert snapshots[0]["display_price"] == "12.8"
    assert snapshots[0]["sales_text"] == "100+"
    assert snapshots[0]["product_url"] == "https://example.com/a"
    assert snapshots[0]["source_staging_row_id"] == 1


def test_promote_market_rows_skips_invalid_rows(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "商品标题,展示价,销量\n烧烤纸 42克 500张,,100+\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        import_delimited_text(
            conn,
            source_name="market.csv",
            text=text,
            data_kind="market",
        )

        result = promote_market_rows(conn, source_name="market.csv")
        snapshots = conn.execute("select * from product_snapshots").fetchall()

    assert result.promoted_count == 0
    assert result.skipped_count == 1
    assert snapshots == []
