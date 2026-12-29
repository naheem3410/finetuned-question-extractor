"""Tests for settings loading."""

from pathlib import Path

import pytest

from json_extractor.settings import SettingsError, load_settings


def test_defaults_work_without_a_file() -> None:
    """With no file the built in defaults are used."""
    settings = load_settings()
    assert settings.model.name == "ollama"
    assert settings.cutter.max_chars == 6000
    assert "schema" in settings.checks.enabled


def test_yaml_file_values_are_read(tmp_path: Path) -> None:
    """Values in the file replace the defaults."""
    path = tmp_path / "settings.yaml"
    path.write_text("input_dir: papers\nmodel:\n  name: fake\n", encoding="utf-8")
    settings = load_settings(path)
    assert settings.input_dir == Path("papers")
    assert settings.model.name == "fake"


def test_dotted_overrides_win_over_the_file(tmp_path: Path) -> None:
    """Command line style overrides replace file values, even nested ones."""
    path = tmp_path / "settings.yaml"
    path.write_text("cutter:\n  max_chars: 100\n")
    settings = load_settings(path, {"cutter.max_chars": 50, "logging.level": "debug"})
    assert settings.cutter.max_chars == 50
    assert settings.logging.level == "DEBUG"


def test_unknown_key_gives_a_clear_error(tmp_path: Path) -> None:
    """A typo in a key is reported with its name."""
    path = tmp_path / "settings.yaml"
    path.write_text("imput_dir: papers\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="imput_dir"):
        load_settings(path)


def test_wrong_value_type_gives_a_clear_error(tmp_path: Path) -> None:
    """A text where a number is expected is reported."""
    path = tmp_path / "settings.yaml"
    path.write_text("pdf:\n  render_scale: big\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="render_scale"):
        load_settings(path)


def test_bad_log_level_is_rejected() -> None:
    """Only real log level names are accepted."""
    with pytest.raises(SettingsError, match="level"):
        load_settings(overrides={"logging.level": "loud"})


def test_missing_file_is_a_settings_error(tmp_path: Path) -> None:
    """A missing file does not crash with a raw OS error."""
    with pytest.raises(SettingsError, match="Cannot read"):
        load_settings(tmp_path / "nope.yaml")


def test_invalid_yaml_is_a_settings_error(tmp_path: Path) -> None:
    """Broken YAML is reported as a settings problem."""
    path = tmp_path / "settings.yaml"
    path.write_text("a: [unclosed\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="not valid YAML"):
        load_settings(path)


def test_top_level_list_is_rejected(tmp_path: Path) -> None:
    """The file must hold a mapping."""
    path = tmp_path / "settings.yaml"
    path.write_text("- a\n- b\n", encoding="utf-8")
    with pytest.raises(SettingsError, match="mapping"):
        load_settings(path)


def test_override_into_a_non_section_is_rejected() -> None:
    """Overriding a.b when a is not a section fails clearly."""
    with pytest.raises(SettingsError, match="not a section"):
        load_settings(overrides={"input_dir": "x", "input_dir.sub": "y"})


def test_a_section_can_change_just_one_value(tmp_path: Path) -> None:
    """Changing one value keeps the other defaults."""
    path = tmp_path / "settings.yaml"
    path.write_text("cutter:\n  max_chars: 100\n", encoding="utf-8")
    settings = load_settings(path)
    assert (settings.cutter.max_chars, settings.cutter.context_chars) == (100, 600)


def test_override_without_a_section_in_the_file_works() -> None:
    """--max-chars style overrides do not need the section to exist in the file."""
    settings = load_settings(overrides={"cutter.max_chars": 50})
    assert (settings.cutter.max_chars, settings.cutter.context_chars) == (50, 600)


def test_a_different_part_name_does_not_inherit_default_options() -> None:
    """Options of the default model are not given to another model."""
    settings = load_settings(overrides={"model.name": "transformers"})
    assert settings.model.name == "transformers"
    assert settings.model.options == {}
