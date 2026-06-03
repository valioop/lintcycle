"""Ruff runner — Python linting via ``ruff check`` JSON output."""

from __future__ import annotations

import json
from pathlib import Path

from valioop.core.contracts import Finding, Severity

from . import Runner


class RuffRunner(Runner):
    """Run Ruff and parse its ``--output-format=json`` payload.

    Ruff does not assign per-rule severities, so every violation is reported as
    an ERROR finding. Supports ``--fix`` for autofixable rules.
    """

    name = "ruff"
    binary = "ruff"
    language = "python"
    supports_fix = True

    def build_command(self, root: Path, fix: bool) -> list[str]:
        command = ["ruff", "check", "--output-format=json"]
        if fix:
            command.append("--fix")
        command.append(".")
        return command

    def parse(self, stdout: str, root: Path) -> list[Finding]:
        stdout = stdout.strip()
        if not stdout:
            return []
        try:
            items = json.loads(stdout)
        except json.JSONDecodeError:
            return []
        if not isinstance(items, list):
            return []

        findings: list[Finding] = []
        for item in items:
            location = item.get("location") or {}
            findings.append(
                Finding(
                    severity=Severity.ERROR,
                    message=item.get("message", ""),
                    source=item.get("filename"),
                    line=location.get("row"),
                    rule=item.get("code"),
                )
            )
        return findings
