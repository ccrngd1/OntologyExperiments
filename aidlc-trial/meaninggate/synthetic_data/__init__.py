"""U4 - the seeded synthetic payor world, its ground-truth manifest, and the
flattened warehouse the two harnesses query.

This package holds the ONLY source of data in this repository (`DC-1`). No real
protected health information or personally identifiable information enters here
or anywhere else: every record is generated from a fixed seed, and every name,
identifier and amount is plainly invented by construction.

The public surface is deliberately narrow. `__init__.py` carries the package's
public names and no internal wiring, per the affirmed practice - in particular it
does NOT re-export `column_register`, because nothing on the ungoverned path may
import that module and a convenience re-export here would make the import-graph
assertion (`AC9.4.1`) harder to state than it needs to be.

THE RE-EXPORTS ARE LAZY, AND THAT IS A CORRECTNESS REQUIREMENT RATHER THAN AN
OPTIMISATION. Importing any submodule of a package executes the package's
`__init__.py` first. So an `__init__.py` that eagerly imported `warehouse` would
put the warehouse into `sys.modules` the instant anything imported the generator
or the manifest - and `AC9.1.1`, `AC9.1.2` and `D2` require exactly the opposite:
that producing the ground-truth manifest reaches neither the warehouse nor the
semantic layer, so that `VC-1`'s zero diff compares two INDEPENDENT routes rather
than one route against itself.

This was not theoretical. An eager version of this file was written first, and
checks 8 and 9 failed on it immediately: `generator.py` does
`from meaninggate.synthetic_data import eligibility`, which ran this module,
which imported `warehouse`, which put it in the manifest's import closure. The
independence property is unachievable with eager re-exports, so PEP 562's module
`__getattr__` is how the package keeps a public surface without forfeiting it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - type checkers resolve these statically
    from meaninggate.synthetic_data.generator import (
        DegenerateWorldError,
        SyntheticWorldGenerator,
    )
    from meaninggate.synthetic_data.manifest import (
        DefinitionGroundTruth,
        GroundTruthManifest,
        ManifestError,
        ManifestIncomplete,
        ManifestInconsistent,
        ManifestMalformed,
        ManifestNotFound,
        ManifestVersionMismatch,
        read,
        serialize,
        write,
    )
    from meaninggate.synthetic_data.parameters import GeneratorParameters
    from meaninggate.synthetic_data.records import (
        GeneratedWorld,
        GenerationRequest,
        ViolationShape,
    )
    from meaninggate.synthetic_data.violations import (
        InjectedViolation,
        ViolationInjectionError,
        ViolationInjector,
    )
    from meaninggate.synthetic_data.warehouse import (
        ClaimWarehouse,
        WarehouseError,
        WarehouseSchemaDrift,
        WarehouseSchemaDump,
        schema_dump,
    )

# Public name -> the submodule that defines it. A mapping rather than a chain of
# `if` statements, so a name can never resolve to the wrong module.
_EXPORTS: dict[str, str] = {
    "ClaimWarehouse": "warehouse",
    "DefinitionGroundTruth": "manifest",
    "DegenerateWorldError": "generator",
    "GeneratedWorld": "records",
    "GenerationRequest": "records",
    "GeneratorParameters": "parameters",
    "GroundTruthManifest": "manifest",
    "InjectedViolation": "violations",
    "ManifestError": "manifest",
    "ManifestIncomplete": "manifest",
    "ManifestInconsistent": "manifest",
    "ManifestMalformed": "manifest",
    "ManifestNotFound": "manifest",
    "ManifestVersionMismatch": "manifest",
    "SyntheticWorldGenerator": "generator",
    "ViolationInjectionError": "violations",
    "ViolationInjector": "violations",
    "ViolationShape": "records",
    "WarehouseError": "warehouse",
    "WarehouseSchemaDrift": "warehouse",
    "WarehouseSchemaDump": "warehouse",
    "read": "manifest",
    "schema_dump": "warehouse",
    "serialize": "manifest",
    "write": "manifest",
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
    "ClaimWarehouse",
    "DefinitionGroundTruth",
    "DegenerateWorldError",
    "GeneratedWorld",
    "GenerationRequest",
    "GeneratorParameters",
    "GroundTruthManifest",
    "InjectedViolation",
    "ManifestError",
    "ManifestIncomplete",
    "ManifestInconsistent",
    "ManifestMalformed",
    "ManifestNotFound",
    "ManifestVersionMismatch",
    "SyntheticWorldGenerator",
    "ViolationInjectionError",
    "ViolationInjector",
    "ViolationShape",
    "WarehouseError",
    "WarehouseSchemaDrift",
    "WarehouseSchemaDump",
    "read",
    "schema_dump",
    "serialize",
    "write",
]
