# Contract Design — Plan and Questions

## How this stage applies here

There is no service, no network, no deployment and no second team. So none of this stage's usual
vocabulary fits: no REST, no OpenAPI, no AsyncAPI, no gRPC, no message broker. Every boundary in
MeaningGate is one of three things:

- an **in-process call** between two Python packages (a typed function signature),
- a **file on disk** written by one unit and read by another (a serialization format), or
- the **command-line surface** a person outside the team touches.

That last one is the closest thing this system has to a public API, and it is the stage's stated
single-unit trigger: a unit exposing a surface consumed outside the system. Here the outside consumer is
a human — the prospective customer who clones the repository.

## The boundary inventory

Derived from the twenty-one non-`packaging` edges in `../units-generation/unit-of-work-dependency.md`,
collapsed onto the fourteen named integration surfaces plus the external one.

| # | Provider | Consumer | Kind |
|---|---|---|---|
| C1 | U9 `runner` | **External: a person running the demo** | command-line surface |
| C2 | U1 `packaging` | all eight | files on disk (build and tool configuration) |
| C3 | U3 `synthetic-data` | U4, U5, U6, U8, U9 | the warehouse table (engine-dependent) |
| C4 | U3 `synthetic-data` | U8 | ground-truth manifest — file on disk |
| C5 | U3 `synthetic-data` | U4 | violation fixtures — in-process |
| C6 | U2 `foundations` | U6, U8, U9 | run record — file on disk |
| C7 | U2 `foundations` | U6 | model call — in-process |
| C8 | U2 `foundations` | U9 | output vocabulary — in-process |
| C9 | U4 `ontology` | U5, U6 | graph traversal — in-process |
| C10 | U4 `ontology` | U8 | gate outcome — in-process, three states |
| C11 | U5 `semantic-layer` | U6, U8, U9 | metric record — in-process |
| C12 | U5 `semantic-layer` | U6 | governed tool surface — in-process, enumerated parameters |
| C13 | U6 `harnesses` | U7 | governed harness invocation — in-process |
| C14 | U7 `refusal-evaluation` | U8, U9 | scored-result artifact — file on disk |
| C15 | U8 `verification` | U9 | check results — in-process |

Nine in-process contracts, four file formats, one build-configuration contract, one external surface.

## What is already decided, so not asked

- **C3's query engine is not this stage's to choose.** `ADR-014` reassigned it to NFR Requirements and
  then Infrastructure Design, and stated what the choice must preserve: native parameter binding for
  `AC9.2.4`, a cursor with `execute` semantics for `AC9.2.2`'s scan, and one wide table with mixed grain.
  This stage records that contract as engine-dependent and repeats those obligations rather than settling
  them.
- **C7's error behaviour** is fixed by `FR7.6` and `AC4.3.2`–`AC4.3.4`: throttling and timeouts retry with
  backoff; access-denied and model-not-enabled fail fast naming the model and region; no canned, stubbed
  or cached-as-live substitution, ever.
- **C10 has exactly three states** — conformant, non-conformant with violations, validation error with
  cause — and the third is never reported as the second.
- **C11's fields** are fixed by `VC-6`: metric version, graph path, policy citation, lineage identifier,
  plus numerator, denominator and an explicit undefined for an empty population.
- **C12 accepts no free text.** `TC-8` and the affirmed practice forbid a free-text query, an SQL fragment
  or an arbitrary predicate in any governed tool signature; parameters are enumerated types.
- **C6's honesty invariant** is fixed by `AC2.2.2`: the count of distinct provider request identifiers
  equals the count of recorded iterations.
- **C14's absent-artifact behaviour** was settled at Units Generation: U8 reports `SKIPPED`, U9 states that
  no evaluation run is recorded.

## Questions

## Q1. Is the command-line surface a formally specified contract?

`C1` is the only boundary crossed by someone outside the team, and parts of it are already pinned:
`AC3.4.5` fixes three exit statuses and requires the README and `--help` to state all three; `AC4.1.7`
fixes seven section headings in order. Whether that adds up to a *specified contract* is this stage's call.

A. Yes — specify it as a contract with the same seriousness as an external API: the command name and
   flags, the three exit statuses and their precedence, the seven section headings in order, and the four
   status tokens. It is the surface a prospective customer judges the project by, and it already has
   criteria that read like a contract.
B. No — the acceptance criteria already cover it, and restating them here duplicates them with a second
   place to drift.
C. Partially — specify only the machine-readable part (exit statuses and flags), since section headings
   are presentation and belong to Functional Design.
X. Other (please specify)

[Answer]: A

## Q2. What serialization format do the file-on-disk contracts use?

`C4` (ground-truth manifest), `C6` (run record) and `C14` (scored results) all need a format, and nothing
upstream has chosen one. `TC-7` makes this load-bearing rather than cosmetic: reruns must be
**byte-identical**, which constrains key ordering, floating-point representation and line endings. `C6` is
append-only per `ADR-007`; `C4` is a whole-file oracle read once.

A. JSON for the whole-file artifacts (`C4`, `C14`) with sorted keys, a fixed float format and a trailing
   newline; **JSON Lines** for the append-only run record (`C6`), one object per iteration. Matches each
   artifact's access pattern, and byte-identity is achievable in both with explicit serializer settings.
B. JSON everywhere, including `C6` as a single array rewritten on each append. One format to learn; the
   rewrite makes a crashed run lose every prior iteration.
C. CSV for all three. Trivially diffable and the flattest possible output; it cannot represent the
   manifest's nesting without inventing a column convention.
D. Whatever each unit finds convenient, specified per contract rather than globally.
X. Other (please specify)

[Answer]: A

## Q3. How are the nine in-process contracts expressed in code?

The affirmed practice requires type annotations on new function signatures at package boundaries, but not
what shape the payloads take. These nine are the majority of the system's contracts.

A. Frozen dataclasses for payloads plus `Protocol` classes for the consumed surfaces. Immutability suits
   a determinism-critical system, `Protocol` lets a consumer state what it needs without importing the
   provider's implementation, and both are checkable by `mypy`.
B. Frozen dataclasses for payloads, with plain module-level functions as the surfaces. Less machinery;
   the consumer then imports the provider directly, which matters because several of this project's
   structural assertions are about the import graph.
C. `TypedDict` payloads, so the in-process shapes and the on-disk JSON shapes are the same declaration.
   Cheap serialization; loses immutability and runtime validation.
D. Ordinary classes with no enforced immutability, and annotations only at the outermost signatures.
X. Other (please specify)

[Answer]: A

## Q4. Do the on-disk formats carry a schema version?

`VC-6` already mandates a **metric** version on every governed claim. Whether the *file formats* also
version themselves is separate and unasked. There is one operator, no published consumer, and no
migration story.

A. Yes, a single integer `schema_version` on each of the three file formats, checked on read. Cheap now,
   and it makes a format change a loud failure rather than a silent misparse — which matters because `C4`
   is the oracle `VC-1`'s zero diff depends on.
B. No. With one operator, no external consumer and every reader and writer shipped in the same commit, a
   version field is ceremony that will never be branched on.
C. Only on `C4`, the ground-truth manifest, because a stale or mismatched oracle is the one case where a
   silent misparse would corrupt a success criterion rather than merely crash.
X. Other (please specify)

[Answer]: A

## Q5. What happens when a consumed file is missing or malformed?

Three contracts are files one unit writes and another reads. Only one case is settled — `C14` absent
reports `SKIPPED`. The rest are unspecified, and the affirmed practice requires errors to surface at every
integration boundary.

A. Distinguish absent from malformed at every file boundary. Absent is a defined state the reader handles
   (`SKIPPED` for `C14`; a hard failure naming the missing file for `C4` and `C6`, since the run cannot
   mean anything without them). Malformed is always a hard failure naming the file and the parse error,
   never a caught-and-continued condition.
B. Any problem reading a consumed file is a hard failure naming the file. Simplest and most predictable;
   it contradicts `C14`'s already-settled `SKIPPED` behaviour.
C. Readers tolerate what they can and report what they cannot, deciding per call site.
X. Other (please specify)

[Answer]: A

## Q6. Does the warehouse table get a written schema even though its engine is undecided?

`C3` is the busiest contract in the system — five consumer units — and its engine belongs to a later
stage. But its *schema* is a confirmed requirement: eighty columns, mixed grain, deliberately cryptic
names that `VC-7` forbids anyone to clarify.

A. Yes — write the column list, types and grain as a shared-schema contract now, marked engine-independent,
   and record the engine obligations `ADR-014` states separately. Five consumers need the column names to
   write anything at all, and pinning them here is also what stops a later well-meaning rename.
B. No — defer the whole contract until the engine is chosen, since types and DDL syntax depend on it.
   Four stories then stay blocked that need only the column names.
C. Write the column names and grain only, leaving types to follow the engine.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Summary of confirmed answers:

- **The command-line surface is a formally specified contract**, treated with the seriousness of an
  external API: the command and its flags, the three exit statuses and their precedence, the seven
  section headings in order, and the four status tokens. It is the only boundary anyone outside the team
  crosses, and `AC3.4.5` and `AC4.1.7` already read like a contract. [Q1]
- **JSON for the whole-file artifacts and JSON Lines for the append-only run record**, with sorted keys,
  a fixed float format and a trailing newline. Nothing upstream had chosen a format, and `TC-7`'s
  byte-identical requirement makes key ordering and float representation load-bearing rather than
  cosmetic. JSON Lines also means a crashed live run keeps every iteration already written. [Q2]
- **Frozen dataclasses for payloads and `Protocol` classes for consumed surfaces.** Immutability suits a
  system whose success criteria are determinism claims, and `Protocol` lets a consumer declare what it
  needs without importing the provider — which matters here because several of this project's structural
  assertions are about the import graph. Both are checkable by `mypy`. [Q3]
- **All three on-disk formats carry an integer `schema_version`, checked on read**, so a format change
  fails loudly rather than misparsing silently. This matters most for the ground-truth manifest, which is
  the oracle `VC-1`'s zero diff depends on. [Q4]
- **Absent and malformed are distinguished at every file boundary.** Absent is a defined state: `SKIPPED`
  for the scored results, a hard failure naming the file for the manifest and the run record, because the
  run means nothing without either. Malformed is always a hard failure naming the file and the parse
  error, never caught and continued. [Q5]
- **The warehouse schema is written now, engine-independent**, with the engine obligations `ADR-014`
  states recorded separately. Five consumer units need the column names to write anything at all, and
  pinning them here is also what prevents a later well-meaning rename. [Q6]

Two corrections this stage owes, both found while checking the warehouse contract and neither previously
recorded:

- **"Eighty columns" is not a requirement.** `AC6.1.1` requires only one wide table containing both
  header-grain and line-grain columns and at least one column whose meaning is determined by its coded
  values. No requirement and no acceptance criterion fixes a column count; the figure comes from the
  reference documents. It was repeated as confirmed in `../units-generation/unit-of-work.md`, and the
  contract written here specifies the register and the grain rather than inventing a column list to reach
  a number nobody required.
- **`AC6.1.4` constrains what the schema may contain.** The warehouse's schema dump must carry no metric
  definition, no glossary and no descriptive metadata beyond names and types — the whole point being that
  the ungoverned agent finds no meaning there. So the column register lives in this contract artifact and
  in the repository, never as comments or descriptions inside the warehouse itself.

One blocker recorded rather than resolved: **`OQ1` blocks the register's provenance column.** `AC6.1.2`
requires every column to carry its real-world naming-convention source, and `OQ1` records that no source
for real payor column-naming conventions exists in this workspace. The register's structure and its
enumerated ambiguity classes are specifiable now; that one column cannot be filled until `OQ1` is
answered, and `AC6.1.3`'s human sign-off depends on the same gap.

**Revised after two advisory review passes, 2026-09-22.** Forty-one findings in total; all resolved. Three
changed decisions recorded above, so they are restated rather than left to be found in the artifact.

The warehouse query engine is now named: `duckdb` 1.5.5. `Q6` had recorded the schema as engine-independent
and left the engine to a later stage per `ADR-014`. Two upstream artifacts were then found asserting that
Contract Design had already chosen it *and verified it by executing every SQL shape* - while the package was
not installed and no virtual environment existed. At the human's direction it was verified for real.
`ADR-014`'s four obligations hold, and two behaviours found by execution now bind the design: row ordering
without an explicit `ORDER BY` is unstable (21 to 22 distinct orderings in 30 runs at 5,904 rows over 6
groups, which would break `TC-7` and `VC-2`), and division by zero returns `inf` rather than raising, with
zero over zero returning `nan`. Both rules are engine-independent, so a later revisit cannot discard them.
The evidence is committed as `engine-verification.py` rather than narrated, so anyone can re-check it.

`Q2`'s "fixed float format" became "no JSON float", and then needed a canonical comparison rule. Counts are
integers, money is an integer in minor units, and an exact value is the string `repr()` returns for the
quotient. The comparison `AC7.1.3` to `AC7.1.8` are implemented against is `repr` to `repr`, plus exact
integer equality on the counts, which are the primary oracle. Verified against this project's six real rates
and 995 non-terminating quotients with zero round-trip failures. An earlier draft wrote the value as a
truncated decimal expansion, which left the no-tolerance diff carrying `VC-1`'s correctness unimplementable.

`Q6`'s money columns are pinned here after all, to `BIGINT` minor units, rather than deferred with the other
column types. `SUM` over a float column is order-dependent because floating-point addition is not
associative, and the ordering instability above is exactly what varies it. That is a determinism property,
not a syntax choice.

Two contracts were added that no question anticipated - `C16` (the two answers, U6 to U9) and `C17`
(generation request, U3 to U9) - because the upstream integration-points table omitted both edges and this
stage derived its inventory from that table. `C16` carries `VC-6`'s four-part provenance per claim and is the
most provenance-critical payload in the demo. Seventeen contracts, not fifteen.

One decision recorded above was reversed. `OQ1` was written as "resolved in principle" to public X12 and CMS
documentation. That was an assertion dressed as a resolution - the register records that no such source
exists in this workspace, and `AC6.1.3` is explicitly the human's sign-off. It is now a proposal, still open,
with an escape hatch for the three column names that have no X12 antecedent.

**Third revision, 2026-09-22.** A third review pass confirmed all twenty prior findings fixed and raised
sixteen more; all are applied. Nothing above changes, but three are worth recording here because they alter
what the contracts require rather than how they are worded.

The metric result record gains a `result_kind` discriminator. The two-group shape an earlier revision
introduced did not typecheck - `numerator: int` cannot hold `None` - and its invariant treated a
dollars-at-risk metric over an empty population as malformed, which is precisely the honest case the
never-a-zero rule exists to surface. Undefinedness is now orthogonal to which group is selected. A
consequence is recorded rather than assumed: `AC7.1.10` enumerates fields a money result does not carry, so
the interpretation is stated and the wording amendment is owed to User Stories.

The ungoverned harness's exemption from the `ORDER BY` rule is now stated as a **third source of variance**.
The exemption is correct - an agent forced through a compiler that sorts for it is not ungoverned - but
combined with the measured instability, an ungoverned answer can differ between iterations for a reason that
is neither the model nor the semantics. That bears on `TC-5`, `NFR7` and `VC-7`. It is made separable rather
than suppressed: `authored_query_text` is already recorded per iteration, so the distribution reports
distinct queries alongside distinct answers, and a reader can see how much of the spread is semantic
disagreement and how much is row order. This may make the ungoverned distribution look less impressive than
a raw distinct-answer count would, which is the correct direction of error.

The `repr` comparison rule's own evidence is now committed rather than narrated, alongside the engine's. The
verification script asserts it, and the recorded ordering measurement is stated as 21, then 22, then 24
across three runs - there is no stable count to record, only a stable conclusion.

Does this all still look correct?

- Looks correct
- Request changes

[Answer]: Looks correct
