from dataclasses import dataclass


@dataclass(frozen=True)
class MetricDefinition:
    metric_id: str
    display_name: str
    definition: str
    formula: str
    grain: str
    missing_data_behavior: str = ""


_METRICS = [
    MetricDefinition(
        "gmv", "支付金额", "订单支付金额合计", "sum(paid_amount)", "store,listing,sku"
    ),
    MetricDefinition(
        "net_gmv", "净支付金额", "支付金额扣除退款", "gmv - refund_amount", "store,listing,sku"
    ),
    MetricDefinition("orders", "订单数", "订单数量", "count(order_id)", "store,listing,sku"),
    MetricDefinition("units", "商品件数", "成交件数", "sum(units)", "listing,sku"),
    MetricDefinition(
        "ad_spend", "广告费", "推广消耗合计", "sum(ad_spend)", "store,listing,ad_plan"
    ),
    MetricDefinition(
        "ad_gmv", "推广交易额", "广告归因成交金额", "sum(ad_gmv)", "store,listing,ad_plan"
    ),
    MetricDefinition("roi", "投产比", "推广交易额除以广告费", "ad_gmv / ad_spend", "store,listing,ad_plan"),
    MetricDefinition(
        "refund_amount", "退款金额", "退款金额合计", "sum(refund_amount)", "store,listing,sku"
    ),
    MetricDefinition(
        "gross_profit",
        "毛利",
        "净支付金额扣除商品、包装、运费和平台费",
        "net_gmv - cogs - packaging_cost - shipping_cost - platform_fee",
        "sku,listing,store",
        "output_gap_not_claim",
    ),
    MetricDefinition(
        "gross_margin",
        "毛利率",
        "毛利除以支付金额",
        "gross_profit / gmv",
        "sku,listing,store",
        "output_gap_not_claim",
    ),
    MetricDefinition(
        "contribution_profit",
        "贡献利润",
        "毛利扣除广告费",
        "gross_profit - ad_spend",
        "sku,listing,store",
        "output_gap_not_claim",
    ),
    MetricDefinition(
        "break_even_roi",
        "保本投产",
        "1 除以毛利率",
        "1 / gross_margin",
        "sku,listing",
        "output_gap_not_claim",
    ),
    MetricDefinition(
        "inventory_value", "库存价值", "当前库存占用金额", "sum(inventory_value)", "sku,listing,store"
    ),
    MetricDefinition(
        "cash_days", "现金占用天数", "库存与回款形成的现金占用天数", "max(cash_days)", "sku,listing,store"
    ),
    MetricDefinition(
        "opportunity_score",
        "机会评分",
        "市场信号、利润、证据和现金压力综合评分",
        "weighted_score",
        "opportunity",
    ),
]


def metric_dictionary() -> list[MetricDefinition]:
    return list(_METRICS)


def metric_by_id(metric_id: str) -> MetricDefinition | None:
    return next((metric for metric in _METRICS if metric.metric_id == metric_id), None)
