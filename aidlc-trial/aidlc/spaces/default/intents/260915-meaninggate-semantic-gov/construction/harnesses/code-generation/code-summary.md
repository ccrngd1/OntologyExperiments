# Code Summary — unit `harnesses`

**Revised after code review iteration 1 (NOT-READY)**; see "Review iteration 1 fixes" below.

Seven source modules under `meaninggate/harnesses/` (2,567 lines), nine test files under
`tests/harnesses/` (4,156 lines), plus the three approved changes outside the unit. **62
default-path test functions implement checks 2–63**, one each. That mapping was checked
mechanically against `unit-test-instructions.md`: no check is missing and no name is duplicated.
Two further functions are the opt-in `live_model` observations `L1` and `L2`. Check 1,
`../nfr-requirements/confinement-verification.py`, still **exits 0 with 17/17**, both before the
unit was built and against the shipped wiring.

Repository-wide after the fixes: **367 passed, 2 deselected** (the two `live_model` observations) in 386 s,
including check 61's full child run under the socket guard. The baseline was 293. `ruff check`
and `ruff format --check` are clean on 80 files, and `mypy` is clean on 39 source files.

## What was built

| File | Lines | Role |
|---|---|---|
| `__init__.py` | 133 | PEP 562 lazy surface. Its literal `__all__` is drift-guarded in check 16, and importing the package loads no submodule |
| `question.py` | 43 | `CANONICAL_QUESTION`, reworded by human decision at code review 1 (F3): "What is our first-pass line denial rate for outpatient imaging, what is the allowed-dollar exposure, and what is the root cause?". It also holds the shared `Root cause:` answer-format line |
| `transport.py` | 275 | `BedrockConverseTransport` (Converse API): the one configuration on the wire, the exposed client built with `BOTOCORE_RETRY_CONFIG`, and `SD1`'s translation table raised `from None`. `build_model_client` is the one exported constructor |
| `ungoverned.py` | 618 | `UngovernedQueryHarness`: a three-setting probe at construction, `run_query` and `describe_schema`, one iteration per loop, and error-class branching |
| `presentation.py` | 121 | `present`: one rule per figure kind, half-even over the exact `Fraction`. `A1_ALLOWLIST = ("present",)` |
| `governed_terms.py` | 151 | `MetricListing`, `GovernedCohort`, `GovernedPolicyTopic`, and `bind_governed_terms(world)` |
| `governed.py` | 1,221 | `GovernedToolHarness`: four typed tools, `coerce_tool_arguments` as the single coercion site, harness-assigned markers renumbered by first appearance, assembly bound to the governed metric, `V1`'s five checks (with a structural root-cause check), the ceiling failure, the `GovernedRefusal` type, and the digest |

**Outside the unit.** In U2's `model_client.py`, every exception `invoke` raises now carries
`retry_attempts` on the original exception, with its type unchanged. That covers the retry-loop
path, the `MissingProviderRequestIdentifier` path, and also a transport-factory failure (count 0).
It is read with the new public `retry_attempts_of`. U2 also gains a new `answer_extraction.py`.
U1's `pyproject.toml` registers `live_model` and sets `addopts = "-ra -m 'not live_model'"`. U2's
suite was green (68 passed) before this unit depended on it.

## Tests

| Module | Tests | Checks |
|---|---|---|
| `test_confinement_probe.py` | 9 | 2–9 |
| `test_transport.py` | 8 | 10–17 |
| `test_measurement.py` | 11 | 18–28 |
| `test_ungoverned_surface.py` | 12 | 29–40 |
| `test_governed_surface.py` | 6 | 41–46 |
| `test_validation.py` | 9 | 47–55 |
| `test_determinism.py` | 9 | 56–63 (61 and 62 each start one child and deselect both) |
| `test_live.py` | 2 | `L1`, `L2`, `live_model` only; not run here |
| `tests/foundations/test_answer_extraction.py` | 8 | U2 extractor: one figure, none, and several |
| `tests/foundations/test_model_client.py` | +4 | U2: the attribute on both raise paths, with the type preserved |

**Line coverage for `meaninggate/harnesses/` is about 90.2%** (1,290 of 1,430 executable
lines). This is a report, not a gate. `coverage` is not a pinned dependency, so the figure comes
from a stdlib `sys.monitoring` script kept outside the workspace. It excludes checks 61 and 62,
whose work runs in child interpreters.

## Deviations from the plan, each with its reason

1. **Checks 8, 9, 16, 21 and 32 were red between steps 8 and 11.** Each needs `governed.py`,
   and each refuses to run vacuously while that file is missing. They went green once it existed.
   None was weakened to pass earlier.
2. **Check 35 has one named allowlist entry: `governed.py`'s `_FIGURE`.** `V1` must locate
   percent tokens in order to compare them as strings. It never converts them to numbers, and a
   guard in the same check asserts that no match in that module is ever converted to one.
3. **`traverse_graph` takes `(ExpectedRelation, GovernedCohort)`. `TraversalName` is not a tool
   parameter.** Every `TraversalName` traversal needs a minted start-node IRI, and the model
   cannot supply one without free text. The line-to-policy path still reaches every claim,
   through the metric record.
4. **`list_metrics(listing: MetricListing)` gained an enumerated parameter** (`all`, `ratio` or
   `money`). Without it, check 41's non-vacuity floor ("each tool has at least one resolved
   parameter") could not hold.
5. **A vocabulary binding can be absent.** Procedure groups are assigned from the seed, and seed
   42, the mockup's seed, holds no advanced-imaging policy. An unbound member is returned to the
   model as a tool result with its reason. It is never defaulted. `L1` uses seed 3.
6. **Resolved (F3, human decision).** The question no longer asks about Ohio or last
   quarter. No harness can express either qualifier, so the wording now asks only for what the data
   can compute. `question.py` records the change and the reason.
7. **Only citable results get a marker.** Those are metric records, absence findings and policy
   citations. `list_metrics` results, rejections and a "no absence" answer get none.
8. **WITHDRAWN (review B4).** It used to take a non-numeric claim's missing parts from "the first
   metric record retrieved". They now come from U5's governed metric,
   `first_pass_line_denial_rate` 4.2. If that record was not retrieved, the claim is not emitted and
   the run fails.
9. **WITHDRAWN (review B3).** The conditional root-cause check and the unenforced
   `claim_set min: 1` are gone. For the canonical question, three things now hold:
   - an answer with no claim, or with empty prose, fails `V1`;
   - a run that exhausts the turn ceiling raises `GovernedTurnCeilingExhausted` and is not recorded;
   - `BR5.5` applies unconditionally and is detected from the claim set, not from a label.

   A refusal remains possible only through `answer(question)` for a non-canonical question. It is
   returned as the distinct type `GovernedRefusal`. `C13` declares `answer` as returning
   `GovernedAnswer`; this unit now returns `GovernedAnswer | GovernedRefusal` from it, which is a
   declared widening of that contract.
10. **When `V1` fails, the run raises before the successful call is appended**, following
    `W2`'s order (validate, then append). The rejected prose is now kept on the exception as
    `GovernedAnswerRejected.prose` (review F7). The record is left incomplete, which U2's invariants
    already distinguish. On the governed side, a model failure of any class appends an error
    iteration and then raises `GovernedRunFailed`, per `S2`.
11. **Ungoverned details.** `run()` returns `UngovernedRunOutcome` (all iterations, plus one
    answer per `ANSWERED` iteration). An error iteration has `token_usage = None`. Where the record
    holds `null`, `UngovernedAnswer.authored_query_text` holds `""`, because `C16` types the field
    `str`. Extraction's "one figure" means one distinct value. The schema dump is placed in the
    first prompt, unprompted.
12. **`governed_terms` names are re-exported through `governed.py`**, so the runner never
    imports `governed_terms` directly.

## Review iteration 1 fixes, each with its proving mutation

Every mutant was applied to a copy of the source under `/tmp/cgfix/` and never to the workspace.
The runner is `/tmp/cgfix/mutate.py`, with its output in `/tmp/cgfix/mutants.txt` and
`mutants-b2-rerun.txt`. The reviewer's probes in `/tmp/cgrev/` were rerun before and after the
fixes; the results are in `/tmp/cgfix/before.txt` and `after.txt`.

| Finding | Fix | Proving mutation, killed by |
|---|---|---|
| B1 | Each of checks 4, 5 and 6 differs from the confined shape in exactly one setting, and the other two are asserted. Check 4 is read-only, locked, external access ON (it still reaches `glob('/*')`). Check 5 is read-write, locked, external off (it still accepts `CREATE TABLE`). Check 6 is read-only, external off, unlocked | `/tmp/cgrev/probe_mut.py`. A probe ignoring `access_mode` fails only check 5; one ignoring `enable_external_access` fails only check 4; one ignoring `lock_configuration` fails only check 6 |
| B2 | A new tokeniser (`_FIGURE` core plus `_figure_tokens`). Percentages, currency and dates are always figures; signs and letter-prefixed or doubled currency signs are part of the token; a bare number is excluded only as a marker or as part of an identifier | Check 48 plants one fixture per shape, nine in all, each asserted to fail check 1 with its exact token; an identifiers-only sentence must pass. Check 52 adds signed and prefixed copies of a presented figure. Mutants: leading-dot core removed and the identifier rule applied to percentages (killed by 48); sign widening, letter-prefix widening and doubled-`$` widening removed (killed by 52). `v1probe.py` now rejects every shape it reported |
| B3 | No claim or empty prose fails check 2. Check 4 is structural: a canonical answer needs a claim on a graph finding whose sentence also cites a policy citation. A ceiling run raises and is not recorded. `GovernedRefusal` exists only off the canonical question | Mutants: zero claims allowed (killed by 49); root cause conditional (51); ceiling recorded (56, where three ceiling runs must record nothing); refusal allowed on the canonical question (44, 49). `ceiling.py` now raises |
| B4 | `governed_metric_record` binds to `GOVERNED_METRIC`/`GOVERNED_METRIC_VERSION`. `render_markers` renumbers the harness's markers by first appearance | Check 54 compares rate-first and money-first orders and asserts identical provenance (4.2), prose, reference block and digest. Mutants: the first-retrieved-record rule and no renumbering are both killed by 54. `/tmp/cgfix/scope_probe_by_kind.py` shows 4.2 in both orders and identical digests. The reviewer's original `scope_probe.py` now prints `1.0` only because it looks up the root-cause claim by its tool-order marker, which renumbering reassigns |
| F1 | Check 13 enumerates `SD1`'s table from a literal in the test: 11 `ClientError` rows and 5 non-`ClientError` rows | `/tmp/cgfix/f1_mutation.py`: deleting `ServiceUnavailableException` fails check 13. `/tmp/cgrev/t13.py`, which deletes four codes, now fails too |
| F3 | The question is reworded (human decision) | Check 58 still asserts byte identity across both harnesses and that no column name appears |
| F7 | `GovernedAnswerRejected.prose` carries the refused prose | Asserted in check 48 |

F2 (seed 42) and F4 (`$0.0M`) are left for the human, as instructed. Seeds are unchanged.

## Findings the human should see

- **The money rule loses information on small worlds.** `$24,943.77` presents as `$0.0M`. The
  rule is pinned by `SD4` and was left unchanged.
- **Check 61's guard has a limit.** Grandchildren launched by *existing* tests with a replaced
  `PYTHONPATH` (for example U2's import test) do not inherit the socket guard. `cicd-pipeline.md`
  records the related `-I` and `-E` limit.
- **`L1` and `L2` have never run**, because no credentials were used. They are collected under
  `-m live_model`.
- **`governed.py` is 1,221 lines.** The plan placed assembly and `V1` in it.
- **Seed 42 now fails a canonical governed run, correctly** (F2). It binds no advanced-imaging
  policy, and a root-cause claim is now required.

## Sources

- `./code-generation-plan.md` and `./unit-test-instructions.md` (approved; not edited).
- `../infrastructure-design/cicd-pipeline.md`, `../nfr-design/security-design.md`,
  `../nfr-design/logical-components.md`, `../functional-design/` (entities, rules, spec).
- `<record>/inception/contract-design/contract-summary.md` (`C6`, `C7`, `C12`, `C13`, `C16`),
  `<record>/inception/refined-mockups/mockups.md` (§ 3 question, § 7 figures).
- Built source: `meaninggate/foundations/`, `synthetic_data/warehouse.py`,
  `ontology/traversal.py`, `semantic_layer/executor.py`, `registry.py` and `result.py`.

## Assumptions & Open Questions

- `C13`'s return type is widened to `GovernedAnswer | GovernedRefusal`. U7 must branch on it
  (deviation 9).
- F2 (U9's default seed) and F4 (money below $0.05M presents as `$0.0M`) await the human.
