**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

**Verdict:** NOT-READY

Second advisory pass over `contract-summary`, against the rewritten 1,058-line artifact carrying seventeen
contracts. The reviewer re-verified every repair from the first pass against `components.md`,
`requirements.md`, `stories.md`, `decisions.md`, `interaction-spec.md`, `constraint-register.md` and both
`units-generation` files.

**All 21 findings from the first pass were genuinely acted on and none of the repairs missed the point.**
Rewriting against the declared entities rather than patching was confirmed as the right call: fourteen
payload types now match their declarations field for field. The new findings are almost all *consequences of
the repairs* or gaps the repairs exposed, not regressions.

### The first pass in summary, all resolved and re-verified

Four Critical (the deleted `unrounded_value`; two uncontracted boundaries; three missing manifest values;
the fabricated engine-verification claim), nine Major (six-versus-seven metrics; the unevaluable run-record
invariants; the dropped distribution half; the unmapped startup exit; the in-process register leak; the
overstated consumer list; the misapplied float rationale; the undelivered column list; the data-versus-code
versioning hole) and eight Minor. Every one re-checked as fixed.

### New findings — one Critical

`N-1` — the no-tolerance diff now compares two representations of the same number without a canonical
rule. `C4` stores `unrounded_value` as a decimal string, `C11` as a `float`, and `AC7.1.3`–`AC7.1.8`
require an exact match with no tolerance. A truncated decimal expansion and a binary float are not exactly
comparable, so the criterion carrying `VC-1`'s correctness is currently unimplementable as written. One
canonical comparison must be stated: either diff the integers and derive identically on both sides, or
define the string as exactly `repr(numerator / denominator)` and compare `repr` to `repr`.

### New findings — eleven Major

`N-2` — `C11` has no money field, so the now-seven-member `MetricName` cannot deliver `DOLLARS_AT_RISK`;
dollars-at-risk is a sum, not a ratio, and `FR9.4` needs two dollar figures. Gap inherited from
`components.md` but made load-bearing by the M-1 repair.

`N-3` — the counts-only SQL rule is therefore incomplete: it forbids the `SUM` that dollars-at-risk
requires. Worse, `A2` defers money column types to the engine's DDL, so they may land as `DOUBLE`, and
floating addition is not associative — a `SUM` over a `DOUBLE` column is order-dependent, which is exactly
the instability just measured. `ORDER BY` fixes returned-row order, not aggregation order inside `SUM`.

`N-4` — the `ORDER BY` enforcement checks presence, not totality. The rule says "over a total ordering" but
the test asserts only that the keyword is present; ties under a low-cardinality key stay unordered, and the
measured case was six groups. Needs a uniqueness requirement on the ordering key set and a negative control.

`N-5` — `DistributionObservation` carries no median while `AC2.2.3` and `AC2.2.6` both require one, and the
M-3 repair simultaneously forbade U9 from computing statistics — so the median has nowhere to come from.
`observed_spread_points: int` also truncates a non-integral percentage-point range.

`N-6` — `C17` reuses the declared name `RunInvocation` for a different shape and a different owner. The
entity belongs to `DemonstrationRunner` (U9) with seven attributes; `C17` declares a two-field U3 payload,
which also violates this artifact's own provider-owns-the-spec rule. The one place the strict-fidelity claim
is false by construction.

`N-7` — six payload names remain undefined, and three are `C9`'s *parameter* types (`TraversalQuery`,
`AbsenceQuery`, `PolicySubject`). The m-4 repair defined `C9`'s return types and left its inputs bare, so
the "enumerated query in, never free text" guarantee is unverifiable — the same defect moved one argument
to the left. Also `GeneratedWorld`, `ModelResponse`, `MetricDescriptor`.

`N-8` — `C4` diverges from the declared `GroundTruthManifest` entity (renamed `dollars_at_risk`, dropped
`manifest_identifier`, `field_count` and `generated_at_logical_time`) while the artifact claims strict
fidelity, and the divergence is not recorded as a deviation the way `Q2` and `Q6` are. Dropping
`generated_at_logical_time` from the one file under `TC-7` invites a wall-clock field later. `C4` also never
says which of six per-definition rates is `FR1.4`'s singular "correct denial rate".

`N-9` — `C6`'s `completed_at` cannot be written to an append-only file, and
`count(iterations) == expected_model_call_count` is stated as a format invariant that a crashed run
necessarily violates — the very case JSONL was chosen to serve.

`N-10` — `OQ1` is recorded as "resolved in principle" by assertion. The register still records that no such
source exists in this workspace, nothing was read or executed to close it, and `AC6.1.3` is explicitly human
review owned by the human. Also unsatisfiable for `WH_ROW_ID`, `DNL_FLG` and `ADJ_TYP_CD`, which have no X12
antecedent.

`N-11` — the `VC-3` narrowing reached the constraint register but **not** `requirements.md` `FR4.2` and
`NFR5`, which still say 2 percentage points. `team.md` was routed through the learnings ritual correctly.

`N-12` — two upstream propagation gaps of the same class as the first pass's C-2 remain live: the
integration-points table's warehouse row still reads five consumers and "eighty columns", contradicting the
corrected A1 four sections below it; and `components.md` still records the engine as UNDECIDED in three
`external_dependencies` entries and three summary rows.

### New findings — eight Minor

`m-A` a miscited `AC4.1.3` on the startup-failure trigger; `m-B` `ValidationShape` listed among used types
but never used; `m-C` `carc_bag` regressed from string to int; `m-D` `error_class` added to a declared
entity without recording the deviation; `m-E` `TerminalCapabilityProfile` drops its declared
`profile_identifier`; `m-F` `C14` still uses `run_id`/`run_date` against the rewrite's `*_identifier`
convention and never links `run_id` to `C6`'s `run_record_identifier`; `m-G` `known_pins` lists five
unpinned packages directly beneath the pin-everything rule; `m-H` the DuckDB verification is prose with no
re-checkable artifact, which by this project's own standard should be a committed script or test.

### On the engine decision

Sound and honestly stated. `A6` says plainly that it was taken against `ADR-014`'s routing, gives the
reason, and leaves both downstream stages free to revisit. `ADR-014`'s own Alternatives Rejected had
declined `duckdb` only because the decision was assigned elsewhere, and flagged the wheel-availability
question that has now been answered — so the later stages inherit a resolved argument rather than an open
one. Two additions asked for: state that the `ORDER BY` and no-SQL-arithmetic rules are engine-independent
so a revisit cannot discard them as DuckDB trivia, and correct `components.md`'s UNDECIDED entries. The
reviewer could not independently re-verify the version or the measurements, having no network — which is why
`m-H` asks for the evidence to be committed rather than narrated.

### On C16 and C17

`C16` is correct and well-judged: all four payload types match their declarations, the edge matches the
component catalogue and the dependency block, `ADR-011`'s single-permitted-importer note is right, and
per-claim provenance is the correct reading of `VC-6` and `FR9.5`. `prose_rendering_digest` is an
unrequested aid to `VC-2`. `C17` has the right edge and the right determinism clause but the wrong payload
identity — see `N-6`.

### Re-verified clean after the rewrite

The seven section literals, token rendering, `C1`'s restatement of the amended `AC3.4.4` with `AC3.4.5`'s
precedence intact, `withheld_only_by: FAIL` against `AC3.6.2`, the new colour resolution against the
interaction specification's three inputs and four contexts, ASCII-only, `C7`'s error taxonomy, `C5`
unchanged, `C10`'s three distinguishable outcomes now carrying `ValidationOutcome`'s declared fields,
`C12`'s freedom from any free-text path, `C13`'s gating arithmetic and its newly recorded `AC9.2.3` scope
question, `C14`'s invariants, `C3`'s eighty-column correction and its sixteen column names and five register
fields and the reverse-direction unreachability invariant, `C4`'s completeness check, `C6`'s two-level
split, `C15`'s non-empty details and U8-side distribution, `C2`'s residual-obligation paragraph and the
`.gitignore` catch, A2's recorded departures, and `DC-1` still labelled unenforced.
