"""Integration tests: the pipeline with fake model and fake OCR."""

import json
from pathlib import Path

import pytest

from json_extractor.checks import CheckRunner, build_checks
from json_extractor.cutter.question_start import QuestionStartCutter
from json_extractor.finder.rules import RuleQuestionFinder
from json_extractor.joiner import Joiner
from json_extractor.model import Extractor
from json_extractor.model.base import LanguageModel
from json_extractor.pipeline import Pipeline
from json_extractor.readers import build_loader
from json_extractor.writers import JsonWriter, ReportWriter
from tests.helpers import FakeModel, FakeOcr, LineModel, make_blank_pdf

PAPER = "WAEC 2019\n\n1. What is 2 + 2?\n\n2. Name a prime number.\n"
CHECKS = ["json_opens", "schema", "copied_text", "latex_closed"]


def _pipeline(
    tmp_path: Path,
    model: LanguageModel,
    ocr_text: str = "scanned text",
    cutter: QuestionStartCutter | None = None,
) -> Pipeline:
    return Pipeline(
        loader=build_loader(FakeOcr(ocr_text)),
        finder=RuleQuestionFinder(),
        cutter=cutter or QuestionStartCutter(),
        extractor=Extractor(model),
        runner=CheckRunner(build_checks(CHECKS)),
        joiner=Joiner(),
        json_writer=JsonWriter(tmp_path / "out"),
        report_writer=ReportWriter(tmp_path / "reports"),
        model_name="test-model",
        ocr_name="fake",
    )


def _inputs(tmp_path: Path) -> Path:
    folder = tmp_path / "in"
    folder.mkdir()
    return folder


def test_a_text_file_becomes_a_json_file_with_passing_questions(tmp_path: Path) -> None:
    """Questions are found, written, and marked as passed."""
    folder = _inputs(tmp_path)
    (folder / "paper.txt").write_text(PAPER, encoding="utf-8")
    report, report_path = _pipeline(tmp_path, LineModel()).run_folder(folder)
    output = json.loads((tmp_path / "out" / "paper.txt.json").read_text(encoding="utf-8"))
    assert output["source_file"] == "paper.txt"
    assert [q["question_text"] for q in output["questions"]] == [
        "What is 2 + 2?",
        "Name a prime number.",
    ]
    assert all(q["passed_checks"] is True for q in output["questions"])
    assert report.files[0].questions == 2 and report.files[0].questions_passed == 2
    assert report.check_totals["json_opens"].total == 1
    assert report.check_totals["schema"].total == 2
    assert report_path.exists()


def test_a_scanned_pdf_goes_through_ocr(tmp_path: Path) -> None:
    """A PDF with no text layer is read by the OCR engine."""
    folder = _inputs(tmp_path)
    make_blank_pdf(folder / "scan.pdf")
    pipeline = _pipeline(tmp_path, LineModel(), ocr_text="1. What is 2 + 2?\n2. Name a prime number.")
    report, _ = pipeline.run_folder(folder)
    assert report.files[0].questions == 2


def test_one_bad_file_does_not_stop_the_others(tmp_path: Path) -> None:
    """A broken file is recorded as failed and the next file still runs."""
    folder = _inputs(tmp_path)
    (folder / "a_broken.docx").write_text("this is not a word file", encoding="utf-8")
    (folder / "b_good.txt").write_text(PAPER, encoding="utf-8")
    report, _ = _pipeline(tmp_path, LineModel()).run_folder(folder)
    by_name = {f.file: f for f in report.files}
    assert by_name["a_broken.docx"].status == "failed"
    assert by_name["a_broken.docx"].error
    assert by_name["b_good.txt"].status == "ok"
    assert (tmp_path / "out" / "b_good.txt.json").exists()


def test_unsupported_and_lock_files_are_skipped(tmp_path: Path) -> None:
    """Only readable kinds of file are processed."""
    folder = _inputs(tmp_path)
    (folder / "notes.xyz").write_text("x", encoding="utf-8")
    (folder / "~$paper.docx").write_text("x", encoding="utf-8")
    (folder / "sub").mkdir()
    report, _ = _pipeline(tmp_path, LineModel()).run_folder(folder)
    assert report.files == []


def test_missing_input_folder_is_an_error(tmp_path: Path) -> None:
    """A wrong folder name is reported, not ignored."""
    with pytest.raises(FileNotFoundError):
        _pipeline(tmp_path, LineModel()).run_folder(tmp_path / "nope")


def test_invalid_model_output_is_recorded_and_the_file_still_written(tmp_path: Path) -> None:
    """Bad JSON gives zero questions, a failed json_opens check and a reason."""
    folder = _inputs(tmp_path)
    (folder / "paper.txt").write_text(PAPER, encoding="utf-8")
    report, _ = _pipeline(tmp_path, FakeModel(reply="Sure! Here you go")).run_folder(folder)
    entry = report.files[0]
    assert entry.questions == 0
    assert report.check_totals["json_opens"].failed == 1
    assert {f.check for f in entry.failures} == {"json_opens", "extract"}
    assert (tmp_path / "out" / "paper.txt.json").exists()


def test_a_question_that_fails_the_schema_is_rejected_and_explained(tmp_path: Path) -> None:
    """Items that cannot be records are counted and listed with the reason."""
    folder = _inputs(tmp_path)
    (folder / "paper.txt").write_text(PAPER, encoding="utf-8")
    reply = json.dumps([{"question_text": "What is 2 + 2?"}, {"colour": "red"}])
    report, _ = _pipeline(tmp_path, FakeModel(reply=reply)).run_folder(folder)
    entry = report.files[0]
    assert entry.questions == 1 and entry.rejected == 1
    schema_failures = [f for f in entry.failures if f.check == "schema"]
    assert len(schema_failures) == 1
    assert any("colour" in reason for reason in schema_failures[0].reasons)


def test_a_question_with_changed_text_is_kept_but_marked_failed(tmp_path: Path) -> None:
    """The copied text check sets passed_checks to false and explains why."""
    folder = _inputs(tmp_path)
    (folder / "paper.txt").write_text(PAPER, encoding="utf-8")
    reply = json.dumps([{"question_text": "What is 3 + 3?"}])
    report, _ = _pipeline(tmp_path, FakeModel(reply=reply)).run_folder(folder)
    output = json.loads((tmp_path / "out" / "paper.txt.json").read_text(encoding="utf-8"))
    assert output["questions"][0]["passed_checks"] is False
    assert report.files[0].questions_passed == 0
    assert report.check_totals["copied_text"].failed == 1
    assert any(f.check == "copied_text" and f.question for f in report.files[0].failures)


def test_agreement_flag_is_worked_out_from_the_two_answers(tmp_path: Path) -> None:
    """answers_agree is true, false or null depending on the answers given."""
    folder = _inputs(tmp_path)
    (folder / "paper.txt").write_text(PAPER, encoding="utf-8")
    reply = json.dumps(
        [
            {"question_text": "What is 2 + 2?", "answer_in_text": "Option A", "model_answer": "A"},
            {"question_text": "Name a prime number.", "model_answer": "7"},
        ]
    )
    _pipeline(tmp_path, FakeModel(reply=reply)).run_folder(folder)
    questions = json.loads((tmp_path / "out" / "paper.txt.json").read_text(encoding="utf-8"))["questions"]
    assert questions[0]["answers_agree"] is True
    assert questions[1]["answers_agree"] is None


def test_long_papers_are_sent_in_several_pieces_and_joined_in_order(tmp_path: Path) -> None:
    """Small pieces give several model calls, with the result in question order."""
    folder = _inputs(tmp_path)
    (folder / "paper.txt").write_text(PAPER, encoding="utf-8")
    pipeline = _pipeline(tmp_path, LineModel(), cutter=QuestionStartCutter(max_chars=20))
    report, _ = pipeline.run_folder(folder)
    assert report.files[0].pieces == 2
    output = json.loads((tmp_path / "out" / "paper.txt.json").read_text(encoding="utf-8"))
    assert [q["question_number"] for q in output["questions"]] == ["1", "2"]
