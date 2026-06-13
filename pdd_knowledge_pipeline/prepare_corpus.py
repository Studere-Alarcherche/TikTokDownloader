#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
from pathlib import Path


DOWNLOADS = Path("/Users/apple/Desktop/抖音视频文字提取/文字结果")
PDD_ROOT = Path("/Users/apple/Documents/Proustian/content/Operations/拼多多运营")
INDEX = PDD_ROOT / "00-控制中心/逐字稿索引.csv"
ORDER_DIR = Path("/Users/apple/Desktop/抖音视频文字提取/运行记录")
ORDER_FILES = [
    ORDER_DIR / "宗泽PDD实战-最新50条.txt",
    ORDER_DIR / "宗泽PDD实战-续接100条-第51至150条.txt",
    ORDER_DIR / "宗泽PDD实战-第151至200条.txt",
    ORDER_DIR / "宗泽PDD实战-第201至300条.txt",
]
WORK = Path(__file__).resolve().parent / "work"


def parse_markdown(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    title_match = re.search(r'^title:\s*"(.*?)"\s*$', text, re.M)
    source_match = re.search(r"^source:\s*(\S+)\s*$", text, re.M)
    video_match = re.search(r"^video_id:\s*(\d+)\s*$", text, re.M)
    body_match = re.search(r"^## 转写正文\s*\n+(.*)", text, re.M | re.S)
    video_id = video_match.group(1) if video_match else re.match(r"(\d+)", path.name).group(1)
    return {
        "video_id": video_id,
        "title": title_match.group(1) if title_match else path.stem.split("_", 1)[-1],
        "source": source_match.group(1) if source_match else f"https://www.douyin.com/video/{video_id}",
        "body": (body_match.group(1).strip() if body_match else ""),
        "source_file": str(path),
    }


def load_existing() -> tuple[list[dict[str, str]], set[str]]:
    rows: list[dict[str, str]] = []
    with INDEX.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            video_id = re.search(r"来源视频编号=(\d+)", row["备注"]).group(1)
            source_path = DOWNLOADS / row["原始文件名"]
            if not source_path.exists():
                matches = list(DOWNLOADS.glob(f"{video_id}_*.md"))
                source_path = matches[0] if matches else Path()
            document = parse_markdown(source_path) if source_path.exists() else {
                "video_id": video_id,
                "title": row["标题语境"],
                "source": f"https://www.douyin.com/video/{video_id}",
                "body": "",
                "source_file": str(source_path),
            }
            document["video_number"] = row["视频编号"]
            rows.append(document)
    return rows, {row["video_id"] for row in rows}


def load_ordered_ids() -> list[str]:
    ordered_ids: list[str] = []
    seen: set[str] = set()
    for path in ORDER_FILES:
        for video_id in re.findall(r"/video/(\d+)", path.read_text(encoding="utf-8")):
            if video_id not in seen:
                ordered_ids.append(video_id)
                seen.add(video_id)
    return ordered_ids


def load_new(existing_ids: set[str]) -> tuple[list[dict[str, str]], list[str]]:
    ordered_ids = load_ordered_ids()
    completed = {re.match(r"(\d+)", p.name).group(1): p for p in DOWNLOADS.glob("*.md")}
    rows = []
    for video_id in ordered_ids:
        if video_id in existing_ids or video_id not in completed:
            continue
        document = parse_markdown(completed[video_id])
        document["video_number"] = f"V{201 + len(rows):03d}"
        rows.append(document)
    missing_completed = sorted(set(completed) - set(ordered_ids))
    return rows, missing_completed


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    existing, existing_ids = load_existing()
    new, missing_completed = load_new(existing_ids)
    corpus = existing + new

    (WORK / "corpus.json").write_text(
        json.dumps({"documents": corpus}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    batch_dir = WORK / "extraction_batches"
    batch_dir.mkdir(exist_ok=True)
    for old in batch_dir.glob("batch-*.json"):
        old.unlink()
    batch_size = 5
    for offset in range(0, len(corpus), batch_size):
        batch = corpus[offset : offset + batch_size]
        path = batch_dir / f"batch-{offset // batch_size + 1:02d}.json"
        path.write_text(
            json.dumps({"documents": batch}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    print(
        f"corpus={len(corpus)} existing={len(existing)} new={len(new)} "
        f"batches={(len(corpus) + batch_size - 1) // batch_size} "
        f"completed_not_in_order={len(missing_completed)}"
    )


if __name__ == "__main__":
    main()
