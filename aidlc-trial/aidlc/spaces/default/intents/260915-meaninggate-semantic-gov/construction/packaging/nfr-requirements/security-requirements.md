# Security Requirements — unit `packaging`

Four requirements apply. Everything a conventional security document would carry is recorded as not applicable
below, with the reason, so the absence is demonstrably considered rather than overlooked.

This project has no service, no network listener, no user accounts, no sessions, no authorisation model and no
real data. What it *does* have is one genuinely unusual property: it deliberately executes untrusted
model-authored SQL. That is `SR-3`, and it is the only item here that is not routine.

## SR-1 — No real protected health information or personally identifiable information, ever

**Requirement.** No real PHI or PII enters this repository at any point. The seeded generator is the only
permitted source of data.

**Authority.** `DC-1`, a confirmed hard constraint. `DC-2`'s conclusion that no regulatory framework attaches
is void the moment this is broken — the two are linked, and breaking the first changes the project's legal
posture rather than merely its tidiness.

**Verification.** None mechanical. All three enforcement mechanisms offered at feasibility were declined by the
human, so this holds on discipline alone. That is recorded rather than glossed: it is the one hard constraint
in the project with no automated guard.

**Supporting practice.** Generated values are plainly invented — synthetic prefixes on member and subscriber
identifiers, National Provider Identifiers that fail a real check-digit validation, organisation names from a
curated invented list (`FR1.8`, `US9.6`). Realism lives in the *schema*, never in the values. This mitigates
the recorded risk that the synthetic world is mistaken for real data, and it costs `VC-7` nothing, because what
`VC-7` needs is realistic column naming rather than realistic content.

## SR-2 — No credential is ever hardcoded

**Requirement.** No credential, API key, token or secret appears in source, configuration, test fixture, or
committed artifact. Model access resolves through the standard AWS credential chain and the environment.

**Authority.** The Construction phase guardrail, and the affirmed practice that model access fails closed and
fails informatively.

**Verification.**
- A bare invocation with no model access configured fails informatively, naming what to configure and naming
  the model-free command (`FR9.8`, `AC4.3.1`) — so the absence of a credential is a clear diagnostic rather
  than an obscure traceback.
- Access-denied and model-not-enabled are fatal and name the model identifier and the region (`AC4.3.2`).
  Note: the model identifier and region are not secrets; the credential is, and it is never in the message.
- The model-free command completes with **no credentials configured at all** (`FR4.5`), and the everyday test
  run needs none either.

## SR-3 — The untrusted-SQL surface is confined

**Requirement.** The ungoverned harness's query tool executes against a connection that is **read-only, has
external filesystem and network access disabled, and has its configuration locked**, over a **disposable
warehouse file created per run**. All four parts are required. Read-only alone is not confinement.

```
duckdb.connect(path, read_only=True), then, before any model-authored SQL runs:
  SET autoinstall_known_extensions = false
  SET autoload_known_extensions    = false
  SET allow_unsigned_extensions    = false
  SET enable_external_access       = false
  SET lock_configuration           = true     <- must be LAST; it seals the rest
```

**Why this exists.** The ungoverned harness is given one general query tool and runs whatever SQL the model
writes, with no parameter binding. That is not a weakness to be fixed — `FR7.1` requires the tool and `VC-7`
requires the agent's confusion to be genuine. But it means the governed path's protection does not transfer: a
bound parameter cannot be injected, and this harness does not use bound parameters.

**An earlier version of this requirement was wrong, and the correction matters.** It specified `read_only=True`
alone and stated that "the blast radius is a throwaway file holding synthetic data, so this is not a
data-protection issue". The adversarial review refuted that and the result was reproduced independently.
`read_only=True` protects **the database file and nothing else**:

| On `read_only=True` alone | Outcome |
|---|---|
| `DROP` / `INSERT` / `UPDATE` / `CREATE TABLE` on the database | Blocked — `InvalidInputException` |
| `CREATE TEMP TABLE`, `CREATE TEMP VIEW` | **Succeed** — the earlier `CREATE` row over-generalised |
| `COPY (SELECT ...) TO '<any path>'` | **Succeeds — overwrites any file the operator can write** |
| `read_csv('/etc/passwd', ...)` | **Succeeds — 56 rows returned** |
| `glob('<repo path>/*')` | **Succeeds — filesystem enumeration** |
| `INSTALL httpfs` | **Succeeds — extension install, and with it an outbound network path** |

Three consequences the earlier version did not contemplate, each of which reaches another requirement:

- **`~/.aws/credentials` is readable.** That is a live credential-exfiltration path straight through `SR-2`, the
  requirement asserting no credential is ever exposed.
- **`six-denial-rates.py` is writable.** `FR12.2` and `AC9.5.1` exist to stop that file being modified before
  its digest is pinned, and the whole Bolt-2 freeze is built around them. Model-authored SQL was a modification
  path to the project's own evidence base that no artifact had considered.
- **The run record is writable**, so `SR-4`'s closed field list could be bypassed by overwriting the file rather
  than adding a field to it.

**The corrected confinement, verified in both directions:**

| With external access disabled and configuration locked | Outcome |
|---|---|
| `SELECT` | **Works** |
| `CREATE TEMP VIEW`, `CREATE TEMP TABLE` | **Work** |
| `COPY TO` a file | `PermissionException` |
| `read_csv` of any path | `PermissionException` |
| `glob` | `PermissionException` |
| `INSTALL` | `PermissionException` |
| `SET enable_external_access=true` (the model undoing it) | `InvalidInputException` |

A sentinel file was overwritten under the first configuration and survived intact under the second.

**This resolves an open question rather than creating one.** The concern was that confinement might narrow what
the ungoverned agent can legitimately attempt — a model writing exploratory SQL may reasonably reach for
`CREATE TEMP VIEW` or a materialised common table expression, and blocking those would shape the agent's
behaviour and weaken `VC-7`'s claim that its confusion is genuine. **Temp objects remain available under the
corrected configuration.** The confinement removes filesystem and network reach, which no legitimate query
against a claims warehouse needs, and leaves the agent's analytical reach untouched. `VC-7` is protected rather
than compromised.

**`lock_configuration=true` must be applied last**, and it is what makes the rest hold: without it a model
could emit `SET enable_external_access=true` and undo the confinement in one statement.

**Honest framing.** This is a deliberate execution surface for untrusted text. It is now genuinely confined to
the database file and the query engine's own memory, which the earlier version claimed without having checked.
The blast radius under the corrected configuration is a disposable file of synthetic data; under the earlier
one it was everything the operator could read or write.

**Verification.** `stack-verification.py` in this directory asserts both halves — that a plain read-only
connection does *not* confine, and that the corrected configuration does — so the finding cannot silently stop
being true.

## SR-4 — The run record carries no credential material

**Requirement.** The run record holds answers, run and iteration identifiers, provider request identifiers,
model identifiers, temperatures, timestamps and token usage. It carries no credential, no session token and no
account identifier.

**Authority.** `ADR-007`'s security note records exactly this, and adds that the record carries no personal
data because `DC-1` guarantees the underlying world is synthetic.

**Verification.** The record's field list is closed by contract `C6` — a reader validates `schema_version` and
the declared fields, so an added field is a contract change rather than a silent accretion.

## Not applicable, with reasons

Recorded item by item so the absence is considered rather than assumed.

| Area | Status | Why |
|---|---|---|
| Authentication | Not applicable | No service, no users, no sessions. The only actor is the operator at a shell. |
| Authorisation, roles, permissions | Not applicable | Nothing to authorise against; no multi-tenancy and no data owner other than the operator. |
| Transport security | Not applicable | No network listener. The one outbound call is to AWS Bedrock over the SDK's own TLS, which this project neither configures nor weakens. |
| Secrets management and rotation | Not applicable | No secret is stored by this project. Credentials live in the operator's AWS chain and are rotated there. |
| Input validation at a system boundary | **Partly applicable, and covered elsewhere** | The one untrusted input is model-authored SQL, handled by `SR-3`. The governed path takes enumerated types only (`TC-8`), so it has no free-text boundary to validate. |
| Audit logging | Not applicable as a security control | The run record and the workflow's own audit trail exist for reproducibility and provenance, not for security monitoring. |
| Rate limiting, denial of service | Not applicable | Nothing accepts inbound requests. Outbound throttling is handled as a retryable error class (`FR7.6`). |
| Dependency vulnerability scanning | **Not adopted, and this is a gap** | See `A2`. Twenty pinned packages with no scanner and no CI to run one. |
| Encryption at rest | Not applicable | The only persisted data is synthetic and disposable. |
| Supply-chain verification beyond existence | **Partial** | `TC-3` requires each package be confirmed real and published, which was done. No hash pinning, no signature verification. See `A3`. |

## Sources

- `../../../../ideation/feasibility/constraint-register.md` — `DC-1`, `DC-2`, `TC-3`, `TC-7`, `TC-8`, `OC-1`,
  `VC-7`.
- `../../../inception/requirements-analysis/requirements.md` — `FR1.8`, `FR4.5`, `FR7.1`, `FR7.6`, `FR9.8`.
- `../../../inception/user-stories/stories.md` — `AC4.3.1`, `AC4.3.2`, `US9.6`.
- `../../../inception/domain-design/decisions.md` — `ADR-007`'s security note on the run record.
- `../../../inception/contract-design/contract-summary.md` — `C6`'s closed field list, `C12`'s enumerated-only
  parameters, and the query rules.
- `aidlc/spaces/default/memory/project.md` — the forbidden rule on real PHI and PII, and the mandated
  generator-only data rule.
- `aidlc/spaces/default/memory/phases/construction.md` — the no-hardcoded-credentials guardrail.
- Executed in this pass: the read-write versus `read_only=True` comparison tabulated under `SR-3`.

## Assumptions & Open Questions

- **A1 — `SR-1` has no mechanical enforcement and cannot acquire one within this workflow.** All three
  mechanisms were offered and declined. It is the project's only hard constraint guarded by discipline alone,
  and it is stated here so that no reader mistakes the absence of a finding for the presence of a control.
- **A2 — No dependency vulnerability scanning.** Twenty pinned packages, no scanner adopted, and no continuous
  integration to run one. For a demo with no deployment and no real data the exposure is low, but the gap is
  real and is not mitigated by anything else here. Whoever shares this repository externally should know it.
- **A3 — Supply-chain verification stops at existence.** `TC-3` was satisfied — every package was confirmed
  real, published and installable — but `requirements.txt` carries no hashes and no signatures are checked, so
  a compromised index would not be detected. `pip`'s `--require-hashes` would close this and was not adopted
  because nothing upstream asks for it.
- **A4 — `SR-3`'s confinement is `duckdb`-specific as verified.** The behaviour was measured on `duckdb` 1.5.5,
  and the settings named are DuckDB's. The *requirement* is engine-independent — any SQL engine executing
  untrusted text needs its filesystem and network reach removed — but the *evidence* and the *mechanism* are
  not. If the engine is ever revisited, the equivalent confinement must be re-verified in both directions rather
  than assumed, and `stack-verification.py` is where that re-verification belongs. The owning pass is
  `harnesses` (Bolt 7), not Infrastructure Design: the engine was settled at Contract Design and this project
  reaches no infrastructure pass that would revisit it.
