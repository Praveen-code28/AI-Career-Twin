"""Compact textual digests of artefacts for prompt context.

Full JSON is too verbose for a 7B model's context window; these digests keep
only what changes the quality of reasoning.
"""

from __future__ import annotations

from app.models.career import CareerTwin
from app.models.interview import InterviewSession, InterviewTurn
from app.models.resume import ResumeProfile
from app.services.text import truncate


def resume_digest(resume: ResumeProfile, *, max_chars: int = 4200) -> str:
    skills = ", ".join(
        f"{skill.name} ({skill.level.value}{f', {skill.years:g}y' if skill.years else ''})"
        for skill in resume.skills[:22]
    )
    experiences = []
    for experience in resume.experiences[:5]:
        period = " - ".join(filter(None, [experience.start_date, experience.end_date])) or "dates n/a"
        highlights = "; ".join(experience.highlights[:2])
        experiences.append(
            f"- {experience.title} @ {experience.company} ({period})" + (f": {highlights}" if highlights else "")
        )
    projects = ", ".join(f"{project.name} [{', '.join(project.technologies[:3])}]" for project in resume.projects[:5])
    education = "; ".join(
        f"{entry.degree or 'Degree'} {entry.field_of_study or ''} @ {entry.institution}".strip()
        for entry in resume.education[:3]
    )

    lines = [
        f"{resume.candidate_name} — {resume.headline or 'candidate'} "
        f"({resume.seniority}, {resume.total_years_experience:g} years)",
        f"Summary: {resume.summary}",
        f"Skills: {skills or 'not extracted'}",
        "Experience:",
        *(experiences or ["- none extracted"]),
    ]
    if projects:
        lines.append(f"Projects: {projects}")
    if education:
        lines.append(f"Education: {education}")
    return truncate("\n".join(lines), max_chars)


def career_twin_digest(twin: CareerTwin, *, max_chars: int = 2600) -> str:
    gaps = ", ".join(
        f"{gap.skill} ({gap.current_level.value}->{gap.required_level.value}, {gap.priority.value})"
        for gap in twin.gaps[:10]
    )
    recommendations = "; ".join(
        f"{item.skill} ({item.priority.value}, ~{item.estimated_hours}h)" for item in twin.recommendations[:8]
    )
    return truncate(
        "\n".join(
            [
                f"Target: {twin.target_role} | match {twin.match_score:.0f}/100 | {twin.readiness.value}",
                f"Summary: {twin.summary}",
                f"Gaps: {gaps or 'none'}",
                f"Recommendations: {recommendations or 'none'}",
                f"Differentiators: {', '.join(twin.differentiators[:5]) or 'none'}",
            ]
        ),
        max_chars,
    )


def interview_digest(turns: list[InterviewTurn], session: InterviewSession) -> str:
    lines = [
        f"Interview: {session.role}"
        + (f" at {session.company}" if session.company else "")
        + f" | {session.difficulty.value} | {session.status.value}",
    ]
    for turn in turns[-8:]:
        score = f"{turn.evaluation.overall_score:.0f}/100" if turn.evaluation else "unscored"
        answer = truncate(turn.answer or "(no answer)", 320)
        lines.append(f"- [{turn.round.value}] {turn.question.question}\n  Answer: {answer}\n  Score: {score}")
    return truncate("\n".join(lines), 5000)


__all__ = ["career_twin_digest", "interview_digest", "resume_digest"]
