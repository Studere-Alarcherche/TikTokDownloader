# 拼多多统一知识处理管线

输入：

- `data/video_evidence.json`：从视频逐字稿中提炼出的可复用事实，不发布到 Obsidian。
- `/Users/apple/Downloads/PDD_prepack_windows/cleaned_articles`：公众号原文清洗结果，不发布到 Obsidian。

发布：

```bash
uv run python -m pdd_knowledge_pipeline.publish_unified_knowledge
```

发布器统一抽取、去重、按主题重排，再原子替换 Obsidian 中的知识库。最终只保留关键问题、系列文章、高频概念、底层逻辑、Skills 和 SOP；不保留逐字稿、公众号全文、整理状态或重复副本。

`prepare_corpus.py`、`run_extraction.py` 和 `extraction_schema.json` 只用于重新生成视频证据数据。日常发布不依赖旧知识库目录。
