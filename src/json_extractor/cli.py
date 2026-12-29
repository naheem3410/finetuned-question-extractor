"""Command line entry point: run, evaluate, make-training-data and train."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from json_extractor.builders import build_pipeline
from json_extractor.evaluate import evaluate, format_result
from json_extractor.logs import setup_logging
from json_extractor.settings import SettingsError, load_settings
from json_extractor.training.config import load_train_settings
from json_extractor.training.dataset import make_training_data

DEFAULT_CONFIG = Path("config/settings.yaml")

# Option name on the command line -> dotted settings key.
_SIMPLE_OVERRIDES = {
    "input_dir": "input_dir",
    "output_dir": "output_dir",
    "report_dir": "report_dir",
    "ocr": "ocr.name",
    "model": "model.name",
    "max_chars": "cutter.max_chars",
    "log_level": "logging.level",
    "log_file": "logging.file",
}


def _overrides(args: argparse.Namespace) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for option, key in _SIMPLE_OVERRIDES.items():
        value = getattr(args, option)
        if value is not None:
            found[key] = value
    # A different part name makes the old options meaningless, so they are cleared.
    for part in ("ocr", "model"):
        if f"{part}.name" in found:
            found[f"{part}.options"] = {}
    if args.checks is not None:
        found["checks.enabled"] = [name.strip() for name in args.checks.split(",") if name.strip()]
    for item in args.set or []:
        key, separator, raw = item.partition("=")
        if not separator or not key.strip():
            raise SettingsError(f"--set needs key=value, got '{item}'")
        found[key.strip()] = yaml.safe_load(raw)
    return found


def _run(args: argparse.Namespace) -> int:
    config = args.config or (DEFAULT_CONFIG if DEFAULT_CONFIG.exists() else None)
    settings = load_settings(config, _overrides(args))
    setup_logging(settings.logging.level, settings.logging.file)
    report, report_path = build_pipeline(settings).run_folder(settings.input_dir)
    failed = [entry for entry in report.files if entry.status == "failed"]
    print(f"Files: {len(report.files)}   failed: {len(failed)}")
    print(f"Questions: {sum(f.questions for f in report.files)}   "
          f"passed all checks: {sum(f.questions_passed for f in report.files)}   "
          f"rejected: {sum(f.rejected for f in report.files)}")
    print(f"Report: {report_path}")
    return 1 if failed else 0


def _evaluate(args: argparse.Namespace) -> int:
    result = evaluate(args.gold_dir, args.predictions_dir, args.report)
    print(format_result(result))
    if args.json_out:
        args.json_out.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return 0


def _make_training_data(args: argparse.Namespace) -> int:
    train, validation = make_training_data(
        args.texts_dir, args.labels_dir, args.out_dir, args.validation_fraction
    )
    print(f"Wrote {train} training and {validation} validation examples to {args.out_dir}")
    return 0


def _train(args: argparse.Namespace) -> int:
    from json_extractor.training.trainer import run_training

    output = run_training(load_train_settings(args.config))
    print(f"Saved the trained adapter to {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="json-extractor", description="Exam questions to JSON.")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="process every file in the input folder")
    run.add_argument("--config", type=Path, help="settings file (default: config/settings.yaml)")
    run.add_argument("--input-dir", dest="input_dir")
    run.add_argument("--output-dir", dest="output_dir")
    run.add_argument("--report-dir", dest="report_dir")
    run.add_argument("--ocr", help="OCR engine name")
    run.add_argument("--model", help="language model name")
    run.add_argument("--max-chars", dest="max_chars", type=int, help="largest piece sent to the model")
    run.add_argument("--checks", help="comma separated list of checks to run")
    run.add_argument("--log-level", dest="log_level")
    run.add_argument("--log-file", dest="log_file")
    run.add_argument("--set", action="append", metavar="KEY=VALUE", help="override any setting")
    run.set_defaults(handler=_run)

    score = commands.add_parser("evaluate", help="score output files against correct ones")
    score.add_argument("--gold-dir", type=Path, required=True)
    score.add_argument("--predictions-dir", type=Path, required=True)
    score.add_argument("--report", type=Path, help="run report to read check rates from")
    score.add_argument("--json-out", type=Path, help="also write the result as JSON")
    score.set_defaults(handler=_evaluate)

    data = commands.add_parser("make-training-data", help="build training files from labelled texts")
    data.add_argument("--texts-dir", type=Path, required=True)
    data.add_argument("--labels-dir", type=Path, required=True)
    data.add_argument("--out-dir", type=Path, required=True)
    data.add_argument("--validation-fraction", type=float, default=0.1)
    data.set_defaults(handler=_make_training_data)

    train = commands.add_parser("train", help="fine-tune the model with QLoRA")
    train.add_argument("--config", type=Path, help="training settings file")
    train.set_defaults(handler=_train)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the chosen command. Returns the exit code."""
    args = build_parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except (SettingsError, ValueError, FileNotFoundError, RuntimeError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
