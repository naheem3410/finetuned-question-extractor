"""Runs the model on a piece and reads its answer as a list of question dictionaries."""

import json
from typing import Any

from json_extractor.model.base import LanguageModel, ModelError
from json_extractor.model.prompts import build_messages
from json_extractor.records import Piece, PieceOutput


def parse_output(raw: str) -> tuple[list[dict[str, Any]] | None, str | None]:
    """Read the model text as JSON. Returns (items, error), exactly one is None."""
    try:
        data = json.loads(raw.strip())
    except json.JSONDecodeError as error:
        return None, f"Output is not valid JSON: {error}"
    if isinstance(data, dict) and isinstance(data.get("questions"), list):
        data = data["questions"]
    if not isinstance(data, list):
        return None, "Output is JSON but not a list of questions"
    if not all(isinstance(item, dict) for item in data):
        return None, "Output list contains items that are not objects"
    return data, None


class Extractor:
    """Sends a piece to the model and parses the reply."""

    def __init__(self, model: LanguageModel) -> None:
        self._model = model

    def extract(self, piece: Piece) -> PieceOutput:
        try:
            raw = self._model.complete(build_messages(piece))
        except ModelError as error:
            return PieceOutput(piece_index=piece.index, raw="", error=str(error))
        items, problem = parse_output(raw)
        return PieceOutput(piece_index=piece.index, raw=raw, items=items, error=problem)
