"""The ground-truth manifest: VC-1's correctness oracle.

THE ACCUMULATOR IS PUSH-ONLY AND HAS NO READER (security-design D1). It is
opened before generation begins, receives facts as the generator decides them,
and is closed once. It holds no reference to the world and exposes no query
method.

That shape is what makes the independence structural rather than narrated. A
pull design - walk the finished world and count - would be one implementation
measuring another, and VC-1's zero diff would read identically while proving far
less. Here the manifest's numbers come from the DECISIONS; the semantic layer's
come from SQL over the flattened table.

This module imports nothing from the warehouse or the semantic layer, and an
import-graph assertion plus a `sys.modules` check in a fresh subprocess enforce
it (AC9.1.1, AC9.1.2).

NO JSON FLOAT. Counts are integers, money is minor units, and an exact value is
`repr()` of the quotient as a string. `repr()` of a float is the SHORTEST string
that round-trips to the same IEEE 754 double and is deterministic for a given
value, so it is simultaneously byte-stable (what TC-7 needs) and exactly
comparable (what the zero diff needs). A truncated decimal expansion would
satisfy neither.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1

# The manifest's top-level field names, in the order `_manifest_payload` writes
# them. `field_count` is `len()` of this tuple rather than a hand-written integer,
# and `_manifest_payload` asserts the payload's keys match it exactly.
#
# The literal was wrong when it was hand-written: it said 10 against 11 actual
# fields, having omitted `schema_version`. That is precisely the drift `AC3.1.1`
# wants `field_count` to make detectable - a verifier that compares fewer fields
# than exist and reports a zero diff - so encoding the count as a literal made
# the guard vulnerable to the exact bug it guards against.
MANIFEST_TOP_LEVEL_FIELDS: tuple[str, ...] = (
    "schema_version",
    "seed",
    "generated_at_logical_time",
    "field_count",
    "governed_denial_rate",
    "dollars_at_risk",
    "root_cause",
    "accountable_party",
    # The two identity fields (U8 SD2, functional-design Q2): what the root cause and
    # the accountable party ARE, so the verifier compares them with U4's traversal
    # by identity rather than by display text, which is not string-equal.
    "root_cause_relation",
    "accountable_party_identifier",
    # The manifest's own provenance (NFR-requirements Q2). Envelope, not a truth
    # claim about the answer.
    "manifest_identifier",
    "generator_parameters",
    "counts",
    "definitions",
)

_JSON_KWARGS: dict[str, Any] = {
    "ensure_ascii": True,
    "sort_keys": True,
    "separators": (",", ":"),
}


class ManifestError(Exception):
    """Base for every fatal manifest condition. Never caught broadly."""


class ManifestNotFound(ManifestError):
    """The manifest is absent. Fatal: VC-1's oracle has no source."""


class ManifestMalformed(ManifestError):
    """The manifest does not parse, or lacks a required field."""


class ManifestVersionMismatch(ManifestError):
    """The manifest's schema_version is not the version this reader understands."""


class ManifestIncomplete(ManifestError):
    """The manifest lacks an entry for a definition being verified.

    This is the failure a schema_version bump CANNOT catch. Adding a definition
    is an ADDITIVE change, so no version changes; a manifest left in a working
    tree across a pull then parses cleanly with fewer definitions, and VC-1's
    zero diff runs against a stale oracle and PASSES. A completeness check is
    the only thing that catches it (C4).
    """


class ManifestInconsistent(ManifestError):
    """A recorded value disagrees with its own numerator and denominator.

    The integers are the primary oracle; the value string is the secondary
    check. If they ever disagree the integers win and the run fails loudly.
    """


@dataclass(frozen=True, slots=True)
class DefinitionGroundTruth:
    definition_name: str
    version: str
    numerator: int
    denominator: int
    unrounded_value: str | None
    undefined_reason: str | None


@dataclass(frozen=True, slots=True)
class GroundTruthManifest:
    schema_version: int
    seed: int
    generated_at_logical_time: int
    field_count: int
    # None only when the governed population is empty, which `C4` requires to be
    # REPRESENTED rather than computed. The generator's degeneracy guard refuses
    # such a world, so no manifest this project emits carries a null here - but
    # the type admits it, because a type that could not would force `close()` to
    # either raise or invent a number.
    governed_denial_rate: str | None
    dollars_at_risk: int  # minor units
    root_cause: str
    accountable_party: str
    root_cause_relation: str
    accountable_party_identifier: str
    manifest_identifier: str
    generator_parameters: dict[str, Any]
    counts: dict[str, int]
    definitions: tuple[DefinitionGroundTruth, ...]


def exact_value(numerator: int, denominator: int) -> str | None:
    """`repr()` of the quotient, or None when the denominator is zero.

    `repr(n/0)` raises, so an empty population must be REPRESENTED rather than
    computed - which is why the null plus `undefined_reason` pair exists.
    """
    if denominator == 0:
        return None
    return repr(numerator / denominator)


class ManifestAccumulator:
    """Write-only. Opened before generation, closed once, never read from.

    There is deliberately no `get`, no `count`, no `world` attribute and no
    iteration. A caller cannot ask this object what it holds, which is what
    makes "the manifest was never computed from the world" checkable rather than
    merely intended.
    """

    def __init__(self, seed: int, definition_versions: dict[str, str]) -> None:
        self._seed = seed
        self._definition_versions = dict(definition_versions)
        self._numerators: dict[str, int] = dict.fromkeys(definition_versions, 0)
        self._denominators: dict[str, int] = dict.fromkeys(definition_versions, 0)
        self._dollars_at_risk = 0
        self._root_cause: str | None = None
        self._accountable_party: str | None = None
        self._root_cause_relation: str | None = None
        self._accountable_party_identifier: str | None = None
        self._counts: dict[str, int] = {}
        self._logical_time: int | None = None
        self._closed = False

    def _require_open(self) -> None:
        if self._closed:
            raise ManifestError("the accumulator is closed; no further facts accepted")

    def record_definition_membership(
        self, definition_name: str, *, in_numerator: bool, in_denominator: bool
    ) -> None:
        """Called as each eligibility decision is MADE, not afterwards."""
        self._require_open()
        if definition_name not in self._numerators:
            raise ManifestError(
                f"unknown definition {definition_name!r}; the accumulator was opened "
                f"for {sorted(self._numerators)}"
            )
        if in_denominator:
            self._denominators[definition_name] += 1
        if in_numerator:
            if not in_denominator:
                raise ManifestError(
                    f"{definition_name}: a line counted in the numerator must also be "
                    "in the denominator"
                )
            self._numerators[definition_name] += 1

    def record_dollars_at_risk(self, minor_units: int) -> None:
        self._require_open()
        self._dollars_at_risk += minor_units

    def record_root_cause(
        self,
        root_cause: str,
        accountable_party: str,
        *,
        root_cause_relation: str,
        accountable_party_identifier: str,
    ) -> None:
        """The display text AND the identity of the root cause and accountable party.

        The two identity arguments are keyword-only with no default (SD2), so a caller
        still using the two-argument form fails with TypeError rather than writing a
        manifest the verifier cannot compare by identity.
        """
        self._require_open()
        self._root_cause = root_cause
        self._accountable_party = accountable_party
        self._root_cause_relation = root_cause_relation
        self._accountable_party_identifier = accountable_party_identifier

    def record_count(self, name: str, value: int) -> None:
        self._require_open()
        self._counts[name] = value

    def record_logical_time(self, tick: int) -> None:
        self._require_open()
        self._logical_time = tick

    def close(
        self,
        *,
        governed_definition_name: str,
        generator_parameters: dict[str, Any],
    ) -> GroundTruthManifest:
        """Close and emit. No further facts are accepted afterwards."""
        self._require_open()
        if (
            self._root_cause is None
            or self._accountable_party is None
            or self._root_cause_relation is None
            or self._accountable_party_identifier is None
        ):
            raise ManifestError(
                "root cause and accountable party are required by FR1.4 and were "
                "never recorded"
            )
        if self._logical_time is None:
            raise ManifestError("generated_at_logical_time was never recorded")

        definitions = tuple(
            DefinitionGroundTruth(
                definition_name=name,
                version=self._definition_versions[name],
                numerator=self._numerators[name],
                denominator=self._denominators[name],
                unrounded_value=exact_value(
                    self._numerators[name], self._denominators[name]
                ),
                undefined_reason=(
                    "no eligible population" if self._denominators[name] == 0 else None
                ),
            )
            for name in sorted(self._numerators)
        )
        governed = next(
            (d for d in definitions if d.definition_name == governed_definition_name),
            None,
        )
        if governed is None:
            raise ManifestError(
                f"the governed definition {governed_definition_name!r} has no entry"
            )
        # DELIBERATELY NOT RAISED HERE when the governed population is empty.
        # `C4` requires an empty population to be REPRESENTED - null value plus an
        # explicit `undefined_reason` - and that is this method's job: serialize
        # faithfully whatever was pushed.
        #
        # Whether an empty population is ACCEPTABLE is a question about the shape
        # of the generated world, which belongs to the generator's degeneracy
        # guard. That guard sees the finished manifest and can name EVERY empty
        # denominator; this method can only see the governed one. Raising here
        # fired first and pre-empted the better message, so the check lives in one
        # correct place rather than two in the wrong order (`FR1.4` is enforced by
        # `SyntheticWorldGenerator._guard_against_degeneracy`).

        # The generator always records the claims count. A bare accumulator (U3's
        # check 13) may not, and its identifier then says so rather than inventing a
        # number.
        recorded_claims = self._counts.get("claims")
        claims = "unrecorded" if recorded_claims is None else str(recorded_claims)
        self._closed = True
        # field_count is the count of top-level manifest fields, which AC3.1.1
        # compares the verifier's compared-field count against. Derived, never
        # hand-written - see MANIFEST_TOP_LEVEL_FIELDS.
        manifest = GroundTruthManifest(
            schema_version=SCHEMA_VERSION,
            seed=self._seed,
            generated_at_logical_time=self._logical_time,
            field_count=len(MANIFEST_TOP_LEVEL_FIELDS),
            governed_denial_rate=governed.unrounded_value,
            dollars_at_risk=self._dollars_at_risk,
            root_cause=self._root_cause,
            accountable_party=self._accountable_party,
            root_cause_relation=self._root_cause_relation,
            accountable_party_identifier=self._accountable_party_identifier,
            # Deterministic from what this accumulator already holds, so TC-7's
            # byte-identical reruns still hold, and distinct per request (SD2).
            manifest_identifier=(
                f"ground-truth-manifest:seed-{self._seed}:claims-{claims}"
            ),
            generator_parameters=generator_parameters,
            counts=dict(sorted(self._counts.items())),
            definitions=definitions,
        )
        return manifest


def _manifest_payload(manifest: GroundTruthManifest) -> dict[str, Any]:
    """Explicit field-by-field construction. Never asdict()."""
    payload = _build_payload(manifest)
    if tuple(payload) != MANIFEST_TOP_LEVEL_FIELDS:
        raise ManifestError(
            f"the serialized payload's fields {tuple(payload)} do not match "
            f"MANIFEST_TOP_LEVEL_FIELDS {MANIFEST_TOP_LEVEL_FIELDS}. field_count is "
            "derived from that tuple, so a mismatch would make the manifest state a "
            "field count it does not have - the exact drift AC3.1.1 exists to catch."
        )
    return payload


def _build_payload(manifest: GroundTruthManifest) -> dict[str, Any]:
    return {
        "schema_version": manifest.schema_version,
        "seed": manifest.seed,
        "generated_at_logical_time": manifest.generated_at_logical_time,
        "field_count": manifest.field_count,
        "governed_denial_rate": manifest.governed_denial_rate,
        "dollars_at_risk": manifest.dollars_at_risk,
        "root_cause": manifest.root_cause,
        "accountable_party": manifest.accountable_party,
        "root_cause_relation": manifest.root_cause_relation,
        "accountable_party_identifier": manifest.accountable_party_identifier,
        "manifest_identifier": manifest.manifest_identifier,
        "generator_parameters": manifest.generator_parameters,
        "counts": manifest.counts,
        "definitions": [
            {
                "definition_name": d.definition_name,
                "version": d.version,
                "numerator": d.numerator,
                "denominator": d.denominator,
                "unrounded_value": d.unrounded_value,
                "undefined_reason": d.undefined_reason,
            }
            for d in manifest.definitions
        ],
    }


def serialize(manifest: GroundTruthManifest) -> str:
    """Byte-stable serialization with the settings C6 and C4 pin."""
    return json.dumps(_manifest_payload(manifest), **_JSON_KWARGS) + "\n"


def write(manifest: GroundTruthManifest, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(serialize(manifest))


def read(path: Path, *, expected_definitions: tuple[str, ...]) -> GroundTruthManifest:
    """Fail-closed, in a fixed order, with COMPLETENESS checked.

    `expected_definitions` is what makes the completeness check possible: a
    reader that did not know which definitions it was about to verify could not
    detect a missing one.
    """
    if not path.exists():
        raise ManifestNotFound(
            f"{path}: the ground-truth manifest is absent; it is the oracle for "
            "VC-1's zero diff and the run cannot proceed without it"
        )
    text = path.read_text(encoding="utf-8")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise ManifestMalformed(
            f"{path}: does not parse as JSON: {error.msg}"
        ) from error
    if not isinstance(payload, dict):
        raise ManifestMalformed(f"{path}: is not a JSON object")

    if "schema_version" not in payload:
        raise ManifestMalformed(f"{path}: lacks required field 'schema_version'")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise ManifestVersionMismatch(
            f"{path}: has schema_version {payload['schema_version']!r}; this reader "
            f"understands {SCHEMA_VERSION!r}"
        )

    required = (
        "seed",
        "generated_at_logical_time",
        "field_count",
        "governed_denial_rate",
        "dollars_at_risk",
        "root_cause",
        "accountable_party",
        "root_cause_relation",
        "accountable_party_identifier",
        "manifest_identifier",
        "generator_parameters",
        "counts",
        "definitions",
    )
    for name in required:
        if name not in payload:
            raise ManifestMalformed(f"{path}: lacks required field {name!r}")

    definitions: list[DefinitionGroundTruth] = []
    for entry in payload["definitions"]:
        for name in ("definition_name", "version", "numerator", "denominator"):
            if name not in entry:
                raise ManifestMalformed(
                    f"{path}: a definition entry lacks required field {name!r}"
                )
        definition = DefinitionGroundTruth(
            definition_name=entry["definition_name"],
            version=entry["version"],
            numerator=entry["numerator"],
            denominator=entry["denominator"],
            unrounded_value=entry.get("unrounded_value"),
            undefined_reason=entry.get("undefined_reason"),
        )
        expected_value = exact_value(definition.numerator, definition.denominator)
        if definition.unrounded_value != expected_value:
            raise ManifestInconsistent(
                f"{path}: {definition.definition_name} records unrounded_value "
                f"{definition.unrounded_value!r} but its integers give "
                f"{expected_value!r}; the integers are the primary oracle and they "
                "disagree with the recorded value"
            )
        if (definition.unrounded_value is None) != (
            definition.undefined_reason is not None
        ):
            raise ManifestInconsistent(
                f"{path}: {definition.definition_name} must set undefined_reason "
                "exactly when unrounded_value is null"
            )
        definitions.append(definition)

    present = {d.definition_name for d in definitions}
    missing = sorted(set(expected_definitions) - present)
    if missing:
        raise ManifestIncomplete(
            f"{path}: the manifest carries no entry for {missing}. A stale manifest "
            "parses cleanly and would let VC-1's zero diff run against the wrong "
            "oracle, so this is fatal rather than a warning."
        )

    return GroundTruthManifest(
        schema_version=payload["schema_version"],
        seed=payload["seed"],
        generated_at_logical_time=payload["generated_at_logical_time"],
        field_count=payload["field_count"],
        governed_denial_rate=payload["governed_denial_rate"],
        dollars_at_risk=payload["dollars_at_risk"],
        root_cause=payload["root_cause"],
        accountable_party=payload["accountable_party"],
        root_cause_relation=payload["root_cause_relation"],
        accountable_party_identifier=payload["accountable_party_identifier"],
        manifest_identifier=payload["manifest_identifier"],
        generator_parameters=payload["generator_parameters"],
        counts=payload["counts"],
        definitions=tuple(definitions),
    )
