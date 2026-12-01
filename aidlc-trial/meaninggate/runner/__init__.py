"""U9 - the runner: the one front door a person outside the team runs.

`DemonstrationRunner` sequences a run, states its cost, and owns the exit status;
its `ReportComposer`, in `composer/`, assembles the sections from values it is
handed. Four commands (`C1`): the full run, the model-free run, the dedicated six-rate
command and the opt-in scoring run.

A LAZY PUBLIC SURFACE (PEP 562), as every other package in `meaninggate`. Importing
this package loads no submodule, so importing it - which `python -m meaninggate` and
`python -m meaninggate.six_definitions` do - pulls nothing into the importer's
closure until a name is asked for, and has no side effect (`BR2.13`). `__all__` is a
literal, and a drift guard refuses one that disagrees with the export mapping.

The runner is the only package permitted to import the ungoverned harness (`ADR-011`),
and only `harness_stages` does.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - type checkers resolve these statically
    from meaninggate.runner.command_line import RunnerCommand
    from meaninggate.runner.dependencies import RunnerDependencies
    from meaninggate.runner.entry import main, run_command, six_definitions_main
    from meaninggate.runner.exit_decision import ExitReason, ExitStatus

_EXPORTS: dict[str, str] = {
    "ExitReason": "exit_decision",
    "ExitStatus": "exit_decision",
    "RunnerCommand": "command_line",
    "RunnerDependencies": "dependencies",
    "main": "entry",
    "run_command": "entry",
    "six_definitions_main": "entry",
}


def __getattr__(name: str) -> Any:
    """Resolve a public name by importing only the submodule that defines it."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib

    module = importlib.import_module(f"{__name__}.{module_name}")
    return getattr(module, name)


def __dir__() -> list[str]:
    return sorted(_EXPORTS)


__all__ = [
    "ExitReason",
    "ExitStatus",
    "RunnerCommand",
    "RunnerDependencies",
    "main",
    "run_command",
    "six_definitions_main",
]

# Drift guard: the literal surface and the export mapping name the same set.
if sorted(__all__) != sorted(_EXPORTS):
    raise ImportError(
        f"{__name__}.__all__ {sorted(__all__)} disagrees with its export mapping "
        f"{sorted(_EXPORTS)}"
    )
