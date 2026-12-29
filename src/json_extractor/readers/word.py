"""Reader for Word documents."""

from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from json_extractor.readers.base import Reader


class WordReader(Reader):
    """Reads paragraphs and tables of a .docx file in document order."""

    def read(self, path: Path) -> str:
        document = Document(str(path))
        lines: list[str] = []
        for child in document.element.body.iterchildren():
            if child.tag.endswith("}p"):
                lines.append(Paragraph(child, document).text)
            elif child.tag.endswith("}tbl"):
                for row in Table(child, document).rows:
                    lines.append("\t".join(cell.text for cell in row.cells))
        return "\n".join(lines)
