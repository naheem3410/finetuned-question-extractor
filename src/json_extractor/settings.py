"""Settings model, YAML loading and command line overrides."""

import logging
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class SettingsError(Exception):
    """The settings file or the overrides are not usable."""


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PartSettings(_Section):
    """Which class to build for a part, and the options it receives."""

    name: str
    options: dict[str, Any] = Field(default_factory=dict)


class FinderSettings(_Section):
    """How question starts are found."""

    use_model_check: bool = True


class CutterSettings(_Section):
    """How big the pieces sent to the model are."""

    max_chars: int = Field(default=6000, gt=0)
    context_chars: int = Field(default=600, ge=0)


class ChecksSettings(_Section):
    """Which checks run on each question."""

    enabled: list[str] = Field(
        default_factory=lambda: ["json_opens", "schema", "copied_text", "latex_closed"]
    )


class PdfSettings(_Section):
    """How PDF pages are read."""

    min_text_chars: int = Field(default=40, ge=0)
    render_scale: float = Field(default=2.0, gt=0)


class LoggingSettings(_Section):
    """Log level and the optional log file."""

    level: str = "INFO"
    file: Path | None = Path("logs/json_extractor.log")

    @field_validator("level")
    @classmethod
    def _check_level(cls, value: str) -> str:
        level = value.upper()
        if level not in logging.getLevelNamesMapping():
            raise ValueError(f"unknown log level '{value}'")
        return level


class Settings(_Section):
    """All settings of the tool."""

    input_dir: Path = Path("input")
    output_dir: Path = Path("output")
    report_dir: Path = Path("reports")
    ocr: PartSettings = Field(
        default_factory=lambda: PartSettings(name="paddleocr", options={"lang": "en"})
    )
    model: PartSettings = Field(
        default_factory=lambda: PartSettings(
            name="ollama",
            options={
                "model": "qwen2.5:7b-instruct-q4_K_M",
                "host": "http://localhost:11434",
                "temperature": 0.0,
                "num_ctx": 8192,
            },
        )
    )
    finder: FinderSettings = Field(default_factory=FinderSettings)
    cutter: CutterSettings = Field(default_factory=CutterSettings)
    checks: ChecksSettings = Field(default_factory=ChecksSettings)
    pdf: PdfSettings = Field(default_factory=PdfSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)


def _read_yaml(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise SettingsError(f"Cannot read settings file {path}: {error}") from error
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise SettingsError(f"Settings file {path} is not valid YAML: {error}") from error
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise SettingsError(f"Settings file {path} must hold a mapping at the top level")
    return data


def _set_dotted(data: dict[str, Any], dotted_key: str, value: Any) -> None:
    """Set data["a"]["b"] = value for the key "a.b", creating levels as needed."""
    *parents, last = dotted_key.split(".")
    node = data
    for part in parents:
        child = node.setdefault(part, {})
        if not isinstance(child, dict):
            raise SettingsError(f"Cannot override '{dotted_key}': '{part}' is not a section")
        node = child
    node[last] = value


def _describe(error: ValidationError) -> str:
    lines = []
    for item in error.errors():
        place = ".".join(str(part) for part in item["loc"]) or "settings"
        lines.append(f"{place}: {item['msg']}")
    return "Invalid settings:\n" + "\n".join(lines)


_PARTS = ("ocr", "model")


def _fill_part_defaults(data: dict[str, Any]) -> None:
    """Fill a part's missing name from the defaults, and its options if the name is unchanged."""
    defaults = Settings()
    for key in _PARTS:
        section = data.get(key)
        if not isinstance(section, dict):
            continue
        default: PartSettings = getattr(defaults, key)
        name = section.setdefault("name", default.name)
        given = section.get("options") or {}
        if name == default.name and isinstance(given, dict):
            section["options"] = {**default.options, **given}


def load_settings(
    path: Path | None = None, overrides: dict[str, Any] | None = None
) -> Settings:
    """Read the YAML file (if any), apply dotted overrides, and check everything."""
    data = _read_yaml(path) if path is not None else {}
    for key, value in (overrides or {}).items():
        _set_dotted(data, key, value)
    _fill_part_defaults(data)
    try:
        return Settings.model_validate(data)
    except ValidationError as error:
        raise SettingsError(_describe(error)) from error
