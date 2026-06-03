"""valioop-lintcycle — unified, language-aware linter runner for ValiOOP.

Scans a project for the languages it contains, runs the configured linter for
each as a subprocess, and parses their output into shared
:class:`~valioop.core.contracts.Finding` objects.

Public surface:
    detect_languages   discover languages present at a project root
    lint_project       run all detected runners and collect findings
    status_for_findings derive a Status given findings and a fail level
    LintcycleAdapter   the valioop-core adapter
"""

from .core import lint_project, status_for_findings
from .detector import DetectedLanguage, detect_languages

__version__ = "1.0.0"

__all__ = [
    "DetectedLanguage",
    "LintcycleAdapter",
    "detect_languages",
    "lint_project",
    "status_for_findings",
    "__version__",
]


def __getattr__(name: str):  # pragma: no cover - thin lazy import shim
    # Avoid importing the adapter (and its heavier deps) at package import time.
    if name == "LintcycleAdapter":
        from .adapter import LintcycleAdapter

        return LintcycleAdapter
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
