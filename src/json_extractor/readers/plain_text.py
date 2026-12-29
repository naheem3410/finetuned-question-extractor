"""Reader for plain text files."""

from pathlib import Path

from json_extractor.readers.base import Reader


class TextReader(Reader):
    """Reads .txt files, trying UTF-8 first and then Windows-1252."""

    def read(self, path: Path) -> str:
        data = path.read_bytes()
        for encoding in ("utf-8-sig", "cp1252"):
            try:
                text = data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            text = data.decode("utf-8", errors="replace")
        return text.replace("\r\n", "\n").replace("\r", "\n")
