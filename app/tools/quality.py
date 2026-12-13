"""Deterministic repository quality scoring.

Given a :class:`RepoSnapshot`, produce dimension scores and concrete issues.
Signals are deliberately conservative: a repository with no tests and no CI
should never score well, regardless of how nice the README is.
"""

from __future__ import annotations

from pydantic import BaseModel

from app.models.common import Issue, Severity
from app.models.project import CodeQuality, RepoSnapshot
from app.services.text import clamp
from app.tools.base import BaseTool, ToolContext


class QualityInput(BaseModel):
    snapshot: RepoSnapshot


class CodeQualityScorerTool(BaseTool):
    name = "code_quality_scorer"
    description = (
        "Score a repository's documentation, testing, architecture, activity, "
        "hygiene and security posture from deterministic signals."
    )
    tags = frozenset({"portfolio", "scoring"})
    input_model = QualityInput

    def build_input(self, context: ToolContext) -> QualityInput:
        snapshot = context.require("snapshot")
        if isinstance(snapshot, dict):
            snapshot = RepoSnapshot.model_validate(snapshot)
        return QualityInput(snapshot=snapshot)

    async def run(self, payload: QualityInput) -> CodeQuality:
        return score_repo(payload.snapshot)


def score_repo(snapshot: RepoSnapshot) -> CodeQuality:
    metrics = snapshot.metrics
    issues: list[Issue] = []
    rationale: list[str] = []

    # -- documentation ------------------------------------------------------
    docs = 0.0
    if metrics.has_readme:
        words = metrics.readme_words
        docs += 25
        docs += 45 * min(1.0, words / 700)
        rationale.append(f"README has ~{words} words.")
        if words < 120:
            issues.append(
                Issue(
                    code="thin_readme",
                    message="README is too short to show architectural thinking.",
                    severity=Severity.MEDIUM,
                    fix="Add problem framing, architecture diagram, setup, usage and trade-offs.",
                )
            )
    else:
        issues.append(
            Issue(
                code="missing_readme",
                message="No README found.",
                severity=Severity.HIGH,
                fix="Write a README with problem, design, setup and demo.",
            )
        )
    if metrics.doc_file_count >= 1:
        docs += 15
        rationale.append(f"{metrics.doc_file_count} documentation file(s) detected.")
    if metrics.has_license:
        docs += 8
    if snapshot.description:
        docs += 7
    if metrics.open_issues >= 0 and metrics.stars >= 5:
        docs += 5
    documentation = clamp(docs, 0, 100)

    # -- testing ------------------------------------------------------------
    testing = 0.0
    if metrics.has_tests:
        testing += 40
        testing += 30 * min(1.0, metrics.test_to_source_ratio / 0.25)
        testing += 10 * min(1.0, metrics.test_file_count / 8)
        rationale.append(
            f"{metrics.test_file_count} test file(s); test-to-source ratio {metrics.test_to_source_ratio:.2f}."
        )
    else:
        issues.append(
            Issue(
                code="no_tests",
                message="No test files detected — the strongest negative portfolio signal.",
                severity=Severity.HIGH,
                fix="Add unit tests for core logic and one integration test for the main flow.",
            )
        )
    if metrics.has_ci:
        testing += 20
        rationale.append("CI configuration detected.")
    else:
        issues.append(
            Issue(
                code="no_ci",
                message="No CI workflow detected.",
                severity=Severity.MEDIUM,
                fix="Add a GitHub Actions workflow that runs lint and tests on every push.",
            )
        )
    testing = clamp(testing, 0, 100)

    # -- architecture -------------------------------------------------------
    architecture = 45.0
    languages = len(snapshot.languages)
    if 1 <= languages <= 3:
        architecture += 10
    elif languages > 5:
        architecture -= 10
    if metrics.source_file_count >= 15:
        architecture += 12
    elif metrics.source_file_count >= 6:
        architecture += 6
    if metrics.has_docker:
        architecture += 10
        rationale.append("Containerised with a Dockerfile.")
    if metrics.has_typed_code:
        architecture += 8
    if metrics.test_to_source_ratio >= 0.2:
        architecture += 8
    if metrics.file_count > 400:
        architecture -= 5
    architecture = clamp(architecture, 0, 100)

    # -- activity -----------------------------------------------------------
    if snapshot.archived:
        activity = 15.0
        issues.append(
            Issue(
                code="archived_repo",
                message="Repository is archived.",
                severity=Severity.MEDIUM,
                fix="Pin a maintained fork or add recent follow-up commits.",
            )
        )
    elif metrics.commit_count_recent >= 20:
        activity = 95.0
    elif metrics.commit_count_recent >= 6:
        activity = 75.0
    elif metrics.commit_count_recent >= 1:
        activity = 50.0
    else:
        activity = 25.0
        issues.append(
            Issue(
                code="stale_repo",
                message="No commits in the last 90 days.",
                severity=Severity.LOW,
                fix="Ship a small improvement so the repo is clearly maintained.",
            )
        )
    rationale.append(f"{metrics.commit_count_recent} commit(s) in the last 90 days.")

    # -- hygiene ------------------------------------------------------------
    hygiene = 30.0
    hygiene += 15 if metrics.has_license else 0
    hygiene += 15 if metrics.has_readme else 0
    hygiene += 10 if snapshot.description else 0
    hygiene += 10 if snapshot.topics else 0
    hygiene += 10 if metrics.has_docker else 0
    hygiene += 10 if metrics.contributor_count >= 1 else 0
    hygiene = clamp(hygiene, 0, 100)
    if not metrics.has_license:
        issues.append(
            Issue(
                code="missing_license",
                message="No licence detected.",
                severity=Severity.LOW,
                fix="Add an MIT or Apache-2.0 licence so others can legally use it.",
            )
        )

    # -- security -----------------------------------------------------------
    security = 55.0
    if metrics.has_ci:
        security += 15
    if metrics.has_license:
        security += 5
    if metrics.has_typed_code:
        security += 5
    if snapshot.archived:
        security -= 15
    security = clamp(security, 0, 100)
    if not metrics.has_ci:
        issues.append(
            Issue(
                code="no_dependency_scan",
                message="No automated checks; dependency vulnerabilities can go unnoticed.",
                severity=Severity.LOW,
                fix="Enable Dependabot or a scheduled dependency audit in CI.",
            )
        )

    overall = round(
        0.15 * documentation
        + 0.25 * testing
        + 0.20 * architecture
        + 0.18 * activity
        + 0.12 * hygiene
        + 0.10 * security,
        1,
    )

    if metrics.contributor_count == 0 and metrics.source_file_count == 0:
        issues.append(
            Issue(
                code="empty_repo",
                message="Repository contains no analysable source files.",
                severity=Severity.HIGH,
                fix="Add the actual implementation, not just a README.",
            )
        )

    return CodeQuality(
        overall=overall,
        documentation=round(documentation, 1),
        testing=round(testing, 1),
        architecture=round(architecture, 1),
        activity=round(activity, 1),
        hygiene=round(hygiene, 1),
        security=round(security, 1),
        rationale=rationale,
        issues=issues,
    )


__all__ = ["CodeQualityScorerTool", "QualityInput", "score_repo"]
