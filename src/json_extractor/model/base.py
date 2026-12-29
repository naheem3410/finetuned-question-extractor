"""Common shape of a language model and the registry of models."""

from abc import ABC, abstractmethod

from json_extractor.records import Message
from json_extractor.registry import Registry


class ModelError(RuntimeError):
    """The model could not be reached or failed to answer."""


class LanguageModel(ABC):
    """Takes a chat and returns the text of the next assistant message."""

    @abstractmethod
    def complete(self, messages: list[Message]) -> str:
        """Return the model's reply."""


language_models: Registry[LanguageModel] = Registry("language model")
