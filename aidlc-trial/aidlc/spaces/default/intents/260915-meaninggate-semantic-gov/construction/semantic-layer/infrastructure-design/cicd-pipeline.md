# Verification Checks — unit `semantic-layer`

This project has no deployment, no environment and no infrastructure to provision. This unit
adds one process, one read-only file handle and an in-memory graph. So this stage produces
the one thing it can produce honestly: **the check list Code Generation implements**.

**All three of this unit's components fail silently.** A wrong exclusion, an unsafe predicate
or a missing provenance field each yield a confident wrong number rather than an error. The
check list is therefore designed around one question per check: *what would make this fail?*
A check that cannot fail is worse than no check, because it looks like coverage.

Check 1 is the standalone script already written and passing. Checks 2 onward are pytest
checks.

## The checks this unit contributes

| # | Check | How | Negative control | Discharges |
|---|---|---|---|---|
| 1 | The seven measured warehouse and ordering properties still hold | `python ../nfr-requirements/compiler-semantics-verification.py` | **No — a script**, 18 internal checks incl. its own ORDER BY control | `NFR5.1`, `NFR5.2`, `NFR5.3`, `NFR2.2` |
| 2 | Each of the six definitions matches the manifest's numerator, denominator and unrounded value **exactly** | compute through the metric interface; diff against `DefinitionGroundTruth` with no tolerance | → 3 | `NFR3.1`, `AC7.1.3`–`AC7.1.8`, `BR3.6` |
| 3 | A definition whose exclusion set is altered produces a **non-zero** diff | mutate one definition's exclusions in a copy; assert the diff fails | **Is the control for 2** | `NFR3.1` |
| 4 | Each of the six rates is within ±1 point of its committed reference figure | compare against `REFERENCE_RATES`, asserted per rate not in aggregate | → 5 | `NFR5.1`, `AC7.1.3`–`AC7.1.8` |
| 5 | A rate shifted by 2 points is detected as outside the band | perturb one rate; assert the band check fails | **Is the control for 4** | `NFR5.1` |
| 6 | The six rates are in descending order and the spread is inside 2.87–4.05 | assert ordering and spread **separately** from the individual values | → 7 | `AC7.1.9`, `AC1.1.3` |
| 7 | A swapped adjacent pair is detected as out of order | swap two rates; assert the ordering check fails | **Is the control for 6** | `AC7.1.9` |
| 8 | An undefined result sorts **last**, not as a zero | build a set containing an undefined result; assert its position | Yes → 9 | `BR3.10` |
| 9 | Sorting an undefined result as zero would place it first | assert the naive `or 0` ordering differs from the correct one | **Is the control for 8** | `BR3.10` |
| 10 | Every exclusion the compiler emits admits the null case | AST-inspect emitted predicates for the null-admitting form | Yes → 11 | `NFR5.2`, `BR2.4` |
| 11 | A bare predicate is detected by the same inspection | hand a bare form to the inspector; assert it is flagged | **Is the control for 10** | `BR2.4` |
| 12 | A header-grain definition compiles to a distinct-claim aggregation; a line-grain one to a row aggregation | compile one of each; compare the aggregation clauses | Yes → 13 | `AC7.1.14`, `BR2.2` |
| 13 | Compiling a header-grain definition with the line-grain aggregation produces the **wrong** figure | force the wrong aggregation; assert the result no longer matches the oracle | **Is the control for 12** | `AC7.1.14` |
| 14 | Reversals are excluded by adjustment **type** code and duplicates by **reason** code | assert the two predicates target the two different columns | Yes → 15 | `BR2.5` |
| 15 | Reading `'D'` as duplicate drives definitions 5 and 6 to numerator zero | compile with the mistaken predicate; assert numerator 0 | **Is the control for 14** | `BR2.5` |
| 16 | Line denial is tested against the reason code, never the claim-status column | assert no compiled line-grain numerator references the status column | Yes → 17 | `BR2.6` |
| 17 | Using the status column inflates definition 3 from 191 to 403 | compile with the status column added; assert the inflation | **Is the control for 16** | `BR2.6` |
| 18 | The generator invariant holds: denial by reason code and by line status agree in **both** directions | assert zero counterexamples across at least five seeds | **Self-proving** — a counterexample IS the failure | `NFR5.3` |
| 19 | Every compiled query carries an explicit `ORDER BY` | scan every compiled query | Yes → 20 | `NFR2.2`, `BR2.9` |
| 20 | A query stripped of its clause is detected | strip and re-scan | **Is the control for 19** | `NFR2.3`, `BR2.13` |
| 21 | Each compiled query's ordering key set is a **unique key** of its result | assert the result has no two rows equal on the ordering key | Yes → 22 | `NFR2.2`, `BR2.9` |
| 22 | An ordering on a non-unique key is detected as non-total | construct a grouped query ordered on a non-unique key; assert it is flagged | **Is the control for 21** | `NFR2.2` |
| 23 | Compiling the same request twice yields identical text and an identical parameter sequence | compile twice; compare byte for byte | Yes → 24 | `NFR1.1`, `AC7.1.2`, `BR2.1` |
| 24 | A changed request produces different text | alter one enumerated field; assert the text differs | **Is the control for 23** | `NFR1.1` |
| 25 | No element of the parameter sequence appears anywhere in the query text | search the text for each bound value | Yes → 26 | `AC9.2.4`, `BR2.3` |
| 26 | An interpolated value is detected by the same search | interpolate one value; assert it is found | **Is the control for 25** | `AC9.2.4` |
| 27 | The same request over the same world yields an identical record in a **fresh interpreter** | subprocess; compare every field | Yes → 28 | `NFR2.1`, `AC3.2.4`, `AC3.2.7`, `BR3.7` |
| 28 | A different seed yields a different record | subprocess at another seed; assert difference | **Is the control for 27** | `NFR2.1` |
| 29 | No wall clock, `uuid4` or builtin `hash()` on the compile or execute path | AST scan over every module | Yes → 30 | `NFR1.2` |
| 30 | The clock scan detects a planted call | planted fixture | **Is the control for 29** | `NFR1.2` |
| 31 | Every result record carries all four provenance fields, including an undefined one | assert on a defined and an undefined record | Yes → 32 | `NFR4.1`, `AC7.1.10`, `AC2.3.2`, `BR3.5` |
| 32 | A record missing one provenance field is rejected | construct one; assert the invariant fails | **Is the control for 31** | `NFR4.1` |
| 33 | An empty eligible population yields an explicit undefined with a reason, never a zero | compute over an empty population | Yes → 34 | `AC7.1.11`, `BR3.3` |
| 34 | The undefined record has no accessor returning a bare number | assert no attribute yields `0` or `0.0` | **Is the control for 33** | `BR3.3` |
| 35 | Undefinedness is orthogonal to group selection: a money result over an empty population is **valid**, not malformed | construct one; assert the invariants pass | **Self-proving** — the naive invariant rejects it | `BR3.4` |
| 36 | The non-selected quantity group's fields are all null | assert on a ratio and a money record | Yes → 37 | `BR3.4`, `C11` |
| 37 | A record with both groups populated is malformed | construct one; assert rejection | **Is the control for 36** | `BR3.4` |
| 38 | Definitions 5 and 6 share a denominator, recorded on both and on every record | assert the denominators are equal **and** the field names both | **Self-proving** — equal denominators with an empty field fails | `AC7.1.13`, `NFR4.2`, `BR1.4` |
| 39 | Every rate is divided outside the query; the query returns integers only | assert the returned column types are integral | Yes → 40 | `BR3.2` |
| 40 | Dividing in the query over an empty population yields a non-numeric value | execute such a query; assert the engine returns infinity or not-a-number | **Is the control for 39** | `BR3.2` |
| 41 | The registry refuses a `(name, version)` pair it does not hold, naming both | request an absent version | Yes → 42 | `BR1.6` |
| 42 | The registry serves a version it **does** hold | request a present version | **Is the control for 41** | `BR1.6` |
| 43 | The registry refuses to load if more than one definition declares the graph source | construct such a registry | **Self-proving** — a load-time failure is the assertion | `D4`, `NFR4.4`, `BR1.5` |
| 44 | Each definition's `population_source` is carried into the compiled query | assert the source on every compiled query | Yes → 45 | `NFR4.4`, `BR1.5` |
| 45 | A definition 1 compiled against the warehouse returns 110/485, not 125/500 | compile it the wrong way; assert the wrong figure | **Is the control for 44** | `NFR4.4`, `AC7.1.3` |
| 46 | The six definition names equal the generator's `DEFINITION_NAMES` as a set | set equality across the two units | **Self-proving** — drift is the failure | `NFR3.2`, `BR1.7` |
| 47 | Every code cited by a definition resolves through a named value set | assert no bare code literal in any definition | Yes → 48 | `BR1.2`, `AC7.1.15` |
| 48 | A definition carrying a bare literal is detected | construct one; assert it is flagged | **Is the control for 47** | `BR1.2` |
| 49 | No eligibility predicate exists outside a metric definition | AST scan for equivalent predicates in the package | Yes → 50 | `AC7.1.15`, `BR1.1` |
| 50 | A planted Python filter equivalent to an exclusion is detected | planted fixture | **Is the control for 49** | `BR1.1` |
| 51 | Each definition carries all seven descriptive fields, and the descriptor exposes them | assert per definition and per descriptor | Yes → 52 | `AC7.1.1`, `BR1.3`, `BR4.3` |
| 52 | A descriptor missing `confusable_neighbours` is detected | construct one; assert rejection | **Is the control for 51** | `BR4.3` |
| 53 | The metric-name enumeration has exactly **seven** members including the money metric | assert the count and membership | **Self-proving** — a six-member enum fails | `BR4.4`, `C12` |
| 54 | No governed parameter resolves to a bare `str` | `typing.get_type_hints` over every public governed callable | Yes → 55 | `AC9.2.3`, `AC8.2.1`, `BR4.2`, `BR2.10` |
| 55 | A planted `str` parameter is detected | planted fixture | **Is the control for 54** | `AC9.2.3` |
| 56 | The governed surface exposes exactly two operations | assert the public callable set | **Self-proving** — a third is the failure | `BR4.1`, `AC8.2.1` |
| 57 | `registry.py` and `definitions.py` reach no query construction | transitive import closure | Yes → 58 | `NFR3.4`, `D1`, `BR1.8` |
| 58 | The closure walk resolves a known-present import | assert a known dependency appears | **Is the control for 57 and 63** — the import-closure checks only. Checks 59 and 61 are AST allowlist scans, a different mechanism, controlled by 60 and 62 | `NFR3.4` |
| 59 | SQL construction exists only in `compiler.py` within this unit | AST scan, allowlist compared to a recorded set | Yes → 60 | `AC9.2.2`, `BR2.7` |
| 60 | A planted SQL construction outside the allowlist is detected | planted fixture | **Is the control for 59** | `AC9.2.2` |
| 61 | Cursor-execute call sites and the driver import exist only in `executor.py` within this unit | AST scan, separate allowlist from check 59 | Yes → 62 | `AC9.2.2`, `BR3.1` |
| 62 | A planted execute call outside the allowlist is detected | planted fixture | **Is the control for 61** | `AC9.2.2` |
| 63 | No module in this unit transitively reaches the ungoverned harness | import closure | Yes → 58 | `AC9.2.1`, `BR4.5` |
| 64 | The SQL scan is **never** applied to SPARQL | run this unit's SQL-construction scan over the **ontology unit's** SPARQL modules and assert **zero** hits — this unit's own SPARQL for definition 1 included. Scoping the scan to this unit's files only would make the assertion vacuous, since the ontology modules are where SPARQL lives | **Self-proving** — a hit is the failure | `AC9.2.2`, `BR2.8` |
| 65 | No model SDK, credential path or network library is importable from this unit | AST scan plus transitive closure | Yes → 66 | `NFR8.1`, `AC1.1.5`, `BR3.9` |
| 66 | A planted `boto3` import is detected | planted fixture | **Is the control for 65** | `NFR8.1` |
| 67 | The full six-definition path runs with no credentials configured | run under an environment with none set | **Self-proving** — needing one is the failure | `NFR8.2`, `AC3.2.4` |
| 68 | The unit requires no service, daemon or hosted engine | assert the only resource is a file handle | **Self-proving** | `NFR9.1`, `AC7.3.6` |
| 69 | Quoted policy text on a record traces to a generated document | substring assertion against generated bodies | Yes → 70 | `NFR12.4` |
| 70 | A fabricated span is detected as absent | append text not in any document | **Is the control for 69** | `NFR12.4` |
| 71 | The unit opens no file for writing and persists no query text or parameter value | AST scan for write modes | **Heuristic**, literal modes only — stated as such | `NFR12.4`, `NFR12.2` |
| 72 | Progress messages appear at each definition boundary when enabled | capture output | Yes → 73 | `NFR15.1` |
| 73 | Nothing is printed when progress is disabled (the default) | capture output | **Is the control for 72** | `NFR15.2` |
| 74 | Every progress message is plain ASCII within 80 columns | assert per message | **Self-proving** — a wide or non-ASCII message fails | `NFR15.3` |
| 75 | No test depends on another's world, warehouse or graph state | each builds its own; assert no module-level shared state | **Self-proving** | `NFR13.1` |
| 76 | The cross-process determinism check runs in a fresh interpreter, not a re-import | assert the subprocess is used | **Is part of the control for 27** | `NFR13.2` |
| 77 | The six-definition path over the production world is measured and its figure reported | measure and record; assert a figure was produced, not that it met a bound | **Heuristic** — this unit does not own the bound, so the check cannot fail on timing. It exists to give the runner unit a measured figure rather than an estimate | `NFR9.2`, `AC1.2.4` |
| 78 | An engine or graph failure propagates with its cause and the metric named | point the executor at a missing or corrupt warehouse; assert the failure surfaces | Yes → 79 | `BR3.8` |
| 79 | An engine failure is **never** reported as an undefined result | assert the failure's type is not the undefined record, and `undefined_reason` is not set by it | **Is the control for 78** | `BR3.8`, `BR3.3` |
| 80 | The test seams for checks 13, 15, 17 and 45 appear in **no** non-test file | AST scan over `meaninggate/` for the override parameter names | **Self-proving** — an occurrence in production code is the failure | `D2`, `NFR5.2` |

## Coverage summary

Computed from the table above rather than asserted: **80 checks**, numbered
contiguously. One is the standalone script; 79 are pytest checks.
**32 are negative controls**, **32 are the checks those controls are
paired to**, and **13 are self-proving** — a check whose failure mode *is* the
assertion, so a separate control would add nothing. **2 checks are labelled
heuristic** where they are, rather than presented as complete.

Every check is therefore either paired with a control, self-proving, or the script. **No
check in this list is unaccounted for**, which is the property the affirmed
every-gate-gets-a-negative-control rule actually asks for.

Every check answers "what would make this fail?" with something concrete. Where the answer
was "nothing", the check was either deleted or paired with a control that makes it able to
fail.

## The five checks that matter most, and why

1. **Check 2 — the exact diff.** The correctness oracle. Everything else is a guard on the
   way to it. It has no tolerance, so any divergence is loud.
2. **Check 3 — the diff's negative control.** This is the check that proves the diff is not
   a tautology. Without it, check 2 passes against an oracle derived from the path under
   test. It is the single most important check in the unit and it belongs here rather than in
   the verification unit, because only this unit can mutate a definition.
3. **Check 17 — the 191-to-403 inflation.** Proves the status-column mistake is real and
   detectable. Its value is that it fails loudly on a predicate that reads perfectly.
4. **Check 21 — the unique-key ordering test.** The contract's most-skipped enforcement. A
   query can carry `ORDER BY` and still be unstable if the key is not unique, so presence of
   the keyword is not the property.
5. **Check 54 — no governed parameter is a bare `str`.** Mechanises the governance claim that
   is otherwise a code-review assertion.

## Checks deliberately NOT in this unit

- **The zero diff as the project's headline correctness proof.** Check 2 runs the diff for
  this unit's six definitions. The whole-system `VC-1` proof, and its negative control across
  the full governed answer, belong to the verification unit — an oracle computed inside the
  path under test proves code equals itself.
- **The ungoverned distribution.** No model call happens here.
- **Prose rendering, column widths, exit statuses, the printed spread.** The runner unit's.
- **The reference implementation's pinned digest.** The verification unit's; nothing here
  reads that file.
- **The warehouse's column naming.** Never linted, never checked for clarity — a confirmed
  requirement, and a naming check over the wide table would be a check that must not exist.

## What must never be in this unit's checks

- **A keyword scan for `SELECT`.** It would flag every SPARQL query in this unit and in the
  ontology unit — the modules the constraint exists to protect — and is defeated by fragment
  assembly. Check 59 keys on construction sites; check 61 on cursor-execute sites.
- **A line-coverage floor.** No numeric floor is affirmed. The criteria are the bar.
- **A check that asserts a rate equals a literal.** The manifest is the oracle; a literal
  would need updating whenever the generator's parameters change, and would silently become
  the thing being tested.
- **A combined dirty fixture.** Checks 13, 15 and 17 each exercise one mistake. One fixture
  carrying all three would pass even if two were never detected.

## What `semantic-layer` must ship for these to be runnable

- The eight modules of `logical-components.md`, with the lazy public surface.
- The seven definitions, their value sets, and the `population_source` field.
- A way to construct a registry with a **mutated** definition, for check 3, without mutating
  the shipped one.
- A way to force the wrong aggregation, the wrong duplicate column and the status-column
  predicate, for checks 13, 15 and 17 — these are test seams, and they exist so the controls
  can fail rather than being described.
- The planted fixtures for checks 11, 30, 48, 50, 55, 60, 62 and 66.
- An empty-population world, for checks 33, 34, 35 and 40.

## Sources

- `../nfr-design/security-design.md` — `D1`–`D8`.
- `../nfr-design/logical-components.md` — the eight modules, the four boundary scans, and the
  ordering hazard note this check list implements as checks 19–22.
- `../nfr-requirements/security-requirements.md` — the 32 sub-requirements.
- `../nfr-requirements/compiler-semantics-verification.py` — check 1; exit 0, 18 internal
  checks.
- `../functional-design/rules.md` — the 34 rules, `BR1.x` 8, `BR2.x` 11, `BR3.x` 10,
  `BR4.x` 5.
- `../functional-design/traceability.json` — the 49 acceptance criteria this unit carries.
- `<record>/inception/user-stories/stories.md` — `AC7.1.x`, `AC9.2.x`, `AC3.2.x`, `AC1.1.x`.
- `<record>/inception/contract-design/contract-summary.md` — `C11`, `C12`, and the
  `mandatory_ordering` block behind checks 19–22.
- `aidlc/spaces/default/memory/team.md` — every-gate-gets-a-negative-control, no numeric
  coverage floor, three violation shapes asserted independently.

## Assumptions & Open Questions

- **Check 3 is the most important check in the list and the easiest to write badly.** A
  mutation that changes nothing observable would pass while proving nothing. The mutation
  must change a definition's *eligibility outcome* for at least one row, and the check should
  assert the diff's magnitude is non-zero rather than merely that it reports something.
- **Checks 13, 15, 17 and 45 require test seams** that let the compiler be driven wrongly on
  purpose. A seam is a real cost and a small risk: a seam reachable from production code is a
  way to compile the wrong query. They should be test-only constructor arguments, not
  module-level switches.
- **Check 18's invariant is the generator's, not this unit's.** Five seeds is a sample, not a
  proof. If the generator's parameters change, this check is the one that breaks first, and
  it breaks in the unit that did not change.
- **Check 77 has no number here.** The bound is the runner unit's criterion. This check
  measures and reports so the runner has a figure to work with, rather than inventing a
  share of a budget this unit does not own.
- **Check 1's ~120 seconds is the WAREHOUSE LOAD, not graph materialisation.** Measured at the
  production world: the load is 79.02 s for 39,605 rows while materialising the graph is 2.44 s
  for 246,193 triples. An earlier draft of the design artifacts had this the wrong way round by
  a factor of 32. The consequence for this list is that every check needing a warehouse uses a
  small world unless it specifically needs the production one, and the warehouse is loaded once
  per session — otherwise the suite pays 1.18 s per test at the small world and 79 s per test at
  the production one.
- **Check 71 is a heuristic and is labelled one.** A literal-mode AST scan catches a literal,
  not a variable. What closes it structurally is that the unit has no reason to open a file at
  all — the warehouse comes through the generator's loader.
- **Check 46 is only self-proving if the registry defines its metric names INDEPENDENTLY.**
  If Code Generation populates the registry by importing `synthetic_data`'s
  `DEFINITION_NAMES`, the set-equality assertion compares a value against itself and can
  never detect drift — the same tautology class this project has caught repeatedly. The
  registry MUST declare its six denial-rate names as its own literal enumeration. That is a
  requirement on Code Generation, not a preference, and check 46 is worthless without it.
- **Check 80 exists because the seams in checks 13, 15, 17 and 45 are a real risk.** A seam
  reachable from production is a way to compile the wrong query, and the risk is checkable by
  the same kind of AST scan as checks 29 and 49 — so it is checked rather than merely noted.
- **The count is 80, and it is larger than the ontology unit's 48.** That is not padding: 32
  of the 80 are negative controls, which the affirmed practice requires for every check whose
  value lies in failing. The ratio is the point, not the total.
- **Checks 78 and 79 were added after deriving rule coverage rather than reading it.** Cross-
  checking the 34 rules against the table found `BR3.8` — engine errors surfacing rather than
  becoming an empty population — with no check at all, and six further rules whose checks
  existed but were not cited. Every rule is now cited by at least one check. The missing one
  mattered: an engine failure rendered as an undefined result is indistinguishable from the
  one honest case the undefined is reserved for.
