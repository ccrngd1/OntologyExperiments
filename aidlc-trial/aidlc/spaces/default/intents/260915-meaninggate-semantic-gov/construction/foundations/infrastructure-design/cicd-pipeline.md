# CI/CD Pipeline — unit `foundations`

**There is no CD and no CI service**, and this unit does not change that. Distribution is the repository
(`Q9`); the affirmed practice records plainly that "there is no continuous integration and nothing gates a
merge today — the checks we adopt run locally."

So this is not a pipeline definition. It is **the set of checks `foundations` contributes**, written to be
runnable by one operator today and adoptable by a runner later without reinterpretation. The tension between
that practice and the `mvp` grid's stage-23 CI Pipeline was surfaced in `packaging`'s equivalent document and
is unchanged here; deciding whether CI exists is still stage 23's call.

`foundations` is where this project's checks get interesting for the first time. `packaging` contributed
configuration checks; this unit contributes **behavioural** checks over a credential boundary, a published
file, and untrusted text — and several of them are negative controls without which the thing they guard is
unproven.

---

## The checks this unit contributes

Ordered as they would run. Each is a command or a named test with a meaningful exit status. None needs
credentials; none spends anything.

| # | Check | Mechanism | In `pytest`? | Gate? | Requirement |
|---|---|---|---|---|---|
| 1 | Evidence still reproduces: botocore's retry resolution rule | `python .../nfr-requirements/transport-verification.py` | **No — a script, not a collected test** | Yes | `NFR6.1` |
| 2 | No database driver reachable from this unit | import-graph assertion over the package tree | Yes | Yes | `NFR12.8` |
| 3 | No other `meaninggate` unit imported | import-graph assertion | Yes | Yes | isolation, `logical-components.md` |
| 4 | `OutputVocabulary` imports neither the record store nor the model client | import-graph assertion | Yes | Yes | `BR3.8`, `NFR14.4` |
| 5 | No non-stdlib package in any output-rendering module | import-graph assertion | Yes | Yes | `NFR14.4` |
| 6 | Importing every module reads no credential and builds no client | subprocess import with a poisoned credential chain | Yes | Yes | `NFR8.1`, `AC9.3.2` |
| 7 | **Record line key set is exactly the closed set** | assert produced keys equal the expected set | Yes | Yes | `NFR12.2` |
| 8 | **Negative control for 7**: an outcome carrying an extra attribute produces no extra key | synthetic object with `secret_token` attribute | Yes | Yes | `NFR12.2` |
| 9 | No JSON float in a produced record | scan the produced file for float-shaped values | Yes | Yes | `NFR12.6` |
| 10 | Fatal messages name the model and region and nothing else | sentinel-bearing exception per fatal class | Yes | Yes | `NFR12.3` |
| 11 | Retry counted, not hidden: two throttles then success | stub transport — see the note below | Yes | Yes | `NFR6.1`, `AC2.2.5` |
| 12 | Resolved `total_max_attempts` on the constructed client is exactly 1 | inspect `client.meta.config.retries` | Yes | Yes | `NFR6.1` |
| 13 | Duplicate `provider_request_identifier` is refused | append the same identifier twice | Yes | Yes | `NFR6.2`, `AC2.2.2` |
| 14 | **Negative control for 13**: distinct identifiers are accepted | two distinct appends succeed | Yes | Yes | `NFR6.2` |
| 15 | A response with no provider request identifier is an error | malformed response fixture | Yes | Yes | `NFR6.3` |
| 16 | Read failures are fatal and named — four shapes, asserted **independently** | absent file, truncated line, unparseable line, version mismatch | Yes | Yes | `NFR12.7` |
| 17 | Control characters neutralised — **three sources, separately** | ungoverned answer, authored SQL, provider error text | Yes | Yes | `NFR14.2`, `NFR14.3` |
| 18 | **Negative control for 17**: neutralisation runs *before* the ASCII assertion | a fixture whose only offence is `ESC` passes the ordinal check but is still neutralised | Yes | Yes | `NFR14.2` |
| 19 | Every output character ordinal below 128 | byte scan of produced output | Yes | Yes | `NFR14.1`, `AC4.1.5` |
| 20 | Terminal resolution: four contexts from three inputs | parametrised over `isatty` / `NO_COLOR` / `TERM` | Yes | Yes | `NFR15.1`, `BR3.5` |
| 21 | Both output paths — in-place and appending — behave | run attached and piped | Yes | Yes | `NFR15.1` |
| 22 | Four tokens, fixed width 8, words never symbols | render each `CheckState` | Yes | Yes | `BR3.1` |
| 23 | A check state is never derived from a boolean | assert all four states are constructible and distinct | Yes | Yes | `BR3.2` |
| 24 | Colour stripped leaves every meaning present in words | render with colour forced off | Yes | Yes | `BR3.4` |

**Twenty-four checks, four of them negative controls** (8, 14, 18, and 21 in its second direction). The
affirmed practice is explicit: any check whose value lies in failing when something is wrong is paired with a
test proving it does fail.

---

## The one thing that needs designing rather than listing: check 11's stub

Check 11 must prove that two throttled attempts produce **one** iteration with `retry_attempts == 2`. That
cannot be done with a live call — a throttle is not summonable on demand — so it needs a **test double**.

This looks like it collides with a hard prohibition. It does not, and the distinction is worth writing down
because a careless reading would make the retry behaviour permanently untestable:

- **`FR7.7`, `AC4.3.4` and `BR2.3` forbid the production code path from substituting a canned, stubbed or
  cached-as-if-live answer for a live call.** That is a constraint on what `ModelClient` may do at runtime:
  there is no fallback branch, and a failure surfaces as a failure.
- **A test double injected by a test is not that.** It replaces the transport *from outside*, in a test
  process, to exercise the retry accounting. No production path gains a branch, and nothing is presented to a
  reader as a live result.

The design consequence: **the transport seam must be injectable** — the client takes its underlying caller
as a constructor parameter rather than reaching for `boto3` internally at the call site. That is a design
requirement this check imposes on Code Generation, and it is the only structural demand in this document.

**What the stub may never do:** appear on any path a real run can reach, or produce a value that is recorded
without being marked as coming from a live call. The `cache_policy` in `C6` governs the separate question of
replay (`OQ4`), and check 11's stub is not a cache.

---

## What must never be in this unit's checks

| Never | Why |
|---|---|
| A live model call | `NFR8.3`, `LC-2`: the everyday check needs no credentials and no spend. A prospective customer must get green without their own model access. |
| A real throttle or a real access-denied response | Not summonable, and attempting it would need credentials. Classification is tested by injecting the exception types. |
| A network call of any kind | Client *construction* is offline and is all checks 6 and 12 need. |
| A coverage threshold | No numeric floor was affirmed; `VC-1`–`VC-7` are the bar. |
| Any assertion that mutates the committed run record | The record is retained evidence (`NFR12.4`); tests write to a temporary path. |

**The credential-free property is load-bearing here specifically**, because this is the one unit that *has*
a credential boundary. If any check in this list needed credentials, the project would have broken its own
clone-and-run criterion at exactly the layer most likely to be blamed for it.

---

## What `foundations` must ship for these to be runnable

1. The three components, with the **injectable transport seam** check 11 requires.
2. `tests/` mirroring the package tree, per the affirmed file-organisation practice.
3. Nothing else. No new dependency (`NFR11.1`), no configuration file, no fixture data — the fixtures here
   are constructed in-process, not stored.

Checks 1 and 12 depend on `boto3==1.42.3` already being pinned, which `packaging` delivered.

---

## Sources

- `../nfr-design/security-design.md` — `D1`–`D6`; checks 7, 8, 10, 17, 18 are the assertions those designs
  claim to be checkable, made explicit.
- `../nfr-design/logical-components.md` — the three isolation assertions that become checks 2, 3 and 4.
- `../nfr-requirements/security-requirements.md` — the twenty-two requirements the table's last column cites.
- `../nfr-requirements/tech-stack-decisions.md` — `D1`'s retry decision (checks 11, 12), `D2`'s stdlib-only
  rendering (check 5).
- `../nfr-requirements/transport-verification.py` — check 1.
- `../functional-design/rules.md` — `BR1.2`–`BR1.13`, `BR2.1`–`BR2.8`, `BR3.1`–`BR3.8`.
- `../functional-design/functional-spec.md` — `W2`, `W3`, `W5`, `W6`, `W7`.
- `../../packaging/infrastructure-design/cicd-pipeline.md` — the stage-23 tension and the
  script-versus-collected-test distinction, both inherited rather than restated.
- `../../../inception/contract-design/contract-summary.md` — `C6`'s read-failure policy and `cache_policy`,
  `C7`'s exception classes.
- `aidlc/spaces/default/memory/team.md` — the every-gate-gets-a-negative-control rule, the
  no-credentials-in-the-default-run rule, and the no-numeric-coverage-floor decision.

## Assumptions & Open Questions

- **A1 — check 11 imposes a design constraint on Code Generation**: the transport must be injectable. If
  Code Generation instead reaches for `boto3` inside the call site, check 11 becomes unwritable and
  `AC2.2.5`'s "retries are visible" loses its only test. Flagged as the one structural demand here.
- **A2 — whether any of these joins a `pytest` default run is stage 23's call**, as it was for `packaging`.
  Checks 2–24 are ordinary collected tests and belong there; check 1 is a script, consistent with the two
  existing evidence scripts.
- **A3 — check 21's "both output paths" needs a piped-output harness.** Running the suite under a pipe is
  straightforward; asserting *in-place* progress behaviour requires observing carriage-return semantics, and
  no upstream artifact says how precisely that must be verified. Code Generation's call.
- **A4 — no dependency vulnerability scan**, unchanged from `packaging`'s `A4`. It is the one check that
  would need network access, and stage 23 is where it would land.
- **A5 — check 17's three sources include "provider error text echoed into a message", which `D2` mostly
  prevents from existing.** `D2` keeps the exception out of scope for message construction, so in the
  designed system there is no provider error text in any message. The check is retained as a guard against a
  future change that reintroduces it, not because the current design needs it — recorded so nobody deletes
  it as redundant.
