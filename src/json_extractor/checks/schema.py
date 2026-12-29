"""Check that a question follows the agreed field names and types."""

from typing import Any

from pydantic import ValidationError

from json_extractor.checks.base import Check, CheckSubject, check_registry
from json_extractor.records import CheckResult, Question


def validate_item(item: dict[str, Any] | None) -> tuple[Question | None, list[str]]:
    """Turn a dictionary into a Question, or explain why it cannot be one."""
    if item is None:
        return None, ["No question data to check"]
    try:
        return Question.model_validate(item), []
    except ValidationError as error:
        reasons = []
        for problem in error.errors():
            place = ".".join(str(part) for part in problem["loc"]) or "question"
            reasons.append(f"{place}: {problem['msg']}")
        return None, reasons


@check_registry.register("schema")
class SchemaCheck(Check):
    name = "schema"
    scope = "item"

    def run(self, subject: CheckSubject) -> CheckResult:
        _, reasons = validate_item(subject.item)
        return CheckResult(check=self.name, passed=not reasons, reasons=reasons)
