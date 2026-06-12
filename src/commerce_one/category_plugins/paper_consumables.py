from dataclasses import dataclass
import re


@dataclass(frozen=True)
class PaperSpec:
    width_cm: float | None = None
    height_cm: float | None = None
    sheets_count: int | None = None
    gsm: int | None = None
    sheet_weight_g: float | None = None


def parse_paper_spec(text: str) -> PaperSpec:
    width_cm, height_cm = _parse_size(text)
    sheets_count = _parse_sheets_count(text)
    gram_value = _parse_gram_value(text)
    sheet_weight_g = None
    gsm = None

    if gram_value is not None:
        if re.search(r"(单张|一张)\s*" + str(gram_value) + r"\s*克", text):
            sheet_weight_g = float(gram_value)
        else:
            gsm = gram_value

    return PaperSpec(
        width_cm=width_cm,
        height_cm=height_cm,
        sheets_count=sheets_count,
        gsm=gsm,
        sheet_weight_g=sheet_weight_g,
    )


def compute_price_metrics(spec: PaperSpec, price: float) -> dict[str, float]:
    metrics: dict[str, float] = {}

    if spec.sheets_count:
        unit_price = price / spec.sheets_count
        metrics["unit_price_per_sheet"] = round(unit_price, 4)
        metrics["price_per_100_sheets"] = round(unit_price * 100, 2)

    if spec.width_cm and spec.height_cm and spec.sheets_count:
        area_per_sheet_m2 = spec.width_cm * spec.height_cm / 10000
        total_area_m2 = area_per_sheet_m2 * spec.sheets_count
        metrics["area_per_sheet_m2"] = round(area_per_sheet_m2, 4)
        metrics["total_area_m2"] = round(total_area_m2, 4)
        if total_area_m2:
            metrics["price_per_m2"] = round(price / total_area_m2, 4)

        if spec.gsm:
            estimated_weight_per_sheet_g = spec.gsm * area_per_sheet_m2
            estimated_total_weight_g = estimated_weight_per_sheet_g * spec.sheets_count
            metrics["estimated_weight_per_sheet_g"] = round(
                estimated_weight_per_sheet_g,
                4,
            )
            metrics["estimated_total_weight_g"] = round(estimated_total_weight_g, 4)
            if estimated_total_weight_g:
                metrics["price_per_kg"] = round(
                    price / (estimated_total_weight_g / 1000),
                    4,
                )

    return metrics


def _parse_size(text: str) -> tuple[float | None, float | None]:
    match = re.search(r"(\d+(?:\.\d+)?)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*cm", text, re.I)
    if not match:
        return None, None
    return float(match.group(1)), float(match.group(2))


def _parse_sheets_count(text: str) -> int | None:
    match = re.search(r"(\d+)\s*张", text)
    return int(match.group(1)) if match else None


def _parse_gram_value(text: str) -> int | None:
    match = re.search(r"(\d+)\s*克", text)
    return int(match.group(1)) if match else None
