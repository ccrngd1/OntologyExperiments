# Code Summary — unit `ontology`

Seven source files under `meaninggate/ontology/` (six modules plus `shapes.ttl`) and eight
under `tests/ontology/` (six test modules, `_support.py`, `__init__.py`). **65 tests,
all passing**, of which **11 are declared negative controls**. Repository-wide: **197
tests pass**, `ruff check` and `ruff format --check` are clean across 230 files, and
`mypy` reports no issues in 22 source files.

The standalone check 1 — `nfr-requirements/shacl-formulation-verification.py` — was
re-run against the final `shapes.ttl` and still **exits 0** with all seven properties
holding. Its P4 timings are the measured basis for `NFR9.2`: the four-shape gate costs
~9.0 s per run at 1,200 claims.

## What was built

| File | Lines | Role |
|---|---|---|
| `terms.py` | 123 | Four `NewType` aliases (`C9` as amended), five enums. `ViolationShapeName` has **three** members; `DISJOINTNESS_SHAPE_NAME` is deliberately outside it (`BR2.11`). |
| `model.py` | 355 | `MG` namespace, `mint_iri`/`slug`/`node`, 9 formal classes, ~22 property IRIs, the 10-code `REASON_CODE_TAXONOMY` carrying `semantic_role` as data, `load_model`, `model_part_errors`, `terminology_slug_errors`. 92 triples. |
| `materialise.py` | 239 | `materialise(world) -> Graph`. The single entry point (`BR1.2`), no module state. 19,206 triples at 400 claims. |
| `shapes.ttl` | 118 | Four **named** `NodeShape`s. Three are node-level core constraints; one uses `sh:sparql`. 46 triples. |
| `gate.py` | 217 | `SemanticValidationGate` with the three-outcome union, `SHAPES_FAILURE_TYPES` (three libraries), the load-time SELECT pre-parse, and **exactly one `try`** on the validation path. |
| `traversal.py` | 311 | `GraphPath`/`AbsenceFinding`/`PolicyCitation`, four enumerated traversals, absence inference, policy citation. Four compiled SPARQL queries, every one with an explicit `ORDER BY`. |
| `__init__.py` | 141 | PEP 562 lazy surface, 27 exports, **literal** `__all__` with a drift guard. |

| Test module | Tests | Covers |
|---|---|---|
| `test_determinism.py` | 6 | checks 2–7 |
| `test_boundaries.py` | 6 | checks 8–11, plus the lazy-surface and `__all__` guards |
| `test_model.py` | 7 | checks 12–13, plus minting, serialization and slug distinctness |
| `test_gate.py` | 25 | checks 14–33 and 44, plus `BR2.7` and `NFR15.1` |
| `test_traversal.py` | 14 | checks 34–42, plus `BR3.9` and `NFR2.1` |
| `test_confidentiality.py` | 7 | checks 43, 45–48 |

## Checks implemented

`cicd-pipeline` numbers 48 checks. Check 1 is the standalone script, not a pytest; checks
2–48 are the 47 pytest checks, realised as **60 test functions** (parametrisation over the
three violation shapes, and several checks split so each failure is attributable). The
remaining **5 tests are beyond the plan** and are described in the next section: the
`ORDER BY` sweep and its control, the `sh:sparql`/inference assertion, and the progress
test with its silent-by-default control.

## Deriving the traceability found three requirements with no check at all

Writing this stage's `traceability.json` by **deriving it from the rule and NFR registers**
rather than from the check list — the same method that found 14 unchecked NFRs during
`nfr-requirements` — surfaced three requirements that the 48-check list did not cover.
Each was satisfied by the code and asserted only by a comment:

1. **`BR2.7` — exactly one shape uses `sh:sparql`, and inference is off.** `grep -c
   sh:sparql shapes.ttl` returns 4, which looks like a violation and is not: three of the
   four matches are a comment and the `sh:select` body. The claim held, but its failure
   mode is silent — three more `sh:sparql` shapes would validate correctly and simply make
   the gate slow enough that `NFR9.2`'s bounded world stops being sufficient. Now asserted
   by querying `sh:sparql` subjects and by checking the `pyshacl` call pins
   `inference="none"`.

2. **`NFR2.1` — every compiled query carries an explicit `ORDER BY`.** Four compiled
   queries, each with an `ORDER BY`, and nothing asserting the pairing. Counting `SELECT`s
   against `ORDER BY`s would not do: two `ORDER BY` clauses in one query and none in
   another gives the same totals. Now an AST sweep over each query individually, with a
   negative control. *(An initial `grep -c` read five `SELECT`s; the fifth was
   `traversal.py`'s own docstring. The reviewer caught the same off-by-one in the test's
   non-vacuity floor, which is now keyed to the query registry's length rather than to a
   literal that prose could satisfy.)*

3. **`NFR15.1` — a slow gate reports progress.** `_progress` existed, was never called by a
   test, and has an `ImportError` fallback that degrades to silence — so a broken renderer
   would have produced no output and no failure. Now asserted in both directions: progress
   appears when `report_progress=True`, and **nothing** is printed by default.

That third one is the pattern this project keeps hitting: a guard that is present, correct,
and proves nothing because no test runs it.

## The traceability sensor: 76 findings, now 0 — and what that says about three sibling units

Running the sensor rather than trusting the artifact found **76 findings** on the first
draft, and reduced them to **0**. Two were substantive and one was a schema discovery.

1. **25 upstream IDs were absent.** The sensor resolves the expected upstream set from the
   authored design artifacts, and my `upstream_ids` carried only the 29 rules and 24 NFRs —
   omitting the unit's own **23 acceptance criteria** plus the two `synthetic-data` rules it
   depends on (`BR1.11`, `BR4.7`). All 25 now have real coverage rows: **18 `OK`, 6
   `Deferred`, 1 `N/A`**, bringing the file to 78 rows (69 `OK`, 7 `Deferred`, 2 `N/A`). The
   `Deferred` set is where the honesty sits — `AC7.3.7` and `AC8.2.1`–`AC8.2.3` belong to
   `U6`/`U9`, and `AC9.4.1`/`AC9.4.2` are the **owed** gate register, carried into and out of
   this stage unchanged rather than quietly marked done.

2. **`target` must be exactly one bare workspace-relative file path.** Established by
   probing the sensor with six candidate formats: a path plus prose fails, two
   comma-separated paths fail, a pytest node id fails, a backticked path fails, a rule id
   fails. Only a lone existing path passes, and only for `OK` rows — `Deferred` and `N/A`
   targets are not path-checked, which is correct, since for those there is no file to name.
   Extra fields are tolerated, so each row now carries **`target`** (the source file whose
   behaviour the rule governs), **`evidence`** (the test module holding its assertions) and
   **`notes`** (the full rationale). Nothing was lost to satisfy the tool.

3. **The three sibling units fail this same sensor**, and two of them fail it worse:
   `foundations` has 48 invalid targets, 32 missing upstream IDs, 2 invalid statuses and 1
   `GAP`; `synthetic-data` has 47, 53, 3 and 1; `packaging` has 21, 18 and 4. The invalid
   statuses are the notable ones — `PARTIAL` and `Partial` are not in the sensor's closed
   set of `OK`/`GAP`/`ORPHAN`/`Deferred`/`N/A`, so those rows were **not validated at all**
   rather than validated and passed. The sensor is `advisory`, so none of it blocked a gate.
   **Not fixed here**: those are frozen artifacts belonging to completed stages, and
   rewriting them is a redo jump for each. Recorded so the omission is a known debt with a
   named remedy rather than an undiscovered one.

## Defects found by RUNNING the code, not by reading it

1. **`rdflib` accepts an invalid IRI in memory and fails to serialize it.** An identifier
   containing a space produced an IRI that sat in the graph happily and then broke at
   whatever later step first wrote the graph out — far from its cause. `mint_iri` now
   **raises** on any unsafe segment, and `slug()` was added for human-readable terms that
   legitimately contain spaces. `test_the_model_graph_serializes` is the check that would
   have caught it had the warning been missed.

2. **An inverted `sh:not` flags clean data.** Established at `nfr-requirements` and
   re-confirmed by the shipped script: an inner shape stating the HEALTHY condition makes
   the gate flag every in-span claim — 2,000 of 2,000 in a clean world. All three rejection
   tests still pass. **Only the clean control catches it** (`BR2.12`, `NFR16.2`), which is
   why check 20 is the most valuable test in the unit.

3. **Two named exception types were not exhaustive.** Testing the unit's own stated
   assumption found `pyparsing.ParseException` propagating uncaught from an invalid
   `sh:select` body — breaking the three-outcome contract at exactly the "gate could not
   run" case `FR5.6` requires to be a `ValidationError`. Fixed by naming a third type and
   pre-parsing SELECT bodies at load time, which also lets `error_cause` **name the
   offending shape**. A reviewer then found a **fourth** mode (an undeclared prefix
   surfacing as bare `Exception`) that cannot be named without the broad `except` `BR2.3`
   forbids — see "Assumptions & Open Questions".

4. **`owlrl` does not flag the disjointness violation.** The OWL RL closure expands the
   graph and produces no `owl:Nothing`, so `BR2.10`'s disjointness must be enforced by a
   named SHACL shape. `test_owlrl_does_not_detect_the_disjointness_violation` asserts the
   negative result, so a later "simplification" that deleted the shape and enabled
   `inference='owlrl'` would FAIL rather than silently pass.

5. **A computed `__all__` produced 27 `F401`s.** `ruff` cannot statically resolve
   `sorted(_EXPORTS)`, so every `TYPE_CHECKING` import read as unused. `__all__` is now a
   literal, and `test_every_public_name_resolves_and_matches_the_export_map` is the drift
   guard that pays for the duplication.

6. **A self-referential substring check.** Check 44's first form searched this module's own
   source text for a forbidden string — and its own assertion line contained that string.
   Replaced with an AST walk over the module's `clean_world`/`world_with` calls. This is the
   second time the project has hit that trap on a source-text scan.

7. **The f-string AST trap, hit while writing check `NFR2.1`.** A naive `ast.Constant` sweep
   reported **all four** templated queries as missing their `ORDER BY`, because an f-string's
   literal text is split at every `{...}` placeholder and `ast.walk` yields the fragments as
   Constants in their own right. The check now reassembles each `JoinedStr` and excludes its
   fragments. The negative control is what makes the reassembly trustworthy: a sweep that
   reassembles wrongly, or matches nothing, passes while checking nothing.

## A measurement that contradicted its own analogy

The project rule mandating an explicit `ORDER BY` was written from a measurement on this
project's **SQL** engine: `GROUP BY` without `ORDER BY` produced 21 distinct row orderings
in 30 runs. The analogous measurement on **rdflib's SPARQL** engine found the order
**STABLE** — 1 ordering in 30 runs. The rule is kept, on different grounds: SPARQL leaves
ordering unspecified without `ORDER BY`, so stability today is an implementation detail and
not a guarantee. `test_edge_sequences_are_identical_across_runs_and_a_fresh_interpreter`
says so explicitly, so nobody later cites it as evidence of observed instability.

## Determinism

Materialising one world twice yields identical triple sets; a different seed yields a
different graph (the control without which the first test passes against a materialiser
that ignores its input). Minted IRIs are identical across a **fresh interpreter**, not
merely within one process — this project's own correction, since comparing an expression
against itself in one process is a tautology. No clock, `uuid4` or builtin `hash()` on any
path, asserted by an AST scan with a planted-call control. Importing every module mutates
no global random state.

## Confidentiality: what is checked and what rests on discipline

`DC-1` holds on **discipline** — all three mechanical enforcement options were declined
upstream, and no check detects real PHI entered by hand. What the tests close is the
narrower, checkable property: the **routes** by which external data could enter or leave.
`materialise()` is the single entry point, takes a `GeneratedWorld` and no path, and
performs no file I/O; no graph-store client, SDK, credential path or network stack is
importable or pinned; no module opens a file for writing; quoted policy text is a substring
of a generated document body. Two of these are **heuristics and say so** in their
docstrings: an AST scan catches a literal argument, not a variable one. What closes the
residual gap is structural rather than heuristic, exactly as `cicd-pipeline` A6 records —
the shapes file is the only thing parsed, it comes from `importlib.resources`, and the
network-import bar means a URL could not be fetched even if one were constructed.

## Sources

- `<record>/construction/ontology/code-generation/code-generation-plan.md` — the approved
  plan; steps 1–13.
- `<record>/construction/ontology/code-generation/unit-test-instructions.md` — the test
  module breakdown and per-check assignments.
- `<record>/construction/ontology/functional-design/rules.md` — `BR1.1`–`BR1.7`,
  `BR2.1`–`BR2.12`, `BR3.1`–`BR3.10` (29 rules).
- `<record>/construction/ontology/nfr-requirements/security-requirements.md` — the 24 NFR
  sub-requirements; `NFR16` (gate integrity) is this unit's own group.
- `<record>/construction/ontology/nfr-requirements/shacl-formulation-verification.py` —
  check 1; re-run against the final shapes, exit 0.
- `<record>/construction/ontology/nfr-design/security-design.md`,
  `logical-components.md` — `D1`–`D7`, the seven-module decomposition and the import graph.
- `<record>/construction/ontology/infrastructure-design/cicd-pipeline.md` — the 48 checks,
  9 negative controls, 14 paired, 3 self-proving; A6 on the heuristic scans.
- `<record>/inception/contract-design/contract-summary.md` — `C9` as amended (`NodeIri`,
  `CohortIdentifier`, `PolicyIdentifier`, `SectionIdentifier` as `NewType`), `C10`.
- Executed in this project's venv: `pytest` (197 passed), `ruff check`, `ruff format
  --check`, `mypy`, and the check-1 script.

## Assumptions & Open Questions

- **A fourth shapes-load failure mode cannot be named.** An undeclared prefix in a
  `sh:select` body surfaces as a bare `Exception` from inside `pyshacl`. Naming it is
  impossible without the broad `except` that `BR2.3` forbids, and `BR2.3` is the more
  important rule: a gate that "fails" because its shapes file would not parse satisfies
  `VC-4`'s letter while proving nothing. The shapes file is ours and is pre-parsed at load,
  so the mode is unreachable in practice. **Open**: if a later unit ever loads a
  user-supplied shapes file, this becomes a real gap.
- **`AC9.4.1` and `AC9.4.2` (the gate register) remain owed.** They were carried into this
  stage and are not closed by it.
- **`BR1.4` is deferred, not satisfied.** It requires SPARQL to be **excluded** from the SQL
  confinement scan. That scan does not exist yet — `tests/synthetic_data/test_confinement.py`
  is about DuckDB connection confinement, not SQL construction. When the scan is written
  (`verification`, `U8`), this unit's five SPARQL literals must be in its exclusion list,
  keyed to a **directory or glob** rather than a filename.
- **`BR3.8` belongs to `U6`.** The warehouse-only best-effort attempt recorded as a failed
  attempt is the harnesses unit's responsibility; nothing here implements or blocks it.
- **`NFR9.3`'s ratio is measured, and better than the requirement claimed.** The `ontology`
  suite runs in ~33 s; the slowest `synthetic-data` test takes 7.48 s. The requirement's
  own prose cited "~1 s" for that sibling test, which was wrong — the real ratio is well
  inside an order of magnitude, but only because `NFR9.2` bounds the gate's world to 300
  claims. This correction is carried here because the requirement artifact is frozen.
- **Line coverage is not reported as a gate.** `team.md` records no numeric floor: the
  confirmed verification criteria are the bar, and `VC-1`'s negative control (Bolt 6, `U8`)
  is the one that will test whether the zero diff is a tautology.

## Review fixes (code-generation review iteration 1, applied 2026-09-30)

The figures above describe the original delivery. After these fixes the unit has
**73 tests**, and the whole default selection is **708 passed, 6 deselected**. `ruff`
and `mypy` are clean on 3.12 and with `--python-version 3.11`.

- **R-1, the absence finding is scoped to the cohort it is asked about.** Materialisation
  now emits `requestForCohort` for every authorization request, from the cohort the
  record already carried. `conclude_from_absence` counts only requests that answer the
  queried cohort, and raises `TraversalError` for a cohort the graph does not carry.
  New tests cover an unknown cohort, a request for another cohort that must not count,
  and the materialised link itself. Check 36's backfill now answers the cohort it
  queries. The no-expectation test gained a cohort, so it still exercises its own branch.
- **R-2, a citation quotes the section it names.** The default section is the first one
  labelled in the body, and the span is that section's own text, cut at a word boundary
  at 160 characters or fewer. An unknown section, a document with no sections, an empty
  body, and a body that labels no section all raise. Every shipped caller's citation
  moves from `1.0` to `2.1`. The harnesses unit's pinned prompt digest was re-pinned for
  that one line, after the old digest was reproduced against the previous traversal code.
- **R-3, the start node is bound, not interpolated.** `resolve_path` refuses any IRI
  outside the unit's namespace and passes the start node through `initBindings`, so no
  value can change the query text. Its test was written after the fix, so it was proved
  against a rebuilt copy of the old interpolating code, where all three cases fail.
- **R-4:** `validate()`'s docstring now says "on the validation path".
