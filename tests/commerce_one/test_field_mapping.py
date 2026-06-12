from commerce_one.mapping.fields import suggest_mapping


def test_suggest_mapping_for_backend_headers():
    suggestion = suggest_mapping(
        ["日期", "曝光", "点击", "点击率", "订单", "GMV", "ROI"],
        data_kind="backend",
    )

    assert suggestion.data_kind == "backend"
    assert suggestion.as_dict() == {
        "日期": "metric_date",
        "曝光": "impressions",
        "点击": "clicks",
        "点击率": "ctr",
        "订单": "orders",
        "GMV": "gmv",
        "ROI": "roi",
    }
    assert suggestion.unmapped_headers == []


def test_suggest_mapping_for_sku_headers_keeps_unknowns_separate():
    suggestion = suggest_mapping(
        ["规格名称", "尺寸", "张数", "克重", "价格", "库存", "自定义备注"],
        data_kind="sku",
    )

    assert suggestion.as_dict() == {
        "规格名称": "sku_label",
        "尺寸": "size",
        "张数": "sheets_count",
        "克重": "gsm",
        "价格": "sku_price",
        "库存": "stock_text",
    }
    assert suggestion.unmapped_headers == ["自定义备注"]


def test_suggest_mapping_for_market_headers_scores_confidence():
    suggestion = suggest_mapping(
        ["商品标题", "店铺名", "商品展示价", "销量", "商品链接"],
        data_kind="market",
    )

    title_match = suggestion.match_for("商品标题")
    assert title_match is not None
    assert title_match.target_field == "title"
    assert title_match.confidence == 1.0

    price_match = suggestion.match_for("商品展示价")
    assert price_match is not None
    assert price_match.target_field == "display_price"
    assert price_match.confidence == 0.85
