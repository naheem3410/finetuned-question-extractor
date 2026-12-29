"""Tests for the training data builder and the training settings."""

import json
from pathlib import Path

import pytest

from json_extractor.model.prompts import SYSTEM_PROMPT
from json_extractor.settings import SettingsError
from json_extractor.training.config import TrainSettings, load_train_settings
from json_extractor.training.dataset import build_examples, make_training_data, split_examples
from json_extractor.training.trainer import run_training


def _pair(tmp_path: Path, name: str, labels: list[dict[str, object]]) -> tuple[Path, Path]:
    texts, label_dir = tmp_path / "texts", tmp_path / "labels"
    texts.mkdir(exist_ok=True)
    label_dir.mkdir(exist_ok=True)
    (texts / f"{name}.txt").write_text(f"1. Question {name}?\n", encoding="utf-8")
    (label_dir / f"{name}.json").write_text(json.dumps(labels), encoding="utf-8")
    return texts, label_dir


def test_an_example_is_the_same_prompt_the_tool_uses_plus_the_correct_answer(tmp_path: Path) -> None:
    """Training sees exactly what the model will see later."""
    texts, labels = _pair(
        tmp_path, "p1", [{"question_text": "Question p1?", "passed_checks": True, "answers_agree": True}]
    )
    (example,) = build_examples(texts, labels)
    roles = [message["role"] for message in example["messages"]]
    assert roles == ["system", "user", "assistant"]
    assert example["messages"][0]["content"] == SYSTEM_PROMPT
    assert example["messages"][1]["content"] == "Questions:\n1. Question p1?"
    answer = json.loads(example["messages"][2]["content"])
    assert answer[0]["question_text"] == "Question p1?"
    assert "passed_checks" not in answer[0] and "answers_agree" not in answer[0]
    assert "model_answer" in answer[0]


def test_a_label_that_breaks_the_schema_is_reported_with_its_file(tmp_path: Path) -> None:
    """Mistakes in the labels are caught before training."""
    texts, labels = _pair(tmp_path, "p1", [{"colour": "red"}])
    with pytest.raises(ValueError, match="p1.json, question 1"):
        build_examples(texts, labels)


def test_a_text_without_a_label_is_an_error(tmp_path: Path) -> None:
    """Every text needs its answer file."""
    texts, labels = _pair(tmp_path, "p1", [{"question_text": "x"}])
    (texts / "orphan.txt").write_text("1. x\n", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="orphan"):
        build_examples(texts, labels)


def test_split_is_stable_and_roughly_follows_the_fraction() -> None:
    """The same name always lands on the same side."""
    examples = [{"name": f"p{n}", "messages": []} for n in range(200)]
    train, validation = split_examples(examples, 0.2)
    assert train + validation != [] and len(train) + len(validation) == 200
    assert 20 < len(validation) < 60
    assert split_examples(examples, 0.2) == (train, validation)
    assert split_examples(examples, 0.0)[1] == []


def test_make_training_data_writes_both_files(tmp_path: Path) -> None:
    """train.jsonl and validation.jsonl hold one chat per line."""
    for name in ("a", "b", "c"):
        texts, labels = _pair(tmp_path, name, [{"question_text": f"Question {name}?"}])
    train, validation = make_training_data(texts, labels, tmp_path / "data", validation_fraction=0.0)
    assert (train, validation) == (3, 0)
    lines = (tmp_path / "data" / "train.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert list(json.loads(lines[0])) == ["messages"]
    assert (tmp_path / "data" / "validation.jsonl").read_text(encoding="utf-8") == ""


def test_make_training_data_with_no_texts_is_an_error(tmp_path: Path) -> None:
    """An empty folder is reported."""
    (tmp_path / "t").mkdir()
    (tmp_path / "l").mkdir()
    with pytest.raises(ValueError, match="No .txt"):
        make_training_data(tmp_path / "t", tmp_path / "l", tmp_path / "o")


def test_train_settings_defaults_and_overrides(tmp_path: Path) -> None:
    """Defaults match a 7B QLoRA run and a file can change them."""
    assert TrainSettings().learning_rate == 2e-4
    path = tmp_path / "train.yaml"
    path.write_text("lora_r: 32\nepochs: 2\n", encoding="utf-8")
    loaded = load_train_settings(path)
    assert loaded.lora_r == 32 and loaded.epochs == 2


def test_bad_train_settings_are_explained(tmp_path: Path) -> None:
    """Unknown keys and bad values give a readable error."""
    path = tmp_path / "train.yaml"
    path.write_text("lora_r: -1\nunknown_key: 1\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="lora_r"):
        load_train_settings(path)
    with pytest.raises(SettingsError, match="Cannot read"):
        load_train_settings(tmp_path / "missing.yaml")


def test_training_without_the_packages_says_what_to_install() -> None:
    """The heavy packages are imported only when training starts."""
    with pytest.raises(RuntimeError, match="train"):
        run_training(TrainSettings())
