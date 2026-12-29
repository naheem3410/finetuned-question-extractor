"""Reader for photos and screenshots."""

from pathlib import Path

from PIL import Image

from json_extractor.ocr.base import OcrEngine
from json_extractor.readers.base import Reader


class ImageReader(Reader):
    """Runs OCR on an image file."""

    def __init__(self, ocr: OcrEngine) -> None:
        self._ocr = ocr

    def read(self, path: Path) -> str:
        with Image.open(path) as image:
            return self._ocr.recognize(image.convert("RGB"))
