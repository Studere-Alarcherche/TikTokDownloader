from commerce_one.category_plugins.paper_consumables import (
    compute_price_metrics,
    parse_paper_spec,
)


def test_parse_paper_spec_treats_42_grams_as_gsm_by_default():
    spec = parse_paper_spec("烧烤纸 42克 30x20cm 500张")

    assert spec.gsm == 42
    assert spec.sheet_weight_g is None
    assert spec.width_cm == 30
    assert spec.height_cm == 20
    assert spec.sheets_count == 500


def test_compute_price_metrics_uses_area_and_theoretical_weight():
    spec = parse_paper_spec("烧烤纸 42克 30x20cm 500张")

    metrics = compute_price_metrics(spec, price=12.6)

    assert metrics["unit_price_per_sheet"] == 0.0252
    assert metrics["price_per_100_sheets"] == 2.52
    assert metrics["total_area_m2"] == 30.0
    assert metrics["price_per_m2"] == 0.42
    assert metrics["estimated_total_weight_g"] == 1260.0
    assert metrics["price_per_kg"] == 10.0
