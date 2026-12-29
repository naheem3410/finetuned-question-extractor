"""Picks the right reader for each file by its extension."""

from pathlib import Path

from json_extractor.ocr.base import OcrEngine
from json_extractor.readers.base import Reader
from json_extractor.readers.image import ImageReader
from json_extractor.readers.pdf import PdfReader
from json_extractor.readers.plain_text import TextReader
from json_extractor.readers.word import WordReader
from json_extractor.settings import PdfSettings

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp")


class SourceLoader:
    """Reads any supported file and returns its text."""

    def __init__(self, readers: dict[str, Reader]) -> None:
        self._readers = {key.lower(): reader for key, reader in readers.items()}

    @property
    def extensions(self) -> list[str]:
        return sorted(self._readers)

    def supports(self, path: Path) -> bool:
        return path.suffix.lower() in self._readers

    def read(self, path: Path) -> str:
        reader = self._readers.get(path.suffix.lower())
        if reader is None:
            raise ValueError(f"Unsupported file type: {path.suffix or path.name}")
        return reader.read(path)


def build_loader(ocr: OcrEngine, pdf: PdfSettings | None = None) -> SourceLoader:
    """Wire the standard readers. The OCR engine is shared by PDFs and images."""
    pdf = pdf or PdfSettings()
    readers: dict[str, Reader] = {
        ".txt": TextReader(),
        ".docx": WordReader(),
        ".pdf": PdfReader(ocr, pdf.min_text_chars, pdf.render_scale),
    }
    image_reader = ImageReader(ocr)
    for extension in IMAGE_EXTENSIONS:
        readers[extension] = image_reader
    return SourceLoader(readers)
