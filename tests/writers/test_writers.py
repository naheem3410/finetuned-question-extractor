"""Tests for the JSON writer and the report writer."""

import json
from pathlib import Path

from json_extractor.records import Question
from json_extractor.report import CheckTotals, RunReport
from json_extractor.writers import JsonWriter, ReportWriter


def test_json_file_is_named_after_the_input_and_holds_the_questions(tmp_path: Path) -> None:
    """paper.pdf becomes paper.pdf.json with the source name and the questions."""
    target = JsonWriter(tmp_path / "out").write(
        Path("in/paper.pdf"), [Question(question_text="Wie geht es dir? \u00e9 $x$")]
    )
    assert target == tmp_path / "out" / "paper.pdf.json"
    data = json.loads(target.read_text(encoding="utf-8"))
    assert data["source_file"] == "paper.pdf"
    assert data["questions"][0]["question_text"] == "Wie geht es dir? \u00e9 $x$"


def test_non_ascii_text_is_written_as_is(tmp_path: Path) -> None:
    """Accents and symbols stay readable in the file."""
    target = JsonWriter(tmp_path).write(Path("a.txt"), [Question(question_text="caf\u00e9")])
    assert "caf\u00e9" in target.read_text(encoding="utf-8")


def test_report_files_never_overwrite_each_other(tmp_path: Path) -> None:
    """Two reports written in the same second get different names."""
    writer = ReportWriter(tmp_path / "reports")
    report = RunReport(started_at="now", check_totals={"schema": CheckTotals(total=2, failed=1)})
    first = writer.write(report)
    second = writer.write(report)
    assert first != second
    assert first.exists() and second.exists()
    assert json.loads(first.read_text(encoding="utf-8"))["check_totals"]["schema"]["failed"] == 1


def test_run_report_counts_check_results() -> None:
    """The totals grow by one for each result, and failures are counted."""
    from json_extractor.records import CheckResult

    report = RunReport(started_at="now")
    report.count(CheckResult(check="schema", passed=True))
    report.count(CheckResult(check="schema", passed=False, reasons=["x"]))
    assert report.check_totals["schema"].total == 2
    assert report.check_totals["schema"].failed == 1
