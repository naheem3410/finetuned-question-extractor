"""Check that copied fields really come from the source text."""

import re
from collections.abc import Iterator
from typing import Any

from json_extractor.checks.base import Check, CheckSubject, check_registry
from json_extractor.checks.text_utils import literal_chunks, normalize
from json_extractor.records import CheckResult

_PLAIN_FIELDS = (
    "question_number",
    "question_text",
    "explanation",
    "exam_name",
    "exam_level",
    "answer_in_text",
)


def _as_text(value: Any) -> str | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (str, int, float)):
        return str(value)
    return None


def _marks_in_source(value: str, source: str) -> bool:
    """Marks count only when the text says so, like '5 marks' or 'Marks: 5'."""
    number = re.escape(value)
    unit = r"(?:marks?|mks?|points?|pts?)"
    pattern = rf"\b{number}\s*{unit}\b|\b{unit}\s*[:=(\[]?\s*{number}\b"
    return re.search(pattern, source, re.IGNORECASE) is not None


def _copied_values(item: dict[str, Any]) -> Iterator[tuple[str, str]]:
    """The fields that must be copies of the source, as (field name, text)."""
    for key in (*_PLAIN_FIELDS, "exam_year", "marks"):
        text = _as_text(item.get(key))
        if text is not None:
            yield key, text
    choices = item.get("answer_choices")
    for position, choice in enumerate(choices if isinstance(choices, list) else []):
        text = _as_text(choice.get("text")) if isinstance(choice, dict) else None
        if text is not None:
            yield f"answer_choices[{position}].text", text
    tables = item.get("tables")
    for table_number, table in enumerate(tables if isinstance(tables, list) else []):
        for row in table if isinstance(table, list) else []:
            for column, cell in (row.items() if isinstance(row, dict) else []):
                text = _as_text(cell)
                if text is not None:
                    yield f"tables[{table_number}].{column}", text
    diagrams = item.get("diagrams")
    for position, diagram in enumerate(diagrams if isinstance(diagrams, list) else []):
        text = _as_text(diagram.get("description")) if isinstance(diagram, dict) else None
        if text is not None:
            yield f"diagrams[{position}].description", text


@check_registry.register("copied_text")
class CopiedTextCheck(Check):
    """Formulas and markers may differ from the source. Everything else must match."""

    name = "copied_text"
    scope = "item"

    def run(self, subject: CheckSubject) -> CheckResult:
        if subject.item is None:
            return CheckResult(check=self.name, passed=False, reasons=["No question data to check"])
        source = normalize(subject.original_text)
        reasons = []
        for field, value in _copied_values(subject.item):
            if field == "marks":
                if not _marks_in_source(value, source):
                    reasons.append(f"marks is not stated in the source text: '{value}'")
                continue
            for chunk in literal_chunks(value):
                if chunk not in source:
                    reasons.append(f"{field} is not in the source text: '{chunk[:60]}'")
        return CheckResult(check=self.name, passed=not reasons, reasons=reasons)
