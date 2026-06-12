from dataclasses import dataclass


@dataclass(frozen=True)
class FieldMatch:
    source_header: str
    target_field: str
    confidence: float


@dataclass(frozen=True)
class MappingSuggestion:
    data_kind: str
    matches: list[FieldMatch]
    unmapped_headers: list[str]

    def as_dict(self) -> dict[str, str]:
        return {match.source_header: match.target_field for match in self.matches}

    def match_for(self, source_header: str) -> FieldMatch | None:
        for match in self.matches:
            if match.source_header == source_header:
                return match
        return None


FIELD_ALIASES: dict[str, dict[str, tuple[str, ...]]] = {
    "backend": {
        "metric_date": ("日期", "时间", "统计日期", "date"),
        "impressions": ("曝光", "曝光量", "展现", "展现量", "impressions"),
        "clicks": ("点击", "点击量", "clicks"),
        "ctr": ("点击率", "ctr"),
        "visitors": ("访客", "访客数", "uv", "visitors"),
        "orders": ("订单", "订单数", "支付订单", "orders"),
        "gmv": ("gmv", "成交金额", "支付金额", "销售额"),
        "roi": ("roi", "投产比"),
    },
    "sku": {
        "sku_label": ("规格名称", "sku名称", "sku", "规格", "款式"),
        "size": ("尺寸", "规格尺寸", "长宽", "size"),
        "sheets_count": ("张数", "数量", "片数"),
        "gsm": ("克重", "克数", "gsm", "克"),
        "sku_price": ("价格", "sku价格", "售价", "price"),
        "stock_text": ("库存", "库存提示", "stock"),
    },
    "comment": {
        "content_text": ("评论内容", "评论", "评价", "内容", "review", "content"),
        "sku_path_key": ("sku", "规格", "购买规格"),
        "reviewed_at": ("评论时间", "评价时间", "时间", "date"),
        "media_count": ("图片数", "视频数", "媒体数"),
        "is_append": ("追加", "追评", "追加评论"),
    },
    "market": {
        "title": ("商品标题", "标题", "商品名", "商品名称", "title"),
        "shop_name": ("店铺名", "店铺", "商家", "shop"),
        "display_price": ("展示价", "价格", "到手价", "price"),
        "sales_text": ("销量", "已售", "销售", "sales"),
        "product_url": ("商品链接", "链接", "url", "link"),
        "platform_product_id": ("商品id", "商品ID", "product_id", "id"),
    },
}


def suggest_mapping(headers: list[str], data_kind: str) -> MappingSuggestion:
    aliases = FIELD_ALIASES.get(data_kind, {})
    matches: list[FieldMatch] = []
    unmapped: list[str] = []

    for header in headers:
        match = _match_header(header, aliases)
        if match is None:
            unmapped.append(header)
        else:
            matches.append(
                FieldMatch(
                    source_header=header,
                    target_field=match[0],
                    confidence=match[1],
                )
            )

    return MappingSuggestion(
        data_kind=data_kind,
        matches=matches,
        unmapped_headers=unmapped,
    )


def _match_header(
    header: str,
    aliases: dict[str, tuple[str, ...]],
) -> tuple[str, float] | None:
    normalized_header = _normalize(header)

    for target_field, names in aliases.items():
        for name in names:
            if normalized_header == _normalize(name):
                return target_field, 1.0

    for target_field, names in aliases.items():
        for name in names:
            normalized_name = _normalize(name)
            if normalized_name and normalized_name in normalized_header:
                return target_field, 0.85

    return None


def _normalize(value: str) -> str:
    return value.strip().lower().replace(" ", "").replace("_", "")
