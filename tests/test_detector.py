"""Language detection from fixture directory structures."""

from __future__ import annotations

from valioop_lintcycle.detector import detect_languages


def _touch(root, name):
    (root / name).write_text("", encoding="utf-8")


def test_detects_python_from_pyproject(tmp_path):
    _touch(tmp_path, "pyproject.toml")
    detected = detect_languages(tmp_path)
    assert [d.language for d in detected] == ["python"]
    assert detected[0].runner == "ruff"
    assert detected[0].marker == "pyproject.toml"


def test_detects_python_from_setup_py(tmp_path):
    _touch(tmp_path, "setup.py")
    detected = detect_languages(tmp_path)
    assert [d.language for d in detected] == ["python"]
    assert detected[0].marker == "setup.py"


def test_detects_each_language(tmp_path):
    _touch(tmp_path, "package.json")
    _touch(tmp_path, "Cargo.toml")
    _touch(tmp_path, "go.mod")
    detected = {d.language: d.runner for d in detect_languages(tmp_path)}
    assert detected == {
        "typescript": "eslint",
        "rust": "clippy",
        "go": "golangci-lint",
    }


def test_polyglot_project_detects_all(tmp_path):
    for marker in ("pyproject.toml", "package.json", "Cargo.toml", "go.mod"):
        _touch(tmp_path, marker)
    languages = [d.language for d in detect_languages(tmp_path)]
    assert languages == ["python", "typescript", "rust", "go"]


def test_language_reported_once_even_with_multiple_markers(tmp_path):
    _touch(tmp_path, "pyproject.toml")
    _touch(tmp_path, "setup.py")
    detected = detect_languages(tmp_path)
    assert len(detected) == 1
    assert detected[0].marker == "pyproject.toml"  # priority order


def test_empty_directory_detects_nothing(tmp_path):
    assert detect_languages(tmp_path) == []
