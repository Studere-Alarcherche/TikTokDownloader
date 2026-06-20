import pytest

from commerce_one.commerce_os.confirmations import (
    HIGH_RISK_ACTIONS,
    ConfirmationAction,
    approve_action,
    create_confirmation_action,
    execute_action,
)


def test_high_risk_actions_include_external_writes():
    assert {"publish_listing", "change_price", "change_ad_budget", "pay_supplier"}.issubset(
        HIGH_RISK_ACTIONS
    )


def test_high_risk_action_starts_pending_review():
    action = create_confirmation_action(
        action_id="a1",
        action_type="change_price",
        target_platform="pdd",
        target_entity_id="listing-1",
        summary="测试链接建议降价 3 元",
        risk_level="medium",
    )

    assert action.status == "pending_review"


def test_execute_requires_approval():
    action = ConfirmationAction(
        action_id="a1",
        action_type="change_price",
        target_platform="pdd",
        target_entity_id="listing-1",
        summary="测试链接建议降价 3 元",
        risk_level="medium",
        status="pending_review",
    )

    with pytest.raises(ValueError, match="must be approved"):
        execute_action(action)

    approved = approve_action(action)
    executed = execute_action(approved)
    assert executed.status == "executed"
