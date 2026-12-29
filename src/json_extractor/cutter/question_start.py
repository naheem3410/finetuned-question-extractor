"""Cuts only where a new question starts, so a question is never split."""

from json_extractor.cutter.base import Cutter
from json_extractor.records import Piece


class QuestionStartCutter(Cutter):
    """Packs whole questions into pieces of at most max_chars characters."""

    def __init__(self, max_chars: int = 6000, context_chars: int = 600) -> None:
        self._max_chars = max_chars
        self._context_chars = context_chars

    def cut(self, text: str, starts: list[int]) -> list[Piece]:
        if not text.strip():
            return []
        valid = sorted({start for start in starts if 0 <= start < len(text)})
        if not valid:
            return self._pack(self._lines(text), "")
        context = text[: valid[0]].strip()[: self._context_chars]
        edges = valid + [len(text)]
        segments = [text[begin:end] for begin, end in zip(edges, edges[1:], strict=False)]
        return self._pack(segments, context)

    @staticmethod
    def _lines(text: str) -> list[str]:
        """Last resort when no question start is known: cut between lines."""
        return text.splitlines(keepends=True)

    def _pack(self, segments: list[str], context: str) -> list[Piece]:
        pieces: list[Piece] = []
        current = ""
        for segment in segments:
            if current and len(current) + len(segment) > self._max_chars:
                pieces.append(self._piece(len(pieces), current, context))
                current = ""
            current += segment
        if current.strip():
            pieces.append(self._piece(len(pieces), current, context))
        return pieces

    @staticmethod
    def _piece(index: int, text: str, context: str) -> Piece:
        return Piece(index=index, text=text.strip(), context=context)
