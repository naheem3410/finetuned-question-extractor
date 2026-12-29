"""Settings for a training run."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from json_extractor.settings import SettingsError


class TrainSettings(BaseModel):
    """QLoRA fine-tuning settings. Defaults suit a 7B model on a single Colab GPU."""

    model_config = ConfigDict(extra="forbid")

    base_model: str = "unsloth/Qwen2.5-7B-Instruct-bnb-4bit"
    train_file: Path = Path("data/train.jsonl")
    validation_file: Path | None = Path("data/validation.jsonl")
    output_dir: Path = Path("models/model-v1")
    max_seq_length: int = Field(default=4096, gt=0)
    lora_r: int = Field(default=16, gt=0)
    lora_alpha: int = Field(default=16, gt=0)
    lora_dropout: float = Field(default=0.0, ge=0, lt=1)
    learning_rate: float = Field(default=2e-4, gt=0)
    epochs: float = Field(default=1.0, gt=0)
    batch_size: int = Field(default=2, gt=0)
    grad_accum: int = Field(default=4, gt=0)
    warmup_ratio: float = Field(default=0.1, ge=0, lt=1)
    weight_decay: float = 0.001
    seed: int = 3407
    logging_steps: int = Field(default=5, gt=0)
    instruction_part: str = "<|im_start|>user\n"
    response_part: str = "<|im_start|>assistant\n"


def load_train_settings(path: Path | None) -> TrainSettings:
    """Read training settings from YAML. No file means all defaults."""
    data: dict = {}
    if path is not None:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError) as error:
            raise SettingsError(f"Cannot read training settings {path}: {error}") from error
    try:
        return TrainSettings.model_validate(data)
    except ValidationError as error:
        lines = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
        raise SettingsError("Invalid training settings:\n" + "\n".join(lines)) from error
