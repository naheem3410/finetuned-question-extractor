"""Joins the questions found in each piece into one list."""

from json_extractor.records import Question


class Joiner:
    """Keeps the order of the pieces, and the order inside each piece."""

    def join(self, groups: list[list[Question]]) -> list[Question]:
        return [question for group in groups for question in group]
