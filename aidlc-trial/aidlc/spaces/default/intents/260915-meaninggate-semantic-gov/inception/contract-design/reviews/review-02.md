**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

**Verdict:** NOT-READY

Third advisory pass over `contract-summary`, plus the new `engine-verification.py`. **All 20 findings from
the previous pass are fixed**, including the four that lived in upstream artifacts — `FR4.2` and `NFR5` now
read ±1, the integration-points warehouse row reads three consumers with the column count removed, and all
seven `UNDECIDED` engine references in `components.md` resolve to `duckdb 1.5.5` with both query rules marked
engine-independent. The YAML still parses and all 20 components are intact, checked mechanically.

Sixteen new findings: six Major, ten Minor. Three of the Majors are one-line fixes. One is substantive and
bears on the demonstration's central claim.

### Major

`P-1` — the two-group shape on `MetricResultRecord` is unsound from two directions. `numerator: int` and
`denominator: int` are non-Optional while the money shape requires them `None`, so `mypy` — which the
artifact names as what makes a `python` block a contract — rejects the construction. And the invariant
"exactly one group is populated" conflates *which group is selected* with *whether its value is present*: a
dollars-at-risk metric over an empty population has every field `None` and is therefore "malformed" in
precisely the case the never-a-zero rule exists to surface. Fix with a `result_kind` discriminator, exactly
as `C10` uses `outcome_kind`, or a union of two result types. Also `AC7.1.10` enumerates fields a money
result does not carry, so the interpretation needs stating and the wording amendment recording — the same
treatment `C13` gives `AC9.2.3`.

`P-2` — the `repr` rule is implementable and sufficient, with one gap: `C4.definitions[].unrounded_value` is
unconditional `string` while `C11` allows `None`. A zero-denominator definition is unrepresentable in the
manifest and `repr(n/0)` raises. Mirror `C11`, define the diff for the undefined case, make
`unrounded_value == repr(numerator / denominator)` a checkable on-read invariant rather than prose, and state
that `governed_denial_rate` is compared by the same canonical rule rather than merely stored.

`P-3` — the `repr` rule's own evidence is narrated, not committed. The six-rate and 995-quotient
verification appears nowhere in the artifact and nothing re-checks it, which is exactly the objection `m-H`
made about the engine paragraph. It is a five-line property test and belongs in `engine-verification.py`.
The most load-bearing new rule is currently the least re-checkable.

`P-4` — `invariants_of_a_COMPLETED_run` are wrong for two of the three commands. A completed `scoring_run`
makes 45–55 governed iterations and no ungoverned ones; a completed `model_free` run makes none at all. The
real discriminator is the command, not completion — and `RunRecord` carries no `command_name`, so a reader
cannot tell which invariant set applies. Add `command_name` to the header and scope both invariants to
`full_run`.

`P-5` — the open-questions table still records `OQ1` as "resolved in principle", contradicting the `C3` body
that now calls exactly that phrasing "an assertion dressed as a resolution". The body repair was right; the
table was not updated, and the table is what a downstream reader scans. Same propagation class as the miss
that lost C16 and C17.

`P-6` — **newly exposed, and it touches the demonstration's central claim.** The ungoverned harness's SQL
carries no `ORDER BY`, correctly so. But combined with the newly measured instability, an ungoverned
`GROUP BY` answer can differ between iterations for a reason that is neither the model nor the semantics.
That bears on `TC-5` ("any divergence is attributable to semantics rather than to the model"), on `NFR7`'s
distinct-value expectation, which engine noise can help satisfy, and on `VC-7`'s insistence that the failure
be evidence rather than artifact. The honest handling is not suppression — the noise is real and is part of
what ungoverned access means — but separability: `UngovernedAnswer.authored_query_text` is already recorded,
so the distribution report can state whether distinct answers came from distinct queries or from one query
returning different rows.

### Minor

`p-a` a duplicate `error_class` key in `C6.run_iteration`, introduced by the `m-D` repair — PyYAML tolerates
it silently. `p-b` `mode: embedded, file-backed` is unverified, since `duckdb.connect()` with no path is
in-memory; install-time facts should be labelled as such. `p-c` the ordering assertion is `> 1`, so the
recorded 21–22 is unasserted, and `one_wide_table_mixed_grain` has no `check()`. `p-d` nothing runs the
verification script. `p-e` `GraphPath.traversal_name` and `AbsenceFinding.expected_relation` are still bare
`str` three lines from the argument for enumerating them. `p-f` `ToolCall` is a new undefined type
introduced inside the fix for undefined types. `p-g` `C12`'s block uses `@dataclass` without importing it.
`p-h` the deviation ledger covers modified entities but not the twelve genuinely new types, and lists one
conformance as a deviation. `p-i` stale present tense in three places about the upstream table. `p-j`
`GeneratedWorld` is declared with an ellipsis while its docstring names thirteen record types.

### On the verification script

It substantially closes `m-H`: version pin, `apilevel`/`paramstyle`, both binding styles, the injection
probe with a table-survival check, cursor semantics, `count()=0` against `sum()`/`avg()=NULL`, `1/0=inf` and
`0/0=nan` via the correct `x != x` test, ordering instability at the project's own shape, stability with a
total `ORDER BY`, exact integer `SUM`, and the three-way error taxonomy. Failure collection means one broken
claim does not mask the rest, and it exits non-zero. Real evidence rather than a paragraph. Unbacked
remainders are `p-b`, `p-c` and `P-3`, of which `P-3` matters most because it carries `VC-1`.

### Re-verified clean

Every pass-2 repair survived: `N-3`'s permitted-aggregate lists and the `BIGINT` money pinning; `N-4`'s
unique-key requirement, totality test and negative control; `N-5`'s median and range bounds; `N-6`'s
`GenerationRequest` rename with `RunInvocation` left to U9; `N-7`'s six declared `C9` types and
`MetricDescriptor`'s seven `FR3.1` fields; `N-8`'s eight declared manifest attributes under their declared
names with the seed-derived logical time; `N-9`'s terminal completion record; `N-10`'s reverted `OQ1` body;
and all seven applied Minors. Contract arithmetic still consistent at 17. Every previously-clean item
re-verified intact, including `C1`'s exit register against the amended `AC3.4.4`, `C3`'s eighty-column
correction and reverse-unreachability invariant, `C16`'s per-claim provenance, and `A7`'s honest `DC-1`
position. Every `python` block is syntactically valid and every `yaml` block loads, the one duplicate key
aside.
