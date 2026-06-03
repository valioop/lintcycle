"""Click CLI for valioop-lintcycle.

``valioop-lintcycle run`` detects languages, runs their linters, prints the
findings, and exits non-zero according to ``--fail-level``.
"""

from __future__ import annotations

import click

from valioop.core.contracts import Severity, Status

from . import __version__
from .adapter import LintcycleAdapter
from .core import FAIL_LEVELS

_SEVERITY_LABEL = {
    Severity.ERROR: "error",
    Severity.WARN: "warn",
    Severity.INFO: "info",
}


@click.group()
@click.version_option(__version__, prog_name="valioop-lintcycle")
def cli() -> None:
    """Unified, language-aware linter runner for ValiOOP projects."""


@cli.command()
@click.option(
    "--path",
    default=".",
    type=click.Path(exists=True, file_okay=False),
    help="Project directory to lint.",
)
@click.option("--fix", is_flag=True, help="Apply autofixes where the linter supports it.")
@click.option(
    "--fail-level",
    type=click.Choice(FAIL_LEVELS),
    default="error",
    show_default=True,
    help="Severity at which the run exits non-zero.",
)
def run(path: str, fix: bool, fail_level: str) -> None:
    """Detect languages, lint them, and report findings."""
    adapter = LintcycleAdapter()
    result = adapter.run({"path": path, "fix": fix, "fail_level": fail_level})

    findings = result.findings
    if not findings:
        click.echo("No findings.")
    for finding in findings:
        label = _SEVERITY_LABEL.get(finding.severity, finding.severity.value)
        location = finding.source or "?"
        if finding.line is not None:
            location = f"{location}:{finding.line}"
        rule = f" [{finding.rule}]" if finding.rule else ""
        click.echo(f"{label}: {location}{rule} {finding.message}")

    summary = (
        f"\n{result.error_count} error(s), {result.warn_count} warning(s) "
        f"- status: {result.status.value}"
    )
    click.echo(summary)

    raise SystemExit(0 if result.status in (Status.OK, Status.WARN, Status.SKIPPED) else 1)


if __name__ == "__main__":
    cli()
