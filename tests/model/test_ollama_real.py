"""Real model test against a local Ollama. Run it on purpose with: uv run pytest -m real_model."""

import json
import urllib.request

import pytest

from json_extractor.model.extractor import Extractor
from json_extractor.model.ollama import OllamaModel
from json_extractor.records import Piece

pytestmark = pytest.mark.real_model


def _ollama_is_up() -> bool:
    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3).close()
    except OSError:
        return False
    return True


@pytest.mark.skipif(not _ollama_is_up(), reason="Ollama is not running")
def test_untouched_model_answers_a_small_piece() -> None:
    """The baseline model returns something the extractor can read or reject cleanly."""
    piece = Piece(
        index=0,
        context="WAEC 2019 Mathematics",
        text="1. What is 2 + 2?\nA. 3\nB. 4\nC. 5\nAnswer: B\n",
    )
    output = Extractor(OllamaModel(timeout=300)).extract(piece)
    print("RAW MODEL OUTPUT:", output.raw)
    assert output.raw
    assert output.error is None or "valid JSON" in output.error or "not a list" in output.error
    if output.items is not None:
        assert json.dumps(output.items)
