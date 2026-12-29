"""Text helpers shared by the checks."""

import re
import unicodedata

MARKER = re.compile(r"\[(?:image|table|diagram|figure)\s*\d+\]", re.IGNORECASE)
MATH = re.compile(r"\$\$.+?\$\$|\$.+?\$|\\\(.+?\\\)|\\\[.+?\\\]", re.DOTALL)
_GAP = "\x00"


def normalize(text: str) -> str:
    """Compatibility form with all runs of whitespace reduced to one space."""
    return " ".join(unicodedata.normalize("NFKC", text).split())


def literal_chunks(value: str) -> list[str]:
    """The parts of value that must be copies of the source: no formulas, no markers."""
    cleaned = MATH.sub(_GAP, MARKER.sub(_GAP, value))
    chunks = []
    for part in cleaned.split(_GAP):
        chunk = normalize(part)
        if any(character.isalnum() for character in chunk):
            chunks.append(chunk)
    return chunks
