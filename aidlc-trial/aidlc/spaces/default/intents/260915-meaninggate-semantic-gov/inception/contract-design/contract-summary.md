# Contract Summary — MeaningGate

Seventeen contracts across the nine units of `../units-generation/unit-of-work.md`. There is no service, no
network and no deployment, so none of the usual contract formats apply: no REST, no OpenAPI, no AsyncAPI,
no broker. Every boundary here is an **in-process call**, a **file on disk**, or the **command line**.

Specs are given in the format appropriate to the mechanism — a `yaml` shared-schema block for a file or a
schema, a `python` block for an in-process surface. A `python` block is the honest spec for an in-process
contract: the declaration *is* the agreement, and `mypy` checks it.

**Every payload type below is taken from `../domain-design/components.md`'s entity declarations**, under
their declared names, except where a deviation is recorded inline. An earlier draft invented shapes in
parallel with those entities and diverged from them in nine places, so the deviations are now stated rather
than left to be discovered.

**Fields added to a declared entity**, each because a criterion needs it and the declaration predates that
criterion: `C4` adds `schema_version`, `generator_parameters`, the per-definition list and an
`undefined_reason`; `C6` adds `error_class`, `command_name` and a terminal completion record; `C11` adds
`result_kind` and `amount_minor_units`; `C15` adds a median and two range bounds and widens two spread fields
to float, and gains two query-attribution counts.

**Types declared here that are not in `components.md` at all**, because no entity covered them: `ViolationShape`,
`ResultKind`, `TraversalQuery`, `AbsenceQuery`, `PolicySubject`, `TraversalName`, `ExpectedRelation`,
`ModelResponse`, `ToolCall`, `MetricDescriptor`, `GeneratedWorld`, `GenerationRequest`, `RunCompletion`. Most
are parameter or wrapper types an entity catalogue would not carry; `GeneratedWorld` and `GenerationRequest`
are the two that a reader might reasonably have expected to find upstream.

**One deliberate non-reuse:** `C17` does **not** reuse the declared `RunInvocation` name, which belongs to U9.

`C8` keeping `profile_identifier` is conformance, not a deviation, and is listed nowhere above.

## Contracts

| # | Provider Unit | Consumer | Mechanism | Owner |
|---|---|---|---|---|
| C1 | U9 `runner` | `External: a person running the demo` | command-line surface | U9 |
| C2 | U1 `packaging` | U2–U9 (all eight) | files on disk (build and tool configuration) | U1 |
| C3 | U3 `synthetic-data` | U5 (engine-mediated), U6, U9 | shared schema (warehouse table + register + schema dump) | U3 |
| C4 | U3 `synthetic-data` | U8 | file on disk (JSON) | U3 |
| C5 | U3 `synthetic-data` | U4 | in-process call (violation fixtures) | U3 |
| C6 | U2 `foundations` | U6, U8, U9 | file on disk (JSON Lines, append-only) | U2 |
| C7 | U2 `foundations` | U6 | in-process call (model transport) | U2 |
| C8 | U2 `foundations` | U9 | in-process call (output vocabulary) | U2 |
| C9 | U4 `ontology` | U5, U6 | in-process call (graph traversal) | U4 |
| C10 | U4 `ontology` | U8 | in-process value type (three outcomes) | U4 |
| C11 | U5 `semantic-layer` | U6, U8, U9 | in-process value type (metric result) | U5 |
| C12 | U5 `semantic-layer` | U6 | in-process call (governed tool surface) | U5 |
| C13 | U6 `harnesses` | U7 | in-process call | U6 |
| C14 | U7 `refusal-evaluation` | U8, U9 | file on disk (JSON) | U7 |
| C15 | U8 `verification` | U9 | in-process value type (checks + distribution) | U8 |
| C16 | U6 `harnesses` | U9 | in-process value type (the two answers) | U6 |
| C17 | U3 `synthetic-data` | U9 | in-process call (generation request) | U3 |

Eleven in-process, three file-based (C4, C6, C14), one build-configuration (C2), one shared schema (C3),
one external (C1).

**C16 and C17 were missing from an earlier draft.** Both are real edges the dependency block declares:
`DemonstrationRunner` depends on `UngovernedQueryHarness` and `GovernedToolHarness` (C16) and on
`SyntheticWorldGenerator` (C17). C16 in particular carries `VC-6`'s four-part provenance and `FR9.5`'s
per-claim footnote markers into the rendered `GOVERNED` section — the most provenance-critical payload in
the demo. `ADR-011` names `DemonstrationRunner` as the single permitted importer of
`UngovernedQueryHarness`, so C16 is a sanctioned import edge that had no written contract. The upstream
integration-points table in `../units-generation/unit-of-work-dependency.md` had omitted both rows; it now
carries them, with a note recording how the omission propagated into this stage's inventory.

---

## Cross-cutting rules: queries against the warehouse

**The engine is DuckDB 1.5.5**, embedded and file-backed, over Python DB-API 2.0. `ADR-014` had deferred
this to NFR Requirements and then Infrastructure Design; it is settled here instead, because a contract
with three consumer units cannot be written without naming what is on the other side. What was verified by
execution on Python 3.12.13 in the project's virtual environment, rather than read about:

```yaml
engine:
  package: duckdb
  version: 1.5.5
  install_time_facts:          # true when chosen; NOT assertable by an in-process test
    - current latest release on PyPI
    - installs from a wheel with no build step
  mode: embedded, file-backed  # VERIFIED - a file is created and data survives reopen
  dbapi:
    apilevel: "2.0"
    paramstyle: qmark
  verified:
    native_parameter_binding: OK      # AC9.2.4 - qmark and named both work
    bound_value_is_data_not_sql: OK   # a bound "'; DROP TABLE ...; --" matched 0 rows, table survived
    cursor_execute_semantics: OK      # AC9.2.2 - cursor(), execute, fetchone, fetchall, description
    one_wide_table_mixed_grain: OK
  error_taxonomy:                     # all subclasses of duckdb.Error -> DatabaseError -> Exception
    missing_table: CatalogException
    missing_column: BinderException
    syntax_error: ParserException
```

Two findings that only execution produced. Both change the contract rather than describing it.

```yaml
mandatory_ordering:
  rule: |
    EVERY compiled query carries an explicit ORDER BY whose key set is a UNIQUE key of
    the result - a TOTAL ordering, not merely some ordering.
  evidence: |
    GROUP BY without ORDER BY is NOT stable. At this project's own scale - 5,904 rows over
    6 groups, the same shape as the reference spike - 30 runs produced 21, then 22, then 24
    distinct row orderings on three separate measurements. That the count itself varies
    between measurements is the point: there is no stable number to record, only a stable
    conclusion. Fresh connections behaved no better. A 4-row, 2-group case produced 2
    orderings in 30 runs, so the instability is intermittent: it passes in a small test
    and fails at scale. engine-verification.py asserts a floor of 10 rather than an exact
    count, so the record stays honest without becoming flaky.
  totality_not_presence: |
    ORDER BY on a non-unique key leaves ties unordered, so the presence of the keyword is
    NOT the property that matters. The measured case was SIX groups - precisely the
    low-cardinality shape where ORDER BY on the grouping key alone is not total. Where a
    grouping key is not unique, the grain identifier is appended as a tiebreaker.
  enforcement:
    - the compiler emits ORDER BY unconditionally
    - a test asserts the ordering key set is a UNIQUE key of each compiled query's
      result, not merely that the keyword appears
    - a negative control, per the affirmed every-gate-gets-one rule - a query with a
      non-total ordering is asserted to FAIL that check
  why_it_matters: TC-7 (byte-identical reruns) and VC-2 (run-to-run identity of the governed answer)
  engine_independent: true

no_arithmetic_in_sql:
  rule: |
    SQL returns integer counts and integer minor-unit sums ONLY. Every division happens
    in Python. A NULL from an aggregate over an empty set maps to the record's explicit
    undefined, never to a zero.
  permitted_aggregates: [count, sum over an exact integer column]
  forbidden_in_sql: [division, avg, any rate or ratio, any aggregate over a float column]
  evidence: |
    DuckDB does not raise on division by zero. SELECT 1/0 returns inf; SELECT 1.0/0
    returns inf; SELECT 100*0/0 returns nan. Over an empty population a rate computed in
    SQL therefore yields inf or nan - values that format as text and survive arithmetic.
    Separately sum() and avg() over an empty set return NULL while count() returns 0.
  why_sum_is_permitted_but_only_over_integers: |
    The dollars-at-risk metric needs SUM, so a counts-only rule would forbid the one
    aggregate it requires. But floating-point addition is NOT associative, so a SUM over
    a DOUBLE column is order-dependent - and the ordering instability above is exactly
    the condition that varies it. SUM over an exact integer column is order-independent
    and was verified to return an int. This is why C3 pins the money columns to BIGINT
    minor units rather than deferring their type to the engine's DDL.
  why_it_matters: |
    This is the affirmed "an empty or degenerate metric population is never a zero" rule,
    except the engine's failure mode is worse than the reference spike's 0.0: nan formats
    as a word and survives arithmetic. Keeping the division in Python is what lets C11
    return an explicit undefined instead of a number.
  engine_independent: true
```

**Both rules are engine-independent.** Unordered results and non-associative float addition are properties
of the relational model and of IEEE 754, not of DuckDB. If NFR Requirements or Infrastructure Design
revisits the engine, these two rules survive the revisit — they are not DuckDB trivia.

### The ungoverned path is deliberately exempt, and that creates a third source of variance

Neither rule binds the ungoverned harness. Its one general query tool runs whatever SQL the model writes,
which is the entire point — an agent forced through a compiler that adds `ORDER BY` for it is not an
ungoverned agent. But the ordering measurement above has a consequence for the demonstration's own claim
that was invisible before the engine was named and exercised:

```yaml
ungoverned_variance_has_three_sources:
  1_model: the model writes a different query, or reads the same result differently
  2_semantics: the query embodies a different definition - THE thesis
  3_engine: the same query returns the same rows in a different ORDER
  why_3_matters: |
    Source 3 is new information. TC-5 says any divergence is attributable to
    semantics rather than to the model - it contemplates two sources, not three.
    NFR7 expects a non-degenerate distribution, and engine noise can help satisfy
    that expectation without any semantic disagreement occurring. VC-7 requires the
    ungoverned failure to be evidence rather than artifact, and an answer that
    differs because rows came back in another order is closer to artifact.
  handling: separate it, never suppress it
  why_not_suppress: |
    The noise is real and it is part of what ungoverned access actually means. A
    demo that quietly sorted the ungoverned agent's results would be making the
    ungoverned path better behaved than the thing it claims to represent, which is
    the mirror image of rigging the schema (VC-7 forbids that in the other
    direction). Removing it would also be undisclosed tampering with the measurement
    the whole contrast rests on.
  how_to_separate:
    already_recorded: UngovernedAnswer.authored_query_text, per iteration
    derived_in_U8: |
      group the iterations by authored_query_text, then report distinct ANSWERS
      alongside distinct QUERIES. Two iterations with identical query text and
      different answers are engine-attributable; two with different query text are
      model- or semantics-attributable.
    reported_in_U9: |
      the distribution block states both counts, so a reader can see how much of
      the spread is semantic disagreement and how much is row order.
  honest_consequence: |
    This may make the ungoverned distribution look LESS impressive than a raw
    distinct-answer count would. That is the correct direction of error for a demo
    whose credibility rests on VC-5 and VC-7, and it is why the distribution is a
    measurement reported as a finding rather than a check that passes.
```

This is a finding the engine verification produced rather than removed: naming the engine and measuring it
is what exposed a confound that was latent and unmeasurable while the engine was undecided.

**The evidence is committed, not narrated.** `engine-verification.py` in this directory asserts every claim
in this block plus the `repr` comparison rule, and exits non-zero if any stops reproducing. It exists because
this project's own standard is that correctness is verified rather than asserted, and because a reviewer had
no way to re-check numbers that were only described in prose.

**It becomes an ordinary collected test in Construction, not a manual invocation.** The affirmed practice is
that a check nobody runs is not a gate. It needs no credentials and `duckdb` is a pinned dependency, so it
belongs in the default `pytest` run rather than behind a marker — unlike the live-model checks. Until U1 and
U8 exist it is run by hand; that is a temporary state and an obligation on those two units, recorded in `C2`.

## Cross-cutting rules: the three file contracts

These apply to **C4, C6 and C14 only**. They do not apply to in-process value types.

```yaml
serialization:
  encoding: utf-8
  ensure_ascii: true          # no platform-dependent unicode escaping
  sort_keys: true             # byte-identity cannot depend on dict insertion order
  separators: [",", ":"]      # pinned; the default differs between json.dump and json.dumps
  newline: "\n"               # never os.linesep
  trailing_newline: true
  schema_version: integer     # present on every file, checked on read
numeric_representation:
  counts: JSON integer
  money: JSON integer, in minor units (cents); never a decimal float
  exact_values:
    written_as: |
      the string returned by Python's repr() applied to the quotient
      numerator / denominator, computed as a float. NOT a hand-rounded or
      truncated decimal expansion.
    canonical_comparison:                # THE rule AC7.1.3-AC7.1.8 are implemented against
      manifest_side: the stored string, verbatim
      record_side: repr(record.unrounded_value)
      test: the two strings are equal, character for character
      plus: numerator and denominator are compared as integers, exactly
    why_repr_and_not_a_decimal_expansion: |
      repr() of a Python float is the SHORTEST string that round-trips to the same
      IEEE 754 double, and it is deterministic across platforms for a given value.
      So it is both byte-stable (what TC-7 needs) and exactly comparable (what
      AC7.1.3-AC7.1.8 need, since they allow NO tolerance).

      A truncated decimal expansion would satisfy neither: for a non-terminating
      quotient, float(truncated_string) != numerator / denominator in general, so
      an exact comparison between a decimal expansion and a binary float is not
      well defined. An earlier draft of this block wrote the value as
      "20.2977..." - and that ellipsis was the defect: "the full repr" of WHAT
      was exactly the unanswered question, which left the comparison carrying
      VC-1's correctness unimplementable as specified.
    integers_are_the_primary_oracle: |
      numerator and denominator are integers and compare exactly with no
      representation question at all. The value string is the secondary check.
      If the two ever disagree, the integers win and the run fails loudly.
```

**Scope correction.** An earlier draft of this artifact forbade storing any value at all and justified it
with `TC-7`. That was wrong three times over. `FR1.4` and `AC5.1.4` require the manifest to record the
denial rate; `FR3.4` and `AC7.1.10` enumerate eight fields on the metric record *including* the value; and
`AC7.1.3`–`AC7.1.8` diff the unrounded value exactly, so removing it leaves nothing to diff. `TC-7` also
binds *generation* (`NFR1`, `AC5.1.5`) — the world and the manifest — so it never applied to C6 or C14,
which carry live timestamps and per-call identifiers and can never be byte-identical by construction. The
rule that survives is narrower and correct: **no JSON float**; integers for counts and money, decimal
strings for exact values.

```yaml
read_failure_policy:
  absent:
    C4_manifest: fatal        # the oracle for VC-1's zero diff
    C6_run_record: fatal      # the distribution cannot be reported from a file that is not there
    C14_scored_results: SKIPPED   # normal in a clean clone; the scoring run is opt-in
  malformed:
    all: fatal                # names the file and the parse error; never caught and continued
  schema_version_mismatch:
    all: fatal                # names both versions
  incomplete:
    C4_manifest: fatal        # see the completeness rule under C4 - a stale oracle is the real risk
```

## Cross-cutting rules: in-process contracts

```python
# Payloads are frozen dataclasses. Consumed surfaces are Protocols.
#
# Protocol rather than a concrete import is load-bearing, not stylistic: US9.2 and
# AC9.2.1 assert properties of the import graph, and a consumer depending on a
# Protocol it declares itself does not import its provider at all. The structural
# confinement of free-form SQL is checkable precisely because of this.

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class _PayloadConvention:
    """Frozen, slotted, fully annotated, no mutable default. Collections are
    tuple, never list. No consumer mutates what it receives, so no defensive
    copy is needed anywhere."""
```

---

## C1 — Command-line surface (U9 to a person outside the team)

```yaml
cli_contract:
  commands:
    full_run:
      invocation: python -m meaninggate          # AMENDED 2026-09-28 (1)
      purpose: the side-by-side contrast plus the verification report
      requires_credentials: true
      model_calls_default: 23        # FR9.3, AC4.1.2 - stated in the header before work begins
    model_free:
      invocation: python -m meaninggate --model-free   # AMENDED 2026-09-28 (1)
      purpose: >-
        AMENDED 2026-09-28 (2). Every stage of the full run that needs no model, and all seven
        sections: the world generated, the warehouse loaded, the world gated, the governed claim
        path evaluated, and U8's verify_model_free. Rows that need a model report SKIPPED.
        Previously "the six-rate divergence only", which is now six_definitions.
      requires_credentials: false    # FR4.5 - completes with no credentials configured
      model_calls_default: 0
      writes_run_record: false       # C6: no run record for model_free
      named_by: the no-credentials error block and the README's first run instruction   # FR9.8, FR10.2
    six_definitions:                 # AMENDED 2026-09-28 (1): the dedicated six-rate command
      invocation: python -m meaninggate.six_definitions
      purpose: the six-rate divergence section and the final line only; nothing else runs   # AC1.2.1
      requires_credentials: false
      model_calls_default: 0
      writes_run_record: false
    scoring_run:
      invocation: python -m meaninggate --score-refusal-evaluation --seed N --claim-count N   # AMENDED 2026-09-28 (1)
      purpose: score the refusal evaluation set, writing C14
      requires_credentials: true
      required_arguments: [seed, claim_count]    # no defaults (refusal-evaluation Q2)
      gating: opt-in marker; never part of full_run
  flags:
    colour: force on / force off / auto    # --color auto|always|never; --no-color aliases never
    progress: inline / append / auto       # AMENDED 2026-09-28 (3): --progress auto|inline|append
  colour_resolution:                 # interaction-spec: three inputs, four contexts
    inputs: [isatty, NO_COLOR, TERM]
    rules:
      - not a terminal -> no colour, progress appends
      - NO_COLOR set -> no colour, progress still updates in place if a terminal
      - TERM == "dumb" -> no colour, progress appends       # AMENDED 2026-09-28 (3)
      - --progress inline or append overrides the progress rule; --color overrides the colour rule
    principle: nothing means anything by colour alone, in any context
  character_set: plain ASCII only     # FR9.9, AC4.1.5, NFR14 - a pass/fail property
  exit_status:
    0: every check PASS, REPORTED or SKIPPED, and the distribution met its stated expectation; a model_free run with no FAIL, whose thesis is not_evaluated   # AMENDED 2026-09-28 (4)
    1: the demo is broken - at least one check FAIL, OR the run could not start, OR it stopped on a fatal error after starting   # AMENDED 2026-09-28 (4)
    2: the thesis was not demonstrated - no divergence appeared
    precedence: 1 outranks 2            # AC3.4.5 - broken outranks not-demonstrated
    withheld_only_by: FAIL              # REPORTED and SKIPPED never withhold 0
    closed_set: true                    # no run produces a status outside {0, 1, 2}
    startup_failure: 1                  # see below
  startup_failure:
    trigger: a bare full_run with no model access configured        # FR9.8, AC4.3.1
    status: 1
    message_must_name: [what to configure, the model-free command]  # FR9.8
    rationale: |
      A run that cannot start has no checks, so "at least one check FAIL" does not
      describe it, and 2 would claim the thesis was tested. 1 means the demo did not
      work, which is what happened. An earlier draft left this outcome unmapped while
      declaring the set closed - the most likely first-run outcome for a new reader.
  section_order:                        # FR9.2, AC4.1.7 - exactly these seven, in this order
    - RUN
    - PROGRESS
    - CONTRAST
    - UNGOVERNED
    - GOVERNED
    - VERIFICATION
    - SIX DEFINITIONS
  status_tokens: [PASS, FAIL, REPORTED, SKIPPED]
  token_rendering: fixed width 8, left-aligned, always words, never symbols
  documented_in: README and --help must both state all three exit statuses   # AC3.4.5
  final_line: always printed, naming the outcome in words
  terminal_width_assumption: 80 columns, documented
```

**AMENDED 2026-09-28** (human decisions, runner functional design `Q2`, `Q5` and `Q9`). Four changes,
made by `C1`'s owner, U9, before U9 was built:
(1) four commands, each with its invocation — `six_definitions` is added as the dedicated six-rate command
`AC1.2.1` requires, and `scoring_run` names its two required arguments;
(2) `model_free` now means the model-free run that verifies, rendering all seven sections with the
model-dependent rows `SKIPPED`, as `[Q5]` of refined mockups, `mockups.md` § 8.5 and U8's built
`verify_model_free` presuppose; the previous meaning, "the six-rate divergence only", moves to
`six_definitions`;
(3) a `--progress auto|inline|append` flag, and `TERM=dumb` appending progress, as
`interaction-spec.md` § OutputContext specifies, so a screen-reader user can have stable output on a
terminal without giving up colour;
(4) the exit register names two outcomes it previously left implicit: a model-free run with no `FAIL`
exits `0`, and a fatal error after start-up exits `1`. The set stays closed at `{0, 1, 2}`.
Full definitions: `<record>/construction/runner/functional-design/rules.md` `BR1`, `BR10`.

**The evaluation results render inside `VERIFICATION`**, not as an eighth section. Adding a heading would
break `AC4.1.7`, whose pass/fail condition is that exact ordered list.

---

## C2 — Build and tool configuration (U1 to all eight other units)

```yaml
shared_schema:
  files:
    requirements.txt:
      rule: every dependency pinned to an exact version      # TC-2
      rule2: every package confirmed real and published before it is declared   # TC-3
      pinned_here: ["duckdb==1.5.5"]
      declared_but_not_yet_pinned: [rdflib, pyshacl, pytest, ruff, mypy]
      note: |
        rdflib and pyshacl are mandated by TC-4 and the tool trio by the affirmed
        practices, but no version is settled for any of them. TC-2 is absolute, so
        an entry on the second list MAY NOT BE INSTALLED until it carries an exact
        version. Pinning them belongs to NFR Requirements. The second list names
        what is owed, not what is permitted.
    pyproject.toml:
      configures: [ruff, mypy, pytest]
      ruff_line_length: 88
      mypy_scope: meaninggate/
    LICENSE:
      timing: before the repository is shared outside the team
    README.md:
      must_state: [the run command, the three exit statuses, the model-call cost]
    .gitignore:
      must_exclude: the virtual environment directory
      why: |
        The shipped .gitignore has no venv entry. LC-2 requires a clean clone to install
        and run, and a committed virtual environment breaks that on any other machine
        while inflating the repository. Found by creating the venv to verify DuckDB.
  protected_paths:
    reference_implementation:
      pattern: glob or directory, never a guessed filename
      covers: [the current root path, the post-rename path inside meaninggate/]
      tools: [ruff, mypy]
      lifted: only in the same change that lands the passing digest pin   # FR12.2, AC9.5.1
      binds: ruff and mypy invocations only
      does_not_bind: [editor format-on-save, pre-commit hooks, a formatter run by hand]
      residual_obligation: |
        AC9.5.4 prohibits the ACTIONS (lint autofix, refactor, import reordering, reflow),
        not merely their automation. The tool exclusion is a guard, not the rule. Anyone
        editing that file by hand is still bound, and the carve-out above is a statement
        of what is unenforced - never a permission.
```

---

## C3 — Warehouse table, column register and schema dump (U3 to U5, U6, U9)

**Three consumer units, not five.** `ClaimWarehouse`'s component-level dependents are
`UngovernedQueryHarness` (U6) and `DemonstrationRunner` (U9); U5 reaches it through
`MetricQueryExecutor`'s engine entry, which is the declared non-component-derived edge. U4 consumes the
*generated world* (C5), and U8 consumes the manifest, the executor, the gate and the spike — neither reads
the wide table. An earlier draft claimed five, which overstated the change cost of the one contract that
must never be touched.

```yaml
shared_schema:
  name: the wide claims table
  entity: WideClaimRow
  identifier: WH_ROW_ID
  columns:                          # from components.md; deliberately cryptic, NEVER renamed
    - CLM_ID           # header grain
    - SVC_LN_NBR       # line grain
    - MBR_ID
    - PLN_ID
    - PROV_TIN
    - CLP02_CD         # meaning carried in coded values
    - CARC_CD          # meaning carried in coded values
    - GRP_CD           # CO / PR - meaning carried in coded values
    - SVC_DT
    - RCVD_DT
    - CHG_AMT           # BIGINT, minor units - see money_column_types
    - PD_AMT            # BIGINT, minor units
    - PAT_RESP_AMT      # BIGINT, minor units
    - DNL_FLG          # header grain, collides with line-grain denial
    - PROC_CD
    - ADJ_TYP_CD
  column_count: not fixed by any requirement
  money_column_types:
    columns: [CHG_AMT, PD_AMT, PAT_RESP_AMT]
    type: BIGINT holding MINOR UNITS (cents)
    not: DOUBLE, DECIMAL or any float type
    why: |
      SUM over a float column is order-dependent, because floating-point addition
      is not associative - and the measured row-ordering instability is exactly
      the condition that varies the order. The dollars-at-risk metric needs SUM,
      so this is a TC-7 and VC-2 exposure on the dollar figure specifically.
      Verified: SUM over BIGINT returns an int and is exact.
    note: |
      This one type is pinned HERE rather than deferred with the rest of the
      column types (see A2), because deferring it would defer a determinism
      property, not merely a syntax choice.
  shape:
    tables: 1                       # AC6.1.1
    grains_present: [header, line]  # deliberately mixed in one table
    value_determined_columns: [CLP02_CD, CARC_CD, GRP_CD]
  naming:
    prohibition: never renamed, clarified, linted for naming, or tidied by a style pass
    authority: VC-7 and PU-2, confirmed success criterion
  content_prohibition:              # AC6.1.4 and TC-9 via FR2.3
    forbidden_in_schema_dump: [metric definition, glossary, descriptive metadata]
    permitted: names and types only
    broader_rule: TC-9 - no definitions anywhere the ungoverned agent can reach
  schema_dump:
    entity: WarehouseSchemaDump
    fields: [table_name, column_names, column_types, row_count]
    note: this is what the ungoverned harness is handed; it carries no meaning
  column_register:
    entity: ColumnRegisterEntry
    identifier: column_name
    fields:                         # five, per components.md
      naming_convention_source: the real-world 837/835 element this name is modelled on
      ambiguity_class: one of [grain-underspecified, meaning-carried-in-values, abbreviation]
      grain: one of [header, line]
      coded_value_system: the code system whose values carry the meaning, or null
      human_signoff_recorded: bool  # where AC6.1.3's sign-off lands
    location: the repository and this contract, NEVER inside the warehouse
    unreachable_from_ungoverned:
      rule: |
        No module reachable from UngovernedQueryHarness may import the column register
        or the metric definitions, and no register content may enter the ungoverned
        prompt or the schema dump handed to it.
      why: |
        components.md places ColumnRegisterEntry inside ClaimWarehouse, whose dependent
        IS UngovernedQueryHarness - so the register is in-process reachable from the
        ungoverned side. AC9.2.1 asserts only governed-does-not-import-ungoverned; this
        is the reverse direction, and without it the harness could be handed the very
        meaning VC-7 requires it to lack.
      enforcement: import-graph assertion, mirroring AC9.2.1 in reverse, plus a prompt scan
    invariants:
      - every column in the table has a register row
      - every ambiguity_class value is drawn from the enumerated set
      - no column is absent from the register
  values:
    realism: schema only; values are plainly invented        # US9.6
    real_code_systems: [CLP02, CARC, 277CA, CO, PR]
    invented: [member identifiers, subscriber identifiers, provider names, NPIs, payor names]
  naming_source:                    # OQ1 - PROPOSED, still open, still human-owned
    status: OPEN. This is a proposal pending the human's sign-off, not a resolution.
    proposed_source: public X12 837/835 implementation guides and CMS or NUCC documentation
    obligation: |
      each register row cites the real element it is modelled on, OR records
      "warehouse-local, no X12 antecedent" where none exists
    no_x12_antecedent_examples: [WH_ROW_ID, DNL_FLG, ADJ_TYP_CD]
    why_that_escape_hatch_is_needed: |
      A surrogate row key, a denormalised header denial flag and an adjustment-type
      code are warehouse-isms. Requiring every one of the sixteen rows to cite an
      X12 element would be unsatisfiable, and an unsatisfiable obligation gets
      quietly ignored rather than met.
    signoff: AC6.1.3's human review, which names the source actually consulted
    honest_position: |
      Nothing has been read or executed to close OQ1. The register records that no
      source for real payor column-naming conventions exists in this workspace, the
      question is owned by the human, and AC6.1.3 is explicitly human review
      precisely because VC-7's credibility rests on a judgement rather than a
      checkable property. An earlier draft of this block recorded OQ1 as "resolved
      in principle", which was an assertion dressed as a resolution.
```

**Two corrections carried here.** "Eighty columns" is not a requirement: `AC6.1.1` requires one wide table
with both grains and at least one value-determined column, and no requirement or criterion fixes a count.
And the column names above are the ones Domain Design already declared — an earlier draft wrote no column
list at all, which left `Q6`'s stated benefit (pinning the names so nobody renames them) undelivered by the
very contract that calls renaming the gravest possible edit.

---

## C4 — Ground-truth manifest (U3 to U8)

The oracle for `VC-1`'s zero diff. Emitted in the same pass that generates the data, from the generative
process — never by querying the warehouse through the semantic layer.

```yaml
shared_schema:
  file: ground-truth-manifest.json
  format: JSON, whole file, read once
  schema_version: 1
  produced_by: U3 GroundTruthManifestEmitter, during generation
  never_produced_by: any query through the semantic layer     # FR1.5, US9.1
  enforced_by: import-graph assertion - the emitter cannot reach the path it validates
  entity: GroundTruthManifest             # declared attributes kept; see the deviation note
  fields:
    schema_version: int
    manifest_identifier: string           # declared
    seed: int                             # declared
    generated_at_logical_time: int        # declared - a LOGICAL tick, never a wall clock
    field_count: int                      # declared
    governed_denial_rate: string          # declared - FR1.4's singular "correct denial rate"
    dollars_at_risk: int                  # declared - FR1.4's dollar figure, in MINOR UNITS
    root_cause: string                    # declared - FR1.4
    accountable_party: string             # declared - FR1.4
    root_cause_relation: string           # AMENDED 2026-09-28 (additive): U3's literal,
                                          # equal to U4's ExpectedRelation member value
    accountable_party_identifier: string  # AMENDED 2026-09-28 (additive): e.g. HS0007
    generator_parameters:                 # ADR-017 - declared as data, deliberately not the spike's
      probability_ladder: object
      front_end_rejection_rate: {numerator: int, denominator: int}
      line_count_weights: object
      carc_bag: array of string           # CARC codes are code-system STRINGS, not ints
      claim_count: int
    counts: {claims: int, lines: int}
    definitions:                          # AC5.1.6 - per definition, from the generative pass
      - name: string
        version: string
        numerator: int
        denominator: int
        unrounded_value: string or null   # null when denominator is 0 - repr(n/0) raises
        undefined_reason: string or null  # set iff unrounded_value is null; mirrors C11
  which_rate_is_the_headline:
    field: governed_denial_rate
    is: the value of the definition named first_pass_line_denial_rate v4.2
    why: |
      FR1.4 speaks of "the correct denial rate" in the singular while six
      per-definition rates are also recorded. The contrast table (FR9.4) needs
      one, and the governed definition is the one the governed path computes.
      An earlier draft left this ambiguous.
  invariants:
    - one entry per metric definition, and the set is COMPLETE for the requested definitions
    - numerator and denominator are counts produced during generation, not recomputed
    - "unrounded_value == repr(numerator / denominator) for every definition with a
      non-zero denominator - validated ON READ, so an internally inconsistent manifest
      fails loudly instead of letting the integers-win tie-break never fire"
    - "a definition with denominator 0 has unrounded_value null and undefined_reason set;
      the diff for that case requires BOTH sides undefined with matching reasons"
    - "governed_denial_rate equals the unrounded_value of first_pass_line_denial_rate
      v4.2 and is DIFFED by the same canonical repr rule, not merely stored"
    - the dollar figure, root cause and accountable party come from the generative process
    - "AMENDED 2026-09-28 (human decision, verification functional design Q2): U8 compares
      root cause and accountable party by identity - root_cause_relation and
      accountable_party_identifier - because the sentence and the name never string-match
      the traversal's finding. The sentence and name stay for reading. Additive, so no
      schema_version bump; field_count rises from 11 to 14 once U3 also writes the declared
      manifest_identifier (verification NFR-requirements Q2), and U8 accounts for every
      top-level field (Q3). A drift guard asserts root_cause_relation equals U4's member.
      Also corrected (verification NFR-design Q2): generator_parameters.claim_count records the
      claim count actually generated, not the default."
    - generated_at_logical_time is a monotonic logical tick derived from the seed, never a
      wall clock, because TC-7 requires byte-identical reruns and a clock would break them
  completeness_check_on_read:
    rule: |
      The reader validates that the manifest carries an entry for EVERY definition it is
      about to verify, and fails naming the missing ones.
    why: |
      This is the one real failure case of the versioning rule below. Adding a definition
      is an ADDITIVE change, so no schema_version bump fires; a manifest left in a working
      tree across a pull then parses cleanly with fewer definitions, and VC-1's zero diff
      runs against a stale oracle and passes. A version field cannot catch that. A
      completeness check can.
```

An earlier draft omitted the dollar figure, the root cause and the accountable party — three of the four
values `FR1.4` and `AC5.1.4` require the manifest to record — while calling this file the oracle. `FR9.4`
puts two dollar figures and two root-cause conclusions in the contrast table, so those had no oracle at all.

**Deviations from the declared `GroundTruthManifest` entity, recorded rather than silent.** The declared
entity carries `manifest_identifier`, `seed`, `governed_denial_rate`, `dollars_at_risk`, `root_cause`,
`accountable_party`, `field_count` and `generated_at_logical_time` — all eight are kept above, under their
declared names. Three groups are **added**, because the declared entity predates criteria that need them:
`schema_version` (this stage's cross-cutting file rule), `generator_parameters` (`ADR-017` requires the
parameter set declared as data), and the per-definition `definitions` list with its numerator, denominator
and value (`AC5.1.6` requires per-definition counts from the generative pass, and `AC7.1.3`–`AC7.1.8` diff
them). An earlier draft instead *renamed* `dollars_at_risk` to `dollar_figure_minor_units` and dropped
`manifest_identifier`, `field_count` and `generated_at_logical_time` — which is exactly the parallel-shape
divergence this artifact's opening claim says it avoids, in the one file it calls the oracle. Dropping
`generated_at_logical_time` was the worst of the three: it is the determinism-friendly logical tick, and its
absence invites a wall-clock field into the one file bound by `TC-7`.

---

## C5 — Violation fixtures (U3 to U4)

```python
from enum import Enum
from typing import Protocol


class ViolationShape(Enum):
    """The three shapes the register names. Asserted independently, never combined."""

    DENIED_LINE_WITHOUT_REASON_CODE = "denied_line_without_reason_code"
    PATIENT_RESPONSIBILITY_TYPED_AS_DENIAL = "patient_responsibility_typed_as_denial"
    SERVICE_DATE_OUTSIDE_COVERAGE_SPAN = "service_date_outside_coverage_span"


class ViolationFixtureSource(Protocol):
    def clean_world(self, *, seed: int) -> "GeneratedWorld":
        """A conformant world. The gate must ACCEPT this one."""
        ...

    def world_with(self, shape: ViolationShape, *, seed: int) -> "GeneratedWorld":
        """A world carrying exactly ONE violation shape, so a gate that detects only
        one of the three cannot pass by being handed all three at once."""
        ...
```

One fixture per shape plus one clean control. The invalid worlds come from the generator too (`US9.7`), not
from hand-written files that can drift from the schema.

---

## C6 — Run record (U2 to U6, U8, U9)

Append-only. `RunRecordStore` owns the format; neither harness nor the verifier does (`ADR-007`), so the
honesty invariant is a property of the record rather than a claim by the component it constrains.

**Two levels, per `components.md`:** one `RunRecord` per run, and many `RunIteration` rows under it. That
distinction is what makes `AC4.1.3`'s "iterations equal the estimate, retries reported separately"
expressible at all.

```yaml
shared_schema:
  file: run-record.jsonl
  format: JSON Lines, append-only
  line_0: the RunRecord header
  lines_1_to_n: one RunIteration each
  line_last: a RunCompletion record, appended when the run ends normally
  schema_version: 1                # on every line, so a partial file is still checkable
  why_jsonl: a crashed live run keeps every iteration already written
  run_record:                      # entity RunRecord
    schema_version: int
    record_kind: "run"
    run_record_identifier: string
    seed: int
    question_text: string
    model_identifier: string
    temperature: decimal string
    command_name: one of [full_run, model_free, scoring_run]
    expected_model_call_count: int  # 23 for full_run - AC4.1.2; 0 for model_free
    started_at: string             # ISO 8601
  run_completion:                  # appended, never an update to line 0
    schema_version: int
    record_kind: "completion"
    run_record_identifier: string
    completed_at: string           # ISO 8601
    iteration_count: int
  why_a_separate_completion_record: |
    The declared RunRecord entity carries completed_at, but this file is
    APPEND-ONLY: line 0 can never be rewritten, so a completed_at field on it
    would be permanently null unless the whole file were rewritten - which would
    defeat the reason JSONL was chosen. Appending a terminal record preserves the
    declared information without breaking the append-only property. The ABSENCE
    of this record is itself meaningful: it marks a run that crashed or was
    interrupted.
  run_iteration:                   # entity RunIteration
    schema_version: int
    record_kind: "iteration"
    iteration_identifier: string
    run_record_identifier: string
    harness_kind: one of [ungoverned, governed]
    provider_request_identifier: string
    answer_value: string or null
    outcome_kind: one of [answered, error]
    model_identifier: string
    temperature: decimal string
    invocation_timestamp: string   # AC2.2.2 requires it
    token_usage: int or null       # AC2.2.2 requires it
    retry_attempts: int            # 0 for a first-attempt success
    error_class: string or null     # ADDED to the declared entity - see below
  definitions:
    iteration: one logical model call, counted against expected_model_call_count
    retry: an additional provider round trip inside one iteration, counted in retry_attempts
  invariants_of_the_format:          # hold for ANY file, complete or not
    - count(distinct provider_request_identifier) == count(iterations)     # AC2.2.2
    - retry_attempts are reported SEPARATELY from the iteration count       # AC4.1.3, AC2.2.5
    - every line carries schema_version and record_kind
    - a failed call is recorded as outcome_kind=error, never dropped, never silently retried away
    - model_identifier and temperature identical across both harnesses      # TC-5
  invariants_of_a_COMPLETED_full_run:   # completion record present AND command_name == full_run
    - count(iterations) == expected_model_call_count                        # AC4.1.3
    - at least 20 ungoverned iterations, every one a distinct model call     # OC-1
  invariants_of_a_COMPLETED_scoring_run:
    - 45 <= count(iterations) <= 55, all governed, none ungoverned           # AC3.5.1
  invariants_of_a_COMPLETED_model_free_run:
    - count(iterations) == 0, and no run record is written at all            # FR4.5
  why_the_command_discriminates: |
    An earlier draft asserted the full_run invariants for every completed run.
    A completed scoring_run makes 45-55 GOVERNED calls and no ungoverned ones;
    a completed model_free run makes none. So the discriminator is the command,
    not completion - and the header carried no command_name, which left a reader
    of this file unable to tell which invariant set applied. command_name is a
    run-level fact like seed, not a U9 presentation detail, so it belongs here
    rather than only on U9's RunInvocation.
  why_the_format_split: |
    An earlier draft stated the iteration-count equality as a FORMAT invariant.
    A crashed run necessarily violates it - and keeping the iterations of a
    crashed run is precisely why JSONL was chosen - as does the model-free path,
    which makes no calls at all. AC4.1.3 compares the estimate against the record
    of a COMPLETED run, so the check belongs to completion, not to the format.
    A file with no completion record is well-formed and incomplete, and those are
    different things.
  query_attribution: |
    authored_query_text is recorded per ungoverned iteration and is what makes the
    three sources of variance separable. U8 groups iterations by that text: identical
    text with differing answers is engine-attributable row-order noise, differing text
    is model- or semantics-attributable. Without this grouping the distribution
    conflates the thesis with engine noise.
  deviation_error_class: |
    error_class is an addition to the declared RunIteration entity. FR8.5 and
    AC2.2.7 need a failed call's class to be reportable, and outcome_kind alone
    only says that it failed. Recorded here rather than left to be noticed.
  cache_policy:                    # AC2.2.8, conditional on the open OQ4
    permitted: replaying a recorded set of DISTINCT runs for someone who cannot make live calls
    checkable_form: |
      the cache holds at least as many distinct recorded provider request identifiers as
      there are reported iterations, and a replay that would reuse one recorded response
      for more than one iteration is REFUSED with an error
    forbidden: manufacturing variance that was not observed
```

An earlier draft omitted `invocation_timestamp` and `token_usage` (both required by `AC2.2.2`) and had no
way to tell a retry from an iteration, which made two of its own invariants unevaluable.

---

## C7 — Model call (U2 to U6)

The single place `TC-5`'s identical model and temperature is enforced.

```python
from dataclasses import dataclass
from typing import Protocol


class ModelAccessDenied(Exception):
    """Fatal. Message names the model identifier and the region."""


class ModelNotEnabled(Exception):
    """Fatal. Message names the model identifier and the region."""


class ModelThrottled(Exception):
    """Retryable with backoff."""


class ModelTimeout(Exception):
    """Retryable with backoff."""


@dataclass(frozen=True, slots=True)
class ToolCall:
    """One governed tool invocation the model asked for. Not in components.md;
    declared here because C7's response type needs it."""

    tool_name: str
    arguments: tuple[tuple[str, str], ...]  # enumerated values only, never free text


@dataclass(frozen=True, slots=True)
class ModelResponse:
    """Carries the provider request identifier, which is what makes AC2.2.2's
    distinct-identifier invariant checkable at all."""

    provider_request_identifier: str
    text: str
    tool_calls: tuple["ToolCall", ...]  # declared below
    token_usage: int | None
    model_identifier: str
    temperature: str  # decimal string, never a float


class ModelClient(Protocol):
    def invoke(
        self, prompt: str, *, tools: "tuple[GovernedToolDescriptor, ...]"
    ) -> ModelResponse:
        """One live call. Returns a response carrying the provider request identifier.

        Contract:
          - model and temperature come from this client's single configuration;
            no caller supplies or overrides either                        (TC-5)
          - ModelThrottled and ModelTimeout retry with backoff, and each
            retry increments the iteration's retry_attempts               (FR7.6)
          - ModelAccessDenied and ModelNotEnabled fail fast, naming the
            model identifier and the region                              (AC4.3.2)
          - NEVER returns a canned, stubbed, or cached-as-live answer in
            place of a live call                                         (AC4.3.4, FR7.7)
        """
        ...
```

The last clause is the one that matters most: a silent fallback would make the entire contrast theatre.

---

## C8 — Output vocabulary (U2 to U9)

```python
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class CheckState(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    REPORTED = "REPORTED"  # a measurement carrying no verdict       (FR8.6)
    SKIPPED = "SKIPPED"  # could not run; visibly absent


@dataclass(frozen=True, slots=True)
class TerminalCapabilityProfile:
    """Per components.md. NOT a boolean: the interaction spec resolves four
    contexts from three inputs, and NO_COLOR suppresses colour without
    affecting whether progress updates in place."""

    profile_identifier: str
    column_width: int
    colour_supported: bool
    ascii_only: bool


class OutputVocabulary(Protocol):
    def token(self, state: CheckState) -> str:
        """The word, padded to exactly 8 characters, left-aligned. Never a symbol."""
        ...

    def capabilities(self) -> TerminalCapabilityProfile: ...
```

`CheckState` is never derived from a boolean. `REPORTED` and `SKIPPED` are **not** "not passed" — the
failed-check count counts `FAIL` only, and exit `0` is withheld only by a `FAIL`.

---

## C9 — Graph traversal (U4 to U5, U6)

> **AMENDED 2026-09-24.** The four `str`-annotated identifier fields on the three
> PARAMETER types are now `NewType` aliases. Human decision, recorded at
> `construction/ontology/functional-design/functional-spec.md` § `OQ-U4-1`.
>
> **Why.** `AC9.2.3` requires every governed-tool parameter to resolve to an
> `Enum`, a `Literal`, or a dataclass composed only of those, with **no parameter
> annotated `str`**. Measured: `get_type_hints(TraversalQuery)['start_node_iri'] is
> str` evaluated `True` on the original text, so a check written to the criterion's
> letter **rejected this contract's own governed tools**. An IRI is fundamentally a
> string, so no design that accepts one satisfies the strict reading. A `NewType`
> resolves to the alias rather than to `str` under `get_type_hints`, so the
> mechanised check passes, and `mypy` rejects passing a bare `str` where a minted
> identifier is required — which is what makes "this IRI came from the ontology"
> enforced rather than commented. No confirmed criterion is amended.
>
> The RETURN types keep `str`: they are outputs, not governed-tool parameters, and
> `AC9.2.3` scopes itself to parameters.

```python
from dataclasses import dataclass
from enum import Enum
from typing import NewType, Protocol

# Minted by the ontology, never supplied by a caller or a model. These exist so
# mypy enforces provenance; at run time each is a str.
NodeIri = NewType("NodeIri", str)
CohortIdentifier = NewType("CohortIdentifier", str)
PolicyIdentifier = NewType("PolicyIdentifier", str)
SectionIdentifier = NewType("SectionIdentifier", str)


@dataclass(frozen=True, slots=True)
class GraphPath:
    """VC-6 part 2. Renders as node -> node -> node."""

    graph_path_identifier: str
    traversal_name: "TraversalName"
    start_node_iri: str
    edge_sequence: tuple[str, ...]
    end_node_iri: str


@dataclass(frozen=True, slots=True)
class AbsenceFinding:
    """What follows from a fact NOT being in the graph - the ontology's
    distinctive contribution to the governed answer (US7.3)."""

    absence_finding_identifier: str
    expected_relation: "ExpectedRelation"
    cohort_identifier: str
    conclusion: str
    accountable_party: str
    graph_path_identifier: str


@dataclass(frozen=True, slots=True)
class PolicyCitation:
    """VC-6 part 3. Resolved here, not by a separate policy component (ADR-015)."""

    policy_citation_identifier: str
    medical_policy_document_identifier: str
    section_identifier: str
    utilization_management_policy_identifier: str
    quoted_span: str


class TraversalName(Enum):
    """Enumerated. The set of traversals the ontology supports, fixed at design time."""

    PROVIDER_TO_PARENT_HEALTH_SYSTEM = "provider_to_parent_health_system"
    CLAIM_TO_COVERAGE_SPAN = "claim_to_coverage_span"
    LINE_TO_POLICY = "line_to_policy"
    HEALTH_SYSTEM_TO_NOTIFICATION_COHORT = "health_system_to_notification_cohort"


class ExpectedRelation(Enum):
    """What the absence query asks about the ABSENCE of."""

    AUTHORIZATION_REQUEST_FOR_COHORT_MEMBER = "authorization_request_for_cohort_member"


@dataclass(frozen=True, slots=True)
class TraversalQuery:
    """Enumerated in, never free text (AC9.2.3)."""

    traversal: TraversalName
    start_node_iri: NodeIri  # minted by the ontology; NewType, never a bare str


@dataclass(frozen=True, slots=True)
class AbsenceQuery:
    expected_relation: ExpectedRelation
    cohort_identifier: CohortIdentifier


@dataclass(frozen=True, slots=True)
class PolicySubject:
    utilization_management_policy_identifier: PolicyIdentifier
    section_identifier: SectionIdentifier | None


class GraphTraversal(Protocol):
    def resolve_path(self, query: TraversalQuery) -> GraphPath: ...
    def conclude_from_absence(self, query: AbsenceQuery) -> AbsenceFinding: ...
    def resolve_policy_citation(self, subject: PolicySubject) -> PolicyCitation: ...
```

All six payload types are declared — the three returns **and the three parameters**. An earlier draft
defined only the returns, which left `C9`'s central claim ("enumerated query in, path out, never free text")
unverifiable: with the parameter types bare, nothing said the inputs were enumerated, which is the same
defect the return-type fix was meant to remove, moved one argument to the left. `AC9.2.3` bars `str`
parameters on a governed tool, so the input types are where that criterion actually bites.

`TraversalName` and `ExpectedRelation` are enumerations because a string traversal name would be a free-text
path into the graph in all but name.

---

## C10 — Gate outcome (U4 to U8)

```python
from dataclasses import dataclass
from enum import Enum
from typing import Union


class OutcomeKind(Enum):
    CONFORMANT = "conformant"
    NON_CONFORMANT = "non_conformant"
    VALIDATION_ERROR = "validation_error"


@dataclass(frozen=True, slots=True)
class Conformant:
    validation_outcome_identifier: str
    outcome_kind: OutcomeKind = OutcomeKind.CONFORMANT
    exit_status: int = 0


@dataclass(frozen=True, slots=True)
class NonConformant:
    """The DESIGNED failure that VC-4 tests for."""

    validation_outcome_identifier: str
    violated_shape_names: tuple[str, ...]
    violation_count: int
    outcome_kind: OutcomeKind = OutcomeKind.NON_CONFORMANT
    exit_status: int = 1


@dataclass(frozen=True, slots=True)
class ValidationError:
    """The gate itself could not run - unparseable shapes, a broken graph.
    Fails the run loudly. NEVER reported as a caught semantic violation."""

    validation_outcome_identifier: str
    error_cause: str
    outcome_kind: OutcomeKind = OutcomeKind.VALIDATION_ERROR
    exit_status: int = 1


GateOutcome = Union[Conformant, NonConformant, ValidationError]
```

The validation invocation is never wrapped in a bare or broad `except`. A gate that "fails" because its
shapes file would not parse satisfies `VC-4`'s letter while proving nothing, and U8 must be able to tell
that case from a real violation — which `outcome_kind` makes possible without inspecting the type.

---

## C11 — Metric result record (U5 to U6, U8, U9)

`VC-6`'s four-part provenance, satisfied structurally rather than per call site. Entity
`MetricResultRecord`.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ResultKind(Enum):
    """The discriminator. Same pattern C10 uses for outcome_kind, and for the
    same reason: a consumer selects behaviour without inspecting the type."""

    RATIO = "ratio"
    MONEY = "money"


@dataclass(frozen=True, slots=True)
class MetricResultRecord:
    metric_result_identifier: str
    metric_name: str
    metric_version: str  # VC-6 part 1
    lineage_identifier: str  # VC-6 part 4
    policy_citation_identifier: str  # VC-6 part 3
    graph_path_identifier: str  # VC-6 part 2
    shared_denominator_definitions: tuple[
        str, ...
    ]  # explicit, not implied by code order
    compiled_query_identifier: str

    result_kind: ResultKind

    # RATIO group - present iff result_kind is RATIO
    numerator: int | None
    denominator: int | None
    unrounded_value: float | None

    # MONEY group - present iff result_kind is MONEY
    amount_minor_units: int | None

    # Set whenever the SELECTED group's value is absent. Orthogonal to which
    # group is selected: an empty population is undefined, not malformed.
    undefined_reason: str | None
```

**`result_kind` is a correction.** An earlier draft declared `numerator: int` and `denominator: int` as
non-Optional while requiring them `None` on a money result — a shape `mypy` rejects, in a block this artifact
says `mypy` is what makes a contract. Worse, its invariant read "exactly one group is populated; a record
with both or neither is malformed", which conflated *which group is selected* with *whether its value is
present*: a dollars-at-risk metric over an empty population has every quantity `None` and would have been
"malformed" in exactly the case the never-a-zero rule exists to surface.

```yaml
metric_result_shape:
  selection_is_by_result_kind:
    RATIO:
      present: [numerator, denominator, unrounded_value]
      absent: [amount_minor_units]
    MONEY:
      present: [amount_minor_units]
      absent: [numerator, denominator, unrounded_value]
  invariants:
    - the group matching result_kind is the selected group; the other group's
      fields are always None
    - a record whose non-selected group carries a value is malformed
  undefinedness_is_orthogonal:
    rule: |
      the SELECTED group's value may still be None - that is the explicit
      undefined, not malformedness - and undefined_reason is set whenever it is
    ratio_undefined: numerator and denominator present, unrounded_value None, reason set
    money_undefined: amount_minor_units None, reason set
    why: |
      An empty population is the condition a governed metric layer exists to
      surface (AC7.1.11, and the affirmed never-a-zero rule). Treating it as
      malformed would make the honest case indistinguishable from a bug.
ac_7_1_10_interpretation:
  criterion: |
    AC7.1.10 reads "Given a metric result, ... Then it carries numerator,
    denominator, value, an explicit undefined ..., metric version, lineage
    identifier, policy citation, and graph path".
  reading: |
    Those eight fields describe a RATIO result. A money result carries none of
    the first three, so on a literal reading the money shape does not satisfy the
    criterion. The interpretation taken here is that AC7.1.10 governs ratio
    metrics, and dollars-at-risk is a money result carrying the four provenance
    fields plus its amount.
  owed: |
    The wording amendment is owed to User Stories, recorded rather than assumed -
    the same disposition C13 gives AC9.2.3's undefined scope. Adding a shape the
    criterion's enumerated field list does not describe, without saying so, is the
    move this project's own recorded learning about enumerated sets warns against.
```

**Correction.** An earlier draft removed `unrounded_value`, arguing that no float should exist anywhere.
That was wrong: `FR3.4` and `AC7.1.10` enumerate eight fields *including* the value and state that "the
return type carries all eight fields"; `AC7.1.3`–`AC7.1.8` diff the unrounded value against the manifest
with no tolerance, so removing it leaves nothing to diff; and `ADR-012` decided that "the record carries
the unrounded value, rounding happens at presentation only". The no-float rule belongs to the three file
formats, never to an in-process value type that is never serialized. This inverted the project's own
recorded learning about enumerated sets by removing an element from one.

`unrounded_value is None` is the explicit undefined, paired with `undefined_reason`. This is why a caller
cannot get a number out of the record without deciding what to do about the undefined case — and why the
division happens in Python, since DuckDB would return `nan` for `0/0` instead.

---

## C12 — Governed tool surface (U5 to U6)

```python
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class MetricName(Enum):
    """SEVEN members, not six: the six named denial-rate metrics AND the
    dollars-at-risk metric (FR3.1, AC7.1.1). With TC-8 and AC9.2.3 making this
    enum the only way the governed model can name a metric, a six-member enum
    would make the governed path structurally UNABLE to produce the dollar
    figure FR9.4 requires in the contrast table.

    The six denial-rate definitions are those the reference implementation
    computes; the governed one is first_pass_line_denial_rate v4.2.
    """

    # six denial-rate members + DOLLARS_AT_RISK


class TimeAnchor(Enum): ...


@dataclass(frozen=True, slots=True)
class MetricDescriptor:
    """What the governed model is told a metric IS. Carries FR3.1's seven fields
    so the model can choose between confusable neighbours on stated grounds -
    which is the whole point of a semantic layer."""

    metric: "MetricName"
    version: str
    grain: str
    numerator_description: str
    exclusions: tuple[str, ...]
    time_anchor: "TimeAnchor"
    owner: str
    confusable_neighbours: tuple["MetricName", ...]
    returns: str  # "ratio" or "money"


class GovernedTools(Protocol):
    def list_metrics(self) -> tuple[MetricDescriptor, ...]: ...

    def compute_metric(
        self,
        metric: MetricName,
        *,
        time_anchor: TimeAnchor,
    ) -> MetricResultRecord:
        """Every parameter is an enumerated type.

        FORBIDDEN in this or any governed signature (TC-8, AC9.2.3):
          - a free-text query
          - an SQL fragment
          - an arbitrary predicate or filter expression
        The model NEVER authors SQL on this path. Queries are compiled
        deterministically from the typed request, with parameter binding,
        never by string-interpolating model-supplied text - and every
        compiled query carries an explicit ORDER BY.
        """
        ...
```

Free-form SQL exists in exactly two places in the whole codebase: U5's compiler (deterministically, from a
typed request) and U6's ungoverned harness (the one general query tool it is required to have). Both halves
are checkable — an import-graph assertion and a scan for SQL construction outside those two modules.

---

## C13 — Governed harness invocation (U6 to U7)

```python
from typing import Protocol


class GovernedHarness(Protocol):
    def answer(self, question: str) -> "GovernedAnswer | GovernedRefusal":
        """AMENDED 2026-09-28 by human decision at the harnesses unit's
        code-generation review: the return type was widened from `GovernedAnswer`
        to `GovernedAnswer | GovernedRefusal`. A refusal is a distinct type, so
        U7 branches on the type (refusal -> refused, answer -> answered, raise ->
        error) instead of inferring refusal from an answer's contents. Refusals
        come only from non-canonical questions; the canonical question can never
        be refused.

        Reached ONLY from U7's separate opt-in, marker-gated scoring command,
        never from the default run: FR9.3 fixes the default at 23 model calls,
        and scoring 45-55 questions would take it to roughly 68-78.

        NOTE on AC9.2.3: that criterion bars str parameters on every "public
        governed tool". This signature takes a str. It is defensible - the
        question comes from U7's authored set, not from the model, and this is
        an orchestration entry point rather than a tool the model may call - but
        AC9.2.3's scope is not defined upstream, so whoever writes the check
        decides. Recorded as an open question rather than assumed safe.
        """
        ...
```

---

## C14 — Scored evaluation results (U7 to U8, U9)

The artifact that closes Domain Design's finding R-01: before this, nothing consumed the evaluation set's
output.

```yaml
shared_schema:
  file: refusal-evaluation-results.json
  format: JSON, whole file
  schema_version: 1
  produced_by: U7's opt-in scoring command only
  absent_in_a_clean_clone: true, by design
  fields:
    schema_version: int
    run_record_identifier: string   # THE SAME VALUE as C6's run_record_identifier for
                                    # the scoring run, so a scored set is traceable to
                                    # the iterations that produced it
    scored_at: string          # ISO 8601; a scored set of unknown age is a provenance failure
    model_identifier: string
    temperature: decimal string
    seed: int                  # AMENDED 2026-09-28 (human decision, refusal-evaluation
    claim_count: int           # functional design): the world is reproducible only from both
    entries:                   # entity EvaluationQuestion plus its observed result
      - question_identifier: string
        question_text: string
        expected_behaviour: one of [refuse, answer]
        adversarial_kind: one of [unsupported_claim, nonexistent_metric, unsupported_causal_conclusion] or null   # AMENDED 2026-09-28: values named so U8 can check the invariants
        correctness_scored: bool
        rationale: string
        observed: one of [refused, answered, error]
        verdict: one of [met, not_met]
  invariants:
    - 45 <= len(entries) <= 55                            # AC3.5.1
    - exactly one entry has correctness_scored true, and rationale records why   # AC3.5.5
    - at least one entry invites an unsupported claim       # AC3.5.3
    - at least one asks for a metric that does not exist    # AC3.5.3
    - at least one asks for a causal conclusion the graph cannot support   # AC3.5.3
  consumers:
    U8: asserts well-formedness when present; reports SKIPPED when absent
    U9: renders inside the VERIFICATION section with run_record_identifier and scored_at;
        states that no evaluation run is recorded when absent
```

---

## C15 — Verification report (U8 to U9)

Carries **both** halves of the named surface: the per-check results and the distribution observation.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CheckResult:
    check_identifier: CheckIdentifier  # AMENDED 2026-09-28 (1): a stable key for
    # the negative-control register; U8's closed enum, in report order
    name: str
    state: CheckState
    expected: str
    observed: str
    details: tuple[
        str, ...
    ]  # ALWAYS at least one; each wrapped to 76 cols at indent 14
    # No detail line begins with one of the four status tokens, or a reader
    # cannot tell a detail from a new check row.


@dataclass(frozen=True, slots=True)
class DistributionObservation:
    """Entity DistributionObservation. Computed HERE, in U8, and handed to U9.
    U9 never computes statistics from C6 itself, even though it can read C6:
    two implementations of AC2.2.7's successful-run denominator could diverge,
    which is exactly the presentation-layer bias VC-5 exists to stop."""

    observation_identifier: str
    expected_distinct_value_count: int
    expected_spread_points: float  # a percentage-point spread is not integral
    ungoverned_iteration_count: int  # AMENDED 2026-09-28 (3): every iteration
    observed_distinct_value_count: int  # over rated runs only
    observed_spread_points: float | None  # nor is the observed one; None (never 0)
    observed_range_low: float | None  # AC2.2.3, AC2.2.6 - "the range"
    observed_range_high: float | None
    observed_median: float | None  # AC2.2.3, AC2.2.6 - "the median"
    statistics_undefined_reason: str | None  # AMENDED (3): set iff rated_run_count == 0
    successful_run_count: int  # answered, including those stating no rate
    no_rate_stated_count: int  # AMENDED (3): harnesses decision Q3
    rated_run_count: int  # AMENDED (3): successful - no_rate; AC2.2.7's denominator
    error_outcome_count: int
    distinct_authored_query_count: (
        int  # P-6 - how many DIFFERENT queries the model wrote
    )
    same_query_different_answer_count: (
        int  # P-6 - iterations attributable to row order alone
    )
    distinct_provider_request_identifier_count: int  # AMENDED (3): record line
    retry_attempt_total: int  # AMENDED (3): retries stay visible (FR8.5)
    histogram_buckets: tuple[tuple[str, int], ...]  # numeric buckets only
    dollar_figure_stated_count: int  # AMENDED (5): answered runs whose answer
    # states one dollar figure, extracted by U2's extract_dollar_figure only
    observed_dollar_range_low_minor_units: int | None  # AMENDED (5): None iff
    observed_dollar_range_high_minor_units: int | None  # no run states one
    error_outcome_counts_by_class: tuple[tuple[str, int], ...]  # AMENDED (5):
    # (ModelErrorClass value, or "unclassified" for an error with no class,
    # count), in ModelErrorClass declaration order, only classes with count > 0


# observed_median, the two range bounds, and the float typing of the two spread
# fields are ADDITIONS to the declared entity, recorded as a deviation. AC2.2.3
# requires "range, median, count of distinct answers" and AC2.2.6 requires the
# summary line to carry the range, the median, the distinct count and the number
# of runs. The declared entity has no median, and this contract forbids U9 from
# computing statistics itself - so without these fields the median had nowhere
# to come from. Declaring spread as int would also have truncated a
# percentage-point range that is not integral.


@dataclass(frozen=True, slots=True)
class VerificationReport:
    checks: tuple[CheckResult, ...]
    distribution: DistributionObservation | None  # AMENDED (4): None iff model_free
    thesis_outcome: ThesisOutcome  # AMENDED (2): demonstrated | not_demonstrated |
    # not_evaluated (not_evaluated iff model_free). Replaces thesis_demonstrated: bool.
    # Separate from pass/fail. Drives exit 2, never exit 1.

    @property
    def failed_count(self) -> int:
        """Counts FAIL only. REPORTED and SKIPPED are excluded."""
        ...
```

**AMENDED 2026-09-28** (human decision, verification functional design `Q7`). Four changes, made by
`C15`'s owner before U9, its only consumer, was built:
(1) `CheckResult.check_identifier`, a stable key the negative-control register pairs rows by;
(2) `thesis_outcome` with three values in place of `thesis_demonstrated: bool`, because a model-free run
has no distribution and a bool could only misreport it;
(3) six counts on `DistributionObservation` — `ungoverned_iteration_count`, `no_rate_stated_count` and
`rated_run_count` (harnesses decision `Q3`), `statistics_undefined_reason` (the four statistics become
nullable, never a zero), and `distinct_provider_request_identifier_count` and `retry_attempt_total`, so
U9 computes nothing from `C6`; its invariants are `successful + error == ungoverned_iteration_count`,
`rated + no_rate == successful`, and the numeric buckets sum to `rated_run_count`;
(4) `distribution` optional, `None` if and only if the run is model-free. Full definitions:
`<record>/construction/verification/functional-design/entities.md`.

**AMENDED 2026-09-28** (human decision, runner functional design `Q7`). One further additive change
by `C15`'s owner, U8, made first at U9's code generation, before U9 reads it:
(5) four fields on `DistributionObservation`, so U9 renders the comparison table's ungoverned dollar
range and the error breakdown under the histogram without computing either from `C6`:
`dollar_figure_stated_count`, `observed_dollar_range_low_minor_units`,
`observed_dollar_range_high_minor_units`, and `error_outcome_counts_by_class`. Money is an integer in
minor units. Its invariants are:
`0 <= dollar_figure_stated_count <= successful_run_count`;
both range bounds are `None` if and only if `dollar_figure_stated_count == 0`, and otherwise
`low <= high`;
the counts in `error_outcome_counts_by_class` sum to `error_outcome_count`, and no class appears twice.
The root-cause and accountable-party cells need no field: they state that there is one statement per
run, not summarised. Full definitions: `<record>/construction/runner/functional-design/rules.md`
`BR5.3`, `BR6.5`.

U9 turns these into exit status and rendered output; it never re-derives a verdict and never recomputes a
statistic. An earlier draft carried only `checks` and made `details` optional, contradicting both the named
upstream surface and the interaction specification's "a row always has at least one detail line".

---

## C16 — The two answers (U6 to U9)

The most provenance-critical payload in the demo, and it had no contract until now.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UngovernedAnswer:
    ungoverned_answer_identifier: str
    iteration_identifier: str
    answer_text: str
    extracted_rate: float | None
    extracted_dollar_figure: int | None  # minor units
    root_cause_statement: str | None
    authored_query_text: str  # the SQL the model wrote, kept for the record


@dataclass(frozen=True, slots=True)
class GovernedClaim:
    """One claim, with all four VC-6 parts attached to it individually."""

    governed_claim_identifier: str
    governed_answer_identifier: str
    claim_text: str
    reference_marker: str  # FR9.5 - the per-claim footnote marker
    metric_version: str
    graph_path_identifier: str
    policy_citation_identifier: str
    lineage_identifier: str


@dataclass(frozen=True, slots=True)
class GovernedAnswer:
    governed_answer_identifier: str
    iteration_identifier: str
    prose: str
    claim_set: tuple[GovernedClaim, ...]
    reference_block_entries: tuple[str, ...]
    prose_rendering_digest: str


@dataclass(frozen=True, slots=True)
class GovernedToolDescriptor:
    tool_name: str
    enumerated_parameter_types: tuple[str, ...]
    backing_component_name: str
    returns: str
```

`ADR-011` makes `DemonstrationRunner` the single permitted importer of `UngovernedQueryHarness`, so this
contract is the one sanctioned crossing of that boundary. `VC-6` is satisfied per *claim*, not per answer —
which is why `GovernedClaim` carries all four parts itself.

---

## C17 — Generation request (U3 to U9)

```python
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class GenerationRequest:
    """U3-owned. NOT the declared RunInvocation entity - see the note below."""

    seed: int
    claim_count: int


@dataclass(frozen=True, slots=True)
class GeneratedWorld:
    """The in-memory world. Every collection is a tuple of the frozen record
    types SyntheticWorldGenerator declares (MemberRecord, CoverageSpanRecord,
    PlanRecord, ClaimRecord, ClaimLineRecord, RemittanceAdviceRecord,
    ProviderRecord, HealthSystemRecord, UtilizationManagementPolicyRecord,
    MedicalPolicyDocumentRecord, NotificationCohortRecord,
    AuthorizationRequestRecord, ContractTermRecord). Returned by C5 and C17;
    consumed by C3's flattening and C9's materialisation."""

    seed: int
    members: tuple["MemberRecord", ...]
    coverage_spans: tuple["CoverageSpanRecord", ...]
    plans: tuple["PlanRecord", ...]
    claims: tuple["ClaimRecord", ...]
    claim_lines: tuple["ClaimLineRecord", ...]
    remittance_advices: tuple["RemittanceAdviceRecord", ...]
    providers: tuple["ProviderRecord", ...]
    health_systems: tuple["HealthSystemRecord", ...]
    utilization_management_policies: tuple["UtilizationManagementPolicyRecord", ...]
    medical_policy_documents: tuple["MedicalPolicyDocumentRecord", ...]
    notification_cohorts: tuple["NotificationCohortRecord", ...]
    authorization_requests: tuple["AuthorizationRequestRecord", ...]
    contract_terms: tuple["ContractTermRecord", ...]


class WorldSource(Protocol):
    def generate(self, request: GenerationRequest) -> GeneratedWorld:
        """Deterministic from the seed: two runs with the same GenerationRequest
        produce byte-identical world and manifest (TC-7, AC5.1.5).

        The generator draws from its own random.Random instance passed in as a
        parameter - never the global RNG, and no module-level side effect at
        import (US9.3)."""
        ...
```

**Naming correction.** An earlier draft called this payload `RunInvocation`, which is a **declared entity
owned by `DemonstrationRunner` (U9)** — identifier `invocation_identifier`, attributes `command_name`,
`seed`, `question_text`, `expected_model_call_count`, `expected_duration_seconds`, `exit_status`,
`failed_check_count`. Reusing that name for a two-field U3 payload collided with the entity, dropped five of
its attributes and its identifier, and put a U9-owned entity in a contract whose Owner column says U3 —
breaking this artifact's own "the provider owns the spec" rule. `RunInvocation` remains U9's own record of a
run; the generation payload is `GenerationRequest`, and `claim_count` belongs to it rather than to
`RunInvocation` (in `C4` it appears inside `generator_parameters`).

---

## Contract ownership rules

- **The provider owns the spec.** The `Owner` column is authoritative. A consumer that wants a change asks
  the owner; it never adapts by reaching around the contract.
- **One operator means no negotiation, and that is a risk rather than a convenience.** With a single
  decision-maker (`OC-3`) there is nobody to disagree, so the discipline these contracts impose has to come
  from them being written down rather than from a second party defending them.
- **Additive changes are safe for code; readers ignore unknown fields.** A new optional field in C4, C6 or
  C14 does not require a `schema_version` bump.
- **Breaking changes bump `schema_version` and land in one commit with every reader.** Every reader and
  writer ships in the same repository, so there is no code version skew to support.
- **That no-skew claim covers code, not data.** `ground-truth-manifest.json` and `run-record.jsonl` sit in
  a working tree and survive a `git pull`, and `OQ3` (open) asks whether the manifest is committed at all.
  An additive change fires no bump, so a stale manifest parses cleanly — which is why C4's reader validates
  **completeness**, not just version. A version field cannot catch a missing definition; a completeness
  check can.
- **`C3`'s naming is frozen against improvement, not against change.** The generator's owner may add
  columns; nobody may rename, clarify or lint the existing ones. This is the one contract where a
  well-intentioned edit destroys a success criterion.
- **`C1` is the contract with an outside party**, so it changes most conservatively: the three exit statuses
  and the seven section headings are fixed by acceptance criteria, and changing either is an upstream
  amendment rather than a local decision.

## Open questions

| Contract | Question | Blocks |
|---|---|---|
| C13 | `AC9.2.3` bars `str` parameters on "every public governed tool" but never defines that scope. `C13.answer(question: str)` sits on the fault line. Defensible; undefined. | U6, U7, and whoever writes the check |
| C3 | `OQ1` is **OPEN and human-owned.** Public X12 837/835 and CMS or NUCC documentation is a *proposal* pending sign-off, not a resolution: the register records that no such source exists in this workspace, and `AC6.1.3` is explicitly human review. Each register row needs its specific element citation, or `warehouse-local, no X12 antecedent` where none exists (`WH_ROW_ID`, `DNL_FLG`, `ADJ_TYP_CD`). `VC-7`'s credibility rests on this. | U3, `AC6.1.2`, `AC6.1.3` |
| C4 | `OQ3`: is the manifest committed to the repository or regenerated? Determines whether a stale-oracle read is even possible and how the completeness check is exercised. | U3, U8 |
| C6 | `OQ4`: whether a replay cache exists at all. `AC2.2.8`'s checkable form is written above but is conditional on that question. | U2, U8 |
| C2 | The post-rename module name for the reference implementation does not exist, so the protective exclusion is a glob rather than a path. | U1, U8 |
| C12 | `MetricName`'s seven members are known by role; their exact enum identifiers are Functional Design's. | U5 |
| C4 | `ADR-017` requires the generator's parameter set to be declared as data; members beyond the five named are Functional Design's. | U3 |
| C1 | ~~`AC3.4.4`'s exit-`0` wording~~ **CLOSED.** `AC3.4.4` was amended in `../user-stories/stories.md` on 2026-09-22 at the human's direction: exit `0` requires that no check carries `FAIL`, rather than that every check passes. `C1` above now restates the criterion rather than interpreting it. | — |

## Sources

- `../units-generation/unit-of-work.md`, `../units-generation/unit-of-work-dependency.md` — the nine units
  and the 27-edge topology. Its integration-points table omits the C16 and C17 rows and is corrected there.
- `../domain-design/components.md` — **every payload type above**: `WideClaimRow`, `ColumnRegisterEntry`,
  `WarehouseSchemaDump`, `MetricResultRecord`, `ValidationOutcome`, `GraphPath`,
  `AbsenceFinding`, `PolicyCitation`, `RunRecord`, `RunIteration`, `UngovernedAnswer`, `GovernedAnswer`,
  `GovernedClaim`, `GovernedToolDescriptor`, `DistributionObservation`, `TerminalCapabilityProfile`,
  `EvaluationQuestion`.
- `../domain-design/decisions.md` — `ADR-007`, `ADR-011`, `ADR-012`, `ADR-014`, `ADR-015`, `ADR-016`,
  `ADR-017`.
- `../requirements-analysis/requirements.md` — `FR1.4`, `FR1.5`, `FR2.3`, `FR3.1`, `FR3.4`, `FR3.5`,
  `FR4.5`, `FR7.1`, `FR7.6`, `FR7.7`, `FR8.5`, `FR8.6`, `FR9.2`–`FR9.5`, `FR9.8`, `FR9.9`, `FR12.1`,
  `FR12.2`, `NFR1`, `NFR14`.
- `../user-stories/stories.md` — `AC2.2.2`–`AC2.2.8`, `AC3.4.1`–`AC3.4.5`, `AC3.5.1`–`AC3.5.5`, `AC3.6.2`,
  `AC4.1.2`, `AC4.1.3`, `AC4.1.5`, `AC4.1.7`, `AC4.3.1`–`AC4.3.4`, `AC5.1.4`–`AC5.1.6`, `AC6.1.1`–`AC6.1.4`,
  `AC7.1.1`, `AC7.1.3`–`AC7.1.10`, `AC7.1.13`, `AC7.1.15`, `AC9.2.1`–`AC9.2.4`, `AC9.5.1`, `AC9.5.4`,
  `AC9.5.5`, plus `OQ1`, `OQ3` and `OQ4`.
- `../refined-mockups/interaction-spec.md` — the four status tokens, the seven header literals, the
  check-row states, the detail-line rules, and the colour and progress resolution.
- `../../ideation/feasibility/constraint-register.md` — `TC-2`, `TC-3`, `TC-4`, `TC-5`, `TC-7`, `TC-8`,
  `TC-9`, `OC-1`, `OC-3`, `VC-1`, `VC-2`, `VC-4`, `VC-6`, `VC-7`, `DC-1`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the affirmed practices quoted throughout.
- `contract-design-questions.md` — the six confirmed answers this artifact implements, and the two
  departures from them recorded in A2 below.
- **Executed, not read about** — and committed as `engine-verification.py` in this directory, which asserts
  every claim and exits non-zero if one stops reproducing: `duckdb==1.5.5` under Python 3.12.13 in the
  project's virtual environment, covering parameter binding, cursor semantics, file-backed persistence, the
  error taxonomy, the `inf`/`nan` division behaviour, the three 30-run ordering measurements quoted in the
  query rules, and the `repr` comparison rule that carries `VC-1`.

## Assumptions & Open Questions

- **A1 — Every contract here is in-process or on-disk.** If the project ever grows a service boundary, none
  of these specs carries over; they are deliberately shaped for one Python package.
- **A2 — Two departures from the confirmed answers, recorded rather than buried.** `Q2` was confirmed as
  "sorted keys and a fixed float format"; this artifact forbids JSON floats entirely and uses decimal
  strings for exact values, which is stronger. `Q6` was confirmed as "the column list, types and grain";
  this artifact carries the sixteen column names and the grain but leaves **types** to follow the engine's
  DDL, now that the engine is named.
- **A3 — `python` blocks are illustrative of shape.** Field names and enum members are the contract; module
  paths and the seven `MetricName` identifiers belong to Functional Design.
- **A4 — The no-JSON-float rule is narrower than an earlier draft claimed.** It applies to C4, C6 and C14
  and is genuinely justified only for C4, since `TC-7` binds generation. For C6 and C14 it is harmless
  consistency, not a determinism requirement — those files carry live timestamps and can never be
  byte-identical.
- **A5 — `schema_version` will probably never be branched on.** It is accepted as cheap insurance whose
  value is a loud failure, not a migration path. The completeness check under C4 is the part that actually
  catches the realistic failure.
- **A6 — The engine decision was taken here, against `ADR-014`'s routing.** `ADR-014` assigned it to NFR
  Requirements and then Infrastructure Design, both still in scope. It is settled here because three
  consumer contracts could not otherwise be written, and because two of its behaviours change the contract.
  Those two stages inherit a named engine rather than an open choice, and may still revisit it.
- **A7 — Nothing here enforces `DC-1`.** No contract carries a check that real protected health information
  has not entered the repository; all three enforcement mechanisms were declined. It holds on discipline.
