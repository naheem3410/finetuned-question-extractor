"""Rule based checks. Importing this package registers the built in ones."""

from json_extractor.checks import copied_text, json_opens, latex, schema
from json_extractor.checks.base import Check, CheckSubject, check_registry
from json_extractor.checks.runner import CheckRunner, build_checks

__all__ = [
    "Check",
    "CheckRunner",
    "CheckSubject",
    "build_checks",
    "check_registry",
    "copied_text",
    "json_opens",
    "latex",
    "schema",
]
