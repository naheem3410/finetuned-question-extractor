"""Tests for the PaddleOCR adapter, using a stand-in for the paddleocr package."""

import sys
import types
from typing import Any

import pytest
from PIL import Image

from json_extractor.ocr import ocr_engines
from json_extractor.ocr.paddle import PaddleOcrEngine


class _Result:
    def __init__(self, data: dict[str, Any]) -> None:
        self.json = data


def _install_fake_paddle(monkeypatch: pytest.MonkeyPatch, texts: list[str]) -> list[Any]:
    created: list[Any] = []

    class FakePaddleOCR:
        def __init__(self, **options: Any) -> None:
            self.options = options
            created.append(self)

        def predict(self, path: str) -> list[_Result]:
            return [_Result({"res": {"rec_texts": texts}})]

    module = types.ModuleType("paddleocr")
    module.PaddleOCR = FakePaddleOCR  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "paddleocr", module)
    return created


def test_recognized_lines_are_joined_and_blank_ones_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each non-empty recognized line becomes one line of text."""
    _install_fake_paddle(monkeypatch, ["Line one", "  ", "Line two"])
    engine = PaddleOcrEngine()
    assert engine.recognize(Image.new("RGB", (10, 10))) == "Line one\nLine two"


def test_options_reach_paddleocr_and_it_is_created_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The engine is built lazily with the given options and then reused."""
    created = _install_fake_paddle(monkeypatch, ["x"])
    engine = PaddleOcrEngine(lang="en")
    assert created == []
    engine.recognize(Image.new("RGB", (10, 10)))
    engine.recognize(Image.new("RGB", (10, 10)))
    assert len(created) == 1
    assert created[0].options == {"lang": "en"}


def test_missing_package_gives_a_helpful_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without paddleocr installed the error says which group to install."""
    monkeypatch.setitem(sys.modules, "paddleocr", None)
    with pytest.raises(RuntimeError, match="ocr"):
        PaddleOcrEngine().recognize(Image.new("RGB", (10, 10)))


def test_engine_is_registered_under_its_name() -> None:
    """The settings can ask for it by name."""
    assert "paddleocr" in ocr_engines.names()
