#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
INPUTS = WORK / "extraction_batches"
OUTPUTS = WORK / "extraction_results"
SCHEMA = ROOT / "extraction_schema.json"

PROMPT = """你正在处理拼多多运营视频逐字稿。严格按输入逐篇输出。

任务：
1. cleaned_transcript 保留原始论证顺序、案例、条件、反例和限制。
2. 删除广告口播、直播时间提醒、无意义重复、明显语气词。
3. 只修正确定性的拼多多术语和断句；无法确认的词保留并写入 uncertain_terms。
4. 不创造数字、阈值、平台机制或因果。
5. clarified_title 必须根据正文主题命名，不沿用“视频制作不易”等发布文案。
6. key_questions 提取本文真正试图回答的问题。
7. key_concepts 给出本文语境内的定义、适用条件和边界。
8. key_facts 区分观察事实、操作规则、指标关系、平台机制说法、案例经验。
9. reasoning_chain 保留讲者从现象到判断再到动作的原生思路。
10. 正文少于300字、明显无关或不可用时，不强行扩写，正确标质量。

只返回符合 JSON Schema 的 JSON。"""


def minimal_codex_env(name: str) -> dict[str, str]:
    home = Path(tempfile.gettempdir()) / f"pdd-codex-home-{name}"
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    auth = home / "auth.json"
    if not auth.exists():
        auth.symlink_to(Path.home() / ".codex/auth.json")
    (home / "config.toml").write_text(
        'model_provider = "openai"\n'
        'model = "gpt-5.5"\n'
        'model_reasoning_effort = "low"\n'
        'sandbox_mode = "read-only"\n',
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["CODEX_HOME"] = str(home)
    return env


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    logs = WORK / "extraction_logs"
    logs.mkdir(parents=True, exist_ok=True)
    inputs = sorted(INPUTS.glob("batch-*.json"))
    if args.limit:
        inputs = inputs[: args.limit]

    def process(index: int, input_path: Path) -> tuple[str, str]:
        output_path = OUTPUTS / input_path.name
        if output_path.exists() and output_path.stat().st_size > 100:
            return ("skip", output_path.name)
        batch_text = input_path.read_text(encoding="utf-8")
        command = [
            "codex",
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--output-schema",
            str(SCHEMA),
            "--output-last-message",
            str(output_path),
            "-",
        ]
        log_path = logs / f"{input_path.stem}.log"
        with log_path.open("w", encoding="utf-8") as log:
            result = subprocess.run(
                command,
                input=f"{PROMPT}\n\n输入语料：\n{batch_text}",
                text=True,
                cwd=ROOT,
                env=minimal_codex_env(input_path.stem),
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        if result.returncode:
            return ("failed", input_path.name)
        return ("done", input_path.name)

    failures = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {
            pool.submit(process, index, path): (index, path)
            for index, path in enumerate(inputs, start=1)
        }
        for future in as_completed(futures):
            index, path = futures[future]
            status, name = future.result()
            print(f"{status} {index:02d}/{len(inputs)} {name}", flush=True)
            if status == "failed":
                failures.append(path)
    if failures:
        raise SystemExit(
            "Failed batches: " + ", ".join(path.name for path in failures)
        )


if __name__ == "__main__":
    main()
