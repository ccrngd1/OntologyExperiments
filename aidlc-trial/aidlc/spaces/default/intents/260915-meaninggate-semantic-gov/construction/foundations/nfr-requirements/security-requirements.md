# Security Requirements — unit `foundations`

`foundations` holds the project's only credential boundary and its only **published artifact that
contains model-supplied text**. Those two facts, not the size of the unit, are why this document is the
one under adversarial review.

There is no authentication and no authorization model to specify: nothing is deployed, there is no
service, no listener, no multi-user surface, and one operator runs everything (`OC-3`, `Q9`). Inventing an
auth model here would be fabrication. What is real and specific to this unit is **four** things:

1. Credentials are read here and nowhere else (`TC-6`).
2. The run record is written here, is deliberately **not** gitignored, and therefore travels to whoever
   clones the repository.
3. Every fatal model error message is composed here, and it is required to be informative.
4. Model-authored text — the ungoverned agent's answers and its SQL — is **stored** here and **rendered**
   through this unit's vocabulary.

Requirement IDs inherit their inception `NFR` and append a sub-number.

---

## NFR12 — Data confidentiality (`DC-1`, forbidden rule)

`DC-1` is a confirmed hard constraint: no real protected health information or personally identifiable
information enters this repository **at any point**. `DC-2`'s conclusion that no regulatory framework
attaches is void the moment that is broken. `foundations` matters here because it is the unit that
**persists** things.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR12.1 | The run record contains no real PHI or PII. Every value it carries about the domain originates from the seeded generator, which is the only permitted data source. | The record's domain-bearing fields (`question_text`, `answer_value`, `authored_query_text`) are traced to generator output or to the authored canonical question. No field is populated from an external source. |
| NFR12.2 | **No credential material is ever written to the run record.** Not an access key, not a session token, not a signed request header, not a full provider request or response envelope. | The iteration's recorded field set is closed (see `entities.md`): identifiers, answer text, model, temperature, timestamp, token usage, retry count, error class, authored query. Raw provider request/response objects are never serialized. A grep of a produced record for credential-shaped patterns finds none. |
| NFR12.3 | **No credential material appears in any error message**, including the fatal ones that are required to be informative. | A fatal `access_denied` or `model_not_enabled` message names the **model identifier and the region** and nothing else drawn from the credential chain — no ARN of the calling principal, no access key id, no token fragment. Asserted against a constructed error for each fatal class. |
| NFR12.4 | The run record is treated as a **publishable artifact** from the moment it is written, because `packaging`'s `.gitignore` deliberately does not exclude it. | `git check-ignore run-record.jsonl` returns non-zero (already asserted by `packaging`'s `test_gitignore_does_not_hide_the_evidence`). Anything written to the record is reviewed as public content. |
| NFR12.5 | The unit writes no file other than the run record, and writes nothing to a location outside the run's designated output path. | No write path in the unit targets a path it was not handed. |

**Why `NFR12.2` and `NFR12.4` are stated together.** Each is mild alone and severe combined: the record is
*retained evidence that ships with the repository* (it is irreproducible by design — the affirmed practice
forbids a cache standing in for live calls, so a distribution cannot be regenerated). A credential written
into it would be committed, published, and unrecoverable by deletion. This is the unit's highest-severity
security property and it is the direct consequence of a decision taken for a good reason elsewhere
(`monitoring-design.md` keeps the record visible because it is the project's only per-iteration evidence).

---

## NFR8 — Independence from model access (`LC-2`, affirmed practice)

`NFR8` is a security requirement as well as a test-posture one: a credential that is never read cannot
leak, and a code path that never constructs a client cannot be tricked into constructing one.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR8.1 | Importing any module of this unit reads no credential and constructs no model client. | A test imports every `foundations` module with no credentials configured and asserts no client was constructed and no credential lookup occurred (`AC9.3.2`, `BR2.6`). |
| NFR8.2 | Credentials are resolved **only** from the machine's default provider chain, never from a repository file, an environment file committed to the repository, or a constant. | A source scan finds no credential literal and no read of a repository-local credential file (`TC-6`, `BR2.8`). |
| NFR8.3 | The default test command completes with no credentials, no provider network access, and zero spend. | The suite runs under a guard that raises on any attempt to construct a model client or open a socket to the provider; the guard is never triggered (`AC4.2.6`, `AC1.1.5`). |
| NFR8.4 | Least privilege: the only provider permission this unit requires is model invocation in one region. | The documented prerequisite names `bedrock:InvokeModel` and the region, and claims nothing broader. |

**`NFR8.4` is narrower than what the operator currently has.** The control-plane probe recorded in
`packaging`'s infrastructure specification ran under an `Admin` assumed role. That is the operator's
ambient credential, not this unit's requirement, and the distinction is worth writing down: the unit must
work under an invoke-only principal, and nothing in it may depend on administrative reach.

---

## NFR14 — Output safety (`FR9.9`, `NFR14`)

This section carries the finding that the functional design's ASCII rule does **not** cover.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR14.1 | Every character of every rendered output has an ordinal below 128. | Byte scan of produced output (`AC4.1.5`, `BR3.3`). |
| NFR14.2 | **Model-supplied text is neutralised of control characters before it is rendered to a terminal.** Specifically: no `ESC` (0x1B), no `CR` (0x0D) used for line overwriting, no `BEL`, no other C0 control character except the `LF` that ends a line. | Rendering a model answer containing `\x1b[2J\x1b[31m` and a bare `\r` emits no raw escape: the sequence is either stripped or shown as visible, inert text. Asserted with a fixture carrying each control character. |
| NFR14.3 | Neutralisation applies to **every** field that originates outside the project: the ungoverned answer text, the model-authored SQL, and any provider error text echoed into a message. | Each of the three field sources has its own assertion; one combined fixture is not sufficient. |

**`NFR14.2` is a real gap in the functional design, not a restatement of it.** `BR3.3` in
`functional-design/rules.md` requires every emitted character to have an **ordinal below 128** — and
`ESC` is 27. A model answer containing ANSI escape sequences therefore satisfies `BR3.3` completely while
still being able to clear the reader's screen, recolour arbitrary output, or overwrite a line with `\r`.
That matters beyond cosmetics for this specific project: the demo's entire claim rests on the reader
believing what the terminal showed them, and the ungoverned agent's output is **untrusted text produced by
a model that was deliberately given an ambiguous schema and free-form SQL**. An answer that repainted the
verification block would undermine the one thing the artifact exists to demonstrate.

`BR3.3` needs amending to add the control-character clause. That amendment is recorded in the corrections
register below rather than applied here, because `rules.md` is under adversarial review as this is
written and the review-freeze discipline forbids editing a fingerprinted artifact mid-review.

---

## Input handling at the one boundary that has untrusted input

**A note on the numbering.** These three inherit `NFR12` (data confidentiality and integrity) and `NFR6`
(sample-size integrity) rather than forming an `NFR13.x` group. Inception `NFR13` is **test independence**
— "no test depends on being first to draw from a shared random stream" — which is a different subject and
does not apply to this unit at all, since `foundations` holds no randomness. An earlier draft of this
document numbered these `NFR13.1`–`NFR13.3`, which would have claimed coverage of an inception requirement
they have nothing to do with.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR12.7 | A malformed, truncated, or wrong-version run record fails loudly on read, naming the file and the cause. It is never caught and continued. | Fixtures for each shape: absent file, truncated final line, unparseable line, mismatched `schema_version`. Each produces a fatal error naming the file (`BR1.2`, `C6` read-failure policy). |
| NFR6.3 | A provider response missing its request identifier is an error, not a silently accepted iteration. | A response fixture with no provider request identifier is rejected rather than recorded with a locally minted substitute (`BR2.5`, `AC2.2.2`). |
| NFR12.8 | `authored_query_text` is **stored and rendered only, never executed** by this unit or anything that reads the record. | An import-graph and source assertion: no module that reads the run record constructs or executes SQL. `foundations` imports no database driver at all. |

**`NFR12.8` is the one that would be easy to break later.** The record deliberately preserves
model-authored SQL verbatim so U8 can attribute variance. A future convenience — "re-run the ungoverned
agent's query to see what it got" — would turn a stored string into an execution path, and the string was
written by a model. Stating the prohibition now is cheaper than detecting it later.

---

## Threat considerations

Not a formal threat model; there is no attacker surface in the usual sense. These are the four ways this
unit could cause harm, each with what stops it.

| # | What could go wrong | Severity | What stops it |
|---|---|---|---|
| T1 | A credential is written to the run record, committed, and published with the repository | **High** | `NFR12.2`, `NFR12.4`; the closed recorded-field set; `packaging`'s credential-shaped-string test |
| T2 | Model-authored text carries terminal escapes and repaints the output a reader is judging the demo by | **Medium** | `NFR14.2`, `NFR14.3` — and nothing in the current functional design, which is why the amendment is owed |
| T3 | A fatal error message, required to be informative, leaks principal or token detail | **Medium** | `NFR12.3`: the message content is closed to model identifier and region |
| T4 | Real PHI or PII reaches the record through a hand-authored question or a pasted value | **High if it happened** | `NFR12.1`, and `DC-1` — which holds **on discipline alone**; see A1 |

---

## Sources

- `../functional-design/rules.md` — `BR1.2`, `BR1.3`, `BR1.5`, `BR1.10`, `BR2.1`, `BR2.5`, `BR2.6`,
  `BR2.8`, `BR3.3`; `BR3.3` is the rule `NFR14.2` extends.
- `../functional-design/entities.md` — the closed recorded-field set that makes `NFR12.2` checkable.
- `../functional-design/functional-spec.md` — `W2` (the error classification), `W3` (what is appended),
  `W7` (token rendering).
- `../../../inception/contract-design/contract-summary.md` — `C6` (the record and its read-failure
  policy), `C7` (the four exception classes, the no-fallback clause), `C8`.
- `../../../inception/requirements-analysis/requirements.md` — `NFR8`, `NFR12`, `NFR13`, `NFR14`, `FR7.6`,
  `FR7.7`, `FR9.9`.
- `../../../inception/user-stories/stories.md` — `AC1.1.5`, `AC2.2.2`, `AC4.1.5`, `AC4.2.6`, `AC4.3.2`,
  `AC9.3.2`.
- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `DC-2`, `TC-6`, `OC-3`.
- `../../packaging/nfr-requirements/security-requirements.md` — `SR-2` (credential-shaped strings) and
  `SR-3`, whose confinement work this unit inherits rather than repeats.
- `../../packaging/infrastructure-design/infrastructure-specification.md` — the recorded control-plane
  probe and the `Admin` assumed role that `NFR8.4` deliberately does not depend on.
- `aidlc/spaces/default/memory/project.md` — the `DC-1` forbidden rule and the no-silent-fallback mandate.

## Assumptions & Open Questions

- **A1 — `DC-1` still stands on discipline alone.** All three mechanical enforcement options were declined
  upstream (`unit-of-work.md` A7). `NFR12.1` states the requirement and gives it a traceable criterion,
  but nothing in this unit or any other *detects* a `DC-1` breach. This is unchanged by anything here and
  is recorded rather than quietly improved.
- **A2 — `NFR14.2` implies a correction to `BR3.3`**, which is not applied in this pass. `rules.md` was
  fingerprinted by the adversarial review of `functional-design` before this gap was found, and the
  recorded learning is explicit that editing a fingerprinted artifact costs a revision cycle and that the
  verdict must be recorded first. Carried to the corrections register; owner: this unit's Code Generation,
  which must implement `NFR14.2` regardless of whether `BR3.3`'s text is amended first.
- **A3 — the neutralisation strategy is unspecified.** Whether a control character is **stripped** or
  **rendered visibly inert** (for example `\x1b` shown as `\\x1b`) is not decided. Showing it inert is more
  honest — it preserves the evidence of what the model actually emitted, which matters for `VC-5` — but it
  widens a line and interacts with the 80-column assumption. Owner: Code Generation for this unit.
- **A4 — no spend ceiling exists**, carried unchanged from `packaging`. The call counts are known and the
  README states them; nothing enforces a budget. This unit is where a ceiling would be enforceable if one
  were ever set, since it is the only place a call is made.
- **A5 — the record has no tamper-evidence.** It is append-only by convention and by this unit's write
  path, not by any cryptographic property. A hand-edited record would read as well-formed. Acceptable for a
  single-operator demonstration, and stated so that nobody later cites the append-only property as an
  integrity guarantee it is not.
