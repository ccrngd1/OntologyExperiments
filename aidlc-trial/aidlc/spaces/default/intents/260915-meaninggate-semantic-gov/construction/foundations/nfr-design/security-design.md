# Security Design — unit `foundations`

How the twenty-two `NFRx.y` requirements of `../nfr-requirements/security-requirements.md` are actually
achieved. The governing principle throughout: **make the safe behaviour structural rather than
disciplined.** Every requirement below is satisfied by a shape that makes the unsafe version hard to
write, not by a rule someone has to remember.

There is no authentication or authorization design, because there is nothing to authenticate to — no
service, no listener, one operator (`OC-3`, `Q9`). Designing an auth model here would be fabrication. The
three things that genuinely need designing are the **credential boundary**, the **published record**, and
the **untrusted-text chokepoint**.

---

## D1 — Whitelist serialization: the record cannot carry what it was never given

**Satisfies `NFR12.2`, `NFR12.5`, `NFR12.6`, `NFR1.10`/`BR1.10`.**

The threat is a credential reaching `run-record.jsonl`, which `packaging` deliberately does not gitignore
and which therefore ships with the repository (`NFR12.4`). The obvious failure mode is convenience: dumping
a provider response object, or an exception, straight into the record.

**Design.** Serialization is **field-by-field from a frozen dataclass whose fields are the closed set in
`../functional-design/entities.md`** — never `asdict()` over an arbitrary object, never `__dict__`, never
`repr()` of a provider object or exception.

```text
build_iteration_line(outcome) -> dict:
    # Explicit construction. Every key is named here or it does not exist.
    return {
        "schema_version": 1, "record_kind": "iteration",
        "iteration_identifier": ..., "run_record_identifier": ...,
        "harness_kind": ..., "provider_request_identifier": ...,
        "answer_value": ..., "outcome_kind": ...,
        "model_identifier": ..., "temperature": ...,       # decimal string
        "invocation_timestamp": ..., "token_usage": ...,
        "retry_attempts": ..., "error_class": ...,         # enum VALUE, not the exception
        "authored_query_text": ...,                        # ungoverned only
    }
```

**Why this is the structural version.** A whitelist fails *closed*: a field nobody wrote into the builder
cannot appear in the file, so a future provider-SDK change that starts returning extra metadata cannot leak
it. A blacklist ("strip anything that looks like a secret") fails *open* and depends on the pattern list
being complete. The unit's one writer is the record store, so there is exactly one place this discipline has
to hold.

**`error_class` carries the enum value, never the exception.** A botocore exception's string form can
include request metadata; the record gets `"access_denied"`, one of five enumerated values.

**Checkable:** a test asserts the produced line's key set equals the expected closed set exactly — extra
keys fail. Plus the negative control: a synthetic outcome object carrying an extra `secret_token` attribute
produces a line with no such key.

---

## D2 — A message builder that cannot see the credential

**Satisfies `NFR12.3`, and `NFR8.4`'s least-privilege framing.**

`BR2.1` requires the fatal messages to be **informative** — naming the model identifier and region — while
`NFR12.3` requires them to leak nothing else. Those pull in opposite directions, which is why this is
designed rather than left to prose.

**Design.** Fatal messages are composed by a function whose **only inputs are the error class, the model
identifier and the region**. It never receives, and therefore cannot format, the caught exception, the
resolved credential, or the calling principal.

```text
fatal_message(error_class, model_identifier, region) -> str
    # The underlying exception is NOT a parameter. It cannot be interpolated
    # because it is not in scope.
```

The caught exception is still used — to *classify* — but classification returns an enum, and only the enum
crosses into message construction. This is the same "not in scope" trick that makes the confinement of SQL
checkable elsewhere in this project: the unsafe value is unreachable rather than merely unused.

**Checkable:** construct each fatal class from an exception whose string form contains a sentinel like
`AKIAEXAMPLE...`; assert the sentinel is absent from the message while the model id and region are present.

---

## D3 — One chokepoint for untrusted text

**Satisfies `NFR14.1`, `NFR14.2`, `NFR14.3`. This is the unit's most important design decision.**

The gap `../nfr-requirements/security-requirements.md` identified: `BR3.3` requires every output character
to have an ordinal below 128, and `ESC` is 27. So ANSI escape sequences in a model's answer pass every
existing check and can repaint the terminal a reader is using to judge the demonstration.

**Design — the vocabulary exposes no path that emits untrusted text unneutralised.**

```text
# The ONLY entry point for text that came from outside the project.
render_untrusted(text) -> str:
    # 1. neutralise C0 control characters (keep the terminating LF only)
    # 2. assert every remaining ordinal < 128
    # 3. wrap to the profile's column width
```

Three properties make this structural rather than disciplinary:

1. **Separate entry points by trust.** The vocabulary has `render_untrusted()` for outside text and
   ordinary renderers for project-authored text. A caller choosing the wrong one is visible at the call
   site rather than invisible in the output.
2. **Neutralisation precedes the ASCII assertion**, not the reverse. If the assertion ran first it would
   pass on `ESC` and the stripping might be skipped.
3. **Three named sources, three assertions** (`NFR14.3`): the ungoverned answer text, the model-authored
   SQL, and any provider error text echoed into a message. `NFR14.3` forbids one combined fixture, and the
   reason is the same as the three-violation-shapes rule elsewhere in this project — a combined fixture
   passes even if two of the three were never covered.

**Strategy chosen for the open question `A3`:** **render visibly inert, do not silently strip.** An `ESC`
becomes the four visible characters `\x1b`. Rationale: `VC-5` makes the ungoverned output a *measurement*,
and silently deleting bytes the model actually emitted edits the measurement. Showing it inert preserves the
evidence and is still safe. The cost is width — an escape-heavy answer wraps more — which is acceptable
because the wrap is applied after neutralisation, so the 80-column property still holds.

This resolves `A3` of the security requirements, which left the choice open.

**Checkable:** a fixture answer containing `\x1b[2J`, `\x1b[31m`, a bare `\r`, and `\x07` renders with no
byte below 0x20 other than the terminating newline, and the visible text shows the escapes as inert
literals.

---

## D4 — Lazy construction at the credential boundary

**Satisfies `NFR8.1`, `NFR8.2`, `NFR8.3`.**

**Design.** No module-level client, no module-level credential read, no module-level configuration object.
The transport is built on first invocation and memoised on the instance. The `boto3` client is created with
`retries={"max_attempts": 0, "mode": "standard"}` per `D1` of the tech-stack decisions — verified as the
only value that yields `total_max_attempts: 1`.

This is the same rule the affirmed practice already states for randomness ("no module-level side effects at
import, and no mutation of process-global state at import"), applied to credentials. It is what makes the
credential-free default test run possible at all: a test can import every module of this unit with no
credentials configured and nothing attempts to resolve them.

**Checkable:** import every `foundations` module in a subprocess with the credential chain poisoned (an
environment pointing at a non-existent profile) and assert the import succeeds and no client exists.

---

## D5 — Fail-closed reads with typed causes

**Satisfies `NFR12.7`, `NFR6.3`.**

**Design.** The record reader validates in a fixed order and raises a **typed** fatal error naming the file
and the cause: file absent → malformed line → `schema_version` mismatch → missing required field. No bare
or broad `except` anywhere on the path. Three outcomes are distinguishable, mirroring the pattern the
validation gate uses in U4: valid, invalid-with-cause, and reader-error.

A provider response arriving with no request identifier is an **error**, not an iteration recorded with a
locally minted substitute (`NFR6.3`) — because a local `uuid4()` would satisfy the distinctness invariant
`BR1.3` while the harness called the model once and reused the response, which is exactly the dishonesty
`OC-1` exists to prevent.

---

## D6 — Stored, never executed

**Satisfies `NFR12.8`.**

`authored_query_text` is model-authored SQL kept verbatim so U8 can attribute variance. The design
guarantee is negative and structural: **`foundations` imports no database driver.** There is therefore no
path from the stored string to execution inside this unit, and the property is checkable by an import-graph
assertion rather than by reading code.

The residual risk is a *future* convenience elsewhere — "re-run the ungoverned agent's query" — which would
turn a stored string written by a model into an execution path. The assertion is written now so that change
fails loudly.

---

## Defence in depth — what stops each threat, at how many layers

The threat table in `../nfr-requirements/security-requirements.md` lists T1–T4. This is what actually
stops each, and where the single-layer cases are.

| Threat | Layer 1 | Layer 2 | Layer 3 |
|---|---|---|---|
| **T1** credential in the published record | `D1` whitelist serialization (cannot carry it) | `D2` message builder (cannot see it) | `packaging`'s credential-shaped-string test |
| **T2** terminal escapes in model output | `D3` chokepoint (neutralise before assert) | separate trusted/untrusted entry points | the ASCII assertion itself |
| **T3** informative error leaking principal detail | `D2` (exception not in scope) | enum-only classification | — **two layers** |
| **T4** real PHI or PII in the record | `NFR12.1`, generator is the only data source | — | — **one layer: discipline** |

**T2 is re-rated High, correcting the requirements document.** The nfr-requirements review flagged that T2
was rated Medium while its own rationale described a High impact, and the reviewer was right. The
demonstration's entire claim rests on the reader believing what the terminal showed them, and the untrusted
text is produced by a model that was deliberately handed an ambiguous schema and free-form SQL. `D3` reduces
the *residual* risk to Low; the *inherent* rating is High. The requirements file is review-frozen, so the
correction is recorded here rather than edited there.

**T4 remains one layer, and that layer is discipline.** All three mechanical enforcement options for `DC-1`
were declined upstream (`unit-of-work.md` A7). No design in this unit changes that, and it would be
dishonest to present `NFR12.1` as mitigated when it is only stated.

---

## Considered and rejected

| Option | Why rejected |
|---|---|
| Encryption at rest for the run record | It is synthetic data by construction (`DC-1`) and is deliberately published as evidence. Encrypting it would defeat `VC-5`'s purpose — a reader must be able to inspect it — while implying a confidentiality the content does not need. |
| Redaction pass over the record before writing | A blacklist that fails open. `D1`'s whitelist is strictly stronger: it cannot emit an unknown field at all. |
| Signing the record for tamper-evidence | Real integrity value, but it needs a key, and a key needs management this project has no place for. Recorded honestly in `A5` of the requirements instead: the append-only property is a convention, not an integrity guarantee. |
| A secrets manager | No secret exists. Credentials come from the operator's chain (`TC-6`); introducing a manager would add a dependency and a new credential to protect. |
| Stripping control characters silently | Rejected in `D3`: it edits the measurement `VC-5` exists to report. Inert rendering preserves the evidence. |

---

## Sources

- `../nfr-requirements/security-requirements.md` — the twenty-two requirements this designs, the T1–T4
  threat table, and open questions `A3` (resolved in `D3`) and `A5`.
- `../nfr-requirements/tech-stack-decisions.md` — `D1`'s verified `max_attempts: 0`, `D2`'s stdlib-only
  rendering, `D3`'s stdlib serialization.
- `../nfr-requirements/transport-verification.py` — the committed evidence for the retry resolution rule.
- `../functional-design/entities.md` — the closed field set `D1` serializes.
- `../functional-design/rules.md` — `BR1.2`–`BR1.13`, `BR2.1`–`BR2.8`, `BR3.3`–`BR3.5`; `BR3.3` is the rule
  `D3` extends.
- `../functional-design/functional-spec.md` — `W2`, `W3`, `W5`, `W6`, `W7`.
- `../../../inception/contract-design/contract-summary.md` — `C6`, `C7`, `C8`.
- `../../packaging/nfr-design/security-design.md` and `../../packaging/nfr-requirements/` — `SR-2`, `SR-3`,
  whose work this unit inherits rather than repeats.
- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `TC-6`, `OC-1`, `OC-3`, `VC-5`.

## Assumptions & Open Questions

- **A1 — `A3` of the security requirements is RESOLVED here**: control characters are rendered visibly
  inert rather than stripped, because silent stripping edits the measurement `VC-5` reports. Code Generation
  implements that choice; the escape's exact visible form (`\x1b` versus another notation) is its detail.
- **A2 — `D3` depends on a rendering surface the frozen functional design does not fully specify.** The
  nfr-requirements review noted that `unit-of-work.md` §U2 assigns the histogram, two table styles and
  wrapping to this unit while `functional-spec.md` specifies none of them. `D3`'s chokepoint is defined
  independently of those renderers — untrusted text is neutralised before any of them sees it — so the
  design holds either way. But the renderers themselves remain open work, carried as R-01 of the
  `functional-design` review and pending that stage's revision.
- **A3 — the retry ceiling and backoff schedule are still unspecified**, carried from both prior stages.
  `D4` fixes that the loop is ours; the numbers remain Code Generation's, bounded by the run-duration
  estimate the header promises.
- **A4 — `T4` is unmitigated by design.** `DC-1` holds on discipline. Stated rather than dressed up.
- **A5 — one platform.** Every decision here has been exercised on Linux / CPython 3.12.13 only, the same
  limitation `packaging` recorded.
