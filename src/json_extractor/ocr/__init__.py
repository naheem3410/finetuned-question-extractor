"""OCR engines. Importing this package registers the built in ones."""

from json_extractor.ocr import paddle
from json_extractor.ocr.base import OcrEngine, ocr_engines

__all__ = ["OcrEngine", "ocr_engines", "paddle"]
