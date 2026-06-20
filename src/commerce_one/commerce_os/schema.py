import sqlite3


def initialize_commerce_os_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        create table if not exists commerce_stores (
          store_id text primary key,
          store_name text not null,
          platform text not null,
          store_group_id text not null default '',
          store_role text not null default '',
          risk_status text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_listings (
          listing_id text primary key,
          store_id text not null references commerce_stores(store_id),
          title text not null,
          category text not null default '',
          listing_status text not null default '',
          lifecycle_stage text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_skus (
          sku_id text primary key,
          listing_id text not null references commerce_listings(listing_id),
          sku_name text not null,
          sku_role text not null default '',
          visible_price real,
          paid_price real,
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_orders (
          order_id text primary key,
          order_date text not null,
          platform text not null,
          store_id text not null,
          listing_id text not null,
          sku_id text not null,
          paid_amount real not null default 0,
          units integer not null default 0,
          source_import_id text not null default ''
        );

        create table if not exists commerce_refunds (
          refund_id text primary key,
          refund_date text not null,
          store_id text not null,
          listing_id text not null,
          sku_id text not null,
          refund_amount real not null default 0,
          source_import_id text not null default ''
        );

        create table if not exists commerce_ads_spend (
          ad_spend_id text primary key,
          spend_date text not null,
          platform text not null,
          store_id text not null,
          listing_id text not null,
          ad_plan_id text not null default '',
          ad_spend real not null default 0,
          ad_gmv real not null default 0,
          impressions integer not null default 0,
          clicks integer not null default 0,
          source_import_id text not null default ''
        );

        create table if not exists commerce_sku_costs (
          sku_id text primary key,
          cogs real not null default 0,
          packaging_cost real not null default 0,
          shipping_cost real not null default 0,
          platform_fee_rate real not null default 0,
          updated_at text not null default current_timestamp
        );

        create table if not exists commerce_inventory (
          inventory_id text primary key,
          snapshot_date text not null,
          store_id text not null,
          listing_id text not null,
          sku_id text not null,
          stock_quantity integer not null default 0,
          inventory_value real not null default 0,
          cash_days integer not null default 0
        );

        create table if not exists commerce_competitors (
          competitor_id text primary key,
          captured_at text not null,
          platform text not null,
          category text not null default '',
          keyword text not null default '',
          competitor_url text not null default '',
          visible_price real,
          sales_signal text not null default '',
          source_tier text not null default 'D'
        );

        create table if not exists commerce_market_signals (
          signal_id text primary key,
          signal_date text not null,
          platform text not null,
          category text not null default '',
          keyword text not null default '',
          signal_type text not null,
          signal_value real not null default 0,
          source_tier text not null default 'D'
        );

        create table if not exists commerce_source_imports (
          source_import_id text primary key,
          source_name text not null,
          source_kind text not null,
          source_tier text not null,
          freshness_status text not null default 'draft',
          imported_at text not null default current_timestamp,
          row_count integer not null default 0,
          caveat text not null default ''
        );

        create table if not exists commerce_metric_dictionary (
          metric_id text primary key,
          display_name text not null,
          definition text not null,
          formula text not null default '',
          grain text not null,
          missing_data_behavior text not null default ''
        );

        create table if not exists commerce_agent_tasks (
          task_id text primary key,
          agent_id text not null,
          module text not null,
          intent text not null,
          status text not null,
          output_ref text not null default '',
          requires_confirmation integer not null default 0,
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_confirmation_actions (
          action_id text primary key,
          action_type text not null,
          target_platform text not null default '',
          target_entity_id text not null default '',
          proposed_by_task_id text not null default '',
          human_readable_summary text not null,
          risk_level text not null,
          status text not null,
          evidence_json text not null default '[]',
          created_at text not null default current_timestamp,
          approved_at text,
          executed_at text
        );

        create table if not exists commerce_report_candidates (
          report_id text primary key,
          title text not null,
          report_type text not null,
          artifact_ref text not null,
          promotion_status text not null,
          evidence_json text not null default '[]',
          created_at text not null default current_timestamp,
          promoted_at text
        );
        """
    )
