"""golangci-lint runner — Go linting via ``golangci-lint run --out-format=json``."""

from __future__ import annotations

import json
from pathlib import Path

from valioop.core.contracts import Finding, Severity

from . import Runner

_GOLANGCI_SEVERITY = {
    "error": Severity.ERROR,
    "warning": Severity.WARN,
    "info": Severity.INFO,
}


class GolangciRunner(Runner):
    """Run golangci-lint and parse its JSON report.

    The report is a single object with an ``Issues`` array; each issue names the
    originating linter (``FromLinter``) and a ``Pos`` with file and line. Issues
    lack a severity by default, so they are reported as ERROR unless an explicit
    ``Severity`` is present.
    """

    name = "golangci-lint"
    binary = "golangci-lint"
    language = "go"
    supports_fix = False

    def build_command(self, root: Path, fix: bool) -> list[str]:
        return ["golangci-lint", "run", "--out-format=json", "./..."]

    def parse(self, stdout: str, root: Path) -> list[Finding]:
        stdout = stdout.strip()
        if not stdout:
            return []
        try:
            report = json.loads(stdout)
        except json.JSONDecodeError:
            return []
        if not isinstance(report, dict):
            return []

        findings: list[Finding] = []
        for issue in report.get("Issues") or []:
            pos = issue.get("Pos") or {}
            severity = _GOLANGCI_SEVERITY.get(
                str(issue.get("Severity", "")).lower(), Severity.ERROR
            )
            findings.append(
                Finding(
                    severity=severity,
                    message=issue.get("Text", ""),
                    source=pos.get("Filename"),
                    line=pos.get("Line"),
                    rule=issue.get("FromLinter"),
                )
            )
        return findings
