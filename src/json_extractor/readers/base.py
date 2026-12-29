"""Common shape of a file reader."""

from abc import ABC, abstractmethod
from pathlib import Path


class Reader(ABC):
    """Turns one input file into plain text."""

    @abstractmethod
    def read(self, path: Path) -> str:
        """Return the text of the file."""
