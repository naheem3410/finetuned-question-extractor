"""PaddleOCR wrapped as an OCR engine. The package is only imported on first use."""

import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

from json_extractor.ocr.base import OcrEngine, ocr_engines


def _texts_from(result: Any) -> list[str]:
    """Pull the recognized lines out of one PaddleOCR result object."""
    data = getattr(result, "json", result)
    if isinstance(data, dict) and isinstance(data.get("res"), dict):
        data = data["res"]
    texts = data.get("rec_texts", []) if isinstance(data, dict) else []
    return [str(text) for text in texts if str(text).strip()]


@ocr_engines.register("paddleocr")
class PaddleOcrEngine(OcrEngine):
    """Options are passed straight to paddleocr.PaddleOCR."""

    def __init__(self, **options: Any) -> None:
        self._options = options
        self._engine: Any = None

    def _load(self) -> Any:
        if self._engine is None:
            try:
                from paddleocr import PaddleOCR
            except ImportError as error:
                raise RuntimeError(
                    "paddleocr is not installed. Install the 'ocr' dependency group."
                ) from error
            self._engine = PaddleOCR(**self._options)
        return self._engine

    def recognize(self, image: Image.Image) -> str:
        engine = self._load()
        # A temporary file keeps this class free of a numpy dependency.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "page.png"
            image.convert("RGB").save(path)
            results = engine.predict(str(path))
            lines: list[str] = []
            for result in results:
                lines.extend(_texts_from(result))
        return "\n".join(lines)
