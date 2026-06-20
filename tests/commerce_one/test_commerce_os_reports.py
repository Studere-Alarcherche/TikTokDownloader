import pytest

from commerce_one.commerce_os.reports import ReportCandidate, promote_report


def test_report_candidate_cannot_promote_without_confirmation():
    candidate = ReportCandidate(
        report_id="r1",
        title="今日经营日报",
        artifact_ref="reports/r1.md",
        promotion_status="candidate",
        evidence_refs=["source-1"],
    )

    with pytest.raises(ValueError, match="requires explicit confirmation"):
        promote_report(candidate, confirmed=False)


def test_report_candidate_promotes_with_confirmation_and_evidence():
    candidate = ReportCandidate(
        report_id="r1",
        title="今日经营日报",
        artifact_ref="reports/r1.md",
        promotion_status="candidate",
        evidence_refs=["source-1"],
    )

    promoted = promote_report(candidate, confirmed=True)

    assert promoted.promotion_status == "promoted"
