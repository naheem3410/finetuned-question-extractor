"""Tests for logging setup."""

import logging
from pathlib import Path

from json_extractor.logs import LOGGER_NAME, setup_logging


def test_messages_reach_the_log_file(tmp_path: Path) -> None:
    """A message at or above the level is written to the file."""
    log_file = tmp_path / "logs" / "run.log"
    setup_logging("INFO", log_file)
    logging.getLogger(LOGGER_NAME).info("hello log")
    logging.getLogger(LOGGER_NAME).debug("too quiet")
    for handler in logging.getLogger(LOGGER_NAME).handlers:
        handler.flush()
    text = log_file.read_text(encoding="utf-8")
    assert "hello log" in text
    assert "too quiet" not in text
    setup_logging("INFO", None)


def test_calling_setup_twice_does_not_duplicate_handlers() -> None:
    """Repeated setup keeps one screen handler."""
    setup_logging("INFO", None)
    setup_logging("INFO", None)
    assert len(logging.getLogger(LOGGER_NAME).handlers) == 1
