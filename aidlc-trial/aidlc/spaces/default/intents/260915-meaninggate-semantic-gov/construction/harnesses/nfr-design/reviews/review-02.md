**Verdict:** NOT-READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 2

### Scope and what I executed

Re-reviewed `security-design.md`, `logical-components.md` and `traceability.json` against iteration 1
(`1.json` body / `reviews/review-01.md`), `../nfr-requirements/`, `../functional-design/`,
`contract-summary.md` (`C6`, `C7`, `C16`), `stories.md` (`AC2.2.2`), the foundations unit's
`rules.md` (`BR1.5`), and the built source. Line numbers below are `cat -n` numbering of the files as
they are now. Nothing was written inside the workspace except this file. Scratch work stayed under
`/tmp/rv2`, and every Python run used `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`.

Executed:

- `confinement-verification.py`: **17/17, exit 0**. `tests/synthetic_data/test_confinement.py`:
  **13 passed**. Full default collection: **293**.
- **Four** DuckDB 1.5.5 connection shapes against a scratch file (iteration 1 used three). I read
  `duckdb_settings()` and `access_mode` on each, then ran a `glob('/etc/*')` probe and a `CREATE TABLE`:

| Shape | `access_mode` | `enable_external_access` | `lock_configuration` | `glob` | write |
|---|---|---|---|---|---|
| `open_confined_connection()` | read_only | false | true | PermissionException | refused |
| `read_only=True` only | read_only | true | false | ALLOWED | refused |
| read-write, `enable_external_access=false` | automatic | false | false | PermissionException | **ALLOWED** |
| unconfined | automatic | true | false | ALLOWED | allowed |

- With `botocore` 1.42.97, I built a `ClientError` with code `ThrottlingException` and passed it to U2's
  `classify`. The result is **`ModelErrorClass.OTHER`, which is in `FATAL_ERROR_CLASSES`**.
- A `boto3.client('bedrock-runtime')` built without an explicit `Config` resolves retries to
  `{'mode': 'legacy'}`. That means botocore retries silently inside the call.
- I read `model_client.py` in full again. The findings below on the new `SD1` and `SD6` text depend on it.

### Disposition of iteration 1's findings

| Finding | Status | Why |
|---|---|---|
| F1 egress body unowned | **Partly resolved** | Ownership, placement on `B1`, lazy credentials and the no-new-dependency claim are now right and verified. But the adapter replaces U2's live construction path, and the design does not carry over three responsibilities that path, or nobody, currently holds. Two of the design's own claims are false as a result. See N1. |
| F2 `SD6` against U2's API | **Partly resolved** | Bare `invoke` is named, and the `BR1.5` branch and the `error:` exception are stated and workable: `append_iteration` is public and takes a whole `RunIteration`. But the failure-branch retry count is reachable only through a private attribute, and the timestamp repair produces a value that is not an invocation timestamp. See N2. |
| F3 injected connection unguarded | **Partly resolved** | The decision is right and the probe discriminates as claimed. However, it lives only in an Assumptions bullet, `SD2`'s body does not contain it, `logical-components.md` still contradicts it, and the probe is underspecified in a way I measured. See N3. |
| F4 statuses and pointers | **Mostly resolved** | Both `Deferred` statuses are honest. `NFR10.1` and `NFR12.3` now map correctly, and scan `A1` exists. But `A1` is `NFR3.1`'s inherited verification restated, not a new check. It cannot cover the "presentation half" `traceability.json` credits it with. `SD10` still lists `NFR3.1`. See N4. |
| F5 `OQ4` resolved | **Resolved** | `security-design.md:244-256` restores `OQ4` to open and states the consequence for `AC2.2.8` exactly. |
| F6 digest mechanism inverted | **Resolved** | `:401-410` states the false-positive direction, with `NFR2.3`'s wording. |
| F7 `W3` count | **Resolved** | `logical-components.md:153` says ten, and the table has ten rows. |
| F8 uncommitted discrimination | **Resolved** | `logical-components.md:85-90` is the honest clause and says what would commit it. |
| F9 `SD9` stream | **Mostly resolved** | `:303-307` names the divergence. `:297` still ends "matching the pattern U4's gate already established", three lines before the paragraph saying it does not match. That line should be qualified to the opt-in half. |
| F10 record blindness | **Resolved** | `:390-400` states both the iteration reading of `FR9.3` and the `retry_attempts = 0` blindness. |
| F11 diagram | **Partly resolved** | It is now plain ASCII and at most 79 columns. Edges are still one column off: the `B1` box's right `\|` sits at column 62 on `:27-28` against `+` at column 61 on `:26` and `:29`. The `^` arrows on `:30` are at columns 36 and 49, against the `+` junctions at 35 and 48 on `:33`. The right-hand `+` on `:46` is at column 60, against `\|` at 59 above it. Cosmetic. The text fallback matches the diagram in meaning, except that it omits the construction-time probe the diagram shows at `:40`. |

### Findings

**N1 (blocking): the new transport adapter drops three responsibilities of the path it replaces, and
two of `SD1`'s claims become false.**

`SD1` (`security-design.md:33-49`) injects the adapter through `transport_factory`. That seam is a
**zero-argument callable** (`model_client.py:190`), and it bypasses `_build_bedrock_transport`
entirely (`:207-213`). Everything U2 does on that path therefore stops applying, and the design
restates none of it.

1. **`TC-5`'s structural claim no longer holds.** `:54-57` says "`ModelClient.invoke` has no model or
   temperature parameter, both are read off a single configuration ... One instance means two
   temperatures are unrepresentable." The `ModelTransport.invoke` protocol (`model_client.py:115`)
   carries only `prompt` and `tools`. The adapter must build the wire request with a model identifier,
   a temperature and `max_tokens`, and a zero-argument factory cannot hand it the client's
   configuration, so the adapter holds **its own copy**. Meanwhile `_to_response` stamps
   `model_identifier` and `temperature` from the *client's* configuration (`:269-270`), not from what
   went on the wire. So `append_iteration`'s header re-check (`run_record.py:321-331`) compares the
   configuration against itself. A mismatched adapter would send one model and record another, and
   every check would pass. The fix is to design it: the adapter is constructed from the **same**
   `ModelInvocationConfiguration` instance the client holds, and a test asserts that the outgoing
   request's model and temperature equal that configuration.
2. **Retry visibility (`D1`) is unguarded on the live path.** `BOTOCORE_RETRY_CONFIG`
   (`max_attempts: 0`) is applied only inside `_build_bedrock_transport` (`:358-362`), and
   `resolved_total_max_attempts` (`:378-395`) verifies *that* construction. An adapter that builds its
   own client without that `Config` inherits `legacy` retries, which I measured. Retries then happen
   invisibly inside one call, which breaks the team rule that retries are visible in the record. The
   existing check would still pass, because it inspects a client the live path no longer uses. This is
   the same factory-versus-wiring gap F3 found for the connection, one boundary over. The design should
   require the adapter to use `BOTOCORE_RETRY_CONFIG` and move the resolved-attempts check onto the
   adapter's constructed client.
3. **Error translation has no owner.** `classify` maps only U2's own four exception types. I confirmed
   that a botocore `ThrottlingException` classifies as `OTHER`, which is **fatal**. Only the adapter can
   translate provider errors into `ModelThrottled`, `ModelTimeout`, `ModelAccessDenied` and
   `ModelNotEnabled`, and `C7`'s retry/fail-fast clauses assume someone does. As written, the first
   throttle on a live run abandons it (`SD6` at `:223-228`). The translated exceptions must also carry
   no provider message text, for the same reason `fatal_message` takes no exception (`:92-95`). "It may
   log nothing" at `:41-43` does not cover an exception's string form propagating to the runner.

Two smaller consequences. First, "Nothing in U2 changes" (`:37`) is literally true, but it leaves
U2's default path, a `ModelClient` built without a factory, raising `NotImplementedError`. That
classifies as `OTHER`, and the resulting fatal message tells a credentialed user to "configure model
access". That is misleading in exactly the fail-informatively way the team rules forbid. Second, U2's
module docstring ("the one component that constructs a model client", `:3`) becomes false. Neither is
this unit's code to change, but both belong in the design's statement of what `C7`'s split costs.

The adapter is also missing from `logical-components.md`. The inventory (`:16-19`) and the opening
claim of "two components" (`:8`) omit it. The blast-radius table has no row for it: adding logging to
it, sending tool schemas, or building the client with default retries. And `:130` says "Nothing else is
shared", when the adapter is shared by both harnesses inside `ModelClient`. The category table at
`security-design.md:346` still reads "One module, two call sites" after `:59-61` changed the audit story
to three places. None of this inverts a dependency. U2 does not import U6, U6 implements U2's protocol,
and the runner wires the two together. So `C7`'s ownership split is coherent. It is just not yet
designed.

**N2 (blocking): `SD6`'s timestamp repair records a value that is not an invocation timestamp, and the
`BR1.5` branch cannot report retries through U2's public API.**

`:206-210`: `invocation_timestamp` is "derived from the run header rather than from `time`".
`AC2.2.2` (`stories.md:179-182`) requires each iteration to carry "**its** invocation timestamp", and
`C6` annotates the field "`AC2.2.2` requires it". A header-derived value gives twenty iterations a
timestamp that records when the run started, not when the call happened. That is fabricated evidence
in an anti-replay criterion, which is the exact shape `SD5`'s asymmetry exists to forbid. Two honest
sources are compatible with `NFR2.4`. One is a clock injected by the runner and called per invocation,
so the clock is read outside the harness path. The other is provider-supplied, like the request
identifier: the response's own date metadata, read by the adapter. The design should choose one of
these. "Derived from the header" satisfies the field's type and defeats its purpose.

On the failure branch: `invoke` raises without returning its retry count. U2's own error arm reads the
**private** `self._last_retry_attempts` (`model_client.py:322`). A harness that calls bare `invoke` and
"reproduces that branch" (`:197-201`) either reaches into a private member or records zero retries on
exactly the iterations where retries happened. Recording zero would break `BR1.5`'s "never silently
retried away" and the team rule on visible retries. So one of two things is true. Either something in
U2 does change (a public accessor, or retries carried on the raised exception), or the design must
accept the private reach explicitly. The phrase "Nothing in U2 changes" is contradicted a second time.

Cross-reference precision: `BR1.5` is the **foundations** unit's rule (`foundations/functional-design/
rules.md:72`). This unit's `rules.md` has only `BR1.1`-`BR1.4`, and this unit's counterpart is
`BR2.10`. It should be written "U2's `BR1.5`".

**N3 (blocking, small): the F3 reversal exists only in an Assumptions bullet, is contradicted in the
sibling document, and "two statements" is underspecified in a way that matters.**

- `SD2`'s body (`security-design.md:65-92`) is unchanged and contains no probe. The requirement appears
  only at `:411-424` under Assumptions, and in `logical-components.md:98` and `:114-119`. A decision a
  code generator must implement belongs in the decision.
- `logical-components.md:167-170` still says: "**The two unguarded blast-radius rows** ... An injected
  connection **cannot be verified as confined from inside this unit** ... both have their real
  mitigation in another unit." That directly contradicts `:98` and `:110-119` of the same file.
- My fourth shape shows why the probe must be pinned down. A read-write connection with
  `enable_external_access=false` **passes a `glob` probe** and **accepts writes**. Iteration 1 offered
  "a single `glob` probe" as one option, and the design says only "two statements". The probe must
  assert **both** mechanisms by reading settings: `access_mode = read_only` **and**
  `enable_external_access = false`, optionally plus `lock_configuration = true`. It needs **one negative
  control per mechanism**: the `read_only`-only shape and the read-write-no-external shape must each be
  refused. "A three-line negative control" in the singular (`:422`) is not enough.
- Cost check: the probe runs at construction, not import, so `SD7`'s import purity and the
  no-credential path are unaffected. Tests that construct the ungoverned harness need a real confined
  connection rather than a stub. That is cheap: an empty DuckDB file under a temporary directory works,
  as I did in `/tmp`. The design should say so, so that nobody adds a bypass flag for tests. "Refuses to
  run" is the right failure mode. It should raise a named exception at construction, before any model
  call, so it is never recorded as an iteration outcome and never reaches `SD6`'s error branching.

**N4: `A1` does not cover "presentation" on the governed path, because the model writes the prose.**

`traceability.json` credits `NFR3.2`'s presentation half to "SD4 scan A1". `A1`
(`security-design.md:158-165`) scans **this unit's code**. It is `NFR3.1`'s own inherited verification
(`security-requirements.md:143`), restated with an honest limit and a better location. That is
genuinely useful for `NFR3.1`. But on the governed path the figure a reader sees is written by the
**model** (`functional-spec.md:108-128`: the model composes prose from tool results), and `V1`'s four
checks (`:143-150`) test markers and provenance. They never compare the value a marker stands next to
with the record it resolves to. So "15%[1]" against a record whose value is 0.123 passes `V1`. U8's
diff of manifest against record passes too, and `A1` never sees it. The design correctly separates
claim-versus-record from manifest-versus-record (`:149-151`). It then leaves claim-versus-record owned
by no check anywhere, while crediting it to `A1`. There are two ways to close this. One is a fifth `V1`
check: every marked numeric token equals its record's value under one declared presentation rounding
rule. The other is to state plainly, in `SD4` and in the `NFR3.2` note, that the prose figure is
unchecked. Either is acceptable. The current text is not.

A related point on `A1` itself: the governed harness must serialise record values into tool results
for the model to read. `A1` should say explicitly that a lossless conversion (`repr`) is permitted and a
rounding or formatting conversion is not. Otherwise the first implementation either fails `A1` or
weakens it.

Leftover pointer: `SD10`'s `Satisfies` (`:338`) still lists `NFR3.1`, and `traceability.json` still
targets `SD4, SD10`. `SD10`'s body says nothing about arithmetic on record values, so the half of
iteration 1's F4 that concerned `SD10` is untouched. The two `Deferred` statuses are honest and should
stay. `NFR12.5` is arguably this unit's own opt-in observation rather than deferred elsewhere, but
`Deferred` is the conservative reading and is visible without prose. `N/A` would be wrong for both.

### Recount

| Item | Claimed | Recomputed |
|---|---|---|
| `SD` decisions | 10 | 10 (`SD1`-`SD10`) |
| Sub-requirements | 42 = 40 `OK` + 2 `Deferred` | 42; `upstream_ids` and `coverage` identical, in order; 40 `OK`, 2 `Deferred` |
| `traceability.json` targets against `Satisfies` lines | match | all 40 `OK` rows match exactly; the 2 `Deferred` rows carry free-text targets that are consistent with `SD4` / `SD3`+`SD8` but are not machine-parseable IDs |
| Boundaries / failure domains | `B1`-`B4`, `FD1`-`FD5` | yes |
| Blast-radius rows | 11 | 11, with no adapter row (N1) |
| Shared resources | 4 | 4, with the adapter unlisted (N1) |
| `W3` assertions | 10 | 10 |
| `BRx.y` in this unit's `rules.md` | 41 | 41; `BR1.5` is not among them (N2) |
| Confinement tests | 13 | 13 passed |
| Script checks | 17 | 17/17, exit 0 |

The other new references resolve: `NFR10.1`, `AC2.2.8`, `C7`, `C16`, and `OQ4`'s locations.

### Execution claims spot-checked

- `boto3` is pinned (`requirements.txt:18`, `boto3==1.42.3`) and imported lazily by U2 (`:355`,
  `:386`): **true**. The adapter adds no dependency, so `NFR11.1` holds.
- `transport_factory` exists and accepts an injected transport: **true**, but it is zero-argument
  (N1.1).
- The confinement probe discriminates confined, `read_only`-only and unconfined connections:
  **true**, and it also needs the fourth shape (N3).
- `SD6`'s partial-record claim and the `FATAL`/`RETRYABLE` partition hold as in iteration 1. On the
  live path, the partition applies only after translation (N1.3).
- No implementation code: **true**. One flow sketch, two diagrams.

### What must change before this proceeds

Everything below is paragraph-sized, and none of it is a redesign.

**N1:** add to `SD1` that the adapter is built from the client's own configuration instance, uses
`BOTOCORE_RETRY_CONFIG` (with the resolved-attempts check moved onto it), and translates provider errors
into U2's four classes with no provider message text. Then add the adapter to `logical-components.md`'s
inventory, blast radius and shared resources.

**N2:** choose an honest `invocation_timestamp` source, and say how the failure branch obtains its
retry count.

**N3:** move the probe into `SD2`'s body, specify that it asserts both mechanisms with one negative
control each, and fix `logical-components.md:167-170`.

**N4:** either add a claim-versus-record check to `V1` or state that the prose figure is unchecked, and
drop `NFR3.1` from `SD10`.

The strong parts of this revision should survive any edit: `SD4`'s diagnosis, `SD7`'s `OQ4` repair,
the digest correction, and the committed-evidence clause.
