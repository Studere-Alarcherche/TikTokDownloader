from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ReportCandidate:
    report_id: str
    title: str
    artifact_ref: str
    promotion_status: str
    evidence_refs: list[str]


def promote_report(candidate: ReportCandidate, *, confirmed: bool) -> ReportCandidate:
    if not confirmed:
        raise ValueError("report promotion requires explicit confirmation")
    if not candidate.evidence_refs:
        raise ValueError("report promotion requires at least one evidence reference")
    if candidate.promotion_status != "candidate":
        raise ValueError(f"cannot promote report with status {candidate.promotion_status}")
    return replace(candidate, promotion_status="promoted")
