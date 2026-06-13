#!/usr/bin/env python3
from __future__ import annotations

import csv
import re
import shutil
from pathlib import Path


ROOT = Path("/Users/apple/Downloads/PDD_prepack_windows")
RAW_DIR = ROOT / "01_sources_raw/gzh_raw"
TITLE_MAP = ROOT / "00_manifest_reports/title_map.csv"
OUT = ROOT / "cleaned_articles"


def yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def safe_filename(value: str, limit: int = 96) -> str:
    name = re.sub(r'[\\/:*?"<>|#\[\]\n\r\t]+', "_", value)
    name = re.sub(r"\s+", " ", name).strip(" ._")
    if len(name) > limit:
        stem, dot, ext = name.rpartition(".")
        if dot and ext:
            name = stem[: limit - len(ext) - 6].rstrip(" ._") + "_cut." + ext
        else:
            name = name[:limit].rstrip(" ._")
    return name or "untitled.md"


def load_title_rows() -> dict[str, dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}
    if not TITLE_MAP.exists():
        return rows
    with TITLE_MAP.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("kind") == "raw":
                rows[row["id"]] = row
    return rows


def extract_source_url(text: str) -> str:
    match = re.search(r"原文地址:\s*\[?(https?://[^\]\s)]+)", text)
    if match:
        return match.group(1).strip()
    match = re.search(r"https?://mp\.weixin\.qq\.com/[^\s)]+", text)
    return match.group(0).strip() if match else ""


def extract_article_start(lines: list[str]) -> int:
    for index, line in enumerate(lines[:120]):
        if re.match(r"^={3,}\s*$", line.strip()) and index > 0:
            return index - 1
    return 0


def clean_body(text: str) -> tuple[str, str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    source_url = extract_source_url(text)
    lines = text.split("\n")
    text = "\n".join(lines[extract_article_start(lines) :])

    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"<style[\s\S]*?</style>", "", text, flags=re.I)
    text = re.sub(r"<script[\s\S]*?</script>", "", text, flags=re.I)
    text = re.sub(r"<img\b[^>]*>", "", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"data:image/[^\s)]+", "", text)
    text = re.sub(r"^>\s*原文地址:.*$", "", text, flags=re.M)
    text = re.sub(r"^={3,}\s*$", "", text, flags=re.M)

    cut_patterns = [
        "更多拼多多新玩法",
        "更多拼多多玩法",
        "看完关注我",
        "及时收看更多好文",
        "如果想第一时间收到推送",
        "以下文章，99%关注我的人都会阅读",
        "我准备了份，我总结下来的拼多多新手快速上手资料包",
        "我准备了一份",
        "喜欢此内容的人还喜欢",
        "微信扫一扫",
        "阅读原文",
        "电商兔子洞\n",
    ]
    cut_at: int | None = None
    floor = max(700, int(len(text) * 0.35))
    for pattern in cut_patterns:
        index = text.find(pattern)
        if index != -1 and index > floor:
            cut_at = index if cut_at is None else min(cut_at, index)
    if cut_at is not None:
        text = text[:cut_at]

    text = re.sub(r"\n\[[^\n\]]{3,100}\]\(https?://mp\.weixin\.qq\.com/[^)]*\)\s*", "\n", text)
    promo_line_patterns = [
        re.compile(r".*扫码.*(?:微信|社群|加入|参加|支持|试试|工具|玩玩|沟通).*"),
        re.compile(r".*(?:微信|公众号)私信.*"),
    ]
    kept_lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        if any(pattern.fullmatch(stripped) for pattern in promo_line_patterns):
            continue
        kept_lines.append(line)
    text = "\n".join(kept_lines)
    text = re.sub(r"^[ \t]+$", "", text, flags=re.M)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip(), source_url


def title_from_clean(clean: str, fallback: str) -> str:
    lines = [line.strip() for line in clean.splitlines() if line.strip()]
    if not lines:
        return fallback
    if lines[0].startswith("# "):
        return lines[0][2:].strip()
    return lines[0].strip("# ").strip() or fallback


def main() -> None:
    title_rows = load_title_rows()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    index_lines = [
        "---",
        'title: "公众号清洗文章索引"',
        "tags:",
        "  - 拼多多运营/公众号文章",
        "---",
        "",
        "# 公众号清洗文章索引",
        "",
    ]

    written = 0
    for raw_path in sorted(RAW_DIR.glob("GZH-*.md")):
        source_id = raw_path.stem
        row = title_rows.get(source_id, {})
        original_name = row.get("file_name") or f"{source_id}.md"
        fallback_title = re.sub(r"^GZH-\d{4}-", "", original_name).removesuffix(".md")
        raw = raw_path.read_text(encoding="utf-8", errors="replace")
        clean, source_url = clean_body(raw)
        title = title_from_clean(clean, fallback_title)
        out_name = safe_filename(original_name)
        out_path = OUT / out_name

        body = clean
        if body.startswith(title):
            body = body[len(title) :].lstrip()

        lines = [
            "---",
            f"title: {yaml_quote(title)}",
            f"source_id: {yaml_quote(source_id)}",
            'source_type: "公众号"',
            f"original_url: {yaml_quote(source_url)}",
            "tags:",
            "  - 拼多多运营/公众号文章",
            "---",
            "",
            f"# {title}",
            "",
        ]
        if source_url:
            lines.extend([
                "> [!info] 原文链接",
                f"> {source_url}",
                "",
            ])
        lines.append(body)
        out_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        index_lines.append(f"- [[{out_path.stem}|{source_id} {title}]]")
        written += 1

    (OUT / "index.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    print({"cleaned_articles": written, "output": str(OUT)})


if __name__ == "__main__":
    main()
