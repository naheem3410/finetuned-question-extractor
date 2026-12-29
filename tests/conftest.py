"""Shared test setup: registers the fake parts so settings can name them."""

import pytest

from json_extractor.model import language_models
from json_extractor.ocr import ocr_engines
from tests.helpers import FakeModel, FakeOcr, LineModel


@pytest.fixture(autouse=True)
def register_fake_parts() -> None:
    """Make 'line', 'scripted' and 'fake' available as names for tests that build from settings."""
    language_models.register("line", replace=True)(LineModel)
    language_models.register("scripted", replace=True)(FakeModel)
    ocr_engines.register("fake", replace=True)(FakeOcr)
