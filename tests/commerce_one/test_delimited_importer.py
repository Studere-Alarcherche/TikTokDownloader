from commerce_one.core.db import connect, initialize_schema
from commerce_one.importers.delimited import import_delimited_text


def test_import_delimited_text_stages_rows_and_headers(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "商品标题,价格,销量\n烧烤纸 42克 500张,12.8,100+\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        result = import_delimited_text(
            conn,
            source_name="sample.csv",
            text=text,
            data_kind="market",
        )
        staged = conn.execute("select * from staging_rows").fetchall()

    assert result.headers == ["商品标题", "价格", "销量"]
    assert result.row_count == 1
    assert staged[0]["row_json"] == '{"商品标题":"烧烤纸 42克 500张","价格":"12.8","销量":"100+"}'
