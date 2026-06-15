from pathlib import Path


def test_vnext_build_snapshot_preserves_iteration_context():
    snapshot = Path("docs/commerce-one/VNEXT_BUILD_SNAPSHOT.md")

    assert snapshot.exists()
    content = snapshot.read_text(encoding="utf-8")
    assert "最终愿景" in content
    assert "节点 41" in content
    assert "节点 50" in content
    assert "Material Card -> Context Packet -> Canonical Artifact" in content
    assert "Case Unit 候选" in content
    assert "SQLite 是事实源" in content
    assert "不自动进入正式知识库" in content
    assert "uv run pytest tests/commerce_one -q" in content
