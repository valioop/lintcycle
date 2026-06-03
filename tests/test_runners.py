"""Runner parsers, graceful skip on missing binary, and fix flag passthrough."""

from __future__ import annotations

import json

import pytest

from valioop.core.contracts import ScaffoldResult, Severity, Status
from valioop_lintcycle import runners
from valioop_lintcycle.adapter import LintcycleAdapter
from valioop_lintcycle.core import lint_project, status_for_findings
from valioop_lintcycle.runners import (
    ClippyRunner,
    EslintRunner,
    GolangciRunner,
    RuffRunner,
)


# --- parsers on sample output ------------------------------------------------


def test_ruff_parser():
    sample = json.dumps(
        [
            {
                "filename": "app.py",
                "code": "F401",
                "message": "`os` imported but unused",
                "location": {"row": 3, "column": 1},
            }
        ]
    )
    findings = RuffRunner().parse(sample, root=".")
    assert len(findings) == 1
    f = findings[0]
    assert f.severity is Severity.ERROR
    assert f.rule == "F401"
    assert f.source == "app.py"
    assert f.line == 3
    assert "unused" in f.message


def test_eslint_parser_maps_severity():
    sample = json.dumps(
        [
            {
                "filePath": "src/index.ts",
                "messages": [
                    {"ruleId": "no-unused-vars", "severity": 2, "message": "x unused", "line": 10},
                    {"ruleId": "semi", "severity": 1, "message": "missing semi", "line": 12},
                ],
            }
        ]
    )
    findings = EslintRunner().parse(sample, root=".")
    assert [f.severity for f in findings] == [Severity.ERROR, Severity.WARN]
    assert findings[0].source == "src/index.ts"
    assert findings[1].rule == "semi"
    assert findings[1].line == 12


def test_clippy_parser_skips_non_diagnostics():
    lines = [
        json.dumps({"reason": "compiler-artifact"}),
        json.dumps(
            {
                "reason": "compiler-message",
                "message": {
                    "level": "warning",
                    "message": "unused variable: `y`",
                    "code": {"code": "unused_variables"},
                    "spans": [{"is_primary": True, "file_name": "src/main.rs", "line_start": 7}],
                },
            }
        ),
        json.dumps(
            {
                "reason": "compiler-message",
                "message": {"level": "warning", "message": "summary", "spans": []},
            }
        ),
    ]
    findings = ClippyRunner().parse("\n".join(lines), root=".")
    assert len(findings) == 1
    f = findings[0]
    assert f.severity is Severity.WARN
    assert f.source == "src/main.rs"
    assert f.line == 7
    assert f.rule == "unused_variables"


def test_golangci_parser():
    sample = json.dumps(
        {
            "Issues": [
                {
                    "FromLinter": "govet",
                    "Text": "shadow declaration",
                    "Pos": {"Filename": "main.go", "Line": 42},
                }
            ]
        }
    )
    findings = GolangciRunner().parse(sample, root=".")
    assert len(findings) == 1
    f = findings[0]
    assert f.severity is Severity.ERROR
    assert f.rule == "govet"
    assert f.source == "main.go"
    assert f.line == 42


@pytest.mark.parametrize(
    "runner_cls", [RuffRunner, EslintRunner, ClippyRunner, GolangciRunner]
)
def test_parsers_tolerate_empty_and_garbage(runner_cls):
    runner = runner_cls()
    assert runner.parse("", root=".") == []
    assert runner.parse("not json", root=".") == []


# --- missing binary ----------------------------------------------------------


def test_missing_binary_emits_warn_and_does_not_run(monkeypatch):
    monkeypatch.setattr(runners.shutil, "which", lambda _b: None)

    def _boom(*a, **k):  # subprocess must never be called when binary is absent
        raise AssertionError("subprocess.run should not run for missing binary")

    monkeypatch.setattr(runners.subprocess, "run", _boom)

    output = RuffRunner().execute(".", fix=False)
    assert output.ran is False
    assert output.returncode is None
    assert len(output.findings) == 1
    assert output.findings[0].severity is Severity.WARN
    assert output.findings[0].rule == "missing-binary"


def test_lint_project_skips_missing_binaries_without_crashing(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(runners.shutil, "which", lambda _b: None)

    result = lint_project(tmp_path)
    assert isinstance(result, ScaffoldResult)
    assert all(f.rule == "missing-binary" for f in result.findings)


# --- fix flag passthrough ----------------------------------------------------


class _FakeCompleted:
    def __init__(self, stdout="", returncode=0):
        self.stdout = stdout
        self.stderr = ""
        self.returncode = returncode


def test_fix_flag_passed_through_to_supporting_runner(monkeypatch):
    monkeypatch.setattr(runners.shutil, "which", lambda _b: "/usr/bin/ruff")
    captured = {}

    def _fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return _FakeCompleted(stdout="[]")

    monkeypatch.setattr(runners.subprocess, "run", _fake_run)

    RuffRunner().execute(".", fix=True)
    assert "--fix" in captured["cmd"]


def test_fix_flag_not_passed_to_runner_without_support(monkeypatch):
    monkeypatch.setattr(runners.shutil, "which", lambda _b: "/usr/bin/cargo")
    captured = {}

    def _fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return _FakeCompleted(stdout="")

    monkeypatch.setattr(runners.subprocess, "run", _fake_run)

    ClippyRunner().execute(".", fix=True)  # clippy.supports_fix is False
    assert "--fix" not in captured["cmd"]


# --- status / fail_level + adapter ------------------------------------------


def test_status_respects_fail_level():
    warn = [type("F", (), {"severity": Severity.WARN})()]
    # error fail_level: a warning is non-fatal
    assert status_for_findings(warn, "error") is Status.WARN
    # warn fail_level: a warning fails the run
    assert status_for_findings(warn, "warn") is Status.ERROR
    assert status_for_findings([], "warn") is Status.OK


def test_adapter_returns_toolresult(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(runners.shutil, "which", lambda _b: None)

    result = LintcycleAdapter().run({"path": str(tmp_path), "fail_level": "error"})
    assert result.tool == "lintcycle"
    assert result.phase.value == "three"
    # only a missing-binary WARN -> WARN status under error fail_level
    assert result.status is Status.WARN
    assert isinstance(result.payload, ScaffoldResult)
