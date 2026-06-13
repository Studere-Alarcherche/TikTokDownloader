from __future__ import annotations

import os
from pathlib import Path

from commerce_one.web.app import create_app


def get_db_path() -> Path:
    configured = os.environ.get("COMMERCE_ONE_DB")
    if configured:
        return Path(configured)
    return Path.cwd() / "data" / "commerce-one.sqlite3"


app = create_app(get_db_path())
