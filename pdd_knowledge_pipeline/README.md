# 拼多多统一知识处理管线

输入：

- `data/video_evidence.json`：从视频逐字稿中提炼出的可复用事实，不发布到 Obsidian。
- `/Users/apple/Downloads/PDD_prepack_windows/cleaned_articles`：公众号原文清洗结果，不发布到 Obsidian。

生成预览：

```bash
uv run python -m pdd_knowledge_pipeline.publish_unified_knowledge
```

发布器统一抽取、去重、按主题重排，输出到拼多多运营目录下的
`.知识库-unified-preview`。它不会替换正式知识库；目标目录非空时会直接拒绝运行。

预览内容只包含关键问题、系列文章、高频概念、底层逻辑、Skills 和 SOP。
确认具体文件后只能做逐文件合并，禁止整库替换。

`prepare_corpus.py`、`run_extraction.py` 和 `extraction_schema.json` 只用于重新生成视频证据数据。日常发布不依赖旧知识库目录。
