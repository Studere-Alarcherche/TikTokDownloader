from __future__ import annotations

import os
from pathlib import Path

from commerce_one.web.app import create_app


def get_db_path() -> Path:
    configured = os.environ.get("COMMERCE_ONE_DB")
    if configured:
        return Path(configured)
    return Path.cwd() / "data" / "commerce-one.sqlite3"


def get_knowledge_root() -> Path | None:
    configured = os.environ.get("COMMERCE_ONE_KNOWLEDGE_ROOT")
    if configured:
        return Path(configured)

    default = Path(
        "/Users/apple/Documents/Proustian/content/Operations/拼多多运营/AI经营判断核心"
    )
    return default if default.exists() else None


app = create_app(get_db_path(), knowledge_root=get_knowledge_root())
