from dataclasses import dataclass

from commerce_one.mapping.fields import MappingSuggestion


REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "backend": ("metric_date",),
    "market": ("title", "display_price"),
    "sku": ("sku_label", "sku_price"),
    "comment": ("content_text",),
}


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    errors: list[str]
    review_hints: list[str]


def validate_staging_row(
    row: dict[str, str],
    *,
    mapping: MappingSuggestion,
    data_kind: str,
) -> ValidationResult:
    target_to_source = {
        match.target_field: match.source_header for match in mapping.matches
    }
    errors: list[str] = []
    review_hints: list[str] = []

    for required_field in REQUIRED_FIELDS.get(data_kind, ()):
        source_header = target_to_source.get(required_field)
        if source_header is None:
            errors.append(f"required field {required_field} is not mapped")
            continue
        if not row.get(source_header, "").strip():
            errors.append(f"required field {required_field} is empty")

    for header in mapping.unmapped_headers:
        if row.get(header, "").strip():
            review_hints.append(f"unmapped header {header} requires review")

    return ValidationResult(
        ok=not errors,
        errors=errors,
        review_hints=review_hints,
    )
