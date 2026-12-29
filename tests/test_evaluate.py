"""Tests for scoring."""

import json
from pathlib import Path

from json_extractor.evaluate import evaluate, format_result, load_questions


def _write(path: Path, data: object) -> None:
    path.write_text(json.dumps(data), encoding="utf-8")


def _question(**changes: object) -> dict[str, object]:
    base: dict[str, object] = {
        "question_number": "1",
        "question_text": "What is 2 + 2?",
        "answer_choices": [{"label": "A", "text": "4"}],
        "marks": 2,
    }
    base.update(changes)
    return base


def test_identical_files_score_one(tmp_path: Path) -> None:
    """A perfect copy gives 100 percent on every field."""
    gold, pred = tmp_path / "gold", tmp_path / "pred"
    gold.mkdir()
    pred.mkdir()
    _write(gold / "a.json", {"source_file": "a", "questions": [_question()]})
    _write(pred / "a.json", [_question(marks=2.0)])
    result = evaluate(gold, pred)
    assert result.field_accuracy == 1.0
    assert result.files_compared == 1 and result.files_missing == 0


def test_a_wrong_field_lowers_only_that_field(tmp_path: Path) -> None:
    """Whitespace does not matter, content does."""
    gold, pred = tmp_path / "gold", tmp_path / "pred"
    gold.mkdir()
    pred.mkdir()
    _write(gold / "a.json", [_question()])
    _write(pred / "a.json", [_question(question_text="What   is 2 + 3?")])
    result = evaluate(gold, pred)
    assert result.per_field["question_text"] == 0.0
    assert result.per_field["question_number"] == 1.0
    assert 0.8 < result.field_accuracy < 1.0


def test_missing_prediction_file_and_missing_questions_count_as_wrong(tmp_path: Path) -> None:
    """Anything not predicted is an error."""
    gold, pred = tmp_path / "gold", tmp_path / "pred"
    gold.mkdir()
    pred.mkdir()
    _write(gold / "a.json", [_question(), _question(question_number="2")])
    _write(gold / "b.json", [_question()])
    _write(pred / "a.json", [_question()])
    result = evaluate(gold, pred)
    assert result.files_missing == 1
    assert result.questions_expected == 3 and result.questions_found == 1
    assert result.per_field["question_text"] < 0.5


def test_own_answer_is_scored_apart_and_by_meaning(tmp_path: Path) -> None:
    """Option A and A are the same answer."""
    gold, pred = tmp_path / "gold", tmp_path / "pred"
    gold.mkdir()
    pred.mkdir()
    _write(gold / "a.json", [_question(model_answer="A"), _question(model_answer="B")])
    _write(pred / "a.json", [_question(model_answer="Option A is correct"), _question(model_answer="A")])
    result = evaluate(gold, pred)
    assert result.own_answer_accuracy == 0.5


def test_rates_come_from_the_run_report_and_are_compared_with_targets(tmp_path: Path) -> None:
    """Valid JSON, LaTeX and copied text rates are read from the check totals."""
    gold, pred = tmp_path / "gold", tmp_path / "pred"
    gold.mkdir()
    pred.mkdir()
    _write(gold / "a.json", [_question()])
    _write(pred / "a.json", [_question()])
    report = tmp_path / "run.json"
    _write(
        report,
        {
            "check_totals": {
                "json_opens": {"total": 100, "failed": 0},
                "latex_closed": {"total": 10, "failed": 1},
            }
        },
    )
    result = evaluate(gold, pred, report)
    assert result.valid_json == 1.0
    assert result.latex_closed == 0.9
    assert result.copied_text is None
    assert result.meets_targets["valid_json"] is True
    assert result.meets_targets["latex_closed"] is False
    assert result.meets_targets["copied_text"] is None
    text = format_result(result)
    assert "Valid JSON" in text and "NO" in text and "n/a" in text


def test_load_questions_accepts_both_shapes(tmp_path: Path) -> None:
    """A bare list and an object with questions both work."""
    _write(tmp_path / "a.json", [{"question_text": "x"}])
    _write(tmp_path / "b.json", {"questions": [{"question_text": "y"}]})
    assert load_questions(tmp_path / "a.json")[0]["question_text"] == "x"
    assert load_questions(tmp_path / "b.json")[0]["question_text"] == "y"


def test_empty_gold_folder_gives_empty_result(tmp_path: Path) -> None:
    """With nothing to compare, the rates are None and no target is claimed as met."""
    result = evaluate(tmp_path, tmp_path)
    assert result.field_accuracy is None
    assert result.meets_targets["field_accuracy"] is None
