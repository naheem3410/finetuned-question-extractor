"""End to end tests: the command line from settings file to output folder."""

import json
from pathlib import Path

import pytest

from json_extractor.cli import main
from tests.helpers import make_docx

GOLDEN = Path(__file__).parent / "golden"


def _settings(tmp_path: Path, extra: str = "") -> Path:
    path = tmp_path / "settings.yaml"
    path.write_text(
        f"input_dir: {(tmp_path / 'in').as_posix()}\n"
        f"output_dir: {(tmp_path / 'out').as_posix()}\n"
        f"report_dir: {(tmp_path / 'reports').as_posix()}\n"
        "ocr:\n  name: fake\n"
        "model:\n  name: line\n"
        "logging:\n  level: WARNING\n  file: null\n" + extra,
        encoding="utf-8",
    )
    return path


def _inputs(tmp_path: Path) -> Path:
    folder = tmp_path / "in"
    folder.mkdir()
    return folder


def test_run_matches_the_golden_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The saved known good output must not change by accident."""
    (_inputs(tmp_path) / "paper.txt").write_text((GOLDEN / "paper.txt").read_text(encoding="utf-8"), encoding="utf-8")
    assert main(["run", "--config", str(_settings(tmp_path))]) == 0
    produced = (tmp_path / "out" / "paper.txt.json").read_text(encoding="utf-8")
    assert json.loads(produced) == json.loads((GOLDEN / "paper.txt.json").read_text(encoding="utf-8"))
    summary = capsys.readouterr().out
    assert "Questions: 3" in summary and "passed all checks: 3" in summary
    assert list((tmp_path / "reports").glob("run-*.json"))


def test_run_handles_text_and_word_files_together(tmp_path: Path) -> None:
    """Each input file gets its own JSON file."""
    folder = _inputs(tmp_path)
    (folder / "a.txt").write_text("1. First one\n", encoding="utf-8")
    make_docx(folder / "b.docx", ["1. Second one"])
    assert main(["run", "--config", str(_settings(tmp_path))]) == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["a.txt.json", "b.docx.json"]


def test_command_line_options_override_the_settings_file(tmp_path: Path) -> None:
    """--output-dir, --checks and --set all win over the file."""
    (_inputs(tmp_path) / "a.txt").write_text("1. First one\n", encoding="utf-8")
    other = tmp_path / "elsewhere"
    code = main(
        [
            "run", "--config", str(_settings(tmp_path)),
            "--output-dir", str(other),
            "--checks", "json_opens,schema",
            "--set", "cutter.max_chars=50",
        ]
    )
    assert code == 0
    assert (other / "a.txt.json").exists()
    report = json.loads(next((tmp_path / "reports").glob("run-*.json")).read_text(encoding="utf-8"))
    assert set(report["check_totals"]) == {"json_opens", "schema"}


def test_changing_the_part_name_clears_its_old_options(tmp_path: Path) -> None:
    """Options for one model are not passed to another one."""
    (_inputs(tmp_path) / "a.txt").write_text("1. First one\n", encoding="utf-8")
    config = _settings(tmp_path, "")
    text = config.read_text(encoding="utf-8").replace("model:\n  name: line\n", "model:\n  name: line\n  options:\n    bogus: 1\n")
    config.write_text(text, encoding="utf-8")
    assert main(["run", "--config", str(config)]) == 2
    assert main(["run", "--config", str(config), "--model", "line"]) == 0


def test_a_failed_file_gives_exit_code_1(tmp_path: Path) -> None:
    """The run finishes, but the exit code tells scripts something failed."""
    (_inputs(tmp_path) / "bad.docx").write_text("not a word file", encoding="utf-8")
    assert main(["run", "--config", str(_settings(tmp_path))]) == 1


@pytest.mark.parametrize(
    "extra",
    [["--set", "no_equals_sign"], ["--model", "does_not_exist"], ["--config", "missing.yaml"]],
)
def test_bad_input_gives_a_clear_error_and_exit_code_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], extra: list[str]
) -> None:
    """Settings problems are printed as one line, not as a traceback."""
    _inputs(tmp_path)
    args = ["run", "--config", str(_settings(tmp_path))] + extra
    if extra[0] == "--config":
        args = ["run"] + extra
    assert main(args) == 2
    assert capsys.readouterr().err.startswith("error:")


def test_missing_input_folder_gives_exit_code_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A wrong input folder is an error, not an empty run."""
    assert main(["run", "--config", str(_settings(tmp_path))]) == 2
    assert "Input folder not found" in capsys.readouterr().err


def test_train_without_the_packages_explains_what_to_install(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """On a laptop without the train group the command fails politely."""
    assert main(["train"]) == 2
    assert "train" in capsys.readouterr().err


def test_make_training_data_and_evaluate_commands(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The two helper commands run and print a summary."""
    texts, labels = tmp_path / "texts", tmp_path / "labels"
    texts.mkdir()
    labels.mkdir()
    (texts / "p1.txt").write_text("1. What is 2 + 2?\n", encoding="utf-8")
    (labels / "p1.json").write_text('[{"question_text": "What is 2 + 2?"}]', encoding="utf-8")
    assert main(["make-training-data", "--texts-dir", str(texts), "--labels-dir", str(labels), "--out-dir", str(tmp_path / "data")]) == 0
    assert "training and" in capsys.readouterr().out
    assert main(["evaluate", "--gold-dir", str(labels), "--predictions-dir", str(labels), "--json-out", str(tmp_path / "r.json")]) == 0
    assert "Fields correct" in capsys.readouterr().out
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["field_accuracy"] == 1.0
