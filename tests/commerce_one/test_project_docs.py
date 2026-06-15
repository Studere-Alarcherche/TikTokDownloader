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


def test_chat_first_protocol_keeps_ai_and_human_work_separated():
    protocol = Path("docs/commerce-one/CHAT_FIRST_INTAKE_PROTOCOL.md")

    assert protocol.exists()
    content = protocol.read_text(encoding="utf-8")
    assert "AI 的归 AI，人工的归人工" in content
    assert "query-intake.yaml" in content
    assert "最多 5 层澄清" in content
    assert "Chat-first" in content
    assert "PPT式成品" in content
    assert "OpenDesign 只做渲染层" in content
    assert "人工确认后才进入 Case Unit" in content
    assert "不自动进入正式知识库" in content
