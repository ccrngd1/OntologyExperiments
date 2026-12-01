# Code Summary — unit `semantic-layer`

Nine source files under `meaninggate/semantic_layer/` (2,093 lines) and eight under
`tests/semantic_layer/` (2,810 lines). **96 tests, all passing**, covering **every one of
checks 2–80** exactly once — derived and diffed against the range rather than read down the
list. Repository-wide: **293 tests pass**, `ruff check` and `ruff format --check` clean across
247 files, `mypy` clean across 31 source files.

Check 1, `../nfr-requirements/compiler-semantics-verification.py`, still **exits 0** with 18
passes.

**Three independent derivations agree on all six definitions**: the shipped compiler, the
verification script's own hand-built SQL, and `synthetic_data`'s Python oracle. That agreement
is not a shared-code artifact — the script builds its queries without reference to the
compiler, so the three-way match is the strongest correctness evidence this unit produces on
its own.

## What was built

| File | Lines | Role |
|---|---|---|
| `terms.py` | 178 | Seven-member `MetricName`, `ResultKind`, `Grain`, `PopulationSource`, `TimeAnchor`, `CodeSystem`, `WarehouseColumn`, `Comparison`, six `NewType` aliases |
| `value_sets.py` | 157 | Seven named value sets, each with its code system and stated intent |
| `definitions.py` | 344 | The seven definitions as frozen records; `Predicate` makes a bare code literal unrepresentable |
| `registry.py` | 207 | Resolution by name **and** version; five load-time refusals; the descriptor projection |
| `predicates.py` | 209 | The null-safe combinators and the grain-to-aggregation mapping |
| `compiler.py` | 346 | SQL for five definitions, SPARQL for one, parameter binding, unconditional `ORDER BY`, the six seams |
| `executor.py` | 356 | Engine invocation, the division in Python, provenance, record assembly, bounded progress |
| `result.py` | 147 | `MetricResultRecord` and its invariants |
| `__init__.py` | 149 | PEP 562 lazy surface, literal `__all__`, drift guard |

| Test module | Tests | Covers |
|---|---|---|
| `test_definitions.py` | 14 | checks 41–53, plus the redundancy fact |
| `test_compiler.py` | 24 | checks 10–26, 44, 45 |
| `test_correctness.py` | 8 | checks 2–9 |
| `test_record.py` | 18 | checks 31–40, 78, 79 |
| `test_boundaries.py` | 18 | checks 54–68, 80 |
| `test_determinism.py` | 14 | checks 27–30, 69–77 |

**31 test docstrings are labelled `NEGATIVE CONTROL`** and 7 `SELF-PROVING`, matching the
check list's design.

## Six defects found by RUNNING the code, not by reading it

Every one produced a plausible result or passed silently. None would have been caught by
review.

1. **`dollars_at_risk` returned a row count where an amount in minor units was required.** The
   compiler emitted `COUNT` for every definition, so the money metric returned **56** instead
   of 2,494,377 — a number in the right shape and the wrong units. It now emits a filtered
   `SUM` over `CHG_AMT`, with `COALESCE` so an empty population reaches the record as an
   undefined decided by the denominator rather than as a null the executor cannot distinguish
   from a failure. **No check would have caught this**: the plan records that no criterion
   states the money metric's expected figure, so nothing tested the value.

2. **Two declared attributes were missing, and the executor guessed instead.**
   `components.md` lists `policy_citation_reference` and `graph_path_reference` on
   `MetricDefinition`; both were omitted, so provenance resolution picked an arbitrary claim
   line. That failed on the first end-to-end run — the traversal only crosses from a line to a
   policy through a **governed** reason code, and only CARC 197 is governed. Provenance is now
   definition data. This is the project's recorded learning exactly: write the downstream
   contract against the prior stage's declaration rather than composing a shape in parallel.

3. **The unconditional `ORDER BY` broke the graph path.** The clause was appended once to the
   whole compiled text; for the two-statement SPARQL path it landed after that path's own
   `ORDER BY ?total` and failed to parse. The patch would have been to skip the graph path —
   which would have made the rule conditional again. Instead the shape changed:
   `CompiledMetricQuery` carries `statements: tuple[str, ...]` plus a `StatementShape`
   discriminator, and the clause is appended **per statement**. The string-with-a-separator
   design was the real defect; the parse error was how it surfaced.

4. **Check 3's mutation changed nothing — 4,657 either way.** It dropped definition 5's
   patient-responsibility clause on the assumption that the clause was load-bearing. Measured:
   all 1,018 PR lines carry reason code `2` and **none** carries a denial code, so the denial
   set already excludes them. The test failed in the right direction, which is what it was
   built to do. The mutation now narrows the numerator's reason-code set instead.

5. **My SQL-construction scan produced the exact false positive `AC9.2.2` warns about.** It
   flagged `ontology/gate.py` by matching "SELECT" and "FROM" in that module's **docstring** —
   prose, on precisely the module the constraint exists to protect. Check 64 caught it. The
   scan now excludes docstrings and requires the `SELECT` to begin a statement; verified it
   still flags `compiler.py`, `synthetic_data/warehouse.py` and the planted fixture while
   flagging zero ontology modules.

6. **The self-referential trap, for the third time in this project.** A test asserting no
   re-import appears in its own module searched that module's text for the string — and its own
   assertion line contains it. Replaced with an AST walk for a `reload` **call**; a string in an
   assertion is not a call. Same fix as the ontology unit's check 44. The pattern is now
   unmistakable: never assert about source text with a substring search over that same text.

## A redundant predicate kept deliberately, and made a checked fact

Definition 5's `numerator_none_of=(PATIENT_RESPONSIBILITY,)` is **provably redundant** against
this generated world — the denial reason-code set already excludes every PR line. It stays,
because it states the semantic rule the definition exists to embody: patient responsibility is
not a denial. The redundancy is a property of the **generator**, not of X12.

Keeping a predicate that provably does nothing is only defensible if the redundancy is
**checked**, so `test_patient_responsibility_lines_carry_no_denial_code` asserts it. If a PR
line ever carries a denial code, that test fails and says the clause has become load-bearing.
Without it the clause looks dead, someone removes it, and definition 5 silently starts counting
patient responsibility as a denial the moment the generator changes.

## The cost model, measured — and corrected by a factor of 32

The design originally held that materialising the graph for definition 1 was the slowest step
on this path. Measured at the production 20,000-claim world:

| Step | Time |
|---|---|
| Generate the world | 0.87 s |
| Materialise the graph (246,193 triples) | **2.44 s** |
| Load the warehouse (39,605 rows) | **79.02 s** |
| Python oracle, six definitions | 0.10 s |

The warehouse load is the whole cost, at ~2 ms per row and linear: 1.18 s at 300 claims,
7.98 s at 2,000. Chunked multi-row inserts reach 55 s — an improvement, not a fix.

Consequences baked into the code: `SMALL_WORLD_CLAIMS = 300` with the figures in its docstring,
one warehouse per test **module** rather than per test, and the production world built once in
`test_correctness.py` alone. The executor still accepts a pre-materialised graph, but that is
now about keeping the dependency explicit rather than about cost.

Four design artifacts carried the wrong claim and are corrected. `code-generation-questions.md`
is deliberately **not** corrected: it carries the approval fingerprint the human answered
against, and editing it would invalidate that record. The correction was reported to the human
directly.

## Where each property is made structural rather than remembered

- **A bare code literal is unrepresentable.** `Predicate` has no field for one, and a
  comparison needing a value set refuses construction without one.
- **An unsafe predicate is unrepresentable.** `Comparison` has no member for a bare inequality;
  the combinator emits the null-admitting form or nothing.
- **Five refusals fire at load time**, including one nobody required: a second graph-sourced
  definition, an asymmetric shared denominator, a dangling confusable neighbour, a line-grain
  definition touching a header-grain column, and a duplicate `(metric, version)` pair.
- **A number cannot be read out of an undefined record.** There is no accessor that returns
  one, and check 34 asserts none appears.
- **Two allowlists, two scans.** SQL construction is confined to `compiler.py`; cursor-execute
  and the driver import to `executor.py`. The compiler cannot execute what it builds; the
  executor cannot alter what it runs.

## Two findings from the code review, both fixed

- **Dead code in check 45.** A leftover fragment — `rejected = sum(...) if False else None`
  followed by `del rejected` — never executed and would have been wrong if it had. The check's
  actual assertions were sound; the fragment is removed.
- **`MetricResultRecord` did not verify its own arithmetic.** The reviewer constructed a record
  with correct integers and `unrounded_value=99.99` and it passed every invariant. The executor
  always computes the quotient correctly, so nothing in the current architecture produced such a
  record — but a `dataclasses.replace` mutating one of the three ratio fields would, silently,
  and the result is a figure that cannot be reconciled with its own provenance. The invariant is
  now enforced in `__post_init__`, with a negative control asserting both directions: a
  disagreeing value is refused and the exact quotient is accepted.

## A workflow trap worth recording

Recording the iteration-1 verdict was **refused**: `workspace source changed after
REVIEW_REQUESTED`. Nothing in `meaninggate/` or `tests/` had changed. The cause is that
`workspaceSourceState` walks the filesystem without honouring `.gitignore`, so
`.pytest_cache/v/cache/nodeids` — rewritten by the reviewer's own test run, which its brief
instructs — moved the fingerprint and blocked its own verdict.

It bit here and not on earlier units because this stage added 96 new tests, which changed the
collected node set; on earlier reviews the cached node ids happened to be unchanged. The
mitigation is to run the reviewer's verification with caches outside the workspace:
`pytest -p no:cacheprovider` and `mypy --cache-dir` pointed elsewhere.

Both exits are closed for this iteration. `--retry-pending` carries the same source check and
states it cannot rebaseline source changed while a review was pending, and the fingerprint
cannot be restored because the walk includes the tool caches and the suite has been run many
times since. The remaining exit is an attempt boundary — a gate rejection or a stage jump.

**It also happened to `packaging`**, on 2026-09-23, with the same cause and the same refused
retry; no second review was ever requested, so that unit has no recorded verdict either. And
because attempt boundaries reset the review window for the whole stage, the boundary now
standing at the `STAGE_JUMPED` of 2026-09-25T15:07:17Z leaves `ontology` as the only
code-generation receipt inside the current window: `foundations` (09-24 14:55) and
`synthetic-data` (09-24 17:21) sit behind it.

**Carried as explicit debt, to be settled at the stage gate rather than now.** Taking the
boundary at this point would push `ontology` out of the window too, and a later boundary would
force the same sweep again. The order is: finish the remaining units with their per-unit
reviews, take one boundary, re-request and record the `packaging` and `semantic-layer`
verdicts, then let the gate name the units whose receipts it still wants instead of
re-reviewing all nine speculatively.

The recorded project learning already covers the root cause — record the verdict before
applying any of its findings — and this stage did the reverse. That is what cost the cycle.

## Sources

- `./code-generation-plan.md` and `./unit-test-instructions.md` — the approved plan; steps 1–18.
- `../infrastructure-design/cicd-pipeline.md` — the 80 checks, 32 negative controls.
- `../nfr-design/security-design.md` (`D1`–`D8`), `logical-components.md` — the eight-module
  decomposition this build follows, with `result.py` added as a ninth for the record's
  invariants.
- `../nfr-requirements/security-requirements.md` (32 sub-requirements),
  `tech-stack-decisions.md`, and `compiler-semantics-verification.py` — check 1, exit 0, 18
  passes, re-run against the shipped compiler.
- `../functional-design/entities.md`, `rules.md` (34 rules), `functional-spec.md`,
  `traceability.json` (49 criteria).
- `<record>/inception/domain-design/components.md` — the three components and the two attributes
  defect 2 restored.
- `<record>/inception/contract-design/contract-summary.md` — `C3`, `C9`, `C11`, `C12`,
  `mandatory_ordering`.
- **Executed 2026-09-25 in this project's venv**: the full suite (292 passed), the three gates,
  check 1, the three-way agreement cross-check, and every figure in the cost table.

## Assumptions & Open Questions

- **`result.py` is a ninth module where `logical-components.md` specified eight.** The record's
  invariants needed a home that neither the executor (which assembles records) nor `terms.py`
  (which holds no logic) could own. Recorded as an addition rather than presented as planned.
- **`NFR5.3`'s generator invariant is now sampled at eleven seeds** (six in the script, five
  parametrised in `test_compiler.py`) with zero counterexamples. Still a property of the
  generator rather than of X12, and still the first thing to re-check if generator parameters
  move. Five of the six definitions depend on it.
- **`dollars_at_risk` has a computed figure but no criterion to check it against.** Defect 1
  shows what that costs: the value was wrong and nothing tested it. The figure now
  cross-checks against an independently summed total in the development probe, but that is not
  a shipped test. The verification unit owes the diff target.
- **Every definition cites the same authorization policy**, because the generated world governs
  exactly one reason code. A property of the world, not a claim that every denial-rate
  definition is authorization-governed. Recorded where the field is declared.
- **The seams are asserted absent from production by check 80**, and the control proves the scan
  fires. What is not checked is whether a seam could be reached through a chain of defaults —
  the flags are keyword-only on a frozen dataclass defaulting to `False`, and
  `test_the_faults_default_to_correct_behaviour` asserts every default is off.
- **Check 77 measures and reports rather than asserting a bound**, because this unit does not
  own the 60-second budget. The measured figure is printed for the runner unit.
