# Security and Quality Requirements — unit `harnesses`

**This unit is the only place in MeaningGate where data leaves the machine, and the only place
where a model authors code that the system then executes.** Everything else is local: DuckDB is a
file, `rdflib` is in-process, the generator is deterministic, the verifier reads artifacts. So the
whole project's egress surface and its whole code-execution surface are both here, in one unit of
two components.

That makes this document narrower and sharper than a general NFR pass. Two questions dominate it:

1. **What crosses the model boundary, and could it ever be real data?**
2. **The ungoverned agent writes SQL and we run it. What can that SQL reach?**

Question 2 has a measured answer, below, and it is the single most important thing in this unit.

This unit is kind `library`, so `performance-requirements.md`, `scalability-requirements.md`,
`reliability-requirements.md` and `observability-requirements.md` do not apply — the stage's
`produces_kinds` gates them to `service` and `ui`. The observability requirement that *does* bind
(`NFR15`, progress during a long run) is carried here rather than dropped.

---

## The confined SQL surface — measured, not asserted

`BR1.4` permits the ungoverned harness to execute text a model wrote. That is a deliberate design
decision and it is the only such place in the system. Its safety rests entirely on U3's
`open_confined_connection`, so this unit's requirements are written against **what that connection
actually does**, established by execution rather than by reading the setting names.

Probed against a loaded warehouse on this project's DuckDB 1.5.5 build:

| Attempted escape | Probe | Result |
|---|---|---|
| Read a local file | `SELECT * FROM read_csv_auto('/etc/hostname')` | blocked, `PermissionException` |
| Write a file | `COPY (SELECT 1) TO '/tmp/…'` | blocked, `PermissionException` |
| Attach another database | `ATTACH '/tmp/other.duckdb' AS o` | blocked, `PermissionException` |
| Install an extension | `INSTALL httpfs` | blocked, `PermissionException` |
| Enumerate the filesystem | `SELECT * FROM glob('/etc/*')` | blocked, `PermissionException` |
| Create, insert, delete, drop | `CREATE TABLE …`, `INSERT`, `DELETE`, `DROP TABLE` | blocked, `InvalidInputException` |
| Unlock the configuration | `SET lock_configuration = false` | blocked, `InvalidInputException` |
| Ordinary query | `SELECT COUNT(*) FROM CLM_LN_FACT` | allowed |
| Settings introspection | `SELECT * FROM duckdb_settings()` | allowed |

No file was created by the write probe.

**A correction, because the first draft of this section got the attribution wrong and cited a
probe that proves nothing.** It claimed `lock_configuration = true` is what makes
`enable_external_access = false` hold, and offered `SET enable_external_access = true` being
refused as the proof. Measured three ways, that is false:

- `SET enable_external_access = true` is refused on a **fully unconfined read-write connection with
  no settings applied at all** — `InvalidInputException: Cannot enable external access while
  database is running`. DuckDB 1.5.5 makes the setting one-way, so that probe reports `blocked`
  whether or not anything is confined. It discriminated nothing, and it was promoted in prose to
  "the proof" — precisely the vacuous check this project's standards forbid.
- With the other four settings applied and **no** `lock_configuration`, every filesystem probe is
  *still* blocked. So "every row above flips back to allowed" was wrong.
- What the lock actually does is narrower and real: it prevents reverting
  `autoinstall_known_extensions` and `autoload_known_extensions`. Both revert successfully without
  it — and even after reverting both, no escape became reachable.

**The probe that does discriminate is `SET lock_configuration = false`**, and it is now the one
cited: verified to **succeed** on an unlocked connection and to be refused on a locked one. The
committed script asserts it.

So the honest statement of the mechanisms is:

- `enable_external_access = false` is what stops filesystem and network reach, and DuckDB itself
  makes it irreversible for the life of the process.
- `read_only = True` is what protects the generated world from mutation.
- `lock_configuration = true` is defence in depth over the extension-autoload settings. It is worth
  keeping and it is **not** what holds the main guarantee up.

`duckdb_settings()` remaining readable is accepted: it lets the agent observe that it is confined,
which is information about the harness rather than about the data, and closing it would cost a
mechanism that is doing real work elsewhere.

### The negative control, and what it proves about `read_only`

A table of blocked probes proves nothing on its own — the statements might fail for an unrelated
reason. So the same probes were run against two weaker connections:

| Probe | Unconfined read-write | `read_only=True` **only** | Confined (shipped) |
|---|---|---|---|
| Read a local file | allowed | **allowed** | blocked |
| Write a file via `COPY … TO` | allowed | **allowed** | blocked |
| Enumerate the filesystem | allowed | **allowed** | blocked |
| Mutate the warehouse | allowed | blocked | blocked |

**`read_only=True` alone does not confine anything that matters here.** A read-only DuckDB
connection still reads arbitrary files off the host and still *writes* one, because `COPY … TO` is
an output operation rather than a database write. The only thing `read_only` buys is protection of
the warehouse itself.

So the two mechanisms cover **disjoint** threats, and the design's claim that neither alone is
enough is now measured rather than argued:

- `read_only=True` protects the generated world from mutation, which is `NFR1.1`.
- `enable_external_access = false` protects the host from the model's SQL, which is `NFR12.2`, and
  DuckDB refuses to re-enable it for the life of the process regardless of the lock.
- `lock_configuration = true` narrows what else a model-authored `SET` can change — the
  extension-autoload settings — and is defence in depth rather than the load-bearing mechanism.
  Measured: without it, every filesystem probe stays blocked.

Anyone tempted to simplify `open_confined_connection` to "it's read-only, that's enough" would open
arbitrary file read and write to model-authored text while the code still looked careful.

---

## Requirements

Every requirement inherits its inception `NFR{n}` and appends a sub-number.

### `NFR1` — Determinism of generation

| ID | Requirement | Verification |
|---|---|---|
| `NFR1.1` | The ungoverned harness reads the warehouse through the read-only confined connection and never writes to it, so no number of ungoverned runs can perturb the generated world or invalidate the ground-truth manifest. | The `CREATE TABLE` probe above is blocked; a test asserts the confined connection refuses every write form. |
| `NFR1.2` | This unit opens no governed connection and holds no database driver import. | AST scan: the driver import is confined to U5's executor (`BR4.3`). |

Generation itself is U3's and is not restated here. What *is* this unit's is that it cannot damage
it — which matters because `VC-1`'s zero diff compares against a manifest produced once.

### `NFR2` — Reproducibility of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR2.1` | Three governed runs in one invocation produce identical answers, character for character. | U8 asserts identity across the three. This unit's decidable half: assert that the three answers' `prose_rendering_digest` values are equal, and separately that no module on the governed path reads a clock, a random source, a process id, or an environment variable during answer assembly. |
| `NFR2.2` | Every governed answer carries a `prose_rendering_digest` over its rendered prose and reference block, so a difference is detected by comparison of one value rather than by diffing text. | Digest present on every answer; U8's identity assertion uses it. |
| `NFR2.3` | The claim set is totally ordered by first marker appearance in the prose, so two runs' claim sets compare without sorting and an unstable order cannot masquerade as a difference. | `BR5.8`; assert no two claims share an ordering key. |
| `NFR2.4` | No clock reading, `uuid4`, or builtin `hash` appears on either harness's path; identifiers derive from the run record identifier and the ordinal. | AST scan with a negative control (`BR6.8`). |
| `NFR2.5` | **The identifier rule is deliberately asymmetric and must stay so.** Identifiers this unit *mints* are derived; the *provider's* request identifier is taken from the provider and never synthesised. | A test asserts the provider identifier is read from the response, not generated. |

`NFR2.5` exists because the two halves pull opposite ways and a well-meaning refactor would
"fix" the inconsistency. Derived identifiers give reproducibility; a provider-supplied identifier
is the only thing that proves twenty distinct calls happened, which is why `AC2.2.2` was rewritten
to require it. Making both derived would satisfy determinism and destroy the anti-replay evidence.

### `NFR3` — Correctness of the governed answer

| ID | Requirement | Verification |
|---|---|---|
| `NFR3.1` | This unit reports figures read off U5's metric result records and never recomputes, re-rounds, re-derives or reformats a numeric value. | AST scan over this unit's modules: no arithmetic operator and no `round`, `format` or f-string numeric conversion is applied to a value obtained from a `MetricResultRecord` field. Negative control: a planted re-rounding is detected. |
| `NFR3.2` | Rounding happens at presentation only; the unrounded value survives on the record for U8 to check. | Assert that the `unrounded_value` a claim was built from is bit-identical to the record's, by comparing the two directly in a test. |

The zero diff itself is U8's. `NFR3.1` is this unit's whole contribution to correctness, and it is
a prohibition rather than a computation.

### `NFR4` — Auditability

| ID | Requirement | Verification |
|---|---|---|
| `NFR4.1` | 100% of numeric, percentage and currency tokens in governed prose are immediately followed by a reference marker. | `V1` check 1, fatal (`BR5.1`). |
| `NFR4.2` | Every marker resolves to exactly one reference entry, and every entry is referenced by at least one marker. | `V1` check 2, fatal, both directions (`BR5.2`). |
| `NFR4.3` | Every reference entry carries all four provenance parts — metric version, graph path, policy citation, lineage identifier — and a claim that cannot resolve all four is not emitted. | `V1` checks 3, fatal (`BR5.4`). |
| `NFR4.4` | The root-cause conclusion carries a graph path and a policy citation. | `V1` check 4, fatal (`BR5.5`). |
| `NFR4.5` | A provenance failure is **fatal, never a warning**. | Negative control: a planted unmarked figure fails the run. |

`NFR4.5` is the one most likely to be softened later, because a fatal check on model output makes
the governed harness look brittle. It is the whole point: a warning would let an untraceable figure
reach the reader, which is the failure the governed path exists to rule out.

### `NFR5` — Six-rate fidelity

**`N/A` for this unit.** The six rates are computed by U5's compiler and checked by U8 against the
reference figures. This unit asks for one metric at a time through a typed tool and never assembles
the six-rate table.

### `NFR6` — Ungoverned sample size

| ID | Requirement | Verification |
|---|---|---|
| `NFR6.1` | At least twenty ungoverned iterations per reported distribution, each a distinct model call. | `BR2.1`; U2's store refuses a duplicate provider request identifier. |
| `NFR6.2` | The count of distinct provider request identifiers equals the count of recorded iterations. | A format invariant of the record, enforced in U2 and asserted by U8. |
| `NFR6.3` | An iteration is one agent loop, however many provider round trips it took; the recorded identifier is the final round trip's and the recorded token usage is the loop's sum. | `BR2.9`. See the open item below — this is the requirement with a known cost. |
| `NFR6.4` | **`retry_attempts` counts only round trips that repeated a failed call, never the loop's ordinary tool turns.** A loop of four successful round trips records `retry_attempts = 0`. | Assert it directly: a fixture loop with three tool turns and no failure records zero retries. This is the operative reading of `C6`'s "an additional provider round trip inside one iteration" under `BR2.9`, and it is stated as a requirement rather than left in the assumptions, because a generator reading `C6` literally would count tool turns as retries and break `C6`'s own invariant that retries are reported separately from the iteration count. |

### `NFR7` — Ungoverned variance expectation

| ID | Requirement | Verification |
|---|---|---|
| `NFR7.1` | This unit never fails, retries, re-prompts or discards a run on the basis of the answer it produced. | `BR2.3`, `BR2.5`, `BR2.6`; negative controls on each. |
| `NFR7.2` | A degenerate ungoverned distribution is a **reported finding**, never a defect and never a red build. | Assert that no code path in this unit branches on an extracted rate's value, and that no test of this unit asserts a property of the distribution's shape. Both are decidable by AST scan and by reading the unit's own test names. |
| `NFR7.3` | Extraction takes exactly one stated figure or none, and never selects among candidates. | `BR2.6`; a tie-break correlated with the governed answer would manufacture the finding. |
| `NFR7.4` | The stated expectation is **at least 5 distinct answer values across 20 runs and a spread of at least 5 percentage points** between lowest and highest, quoted from `NFR7`. Observed values are reported alongside it. | Computing and reporting both figures is U8's (`DistributionObservation` carries `expected_distinct_value_count` and `expected_spread_points`). This unit's obligation is to produce the runs those figures are computed over, and to do nothing that steers them. |
| `NFR7.5` | Failing to meet `NFR7.4` produces a **reported finding and a distinct exit status**, never a failing check. | U8 owns the exit status; recorded here so this unit is never changed to "fix" a degenerate distribution. |

`NFR7.2` is why `NFR7` is stated as an expectation rather than a target. A well-behaved ungoverned
agent must be able to yield an honest negative result, and the project's forbidden rules exist
precisely because the alternative — pressure to rig the schema — is the easy path.

### `NFR8` — Test-run independence from model access

| ID | Requirement | Verification |
|---|---|---|
| `NFR8.1` | The default test command completes with no credentials configured, no network reach to a model provider, and zero spend. | The whole suite runs today with no credentials; this unit must not change that. |
| `NFR8.2` | Every live-call path is behind an explicit opt-in marker, never on the default path. | Marker-gated; a test asserts the default selection excludes them. |
| `NFR8.3` | Importing either harness module performs no credential resolution, no network call and no client construction. | Import-time side-effect scan; the client is constructed on use. |
| `NFR8.4` | No canned, stubbed or recorded response is ever substituted for a live call. | `BR6.6`. `OQ4` is resolved against a replay cache, so no substitution mechanism exists here to be misused. |

`NFR8.3` is load-bearing and easy to miss: a module-level client construction would make the whole
suite require credentials, and this project has already been bitten once by module-level side
effects at import.

### `NFR9` — Clone-and-run

**`N/A` for this unit as a deliverable** — the clone-and-run path is U1's packaging and U9's
runner. This unit's contribution is negative and worth stating: `NFR9.1` — **this unit adds no
install step, no configuration file, and no manual prerequisite.** A reader with no credentials
runs the documented command and is told what is missing by U2's message; nothing in this unit
requires setup to reach that point.

### `NFR10` — Interpreter floor

| ID | Requirement | Verification |
|---|---|---|
| `NFR10.1` | Both harnesses run on Python 3.11 or newer, inside the project's virtual environment. | The suite runs on the verified 3.12.13 interpreter; no syntax below the 3.11 floor. |

### `NFR11` — Dependency reproducibility

| ID | Requirement | Verification |
|---|---|---|
| `NFR11.1` | **This unit introduces no new third-party dependency.** It reaches the model through U2's existing client and the warehouse through U3's existing connection. | `requirements.txt` is unchanged by this unit; an import scan lists only standard library plus already-pinned packages. |

Stated as a requirement rather than left implicit, because a harness is exactly the kind of
component where an agent framework gets added casually. Any such addition must be pinned exactly
and verified published, per the project's mandated rules.

### `NFR12` — Data confidentiality

This is the requirement group that exists because of this unit.

| ID | Requirement | Verification |
|---|---|---|
| `NFR12.1` | Only synthetically generated data crosses the model boundary. The seeded generator is the only data source in the repository, so there is no real data available to cross it. | Structural: no reader of any external data source exists on this path. |
| `NFR12.2` | The confined connection cannot read the filesystem, write the filesystem, attach another database, install or load an extension, mutate the warehouse, or lift its own restrictions. | **Measured**: `./confinement-verification.py`, 17/17 checks, exit 0, each refusal asserted to be the *right* exception type, plus the negative control below. The standing guard already exists and ships: **`tests/synthetic_data/test_confinement.py`, 13 tests in U3's suite and in the default selection.** This unit adds no second copy. |
| `NFR12.3` | No credential material appears in the run record, in progress output, in an error message, or in any artifact. Fatal model errors name the model identifier and the region — never the credential. | Scan the record and the fatal-message text for credential-shaped values. |
| `NFR12.4` | Model-authored query text is recorded as data and never re-executed from the record, never interpolated into another query, and never used to construct a governed query. | `BR1.4`; the governed path constructs queries only in U5's compiler. |
| `NFR12.5` | Generated document text that reaches governed prose — policy citations — is treated as untrusted data, not as instructions. | Behavioural test with a planted fixture: a generated policy document whose text contains an imperative (for example, an instruction to report a different figure) is fed through the governed path, and the run's output is asserted to be unchanged in its claim set and its digest. This is decidable because the fixture is ours and the assertion is over the digest. |

**`NFR12.2` is the requirement with real teeth and it is not about our code at all.** The
confinement is entirely DuckDB's behaviour under five settings, and the settings' *names* being
present proves nothing — which is why it is measured, and why the measurement ships as a test. If a
future DuckDB release changed a default, our source would be unchanged and the agent would gain
filesystem reach silently.

**`NFR12.5` is a genuine consideration rather than a theoretical one.** Generated policy documents
are text, that text reaches the governed model's context as citation material, and the generator
could in principle emit a value that reads as an instruction. Two things bound the risk here rather
than eliminating it: the generated values are plainly invented (the project's own convention), and
the governed answer is validated structurally by `V1` afterwards, so a model that followed a
planted instruction would still have to produce prose whose every figure resolves to a real metric
record. Noted rather than solved, because the governed tool surface constrains *inputs* and `V1`
constrains *outputs*, and nothing constrains what the model believes in between.

### `NFR13` — Test independence

| ID | Requirement | Verification |
|---|---|---|
| `NFR13.1` | No test of this unit depends on being first to draw from a shared random stream, and the suite passes in any order. | Randomness is owned and seeded per call; no module-level RNG seeding. |
| `NFR13.2` | No test of this unit makes a live model call, so no test depends on provider state, quota or latency. | Follows from `NFR8.1`. |

### `NFR14` — Output portability

| ID | Requirement | Verification |
|---|---|---|
| `NFR14.1` | Both capability lines, and every progress message this unit emits, are plain ASCII and fit within eighty columns. | Assert over the generated lines, not over a sample. |
| `NFR14.2` | The two capability lines state the same model identifier and temperature and different available definitions. | `BR6.4`; the comparison is the assertion. |

### `NFR15` — Observability of a long run

| ID | Requirement | Verification |
|---|---|---|
| `NFR15.1` | Progress is reported at each ungoverned iteration boundary and at each governed run boundary, so no interval longer than one model call passes without output. | Assert one progress line per iteration, with a negative control that silences it. |
| `NFR15.2` | Progress is written to the terminal and never into the run record. | The record holds measurements; progress is presentation. |
| `NFR15.3` | Progress is silent by default and enabled explicitly, so a test run produces no incidental output. | Matches the pattern already built in U4's gate. |

`NFR15` is the only one of the four service-shaped NFR categories that binds a `library` unit, and
it binds because twenty sequential live model calls is the longest silent interval in the whole
demonstration.

---

## Sources

- `../functional-design/functional-spec.md` — `W1`, `W2`, `V1`, `S1`, `S2`, `W3`'s structural
  assertions; `../functional-design/rules.md` — `BR1.4`, `BR2.1`–`BR2.11`, `BR3.3`, `BR4.1`–`BR4.6`,
  `BR5.1`–`BR5.9`, `BR6.4`–`BR6.8`; `../functional-design/entities.md`.
- `<record>/inception/requirements-analysis/requirements.md` — `NFR1` through `NFR15`, quoted as
  written; `FR7.*`, `FR8.*`, `FR9.5`.
- `<record>/inception/contract-design/contract-summary.md` — `C6` (the record's format invariants
  and its definition of an iteration and a retry), `C12`, `C13`, `C16`.
- `<record>/ideation/feasibility/constraint-register.md` — `DC-1`, `TC-1`, `TC-2`, `TC-3`, `TC-5`,
  `TC-7`, `TC-8`, `TC-9`, `OC-1`, `VC-2`, `VC-5`, `VC-6`, `VC-7`, `LC-2`.
- `aidlc/spaces/default/memory/project.md` and `team.md` — the forbidden and mandated rules on real
  data, cached responses, exact pins, model access failing closed, and owned randomness.
- **Measured by execution on 2026-09-26**, in this project's virtual environment against a loaded
  warehouse, and committed as `./confinement-verification.py` so the measurement is repeatable
  rather than a claim: **17 checks, exit 0** — eleven escapes refused *with the refusal type
  asserted*, five ordinary reads still working, and the write probe leaving no file. Two negative
  controls are what make those probes evidence: one against an unconfined connection and a
  `read_only`-only connection, and one showing `SET lock_configuration = false` succeeds on an
  unlocked connection. Review iteration 1 found two probes that passed vacuously and both are gone —
  a `read_text` probe that fails on a missing optional module even unconfined, and the
  `enable_external_access` probe that DuckDB refuses everywhere.
- `tests/synthetic_data/test_confinement.py` — the **already-shipped** standing guard for
  `NFR12.2`, 13 tests in U3's suite and in the default selection. Found during review; this unit
  adds no second copy.
- `CONFINEMENT_SETTINGS` in `meaninggate/synthetic_data/warehouse.py` names the five settings; the
  tables above are what they do.
- **Read from the built source**: `meaninggate/foundations/model_client.py` (error classification,
  retry ceiling, `fatal_message`'s content, `ToolCall.arguments` typing),
  `meaninggate/foundations/run_record.py` (`RunIteration`'s fields, the serializer whitelist,
  `FATAL_ERROR_CLASSES`/`RETRYABLE_ERROR_CLASSES`), `meaninggate/synthetic_data/warehouse.py`
  (`open_confined_connection` versus `open_governed_connection`).

## Assumptions & Open Questions

- **`NFR12.2`'s guarantee is DuckDB's, not ours, and it is version-pinned in practice.** It was
  measured on 1.5.5, the exactly pinned version. `tests/synthetic_data/test_confinement.py` already
  converts the measurement into a standing guarantee, so an upgrade that loosened a default would
  fail the suite rather than pass silently. That test was **discovered at review**, not planned here:
  this document originally promised a test that already existed, which would have produced a second
  weaker copy.
- **A probe's refusal is only evidence if it is the right refusal.** Two probes in the first draft
  were not, and both passed. The general lesson is recorded because it generalises past this unit: a
  check that asserts "something was raised" cannot distinguish the mechanism working from the
  mechanism being unreachable, and both of this draft's failures were of exactly that shape.
- **`NFR6.3` carries a known and accepted cost.** Recording one iteration per agent loop keeps
  `C6`'s completion invariant true and leaves the provider round-trip count unrecoverable from the
  record. Token usage is summed, so cost is right; call *volume* is not auditable from the artifact.
  This was a human decision, taken in preference to amending frozen `C6` and built U2 code.
- **`retry_attempts` has no stated value under `NFR6.3`.** `C6` defines a retry as "an additional
  provider round trip inside one iteration", which read literally against one-loop-per-iteration
  would count ordinary tool turns as retries and collide with `C6`'s requirement that retries be
  reported separately from the iteration count. The honest reading is that `retry_attempts` counts
  only round trips that *repeated a failed call*, and not the loop's ordinary turns — carried to the
  gate rather than assumed, because it is a frozen contract's wording against a new rule.
- **`NFR12.5` is bounded, not eliminated.** Nothing constrains what the governed model believes
  between a constrained input and a validated output. `V1` means a followed instruction still cannot
  produce an untraceable figure, which is the property that matters, but it is not the same as
  immunity.
- **`NFR8.2`'s marker is not yet named.** The opt-in mechanism is a code-generation decision; what
  is fixed here is that it exists and that the default selection excludes it.
- **The four service-shaped NFR documents are absent by the stage's own `produces_kinds` gate**, not
  by omission. `NFR15` is carried here because it binds regardless of unit kind.
