"""Writes the JSON file for one input file."""

from pathlib import Path

from json_extractor.records import ExtractionFile, Question


class JsonWriter:
    """Output name is the input file name plus .json, so paper.pdf and paper.txt never clash."""

    def __init__(self, output_dir: Path) -> None:
        self._output_dir = output_dir

    def write(self, source: Path, questions: list[Question]) -> Path:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        target = self._output_dir / f"{source.name}.json"
        content = ExtractionFile(source_file=source.name, questions=questions)
        target.write_text(content.model_dump_json(indent=2), encoding="utf-8")
        return target
