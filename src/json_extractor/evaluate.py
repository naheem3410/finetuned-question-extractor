"""Scores a run against files with the correct answers."""

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from json_extractor.answers import answer_key
from json_extractor.checks.text_utils import normalize
from json_extractor.records import AnswerChoice

# Fields copied from the text. Difficulty, the model's own answer and the flags are scored apart.
SCORED_FIELDS = (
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
    "answer_in_text",
)

TARGETS = {"valid_json": 0.99, "field_accuracy": 0.98, "latex_closed": 1.0, "copied_text": 1.0}


class EvaluationResult(BaseModel):
    """The measured numbers. A rate is None when there was nothing to measure."""

    files_compared: int = 0
    files_missing: int = 0
    questions_expected: int = 0
    questions_found: int = 0
    field_accuracy: float | None = None
    per_field: dict[str, float] = Field(default_factory=dict)
    own_answer_accuracy: float | None = None
    valid_json: float | None = None
    latex_closed: float | None = None
    copied_text: float | None = None
    meets_targets: dict[str, bool | None] = Field(default_factory=dict)


def load_questions(path: Path) -> list[dict[str, Any]]:
    """Read a bare list of questions or an object with a questions list."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("questions", [])
    return [item for item in data if isinstance(item, dict)]


def _canonical(value: Any) -> Any:
    """Make two values comparable: empty things are None, text is whitespace normalized."""
    if value in (None, "", [], {}):
        return None
    if isinstance(value, str):
        return normalize(value)
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_canonical(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _canonical(item) for key, item in value.items()}
    return value


def _choices(item: dict[str, Any]) -> list[AnswerChoice]:
    found = []
    for choice in item.get("answer_choices") or []:
        if isinstance(choice, dict) and {"label", "text"} <= choice.keys():
            found.append(AnswerChoice(label=str(choice["label"]), text=str(choice["text"])))
    return found


def _rate(failed: int, total: int) -> float | None:
    return None if total == 0 else 1 - failed / total


def evaluate(gold_dir: Path, predictions_dir: Path, report_path: Path | None = None) -> EvaluationResult:
    """Compare predictions with gold files of the same name, and read check rates from a report."""
    result = EvaluationResult()
    right = dict.fromkeys(SCORED_FIELDS, 0)
    total = 0
    own_right = own_total = 0
    for gold_file in sorted(gold_dir.glob("*.json")):
        gold = load_questions(gold_file)
        result.questions_expected += len(gold)
        predicted_file = predictions_dir / gold_file.name
        if predicted_file.exists():
            result.files_compared += 1
            predicted = load_questions(predicted_file)
        else:
            result.files_missing += 1
            predicted = []
        result.questions_found += len(predicted)
        for position, expected in enumerate(gold):
            found = predicted[position] if position < len(predicted) else {}
            for field in SCORED_FIELDS:
                total += 1
                if _canonical(expected.get(field)) == _canonical(found.get(field)):
                    right[field] += 1
            if expected.get("model_answer") is not None:
                own_total += 1
                choices = _choices(expected)
                mine = found.get("model_answer")
                if isinstance(mine, str) and answer_key(mine, choices) == answer_key(
                    str(expected["model_answer"]), choices
                ):
                    own_right += 1
    if total:
        questions = total // len(SCORED_FIELDS)
        result.field_accuracy = sum(right.values()) / total
        result.per_field = {field: right[field] / questions for field in SCORED_FIELDS}
    if own_total:
        result.own_answer_accuracy = own_right / own_total
    if report_path is not None:
        totals = json.loads(report_path.read_text(encoding="utf-8")).get("check_totals", {})
        for name, attribute in (
            ("json_opens", "valid_json"),
            ("latex_closed", "latex_closed"),
            ("copied_text", "copied_text"),
        ):
            entry = totals.get(name)
            if entry:
                setattr(result, attribute, _rate(entry["failed"], entry["total"]))
    for name, target in TARGETS.items():
        value = getattr(result, name)
        result.meets_targets[name] = None if value is None else value >= target
    return result


def format_result(result: EvaluationResult) -> str:
    """A short text table of the result."""

    def show(value: float | None) -> str:
        return "n/a" if value is None else f"{value * 100:.1f}%"

    lines = [
        f"Files compared: {result.files_compared}   missing: {result.files_missing}",
        f"Questions expected: {result.questions_expected}   found: {result.questions_found}",
        "",
        f"{'Measure':<28}{'Result':>10}{'Target':>10}  Met",
    ]
    for name, label in (
        ("valid_json", "Valid JSON"),
        ("field_accuracy", "Fields correct"),
        ("latex_closed", "LaTeX closed"),
        ("copied_text", "Copied text found"),
    ):
        met = result.meets_targets.get(name)
        verdict = "n/a" if met is None else ("yes" if met else "NO")
        lines.append(f"{label:<28}{show(getattr(result, name)):>10}{show(TARGETS[name]):>10}  {verdict}")
    lines.append(f"{'Own answer correct':<28}{show(result.own_answer_accuracy):>10}{'':>10}  (tracked only)")
    if result.per_field:
        lines += ["", "Per field:"] + [f"  {f:<18}{show(v):>8}" for f, v in result.per_field.items()]
    return "\n".join(lines)
