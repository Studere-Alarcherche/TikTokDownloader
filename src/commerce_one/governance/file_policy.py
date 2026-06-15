from pathlib import Path


def require_source_refs(source_refs: list[str]) -> None:
    if not source_refs:
        raise ValueError("source_refs required")


def ensure_new_raw_asset_path(path: Path) -> None:
    if path.exists():
        raise ValueError(f"raw asset already exists: {path}")


def ensure_existing_raw_asset_path(path: Path) -> None:
    if not path.exists():
        raise ValueError(f"raw asset missing: {path}")
