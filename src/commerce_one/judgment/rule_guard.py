from __future__ import annotations

from dataclasses import dataclass


STRONG_SPEND_ACTIONS = {
    "continue_burn",
    "increase_spend",
    "raise_roi",
    "scale_spend",
}
AGGRESSIVE_LINK_ACTIONS = {
    "aggressive_swing",
    "large_pullback",
    "wash_link",
}
MIN_SAMPLE_DAYS_FOR_AGGRESSIVE_ACTIONS = 3


@dataclass(frozen=True)
class RuleGuardInput:
    has_profit: bool
    has_sku_mix: bool
    has_recent_actions: bool
    sample_days: int | None = None


@dataclass(frozen=True)
class ProposedAction:
    action_type: str
    text: str
    primary_variable: str
    observation_window: str
    rollback_condition: str


@dataclass(frozen=True)
class RuleGuardResult:
    allowed: bool
    forbidden_actions: list[str]
    violations: list[str]


def evaluate_actions(
    context: RuleGuardInput, actions: list[ProposedAction]
) -> RuleGuardResult:
    forbidden_actions: list[str] = []
    violations: list[str] = []

    for action in actions:
        if not context.has_profit and action.action_type in STRONG_SPEND_ACTIONS:
            forbidden_actions.append(action.action_type)
            violations.append(f"missing profit blocks {action.action_type}")

        if (
            not context.has_sku_mix
            and action.action_type == "judge_low_price_sku_pollution"
        ):
            forbidden_actions.append(action.action_type)
            violations.append(
                "missing SKU mix blocks low price SKU pollution judgment"
            )

        if (
            not context.has_recent_actions
            and action.action_type == "attribute_change_to_recent_action"
        ):
            forbidden_actions.append(action.action_type)
            violations.append("missing recent actions blocks human action attribution")

        if (
            context.sample_days is not None
            and context.sample_days < MIN_SAMPLE_DAYS_FOR_AGGRESSIVE_ACTIONS
            and action.action_type in AGGRESSIVE_LINK_ACTIONS
        ):
            forbidden_actions.append(action.action_type)
            violations.append(f"sample period too short blocks {action.action_type}")

        if not action.observation_window:
            violations.append(f"{action.action_type} missing observation_window")

        if not action.rollback_condition:
            violations.append(f"{action.action_type} missing rollback_condition")

    primary_variables = {
        action.primary_variable.strip()
        for action in actions
        if action.primary_variable.strip()
    }
    if len(primary_variables) > 1:
        violations.append("multiple primary variables in one decision is high risk")

    return RuleGuardResult(
        allowed=not violations,
        forbidden_actions=forbidden_actions,
        violations=violations,
    )
