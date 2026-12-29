"""Small builders and fake parts shared by the tests."""

import json
import re
from pathlib import Path

import pypdf
from docx import Document
from PIL import Image

from json_extractor.model.base import LanguageModel
from json_extractor.ocr.base import OcrEngine
from json_extractor.records import Message


class FakeOcr(OcrEngine):
    """Returns the same text for every image and counts the calls."""

    def __init__(self, text: str = "scanned text") -> None:
        self.text = text
        self.calls = 0

    def recognize(self, image: Image.Image) -> str:
        self.calls += 1
        return self.text


class FakeModel(LanguageModel):
    """Answers with the next reply in a list, or with a fixed reply."""

    def __init__(self, replies: list[str] | None = None, reply: str = "[]") -> None:
        self.replies = list(replies or [])
        self.reply = reply
        self.seen: list[list[Message]] = []

    def complete(self, messages: list[Message]) -> str:
        self.seen.append(messages)
        return self.replies.pop(0) if self.replies else self.reply


_NUMBERED_LINE = re.compile(r"^\s*(?:Q|Question)?\s*(\d{1,3})[.):]?\s+(.*)$", re.M)


class LineModel(LanguageModel):
    """Writes one question per numbered line of the text it is given."""

    def complete(self, messages: list[Message]) -> str:
        text = messages[-1].content
        items = [
            {"question_number": number, "question_text": line.strip()}
            for number, line in _NUMBERED_LINE.findall(text)
        ]
        return json.dumps(items)


def make_text_pdf(path: Path, lines: list[str]) -> None:
    """Write a one page PDF with a real text layer."""

    def esc(line: str) -> str:
        return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    body = "BT /F1 12 Tf 72 720 Td 16 TL " + " T* ".join(f"({esc(x)}) Tj" for x in lines) + " ET"
    stream = body.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 5 0 R /Resources << /Font << /F1 4 0 R >> >> >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + obj + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref,
    )
    path.write_bytes(bytes(out))


def make_blank_pdf(path: Path, pages: int = 1) -> None:
    """Write a PDF with empty pages, like a scan with no text layer."""
    writer = pypdf.PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    with path.open("wb") as handle:
        writer.write(handle)


def make_docx(path: Path, paragraphs: list[str], table: list[list[str]] | None = None) -> None:
    """Write a Word file with paragraphs and an optional table after them."""
    document = Document()
    for text in paragraphs:
        document.add_paragraph(text)
    if table:
        grid = document.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, value in enumerate(row):
                grid.cell(r, c).text = value
    document.save(str(path))


def make_png(path: Path) -> None:
    """Write a tiny image file."""
    Image.new("RGB", (20, 20), "white").save(path)
