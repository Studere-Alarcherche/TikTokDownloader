from commerce_one.commerce_os.metrics import metric_dictionary


def build_dashboard_entry() -> dict[str, object]:
    return {
        "dashboard_cards": [
            {
                "id": "operating_overview",
                "label": "经营总览看板",
                "description": "收入、广告费、利润、现金流、库存价值",
            },
            {
                "id": "opportunity_analysis",
                "label": "选品机会分析",
                "description": "市场信号、竞品密度、贡献利润、现金压力",
            },
            {
                "id": "competitor_monitoring",
                "label": "竞品监控面板",
                "description": "价格带、主图变化、活动节奏、评论风险",
            },
            {
                "id": "finance_reconciliation",
                "label": "财务对账面板",
                "description": "平台收入、退款、广告费、库存现金、差异归因",
            },
        ],
        "database_tables": [
            "stores",
            "listings",
            "skus",
            "orders",
            "refunds",
            "ads_spend",
            "sku_costs",
            "inventory",
            "competitors",
            "market_signals",
            "source_imports",
            "commerce_mart",
        ],
        "metric_ids": [metric.metric_id for metric in metric_dictionary()],
        "source_states": ["live", "draft", "pull", "blocked"],
        "default_filters": [
            "date_window",
            "platform",
            "store",
            "listing",
            "sku",
            "category",
            "source_freshness",
            "evidence_status",
        ],
    }
