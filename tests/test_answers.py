"""Tests for the answer agreement rule."""

import pytest

from json_extractor.answers import answers_agree
from json_extractor.records import AnswerChoice, Question

CHOICES = [AnswerChoice(label="A", text="Paris"), AnswerChoice(label="B", text="Rome")]


def _question(text_answer: str | None, own_answer: str | None) -> Question:
    return Question(
        question_text="Capital of France?",
        answer_choices=CHOICES,
        answer_in_text=text_answer,
        model_answer=own_answer,
    )


@pytest.mark.parametrize(
    "text_answer, own_answer",
    [
        ("A", "A"),
        ("Option A is correct", "A"),
        ("The correct answer is A.", "(A)"),
        ("a", "Paris"),
        ("A. Paris", "Paris"),
        ("Paris", "paris."),
        ("Answer: A", "A is correct"),
    ],
)
def test_matching_answers_agree(text_answer: str, own_answer: str) -> None:
    """Letters, phrases and the choice text all reduce to the same answer."""
    assert answers_agree(_question(text_answer, own_answer)) is True


@pytest.mark.parametrize(
    "text_answer, own_answer",
    [("A", "B"), ("Option B is correct", "Paris"), ("Paris", "London")],
)
def test_different_answers_disagree(text_answer: str, own_answer: str) -> None:
    """Different answers give False."""
    assert answers_agree(_question(text_answer, own_answer)) is False


@pytest.mark.parametrize("text_answer, own_answer", [(None, "A"), ("A", None), (None, None)])
def test_missing_answer_gives_none(text_answer: str | None, own_answer: str | None) -> None:
    """With nothing to compare the result is null."""
    assert answers_agree(_question(text_answer, own_answer)) is None
