#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from pdd_knowledge_pipeline.unified_knowledge import build_unified_knowledge


PREVIEW_ROOT = Path(
    "/Users/apple/Documents/Proustian/content/Operations/拼多多运营/.知识库-unified-preview"
)
ARTICLE_SOURCE = Path("/Users/apple/Downloads/PDD_prepack_windows/cleaned_articles")
VIDEO_EVIDENCE_SOURCE = Path(__file__).parent / "data/video_evidence.json"


def main() -> None:
    counts = build_unified_knowledge(
        PREVIEW_ROOT,
        ARTICLE_SOURCE,
        VIDEO_EVIDENCE_SOURCE,
    )
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
