from pathlib import Path

import pytest

from commerce_one.governance.file_policy import (
    ensure_existing_raw_asset_path,
    ensure_new_raw_asset_path,
    require_source_refs,
)


def test_require_source_refs_rejects_empty_list():
    with pytest.raises(ValueError, match="source_refs required"):
        require_source_refs([])


def test_require_source_refs_accepts_non_empty_list():
    require_source_refs(["raw:MAT-001"])


def test_ensure_new_raw_asset_path_rejects_existing_file(tmp_path: Path):
    raw_file = tmp_path / "raw.csv"
    raw_file.write_text("a,b\n1,2\n", encoding="utf-8")

    with pytest.raises(ValueError, match="raw asset already exists"):
        ensure_new_raw_asset_path(raw_file)


def test_ensure_new_raw_asset_path_accepts_missing_file(tmp_path: Path):
    ensure_new_raw_asset_path(tmp_path / "new.csv")


def test_ensure_existing_raw_asset_path_rejects_missing_file(tmp_path: Path):
    with pytest.raises(ValueError, match="raw asset missing"):
        ensure_existing_raw_asset_path(tmp_path / "missing.csv")


def test_ensure_existing_raw_asset_path_accepts_existing_file(tmp_path: Path):
    raw_file = tmp_path / "raw.csv"
    raw_file.write_text("a,b\n1,2\n", encoding="utf-8")

    ensure_existing_raw_asset_path(raw_file)
