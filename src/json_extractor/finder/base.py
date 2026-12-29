"""Common shape of a question finder."""

from abc import ABC, abstractmethod


class QuestionFinder(ABC):
    """Finds where each question starts in a text."""

    @abstractmethod
    def find(self, text: str) -> list[int]:
        """Return the sorted character offsets where a new question begins."""
