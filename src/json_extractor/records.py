"""Typed records for extracted questions and for data passed between steps."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class _Record(BaseModel):
    """Base for all records: unknown keys are errors, numbers may become text."""

    model_config = ConfigDict(extra="forbid", coerce_numbers_to_str=True)


class AnswerChoice(_Record):
    """One option of a multiple choice question."""

    label: str
    text: str


class Diagram(_Record):
    """A diagram marker and its description, if the source text has one."""

    marker: str
    description: str | None = None


class Question(_Record):
    """One extracted exam question."""

    question_number: str | None = None
    question_text: str
    answer_choices: list[AnswerChoice] = Field(default_factory=list)
    tables: list[list[dict[str, str]]] = Field(default_factory=list)
    diagrams: list[Diagram] = Field(default_factory=list)
    explanation: str | None = None
    subject: str | None = None
    topic: str | None = None
    exam_name: str | None = None
    exam_year: int | None = None
    exam_level: str | None = None
    marks: int | float | None = None
    difficulty: Literal["easy", "medium", "hard"] | None = None
    answer_in_text: str | None = None
    model_answer: str | None = None
    answers_agree: bool | None = None
    passed_checks: bool | None = None

    @field_validator("answer_choices", "tables", "diagrams", mode="before")
    @classmethod
    def _null_means_none(cls, value: Any) -> Any:
        """A null where a list is expected means there is nothing, so it becomes []."""
        return [] if value is None else value


class ExtractionFile(_Record):
    """The content of one output file."""

    source_file: str
    questions: list[Question] = Field(default_factory=list)


class Message(_Record):
    """One chat message sent to a language model."""

    role: Literal["system", "user", "assistant"]
    content: str


class Piece(_Record):
    """A part of a document that is sent to the model in one call."""

    index: int
    text: str
    context: str = ""


class PieceOutput(_Record):
    """What the model returned for one piece, before any checking."""

    piece_index: int
    raw: str
    items: list[dict[str, Any]] | None = None
    error: str | None = None


class CheckResult(_Record):
    """The outcome of one check."""

    check: str
    passed: bool
    reasons: list[str] = Field(default_factory=list)
