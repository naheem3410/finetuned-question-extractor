"""Writes the report of a whole run."""

from datetime import datetime
from pathlib import Path

from json_extractor.report import RunReport


class ReportWriter:
    """One report file per run, named after the time the report was written."""

    def __init__(self, report_dir: Path) -> None:
        self._report_dir = report_dir

    def write(self, report: RunReport) -> Path:
        self._report_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = self._report_dir / f"run-{stamp}.json"
        counter = 1
        while target.exists():
            target = self._report_dir / f"run-{stamp}-{counter}.json"
            counter += 1
        target.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        return target
