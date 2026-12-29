"""Check that LaTeX in the output is closed, so it can be shown without breaking."""

import re
from collections.abc import Iterator
from typing import Any

from json_extractor.checks.base import Check, CheckSubject, check_registry
from json_extractor.checks.text_utils import MATH
from json_extractor.records import CheckResult

_ENVIRONMENT = re.compile(r"\\(begin|end)\{([^}]*)\}")


def _brace_problem(span: str) -> str | None:
    depth = 0
    index = 0
    while index < len(span):
        char = span[index]
        if char == "\\":
            index += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                return "a closing brace has no opening brace"
        index += 1
    return "a brace is never closed" if depth else None


def latex_problems(text: str) -> list[str]:
    """List what is wrong with the LaTeX in text. An empty list means it is fine."""
    problems = []
    if text.replace("\\$", "").count("$") % 2:
        problems.append("odd number of $ signs")
    if len(re.findall(r"\\\(", text)) != len(re.findall(r"\\\)", text)):
        problems.append("\\( and \\) do not match")
    if len(re.findall(r"\\\[", text)) != len(re.findall(r"\\\]", text)):
        problems.append("\\[ and \\] do not match")
    for span in MATH.findall(text):
        brace = _brace_problem(span)
        if brace:
            problems.append(f"{brace} in '{span[:40]}'")
        if len(re.findall(r"\\left(?![A-Za-z])", span)) != len(
            re.findall(r"\\right(?![A-Za-z])", span)
        ):
            problems.append(f"\\left and \\right do not match in '{span[:40]}'")
    open_names: list[str] = []
    for kind, name in _ENVIRONMENT.findall(text):
        if kind == "begin":
            open_names.append(name)
        elif open_names and open_names[-1] == name:
            open_names.pop()
        else:
            problems.append(f"\\end{{{name}}} has no matching \\begin")
    problems.extend(f"\\begin{{{name}}} is never ended" for name in open_names)
    return problems


def _latex_fields(item: dict[str, Any]) -> Iterator[tuple[str, str]]:
    for key in ("question_text", "explanation", "model_answer"):
        if isinstance(item.get(key), str):
            yield key, item[key]
    choices = item.get("answer_choices")
    for position, choice in enumerate(choices if isinstance(choices, list) else []):
        if isinstance(choice, dict) and isinstance(choice.get("text"), str):
            yield f"answer_choices[{position}].text", choice["text"]
    tables = item.get("tables")
    for table_number, table in enumerate(tables if isinstance(tables, list) else []):
        for row in table if isinstance(table, list) else []:
            for column, cell in (row.items() if isinstance(row, dict) else []):
                if isinstance(cell, str):
                    yield f"tables[{table_number}].{column}", cell
    diagrams = item.get("diagrams")
    for position, diagram in enumerate(diagrams if isinstance(diagrams, list) else []):
        if isinstance(diagram, dict) and isinstance(diagram.get("description"), str):
            yield f"diagrams[{position}].description", diagram["description"]


@check_registry.register("latex_closed")
class LatexClosedCheck(Check):
    name = "latex_closed"
    scope = "item"

    def run(self, subject: CheckSubject) -> CheckResult:
        if subject.item is None:
            return CheckResult(check=self.name, passed=False, reasons=["No question data to check"])
        reasons: list[str] = []
        for field, value in _latex_fields(subject.item):
            reasons.extend(f"{field}: {problem}" for problem in latex_problems(value))
        return CheckResult(check=self.name, passed=not reasons, reasons=reasons)
