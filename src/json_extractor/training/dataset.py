"""Builds chat training files from pairs of text files and correct JSON files."""

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from json_extractor.evaluate import load_questions
from json_extractor.model.prompts import build_messages
from json_extractor.readers.plain_text import TextReader
from json_extractor.records import Message, Piece, Question

# Filled in by the tool after the model answers, so they are not part of the answer to learn.
_TOOL_FIELDS = {"passed_checks", "answers_agree"}


def _clean_answer(label_file: Path) -> str:
    """The correct JSON for one text, with every key present and checked."""
    cleaned = []
    for number, item in enumerate(load_questions(label_file), start=1):
        try:
            question = Question.model_validate(item)
        except ValidationError as error:
            raise ValueError(f"{label_file.name}, question {number}: {error}") from error
        cleaned.append(question.model_dump(exclude=_TOOL_FIELDS))
    return json.dumps(cleaned, ensure_ascii=False, separators=(",", ":"))


def build_examples(texts_dir: Path, labels_dir: Path) -> list[dict[str, Any]]:
    """Pair each name.txt with name.json. A text without a label file is an error."""
    reader = TextReader()
    examples = []
    for text_file in sorted(texts_dir.glob("*.txt")):
        label_file = labels_dir / f"{text_file.stem}.json"
        if not label_file.exists():
            raise FileNotFoundError(f"No label file for {text_file.name}: expected {label_file}")
        messages = build_messages(Piece(index=0, text=reader.read(text_file)))
        messages.append(Message(role="assistant", content=_clean_answer(label_file)))
        examples.append({"name": text_file.stem, "messages": [m.model_dump() for m in messages]})
    return examples


def split_examples(
    examples: list[dict[str, Any]], validation_fraction: float
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split by a hash of the name, so a name always lands on the same side."""
    train: list[dict[str, Any]] = []
    validation: list[dict[str, Any]] = []
    for example in examples:
        digest = hashlib.sha1(example["name"].encode("utf-8")).hexdigest()
        score = int(digest[:8], 16) / 0xFFFFFFFF
        (validation if score < validation_fraction else train).append(example)
    return train, validation


def _write_jsonl(path: Path, examples: list[dict[str, Any]]) -> None:
    lines = [json.dumps({"messages": e["messages"]}, ensure_ascii=False) for e in examples]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def make_training_data(
    texts_dir: Path, labels_dir: Path, out_dir: Path, validation_fraction: float = 0.1
) -> tuple[int, int]:
    """Write train.jsonl and validation.jsonl. Returns the two example counts."""
    examples = build_examples(texts_dir, labels_dir)
    if not examples:
        raise ValueError(f"No .txt files found in {texts_dir}")
    train, validation = split_examples(examples, validation_fraction)
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_jsonl(out_dir / "train.jsonl", train)
    _write_jsonl(out_dir / "validation.jsonl", validation)
    return len(train), len(validation)
