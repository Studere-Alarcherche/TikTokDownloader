from __future__ import annotations

from dataclasses import dataclass
import hashlib
import mimetypes
from pathlib import Path
from typing import Any

from commerce_one.governance.file_policy import ensure_existing_raw_asset_path


@dataclass(frozen=True)
class MaterialCard:
    material_id: str
    source_ref: str
    source_path: str
    source_sha256: str
    mime: str
    material_type: str
    modality: list[str]
    extractors_used: list[str]
    entities_guess: dict[str, Any]
    confidence: float
    needs_followup: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "material_id": self.material_id,
            "source_ref": self.source_ref,
            "source_path": self.source_path,
            "source_sha256": self.source_sha256,
            "mime": self.mime,
            "material_type": self.material_type,
            "modality": self.modality,
            "extractors_used": self.extractors_used,
            "entities_guess": self.entities_guess,
            "confidence": self.confidence,
            "needs_followup": self.needs_followup,
        }


def compile_material_card(path: Path, material_id: str) -> MaterialCard:
    ensure_existing_raw_asset_path(path)
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    material_type = _infer_material_type(path, mime)
    return MaterialCard(
        material_id=material_id,
        source_ref=_source_ref(material_id),
        source_path=str(path),
        source_sha256=_file_sha256(path),
        mime=mime,
        material_type=material_type,
        modality=_modality_for(material_type),
        extractors_used=_extractors_for(material_type),
        entities_guess={},
        confidence=_confidence_for(material_type),
        needs_followup=_followups_for(material_type),
    )


def compile_text_material(text: str, material_id: str) -> MaterialCard:
    return MaterialCard(
        material_id=material_id,
        source_ref=_source_ref(material_id),
        source_path="inline:text",
        source_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        mime="text/plain",
        material_type="ad_hoc_question",
        modality=["text"],
        extractors_used=["text"],
        entities_guess={},
        confidence=1.0,
        needs_followup=[],
    )


def _source_ref(material_id: str) -> str:
    return f"material:{material_id}"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _infer_material_type(path: Path, mime: str) -> str:
    suffix = path.suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return "screenshot"
    if suffix in {".csv", ".tsv", ".xlsx", ".xls"}:
        return "spreadsheet"
    if suffix == ".pdf":
        return "pdf_report"
    if suffix in {".docx", ".md", ".txt"}:
        return "rich_doc"
    if mime.startswith("image/"):
        return "screenshot"
    return "unknown"


def _modality_for(material_type: str) -> list[str]:
    if material_type == "screenshot":
        return ["image"]
    if material_type == "spreadsheet":
        return ["text", "table"]
    if material_type == "pdf_report":
        return ["text", "image"]
    return ["text"]


def _extractors_for(material_type: str) -> list[str]:
    if material_type == "screenshot":
        return ["vision"]
    if material_type == "spreadsheet":
        return ["table_parser"]
    if material_type == "pdf_report":
        return ["pdf_parser"]
    if material_type == "rich_doc":
        return ["text"]
    return []


def _confidence_for(material_type: str) -> float:
    return 0.4 if material_type == "unknown" else 0.8


def _followups_for(material_type: str) -> list[str]:
    if material_type == "spreadsheet":
        return ["column_mapping"]
    if material_type == "screenshot":
        return ["crop_check"]
    if material_type == "unknown":
        return ["manual_classification"]
    return []
