from commerce_one.core.db import connect, initialize_schema
from commerce_one.commerce_os.mart import build_commerce_mart_rows


def seed(conn):
    conn.execute(
        "insert into commerce_stores (store_id, store_name, platform) values ('s1', '测试店', 'pdd')"
    )
    conn.execute(
        "insert into commerce_listings (listing_id, store_id, title, category) values ('l1', 's1', '反光贴', '骑行')"
    )
    conn.execute(
        "insert into commerce_skus (sku_id, listing_id, sku_name, paid_price) values ('sku1', 'l1', '3件套', 19.9)"
    )
    conn.execute(
        "insert into commerce_orders (order_id, order_date, platform, store_id, listing_id, sku_id, paid_amount, units) values ('o1', '2026-06-20', 'pdd', 's1', 'l1', 'sku1', 100, 5)"
    )
    conn.execute(
        "insert into commerce_refunds (refund_id, refund_date, store_id, listing_id, sku_id, refund_amount) values ('r1', '2026-06-20', 's1', 'l1', 'sku1', 10)"
    )
    conn.execute(
        "insert into commerce_ads_spend (ad_spend_id, spend_date, platform, store_id, listing_id, ad_spend, ad_gmv) values ('a1', '2026-06-20', 'pdd', 's1', 'l1', 20, 80)"
    )
    conn.execute(
        "insert into commerce_sku_costs (sku_id, cogs, packaging_cost, shipping_cost, platform_fee_rate) values ('sku1', 30, 5, 8, 0.02)"
    )
    conn.execute(
        "insert into commerce_inventory (inventory_id, snapshot_date, store_id, listing_id, sku_id, inventory_value, cash_days) values ('i1', '2026-06-20', 's1', 'l1', 'sku1', 300, 18)"
    )
    conn.commit()


def test_build_commerce_mart_rows_calculates_profit_and_cash(tmp_path):
    conn = connect(tmp_path / "commerce-os.sqlite3")
    initialize_schema(conn)
    seed(conn)

    rows = build_commerce_mart_rows(conn)

    assert len(rows) == 1
    row = rows[0]
    assert row["platform"] == "pdd"
    assert row["listing_id"] == "l1"
    assert row["gmv"] == 100
    assert row["net_gmv"] == 90
    assert row["ad_spend"] == 20
    assert row["gross_profit"] == 45
    assert row["contribution_profit"] == 25
    assert row["cash_days"] == 18
