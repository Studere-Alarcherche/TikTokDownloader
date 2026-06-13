# 拼多多统一知识层实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把视频稿和公众号文章统一消化为关键问题、系列文章、概念、底层逻辑、Skills 与 SOP，并彻底移除知识库内的来源全文层。

**Architecture:** 保留知识库外的原始语料作为输入。新增统一材料读取和主张归并模块，将视频抽取结果与公众号正文转换为同一 `EvidenceItem` 结构，按主题与语义聚合后一次性发布目标目录。发布器采用替换式构建，并在成功后删除来源层、重复副本和临时文件。

**Tech Stack:** Python 3.12、标准库 `dataclasses/json/pathlib/re/shutil`、Obsidian Markdown、`uv`

---

### Task 1: 建立统一材料模型

**Files:**
- Create: `pdd_knowledge_pipeline/unified_knowledge.py`
- Create: `tests/pdd_knowledge_pipeline/test_unified_knowledge.py`

- [ ] **Step 1: 写失败测试**

测试视频与公众号输入都被转换成相同结构，并过滤不增加判断的信息：

```python
def test_normalize_sources_to_evidence_items():
    items = normalize_sources(video_results=[VIDEO], article_documents=[ARTICLE])
    assert {item.source_type for item in items} == {"video", "article"}
    assert all(item.claim and item.topic for item in items)
    assert not any("关注公众号" in item.claim for item in items)
```

- [ ] **Step 2: 运行测试并确认失败**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: FAIL，模块或函数尚不存在。

- [ ] **Step 3: 实现最小统一模型**

实现：

```python
@dataclass(frozen=True)
class EvidenceItem:
    source_id: str
    source_type: str
    source_title: str
    source_url: str
    topic: str
    kind: str
    claim: str
    conditions: tuple[str, ...] = ()
    caveats: tuple[str, ...] = ()
    concepts: tuple[str, ...] = ()
```

视频读取 `key_questions/key_concepts/key_facts/reasoning_chain`；公众号按标题、段落和主题规则拆为最小主张。删除广告、情绪口号、重复背景和不含定义、判断、动作、指标关系、反例、风险或边界的段落。

- [ ] **Step 4: 运行测试并确认通过**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: PASS。

### Task 2: 合并语义同类项并保留增量信息

**Files:**
- Modify: `pdd_knowledge_pipeline/unified_knowledge.py`
- Modify: `tests/pdd_knowledge_pipeline/test_unified_knowledge.py`

- [ ] **Step 1: 写失败测试**

覆盖同义观点合并、条件补充和矛盾分流：

```python
def test_merge_same_claim_and_preserve_new_boundary():
    groups = merge_evidence([VIDEO_CLAIM, ARTICLE_CLAIM_WITH_BOUNDARY])
    assert len(groups) == 1
    assert groups[0].conditions == ("冷启动阶段",)
    assert groups[0].source_ids == ("V101", "GZH-0010")

def test_conflicting_claims_split_by_context():
    groups = merge_evidence([LOW_MARGIN_RULE, HIGH_MARGIN_RULE])
    assert {group.context for group in groups} == {"低毛利商品", "高毛利商品"}
```

- [ ] **Step 2: 运行测试并确认失败**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: FAIL，尚未实现归并。

- [ ] **Step 3: 实现归并**

按标准化文本 token 相似度、主题、概念和 kind 聚类。相同主张只留一个正文，合并来源；新增条件、反例和边界才追加。冲突观点必须生成明确上下文，不允许以“观点 A / 观点 B”无解释并列。

- [ ] **Step 4: 运行测试并确认通过**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: PASS。

### Task 3: 发布统一知识结构

**Files:**
- Create: `pdd_knowledge_pipeline/publish_unified_knowledge.py`
- Modify: `tests/pdd_knowledge_pipeline/test_unified_knowledge.py`
- Deprecate: `pdd_knowledge_pipeline/publish_local_knowledge.py`
- Deprecate: `pdd_knowledge_pipeline/integrate_gzh_articles.py`

- [ ] **Step 1: 写失败测试**

在临时目录发布后断言只存在目标层：

```python
def test_publish_contains_only_knowledge_layers(tmp_path):
    publish(groups=GROUPS, root=tmp_path)
    assert (tmp_path / "01-关键问题").is_dir()
    assert (tmp_path / "02-系列文章").is_dir()
    assert (tmp_path / "02-系列文章/高频概念").is_dir()
    assert (tmp_path / "03-底层逻辑").is_dir()
    assert (tmp_path / "04-Skills").is_dir()
    assert (tmp_path / "05-SOP").is_dir()
    assert not (tmp_path / "03-文稿").exists()
    assert not (tmp_path / "05-公众号文章").exists()
```

- [ ] **Step 2: 运行测试并确认失败**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: FAIL，统一发布器尚不存在。

- [ ] **Step 3: 实现替换式发布**

发布内容：

- 关键问题页：核心判断、诊断顺序、条件分支、动作、反例、停止条件。
- 系列文章：只在材料足以形成完整论证时生成，跨视频与公众号重写。
- 概念专题：工作定义、识别信号、边界、误判、相邻概念和动作影响。
- 底层逻辑：跨问题成立的稳定判断与指标关系。
- Skills：具备输入、判断、动作、反馈和停止条件的可执行协议。
- SOP：按主题给出操作顺序。

每页末尾只写紧凑来源清单，不创建来源笔记。

- [ ] **Step 4: 运行测试并确认通过**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: PASS。

### Task 4: 删除旧来源层与重复副本

**Files:**
- Modify: `pdd_knowledge_pipeline/publish_unified_knowledge.py`
- Delete after successful build:
  - `知识库/03-文稿/`
  - `知识库/05-公众号文章/`
  - 所有文件名结尾为 ` 2.md`、` 3.md` 的重复副本
  - 旧 `_索引/关系`、来源型索引和空壳候选页

- [ ] **Step 1: 增加清理测试**

```python
def test_cleanup_removes_source_layers_and_duplicate_copies(tmp_path):
    create_legacy_tree(tmp_path)
    cleanup_legacy_layers(tmp_path)
    assert not (tmp_path / "03-文稿").exists()
    assert not (tmp_path / "05-公众号文章").exists()
    assert not list(tmp_path.rglob("* 2.md"))
```

- [ ] **Step 2: 运行测试并确认失败**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: FAIL。

- [ ] **Step 3: 实现清理并保护目标层**

清理函数只允许删除设计稿列出的旧层和重复规则命中的文件；目标层在临时目录构建完成后再原子替换，构建失败不得破坏现有知识库。

- [ ] **Step 4: 运行测试并确认通过**

Run: `uv run pytest tests/pdd_knowledge_pipeline/test_unified_knowledge.py -q`

Expected: PASS。

### Task 5: 全量重建与验收

**Files:**
- Modify: `/Users/apple/Documents/Proustian/content/Operations/拼多多运营/知识库/**`

- [ ] **Step 1: 运行统一发布器**

Run:

```bash
PYTHONDONTWRITEBYTECODE=1 uv run python -B pdd_knowledge_pipeline/publish_unified_knowledge.py
```

Expected: 输出统一主张数、合并后判断数、文章数、概念数、Skill 数和删除文件数。

- [ ] **Step 2: 检查目录约束**

Run:

```bash
test ! -d "/Users/apple/Documents/Proustian/content/Operations/拼多多运营/知识库/03-文稿"
test ! -d "/Users/apple/Documents/Proustian/content/Operations/拼多多运营/知识库/05-公众号文章"
find "/Users/apple/Documents/Proustian/content/Operations/拼多多运营/知识库" -name "* 2.md" -o -name "* 3.md"
```

Expected: 两个 `test` 成功，`find` 无输出。

- [ ] **Step 3: 检查编码与内部链接**

运行 Python 验证所有文件是 UTF-8，并解析全部 `[[wikilink]]`；Expected: `INVALID_UTF8=0`、`BROKEN_LINKS=0`。

- [ ] **Step 4: 检查信息密度**

搜索来源层术语和无效状态：

```bash
rg -n "公众号文章|视频文稿|整理中|待人工|机械校准|原始来源记录" \
  "/Users/apple/Documents/Proustian/content/Operations/拼多多运营/知识库"
```

Expected: 无来源层或加工状态命中；正文中的必要历史讨论不计入。

- [ ] **Step 5: 用 Obsidian CLI 验证入口**

Run:

```bash
obsidian vault="content" read path="Operations/拼多多运营/知识库/00-入口.md"
obsidian vault="content" search query="path:\"Operations/拼多多运营/知识库/05-公众号文章\""
```

Expected: 入口只展示知识层；来源目录搜索为 0。

- [ ] **Step 6: 运行完整测试**

Run:

```bash
uv run pytest tests/pdd_knowledge_pipeline tests/commerce_one -q
```

Expected: 全部通过。
