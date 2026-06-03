# valioop-lintcycle

A unified, language-aware linter runner for the [ValiOOP](../valioop-core) ecosystem
(Phase THREE). It detects the languages in a project, runs the appropriate linter
for each as a subprocess, and parses their output into shared `Finding` objects.

## What it does

1. **Detects languages** by their marker files at the project root:

   | Language        | Marker(s)                  | Default runner   |
   | --------------- | -------------------------- | ---------------- |
   | Python          | `pyproject.toml`, `setup.py` | `ruff`         |
   | TypeScript / JS | `package.json`             | `eslint`         |
   | Rust            | `Cargo.toml`               | `clippy`         |
   | Go              | `go.mod`                   | `golangci-lint`  |

2. **Runs the configured runner** for each detected language as a subprocess and
   **parses its machine-readable output** (ruff / eslint JSON, `cargo clippy`
   newline-JSON, golangci-lint JSON) into `Finding(file, line, rule, message)`.

3. **Respects `fail_level`** — `error` (default) only fails the run on
   error-severity findings; `warn` fails on any warning or error.

4. **`--fix`** passes the fix flag to runners that support it (ruff, eslint).

5. **Never crashes on a missing linter**: an absent binary produces a `WARN`
   finding and that language is skipped.

## Usage

```bash
valioop-lintcycle run                       # lint the current directory
valioop-lintcycle run --path ./myproject
valioop-lintcycle run --fix                 # apply autofixes where supported
valioop-lintcycle run --fail-level warn     # fail on warnings too
```

The tool also registers a `lintcycle` adapter on the `valioop.tools` entry-point
group, so valioop-core discovers and runs it as part of a pipeline:

```python
from valioop_lintcycle import LintcycleAdapter

result = LintcycleAdapter().run({"path": ".", "fix": False, "fail_level": "error"})
for finding in result.findings:
    print(finding.severity, finding.source, finding.line, finding.message)
```

## Development

```bash
pip install -e ".[test]"
pytest
```
