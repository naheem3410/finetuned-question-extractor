"""Reader for PDF files, with OCR for pages that have no text layer."""

import logging
from pathlib import Path

import pypdf
import pypdfium2

from json_extractor.ocr.base import OcrEngine
from json_extractor.readers.base import Reader

logger = logging.getLogger(__name__)


class PdfReader(Reader):
    """Uses the text layer when a page has one, and OCR on a picture of the page if not."""

    def __init__(
        self, ocr: OcrEngine | None = None, min_text_chars: int = 40, render_scale: float = 2.0
    ) -> None:
        self._ocr = ocr
        self._min_text_chars = min_text_chars
        self._render_scale = render_scale

    def read(self, path: Path) -> str:
        reader = pypdf.PdfReader(str(path))
        pages: list[str] = []
        rendered: pypdfium2.PdfDocument | None = None
        for number, page in enumerate(reader.pages):
            text = (page.extract_text() or "").strip()
            if len(text) < self._min_text_chars and self._ocr is not None:
                if rendered is None:
                    rendered = pypdfium2.PdfDocument(str(path))
                image = rendered[number].render(scale=self._render_scale).to_pil()
                text = self._ocr.recognize(image).strip()
            elif len(text) < self._min_text_chars:
                logger.warning("%s page %d has no text and no OCR engine is set", path.name, number + 1)
            pages.append(text)
        if rendered is not None:
            rendered.close()
        return "\n\n".join(pages)
