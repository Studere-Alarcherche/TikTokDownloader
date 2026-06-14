import pytest

from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.decision_review import (
    DecisionReviewInput,
    list_latest_decision_reviews,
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


def test_initialize_schema_creates_decision_reviews_table(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    assert "decision_reviews" in {row["name"] for row in rows}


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
