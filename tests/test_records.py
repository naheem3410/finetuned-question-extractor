"""Tests for the records module."""

import pytest
from pydantic import ValidationError

from json_extractor.records import AnswerChoice, Diagram, ExtractionFile, Question

QUESTION_KEYS = [
    "question_number",
    "question_text",
    "answer_choices",
    "tables",
    "diagrams",
    "explanation",
    "subject",
    "topic",
    "exam_name",
    "exam_year",
    "exam_level",
    "marks",
    "difficulty",
    "answer_in_text",
    "model_answer",
    "answers_agree",
    "passed_checks",
]


def test_question_without_text_is_rejected() -> None:
    """A question needs question_text."""
    with pytest.raises(ValidationError):
        Question()


def test_question_with_only_text_has_empty_defaults() -> None:
    """Everything except the text is null or an empty list."""
    question = Question(question_text="What is 2 + 2")
    assert question.question_number is None
    assert question.marks is None
    assert question.model_answer is None
    assert question.answer_choices == []
    assert question.tables == []
    assert question.diagrams == []


@pytest.mark.parametrize("level", ["easy", "medium", "hard", None])
def test_difficulty_accepts_allowed_values(level: str | None) -> None:
    """Difficulty accepts easy, medium, hard or null."""
    question = Question(question_text="What is 2 + 2", difficulty=level)
    assert question.difficulty == level


def test_difficulty_rejects_other_values() -> None:
    """Any other difficulty word is an error."""
    with pytest.raises(ValidationError):
        Question(question_text="What is 2 + 2", difficulty="invalid")


@pytest.mark.parametrize("answers_agree", [True, False, None])
def test_answers_agree(answers_agree: bool | None) -> None:
    """answers_agree accepts true, false and null."""
    question = Question(question_text="What is 2 + 2", answers_agree=answers_agree)
    assert question.answers_agree == answers_agree


def test_answers_agree_rejects_other_values() -> None:
    """A word is not a valid answers_agree value."""
    with pytest.raises(ValidationError):
        Question(question_text="What is 2 + 2", answers_agree="invalid")


@pytest.mark.parametrize("data", [{"label": "A"}, {"text": "four"}])
def test_answer_choice_needs_label_and_text(data: dict[str, str]) -> None:
    """Both label and text are required."""
    with pytest.raises(ValidationError):
        AnswerChoice(**data)


def test_unknown_field_is_rejected() -> None:
    """Keys outside the agreed names are errors."""
    with pytest.raises(ValidationError):
        Question(question_text="What is 2 + 2", colour="red")


def test_numbers_are_turned_into_text_where_text_is_expected() -> None:
    """A model that writes 1 instead of "1" is still accepted."""
    question = Question(question_number=1, question_text="What is 2 + 2")
    assert question.question_number == "1"


def test_question_dict_uses_the_agreed_keys() -> None:
    """The dictionary keys match the agreed field names exactly."""
    data = Question(question_text="What is 2 + 2").model_dump()
    assert list(data) == QUESTION_KEYS


def test_question_round_trip() -> None:
    """A question survives a trip to a dictionary and back."""
    question = Question(
        question_number="4a",
        question_text="Solve $x^2 = 4$. See [table 1] and [image 1].",
        answer_choices=[AnswerChoice(label="A", text="2"), AnswerChoice(label="B", text="-2")],
        tables=[[{"x": "1", "y": "2"}]],
        diagrams=[Diagram(marker="[image 1]", description=None)],
        exam_year=2019,
        marks=2.5,
        difficulty="easy",
        answers_agree=True,
    )
    assert Question.model_validate(question.model_dump()) == question


def test_extraction_file_holds_source_and_questions() -> None:
    """One output file has a source name and a list of questions."""
    file = ExtractionFile(
        source_file="paper.pdf",
        questions=[Question(question_text="What is 2 + 2")],
    )
    data = file.model_dump()
    assert data["source_file"] == "paper.pdf"
    assert data["questions"][0]["question_text"] == "What is 2 + 2"


@pytest.mark.parametrize("field", ["answer_choices", "tables", "diagrams"])
def test_null_for_a_list_field_means_an_empty_list(field: str) -> None:
    """Models often write null where an empty list is meant."""
    question = Question(question_text="What is 2 + 2", **{field: None})
    assert getattr(question, field) == []
