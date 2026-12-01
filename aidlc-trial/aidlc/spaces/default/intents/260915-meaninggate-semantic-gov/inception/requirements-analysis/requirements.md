# Requirements — MeaningGate (provisional working name)

## Inputs

Derived from the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`),
the approved scope document
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/scope-document.md`),
the affirmed team practices
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/inception/practices-discovery/team-practices.md`),
and the reverse-engineering code knowledge base — its business overview, architecture, and code
structure at `aidlc/spaces/default/codekb/aidlc-trial/`, which established that this repository
holds one 127-line reference script and no other application code.

Every requirement below traces to one of those, to a constraint in the constraint register, or to
an answer given in this stage's interview. The `FR` and `NFR` identifiers are permanent
traceability keys: downstream stages preserve them exactly rather than renumbering.

## Intent Analysis

The goal is not "a demo of a semantic layer". It is **to make an argument checkable**.

The claim is that agentic access to structured data fails on meaning rather than on model
quality: absent governed definitions, a capable model returns a confidently wrong answer because
the definitions live in tribal knowledge. Prospective customers are asking for something like
this, and a working proof of concept is what lets them evaluate the claim rather than take it on
faith.

Three consequences shape every requirement here.

**The artifact must be able to fail honestly.** Its value comes from being checkable, so the
build must be capable of producing an unwelcome result — a governed answer that does not match
known truth, a validation gate that misses a violation, an ungoverned agent that turns out to be
right. Requirements that could only ever pass would defeat the purpose.

**Verification is the product, not a phase of it.** Four of the five confirmed success criteria
are assertions the artifact makes about itself. That is why the non-functional requirements below
carry more verification weight than a demo of this size normally would.

**The audience arrives sceptical and unequipped.** They can clone a repository and run a command;
they likely have no model credentials. So the model-free path is not a degraded fallback — it is
the first thing they see, and it carries the strongest evidence.

## Functional Requirements

### FR1 — Synthetic world generation

The system shall generate a complete synthetic payor world deterministically from a fixed seed.

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR1.1 | The generator shall emit members, coverage spans with effective dates, plans, claims, claim lines, remittance advice with adjustment reason and group codes, providers, health systems, utilization-management policies with effective dates, medical-policy documents, and authorization requests. | Every named entity type is present in the generated output with non-zero cardinality. | Scope item 1 |
| FR1.2 | The generator shall emit an authorization-request gap: one health system omitted from a notification cohort, where contract terms require prior notice. | The generated world contains a cohort from which the named health system is absent, and the contract terms recording the notice requirement are present. | Scope item 1 |
| FR1.3 | The generator shall roll multiple provider tax identifiers up to a single parent health system. | The generated world contains a parent health system with more than one child tax identifier. | Scope item 1 |
| FR1.4 | The generator shall emit a ground-truth manifest recording the correct denial rate, the correct dollar figure, the root cause, and the accountable party. | The manifest exists and contains all four values. | Success criterion 1 |
| FR1.5 | The manifest shall be produced in the same pass that produces the data, from the generative process itself, and never by querying the warehouse or the semantic layer. | No code path from manifest production reaches the warehouse or semantic layer. Verified by an import-graph assertion. | `VC-1`, affirmed practice |
| FR1.6 | Rerunning the generator with the same seed shall produce byte-identical output. | Two runs at the same seed produce identical bytes for both the world and the manifest. | Success criterion 1, `TC-7` |
| FR1.7 | The generator shall support a violation-injection mode that emits a deliberately invalid world on request, covering each of the three violation shapes the validation gate must detect. | Invoking the mode for each shape produces a world containing that violation and no others. | [Q5] |
| FR1.8 | Generated values shall be plainly fictional: member and subscriber identifiers, provider names, provider identifiers, and payor and health-system names shall not resemble real entities. | No generated identifier passes a real-world check-digit validation; no generated name matches a real organisation. | Affirmed practice, risk `R-7` |

### FR2 — Warehouse

The system shall flatten the generated world into a single wide table that carries no definitions.

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR2.1 | The warehouse shall present one wide table with mixed header-and-line grain, where meaning is carried in code values rather than in column labels. | The table contains both header-grain and line-grain columns, and at least one column whose meaning is determined by its coded values. | Scope item 2 |
| FR2.2 | Column names shall imitate real payor naming conventions and shall be realistically ambiguous rather than deliberately misleading. | Naming derives from documented real-world convention, recorded per column group. | `VC-7`, forbidden rule |
| FR2.3 | The warehouse shall contain no metric definitions, no glossary, and no descriptive metadata beyond column names and types. | A search of the warehouse and its schema dump finds no definitional content. | Scope item 2, `TC-9` |

### FR3 — Semantic layer

The system shall define metrics as data and compile them deterministically into queries.

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR3.1 | The semantic layer shall define the six named denial-rate metrics and the dollars-at-risk metric, each carrying grain, numerator, exclusions, time anchor, owner, version, and its confusable neighbours. | All seven definitions exist and each carries all seven fields. | Scope item 3 |
| FR3.2 | The compiler shall turn a typed metric request into a deterministic query. The same request shall always produce the same query. | Compiling one request twice produces identical query text. | Scope item 3, `TC-8` |
| FR3.3 | No model shall author queries on the governed path. | Query construction exists only in the compiler and the ungoverned harness, verified by an import-graph assertion and a source scan. | `TC-8`, forbidden rule |
| FR3.4 | A metric result shall be returned as a record carrying numerator, denominator, value, an explicit undefined where the population is empty, metric version, lineage identifier, policy citation, and graph path — never as a bare number. | The return type carries all eight fields; no call site can obtain a number without handling the undefined case. | Affirmed practice, `VC-6` |
| FR3.5 | Each eligibility rule shall have exactly one implementation, authored as metric-definition data and executed by the compiler. | No eligibility filter is re-implemented outside a metric definition. | Affirmed practice |

### FR4 — Six-rate divergence

The system shall reproduce the six-rate divergence through the semantic layer, without a model.

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR4.1 | The system shall compute all six denial-rate definitions through the semantic layer's own metric interface, not through a standalone script. | All six values are produced by metric requests. | Scope item 2 of the boundary, success criterion 2 |
| FR4.2 | Each computed rate shall fall within **1** percentage point of the reference implementation's committed figure. The band is a shape sanity check subordinate to `VC-1`'s exact manifest diff, not the correctness oracle. | Six independent assertions, one per rate. | `VC-3`, **narrowed from 2 at the human's direction 2026-09-22**; see `ADR-017` |
| FR4.3 | The descending ordering of the six definitions shall hold, and the spread ratio shall remain within its confirmed band. | Ordering and ratio asserted separately from the individual values. | `VC-3`, affirmed practice |
| FR4.4 | The six-rate output shall be reachable both as a dedicated command and as part of the full run's output. | Both invocation paths produce the output. | [Q2] |
| FR4.5 | The six-rate output shall require no model access, no credentials, and no spend. | The dedicated command completes successfully with no credentials configured. | [Q1], [Q2] |

### FR5 — Ontology and validation gate

The system shall model the domain formally and enforce semantic constraints as a build gate.

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR5.1 | The ontology shall define domain classes, the adjustment-reason-code taxonomy, the disjointness of denial and rejection, and terminology mappings from procedure codes to procedure groups. | All four are present and loadable. | Scope item 4 |
| FR5.2 | The validation gate shall reject a denied line carrying no adjustment reason code. | A passing test asserts the gate exits non-zero on a fixture containing only that violation, and names the violated shape. | Success criterion 3, `VC-4` |
| FR5.3 | The validation gate shall reject patient responsibility typed as a denial. | As FR5.2, for that shape, asserted independently. | Success criterion 3, `VC-4` |
| FR5.4 | The validation gate shall reject a service date outside its coverage span. | As FR5.2, for that shape, asserted independently. | Success criterion 3, `VC-4` |
| FR5.5 | The validation gate shall accept clean data. | A passing test asserts the gate exits zero on a clean generated world. | Success criterion 3, `VC-4` |
| FR5.6 | The gate shall distinguish three outcomes: conformant, non-conformant with its violations, and validation error with its cause. A validation error shall never be reported as a caught semantic violation. | Three distinguishable exit conditions; no broad exception handler wraps the validation call. | Affirmed practice |

### FR6 — Graph traversal and inference from absence

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR6.1 | The system shall load instances into an in-process graph and traverse from a claim line through its adjustment reason code to the governing utilization-management policy. | The traversal returns the governing policy for the canonical question's cohort. | Scope item 4 |
| FR6.2 | The system shall derive a conclusion from the *absence* of an authorization request for the affected cohort. | A test asserts the absence-derived conclusion is reached, and that it is not reachable from the warehouse alone. | Success criterion 6 of the reference criteria, scope item 4 |
| FR6.3 | The system shall roll the affected tax identifiers up to their parent health system. | The traversal returns the parent health system from the child identifiers. | Scope item 4 |
| FR6.4 | The graph shall run in-process. No hosted graph database shall be required. | The demo runs with no external graph service. | `TC-10`, out-of-scope boundary |

### FR7 — The two harnesses

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR7.1 | The ungoverned harness shall have exactly one general query tool and a schema dump, and no access to definitions, the semantic layer, the ontology, or the graph. | Its tool surface is one query function; an import-graph assertion confirms no access to the governed components. | Scope item 5, `TC-9` |
| FR7.2 | The governed harness shall have typed tools with enumerated legal values over the semantic layer, the graph, and the policy documents, and no free-text query parameter. | No governed tool signature accepts a free-text query, an SQL fragment, or an arbitrary predicate. | Scope item 5, `TC-8` |
| FR7.3 | The governed harness's constraints shall forbid stating an unretrieved figure and shall require a citation for every causal claim. | Its system constraints contain both prohibitions. | Reference criteria 7 |
| FR7.4 | Both harnesses shall use the identical model and identical temperature. | One configuration supplies both; a test asserts they match. | `TC-5`, mandated rule |
| FR7.5 | Both harnesses shall answer the same one canonical question. | Both are invoked with the same question text. | Scope item 5 |
| FR7.6 | Model access shall fail closed and informatively: throttling and timeouts retry with backoff; access denied and model-not-enabled fail fast naming the model and region. | Each error class produces its specified behaviour. | Affirmed practice |
| FR7.7 | No canned, stubbed, or cached-as-if-live answer shall ever substitute for a live call on either harness. | No fallback path returns a synthetic answer from a live-call code path. | Affirmed practice |

### FR8 — Self-verification

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR8.1 | The system shall diff the governed answer against the ground-truth manifest and require a zero diff. | The diff is zero, or the run reports failure. | Success criterion 4, `VC-1` |
| FR8.2 | The default invocation shall make three governed runs and assert their answers identical. | Three governed answers compared for exact identity. | [Q4], `VC-2` |
| FR8.3 | The system shall make at least twenty ungoverned runs, each a distinct model call. | The run record contains at least twenty entries, each with a distinct call identifier. | [Q4] of practices discovery, `OC-1`, mandated rule |
| FR8.4 | Each ungoverned run shall be recorded with its answer, run identifier, model, and temperature. | Every record carries all four fields. | Affirmed practice, `VC-5` |
| FR8.5 | A failed model call shall be recorded as an error outcome in the distribution, never silently retried away and never dropped. | The record distinguishes error outcomes; retry attempts are visible. | Affirmed practice |
| FR8.6 | The system shall report the ungoverned distribution's shape against a stated expectation, comparing expected with observed, and shall not pass or fail on it. | The report states the expectation recorded in NFR7 and the observation, with no verdict. | [Q6] |
| FR8.7 | Every gate whose value lies in failing shall have a negative control proving it can fail: the validation gate against seeded violations, and the self-verifier against a deliberately wrong metric definition. | Both negative controls exist and pass. | Affirmed practice |
| FR8.8 | The ungoverned result shall never be presented as a single selected run. | The output contains the distribution; no code path emits one run as the result. | `VC-5`, forbidden rule |

### FR9 — The runner

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR9.1 | One command shall produce the side-by-side contrast and the verification report. | The documented command produces both. | Scope item 7 |
| FR9.2 | Output shall be ordered: run header with estimate, per-stage progress, comparison table, ungoverned answer with distribution, governed answer with citations and inline verdict, verification report, six-rate divergence. | The output sections appear in that order. | Concept sketches |
| FR9.3 | The run header shall state the expected number of model calls — twenty-three by default — and the expected duration, before the work begins. | The header states both, and the actual call count matches. | [Q4], concept sketches |
| FR9.4 | The comparison table shall carry the two rates, the two dollar figures, the two root-cause conclusions, reproducibility, and verifiability. | All five rows present. | Concept sketches |
| FR9.5 | The governed answer shall carry footnote-style inline markers with a numbered reference block resolving each to a metric version, graph path, policy citation, and lineage identifier. | Every claim has a marker; every marker resolves. | Concept sketches, `VC-6` |
| FR9.6 | The ungoverned distribution shall be shown as a text histogram plus summary statistics. | Both present. | Concept sketches |
| FR9.7 | On a self-detected verification failure the runner shall mark the failed check clearly, state expected and observed, still show the full contrast, and exit non-zero. | Each condition holds on a deliberately failed run. | Concept sketches |
| FR9.8 | A bare invocation with no model access configured shall fail informatively, naming what to configure and the model-free command. | The failure message names both. | [Q1] |
| FR9.9 | All text output shall use plain ASCII only, with no Unicode box-drawing characters. | A scan of the output finds no character in the box-drawing range. | Concept sketches |

### FR10 — README

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR10.1 | The README shall carry the pitch, the prerequisites including the model-access requirement, and the run instructions. | All three present. | Scope item 8, [Q1] |
| FR10.2 | The README's documented first step shall be the model-free path, so a reader without credentials sees the thesis proven before meeting any failure. | The first run instruction is the model-free command. | [Q8] of rough mockups, [Q1] |
| FR10.3 | The README shall state that the working name is provisional. | The statement is present. | Scope item 8 |

### FR11 — Evaluation set

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR11.1 | The system shall carry an evaluation set of approximately fifty questions. | The set contains approximately fifty entries. | [Q3] |
| FR11.2 | Each question shall be scored on whether the governed path refuses to answer beyond its evidence, rather than on correctness. | Each entry carries a refusal expectation. | [Q3] |
| FR11.3 | The set shall include adversarial questions: ones inviting an unsupported claim, a metric that does not exist, or a causal conclusion the graph cannot support. | At least one question of each of the three adversarial kinds. | [Q3] |
| FR11.4 | Only the canonical question shall be scored for correctness, because only it has known ground truth. | The set records which entries are correctness-scored. | [Q3] |

### FR12 — Reference implementation

| ID | Requirement | Pass/fail criterion | Source |
|----|-------------|---------------------|--------|
| FR12.1 | The reference script shall be absorbed into the package as the reference implementation the tests compare against, and shall keep an importable module name. | The module is inside the package and importable by name. | [Q7], affirmed practice |
| FR12.2 | Its output shall be pinned by digest permanently, and that pin shall be in place before the file is modified in any way. | The pinned digest test exists and passes before any edit to the file. | [Q7], affirmed practice |
| FR12.3 | Its committed figures shall be the reference FR4.2 compares against. | FR4.2's assertions read those figures. | [Q7] |
| FR12.4 | It shall be brought under version control. | The file is tracked. | [Q8] of practices discovery, mandated rule |

## Non-Functional Requirements

| ID | Requirement | Measurable target | Source |
|----|-------------|-------------------|--------|
| NFR1 | Determinism of generation | Two runs at the same seed produce byte-identical output for the world and the manifest. | `TC-7`, mandated rule |
| NFR2 | Reproducibility of the governed answer | Three governed runs in one invocation produce identical answers, character for character. | `VC-2`, [Q4] |
| NFR3 | Correctness of the governed answer | Diff against the ground-truth manifest is exactly zero. | `VC-1` |
| NFR4 | Auditability | 100% of governed prose claims resolve to a metric version, a graph path, a policy citation, and a lineage identifier. | `VC-6` |
| NFR5 | Six-rate fidelity | Each of the six rates within **±1** percentage point of its committed reference figure; ordering preserved; spread ratio within its confirmed band. Shape check, subordinate to `VC-1`. | `VC-3`, **narrowed from ±2 2026-09-22** |
| NFR6 | Ungoverned sample size | At least 20 distinct model calls per reported distribution. | `OC-1`, [Q4] of practices discovery |
| NFR7 | Ungoverned variance expectation | Stated before any run and reported against, not passed or failed: at least 5 distinct answer values across 20 runs, and a spread of at least 5 percentage points between the lowest and highest. Observed values are reported alongside these. | [Q6] |
| NFR8 | Test-run independence from model access | The default test command completes with no credentials configured, no network access to a model provider, and zero spend. | Affirmed practice, `LC-2` |
| NFR9 | Clone-and-run | On a clean clone with a Python 3.11-or-newer virtual environment, `pip install -r requirements.txt` followed by the documented run command succeeds, with no undocumented manual step. | `LC-2`, mandated rule, narrowed per [Q1] |
| NFR10 | Interpreter floor | The package runs on Python 3.11 or newer. | `TC-1`, mandated rule |
| NFR11 | Dependency reproducibility | Every dependency pinned to an exact version; every package real and published. | `TC-2`, `TC-3`, mandated rules |
| NFR12 | Data confidentiality | Zero real protected health information or personally identifiable information in the repository at any point. | `DC-1`, forbidden rule |
| NFR13 | Test independence | No test depends on being first to draw from a shared random stream; the suite passes in any order. | Affirmed practice |
| NFR14 | Output portability | All output is plain ASCII; the comparison table renders in an 80-column terminal. | Concept sketches |
| NFR15 | Observability of a long run | Progress is reported at each stage boundary and per ungoverned iteration, so no interval longer than one model call passes without output. | Concept sketches |

## Constraints

Twenty-five constraints are recorded in the constraint register
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/feasibility/constraint-register.md`)
and are not restated here. Seventeen mandated and seven forbidden rules were promoted to project
memory at the practices-discovery gate and bind every downstream stage automatically.

Two constraint clarifications belong to this stage:

- **`LC-2` is narrowed, deliberately and on the record.** Clone-and-run means installation and
  invocation work correctly *given the documented prerequisites*, and model access is one of those
  prerequisites. The bare command failing informatively without credentials is correct behaviour,
  not a breach. This resolves the Major review finding carried from the concept sketches; the
  mandated rule's wording already says "the documented run command" rather than "the bare
  command", so this narrowing is consistent with it rather than an override. [Q1]
- **The licence is Apache-2.0.** This resolves the choice the mandated licence rule left open.
  [Q8]

## Assumptions

| # | Assumption | Rationale | Risk if wrong |
|---|-----------|-----------|---------------|
| A1 | Real payor column-naming conventions can be grounded in reference material or domain judgement at build time. | `VC-7` requires realistic ambiguity, and no source for those conventions exists in this workspace. | FR2.2 becomes unverifiable, and the ungoverned failure risks looking rigged. |
| A2 | The intended Bedrock model is enabled and accessible in this account. | Never tested; only `boto3`'s absence was established. | FR7 cannot run; FR1 through FR6 and FR12 are unaffected. |
| A3 | The new generator produces a materially different world than the reference implementation. | This is what makes NFR5's ±2-point tolerance meaningful rather than slack. If the worlds were identical the rates should match exactly. | The tolerance would silently absorb real compiler defects. |
| A4 | Approximately fifty refusal-scored questions can be authored without ground truth for each. | Follows from [Q3]: refusal scoring needs an expectation, not a computed answer. | FR11 becomes materially larger work than scoped. |
| A5 | The expected variance band in NFR7 is a reasonable prior. | Set before observation on purpose, so it cannot be fitted to the result. It is an expectation, not a threshold. | The band is wrong and the report says so, which is the intended behaviour. |

## Out of Scope

Deferred as fast-follow, not cancelled: a web user interface; a hosted graph database in place of
the in-process graph; the additional use cases numbered 2 through 9 in the reference documents;
and live exposure of the governed tools as a running server. Recorded in the approved scope
document; restated here so no downstream stage readmits them.

Also out of scope by consequence rather than by decision: continuous integration and any
merge gate, since the affirmed practices record that nothing gates a merge today and the checks
run locally.

## Open Questions

| # | Question | Blocks | Owner |
|---|----------|--------|-------|
| OQ1 | Where are the real payor column-naming conventions sourced from? | FR2.2, and therefore the credibility of `VC-7` | cc (cc) |
| OQ2 | Is the intended Bedrock model enabled in this account? | FR7 entirely | cc (cc) |
| OQ3 | Is the ground-truth manifest committed to the repository or regenerated on each run? | FR1.4's artifact placement, and whether an ignore rule is needed | cc (cc) |
| OQ4 | Where does a model-response cache live, and what scrub does it get if the repository is shared? | FR8.3's caching allowance; unresolved from practices discovery | cc (cc) |
| OQ5 | What resource limits apply to the ungoverned harness, and how is a tripped limit recorded so it is an excluded run rather than a semantic failure? | FR8.5, and the honesty of the distribution | cc (cc) |
| OQ6 | What publication target will the repository have? | Deferred by [Q8] of practices discovery; blocks nothing in this build | cc (cc) |
| OQ7 | Does the provisional working name stay unbranded for a customer-facing proof of concept? | FR10.3's wording only | cc (cc) |
| OQ8 | How strict should type checking be configured? | Tooling configuration; unresolved from practices discovery | cc (cc) |

`OQ1` and `OQ2` are the two that gate real work. `OQ1` blocks the warehouse's design; `OQ2` blocks
both harnesses. Neither blocks the generator, the semantic layer, the six-rate reproduction, the
ontology, or the reference implementation — which is most of the confirmed build order.
