"""Common shape of a check and the registry of checks."""

from abc import ABC, abstractmethod
from typing import Any, ClassVar, Literal

from pydantic import BaseModel

from json_extractor.records import CheckResult
from json_extractor.registry import Registry


class CheckSubject(BaseModel):
    """What a check looks at: the raw model text, one question item, the source text."""

    raw_output: str = ""
    item: dict[str, Any] | None = None
    original_text: str = ""


class Check(ABC):
    """One rule based test. A piece check looks at the raw output, an item check at one question."""

    name: ClassVar[str]
    scope: ClassVar[Literal["piece", "item"]]

    @abstractmethod
    def run(self, subject: CheckSubject) -> CheckResult:
        """Return whether the subject passes, and why not if it fails."""


check_registry: Registry[Check] = Registry("check")
