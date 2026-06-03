"""ESLint runner — TypeScript/JavaScript linting via ``eslint -f json``."""

from __future__ import annotations

import json
from pathlib import Path

from valioop.core.contracts import Finding, Severity

from . import Runner

# ESLint severity codes: 1 = warning, 2 = error.
_ESLINT_SEVERITY = {1: Severity.WARN, 2: Severity.ERROR}


class EslintRunner(Runner):
    """Run ESLint and parse its JSON formatter output.

    ESLint emits one object per file, each carrying a ``messages`` array whose
    numeric ``severity`` maps onto :class:`Severity`. Supports ``--fix``.
    """

    name = "eslint"
    binary = "eslint"
    language = "typescript"
    supports_fix = True

    def build_command(self, root: Path, fix: bool) -> list[str]:
        command = ["eslint", "-f", "json"]
        if fix:
            command.append("--fix")
        command.append(".")
        return command

    def parse(self, stdout: str, root: Path) -> list[Finding]:
        stdout = stdout.strip()
        if not stdout:
            return []
        try:
            files = json.loads(stdout)
        except json.JSONDecodeError:
            return []
        if not isinstance(files, list):
            return []

        findings: list[Finding] = []
        for file_result in files:
            file_path = file_result.get("filePath")
            for message in file_result.get("messages", []):
                severity = _ESLINT_SEVERITY.get(
                    message.get("severity", 2), Severity.ERROR
                )
                findings.append(
                    Finding(
                        severity=severity,
                        message=message.get("message", ""),
                        source=file_path,
                        line=message.get("line"),
                        rule=message.get("ruleId"),
                    )
                )
        return findings
