from pathlib import Path
import json

import pytest

from pdd_knowledge_pipeline.unified_knowledge import (
    EvidenceItem,
    build_unified_knowledge,
    cleanup_legacy_layers,
    merge_evidence,
    normalize_sources,
    publish,
    is_publishable_claim,
    is_publishable_group,
    select_groups,
)


VIDEO = {
    "video_number": "V101",
    "clarified_title": "冷启动中的花费判断",
    "source": "https://www.douyin.com/video/101",
    "topic": "推广与投产",
    "key_facts": [
        {
            "statement": "冷启动阶段先观察花费速率，不要只看单日投产。",
            "kind": "操作规则",
            "caveat": "需要排除素材或库存异常。",
        }
    ],
}

ARTICLE = {
    "source_id": "GZH-0010",
    "title": "冷启动先看什么",
    "original_url": "https://mp.weixin.qq.com/s/example",
    "topic": "推广与投产",
    "claims": ["冷启动阶段应先观察花费速率，再判断投产是否稳定。", "关注公众号"],
}


def test_normalize_sources_to_evidence_items():
    items = normalize_sources(video_results=[VIDEO], article_documents=[ARTICLE])

    assert {item.source_type for item in items} == {"video", "article"}
    assert all(item.claim and item.topic for item in items)
    assert not any("关注公众号" in item.claim for item in items)


def test_merge_same_claim_and_preserve_sources():
    items = [
        EvidenceItem(
            source_id="V101",
            source_type="video",
            source_title="视频",
            source_url="",
            topic="推广与投产",
            kind="操作规则",
            claim="冷启动阶段先观察花费速率，不要只看单日投产。",
            conditions=("冷启动阶段",),
        ),
        EvidenceItem(
            source_id="GZH-0010",
            source_type="article",
            source_title="文章",
            source_url="",
            topic="推广与投产",
            kind="操作规则",
            claim="冷启动先看花费速率，再判断投产是否稳定。",
            caveats=("排除素材异常",),
        ),
    ]

    groups = merge_evidence(items)

    assert len(groups) == 1
    assert groups[0].source_ids == ("GZH-0010", "V101")
    assert groups[0].conditions == ("冷启动阶段",)
    assert groups[0].caveats == ("排除素材异常",)


def test_publish_contains_only_knowledge_layers(tmp_path):
    groups = merge_evidence(normalize_sources([VIDEO], [ARTICLE]))

    publish(groups=groups, root=tmp_path)

    assert (tmp_path / "01-关键问题").is_dir()
    assert (tmp_path / "02-系列文章").is_dir()
    assert (tmp_path / "02-系列文章/高频概念").is_dir()
    assert (tmp_path / "03-底层逻辑").is_dir()
    assert (tmp_path / "04-Skills").is_dir()
    assert (tmp_path / "05-SOP").is_dir()
    assert not (tmp_path / "03-文稿").exists()
    assert not (tmp_path / "05-公众号文章").exists()


def test_cleanup_removes_source_layers_and_duplicate_copies(tmp_path):
    (tmp_path / "03-文稿").mkdir()
    (tmp_path / "05-公众号文章").mkdir()
    duplicate = tmp_path / "01-关键问题" / "Q-001 2.md"
    duplicate.parent.mkdir()
    duplicate.write_text("duplicate", encoding="utf-8")
    keep = tmp_path / "01-关键问题" / "Q-001.md"
    keep.write_text("keep", encoding="utf-8")

    cleanup_legacy_layers(tmp_path)

    assert not (tmp_path / "03-文稿").exists()
    assert not (tmp_path / "05-公众号文章").exists()
    assert not list(tmp_path.rglob("* 2.md"))
    assert keep.exists()


def test_all_published_markdown_is_utf8(tmp_path):
    groups = merge_evidence(normalize_sources([VIDEO], [ARTICLE]))
    publish(groups=groups, root=tmp_path)

    for path in Path(tmp_path).rglob("*.md"):
        path.read_text(encoding="utf-8")


def test_select_groups_filters_topic_noise_and_keeps_both_source_types():
    items = normalize_sources(
        [
            VIDEO,
            {
                **VIDEO,
                "video_number": "V102",
                "key_facts": [{"statement": "供应商合作应该先谈账期。", "kind": "操作规则"}],
            },
        ],
        [ARTICLE],
    )

    selected = select_groups(merge_evidence(items), "推广与投产", limit=4)

    assert all("供应商" not in group.claim for group in selected)
    assert all(
        any(source.source_type == "video" for source in group.sources)
        for group in selected
    )


def test_build_uses_external_video_evidence_after_source_layers_are_deleted(tmp_path):
    knowledge_root = tmp_path / "知识库"
    article_source = tmp_path / "articles"
    video_source = tmp_path / "video_evidence.json"
    article_source.mkdir()
    video_source.write_text(json.dumps([VIDEO], ensure_ascii=False), encoding="utf-8")
    (article_source / "GZH-0010.md").write_text(
        '---\nsource_id: GZH-0010\ntitle: 冷启动先看什么\n'
        'original_url: "https://mp.weixin.qq.com/s/example"\n---\n\n'
        "**冷启动阶段应先观察花费速率，再判断投产是否稳定。**\n",
        encoding="utf-8",
    )

    counts = build_unified_knowledge(knowledge_root, article_source, video_source)

    assert counts["video_sources"] == 1
    assert (knowledge_root / "02-系列文章").is_dir()
    assert not (knowledge_root / "03-文稿").exists()


def test_build_refuses_to_replace_a_nonempty_knowledge_root(tmp_path):
    knowledge_root = tmp_path / "知识库"
    original = knowledge_root / "02-系列文章" / "我的系列主题文章.md"
    original.parent.mkdir(parents=True)
    original.write_text("必须保留", encoding="utf-8")
    article_source = tmp_path / "articles"
    video_source = tmp_path / "video_evidence.json"
    article_source.mkdir()
    video_source.write_text(json.dumps([VIDEO], ensure_ascii=False), encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to replace"):
        build_unified_knowledge(knowledge_root, article_source, video_source)

    assert original.read_text(encoding="utf-8") == "必须保留"


def test_publishable_claim_filter_removes_fragments_and_chatty_opinions():
    assert not is_publishable_claim("全站推广的核心数据指标")
    assert not is_publishable_claim("学院派运营把投产比公式背得滚瓜烂熟。")
    assert not is_publishable_claim("为什么不是转化率，其实根据我实际观察更看点击率。")
    assert not is_publishable_claim("这时候优先切换出价方式再观察投产比。")
    assert not is_publishable_claim("因为转化率本质就是一个链接变现的能力。")
    assert is_publishable_claim("订单量可拆解为曝光量乘以点击率再乘以转化率。")


def test_article_only_group_requires_a_standalone_sentence():
    fragment = merge_evidence(
        [
            EvidenceItem(
                source_id="GZH-1",
                source_type="article",
                source_title="文章",
                source_url="",
                topic="推广与投产",
                kind="补充判断",
                claim="a.投产比：优先选，流量上限高",
            )
        ]
    )[0]
    sentence = merge_evidence(
        [
            EvidenceItem(
                source_id="GZH-2",
                source_type="article",
                source_title="文章",
                source_url="",
                topic="推广与投产",
                kind="补充判断",
                claim="投产比必须结合真实利润和当前链接阶段共同判断。",
            )
        ]
    )[0]

    assert not is_publishable_group(fragment)
    assert is_publishable_group(sentence)
