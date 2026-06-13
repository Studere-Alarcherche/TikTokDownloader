from pathlib import Path

from commerce_one.core.db import connect, initialize_schema
from commerce_one.knowledge.cards import (
    import_knowledge_cards,
    query_knowledge_cards,
)


def test_initialize_schema_creates_knowledge_cards_table(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    table_names = {row["name"] for row in rows}
    assert "knowledge_cards" in table_names


def test_import_knowledge_cards_is_idempotent_and_queryable_by_problem_type(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    seed_path = tmp_path / "knowledge_cards.json"
    seed_path.write_text(
        """
        [
          {
            "id": "K-R08-001",
            "source_report": "R-08",
            "title": "先有诊断，后有动作",
            "problem_type": "action_decision",
            "principle": "操作不是对指标变化的条件反射，而是验证原因假设的实验。",
            "forbidden_outputs": ["看到掉量就直接降投产"],
            "required_evidence": ["利润", "最近操作"],
            "suggested_output_slot": ["判断", "禁止", "回看"],
            "citation_text": "先诊断后动作。",
            "source_path": "docs/R-08.md"
          },
          {
            "id": "K-R05-001",
            "source_report": "R-05",
            "title": "不能只看单项指标",
            "problem_type": "data_diagnosis",
            "principle": "数据诊断必须看规模、效率、结构、利润和时间。",
            "forbidden_outputs": ["只根据一个指标下结论"],
            "required_evidence": ["曝光", "点击率", "转化率", "利润"],
            "suggested_output_slot": ["证据", "缺口"],
            "citation_text": "不能用单项指标下结论。",
            "source_path": "docs/R-05.md"
          }
        ]
        """,
        encoding="utf-8",
    )

    with connect(db_path) as conn:
        initialize_schema(conn)
        first_result = import_knowledge_cards(conn, seed_path)
        second_result = import_knowledge_cards(conn, seed_path)
        cards = query_knowledge_cards(conn, problem_type="action_decision")

    assert first_result.imported_count == 2
    assert second_result.imported_count == 2
    assert len(cards) == 1
    assert cards[0].id == "K-R08-001"
    assert cards[0].forbidden_outputs == ["看到掉量就直接降投产"]


def test_default_knowledge_cards_seed_imports_action_decision_cards(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    seed_path = Path(__file__).resolve().parents[2] / "seeds" / "knowledge_cards.json"

    with connect(db_path) as conn:
        initialize_schema(conn)
        result = import_knowledge_cards(conn, seed_path)
        cards = query_knowledge_cards(conn, problem_type="action_decision")

    assert result.imported_count >= 4
    assert {card.id for card in cards} >= {"K-R08-001", "K-R08-002"}
