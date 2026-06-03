"""Orchestration: detect languages, run their runners, collect findings."""

from __future__ import annotations

from pathlib import Path

from valioop.core.contracts import Finding, ScaffoldResult, Severity, Status

from .detector import detect_languages
from .runners import get_runner

__all__ = ["FAIL_LEVELS", "lint_project", "status_for_findings"]

FAIL_LEVELS = ("warn", "error")


def status_for_findings(
    findings: tuple[Finding, ...] | list[Finding], fail_level: str
) -> Status:
    """Derive an overall :class:`Status` from findings and a fail level.

    ``fail_level == "error"``: only error-severity findings fail the run; warns
    downgrade to a WARN status. ``fail_level == "warn"``: any warn or error
    finding fails the run.
    """
    has_error = any(f.severity is Severity.ERROR for f in findings)
    has_warn = any(f.severity is Severity.WARN for f in findings)

    if fail_level == "warn":
        return Status.ERROR if (has_error or has_warn) else Status.OK
    # Default / "error".
    if has_error:
        return Status.ERROR
    if has_warn:
        return Status.WARN
    return Status.OK


def lint_project(
    root: Path | str,
    *,
    fix: bool = False,
    fail_level: str = "error",
    runner_overrides: dict[str, str] | None = None,
) -> ScaffoldResult:
    """Detect languages under ``root`` and run each language's runner.

    Args:
        root: Project directory to scan.
        fix: When True, runners that support it receive their ``--fix`` flag.
        fail_level: ``"warn"`` or ``"error"`` (informational here; the caller
            derives status via :func:`status_for_findings`).
        runner_overrides: Optional ``{language: runner_name}`` map overriding the
            default runner for a detected language.

    Returns:
        A :class:`ScaffoldResult` whose ``findings`` aggregate every runner's
        output. An unknown configured runner or a missing binary yields a WARN
        finding rather than an exception.
    """
    root = Path(root)
    overrides = runner_overrides or {}
    findings: list[Finding] = []

    for detected in detect_languages(root):
        runner_name = overrides.get(detected.language, detected.runner)
        runner_cls = get_runner(runner_name)
        if runner_cls is None:
            findings.append(
                Finding(
                    severity=Severity.WARN,
                    message=(
                        f"No runner named {runner_name!r} for "
                        f"{detected.language}; skipping"
                    ),
                    source=detected.language,
                    rule="unknown-runner",
                )
            )
            continue

        output = runner_cls().execute(root, fix=fix)
        findings.extend(output.findings)

    return ScaffoldResult(
        findings=tuple(findings),
        template_used=None,
    )
