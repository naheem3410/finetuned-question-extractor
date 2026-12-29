"""Records that describe what happened during one run of the tool."""

from typing import Literal

from pydantic import BaseModel, Field

from json_extractor.records import CheckResult


class CheckFailure(BaseModel):
    """One thing that went wrong, and why."""

    piece: int | None = None
    question: str | None = None
    check: str
    reasons: list[str] = Field(default_factory=list)


class FileReport(BaseModel):
    """What happened to one input file."""

    file: str
    status: Literal["ok", "failed"] = "ok"
    error: str | None = None
    output_file: str | None = None
    pieces: int = 0
    questions: int = 0
    questions_passed: int = 0
    rejected: int = 0
    failures: list[CheckFailure] = Field(default_factory=list)


class CheckTotals(BaseModel):
    """How often a check ran and how often it failed."""

    total: int = 0
    failed: int = 0


class RunReport(BaseModel):
    """Everything about one run over a folder."""

    started_at: str
    finished_at: str = ""
    model: str = ""
    ocr: str = ""
    files: list[FileReport] = Field(default_factory=list)
    check_totals: dict[str, CheckTotals] = Field(default_factory=dict)

    def count(self, result: CheckResult) -> None:
        """Add one check result to the totals."""
        totals = self.check_totals.setdefault(result.check, CheckTotals())
        totals.total += 1
        if not result.passed:
            totals.failed += 1
