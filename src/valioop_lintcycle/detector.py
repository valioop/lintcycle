"""Project language detection for valioop-lintcycle.

Detection is deliberately filesystem-only and dependency-free: a language is
considered present when one of its canonical marker files exists at the project
root. Each detected language carries the *default* runner used to lint it; the
caller may override the runner per language via configuration.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "DEFAULT_RUNNERS",
    "LANGUAGE_MARKERS",
    "DetectedLanguage",
    "detect_languages",
]

# Marker files that signal a language is present, in priority order.
LANGUAGE_MARKERS: dict[str, tuple[str, ...]] = {
    "python": ("pyproject.toml", "setup.py"),
    "typescript": ("package.json",),
    "rust": ("Cargo.toml",),
    "go": ("go.mod",),
}

# The runner used for each language unless overridden by config.
DEFAULT_RUNNERS: dict[str, str] = {
    "python": "ruff",
    "typescript": "eslint",
    "rust": "clippy",
    "go": "golangci-lint",
}


@dataclass(frozen=True, slots=True)
class DetectedLanguage:
    """A language found in a project, with the marker that revealed it."""

    language: str
    marker: str
    runner: str


def detect_languages(root: Path | str) -> list[DetectedLanguage]:
    """Scan ``root`` for known language marker files.

    Returns one :class:`DetectedLanguage` per language whose marker is present,
    in the deterministic order of :data:`LANGUAGE_MARKERS`. A language is
    reported at most once even if several of its markers exist.
    """
    root = Path(root)
    detected: list[DetectedLanguage] = []
    for language, markers in LANGUAGE_MARKERS.items():
        for marker in markers:
            if (root / marker).exists():
                detected.append(
                    DetectedLanguage(
                        language=language,
                        marker=marker,
                        runner=DEFAULT_RUNNERS[language],
                    )
                )
                break
    return detected
