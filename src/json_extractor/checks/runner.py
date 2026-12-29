"""Runs the enabled checks."""

from typing import Any

from json_extractor.checks.base import Check, CheckSubject, check_registry
from json_extractor.records import CheckResult


def build_checks(names: list[str]) -> list[Check]:
    """Create the checks named in the settings, in that order."""
    return [check_registry.create(name) for name in names]


class CheckRunner:
    """Piece checks run once per model reply, item checks once per question."""

    def __init__(self, checks: list[Check]) -> None:
        self._checks = checks

    def run_piece(self, raw_output: str) -> list[CheckResult]:
        subject = CheckSubject(raw_output=raw_output)
        return [check.run(subject) for check in self._checks if check.scope == "piece"]

    def run_item(self, item: dict[str, Any], original_text: str) -> list[CheckResult]:
        subject = CheckSubject(item=item, original_text=original_text)
        return [check.run(subject) for check in self._checks if check.scope == "item"]
