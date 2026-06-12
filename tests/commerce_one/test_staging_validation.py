from commerce_one.mapping.fields import suggest_mapping
from commerce_one.validation.staging import validate_staging_row


def test_validate_backend_row_accepts_required_fields():
    mapping = suggest_mapping(["日期", "曝光", "点击", "GMV"], data_kind="backend")

    result = validate_staging_row(
        {"日期": "2026-06-12", "曝光": "1000", "点击": "50", "GMV": "300"},
        mapping=mapping,
        data_kind="backend",
    )

    assert result.ok is True
    assert result.errors == []
    assert result.review_hints == []


def test_validate_market_row_flags_missing_required_mapped_field():
    mapping = suggest_mapping(["商品标题", "展示价", "销量"], data_kind="market")

    result = validate_staging_row(
        {"商品标题": "烧烤纸 42克 500张", "展示价": "", "销量": "100+"},
        mapping=mapping,
        data_kind="market",
    )

    assert result.ok is False
    assert result.errors == ["required field display_price is empty"]


def test_validate_sku_row_adds_review_hint_for_unmapped_headers():
    mapping = suggest_mapping(["规格名称", "价格", "自定义备注"], data_kind="sku")

    result = validate_staging_row(
        {"规格名称": "30x20cm 500张", "价格": "12.8", "自定义备注": "主推"},
        mapping=mapping,
        data_kind="sku",
    )

    assert result.ok is True
    assert result.review_hints == ["unmapped header 自定义备注 requires review"]


def test_validate_comment_row_flags_missing_required_mapping():
    mapping = suggest_mapping(["SKU", "评论时间"], data_kind="comment")

    result = validate_staging_row(
        {"SKU": "30x20cm", "评论时间": "2026-06-12"},
        mapping=mapping,
        data_kind="comment",
    )

    assert result.ok is False
    assert result.errors == ["required field content_text is not mapped"]
