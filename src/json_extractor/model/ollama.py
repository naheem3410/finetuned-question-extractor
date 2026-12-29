"""Talks to a local Ollama server over its HTTP API."""

import json
import urllib.error
import urllib.request

from json_extractor.model.base import LanguageModel, ModelError, language_models
from json_extractor.records import Message


@language_models.register("ollama")
class OllamaModel(LanguageModel):
    """Used for the untouched baseline and for any model already pulled into Ollama."""

    def __init__(
        self,
        model: str = "qwen2.5:7b-instruct-q4_K_M",
        host: str = "http://localhost:11434",
        temperature: float = 0.0,
        num_ctx: int = 8192,
        max_new_tokens: int = 4096,
        timeout: float = 600.0,
    ) -> None:
        self.model = model
        self.host = host.rstrip("/")
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.max_new_tokens = max_new_tokens
        self.timeout = timeout

    def complete(self, messages: list[Message]) -> str:
        body = {
            "model": self.model,
            "messages": [message.model_dump() for message in messages],
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_ctx": self.num_ctx,
                "num_predict": self.max_new_tokens,
            },
        }
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ModelError(f"Ollama request to {self.host} failed: {error}") from error
        try:
            return str(payload["message"]["content"])
        except (KeyError, TypeError) as error:
            raise ModelError(f"Unexpected Ollama reply: {str(payload)[:200]}") from error
