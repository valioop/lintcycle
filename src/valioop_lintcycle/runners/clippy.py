"""Clippy runner — Rust linting via ``cargo clippy --message-format=json``."""

from __future__ import annotations

import json
from pathlib import Path

from valioop.core.contracts import Finding, Severity

from . import Runner

# Rustc/Clippy diagnostic levels mapped onto Severity.
_CLIPPY_LEVEL = {
    "error": Severity.ERROR,
    "warning": Severity.WARN,
    "note": Severity.INFO,
    "help": Severity.INFO,
}


class ClippyRunner(Runner):
    """Run ``cargo clippy`` and parse its newline-delimited JSON stream.

    Cargo emits one JSON object per line; only objects with
    ``reason == "compiler-message"`` carry diagnostics. The first primary span
    supplies the file and line. Clippy's own ``--fix`` is not wired up here.
    """

    name = "clippy"
    binary = "cargo"
    language = "rust"
    supports_fix = False

    def build_command(self, root: Path, fix: bool) -> list[str]:
        return ["cargo", "clippy", "--message-format=json"]

    def parse(self, stdout: str, root: Path) -> list[Finding]:
        findings: list[Finding] = []
        for line in stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("reason") != "compiler-message":
                continue

            message = record.get("message") or {}
            level = message.get("level", "warning")
            # Clippy emits a final summary message with no spans; skip those.
            spans = message.get("spans") or []
            primary = next(
                (s for s in spans if s.get("is_primary")),
                spans[0] if spans else None,
            )
            if primary is None:
                continue

            code = message.get("code") or {}
            findings.append(
                Finding(
                    severity=_CLIPPY_LEVEL.get(level, Severity.WARN),
                    message=message.get("message", ""),
                    source=primary.get("file_name"),
                    line=primary.get("line_start"),
                    rule=code.get("code") if isinstance(code, dict) else None,
                )
            )
        return findings
