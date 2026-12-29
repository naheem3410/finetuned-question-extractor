"""Runs the steps in order for every file in a folder."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from json_extractor.answers import answers_agree
from json_extractor.checks import CheckRunner
from json_extractor.checks.schema import validate_item
from json_extractor.cutter.base import Cutter
from json_extractor.finder.base import QuestionFinder
from json_extractor.joiner import Joiner
from json_extractor.model.extractor import Extractor
from json_extractor.readers import SourceLoader
from json_extractor.records import Question
from json_extractor.report import CheckFailure, FileReport, RunReport
from json_extractor.writers import JsonWriter, ReportWriter

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class Pipeline:
    """All parts are handed in, so tests can use fakes for the model and the OCR."""

    def __init__(
        self,
        loader: SourceLoader,
        finder: QuestionFinder,
        cutter: Cutter,
        extractor: Extractor,
        runner: CheckRunner,
        joiner: Joiner,
        json_writer: JsonWriter,
        report_writer: ReportWriter,
        model_name: str = "",
        ocr_name: str = "",
    ) -> None:
        self._loader = loader
        self._finder = finder
        self._cutter = cutter
        self._extractor = extractor
        self._runner = runner
        self._joiner = joiner
        self._json_writer = json_writer
        self._report_writer = report_writer
        self._model_name = model_name
        self._ocr_name = ocr_name

    def run_folder(self, input_dir: Path) -> tuple[RunReport, Path]:
        """Process every supported file in the folder. Returns the report and its path."""
        if not input_dir.is_dir():
            raise FileNotFoundError(f"Input folder not found: {input_dir}")
        report = RunReport(started_at=_now(), model=self._model_name, ocr=self._ocr_name)
        for path in sorted(input_dir.iterdir()):
            if not path.is_file() or path.name.startswith(("~$", ".")):
                continue
            if not self._loader.supports(path):
                logger.info("Skipping %s: unsupported file type", path.name)
                continue
            report.files.append(self.process_file(path, report))
        report.finished_at = _now()
        return report, self._report_writer.write(report)

    def process_file(self, path: Path, report: RunReport) -> FileReport:
        """Process one file. A failure is recorded in the report and never raised."""
        logger.info("Processing %s", path.name)
        file_report = FileReport(file=path.name)
        try:
            self._process(path, report, file_report)
        except Exception as error:  # one bad file must not stop the run
            logger.exception("Failed on %s", path.name)
            file_report.status = "failed"
            file_report.error = f"{type(error).__name__}: {error}"
        return file_report

    def _process(self, path: Path, report: RunReport, file_report: FileReport) -> None:
        text = self._loader.read(path)
        pieces = self._cutter.cut(text, self._finder.find(text))
        file_report.pieces = len(pieces)
        groups: list[list[Question]] = []
        for piece in pieces:
            output = self._extractor.extract(piece)
            for result in self._runner.run_piece(output.raw):
                report.count(result)
                if not result.passed:
                    file_report.failures.append(
                        CheckFailure(piece=piece.index, check=result.check, reasons=result.reasons)
                    )
            if output.items is None:
                file_report.failures.append(
                    CheckFailure(
                        piece=piece.index, check="extract", reasons=[output.error or "No output"]
                    )
                )
                continue
            groups.append(self._handle_items(output.items, piece.index, text, report, file_report))
        questions = self._joiner.join(groups)
        file_report.questions = len(questions)
        file_report.questions_passed = sum(1 for q in questions if q.passed_checks)
        file_report.output_file = str(self._json_writer.write(path, questions))

    def _handle_items(
        self,
        items: list[dict[str, Any]],
        piece_index: int,
        text: str,
        report: RunReport,
        file_report: FileReport,
    ) -> list[Question]:
        questions: list[Question] = []
        for item in items:
            question, schema_reasons = validate_item(item)
            label = str(item.get("question_number") or item.get("question_text", ""))[:40]
            results = self._runner.run_item(item, text)
            for result in results:
                report.count(result)
                if not result.passed:
                    file_report.failures.append(
                        CheckFailure(
                            piece=piece_index, question=label, check=result.check, reasons=result.reasons
                        )
                    )
            if question is None:
                file_report.rejected += 1
                if not any(r.check == "schema" for r in results):
                    file_report.failures.append(
                        CheckFailure(
                            piece=piece_index, question=label, check="schema", reasons=schema_reasons
                        )
                    )
                continue
            question.answers_agree = answers_agree(question)
            question.passed_checks = all(result.passed for result in results)
            questions.append(question)
        return questions
