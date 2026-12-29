"""Tests for the file readers and the loader."""

from pathlib import Path

import pytest

from json_extractor.readers import build_loader
from json_extractor.readers.image import ImageReader
from json_extractor.readers.pdf import PdfReader
from json_extractor.readers.plain_text import TextReader
from json_extractor.readers.word import WordReader
from tests.helpers import FakeOcr, make_blank_pdf, make_docx, make_png, make_text_pdf


def test_text_reader_handles_utf8_bom_and_line_endings(tmp_path: Path) -> None:
    """A BOM is dropped and Windows line endings become plain newlines."""
    path = tmp_path / "a.txt"
    path.write_bytes("\ufeff1. First\r\n2. Second\r\n".encode("utf-8"))
    assert TextReader().read(path) == "1. First\n2. Second\n"


def test_text_reader_falls_back_to_windows_1252(tmp_path: Path) -> None:
    """Text that is not UTF-8 is still readable."""
    path = tmp_path / "a.txt"
    path.write_bytes("caf\xe9".encode("cp1252"))
    assert TextReader().read(path) == "caf\xe9"


def test_word_reader_returns_paragraphs_then_table_rows(tmp_path: Path) -> None:
    """Paragraphs come first, and each table row is one tab separated line."""
    path = tmp_path / "a.docx"
    make_docx(path, ["1. What is 2 + 2?", "A. 4"], table=[["x", "y"], ["1", "2"]])
    assert WordReader().read(path) == "1. What is 2 + 2?\nA. 4\nx\ty\n1\t2"


def test_pdf_reader_uses_the_text_layer_when_present(tmp_path: Path) -> None:
    """Pages with text are read directly and OCR is not called."""
    path = tmp_path / "a.pdf"
    make_text_pdf(path, ["1. What is the capital of France? Name it."])
    ocr = FakeOcr("should not appear")
    text = PdfReader(ocr).read(path)
    assert "capital of France" in text
    assert ocr.calls == 0


def test_pdf_reader_runs_ocr_on_pages_without_text(tmp_path: Path) -> None:
    """An empty page is drawn to a picture and sent to OCR."""
    path = tmp_path / "scan.pdf"
    make_blank_pdf(path, pages=2)
    ocr = FakeOcr("scanned words")
    text = PdfReader(ocr).read(path)
    assert ocr.calls == 2
    assert text == "scanned words\n\nscanned words"


def test_pdf_reader_without_ocr_returns_empty_pages(tmp_path: Path) -> None:
    """With no OCR engine a scanned page is empty and a warning is logged."""
    path = tmp_path / "scan.pdf"
    make_blank_pdf(path)
    assert PdfReader(None).read(path) == ""


def test_image_reader_passes_the_picture_to_ocr(tmp_path: Path) -> None:
    """The OCR text is the text of the file."""
    path = tmp_path / "page.png"
    make_png(path)
    ocr = FakeOcr("hello from a picture")
    assert ImageReader(ocr).read(path) == "hello from a picture"
    assert ocr.calls == 1


def test_loader_picks_a_reader_by_extension(tmp_path: Path) -> None:
    """The loader sends each file to the matching reader, ignoring case."""
    loader = build_loader(FakeOcr("from ocr"))
    text_file = tmp_path / "A.TXT"
    text_file.write_text("1. Hello", encoding="utf-8")
    png = tmp_path / "b.png"
    make_png(png)
    assert loader.read(text_file) == "1. Hello"
    assert loader.read(png) == "from ocr"


def test_loader_knows_what_it_supports(tmp_path: Path) -> None:
    """Supported and unsupported files are told apart, and unsupported ones fail."""
    loader = build_loader(FakeOcr())
    assert loader.supports(tmp_path / "a.pdf")
    assert not loader.supports(tmp_path / "a.xyz")
    assert ".docx" in loader.extensions
    with pytest.raises(ValueError, match="Unsupported"):
        loader.read(tmp_path / "a.xyz")
