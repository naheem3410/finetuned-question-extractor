"""Common shape of a cutter."""

from abc import ABC, abstractmethod

from json_extractor.records import Piece


class Cutter(ABC):
    """Cuts a text into the pieces that are sent to the model."""

    @abstractmethod
    def cut(self, text: str, starts: list[int]) -> list[Piece]:
        """Return the pieces. starts are the offsets where questions begin."""
