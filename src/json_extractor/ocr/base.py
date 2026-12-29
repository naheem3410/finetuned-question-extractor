"""Common shape of an OCR engine and the registry of engines."""

from abc import ABC, abstractmethod

from PIL import Image

from json_extractor.registry import Registry


class OcrEngine(ABC):
    """Reads the text in a picture."""

    @abstractmethod
    def recognize(self, image: Image.Image) -> str:
        """Return the text found in the image, one line per row of text."""


ocr_engines: Registry[OcrEngine] = Registry("OCR engine")
