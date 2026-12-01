# Code Summary — unit `synthetic-data`

The seeded synthetic payor world, its ground-truth manifest, the three violation
fixtures and the flattened warehouse with its two connections. Eleven source
modules, seven test modules, **62 tests in this unit and 127 repo-wide, all
passing**, with `ruff check`, `ruff format --check` and `mypy` clean.

## What was built

| Module | Lines | Holds |
|---|---|---|
| `records.py` | 312 | 13 record types, 5 enums, `GeneratedWorld`, `GenerationRequest` |
| `parameters.py` | 315 | `GeneratorParameters` as data, the solved ladder, the reference figures |
| `seeding.py` | 65 | `blake2b` sub-seed derivation — no `hash()` |
| `names.py` | 221 | curated invented vocabularies, real Luhn, deliberately invalid NPIs |
| `eligibility.py` | 251 | the six definitions as this unit's OWN inline logic (`D2`) |
| `manifest.py` | 424 | push-only accumulator, `GroundTruthManifest`, reader with completeness check |
| `generator.py` | 707 | `SyntheticWorldGenerator`, the two structural facts, the degeneracy guard |
| `violations.py` | 251 | `ViolationInjector`, `InjectedViolation`, three shapes + clean control |
| `warehouse.py` | 308 | 17-column DDL, parameterised load, both connections, whitelist dump |
| `column_register.py` | 206 | the 17 register rows with their X12 citations |
| `__init__.py` | 145 | lazy public surface (see the finding below) |

Tests: `_u4_support.py` (196) plus `test_determinism.py` (5 tests),
`test_manifest.py` (11), `test_world.py` (17), `test_violations.py` (7),
`test_warehouse.py` (9), `test_confinement.py` (13).

**All 51 instructed tests exist by name**, verified by collecting the suite and
comparing against the instruction list rather than by inspection. 11 additional
tests were added; each is named in the traceability file with the reason.

## Checks implemented

**41 of the 43** checks in `../infrastructure-design/cicd-pipeline.md`.

- **Check 1** is a shell script (dependency install), not a pytest check.
- **Check 10** — the `VC-1` negative control — **is NOT implemented**, because it
  requires changing a U5 metric definition and observing the diff go non-zero, and
  U5 does not exist. It remains a recorded obligation on Bolt 6, carried in
  `../infrastructure-design/traceability.json`. Listing it as done here would be
  precisely the "guard present but inert" failure this project keeps catching.

All **7 negative controls** are present and each one failed first against a
deliberately wrong implementation before being accepted.

## Six defects found by RUNNING the code, not by reading it

Every one of these was invisible to inspection and to the gates. They are listed
because the pattern matters more than the individual fixes: each was caught by a
check that existed to catch exactly it.

**1. The probability ladder did not reproduce the reference shape.** The
hand-written round numbers (17% header denial, 7% rejection, four independent line
draws) produced six rates of 23.6 / 18.8 / 18.5 / 18.3 / 10.5 / 2.5 — a **spread
of 9.4×** against the required [2.87, 4.05], three definitions collapsed into a
half-point cluster, and the descending order wrong. `ADR-017` says the generated
world *differs* from the reference; it never licensed the band to *fail*. The
ladder is now the closed-form solution of the six target figures, and the world
lands every rate **within 0.13pp** with a spread of 3.32.

**2. The four independent line draws were not just mis-tuned, they were wrong.**
They let one line be a reversal *and* a duplicate *and* denied at once, which X12
adjudication does not produce, and the interacting marginals made the six rates
impossible to aim at any target. Replaced by one mutually exclusive categorical
draw over integer weights summing to 100,000, asserted at construction.

**3. The band was under-powered at the reference's own population size.** At
4,000 claims, ±1pp is only ~1.5σ for the header definitions, and **12 of 40 seeds
failed the band through sampling noise alone** with the ladder perfectly centred.
Seed 42 passed with 0.10pp of margin — luck, not design, and asserting a band on a
seed known to pass is the rigged-check failure this project's own testing rule
warns against. The default is now 20,000 claims: **0 of 60 seeds fail**, worst
deviation 0.71pp. This matches recorded intent rather than departing from it — the
practices evidence describes the generated world as "a much richer world than the
reference's 4,000-claim quarter", and `BR1.4` fixes only a minimum.

**4. `_date` was not monotonic.** It computed month and day by modular arithmetic
and wrapped at offset 336, so a coverage span starting at offset 59 terminated at
`2025-01-24` — **before its own effective date of `2025-03-04`**. Coverage spans
run `start .. start + 300` with `start` in [0, 60), so about **a fifth of all spans
were impossible**. Replaced with real `datetime.date` arithmetic from a fixed
epoch, which reads no clock and so costs `TC-7` nothing.

**5. The "clean" fixture was not clean.** Service dates were drawn independently
of the member's coverage span, so thousands of claims in the negative-control
world already carried **violation shape 3**. U6's gate acceptance test would have
been asserting that the gate accepts data containing the very defect it must
reject — the gate would have had to be *broken* for the suite to pass. Caught by
the clean control (check 43), which is the single most valuable test in this unit.
Service dates are now drawn inside the member's span with a margin at both ends.

**6. `field_count` was a hand-written `10` against 11 actual fields**, having
omitted `schema_version`. `AC3.1.1` exists to make exactly this drift detectable,
so encoding the count as a literal made the guard vulnerable to the bug it guards
against. It is now `len(MANIFEST_TOP_LEVEL_FIELDS)`, and serialization asserts the
payload's keys match that tuple.

## A design finding: the public surface defeated the independence property

`AC9.1.1`, `AC9.1.2` and `D2` require that producing the ground-truth manifest
reaches neither the warehouse nor the semantic layer — that is what makes `VC-1`'s
zero diff a comparison of two independent routes rather than code against itself.

An eager `__init__.py` re-exporting the public surface **makes that property
unachievable**. Importing any submodule executes the package's `__init__.py`
first, so `generator.py`'s `from meaninggate.synthetic_data import eligibility`
pulled `warehouse` into the manifest's import closure. Checks 8 and 9 failed on it
immediately.

Resolved with PEP 562 module `__getattr__`: the names remain on the package, the
submodule loads on first attribute access, and the independence holds. This is a
correctness requirement here, not an optimisation.

The static import walker was also taught to skip `if TYPE_CHECKING:` bodies, since
a type-only import never executes. That is a semantic distinction rather than a
relaxation, and it is safe because check 8 inspects `sys.modules` in a fresh
interpreter after producing a real manifest — the stronger check, which no dynamic
import can hide from.

## Deliberate divergence from a frozen contract

`world_with()` returns **`(GeneratedWorld, InjectedViolation)`**, not `C5`'s bare
`GeneratedWorld`. `BR3.3` makes `InjectedViolation` the non-circular oracle and
`GeneratedWorld` carries no violation record (`C17`), so a caller holding only the
world cannot reach the oracle — the `functional-design` review's finding R-01
(Major). The human approved amending `C5` to match the code on 2026-09-24.
`contract-summary.md` still needs that amendment; until it lands, this unit's code
and the contract disagree and the code-generation plan is the record of which one
is right.

## Confinement, verified in both directions

The ungoverned connection is `read_only=True` **and** carries `D4`'s five settings
in order with `lock_configuration` last. Both mechanisms are necessary and
measurably distinct, which is now itself asserted:

| Statement | Refused by | Exception |
|---|---|---|
| `COPY TO`, `read_csv`, `glob`, `INSTALL` | the five settings | `PermissionException` |
| `DROP`, `DELETE`, `UPDATE`, post-lock `SET` | `read_only=True` | `InvalidInputException` |

Every confinement assertion **names its exception type**. A bare
`pytest.raises(Exception)` would pass on a typo in the table name — the statement
would fail, the test would go green, and the confinement would be entirely
untested. `test_the_two_refusal_mechanisms_are_distinguishable` asserts the two
types are unrelated, which is what makes the other assertions evidence about
*which* mechanism did the work rather than merely that something failed.

A temporary view still works (check 39): confinement must not be bought by
breaking the demo, because `VC-7` needs the ungoverned agent able to work.

## Determinism

Byte-identical reruns confirmed at the world and the manifest, and confirmed
across a **fresh interpreter** after 1,000 draws from the global `random` stream —
the in-process-only version of that check would pass against a generator that
drew from the global stream, because a fresh process has a fresh stream. No
`hash()` anywhere on the generation path, asserted by AST scan; importing every
module of the unit mutates no global random state, asserted in a subprocess.

**The frozen reference spike is untouched.** `six-denial-rates.py` still produces
stdout digest `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`.

`ruff` now excludes `aidlc/**` — the workflow record tree is not application
source, it holds frozen stage deliverables, and reformatting one is not the
linter's job. Keyed to the directory, per the practice learned on 2026-09-17.

## Sources

- `../functional-design/entities.md`, `../functional-design/rules.md`
- `../nfr-requirements/`, `../nfr-design/security-design.md`
- `../infrastructure-design/cicd-pipeline.md` (the 43 checks)
- `code-generation-plan.md`, `unit-test-instructions.md`
- `aidlc/spaces/default/memory/team.md`, `project.md`

## Assumptions & Open Questions

**A1 — check 10 is deferred, not done.** The `VC-1` negative control needs U5.
Recorded as a Bolt 6 obligation.

**A2 — `contract-summary.md` still carries the un-amended `C5`.** The human
approved the amendment; applying it needs a change request against a frozen
artifact.

**A3 — the collision review for the invented-name list is a human judgement**,
recorded in `names.py` with its grounds and dated 2026-09-24, in the same form as
`AC6.1.3`'s register sign-off. It is not a registry lookup, because no registry is
available to this project — the same honest limit `AC9.6.1` acknowledges for
member identifiers.

**A4 — the reference band is asserted at the default seed.** It holds at all 60
seeds measured, but the suite asserts the default world, which is what the
acceptance criterion describes. The cross-seed stability figures are recorded in
`parameters.py` rather than run on every invocation, because 60 generations is ~50
seconds and the everyday suite should stay fast.
