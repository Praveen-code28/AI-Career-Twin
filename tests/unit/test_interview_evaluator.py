from __future__ import annotations

from app.agents.interviewers.evaluator import _EvaluationDraft, _normalize_evaluation_draft


def test_flat_evaluation_scores_are_normalized() -> None:
    draft = _normalize_evaluation_draft(
        {
            "relevance": 9,
            "depth": 8,
            "structure": 7,
            "evidence": 6,
            "communication": 8,
            "role_fit": 9,
            "strengths": ["Clear ownership"],
        }
    )

    assert draft.scores.model_dump() == {
        "relevance": 9,
        "depth": 8,
        "structure": 7,
        "evidence": 6,
        "communication": 8,
        "role_fit": 9,
    }
    assert draft.strengths == ["Clear ownership"]


def test_nested_evaluation_scores_are_preserved() -> None:
    draft = _normalize_evaluation_draft(
        _EvaluationDraft.model_validate(
            {"scores": {"relevance": 9, "depth": 8}, "coaching_tip": "Give the result first."}
        )
    )

    assert draft.scores.relevance == 9
    assert draft.scores.depth == 8
    assert draft.coaching_tip == "Give the result first."
