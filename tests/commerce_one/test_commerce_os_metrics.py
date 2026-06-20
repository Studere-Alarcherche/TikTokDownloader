from commerce_one.commerce_os.metrics import metric_by_id, metric_dictionary


def test_metric_dictionary_contains_finance_and_ad_metrics():
    metrics = {metric.metric_id: metric for metric in metric_dictionary()}

    assert metrics["gmv"].formula == "sum(paid_amount)"
    assert metrics["net_gmv"].formula == "gmv - refund_amount"
    assert metrics["contribution_profit"].formula == "gross_profit - ad_spend"
    assert metrics["roi"].formula == "ad_gmv / ad_spend"
    assert metrics["cash_days"].grain == "sku,listing,store"


def test_metric_lookup_fails_for_unknown_metric():
    assert metric_by_id("contribution_profit").display_name == "贡献利润"
    assert metric_by_id("unknown") is None
