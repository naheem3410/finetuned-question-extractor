"""Builds a ready to run pipeline from the settings."""

from json_extractor.checks import CheckRunner, build_checks
from json_extractor.cutter import QuestionStartCutter
from json_extractor.finder import RuleQuestionFinder
from json_extractor.joiner import Joiner
from json_extractor.model import Extractor, language_models
from json_extractor.ocr import ocr_engines
from json_extractor.pipeline import Pipeline
from json_extractor.readers import build_loader
from json_extractor.settings import Settings
from json_extractor.writers import JsonWriter, ReportWriter


def build_pipeline(settings: Settings) -> Pipeline:
    """Create each part from the settings and wire them together."""
    ocr = ocr_engines.create(settings.ocr.name, **settings.ocr.options)
    model = language_models.create(settings.model.name, **settings.model.options)
    finder = RuleQuestionFinder(model=model, use_model_check=settings.finder.use_model_check)
    cutter = QuestionStartCutter(
        max_chars=settings.cutter.max_chars, context_chars=settings.cutter.context_chars
    )
    return Pipeline(
        loader=build_loader(ocr, settings.pdf),
        finder=finder,
        cutter=cutter,
        extractor=Extractor(model),
        runner=CheckRunner(build_checks(settings.checks.enabled)),
        joiner=Joiner(),
        json_writer=JsonWriter(settings.output_dir),
        report_writer=ReportWriter(settings.report_dir),
        model_name=settings.model.name,
        ocr_name=settings.ocr.name,
    )
