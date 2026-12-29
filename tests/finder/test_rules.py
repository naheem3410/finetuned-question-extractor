"""Tests for the rule based question finder."""

import logging

import pytest

from json_extractor.finder.rules import RuleQuestionFinder
from tests.helpers import FakeModel

PAPER = """WAEC 2019 Mathematics

1. What is 2 + 2?
A. 3
B. 4

2) Name a prime number.

Q3 Solve x + 1 = 2.

Question 4: Define a noun.
(a) give one example
5.5 cm is the length of the line.
"""


def _starts_text(text: str, starts: list[int]) -> list[str]:
    return [text[start:].splitlines()[0] for start in starts]


def test_finds_the_common_numbering_styles() -> None:
    """1. 2) Q3 and Question 4 are starts. Sub parts and decimals are not."""
    starts = RuleQuestionFinder().find(PAPER)
    assert _starts_text(PAPER, starts) == [
        "1. What is 2 + 2?",
        "2) Name a prime number.",
        "Q3 Solve x + 1 = 2.",
        "Question 4: Define a noun.",
    ]


def test_starts_are_offsets_of_line_beginnings() -> None:
    """Each start is the first character of its line."""
    for start in RuleQuestionFinder().find(PAPER):
        assert start == 0 or PAPER[start - 1] == "\n"


def test_numbered_parenthesis_style_is_found() -> None:
    """(1) at the start of a line starts a question."""
    text = "(1) First thing\n(2) Second thing\n"
    assert len(RuleQuestionFinder().find(text)) == 2


def test_model_is_not_asked_when_the_rules_are_enough() -> None:
    """Numbered text never reaches the model."""
    model = FakeModel(reply="[1]")
    RuleQuestionFinder(model=model).find(PAPER)
    assert model.seen == []


def test_model_is_asked_when_the_rules_find_nothing() -> None:
    """With no numbering the model names the lines where questions start."""
    text = "Name a river\nList two lakes\nGive a hill\nSay a sea\n"
    model = FakeModel(reply="[1, 3]")
    starts = RuleQuestionFinder(model=model).find(text)
    assert _starts_text(text, starts) == ["Name a river", "Give a hill"]
    assert len(model.seen) == 1


def test_model_positions_work_with_windows_line_endings() -> None:
    """Starts stay correct when lines end with two characters, and come back in order."""
    text = "Name a river\r\nList two lakes\r\nGive a hill\r\n"
    starts = RuleQuestionFinder(model=FakeModel(reply="[3, 2, 3]")).find(text)
    assert _starts_text(text, starts) == ["List two lakes", "Give a hill"]


def test_bad_model_reply_gives_no_starts() -> None:
    """Text that is not a JSON list changes nothing."""
    text = "Name a river\nList two lakes\n"
    assert RuleQuestionFinder(model=FakeModel(reply="no idea")).find(text) == []
    assert RuleQuestionFinder(model=FakeModel(reply='{"a": 1}')).find(text) == []


def test_out_of_range_line_numbers_are_ignored() -> None:
    """Line numbers that do not exist and non-numbers are skipped."""
    text = "Name a river\nList two lakes\n"
    starts = RuleQuestionFinder(model=FakeModel(reply='[0, 2, 99, "x"]')).find(text)
    assert _starts_text(text, starts) == ["List two lakes"]


def test_model_check_can_be_switched_off() -> None:
    """use_model_check=False never calls the model."""
    model = FakeModel(reply="[1]")
    assert RuleQuestionFinder(model=model, use_model_check=False).find("no numbers here") == []
    assert model.seen == []


def test_empty_text_has_no_starts() -> None:
    """Nothing to find, nothing to ask."""
    model = FakeModel()
    assert RuleQuestionFinder(model=model).find("   \n") == []
    assert model.seen == []


def test_number_jumps_are_logged(caplog: pytest.LogCaptureFixture) -> None:
    """A gap in the numbering is reported as a warning."""
    with caplog.at_level(logging.WARNING, logger="json_extractor"):
        RuleQuestionFinder().find("1. a\n2. b\n5. c\n")
    assert "jump from 2 to 5" in caplog.text
