# Tech Stack Decisions — unit `foundations`

**This unit adds zero new dependencies.** That is the headline decision and it was not a foregone
conclusion: two of its three components look like obvious candidates for a library (`rich` or `colorama`
for terminal output, a retry helper for the model boundary), and both were considered and declined for
reasons specific to this project's confirmed criteria.

The stack this unit builds on was fixed by `packaging` (Bolt 1) and is inherited unchanged:

| Concern | Decision | Where it was settled |
|---|---|---|
| Interpreter | CPython **3.12.13**, floor **3.11** (`TC-1`) | `packaging` / `NFR10` |
| Environment | dedicated virtual environment, excluded from version control | `packaging` |
| Dependency lock | **27 exact pins**, full transitive closure (`TC-2`, `TC-3`) | `packaging` / `NFR11` |
| Model access | AWS Bedrock runtime via **`boto3==1.42.3`** (`TC-6`) | `packaging`, pinned there |
| Lint / format / types / tests | `ruff` at 88 columns, `mypy` over `meaninggate/`, `pytest` | affirmed practice (`Q7`) |

**The consumed code knowledge base is a stale snapshot and must not be planned against.**
`aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` was reverse-engineered from commit `ace5e59`
and records `boto3` as **NOT INSTALLED**, no dependency manifest, no virtual environment, and Python
3.9.25 as the only interpreter. Every one of those statements was true when written and is false now —
Bolt 1 created the environment, the manifest and the lock. The file's own warning says it records "what is
actually in use"; its `§ Decided But Not Adopted` table is the part that Bolt 1 discharged. Stated
explicitly because this stage consumes that file, and a reader who took it at face value would conclude
this unit must still introduce `boto3`.

---

## D1 — The model transport is `boto3`, and its built-in retry is deliberately turned down

**Decision.** Use `boto3`'s `bedrock-runtime` client, configured with **`retries={"max_attempts": 0,
"mode": "standard"}`**, and implement the retry loop in this unit's own code.

**`max_attempts` must be `0`, not `1` — verified by execution, and the obvious value is wrong.** An
earlier draft of this decision said `max_attempts = 1`, reasoning that one attempt means no retry. It does
not. Measured against `boto3==1.42.3` / `botocore==1.42.97` in this project's virtual environment:

| Requested `max_attempts` | Resolved `total_max_attempts` | Effect |
|---|---|---|
| `0` | **1** | one attempt, **no retry** — what we want |
| `1` | 2 | one attempt plus **one silent retry** |
| `2` | 3 | one attempt plus two silent retries |

The resolution is `total_max_attempts = max_attempts + 1`, identically under all three modes (`standard`,
`legacy`, `adaptive`). So `max_attempts = 1` would have left botocore retrying once **inside** every call,
invisibly — meaning `retry_attempts` under-reports by one on every throttled iteration while the field
still appears to work. That is precisely the failure `BR2.2` and `AC2.2.5` exist to prevent, and it would
have shipped looking correct. The evidence is committed as `transport-verification.py` in this directory
rather than described here.

**Why this is not the obvious choice.** botocore ships a mature adaptive retry mode that handles throttling
better than anything written by hand. Using it would be the normal recommendation.

**Why it is wrong here.** `BR2.2` requires retries to be **visible**, `AC2.2.5` requires "any retries are
visible in the record", and `AC4.1.3` requires the recorded **iteration** count to equal the header's
estimate while retry attempts are reported **separately from that count**. botocore retries *inside* a
single `invoke_model` call and returns one response; the additional round trips are invisible to the
caller. Delegating retry to botocore would therefore:

- make `retry_attempts` permanently `0` on every iteration, so the field would be structurally dead while
  appearing to work — the "guard looks present while doing nothing" shape this project's own recorded
  learning warns about;
- hide exactly the information `AC2.2.5` exists to surface;
- and leave the run's duration able to exceed its estimate with nothing in the record explaining why.

**Consequence accepted.** Our retry loop will be less sophisticated than botocore's. That is the right
trade: the criterion is about *observability of retries*, not about optimal backoff, and a simple
exponential backoff with a recorded attempt count satisfies it while botocore's adaptive mode does not.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR6.1 | Every retry is a counted, recorded round trip; no retry happens inside a layer this unit cannot observe. | The client's resolved `total_max_attempts` is **exactly 1** (asserted on the constructed client, not on the requested config, because the two differ); and a fixture that throttles twice then succeeds produces **one** iteration with `retry_attempts == 2`. |
| NFR6.2 | Each of the at least twenty ungoverned iterations is a distinct provider call, provable from the record rather than asserted. | Distinct `provider_request_identifier` count equals the iteration count (`BR1.3`, `BR2.5`, `OC-1`). |

`NFR6.2` is the structural half of `OC-1` and it depends on `D1`: the provider's request identifier is only
meaningfully distinct per call if each call is ours to count.

---

## D2 — Terminal output uses the standard library only; `rich` and `colorama` are declined

**Decision.** Resolve terminal capability with `sys.stdout.isatty()` and `os.environ` (`NO_COLOR`, `TERM`),
and emit colour as raw ANSI SGR codes. No third-party output library.

**Alternatives considered.**

| Option | Why declined |
|---|---|
| `rich` | It renders Unicode box-drawing by default and emits its own escape sequences and cursor control. `FR9.9`/`NFR14`/`AC4.1.5` require **every** output character to have an ordinal below 128, and `NFR14.2` requires control characters in untrusted text to be neutralised. We would spend more effort constraining `rich` than writing the primitives, and its defaults actively fight two confirmed criteria. It is also a substantial transitive dependency surface added to a 27-pin lock for cosmetics. |
| `colorama` | Exists primarily to translate ANSI on legacy Windows terminals. `packaging` already records the platform limitation as Linux/CPython 3.12.13 and the clean-clone claim has been exercised on one platform only, so the problem it solves is not one we have. A new pin under `TC-2`/`TC-3` needs a real justification and this is not one. |
| stdlib only | **Chosen.** Four ANSI codes and a width constant is a small amount of code, fully under our control, and trivially assertable against the ASCII and control-character rules. |

**The deciding argument is `NFR14.2`.** This unit must *neutralise* control characters in model-authored
text before rendering it. A library that emits its own escapes makes "the only escapes in the output are
ours, and there are none in untrusted text" much harder to assert, because the assertion has to distinguish
the library's escapes from the model's. Owning the emission makes the check simple.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR14.4 | No third-party library emits any byte of this project's output. | Import-graph assertion: no output-rendering module imports a non-stdlib package. |
| NFR15.1 | Progress reporting works on both output paths, resolved from one terminal decision. | `BR3.5`'s four contexts are each asserted; both the in-place and appending paths are tested (`NFR15`, `AC4.1.4`). |

---

## D3 — The run record is JSON Lines written with the standard library

**Decision.** `json` from the standard library, one object per line, `ensure_ascii=True`, `sort_keys=True`,
pinned separators `(",", ":")`, `"\n"` line endings, trailing newline. No serialization library.

**Why.** `C6` fixes every one of those settings, so the only question was whether to use a faster or
schema-aware serializer. There is nothing to gain: the record is at most a few dozen lines per run, and the
settings `C6` mandates are exactly what `json` does when told to. A schema library (`pydantic`,
`attrs`) would add a pin and would not make the invariants in `BR1.2`–`BR1.13` any more checkable, since
those are relationships *between* lines rather than field-level shapes.

**One pinned detail worth restating:** `separators` must be given explicitly because `json.dump` and
`json.dumps` differ in their defaults. `C6` pins it for that reason, and it is the kind of difference that
produces a diff nobody can explain.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR11.1 | This unit declares **no new dependency**; `requirements.txt` is unchanged by it. | The 27-pin lock is byte-identical before and after this unit lands. |
| NFR12.6 | No JSON float is written; counts are integers and temperature is a decimal string. | A produced record is scanned for float-shaped JSON values; none is found (`BR1.10`, `BR2.7`). |

---

## D4 — Timestamps and decimals

**Decision.** `datetime` from the standard library for ISO 8601 timestamps; plain `str` for temperature
rather than `decimal.Decimal`.

**Why `str` and not `Decimal`.** Temperature is never arithmetic in this project — it is configured, passed
through, recorded, and compared for equality. `Decimal` would add conversion points where a representation
could change, and `C7` and `C6` both specify a **decimal string** at the boundary. A string compared for
exact equality is the simplest thing that satisfies `BR1.13` and `BR2.7`.

**Where wall-clock time is and is not allowed.** `started_at`, `completed_at` and `invocation_timestamp` are
live wall-clock values, and that is correct — `C6` carries live timestamps and can never be byte-identical
across runs. `TC-7`'s byte-identical requirement binds **generation** (`NFR1`, `AC5.1.5`), which is U3's,
not this file. This distinction is recorded because an earlier draft of the contract summary over-applied
`TC-7` to all three file contracts and had to be corrected.

| ID | Requirement | Pass/fail criterion |
|---|---|---|
| NFR10.1 | The unit runs on Python 3.11 or newer and uses nothing above that floor. | The suite runs under 3.12.13 and the source uses no syntax or stdlib API introduced after 3.11. |

---

## What this unit does NOT decide

| Not here | Owner |
|---|---|
| The warehouse engine (`duckdb==1.5.5`, already settled and verified) | Contract Design; consumed by U3/U5/U6 |
| `rdflib` / `pyshacl` versions | U4's NFR Requirements — still unpinned in the lock's declared-but-not-pinned list |
| The concrete Bedrock model identifier and region | U9's configuration surface; this unit consumes them |
| Backoff schedule and attempt ceiling | Code Generation for this unit (A1) |
| Any CI runner | stage 23; the affirmed practice records that no CI exists today |

---

## Sources

- `../functional-design/rules.md` — `BR1.2`, `BR1.3`, `BR1.10`, `BR1.13`, `BR2.2`, `BR2.5`, `BR2.7`,
  `BR3.3`, `BR3.5`.
- `../functional-design/functional-spec.md` — `W2`'s retry classification, `W3`'s serialization, `W6`'s
  terminal resolution.
- `../../../inception/contract-design/contract-summary.md` — `C6`'s pinned serialization settings and its
  scope correction on `TC-7`; `C7`'s exception classes; `C8`.
- `../../../inception/requirements-analysis/requirements.md` — `NFR1`, `NFR6`, `NFR8`, `NFR10`, `NFR11`,
  `NFR12`, `NFR14`, `NFR15`.
- `../../../inception/user-stories/stories.md` — `AC2.2.5`, `AC4.1.3`, `AC4.1.4`, `AC4.1.5`, `AC5.1.5`.
- `../../packaging/nfr-requirements/tech-stack-decisions.md` and `requirements.txt` — the inherited
  interpreter, environment and 27-pin lock, including `boto3==1.42.3`.
- `aidlc/spaces/default/codekb/aidlc-trial/technology-stack.md` — consumed as required by this stage, and
  recorded above as a **stale snapshot** superseded by Bolt 1.
- `../../../../ideation/feasibility/constraint-register.md` — `TC-1`, `TC-2`, `TC-3`, `TC-6`, `TC-7`,
  `OC-1`.

## Assumptions & Open Questions

- **A1 — the backoff schedule and attempt ceiling are unspecified**, carried from the functional design.
  `D1` makes the retry loop ours, which makes the numbers ours to choose; nothing upstream bounds them, and
  an unbounded retry would let a run exceed the duration its header promised. Owner: Code Generation for
  this unit.
- **A2 — RESOLVED by execution, and it caught a defect.** The question was whether `max_attempts` disables
  botocore's internal retry. It does, but **only at `0`**: the resolved value is
  `total_max_attempts = max_attempts + 1`, so the intuitive `1` leaves one silent retry in place. The
  original draft of `D1` carried that wrong value. Verified against `boto3==1.42.3` /
  `botocore==1.42.97` under Python 3.12.13 in this project's virtual environment, with no credentials and
  no spend (client construction is offline), and committed as `transport-verification.py`, which exits
  non-zero if the resolution rule changes under a future pin. What remains unverified is the **throttling
  behaviour itself** — that a `ThrottlingException` surfaces to our loop rather than being absorbed — which
  needs either a live call or a stubbed transport and belongs in this unit's own assertions.
- **A3 — the concrete ANSI codes and the colour palette are unspecified.** `D2` settles that we emit raw
  ANSI ourselves; which codes, and for what, is Code Generation's, bounded by `BR3.4` (colour is strictly
  redundant) and `NFR14.1`.
- **A4 — `NFR14.2`'s neutralisation strategy remains open** (strip versus render visibly inert), recorded
  in `security-requirements.md` A3. `D2` makes the choice implementable either way by keeping emission in
  our own code.
- **A5 — one platform only.** Every decision here has been exercised on Linux / CPython 3.12.13, the same
  limitation `packaging` recorded in the README. `D2`'s rejection of `colorama` is sound on that platform
  and would need revisiting if Windows were ever supported.
