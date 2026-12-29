"""Tests for the four checks and the runner."""

from typing import Any

import pytest

from json_extractor.checks import CheckRunner, CheckSubject, build_checks, check_registry
from json_extractor.checks.copied_text import CopiedTextCheck
from json_extractor.checks.json_opens import JsonOpensCheck
from json_extractor.checks.latex import LatexClosedCheck, latex_problems
from json_extractor.checks.schema import SchemaCheck, validate_item

SOURCE = "1. What is the capital of France?\nA. Paris\nB. Rome\nMarks: 2\nWAEC 2019\n"


def _item(**changes: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "question_number": "1",
        "question_text": "What is the capital of France?",
        "answer_choices": [{"label": "A", "text": "Paris"}, {"label": "B", "text": "Rome"}],
    }
    item.update(changes)
    return item


def test_json_opens_passes_valid_json_and_fails_broken_json() -> None:
    """Only readable JSON passes."""
    check = JsonOpensCheck()
    assert check.run(CheckSubject(raw_output="[]")).passed
    result = check.run(CheckSubject(raw_output="[oops"))
    assert not result.passed and "Not valid JSON" in result.reasons[0]


def test_schema_accepts_a_good_item_and_explains_a_bad_one() -> None:
    """Unknown keys and missing text are reported by field."""
    assert SchemaCheck().run(CheckSubject(item=_item())).passed
    result = SchemaCheck().run(CheckSubject(item={"colour": "red"}))
    assert not result.passed
    assert any("question_text" in reason for reason in result.reasons)
    assert any("colour" in reason for reason in result.reasons)


def test_validate_item_returns_a_question_or_reasons() -> None:
    """The helper gives either a record or a list of reasons."""
    question, reasons = validate_item(_item())
    assert question is not None and reasons == []
    question, reasons = validate_item(None)
    assert question is None and reasons


def test_copied_text_passes_exact_copies() -> None:
    """Text taken from the source passes, whatever the line breaks."""
    subject = CheckSubject(item=_item(marks=2, exam_year=2019), original_text=SOURCE)
    assert CopiedTextCheck().run(subject).passed


def test_copied_text_fails_changed_words() -> None:
    """A word that is not in the source is reported with its field."""
    subject = CheckSubject(item=_item(question_text="What is the capital of Spain?"), original_text=SOURCE)
    result = CopiedTextCheck().run(subject)
    assert not result.passed
    assert "question_text" in result.reasons[0]


def test_copied_text_ignores_formulas_and_markers() -> None:
    """LaTeX spans and [image 1] style markers may differ from the source."""
    source = "1. Solve x squared equals 4 and look at the figure above.\n"
    item = {"question_text": "Solve $x^2 = 4$ and look at the figure [image 1] above."}
    assert CopiedTextCheck().run(CheckSubject(item=item, original_text=source)).passed
    assert CopiedTextCheck().run(CheckSubject(item=item, original_text="1. Solve and look")).passed is False


def test_copied_text_checks_choices_tables_diagrams_and_numbers() -> None:
    """Every copied field is looked at, including nested ones."""
    item = _item(
        answer_choices=[{"label": "A", "text": "Berlin"}],
        tables=[[{"city": "Lagos", "pop": 15}]],
        diagrams=[{"marker": "[image 1]", "description": "a map of Nigeria"}],
        marks=7.0,
    )
    result = CopiedTextCheck().run(CheckSubject(item=item, original_text=SOURCE))
    text = " ".join(result.reasons)
    assert "answer_choices[0].text" in text
    assert "tables[0].city" in text
    assert "diagrams[0].description" in text
    assert "marks" in text


def test_copied_text_survives_odd_shapes() -> None:
    """Wrong shapes are left to the schema check and do not crash this one."""
    item = {"question_text": "What is the capital of France?", "answer_choices": "A, B", "tables": [1, "x"], "diagrams": 3}
    assert CopiedTextCheck().run(CheckSubject(item=item, original_text=SOURCE)).passed


def test_copied_text_and_latex_need_an_item() -> None:
    """Item checks fail clearly when given no item."""
    assert not CopiedTextCheck().run(CheckSubject()).passed
    assert not LatexClosedCheck().run(CheckSubject()).passed


@pytest.mark.parametrize(
    "text",
    [
        "Solve $x^2 + 1 = 0$ now",
        "$$\\frac{a}{b}$$",
        "\\(a + b\\) and \\[c\\]",
        "$\\left( \\frac{1}{2} \\right)$",
        "\\begin{align} a &= b \\end{align}",
        "It costs \\$5 only",
        "plain text with no maths",
    ],
)
def test_latex_problems_is_empty_for_good_latex(text: str) -> None:
    """Closed formulas give no problems."""
    assert latex_problems(text) == []


@pytest.mark.parametrize(
    "text, fragment",
    [
        ("Solve $x^2 + 1", "odd number of $"),
        ("$\\frac{a}{b$", "never closed"),
        ("$a}$", "no opening brace"),
        ("\\(a + b", "\\( and \\)"),
        ("\\[a + b", "\\[ and \\]"),
        ("$\\left( x$", "\\left and \\right"),
        ("\\begin{align} a = b", "never ended"),
        ("a = b \\end{align}", "no matching"),
    ],
)
def test_latex_problems_names_the_fault(text: str, fragment: str) -> None:
    """Each kind of mistake is reported."""
    assert any(fragment in problem for problem in latex_problems(text))


def test_latex_check_looks_in_every_text_field() -> None:
    """Broken LaTeX in choices, tables and descriptions is found."""
    item = _item(
        question_text="Fine $x$",
        explanation="Bad $x",
        answer_choices=[{"label": "A", "text": "$\\frac{1}{2$"}],
        tables=[[{"a": "$b"}]],
        diagrams=[{"marker": "[image 1]", "description": "$c"}],
        model_answer="$d",
    )
    result = LatexClosedCheck().run(CheckSubject(item=item))
    fields = " ".join(result.reasons)
    for name in ("explanation", "answer_choices[0].text", "tables[0].a", "diagrams[0].description", "model_answer"):
        assert name in fields
    assert "question_text" not in fields


def test_runner_runs_piece_checks_and_item_checks_separately() -> None:
    """Piece checks see the raw text, item checks see one question."""
    runner = CheckRunner(build_checks(["json_opens", "schema", "copied_text", "latex_closed"]))
    assert [r.check for r in runner.run_piece("[]")] == ["json_opens"]
    names = [r.check for r in runner.run_item(_item(), SOURCE)]
    assert names == ["schema", "copied_text", "latex_closed"]


def test_unknown_check_name_is_an_error() -> None:
    """A typo in the settings is caught when the checks are built."""
    with pytest.raises(ValueError, match="Unknown check"):
        build_checks(["json_opens", "nope"])


def test_all_checks_are_registered() -> None:
    """The four built in checks can be chosen by name."""
    assert {"json_opens", "schema", "copied_text", "latex_closed"} <= set(check_registry.names())


@pytest.mark.parametrize(
    "source, marks, expected",
    [
        ("Q1. Solve it (5 marks)", 5, True),
        ("Q1. Solve it. Marks: 5", 5, True),
        ("Q1. Solve it. [2 mks]", 2, True),
        ("1. Solve it. The answer is 5", 5, False),
        ("Q1. Solve it (15 marks)", 5, False),
    ],
)
def test_marks_must_be_stated_as_marks_in_the_source(source: str, marks: int, expected: bool) -> None:
    """A digit that appears anywhere is not enough to claim the marks."""
    item = {"question_text": "Solve it", "marks": marks}
    assert CopiedTextCheck().run(CheckSubject(item=item, original_text=source)).passed is expected
