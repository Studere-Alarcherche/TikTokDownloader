from pathlib import Path

import pytest

from commerce_one.intake.material_card import (
    MaterialCard,
    compile_material_card,
    compile_text_material,
)


def test_compile_material_card_for_spreadsheet_includes_hash_and_source_ref(
    tmp_path: Path,
):
    source = tmp_path / "backend.csv"
    source.write_text("date,orders\n2026-06-15,12\n", encoding="utf-8")

    card = compile_material_card(source, material_id="MAT-001")

    assert card.material_id == "MAT-001"
    assert card.source_ref == "material:MAT-001"
    assert card.source_path == str(source)
    assert len(card.source_sha256) == 64
    assert card.material_type == "spreadsheet"
    assert card.modality == ["text", "table"]
    assert card.mime == "text/csv"


def test_compile_material_card_for_screenshot_uses_image_modality(tmp_path: Path):
    source = tmp_path / "search.png"
    source.write_bytes(b"fake-png")

    card = compile_material_card(source, material_id="MAT-IMG")

    assert card.material_type == "screenshot"
    assert card.modality == ["image"]
    assert card.extractors_used == ["vision"]


def test_compile_material_card_rejects_missing_file(tmp_path: Path):
    with pytest.raises(ValueError, match="raw asset missing"):
        compile_material_card(tmp_path / "missing.csv", material_id="MAT-MISSING")


def test_compile_text_material_creates_ad_hoc_question_card():
    card = compile_text_material("这条链接现在要不要动？", material_id="MAT-Q")

    assert card.material_type == "ad_hoc_question"
    assert card.source_ref == "material:MAT-Q"
    assert card.source_path == "inline:text"
    assert len(card.source_sha256) == 64
    assert card.modality == ["text"]
    assert card.confidence == 1.0


def test_material_card_as_dict_is_stable():
    card = MaterialCard(
        material_id="MAT-001",
        source_ref="material:MAT-001",
        source_path="/tmp/a.csv",
        source_sha256="a" * 64,
        mime="text/csv",
        material_type="spreadsheet",
        modality=["text", "table"],
        extractors_used=["table_parser"],
        entities_guess={"platform": "pdd"},
        confidence=0.75,
        needs_followup=["column_mapping"],
    )

    assert card.as_dict() == {
        "material_id": "MAT-001",
        "source_ref": "material:MAT-001",
        "source_path": "/tmp/a.csv",
        "source_sha256": "a" * 64,
        "mime": "text/csv",
        "material_type": "spreadsheet",
        "modality": ["text", "table"],
        "extractors_used": ["table_parser"],
        "entities_guess": {"platform": "pdd"},
        "confidence": 0.75,
        "needs_followup": ["column_mapping"],
    }
