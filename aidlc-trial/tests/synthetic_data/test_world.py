"""The generated world's required structure: cicd checks 18-26, plus the band.

Most of what this unit must get right is not "the code runs" but "the world has
the specific shape the demonstration depends on". Three properties in particular
are load-bearing and easy to break silently: exactly one cohort member absent
with a contract term that makes the absence a DEFECT, several tax identifiers
rolling up to one parent, and every one of the six denominators non-empty.
"""

from __future__ import annotations

import ast
import dataclasses

import pytest

from meaninggate.synthetic_data import eligibility, names
from meaninggate.synthetic_data.generator import (
    DegenerateWorldError,
    SyntheticWorldGenerator,
)
from meaninggate.synthetic_data.parameters import (
    LINE_OUTCOME_DENOMINATOR,
    LINE_OUTCOMES,
    REFERENCE_BAND_POINTS,
    REFERENCE_RATES,
    SPREAD_RATIO_BAND,
    GeneratorParameters,
)
from meaninggate.synthetic_data.records import (
    AdjustmentGroupCode,
    ClaimStatusCode,
    GenerationRequest,
)
from tests.synthetic_data._u4_support import parse, unit_module_paths

_SMALL = 1500


@pytest.fixture(scope="module")
def world_and_manifest():
    return SyntheticWorldGenerator().generate(
        GenerationRequest(seed=42, claim_count=_SMALL)
    )


@pytest.fixture(scope="module")
def default_manifest():
    """The DEFAULT world, used only by the band test, which needs the real size."""
    return SyntheticWorldGenerator().generate(GenerationRequest(seed=42))[1]


# --- presence and non-degeneracy -------------------------------------------


def test_every_entity_type_is_present_above_its_minimum(world_and_manifest) -> None:
    """Check 18, `AC5.1.1`. Every collection on the world is populated."""
    world, _ = world_and_manifest
    empty = [
        field.name
        for field in dataclasses.fields(world)
        if isinstance(getattr(world, field.name), tuple)
        and not getattr(world, field.name)
    ]
    assert not empty, f"these entity collections are empty: {empty}"


def test_all_six_denominators_are_non_empty(world_and_manifest) -> None:
    """Check 18, `AC5.1.1`. A SEPARATE function from the one above.

    "Every entity present" and "no denominator empty" are different failures.
    One combined assertion would let either hide behind the other, and
    `AC5.1.1` was rewritten specifically because "non-zero cardinality" is
    satisfied by one of each - which would leave all six denominators empty
    while the generator reported success.
    """
    _, manifest = world_and_manifest
    assert len(manifest.definitions) == 6
    empty = [d.definition_name for d in manifest.definitions if d.denominator == 0]
    assert not empty, f"these definitions have an empty denominator: {empty}"


def test_degenerate_parameters_fail_the_run() -> None:
    """Check 19. NEGATIVE CONTROL for the two tests above.

    A world where every line is a reversal leaves definitions 4, 5 and 6 with
    empty denominators - reversals are excluded from all three. The run must
    RAISE rather than emit a world whose six rates are meaningless.
    """
    all_reversals = dict.fromkeys(
        (
            "duplicate",
            "authorization_defect",
            "other_denial",
            "patient_responsibility",
            "clean_paid",
        ),
        0,
    )
    all_reversals["reversal"] = LINE_OUTCOME_DENOMINATOR
    parameters = GeneratorParameters(line_outcome_weights=all_reversals)

    with pytest.raises(DegenerateWorldError) as caught:
        SyntheticWorldGenerator(parameters).generate(
            GenerationRequest(seed=1, claim_count=300)
        )
    assert "line_grain_excluding_reversals_and_duplicates" in str(caught.value)


def test_line_outcome_weights_must_sum_to_the_denominator() -> None:
    """A parameter set whose weights do not sum is refused at construction.

    Without this, a short sum would be silently absorbed by the last bucket and
    the six rates would drift away from the solved values with nothing failing.
    """
    with pytest.raises(ValueError, match="must sum to exactly"):
        GeneratorParameters(
            line_outcome_weights={
                "duplicate": 1,
                "reversal": 1,
                "authorization_defect": 1,
                "other_denial": 1,
                "patient_responsibility": 1,
                "clean_paid": 1,
            }
        )


# --- the two deliberate structural facts -----------------------------------


def test_exactly_one_cohort_member_is_absent(world_and_manifest) -> None:
    """Check 20, `AC5.1.2`. Exactly one - not zero, and not two."""
    world, _ = world_and_manifest
    all_systems = {hs.health_system_identifier for hs in world.health_systems}
    for cohort in world.notification_cohorts:
        missing = all_systems - set(cohort.member_health_system_identifiers)
        assert len(missing) == 1, (
            f"cohort {cohort.notification_cohort_identifier} omits {sorted(missing)}; "
            "exactly one health system must be absent"
        )


def test_the_absent_members_contract_requires_notice(world_and_manifest) -> None:
    """Check 20, `AC5.1.2`. A SEPARATE function, and the reason matters.

    Without the notice requirement the omission is a PERMISSIBLE GAP rather than
    a defect, and the governed path's root-cause conclusion would be WRONG rather
    than merely unsupported. The absence alone proves nothing.
    """
    world, _ = world_and_manifest
    all_systems = {hs.health_system_identifier for hs in world.health_systems}
    cohort = world.notification_cohorts[0]
    (absent,) = all_systems - set(cohort.member_health_system_identifiers)

    terms = {term.health_system_identifier: term for term in world.contract_terms}
    assert absent in terms, f"the absent health system {absent} has no contract terms"
    assert terms[absent].notice_requirement is True, (
        f"{absent} is absent from the notification cohort but its contract does NOT "
        "require notice, so the omission is permissible and the governed root-cause "
        "conclusion would be wrong rather than unsupported"
    )


def test_no_authorization_request_exists_for_the_absent_member(
    world_and_manifest,
) -> None:
    """`BR1.5`. The absence the graph traversal actually concludes from."""
    world, _ = world_and_manifest
    all_systems = {hs.health_system_identifier for hs in world.health_systems}
    cohort = world.notification_cohorts[0]
    (absent,) = all_systems - set(cohort.member_health_system_identifiers)

    submitted = {
        request.health_system_identifier for request in world.authorization_requests
    }
    assert absent not in submitted
    # And the others DID submit, or the absence carries no information.
    assert submitted == all_systems - {absent}


def test_several_tax_identifiers_roll_up_to_one_parent(world_and_manifest) -> None:
    """Check 21, `AC5.1.3`. The many-to-one the flat warehouse cannot express."""
    world, _ = world_and_manifest
    counts: dict[str, int] = {}
    for provider in world.providers:
        counts[provider.parent_health_system_identifier] = (
            counts.get(provider.parent_health_system_identifier, 0) + 1
        )
    assert counts, "no providers have a parent health system"
    assert min(counts.values()) > 1, (
        f"at least one health system has a single provider: {counts}. The roll-up "
        "must be genuinely many-to-one or the graph adds nothing over the table."
    )


# --- synthetic-identity guarantees ------------------------------------------


def test_every_npi_fails_a_real_luhn_validation(world_and_manifest) -> None:
    """Check 22, `NFR12.3`. The NPI is the one identifier class checkable POSITIVELY.

    Every other identifier is "not real" only by assertion; an NPI has a
    universal format with a check digit, so a deliberately wrong one is provable.
    """
    world, _ = world_and_manifest
    valid = [
        provider.national_provider_identifier
        for provider in world.providers
        if names.is_valid_npi(provider.national_provider_identifier)
    ]
    assert not valid, (
        f"{len(valid)} generated NPIs pass real Luhn validation, e.g. {valid[:3]}. "
        "A structurally valid NPI could collide with a real provider's."
    )


def test_the_luhn_validator_accepts_a_known_valid_number() -> None:
    """Check 23. NEGATIVE CONTROL for the test above.

    Without this, that test passes against a validator that rejects everything -
    which would prove nothing at all about the generated NPIs. The valid number
    is CONSTRUCTED from the real algorithm rather than taken from a real
    provider, because putting a genuine NPI in this repository would be the very
    thing `NFR12.3` prevents.
    """
    body = "123456789"
    check = names.luhn_check_digit(body)
    assert names.is_valid_npi(f"{body}{check}")
    # And it rejects every other check digit, so it is discriminating.
    for wrong in range(10):
        if wrong == check:
            continue
        assert not names.is_valid_npi(f"{body}{wrong}")


def test_every_member_identifier_carries_the_synthetic_prefix(
    world_and_manifest,
) -> None:
    """Check 24, `NFR12.2`."""
    world, _ = world_and_manifest
    prefix = GeneratorParameters().synthetic_identifier_prefix
    offenders = [
        member.member_identifier
        for member in world.members
        if not member.member_identifier.startswith(prefix)
        or not member.subscriber_identifier.startswith(prefix)
    ]
    assert not offenders, f"identifiers without the {prefix!r} prefix: {offenders[:5]}"


def test_every_organisation_name_comes_from_the_curated_list(
    world_and_manifest,
) -> None:
    """Check 25, `NFR12.4`. The collision review is recorded in `names.py`."""
    world, _ = world_and_manifest
    generated = (
        {hs.health_system_name for hs in world.health_systems}
        | {provider.provider_name for provider in world.providers}
        | {plan.payor_name for plan in world.plans}
    )
    outside = sorted(generated - names.ALL_ORGANISATION_NAMES)
    assert not outside, (
        f"organisation names not from the curated, collision-reviewed list: {outside}"
    )


def test_no_generation_path_reads_a_file_or_opens_a_socket() -> None:
    """Check 26, `NFR12.1`. Every datum is generated, never loaded.

    `DC-1` makes the seeded generator the ONLY source of data in this
    repository. A file read on this path would be the mechanism by which real
    data could enter, so the absence is checked structurally rather than trusted.

    `warehouse.py` is excluded: writing the DuckDB file is its entire purpose and
    it is downstream of generation, not part of it.
    """
    forbidden_calls = {"open", "eval", "exec", "compile", "input"}
    forbidden_modules = {"socket", "urllib", "requests", "http", "ftplib", "telnetlib"}
    offenders: list[str] = []
    for path in unit_module_paths():
        if path.name == "warehouse.py":
            continue
        tree = parse(path)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in forbidden_calls
            ):
                offenders.append(f"{path.name}:{node.lineno} calls {node.func.id}()")
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in forbidden_modules:
                        offenders.append(
                            f"{path.name}:{node.lineno} imports {alias.name}"
                        )
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.split(".")[0] in forbidden_modules:
                    offenders.append(f"{path.name}:{node.lineno} imports {node.module}")
    assert not offenders, f"I/O on the generation path: {offenders}"


def test_a_front_end_rejection_is_never_also_denied(world_and_manifest) -> None:
    """`BR1.11`. The disjointness U4 formalises as an axiom.

    If the generator conflated the two, the axiom would be unfalsifiable - and
    the union in definition 1 would stop being a distinguishable confusion.
    """
    world, _ = world_and_manifest
    both = [
        claim.claim_identifier
        for claim in world.claims
        if claim.is_front_end_rejection and claim.header_denied
    ]
    assert not both, f"claims both rejected and denied: {both[:5]}"

    # A rejected claim is never adjudicated, so it has no service lines.
    rejected = {c.claim_identifier for c in world.claims if c.is_front_end_rejection}
    with_lines = sorted(
        {
            line.claim_identifier
            for line in world.claim_lines
            if line.claim_identifier in rejected
        }
    )
    assert not with_lines, f"rejected claims carrying service lines: {with_lines[:5]}"
    assert rejected, "no front-end rejections were generated at all"


def test_a_reversal_is_never_counted_as_a_denial(world_and_manifest) -> None:
    """The mutually exclusive outcome draw, asserted rather than inspected.

    A reversal carries status 22 and no CARC, so the eligibility module must
    classify it as neither a denial nor patient responsibility. If the generator
    and the eligibility module ever disagreed about what an outcome means, the
    six rates would drift with nothing failing.
    """
    world, _ = world_and_manifest
    reversals = [line for line in world.claim_lines if line.is_reversal]
    assert reversals, "no reversals were generated"
    for line in reversals:
        assert (
            line.clp02_claim_status_code is ClaimStatusCode.REVERSAL_OF_PREVIOUS_PAYMENT
        )
        assert line.carc is None
        membership = eligibility.evaluate(
            "first_pass_line_denial_rate",
            next(
                c for c in world.claims if c.claim_identifier == line.claim_identifier
            ),
            line,
        )
        assert not membership.in_denominator, (
            "a reversal must be excluded from the governed definition entirely"
        )


# --- the reference band (VC-3, AC7.1.9) -------------------------------------


def test_the_six_rates_reproduce_the_reference_shape(default_manifest) -> None:
    """`VC-3` and `AC7.1.9`: each rate within +/-1pp, descending, spread in band.

    THIS IS A SHAPE CHECK, NOT THE CORRECTNESS ORACLE. It compares the generated
    world's rates against the REFERENCE world's committed figures, and those two
    worlds are deliberately different (`ADR-017`), so the band's centre is not
    this world's own true value. `VC-1`'s exact diff against the manifest is what
    carries correctness. But a demoted oracle is not a waived one - the band must
    still hold, and each rate is asserted SEPARATELY rather than as one combined
    check so a single drifting definition is named.

    The default claim count is what makes this a real check rather than a coin
    flip; see the note on `GeneratorParameters.claim_count`.
    """
    by_name = {d.definition_name: d for d in default_manifest.definitions}
    rates: list[float] = []
    failures: list[str] = []
    for name, target in REFERENCE_RATES:
        definition = by_name[name]
        rate = definition.numerator / definition.denominator * 100
        rates.append(rate)
        if abs(rate - target) > REFERENCE_BAND_POINTS:
            failures.append(
                f"{name}: {rate:.2f}% vs reference {target}% "
                f"(delta {rate - target:+.2f}pp, band +/-{REFERENCE_BAND_POINTS})"
            )
    assert not failures, "rates outside the band:\n  " + "\n  ".join(failures)

    # Pairwise, so the two sequences differ in length by one BY DESIGN - `strict`
    # would reject exactly the comparison intended.
    descending = all(
        earlier > later for earlier, later in zip(rates, rates[1:], strict=False)
    )
    assert descending, (
        f"the six rates must step strictly down in the reference's order, got "
        f"{[round(r, 2) for r in rates]}"
    )

    spread = max(rates) / min(rates)
    low, high = SPREAD_RATIO_BAND
    assert low <= spread <= high, f"spread ratio {spread:.3f} outside [{low}, {high}]"


def test_definitions_five_and_six_share_their_denominator(default_manifest) -> None:
    """`AC7.1.13`. The sharing is explicit, not implied by the order of the code."""
    by_name = {d.definition_name: d for d in default_manifest.definitions}
    for group in eligibility.SHARED_DENOMINATOR_GROUPS:
        denominators = {by_name[name].denominator for name in group}
        assert len(denominators) == 1, (
            f"{group} are specified to share a denominator but have {denominators}"
        )


def test_no_generation_path_reads_a_wall_clock() -> None:
    """`BR2.5`, `TC-7`. The logical tick is derived from the seed, never from time.

    This is checked explicitly because `generator.py` DOES import `datetime` - it
    needs real date arithmetic so coverage spans are monotonic. Importing the
    module is fine; CALLING a clock is not, and the two are one character apart in
    review. A wall-clock read would make byte-identical reruns impossible while
    every other determinism test still passed within a single fast run.
    """
    forbidden = {
        ("datetime", "now"),
        ("datetime", "today"),
        ("datetime", "utcnow"),
        ("date", "today"),
        ("time", "time"),
        ("time", "monotonic"),
        ("time", "perf_counter"),
        ("time", "time_ns"),
    }
    offenders: list[str] = []
    for path in unit_module_paths():
        for node in ast.walk(parse(path)):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                if (func.value.id, func.attr) in forbidden:
                    offenders.append(
                        f"{path.name}:{node.lineno} calls {func.value.id}.{func.attr}()"
                    )
    assert not offenders, f"wall-clock reads on the generation path: {offenders}"


def test_the_logical_tick_is_a_function_of_the_seed(world_and_manifest) -> None:
    """`BR2.5`. Same seed, same tick; different seed, different tick.

    Both halves are needed: a tick that never changed would be "derived from the
    seed" only vacuously, and one that changed per run would not be derived from it
    at all.
    """
    _, manifest = world_and_manifest
    again = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=42, claim_count=_SMALL)
    )[1]
    assert manifest.generated_at_logical_time == again.generated_at_logical_time

    other = SyntheticWorldGenerator().generate(
        GenerationRequest(seed=43, claim_count=_SMALL)
    )[1]
    assert manifest.generated_at_logical_time != other.generated_at_logical_time
    assert isinstance(manifest.generated_at_logical_time, int)


def test_outcome_classification(world_and_manifest) -> None:
    """Each `LineOutcome` is classified by `eligibility.py` as the generator meant.

    THIS IS THE AGREEMENT THAT THE SOLVED WEIGHTS DEPEND ON. `parameters.py`
    solves the six rates assuming a duplicate counts as denied (CARC 18), a
    reversal counts as neither, and patient responsibility is in the population
    but not the numerator. Those are assumptions about what `eligibility.py` will
    decide. If the generator and the eligibility module ever disagreed about what
    an outcome MEANS, every rate would drift and the band would still pass or fail
    for reasons no test named - so the agreement is asserted per outcome rather
    than inferred from the aggregate rates.

    The reviewer found this test referenced by a comment in `generator.py` and
    absent from the suite (R-01). It is added rather than the comment weakened,
    because the property is real and nothing else checks it directly.
    """
    world, _ = world_and_manifest
    claims = {claim.claim_identifier: claim for claim in world.claims}

    def membership(definition: str, line):
        return eligibility.evaluate(definition, claims[line.claim_identifier], line)

    seen: set[str] = set()
    for line in world.claim_lines:
        governed = membership("first_pass_line_denial_rate", line)
        counted_everything = membership(
            "line_grain_with_patient_responsibility_duplicates_and_reversals", line
        )
        authorization = membership("authorization_defect_slice", line)

        if line.is_duplicate:
            seen.add("duplicate")
            # Denied (CARC 18 is in DENIAL_CARCS) so definition 3 counts it...
            assert line.carc == "18"
            assert counted_everything.in_numerator
            # ...and excluded entirely from the governed definition.
            assert not governed.in_denominator
        elif line.is_reversal:
            seen.add("reversal")
            # Neither numerator nor denominator, anywhere it is excluded.
            assert line.carc is None
            assert not counted_everything.in_numerator
            assert not governed.in_denominator
        elif line.adjustment_group_code is AdjustmentGroupCode.PATIENT_RESPONSIBILITY:
            seen.add("patient_responsibility")
            # In the governed POPULATION but NOT a denial - the single exclusion
            # that is most of the gap between definitions 4 and 5.
            assert governed.in_denominator
            assert not governed.in_numerator
            # Definition 3 miscounts it as a denial, which is the point of it.
            assert counted_everything.in_numerator
        elif line.carc == "197":
            seen.add("authorization_defect")
            assert governed.in_numerator
            assert authorization.in_numerator
        elif line.carc is not None:
            seen.add("other_denial")
            assert governed.in_numerator
            # An ordinary denial is NOT an authorization defect.
            assert not authorization.in_numerator
        else:
            seen.add("clean_paid")
            # A clean paid line is in the population and in no numerator at all.
            assert governed.in_denominator
            assert not governed.in_numerator
            assert not counted_everything.in_numerator
            assert not authorization.in_numerator

    # Every outcome must actually OCCUR, or the branches above are unexercised and
    # the test would pass while checking almost nothing.
    assert seen == set(LINE_OUTCOMES), (
        f"outcomes never generated: {set(LINE_OUTCOMES) - seen}"
    )
