"""Finds question starts with patterns. Asks the model only when no pattern matches."""

import json
import logging
import re

from json_extractor.finder.base import QuestionFinder
from json_extractor.model.base import LanguageModel, ModelError
from json_extractor.model.prompts import build_boundary_messages

logger = logging.getLogger(__name__)

# Matches "1.", "12)", "(3)", "Q4" and "Question 5" at the start of a line.
_START = re.compile(
    r"^[ \t]*(?:(?:question|q)[ \t]*\.?[ \t]*\d{1,3}\b|\d{1,3}[ \t]*[.)][ \t]+\S|\(\d{1,3}\)[ \t]+\S)",
    re.IGNORECASE | re.MULTILINE,
)
_NUMBER = re.compile(r"\d{1,3}")


class RuleQuestionFinder(QuestionFinder):
    """Gives the position in the text where each question starts."""

    def __init__(self, model: LanguageModel | None = None, use_model_check: bool = True) -> None:
        self._model = model
        self._use_model_check = use_model_check

    def find(self, text: str) -> list[int]:
        starts = [match.start() for match in _START.finditer(text)]
        if starts:
            self._warn_about_number_jumps(text, starts)
            return starts
        if self._model is None or not self._use_model_check or not text.strip():
            return []
        return self._ask_model(text)

    def _warn_about_number_jumps(self, text: str, starts: list[int]) -> None:
        numbers = []
        for start in starts:
            found = _NUMBER.search(text, start)
            if found:
                numbers.append(int(found.group()))
        for before, after in zip(numbers, numbers[1:], strict=False):
            if after != before + 1:
                logger.warning("Question numbers jump from %d to %d", before, after)
                return

    def _ask_model(self, text: str) -> list[int]:
        assert self._model is not None
        lines = text.splitlines(keepends=True)
        shown = [line.rstrip("\r\n") for line in lines]
        try:
            reply = self._model.complete(build_boundary_messages(shown))
            numbers = json.loads(reply.strip())
        except (ModelError, json.JSONDecodeError) as error:
            logger.warning("Model check for question starts failed: %s", error)
            return []
        if not isinstance(numbers, list):
            return []

        # the model answers with line numbers, so note where each line begins
        positions = []
        position = 0
        for line in lines:
            positions.append(position)
            position += len(line)

        valid = {n for n in numbers if isinstance(n, int) and 1 <= n <= len(lines)}
        return [positions[n - 1] for n in sorted(valid)]
