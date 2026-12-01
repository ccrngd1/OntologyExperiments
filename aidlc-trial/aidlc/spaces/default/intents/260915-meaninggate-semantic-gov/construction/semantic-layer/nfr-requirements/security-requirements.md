# Security and Quality Requirements — unit `semantic-layer`

Thirty-two sub-requirements across the twelve inception NFRs that apply to this unit. Three of
the fifteen — `NFR6`, `NFR7` and `NFR14` — do not apply and are justified as `N/A` in
`./traceability.json` rather than padded with invented targets.

**`./compiler-semantics-verification.py` is the executable evidence** for `NFR1.1`,
`NFR2.1`, `NFR2.2`, `NFR2.3`, `NFR5.1`, `NFR5.2`, `NFR5.3` and `NFR12.2`. It **exits 0**
with all **eighteen** checks passing across seven property groups. Every measured figure quoted below comes from
that run, not from reading the schema — and four of its seven groups establish properties a
reasonable author would get wrong, each of which would have produced a metric layer that
returns a confident wrong number.

| Group | What it establishes | Measured |
|---|---|---|
| P1 | A front-end rejection produces no warehouse row | 485 distinct `CLM_ID` against 500 claims; the graph gives 125/500, the warehouse would give a believable 110/485 |
| P2 | A bare `NOT IN` over a nullable column drops the population | `ADJ_TYP_CD` null on 800 of 1,024 rows; 26 rows returned where 826 is correct |
| P3 | `ADJ_TYP_CD = 'D'` means denied, not duplicate | `'D'` matches 165 rows and there are exactly 165 denied lines; duplicates number 54 and `CARC_CD='18'` matches 54 |
| P4 | The row carries the claim's status code, not the line's | `CLP02_CD='4'` matches 248 rows for 165 denied lines; adding it to definition 3's numerator inflates 191 to 403 |
| P5 | All six definitions reproduce the independent oracle exactly | Exact at seeds 7, 11 and 3 (500 / 2,000 / 20,000 claims) |
| P6 | The band, the rate ordering, the spread, and the shared denominator hold | All six within ±1 point; 25.4 > 22.5 > 20.3 > 15.7 > 12.9 > 7.7; spread 3.29×; definitions 5 and 6 both on denominator 36,087 |
| P7 | Compilation is deterministic and ordering is unconditional | Identical text on recompilation; all five warehouse queries carry `ORDER BY`; the scan is proved able to fail by a negative control; every result is a single row |

## NFR3 and NFR5 — Correctness and six-rate fidelity (`VC-1`, `VC-3`)

This unit's central obligation. `NFR3` is the exact, zero-tolerance diff; `NFR5` is the
weaker band against the reference implementation.

| ID | Requirement | Verification |
|---|---|---|
| NFR3.1 | Every metric result carries the integer numerator and denominator that the exact diff compares, and the unrounded quotient. No layer below presentation rounds. | `AC7.1.3`–`AC7.1.8` diff numerator, denominator and unrounded value against the manifest with **no tolerance**. Removing the unrounded value would leave nothing to diff. |
| NFR3.2 | The six definition names are byte-identical to the generator's `DEFINITION_NAMES`, asserted as set equality across the two units. | The manifest keys its recorded figures by those strings; a second spelling makes the diff compare nothing. Asserted, not assumed. |
| NFR3.3 | The governed definition is `first_pass_line_denial_rate` at version `4.2`. | Matches `GOVERNED_DEFINITION_NAME` and `GOVERNED_DEFINITION_VERSION`, which is what the manifest's `governed_denial_rate` is ground truth for. |
| NFR3.4 | The exact diff is **never** computed inside this unit. | The oracle must stay independent of the path under test. This unit produces the record; the verification unit runs the diff. |
| NFR5.1 | Each of the six rates falls within **±1 percentage point** of its committed reference figure; the descending ordering holds; the spread ratio falls inside 2.87–4.05. | Measured at 20,000 claims: 25.4 / 22.5 / 20.3 / 15.7 / 12.9 / 7.7, all inside the band, order intact, spread **3.29×** from the unrounded rates. P6. |
| NFR5.2 | Every compiled predicate is verified against the independent oracle rather than reviewed for plausibility. | P2, P3 and P4 are three predicates that look right and are wrong. Each was caught by comparing a row count against the oracle, not by reading the SQL. |
| NFR5.3 | The reason-code substitution for the absent line status is asserted as a **generator invariant**, in both directions, and labelled as such. | P4's second check: zero counterexamples either way. It is a property of the generator, **not** an X12 truth, so it is the assertion that breaks first and most quietly if generator parameters change. |
| NFR5.4 | The band is reported as a shape check, never as the correctness oracle. | `ADR-017`. The generated world is deliberately different from the reference world, so the band's centre is not the generated world's true value. |

**`NFR5.2` is the requirement that earns this unit's verification script.** Three of the
four warehouse properties would produce a plausible wrong number rather than an error: a
rate over 26 rows instead of 826, a numerator driven to zero, a numerator inflated from 191
to 403. None raises. None fails a type check. The only thing that catches them is comparing
against a population computed independently.

## NFR4 — Auditability (`VC-6`), and this unit owns all four parts on the metric path

| ID | Requirement | Verification |
|---|---|---|
| NFR4.1 | Every metric result record carries all four provenance parts — metric version, graph path identifier, policy citation identifier, lineage identifier — including a record whose value is undefined. | An undefined result is still a governed claim and still has to be citable. Structural, so a caller cannot read a figure out of a record it could not cite. |
| NFR4.2 | Where two definitions share an eligible population, both name each other and every result record repeats the list. | Measured: definitions 5 and 6 share the denominator **36,087** at 20,000 claims, so the field is a fact rather than a formality. P6. |
| NFR4.3 | Every result carries the identifier of the compiled query that produced it. | Without it a figure cannot be traced to the text that computed it, and the determinism claim has no subject. |
| NFR4.4 | Each definition's `population_source` is recorded on the definition and carried into compilation. | P1. The source is a per-definition fact, not a compiler branch; recording it is what makes the graph-sourced definition inspectable. |

## NFR1 and NFR2 — Determinism of compilation and of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| NFR1.1 | Compiling the same typed request twice yields identical query text and an identical parameter sequence, including predicate order. | P7. Non-determinism here would make reproducibility depend on dictionary iteration order. |
| NFR1.2 | No wall clock, no `uuid4`, and no builtin `hash()` on the compile or execute path. | `hash()` over a string is per-process randomised, so a request identifier derived from it would differ across processes. The identifier is derived from the request's own content. |
| NFR2.1 | The same request over the same world produces an identical result record, both twice in one process **and** in a fresh process. | Comparing an expression against itself in one process is a tautology; the cross-process comparison is what carries the claim. |
| NFR2.2 | **The compiler emits an explicit `ORDER BY` on every compiled query, unconditionally** — never conditioned on whether the compiler judges the query to return more than one row. The ordering key set must be a **unique key of the result**, a total ordering rather than merely some ordering. | `contract-summary.md`'s `mandatory_ordering` block states the rule unconditionally and names the enforcement as "the compiler emits ORDER BY unconditionally". P7 asserts the clause on all five warehouse queries, and that each result is a single row so its key set is trivially unique. A later grouped metric appends the grain identifier as a tiebreaker, because `ORDER BY` on a non-unique key leaves ties unordered. |
| NFR2.3 | The ordering check carries a **negative control**: a query stripped of its `ORDER BY` is asserted to be detected. | The affirmed every-gate-gets-a-negative-control rule, and the contract names this control explicitly. Without it the check passes against a scan that matches nothing. P7. |

## NFR8 and NFR9 — No model access, and clone-and-run

| ID | Requirement | Verification |
|---|---|---|
| NFR8.1 | No module in this unit imports a model SDK, reads a credential, or opens a network connection, and no code path constructs a model client. | The six-rate comparison is the only part of the demo needing no credentials and it runs entirely through this unit. An AST scan over the unit's modules plus the transitive import closure. |
| NFR8.2 | The default test command exercises this unit's full metric path with no credentials configured. | This is where the run-to-run identity criterion lives in the default suite; the criteria inside the full run need the credentials the test command must not require. |
| NFR9.1 | The unit requires no service, daemon or hosted engine. The query engine is in-process and file-backed. | A graph or database service would break the clean-clone run at the first command. |
| NFR9.2 | The six-rate path completes over the production 20,000-claim world within the runner's documented bound. | The whole six-definition computation, including materialising the graph for definition 1, is what the 60-second command budget has to cover. Measured cost belongs to the runner unit's own budget. |

## NFR10 and NFR11 — Interpreter and dependencies

| ID | Requirement | Verification |
|---|---|---|
| NFR10.1 | No syntax or standard-library API above the Python 3.11 floor. | `pyproject.toml` declares `requires-python = ">=3.11"`; the packaging unit asserts it. |
| NFR11.1 | `duckdb` is pinned to an exact version and is a real, published package; this unit adds no new dependency. | Already pinned at `1.5.5` and executed in this venv, so its reality is evidenced rather than asserted. The unit needs `rdflib` too, already pinned for the ontology unit. |

## NFR12 — Data confidentiality (`DC-1`, a forbidden rule)

| ID | Requirement | Verification |
|---|---|---|
| NFR12.1 | Every value this unit reads comes from the generated warehouse or the materialised graph, and from nothing else. No file path, URL or external source is a parameter of any function here. | `DC-1` itself holds on discipline — the mechanical enforcement options were declined upstream — so what is checkable is the set of **routes** in. |
| NFR12.2 | The unit reads the warehouse through the generator's own loader and the graph through the ontology unit's materialisation; it opens no file and constructs no connection string of its own. | P1's setup exercises exactly that path. |
| NFR12.3 | No metric definition, value set or descriptor contains a real payor name, member identifier or policy text. | Definitions name codes and grains; the descriptive prose is about eligibility rules, not about any real organisation. |
| NFR12.4 | No query text or parameter value is logged or persisted by this unit. | A parameter sequence is warehouse values; writing it out would put generated claim data in a file this unit does not own. |

## NFR13 — Test independence

| ID | Requirement | Verification |
|---|---|---|
| NFR13.1 | No test in this unit depends on being first to draw from a shared random stream, or on another test's warehouse or graph state. Each builds its own world. | The generator takes its seed explicitly, so a per-test world is cheap and order-free. |
| NFR13.2 | A test asserting a cross-process property runs in a fresh interpreter rather than re-importing in the current one. | `NFR2.1`'s cross-process half cannot be observed in a process that has already imported the modules. |

## NFR15 — Observability of a long run

| ID | Requirement | Verification |
|---|---|---|
| NFR15.1 | Computing the six definitions over the production world reports progress at each definition boundary, so no long silent interval passes. | MEASURED: loading the warehouse at 20,000 claims takes **79.02 s** (39,605 rows, ~2 ms per row) while materialising the graph takes **2.44 s**. The load is the long silent interval, not the graph — an earlier draft had this the wrong way round. A silent 79-second pass reads as a hang. |
| NFR15.2 | Progress reporting is off by default and never contaminates the default test output or the runner's own rendering. | A reporter that prints unconditionally makes every other test noisy and pollutes the demo's output — and a test asserting progress passes either way, so both directions are asserted. |
| NFR15.3 | Every progress message this unit composes is plain ASCII and fits within 80 columns **before** it reaches the renderer. | This unit's only printed output. Delegating the constraint to the renderer would leave the wrap-or-truncate decision unspecified in both units, so the obligation is discharged here rather than assumed downstream — which is also what keeps `NFR14`'s `N/A` honest. |

## Threat considerations

| ID | Threat | Severity | Mitigation |
|---|---|---|---|
| T1 | A plausible but wrong predicate returns a confident number, and no test yet exists to contradict it | **High** | `NFR5.2`. Three such predicates were found and measured (P2, P3, P4). Verified against an independent oracle, never reviewed for plausibility. |
| T2 | Definition 1 silently sourced from the warehouse, returning 22.7% where the truth is 25.0% | **High** | `NFR4.4` and P1. The source is declared per definition, and exactly one definition may declare the graph. |
| T3 | The reason-code substitution stops holding after a generator parameter change, quietly | **Medium** | `NFR5.3`. Asserted in both directions and explicitly labelled a generator invariant rather than a domain truth. |
| T4 | Model-supplied text reaches query construction | **Medium** | `NFR8.1` plus the type-boundary assertion: no governed parameter resolves to a bare string. Structural rather than reviewed. |
| T5 | An empty population published as a formatted zero | **Medium** | The explicit undefined, with the division outside the query so the engine cannot return infinity or not-a-number in its place. |
| T6 | The band quietly absorbing a divergence between two implementations of one exclusion | **Medium** | Each eligibility rule exists once, as definition data. The band was narrowed to ±1 point precisely to stop it absorbing differences. |

## Sources

- `<record>/construction/semantic-layer/functional-design/functional-spec.md` and
  `rules.md` — the 34 rules and the three workflows these requirements bind.
- `<record>/inception/requirements-analysis/requirements.md` — inception `NFR1` through
  `NFR15`; the twelve that apply here and the three that do not.
- `<record>/inception/contract-design/contract-summary.md` — `C3` (the one warehouse table,
  and `BIGINT` minor units so a sum is exact and order-independent), `C9`, `C11`, `C12`.
- `<record>/inception/units-generation/unit-of-work.md` — the `U5` notes, including
  `ADR-017` on the band being a shape check rather than the oracle.
- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — the pinned stack.
- `aidlc/spaces/default/memory/team.md` and `project.md` — the affirmed rules on
  never-a-zero, single-implementation eligibility, no semantic literals, parameter binding,
  explicit ordering, and division outside the query.
- **`./compiler-semantics-verification.py`** — executed 2026-09-25 in this project's venv,
  **exit 0**, eighteen checks across seven property groups. Every measured figure above.

## Assumptions & Open Questions

- **`NFR5.3` is the weakest link and is labelled as such.** The reason-code substitution for
  the absent line status is a generator invariant verified with zero counterexamples, not a
  property of X12. The adversarial review of the functional design observed that the oracle
  *is* the reason-code test, so the invariant partly holds by construction; an independent
  confirmation would need a line-status column the warehouse does not carry. The honest
  position is that this is asserted, labelled, and the first thing to re-check if generator
  parameters move.
- **`NFR9.2` has no number here.** The 60-second bound is the runner unit's criterion and
  its measurement belongs there. This unit states that its path must fit inside it rather
  than inventing a share of the budget.
- **`dollars_at_risk` still has no worked expected value** in any criterion, unlike the six
  rates. `NFR3.1` covers its shape; nothing states its expected figure. The verification
  unit owes the diff target, and the functional design carries this as an open question too.
- **`NFR12.1` claims less than `DC-1` demands.** `DC-1` is a hard constraint that no real
  protected health information enters the repository; no check detects hand-entered data,
  and the three mechanical enforcement options were declined upstream. What is asserted here
  is the narrower, checkable property: the routes by which external data could enter.
- **The three `N/A` inception NFRs** are justified individually in `./traceability.json` and
  none is marked `N/A` to avoid work: `NFR6` and `NFR7` concern the ungoverned
  distribution's sample size and variance, which belong to the harnesses and
  refusal-evaluation units, and `NFR14` concerns terminal rendering, which belongs to the
  runner. `NFR1` **is** carried here: its generation half is the generator's, but
  compilation determinism is this unit's own and is `NFR1.1`.
