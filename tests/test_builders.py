"""Tests for building a pipeline from settings."""

import pytest

from json_extractor.builders import build_pipeline
from json_extractor.settings import load_settings


def test_pipeline_is_built_from_the_names_in_the_settings() -> None:
    """Names in the settings pick the parts."""
    settings = load_settings(overrides={"model.name": "line", "ocr.name": "fake"})
    pipeline = build_pipeline(settings)
    assert pipeline._model_name == "line"
    assert pipeline._ocr_name == "fake"


@pytest.mark.parametrize("key", ["model.name", "ocr.name"])
def test_an_unknown_part_name_is_reported(key: str) -> None:
    """A typo in a name lists the names that exist."""
    with pytest.raises(ValueError, match="Unknown"):
        build_pipeline(load_settings(overrides={key: "nope", f"{key.split('.')[0]}.options": {}}))


def test_an_unknown_check_name_is_reported() -> None:
    """Checks are looked up by name too."""
    with pytest.raises(ValueError, match="Unknown check"):
        build_pipeline(load_settings(overrides={"checks.enabled": ["nope"]}))
