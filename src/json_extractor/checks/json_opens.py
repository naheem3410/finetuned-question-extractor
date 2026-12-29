"""Check that the model output is readable JSON."""

import json

from json_extractor.checks.base import Check, CheckSubject, check_registry
from json_extractor.records import CheckResult


@check_registry.register("json_opens")
class JsonOpensCheck(Check):
    name = "json_opens"
    scope = "piece"

    def run(self, subject: CheckSubject) -> CheckResult:
        try:
            json.loads(subject.raw_output)
        except json.JSONDecodeError as error:
            return CheckResult(check=self.name, passed=False, reasons=[f"Not valid JSON: {error}"])
        return CheckResult(check=self.name, passed=True)
