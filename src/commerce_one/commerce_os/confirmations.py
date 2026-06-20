from dataclasses import dataclass, replace


HIGH_RISK_ACTIONS = {
    "publish_listing",
    "edit_listing",
    "change_price",
    "change_ad_budget",
    "launch_ad_campaign",
    "pause_ad_campaign",
    "place_supplier_order",
    "pay_supplier",
    "promote_case",
    "connect_external_account",
    "export_sensitive_report",
}


@dataclass(frozen=True)
class ConfirmationAction:
    action_id: str
    action_type: str
    target_platform: str
    target_entity_id: str
    summary: str
    risk_level: str
    status: str


def create_confirmation_action(
    *,
    action_id: str,
    action_type: str,
    target_platform: str,
    target_entity_id: str,
    summary: str,
    risk_level: str,
) -> ConfirmationAction:
    status = "pending_review" if action_type in HIGH_RISK_ACTIONS else "draft"
    return ConfirmationAction(
        action_id=action_id,
        action_type=action_type,
        target_platform=target_platform,
        target_entity_id=target_entity_id,
        summary=summary,
        risk_level=risk_level,
        status=status,
    )


def approve_action(action: ConfirmationAction) -> ConfirmationAction:
    if action.status not in {"pending_review", "draft"}:
        raise ValueError(f"cannot approve action with status {action.status}")
    return replace(action, status="approved")


def execute_action(action: ConfirmationAction) -> ConfirmationAction:
    if action.action_type in HIGH_RISK_ACTIONS and action.status != "approved":
        raise ValueError("high-risk action must be approved before execution")
    return replace(action, status="executed")
