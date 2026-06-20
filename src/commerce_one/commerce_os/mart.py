import sqlite3
from typing import Any


def build_commerce_mart_rows(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        with order_rollup as (
          select
            order_date as date,
            platform,
            store_id,
            listing_id,
            sku_id,
            sum(paid_amount) as gmv,
            sum(units) as units,
            count(order_id) as orders
          from commerce_orders
          group by order_date, platform, store_id, listing_id, sku_id
        ),
        refund_rollup as (
          select
            refund_date as date,
            store_id,
            listing_id,
            sku_id,
            sum(refund_amount) as refund_amount
          from commerce_refunds
          group by refund_date, store_id, listing_id, sku_id
        ),
        ad_rollup as (
          select
            spend_date as date,
            platform,
            store_id,
            listing_id,
            sum(ad_spend) as ad_spend,
            sum(ad_gmv) as ad_gmv
          from commerce_ads_spend
          group by spend_date, platform, store_id, listing_id
        ),
        inventory_latest as (
          select
            store_id,
            listing_id,
            sku_id,
            max(inventory_value) as inventory_value,
            max(cash_days) as cash_days
          from commerce_inventory
          group by store_id, listing_id, sku_id
        )
        select
          o.date,
          o.platform,
          o.store_id,
          o.listing_id,
          o.sku_id,
          l.category,
          o.gmv,
          coalesce(r.refund_amount, 0) as refund_amount,
          o.gmv - coalesce(r.refund_amount, 0) as net_gmv,
          o.orders,
          o.units,
          coalesce(a.ad_spend, 0) as ad_spend,
          coalesce(a.ad_gmv, 0) as ad_gmv,
          coalesce(c.cogs, 0) as cogs,
          coalesce(c.packaging_cost, 0) as packaging_cost,
          coalesce(c.shipping_cost, 0) as shipping_cost,
          round(o.gmv * coalesce(c.platform_fee_rate, 0), 2) as platform_fee,
          (
            o.gmv
            - coalesce(r.refund_amount, 0)
            - coalesce(c.cogs, 0)
            - coalesce(c.packaging_cost, 0)
            - coalesce(c.shipping_cost, 0)
            - round(o.gmv * coalesce(c.platform_fee_rate, 0), 2)
          ) as gross_profit,
          (
            o.gmv
            - coalesce(r.refund_amount, 0)
            - coalesce(c.cogs, 0)
            - coalesce(c.packaging_cost, 0)
            - coalesce(c.shipping_cost, 0)
            - round(o.gmv * coalesce(c.platform_fee_rate, 0), 2)
            - coalesce(a.ad_spend, 0)
          ) as contribution_profit,
          coalesce(i.inventory_value, 0) as inventory_value,
          coalesce(i.cash_days, 0) as cash_days
        from order_rollup o
        join commerce_listings l on l.listing_id = o.listing_id
        left join refund_rollup r
          on r.date = o.date
          and r.store_id = o.store_id
          and r.listing_id = o.listing_id
          and r.sku_id = o.sku_id
        left join ad_rollup a
          on a.date = o.date
          and a.store_id = o.store_id
          and a.listing_id = o.listing_id
        left join commerce_sku_costs c on c.sku_id = o.sku_id
        left join inventory_latest i
          on i.store_id = o.store_id
          and i.listing_id = o.listing_id
          and i.sku_id = o.sku_id
        order by o.date, o.platform, o.store_id, o.listing_id, o.sku_id
        """
    ).fetchall()
    return [dict(row) for row in rows]
