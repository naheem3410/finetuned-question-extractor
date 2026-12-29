"""Tests for the extractor, the prompts and the Ollama client."""

import io
import json
import urllib.error
from typing import Any

import pytest

from json_extractor.model import Extractor, ModelError, language_models, parse_output
from json_extractor.model.ollama import OllamaModel
from json_extractor.model.prompts import build_boundary_messages, build_messages
from json_extractor.records import Message, Piece
from tests.helpers import FakeModel


def test_parse_output_reads_a_list_of_objects() -> None:
    """A JSON array of objects is accepted."""
    items, error = parse_output('[{"question_text": "Q"}]')
    assert items == [{"question_text": "Q"}]
    assert error is None


def test_parse_output_accepts_an_object_with_a_questions_list() -> None:
    """An object wrapping the list is accepted too."""
    items, _ = parse_output('{"questions": [{"question_text": "Q"}]}')
    assert items == [{"question_text": "Q"}]


@pytest.mark.parametrize(
    "raw, message",
    [
        ("not json at all", "not valid JSON"),
        ('"just a string"', "not a list"),
        ("[1, 2]", "not objects"),
        ('```json\n[{"question_text": "Q"}]\n```', "not valid JSON"),
    ],
)
def test_parse_output_rejects_bad_output(raw: str, message: str) -> None:
    """Bad output returns an error and no items. Code fences are not removed."""
    items, error = parse_output(raw)
    assert items is None
    assert error is not None and message in error


def test_extractor_returns_items_for_good_output() -> None:
    """The reply is parsed and tied to the piece index."""
    model = FakeModel(reply='[{"question_text": "Q"}]')
    output = Extractor(model).extract(Piece(index=3, text="1. Q"))
    assert output.piece_index == 3
    assert output.items == [{"question_text": "Q"}]
    assert output.error is None


def test_extractor_keeps_the_raw_text_when_it_is_not_json() -> None:
    """Invalid output is kept so it can be inspected."""
    output = Extractor(FakeModel(reply="Sorry, I cannot")).extract(Piece(index=0, text="1. Q"))
    assert output.items is None
    assert output.raw == "Sorry, I cannot"
    assert output.error is not None


def test_extractor_turns_a_model_error_into_an_error_record() -> None:
    """A failing model does not raise out of the extractor."""

    class Broken(FakeModel):
        def complete(self, messages: list[Message]) -> str:
            raise ModelError("down")

    output = Extractor(Broken()).extract(Piece(index=0, text="1. Q"))
    assert output.items is None
    assert output.error == "down"


def test_messages_include_the_header_only_when_there_is_one() -> None:
    """The user message holds the header and the questions."""
    with_header = build_messages(Piece(index=0, text="1. Q", context="WAEC 2019"))
    without = build_messages(Piece(index=0, text="1. Q"))
    assert with_header[0].role == "system"
    assert "Exam header:\nWAEC 2019" in with_header[1].content
    assert without[1].content == "Questions:\n1. Q"


def test_boundary_messages_number_lines_from_one() -> None:
    """The line numbers the model sees start at 1."""
    messages = build_boundary_messages(["a", "b"])
    assert messages[1].content == "1: a\n2: b"


class _FakeResponse(io.BytesIO):
    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


def test_ollama_sends_the_chat_and_returns_the_reply(monkeypatch: pytest.MonkeyPatch) -> None:
    """The request goes to /api/chat and the assistant text is returned."""
    seen: dict[str, Any] = {}

    def fake_urlopen(request: Any, timeout: float) -> _FakeResponse:
        seen["url"] = request.full_url
        seen["body"] = json.loads(request.data)
        return _FakeResponse(json.dumps({"message": {"content": "hi"}}).encode())

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    model = OllamaModel(model="m", host="http://host:1/")
    reply = model.complete([Message(role="user", content="hello")])
    assert reply == "hi"
    assert seen["url"] == "http://host:1/api/chat"
    assert seen["body"]["model"] == "m"
    assert seen["body"]["stream"] is False
    assert seen["body"]["messages"] == [{"role": "user", "content": "hello"}]


def test_ollama_connection_failure_becomes_a_model_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A server that is not running gives a clear error."""

    def refuse(request: Any, timeout: float) -> None:
        raise urllib.error.URLError("refused")

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(ModelError, match="failed"):
        OllamaModel().complete([Message(role="user", content="x")])


def test_ollama_unexpected_reply_becomes_a_model_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A reply without a message is reported."""
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda request, timeout: _FakeResponse(b'{"oops": 1}')
    )
    with pytest.raises(ModelError, match="Unexpected"):
        OllamaModel().complete([Message(role="user", content="x")])


def test_models_are_registered_by_name() -> None:
    """Both built in models can be chosen from the settings."""
    assert {"ollama", "transformers"} <= set(language_models.names())
