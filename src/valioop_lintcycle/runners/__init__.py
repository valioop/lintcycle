"""Linter runners for valioop-lintcycle.

Each runner knows how to (a) build the subprocess command for its linter,
(b) parse that linter's machine-readable output into :class:`Finding` objects,
and (c) report whether its binary is installed. The shared :class:`Runner`
base orchestrates execution and degrades gracefully when the binary is missing.

Parsing is intentionally separated from execution so parsers can be unit-tested
against captured sample output without spawning a subprocess.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from valioop.core.contracts import Finding, Severity

__all__ = [
    "RUNNERS",
    "Runner",
    "RunnerOutput",
    "get_runner",
]


@dataclass(frozen=True, slots=True)
class RunnerOutput:
    """Outcome of attempting to run a single linter."""

    findings: tuple[Finding, ...]
    ran: bool
    returncode: int | None


class Runner:
    """Base class for a single-language linter runner.

    Subclasses set the class attributes and implement
    :meth:`build_command` and :meth:`parse`.
    """

    #: Identifier used in config and as the ``source`` of findings.
    name: str = ""
    #: Executable looked up on ``PATH`` to decide availability.
    binary: str = ""
    #: Language this runner lints (matches :mod:`detector` keys).
    language: str = ""
    #: Whether the linter accepts a ``--fix`` style flag.
    supports_fix: bool = False

    def build_command(self, root: Path, fix: bool) -> list[str]:
        """Return the argv used to invoke the linter inside ``root``."""
        raise NotImplementedError

    def parse(self, stdout: str, root: Path) -> list[Finding]:
        """Parse linter ``stdout`` into findings. Tolerates empty/garbage input."""
        raise NotImplementedError

    def is_available(self) -> bool:
        """True when the linter binary is resolvable on ``PATH``."""
        return shutil.which(self.binary) is not None

    def _missing_binary_finding(self) -> Finding:
        return Finding(
            severity=Severity.WARN,
            message=(
                f"{self.binary!r} is not installed; skipping {self.language} "
                f"linting with {self.name}"
            ),
            source=self.name,
            rule="missing-binary",
        )

    def execute(self, root: Path | str, fix: bool = False) -> RunnerOutput:
        """Run the linter against ``root``.

        If the binary is missing, no subprocess is spawned: a single WARN
        finding is returned and ``ran`` is False, so the overall run never
        crashes on an absent linter.
        """
        root = Path(root)
        if not self.is_available():
            return RunnerOutput(
                findings=(self._missing_binary_finding(),),
                ran=False,
                returncode=None,
            )

        command = self.build_command(root, fix and self.supports_fix)
        completed = subprocess.run(  # noqa: S603 - command built from trusted runner config
            command,
            cwd=str(root),
            capture_output=True,
            text=True,
        )
        findings = tuple(self.parse(completed.stdout, root))
        return RunnerOutput(
            findings=findings,
            ran=True,
            returncode=completed.returncode,
        )


# Populated at the bottom of the package once concrete runners are imported.
RUNNERS: dict[str, type[Runner]] = {}


def get_runner(name: str) -> type[Runner] | None:
    """Return the runner class registered under ``name``, or None."""
    return RUNNERS.get(name)


# Concrete runners register themselves into RUNNERS via this import.
from .clippy import ClippyRunner  # noqa: E402
from .eslint import EslintRunner  # noqa: E402
from .golangci import GolangciRunner  # noqa: E402
from .ruff import RuffRunner  # noqa: E402

RUNNERS.update(
    {
        RuffRunner.name: RuffRunner,
        EslintRunner.name: EslintRunner,
        ClippyRunner.name: ClippyRunner,
        GolangciRunner.name: GolangciRunner,
    }
)

__all__ += ["ClippyRunner", "EslintRunner", "GolangciRunner", "RuffRunner"]
