"""The `ReportComposer`: the sections, from values it is handed (`BR2.11`).

Every module here imports only U2's output vocabulary and this subpackage, so no
harness, verifier, semantic-layer or ontology object can reach the rendering code:
the boundary is a property of this path, which a scan checks. A LAZY PUBLIC SURFACE
(PEP 562): importing this package loads no submodule.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - type checkers resolve these statically
    from meaninggate.runner.composer.contrast_section import render_contrast_section
    from meaninggate.runner.composer.error_block import render_error_block
    from meaninggate.runner.composer.governed_section import (
        render_governed_section,
        render_model_free_governed_section,
    )
    from meaninggate.runner.composer.run_section import render_run_section
    from meaninggate.runner.composer.scoring_section import render_scoring_section
    from meaninggate.runner.composer.six_definitions_section import (
        render_six_definitions_section,
    )
    from meaninggate.runner.composer.trailer import render_trailer
    from meaninggate.runner.composer.ungoverned_section import (
        render_model_free_ungoverned_section,
        render_ungoverned_section,
    )
    from meaninggate.runner.composer.verification_section import (
        render_verification_section,
    )

_EXPORTS: dict[str, str] = {
    "render_contrast_section": "contrast_section",
    "render_error_block": "error_block",
    "render_governed_section": "governed_section",
    "render_model_free_governed_section": "governed_section",
    "render_model_free_ungoverned_section": "ungoverned_section",
    "render_run_section": "run_section",
    "render_scoring_section": "scoring_section",
    "render_six_definitions_section": "six_definitions_section",
    "render_trailer": "trailer",
    "render_ungoverned_section": "ungoverned_section",
    "render_verification_section": "verification_section",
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
    "render_contrast_section",
    "render_error_block",
    "render_governed_section",
    "render_model_free_governed_section",
    "render_model_free_ungoverned_section",
    "render_run_section",
    "render_scoring_section",
    "render_six_definitions_section",
    "render_trailer",
    "render_ungoverned_section",
    "render_verification_section",
]

# Drift guard: the literal surface and the export mapping name the same set.
if sorted(__all__) != sorted(_EXPORTS):
    raise ImportError(
        f"{__name__}.__all__ {sorted(__all__)} disagrees with its export mapping "
        f"{sorted(_EXPORTS)}"
    )
