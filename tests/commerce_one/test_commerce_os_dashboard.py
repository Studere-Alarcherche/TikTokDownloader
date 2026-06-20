from commerce_one.commerce_os.dashboard import build_dashboard_entry


def test_dashboard_entry_exposes_analysis_database_and_metric_dictionary():
    entry = build_dashboard_entry()

    assert [card["id"] for card in entry["dashboard_cards"]] == [
        "operating_overview",
        "opportunity_analysis",
        "competitor_monitoring",
        "finance_reconciliation",
    ]
    assert "orders" in entry["database_tables"]
    assert "ads_spend" in entry["database_tables"]
    assert "commerce_mart" in entry["database_tables"]
    assert "contribution_profit" in entry["metric_ids"]
    assert entry["source_states"] == ["live", "draft", "pull", "blocked"]
