"""Tests that the shipped config files and the notebook stay valid."""

import json
from pathlib import Path

from json_extractor.settings import Settings, load_settings
from json_extractor.training.config import TrainSettings, load_train_settings

ROOT = Path(__file__).parents[1]


def test_shipped_settings_file_matches_the_built_in_defaults() -> None:
    """The example file and the defaults in code must not drift apart."""
    assert load_settings(ROOT / "config" / "settings.yaml") == Settings()


def test_shipped_training_file_matches_the_built_in_defaults() -> None:
    """Same for the training settings."""
    assert load_train_settings(ROOT / "config" / "train.yaml") == TrainSettings()


def test_colab_notebook_is_valid_json_with_code_cells() -> None:
    """The notebook opens and has cells that run the training command."""
    notebook = json.loads((ROOT / "notebooks" / "train_colab.ipynb").read_text(encoding="utf-8"))
    code = "\n".join("".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code")
    assert "json_extractor train" in code
