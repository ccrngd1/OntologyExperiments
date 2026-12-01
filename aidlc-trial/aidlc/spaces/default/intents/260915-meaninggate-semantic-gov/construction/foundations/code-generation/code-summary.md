# Code Summary — unit `foundations`

**Status: complete and green.** 63 tests pass (54 of them this unit's), `ruff check`, `ruff format
--check` and `mypy` all clean, no credentials used, no spend, no network.

```
pytest        63 passed
ruff check    All checks passed!
ruff format   11 files already formatted
mypy          Success: no issues found in 5 source files
```

The frozen reference implementation is **untouched**: its stdout digest is still
`096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, verified after this pass.

## What was built

| File | Lines | Holds |
|---|---|---|
| `meaninggate/foundations/run_record.py` | ~520 | six enums, three record types, `RunRecordStore`, the completed-run invariant checker |
| `meaninggate/foundations/model_client.py` | ~430 | four error classes, config, response, `ModelClient`, `invoke_and_record` |
| `meaninggate/foundations/output_vocabulary.py` | ~350 | `CheckState`, tokens, terminal resolution, the neutralisation chokepoint, four renderers |
| `meaninggate/foundations/__init__.py` | ~110 | public surface only |
| `tests/foundations/` (4 modules) | ~900 | 54 tests, 5 of them negative controls |
| `pyproject.toml` | modified | one scoped mypy override — see below |

Full paths and digests are in `source-manifest.json`.

## Decisions taken during generation

**1 — The retry ceiling is 3 attempts, backoff 0.5s → 4s.** Nothing upstream fixed it. The
`nfr-design` review (R-03) was right that the earlier deferral pointed at a "run-duration estimate"
that exists in no artifact, so a concrete bound is named in code (`MAX_ATTEMPTS`) rather than implied.

**2 — `ModelErrorClass` lives in `run_record.py`, not `model_client.py`.** The record format owns its
own vocabulary (`ADR-007`), and this keeps the dependency one-directional: `model_client` imports
`run_record`, never the reverse.

**3 — A scoped mypy override for `boto3`/`botocore`.** Those distributions ship no `py.typed` marker,
so mypy cannot analyse them. The override names only those two modules — it is **not** a global
`ignore_missing_imports`, and our own code stays fully checked. Adding `boto3-stubs` to the lock was
the alternative and was declined: the transport surface is one `client()` call behind a `Protocol`, so
stubs would check almost nothing while widening a dependency surface that `TC-2`/`TC-3` require pinned
and verified.

**4 — `invoke_and_record` was added beyond the approved plan.** See the next section; this is the one
material addition and it closed a real gap.

## A real gap the review caught, and what it changed

The `infrastructure-design` adversarial review (finding **R-03**, Major) observed that `BR1.5` — *"a
failed model call is recorded as an error outcome, never dropped and never silently retried away"* —
had **no check**. Investigating it showed the problem was worse than a missing test: `ModelClient.invoke`
raised on failure and never recorded anything, so **`BR1.5` had no implementation either**. The planned
test set would have gone green over a client that silently discarded every failed iteration.

That matters more than most defects in this project. Discarding failed iterations biases the
distribution in the demo's favour, which is precisely the dishonesty `VC-5` and `VC-7` exist to prevent.

Fixed by adding `ModelClient.invoke_and_record`, which implements `W2` step 7 as written: **both**
terminal branches reach the record, the error iteration carries its `error_class` and its observed
`retry_attempts`, and only then is the exception re-raised. Covered by
`test_a_failed_call_is_recorded_as_an_error_outcome`.

A failed call still needs an iteration identifier, so it records `error:<iteration_identifier>` —
prefixed so it can never be mistaken for a provider-issued one. This is the only place the unit mints
an identifier, permitted precisely because no answer is being attributed to a live call.

**Review finding R-01 (Major) was also applied.** Planned check 23 asserted the four `CheckState`
values were "constructible and distinct", which stays true under `PASS if result else FAIL` because
nothing removes values from an enum — the check tested the wrong property. Replaced with three tests
that drive the derivation: a verdictless measurement must yield `REPORTED`, a check that could not run
must yield `SKIPPED`. Those are the assertions a boolean implementation actually fails.

Both additions are **strictly additive** — more coverage, nothing weakened — which is why they were
made under the approved plan rather than triggering a re-approval.

## Test count

**54 tests in this unit** (63 across the repository). The plan called for 32 instructions; the
implementation has more because several instructions became multiple functions where combining them
would have weakened the assertion — the four read-failure shapes and the three neutralisation sources
are each separate functions on purpose, since one combined fixture passes even when most of what it
claims to cover goes undetected.

**Five negative controls**, not four. The fourth and fifth are
`test_distinct_provider_request_identifiers_are_accepted` (proves the duplicate gate is not refusing
every second append) and `test_assert_ascii_rejects_a_non_ascii_character` (proves the ASCII rule
itself bites). The `infrastructure-design` review's finding R-02 correctly noted that the planned
"check 21's second direction" was **not** a negative control — testing a second correct mode is a
positive test — so the claimed count of four was wrong at plan time. It is now genuinely five.

## Carried corrections to frozen artifacts

None applied; all recorded. These artifacts are review-frozen with recorded READY verdicts.

| Artifact | Correction | Source |
|---|---|---|
| `functional-design/rules.md` | `BR3.3` needs a control-character clause: ordinal < 128 does not block `ESC` (27) | `nfr-requirements` `NFR14.2`; awaiting the human-approved `functional-design` revision |
| `nfr-design/security-design.md` | T2's three defence-in-depth "layers" are sub-properties of one mechanism (`D3`); honest count is one | `nfr-design` review R-01 |
| `nfr-requirements/security-requirements.md` | T2 inherent severity is High, not Medium | `nfr-requirements` review R-03 |
| `infrastructure-design/cicd-pipeline.md` | negative-control count is 3, not 4 (now 5 as implemented) | `infrastructure-design` review R-02 |
| `codekb/.../technology-stack.md` | stale snapshot of commit `ace5e59`; Bolt 1 discharged its four gaps | `nfr-requirements` `D1` note |

## Requirement coverage

`traceability.json` in this directory maps every `NFRx.y` and every `BRx.y` this unit implements to the
code and test that carries it. Headline: all 22 `NFRx.y` are implemented; `NFR12.1` remains the one
**GAP** — `DC-1` (no real PHI/PII) holds on discipline alone, because all three mechanical enforcement
options were declined upstream. Nothing in this code detects a breach, and nothing here pretends to.

## Sources

- `code-generation-plan.md` and `unit-test-instructions.md` in this directory — the approved plan.
- `../functional-design/{entities,rules,functional-spec}.md` — implemented directly.
- `../nfr-design/security-design.md` — `D1`–`D6` map onto the code as noted in each module docstring.
- `../nfr-requirements/{security-requirements,tech-stack-decisions}.md` and
  `transport-verification.py`.
- `../infrastructure-design/cicd-pipeline.md` — the check list the tests realise.
- `../../../inception/contract-design/contract-summary.md` — `C6`, `C7`, `C8`.
- `aidlc/spaces/default/memory/team.md` — the affirmed code style, naming and testing posture.

## Assumptions & Open Questions

- **A1 — the 80% line-coverage floor conflict is UNRESOLVED and was escalated, not decided.** The
  resolved Testing Contract carries the floor from the `mvp` scope default; `team.md` affirms no
  numeric floor. Coverage was not measured as a gate for this unit and nothing here was shaped to hit
  a percentage. The human's call, carried from the plan's `A1`.
- **A2 — the real Bedrock request/response mapping is deliberately NOT implemented here.**
  `_build_bedrock_transport` constructs the client with the verified retry configuration and then
  raises `NotImplementedError` for the actual invoke, because the request and response shape belongs to
  the harnesses unit (U6). This unit ships the transport **boundary**, the retry policy, the error
  taxonomy and the credential discipline. Stated plainly so nobody mistakes the stub for an oversight —
  and note it is not a fallback: it raises rather than returning a substitute answer.
- **A3 — the histogram and table renderers were implemented to their constraints**, not to a
  specification, because `functional-spec.md` carries no workflow for them (R-01 of the
  `functional-design` review, pending the approved revision). If that revision changes their shape,
  `output_vocabulary.py` is revisited.
- **A4 — no integration test against a real consumer exists yet**, and cannot: `foundations` is the
  bottom of the dependency graph. `C6`, `C7` and `C8` are exercised for real when U6, U8 and U9 arrive.
- **A5 — one platform.** Linux, CPython 3.12.13, as recorded for every prior unit.
