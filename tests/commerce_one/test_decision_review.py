import pytest

from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.decision_review import (
    CaseUnitReviewNoteInput,
    DecisionReviewInput,
    KnowledgeSourceReviewNoteInput,
    RuleCandidateProcessingInput,
    RuleReviewNoteInput,
    list_latest_case_unit_review_notes,
    list_latest_decision_reviews,
    list_latest_knowledge_source_review_notes,
    list_latest_rule_candidate_processing,
    list_latest_rule_review_notes,
    list_knowledge_source_review_report,
    list_rule_effect_report,
    list_rule_revision_candidates,
    save_knowledge_source_review_note,
    save_case_unit_review_note,
    save_rule_candidate_processing,
    save_rule_review_note,
    save_decision_review,
)


def _insert_card(conn, card_id: str = "dc_test") -> None:
    conn.execute(
        """
        insert into decision_cards (
          id, target_id, own_link_id, problem_type, payload_json
        ) values (?, 'target', 'link', 'structured_diagnosis', '{}')
        """,
        (card_id,),
    )
    conn.commit()


def _insert_card_payload(
    conn, card_id: str, payload_json: str, *, created_at: str = "2026-06-14 10:00:00"
) -> None:
    conn.execute(
        """
        insert into decision_cards (
          id, target_id, own_link_id, problem_type, payload_json, created_at
        ) values (?, 'target', 'link', 'structured_diagnosis', ?, ?)
        """,
        (card_id, payload_json, created_at),
    )
    conn.commit()


def test_initialize_schema_creates_decision_reviews_table(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    assert "decision_reviews" in {row["name"] for row in rows}
    assert "knowledge_source_review_notes" in {row["name"] for row in rows}
    assert "rule_review_notes" in {row["name"] for row in rows}
    assert "rule_candidate_processing" in {row["name"] for row in rows}
    assert "case_unit_review_notes" in {row["name"] for row in rows}


def test_reviews_are_append_only_and_latest_review_is_selected(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card(conn)
        first_id = save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_test",
                outcome="unchanged",
                action_executed=False,
                observed_metrics="转化率无变化",
                notes="未执行动作，只观察",
            ),
        )
        second_id = save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_test",
                outcome="improved",
                action_executed=True,
                observed_metrics="转化率回升 8%",
                notes="只调整主销 SKU 优惠",
            ),
        )
        rows = conn.execute(
            """
            select id
            from decision_reviews
            where decision_card_id = ?
            order by reviewed_at, rowid
            """,
            ("dc_test",),
        ).fetchall()
        latest = list_latest_decision_reviews(conn, ["dc_test"])

    assert first_id.startswith("dr_")
    assert second_id.startswith("dr_")
    assert first_id != second_id
    assert len(rows) == 2
    assert latest["dc_test"].outcome == "improved"
    assert latest["dc_test"].action_executed is True
    assert latest["dc_test"].observed_metrics == "转化率回升 8%"


def test_save_review_rejects_unsupported_outcome(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card(conn)

        with pytest.raises(ValueError, match="unsupported review outcome"):
            save_decision_review(
                conn,
                DecisionReviewInput(
                    decision_card_id="dc_test",
                    outcome="great",
                    action_executed=True,
                ),
            )


def test_save_review_rejects_missing_decision_card(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(ValueError, match="decision card not found"):
            save_decision_review(
                conn,
                DecisionReviewInput(
                    decision_card_id="dc_missing",
                    outcome="inconclusive",
                    action_executed=False,
                ),
            )


def test_rule_effect_report_groups_review_outcomes_by_rule(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card_payload(
            conn, "dc_d04_1", '{"id": "dc_d04_1", "diagnosis_rule_id": "D-04"}'
        )
        _insert_card_payload(
            conn, "dc_d04_2", '{"id": "dc_d04_2", "diagnosis_rule_id": "D-04"}'
        )
        _insert_card_payload(
            conn, "dc_d01_1", '{"id": "dc_d01_1", "diagnosis_rule_id": "D-01"}'
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_d04_1",
                outcome="improved",
                action_executed=True,
            ),
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_d04_2",
                outcome="worse",
                action_executed=True,
            ),
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_d01_1",
                outcome="inconclusive",
                action_executed=False,
            ),
        )

        report = list_rule_effect_report(conn)

    assert [row.rule_id for row in report] == ["D-04", "D-01"]
    assert report[0].total_reviews == 2
    assert report[0].improved_count == 1
    assert report[0].unchanged_count == 0
    assert report[0].worse_count == 1
    assert report[0].inconclusive_count == 0
    assert report[0].sample_status == "样本不足"
    assert report[1].total_reviews == 1
    assert report[1].inconclusive_count == 1


def test_rule_effect_report_falls_back_to_d00_for_old_cards(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card_payload(conn, "dc_old", "{}")
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_old",
                outcome="unchanged",
                action_executed=False,
            ),
        )

        report = list_rule_effect_report(conn)

    assert len(report) == 1
    assert report[0].rule_id == "D-00"
    assert report[0].unchanged_count == 1


def test_knowledge_source_review_report_groups_outcomes_by_frozen_source(tmp_path):
    source_payload = """
    {
      "judgment_context": {
        "source_refs": [
          {
            "document_id": "SK-04",
            "title": "数据诊断",
            "layer": "skill",
            "source_path": "/knowledge/SK-04.md"
          }
        ]
      }
    }
    """
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card_payload(conn, "dc_source_1", source_payload)
        _insert_card_payload(conn, "dc_source_2", source_payload)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_source_1",
                outcome="improved",
                action_executed=True,
            ),
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_source_2",
                outcome="worse",
                action_executed=True,
            ),
        )

        report = list_knowledge_source_review_report(conn)

    assert len(report) == 1
    assert report[0].document_id == "SK-04"
    assert report[0].title == "数据诊断"
    assert report[0].layer == "skill"
    assert report[0].source_path == "/knowledge/SK-04.md"
    assert report[0].total_reviews == 2
    assert report[0].improved_count == 1
    assert report[0].worse_count == 1
    assert report[0].sample_status == "样本不足"


def test_knowledge_source_review_report_ignores_cards_without_source_refs(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card_payload(conn, "dc_old_source", "{}")
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_old_source",
                outcome="improved",
                action_executed=True,
            ),
        )

        report = list_knowledge_source_review_report(conn)

    assert report == []


def test_knowledge_source_review_notes_are_append_only_and_latest_is_selected(
    tmp_path,
):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        first_id = save_knowledge_source_review_note(
            conn,
            KnowledgeSourceReviewNoteInput(
                document_id="source-04",
                review_status="needs_more_samples",
                note="先补更多真实回看",
            ),
        )
        second_id = save_knowledge_source_review_note(
            conn,
            KnowledgeSourceReviewNoteInput(
                document_id="source-04",
                review_status="possibly_outdated",
                note="平台规则可能已经变化",
            ),
        )
        rows = conn.execute(
            """
            select id
            from knowledge_source_review_notes
            where document_id = ?
            order by created_at, rowid
            """,
            ("source-04",),
        ).fetchall()
        latest = list_latest_knowledge_source_review_notes(conn, ["source-04"])

    assert first_id.startswith("ksrn_")
    assert second_id.startswith("ksrn_")
    assert first_id != second_id
    assert len(rows) == 2
    assert latest["source-04"].review_status == "possibly_outdated"
    assert latest["source-04"].note == "平台规则可能已经变化"


def test_save_knowledge_source_review_note_rejects_invalid_status(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(
            ValueError, match="unsupported knowledge source review status"
        ):
            save_knowledge_source_review_note(
                conn,
                KnowledgeSourceReviewNoteInput(
                    document_id="source-04",
                    review_status="auto_reweight",
                    note="不要自动改变检索权重",
                ),
            )


def test_save_knowledge_source_review_note_rejects_empty_document_id(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(ValueError, match="document id is required"):
            save_knowledge_source_review_note(
                conn,
                KnowledgeSourceReviewNoteInput(
                    document_id=" ",
                    review_status="continue_using",
                    note="继续使用",
                ),
            )


def test_rule_review_notes_are_append_only_and_latest_note_is_selected(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        first_id = save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="needs_more_samples",
                note="还不能判断 D-04 是否过宽",
            ),
        )
        second_id = save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="revision_candidate",
                note="规则候选修订",
            ),
        )
        rows = conn.execute(
            """
            select id
            from rule_review_notes
            where rule_id = ?
            order by created_at, rowid
            """,
            ("D-04",),
        ).fetchall()
        latest = list_latest_rule_review_notes(conn, ["D-04"])

    assert first_id.startswith("rrn_")
    assert second_id.startswith("rrn_")
    assert first_id != second_id
    assert len(rows) == 2
    assert latest["D-04"].review_status == "revision_candidate"
    assert latest["D-04"].note == "规则候选修订"


def test_save_rule_review_note_rejects_invalid_status(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(ValueError, match="unsupported rule review status"):
            save_rule_review_note(
                conn,
                RuleReviewNoteInput(
                    rule_id="D-04",
                    review_status="auto_fix",
                    note="不要自动修",
                ),
            )


def test_save_rule_review_note_rejects_empty_rule_id(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(ValueError, match="rule id is required"):
            save_rule_review_note(
                conn,
                RuleReviewNoteInput(
                    rule_id=" ",
                    review_status="continue_observing",
                    note="继续观察",
                ),
            )


def test_rule_revision_candidates_include_latest_revision_candidate(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_card_payload(
            conn, "dc_d04_1", '{"id": "dc_d04_1", "diagnosis_rule_id": "D-04"}'
        )
        _insert_card_payload(
            conn, "dc_d04_2", '{"id": "dc_d04_2", "diagnosis_rule_id": "D-04"}'
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_d04_1",
                outcome="improved",
                action_executed=True,
            ),
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id="dc_d04_2",
                outcome="worse",
                action_executed=True,
            ),
        )
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="revision_candidate",
                note="规则候选修订",
            ),
        )

        candidates = list_rule_revision_candidates(conn)

    assert len(candidates) == 1
    assert candidates[0].rule_id == "D-04"
    assert candidates[0].total_reviews == 2
    assert candidates[0].improved_count == 1
    assert candidates[0].worse_count == 1
    assert candidates[0].note == "规则候选修订"
    assert candidates[0].sample_status == "样本不足"


def test_rule_revision_candidates_exclude_rules_when_latest_note_changes_status(
    tmp_path,
):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="revision_candidate",
                note="规则候选修订",
            ),
        )
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="continue_observing",
                note="先继续观察",
            ),
        )

        candidates = list_rule_revision_candidates(conn)

    assert candidates == []


def test_rule_revision_candidates_include_rules_without_review_rows(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-09",
                review_status="revision_candidate",
                note="新规则候选",
            ),
        )

        candidates = list_rule_revision_candidates(conn)

    assert len(candidates) == 1
    assert candidates[0].rule_id == "D-09"
    assert candidates[0].total_reviews == 0
    assert candidates[0].improved_count == 0
    assert candidates[0].unchanged_count == 0
    assert candidates[0].worse_count == 0
    assert candidates[0].inconclusive_count == 0
    assert candidates[0].sample_status == "样本不足"


def test_rule_candidate_processing_is_append_only_and_latest_is_selected(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        first_id = save_rule_candidate_processing(
            conn,
            RuleCandidateProcessingInput(
                rule_id="D-04",
                processing_status="deferred",
                note="先暂缓，等更多回看",
            ),
        )
        second_id = save_rule_candidate_processing(
            conn,
            RuleCandidateProcessingInput(
                rule_id="D-04",
                processing_status="draft_created",
                note="已形成修订草案",
            ),
        )
        latest = list_latest_rule_candidate_processing(conn, ["D-04"])

    assert first_id.startswith("rcp_")
    assert second_id.startswith("rcp_")
    assert first_id != second_id
    assert latest["D-04"].processing_status == "draft_created"
    assert latest["D-04"].note == "已形成修订草案"


def test_rule_candidate_processing_rejects_invalid_status(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(
            ValueError, match="unsupported rule candidate processing status"
        ):
            save_rule_candidate_processing(
                conn,
                RuleCandidateProcessingInput(
                    rule_id="D-04",
                    processing_status="auto_rewrite",
                    note="不要自动改规则",
                ),
            )


def test_rule_candidate_processing_rejects_empty_rule_id(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(ValueError, match="rule id is required"):
            save_rule_candidate_processing(
                conn,
                RuleCandidateProcessingInput(
                    rule_id=" ",
                    processing_status="reviewed",
                    note="已复盘",
                ),
            )


def test_case_unit_review_notes_are_append_only_and_latest_is_selected(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        first_id = save_case_unit_review_note(
            conn,
            CaseUnitReviewNoteInput(
                case_id="CASE-WEB-001",
                review_status="deferred",
                note="先观察 48 小时",
            ),
        )
        second_id = save_case_unit_review_note(
            conn,
            CaseUnitReviewNoteInput(
                case_id="CASE-WEB-001",
                review_status="knowledge_candidate",
                note="可以整理成知识候选，但不能自动入库",
            ),
        )
        latest = list_latest_case_unit_review_notes(conn, ["CASE-WEB-001"])

    assert first_id.startswith("cur_")
    assert second_id.startswith("cur_")
    assert first_id != second_id
    assert latest["CASE-WEB-001"].review_status == "knowledge_candidate"
    assert latest["CASE-WEB-001"].note == "可以整理成知识候选，但不能自动入库"


def test_case_unit_review_notes_reject_invalid_status(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)

        with pytest.raises(ValueError, match="unsupported case unit review status"):
            save_case_unit_review_note(
                conn,
                CaseUnitReviewNoteInput(
                    case_id="CASE-WEB-001",
                    review_status="auto_promote_to_knowledge",
                    note="不能自动写入知识库",
                ),
            )
