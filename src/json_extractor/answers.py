"""Compares the answer given in the text with the model's own answer."""

import re

from json_extractor.checks.text_utils import normalize
from json_extractor.records import AnswerChoice, Question

_LETTER_PATTERNS = (
    re.compile(r"\b(?:option|answer|choice|ans)\s*(?:is\s*)?[:\-]?\s*\(?([a-h])\)?(?![a-z])", re.I),
    re.compile(r"^\s*\(?([a-h])\)?\s*(?:is\s+(?:the\s+)?(?:correct|right)(?:\s+answer)?)?\s*\.?\s*$", re.I),
    re.compile(r"^\s*\(?([a-h])\)?[.):]\s", re.I),
)


def answer_key(value: str, choices: list[AnswerChoice]) -> str:
    """Reduce an answer to a choice letter when possible, else to plain lower case text."""
    for pattern in _LETTER_PATTERNS:
        found = pattern.search(value)
        if found:
            return found.group(1).lower()
    plain = normalize(value).strip(" .").lower()
    for choice in choices:
        if normalize(choice.text).strip(" .").lower() == plain:
            return choice.label.strip(" .()").lower()
    return plain


def answers_agree(question: Question) -> bool | None:
    """True or False when both answers exist, None when the text gives no answer."""
    if question.answer_in_text is None or question.model_answer is None:
        return None
    choices = question.answer_choices
    return answer_key(question.answer_in_text, choices) == answer_key(question.model_answer, choices)
