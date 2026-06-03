"""ValiOOP adapter exposing lintcycle to the core orchestration layer.

The adapter satisfies the structural :class:`~valioop.core.contracts.ToolAdapter`
protocol: a single ``run(config) -> ToolResult``. It is registered under the
``lintcycle`` name via the ``valioop.tools`` entry-point group so valioop-core
discovers it without a hard import.
"""

from __future__ import annotations

import time
from typing import Any

from valioop.core.contracts import Phase, ScaffoldResult, Status, ToolResult

from . import __version__
from .core import lint_project, status_for_findings


class LintcycleAdapter:
    """Adapter bridging valioop-core to the lintcycle runner pipeline."""

    name = "lintcycle"
    phase = Phase.THREE

    def run(self, config: dict[str, Any]) -> ToolResult:
        """Lint the project described by ``config`` and return a ToolResult.

        Recognised config keys:
            path / root: project directory (default ``"."``).
            fix: pass ``--fix`` to capable runners (default False).
            fail_level: ``"warn"`` or ``"error"`` (default ``"error"``).
            runners: ``{language: runner_name}`` overrides.
        """
        root = config.get("path", config.get("root", "."))
        fix = bool(config.get("fix", False))
        fail_level = config.get("fail_level", "error")
        runner_overrides = config.get("runners") or {}

        start = time.perf_counter()
        result: ScaffoldResult = lint_project(
            root,
            fix=fix,
            fail_level=fail_level,
            runner_overrides=runner_overrides,
        )
        duration_ms = (time.perf_counter() - start) * 1000.0
        status = status_for_findings(result.findings, fail_level)

        return ToolResult(
            tool=self.name,
            phase=self.phase,
            status=status,
            version=__version__,
            duration_ms=duration_ms,
            payload=result,
            findings=result.findings,
            metadata={"fix": fix, "fail_level": fail_level},
        )


def get_adapter() -> LintcycleAdapter:
    """Factory used by the ``valioop.tools`` entry point.

    The core registry instantiates adapters by calling the loaded entry-point
    object only when it is *not* already a ToolAdapter. Because the adapter
    class itself structurally satisfies the runtime-checkable protocol, pointing
    the entry point at a factory (rather than the class) guarantees the registry
    receives a proper instance — mirroring the rest of the ValiOOP ecosystem.
    """
    return LintcycleAdapter()
