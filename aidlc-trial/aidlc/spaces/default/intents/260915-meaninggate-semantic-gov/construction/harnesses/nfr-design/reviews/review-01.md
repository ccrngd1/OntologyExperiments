**Verdict:** NOT-READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

### Scope and what I executed

Reviewed `security-design.md`, `logical-components.md` and `traceability.json` against
`../nfr-requirements/` (all three artifacts plus `confinement-verification.py` and both reviews),
`../functional-design/{functional-spec,rules,entities}.md` and both of its reviews,
`inception/contract-design/contract-summary.md`, `inception/domain-design/{components,decisions}.md`,
`inception/user-stories/stories.md`, `inception/requirements-analysis/requirements.md`,
`inception/units-generation/unit-of-work.md`, `ideation/feasibility/constraint-register.md`,
`memory/{team,project}.md`, and the built tree under `meaninggate/` and `tests/`.

Executed rather than read:

- `confinement-verification.py` — **17/17, exit 0**, reproduced.
- `pytest --collect-only -q` — **293 collected**; `grep -c test_confinement` over that collection
  gives **13**, so the guard `SD2` leans on is real and in the default selection.
- Three DuckDB connection shapes against a loaded file, comparing `duckdb_settings()`,
  `current_setting('access_mode')` and a `glob('/etc/*')` probe on each. This is the measurement that
  refutes a stated claim in both documents (F3 below).
- Read the built `model_client.py` and `run_record.py` line by line rather than trusting the design's
  summary of them. Two of the design's structural claims survive that; two do not.

This design is better than its predecessors in the places that usually go wrong: `SD2`'s two-mechanism
argument is measured and correctly attributed, `SD3`'s coercion-site argument is verified structurally
true in built code, `SD10`'s repair of `NFR7.2` is exactly right, and the document contains no
implementation code — two ASCII diagrams and one four-line flow sketch, nothing a design stage should
not carry. The verdict is `NOT-READY` for two reasons only: the security design of the project's only
egress does not account for the fact that **the egress body does not exist and the built code assigns
it to this unit** (F1), and it designs the record-append path against a U2 API that cannot do what
`SD6` specifies (F2). Both are concrete, both are cheap to fix, and both feed the check list that
infrastructure-design is about to author.

### Findings

**F1 — BLOCKING. `SD1`'s central claim is false against the built source, and the only egress in the
project has no owner for the part that actually talks to the provider.**

`security-design.md:30-32` states: "Everything that can reach a provider is reachable from two lines
of code. An auditor asking 'what leaves this machine?' reads two call sites and `ModelClient.invoke`,
not a framework." And `:21-23`: "Neither harness talks to a provider SDK."

The built transport body does not exist. `meaninggate/foundations/model_client.py:364-369`:

```
class _BedrockTransport:
    def invoke(self, prompt: str, *, tools: tuple[str, ...]) -> dict[str, Any]:
        raise NotImplementedError(
            "the Bedrock request/response mapping belongs to the harnesses "
            "unit (U6); foundations supplies the transport boundary only"
        )
```

`ModelClient._resolve_transport` (`:207-213`) builds exactly that object when no `transport_factory`
is passed, which is the live path. So today `ModelClient.invoke` raises `NotImplementedError` on every
real call, and U2's own source names **this unit** as the owner of the Bedrock request/response
mapping. An auditor who reads two call sites and `ModelClient.invoke` reads the prompt being handed to
a method that does nothing; the code that composes the wire request, decides whether tool definitions
travel with it, and parses the raw response is unwritten and unassigned in this design.

This matters more here than it would anywhere else in the project:

- It is the one module where a credential, a region, and the full prompt meet, so it is squarely the
  subject of `NFR12.3` (no credential material in any message) and `NFR11.1` (no new dependency,
  "reaches the model through U2's existing client"). `NFR11.1` is recorded `OK` against `SD1` on
  precisely the premise that this unit does not touch a provider SDK.
- `C7` (`contract-summary.md:42`) makes U2 the contract owner of the model transport, while U2's code
  says the body is U6's. One of those is wrong and the design should say which. If U6 owes it, `SD1`'s
  shape and `SD7`'s "importing either harness module resolves no credentials, constructs no client" need
  restating for a module that must do neither at import but must hold provider-shaped code.
- `SD3`'s premise is half-affected. The string half is genuinely fixed by U2 and I verified it:
  `_to_response` (`:255-262`) stringifies every argument, so "every governed invocation begins as a pair
  of strings" is structurally true no matter who writes the body. The *tool-list-schema* half is not:
  whether the model ever sees legal enum values is decided in the unwritten body, and `SD3`'s
  round-trip cost (its own third assumption) is a direct function of that choice.

The fix is a paragraph, not a redesign: name the unit that owes the request/response mapping, and if it
is this one, say where it sits relative to `B1`, what it may log, and that the coercion site still sees
strings.

**F2 — BLOCKING. `SD6`'s per-loop record entry cannot be built on U2's recording API, and the design
reads that file without reconciling it.**

`SD6` (`:143-145`): "Each loop appends exactly one record entry as it completes, carrying the final
round trip's provider request identifier and the loop's **summed** token usage."

`ModelClient.invoke_and_record` (`model_client.py:276-345`) appends one `RunIteration` **per invoke**,
with `answer_value=response.text`, `token_usage=response.token_usage` and `retry_attempts` all taken
from that single round trip. It cannot sum across a loop, and using it per turn produces exactly the
failure `logical-components.md:97` lists ("Recording one entry per round trip breaks `C6`'s completion
invariant"). So under `SD6` this unit must call bare `invoke` for every turn and append the iteration
itself — and that has three consequences the design does not state:

1. **`BR1.5`'s never-drop-a-failure branch moves into this unit.** It currently lives in
   `invoke_and_record`'s `except` arm, which appends an `ERROR` iteration and only then re-raises. Bypass
   it and that guarantee has no implementation on the harness path — for the one requirement group whose
   whole point is that a failed call is a recorded outcome (`NFR7.1`, team rule on error outcomes).
2. **The `error:`-prefixed synthetic identifier becomes a cross-unit convention.** U2 documents it as
   "the only place this unit mints an identifier" (`:298-303`); if U6 appends error iterations, U6 mints
   it, which sits directly against `SD5`'s asymmetry rule and deserves an explicit exception.
3. **`SD1`'s "exactly one call site into the client" needs to name which entry point.** With two
   methods on the client and only one of them compatible with `SD6`, "one call site" is currently
   ambiguous in the document that makes it the audit story.

Related and unresolved in the same area: every `RunIteration` carries a required `invocation_timestamp`
(`run_record.py:168`, `_require`d on read at `:459`), while `SD5` and `NFR2.4` forbid any clock reading
"on either harness's path". `invoke_and_record` takes `timestamp` as a parameter, so injection is
available — but the design never says the timestamp is injected, and a code generator reading `SD5`
literally has a required field with no legal source.

**F3 — The unguarded injected-connection row is unguarded by choice, and the reason the design gives
for that choice is factually wrong. Measured.**

`security-design.md:308-311`: "`SD2` assumes the caller passes a confined connection and **this unit
cannot verify that it did** ... a defensive check inside this unit would duplicate U3's guard without
being able to prove more." `logical-components.md:88` and `:100-103` repeat it.

I probed three connection shapes on DuckDB 1.5.5, on this project's interpreter:

- Confined (`read_only=True` plus `CONFINEMENT_SETTINGS`): `enable_external_access=false`,
  `lock_configuration=true`, `current_setting('access_mode')='read_only'`, `glob('/etc/*')` →
  `PermissionException`.
- `read_only=True` only: `enable_external_access=**true**`, `lock_configuration=false`,
  `access_mode='read_only'`, `glob('/etc/*')` → **ALLOWED**.
- Unconfined read-write: `enable_external_access=true`, `access_mode='automatic'`, `glob` → **ALLOWED**.

So a two-statement assertion at construction — one `duckdb_settings()` read plus `access_mode`, or a
single `glob` probe expecting `PermissionException` — discriminates all three shapes from inside this
unit. The requirements document already establishes the material is available and *why it is
deliberately left available*: "`duckdb_settings()` remaining readable is accepted: it lets the agent
observe that it is confined" (`security-requirements.md:74-76`).

And it proves something U3's guard structurally cannot. `tests/synthetic_data/test_confinement.py`
guards the **factory**; the design's own argument at `:46-49` is that this is the right place for it. A
probe on the **injected object** guards the wiring, which is the exact failure mode the blast-radius
table's top row describes. These are different propositions, so "without being able to prove more" is
false. For the project's only execution of model-authored code, protecting the host, a two-line probe
whose negative control is three lines is not a duplicate check — it is the missing one. The design
should require it, or record an explicit human decision to accept an unguarded host boundary.

**F4 — `NFR3.2` and `NFR12.5` are recorded `OK` when their verification has left the unit. `OK` is not
the honest status, and `NFR3.1`'s pointer dangles.**

On the merits of the two repairs, judged separately from their status:

- **`SD4`/`NFR3.2` is correct as a diagnosis and legitimate as a reassignment.** I confirmed
  `GovernedClaim` has no `unrounded_value` — its fields are the two identifiers, `claim_text`,
  `reference_marker` and the four provenance identifiers (`contract-summary.md:1397-1408`) — so the
  verification as written is unimplementable without amending a frozen contract or writing the
  single-process tautology `project.md` has a learning about. Refusing both is right. The destination is
  real **as a specification**: `contract-summary.md:236-240` names manifest string against
  `repr(record.unrounded_value)` as "THE rule `AC7.1.3`-`AC7.1.8` are implemented against", and
  `stories.md:666-690` confirms all six criteria diff numerator, denominator and unrounded value against
  the manifest with no tolerance. Two precision problems, though. First, "assigned where it **already
  exists**" (`:118-119`) overstates: U8 is unbuilt — `meaninggate/` holds `foundations`, `ontology`,
  `semantic_layer`, `synthetic_data` and nothing else — so the check exists in a contract, not in code.
  Second, and more important, U8's check compares **manifest against metric record**. `NFR3.2` also
  carries "rounding happens at presentation only", and the presentation is *this unit's*. That half is
  not covered by U8's comparison, and is not covered here either, because of the pointer defect below.
- **`SD8`/`NFR12.5` is a correct diagnosis and an honest downgrade, wrongly labelled.** The vacuity
  argument is right and matches review-02's F5. But what remains on the default path is **no check at
  all** — the two structural constraints are protections the requirement does not nominate as its
  verification, and the marker gating it is not yet named (`security-requirements.md:343-344`).
- **The pointer defect.** `SD4:120-121` narrows this unit's obligation to "that the claim text is
  produced from the record without arithmetic. That is `SD10`'s scan." `SD10` designs exactly one scan,
  and it is over "the **assertion expressions** in this unit's tests for references to distribution
  statistics" (`:243-245`) — the `NFR7.2` repair. There is no arithmetic scan anywhere in the document.
  So `NFR3.1`, mapped to `SD4, SD10`, has no designed check, and review-02's finding that `NFR3.1`'s
  scan is only a conservative syntactic approximation is inherited without being addressed.

Two further mappings do not hold up. **`NFR10.1` → `SD7`**: the interpreter floor (Python 3.11+, in the
project venv) appears nowhere in `SD7`, which is about credential-free defaults. **`NFR12.3` → `SD6`**:
`SD6` covers the fatal message naming model and region; the prohibition on credential material in
**progress output** belongs to `SD9`, which is not cited, and nothing in the document addresses
credential-shaped values in the record. The protection exists in built code (`fatal_message` at
`model_client.py:87-96` deliberately excludes the exception from scope) — the *design* citation is thin.

A design stage is the right place to repair a defective check; the brief's question is whether `OK` is
honest afterwards. It is not, for a requirement whose verification has been moved to another unit or
demoted to an opt-in observation. `traceability.json` is machine-read; 42 of 42 `OK` with no `Deferred`
and no `N/A` tells a downstream reader that every one is designed-for and checkable here. Two are not.
The notes are excellent and should stay; the statuses should say `Deferred` (or `N/A` with the owning
unit named) so the exception is visible without reading prose.

**F5 — `SD7` declares `OQ4` resolved. It is open everywhere in the record, and resolving it in this
direction voids an acceptance criterion by assertion.**

`security-design.md:179-180`: "`OQ4` is resolved against a replay cache being inside this boundary, so
there is no substitution mechanism here to misuse." I searched the whole record. `OQ4` is open in
`requirements.md:248` with a named owner, open in `stories.md:1141-1146`, open in `personas.md:49-50`
and `:153-154`, open in `mockups.md:1153-1155`, and pre-assigned-but-open in `components.md:1286-1290`.
`AC2.2.8` is explicitly conditional on it: "If it is not, this criterion is void" (`stories.md:207-210`).
`team.md` contemplates the cache as permitted-with-limits, and `personas.md` gives a reader without
credentials a path that depends on it.

The upstream `NFR8.4` made the same claim and it was not caught. The *effect* is in the safe direction —
no cache means no substitution mechanism — but a design stage asserting an open question resolved, in
the direction that voids a criterion and removes a persona's path, is a scope decision belonging to the
`OQ4` owner (who is the human at this gate). Restate it as "`OQ4` is open; this design builds no
substitution mechanism, so `AC2.2.8` has nothing to land against unless `OQ4` resolves for a cache."

**F6 — `SD5`'s digest assumption is inverted relative to `BR5.7` and to `NFR2.3`'s own rationale.**

`security-design.md:305-307`: "Two answers with identical prose and differently-ordered claim sets would
produce the same digest. The total ordering by first marker appearance is what makes that case
unreachable."

The digest covers the rendered prose **and the reference block**, and `BR5.7` (`rules.md:530-542`)
requires the reference block to be **derived from the claim set**. A differently-ordered claim set
therefore yields a differently-ordered block and a **different** digest. The risk runs the other way,
and `NFR2.3` says so in as many words: the ordering exists "so two runs' claim sets compare without
sorting and an unstable order cannot **masquerade as a difference**" — a false positive, not a false
negative. The conclusion ("the two decisions are load-bearing together and neither should be removed
alone") is still defensible on `NFR2.3`'s reasoning; the mechanism given for it is wrong, and a future
editor who checks the stated mechanism will find it does not hold and may conclude the ordering rule is
decorative.

**F7 — Counts and cross-references: one wrong, the rest recompute.**

Recomputed independently: **10** `SD` headings `SD1`-`SD10`; **42** `upstream_ids`, **42** coverage
entries, identical lists in identical order, no duplicates, all `OK`; **11** blast-radius data rows;
**4** shared-resource rows; `B1`-`B4`; `FD1`-`FD5`; **41** distinct `BRx.y` in `rules.md`; **13**
confinement tests; **17** script checks, exit 0; **293** collected. Every `BR`, `AC`, `NFR`, `FR`, `C`,
`ADR`, `TC`/`VC`/`DC`/`LC`/`OC`/`PU`, `W`, `V` and `S` reference in both documents resolves to a real
definition — I checked all of them mechanically, including `ADR-011`'s "single permitted importer is
`DemonstrationRunner`" (`decisions.md:330-331`) and `AC8.1.1`'s "exactly one general query tool plus a
schema dump" (`stories.md:796-797`).

The one wrong count: `logical-components.md:137` cites "`W3`'s **eight** structural assertions". The
`W3` table has **ten** rows (`functional-spec.md:189-198`), and no reading gives eight — the three owned
by U8 would leave seven. In the one place a reader checks how many structural guarantees this unit has,
the number is wrong.

**F8 — `FD4`/`FD5` rest on eleven negative controls that are not committed anywhere, and the document
does not say so.**

`logical-components.md:78-80`: the two empty failure domains are empty "**by measurement** rather than
by intent: eleven escape probes, each verified to fail when its own mechanism is removed." I confirmed
the claim is **true** — review-02 reconstructed all eleven and I re-confirmed the decisive ones — and I
confirmed it is **not reproducible from this repository**: `confinement-verification.py` only ever opens
`warehouse.open_confined_connection()`; there is no variant-connection path in it. That was review-02's
`N3`, raised against the requirements artifact, and this document now leans on the same uncommitted
evidence one layer further out while describing it as measurement. The honest form is one clause: the
positive probes ship, the discrimination behind them was verified at review and is not yet committed.

**F9 — `SD9` claims congruence with a built pattern that differs in the one detail `SD9` leads with.**

`security-design.md:214-216`: "Progress lines go to `stderr` ... **silent by default** — enabled
explicitly, matching the pattern U4's gate already established." The opt-in half matches exactly
(`gate.py:144-147`, `report_progress: bool = False`). The stream does not: `gate.py:165` is a bare
`print(assert_ascii(f"[gate] {message}"), flush=True)` — **stdout**. Choosing `stderr` here looks right
to me, since `NFR15.2` makes progress presentation while the report owns stdout; but the design should
say it is *diverging* from U4's stream rather than matching it, and somebody should decide whether U4
then diverges from the demo's convention.

**F10 — `SD3`'s round-trip admission is adequate on the iteration count and silent on the record's
blindness.**

`FR9.3`'s verification is "The header states both, and the actual call count matches"
(`requirements.md:148`), and its 23 is 20 + 3, so the only coherent reading is *iterations*, not
provider round trips — which the design should state, because `W1`/`W2` already guarantee at least two
round trips per iteration before any rejection. Given that reading, the completion invariant does hold
and the admission at `:300-303` is fair. What is missing is one sentence: because `retry_attempts` counts
only repeated **failed** calls (correct, and `C6` genuinely supports it — `contract-summary.md:826-828`
specifies exactly that for `ModelThrottled`/`ModelTimeout`), a loop with five rejected arguments records
`retry_attempts = 0` and is indistinguishable in the record from a clean loop except through summed
token usage. That is the cost of `SD3`'s recoverable rejection path, and it is worth naming next to it.

**F11 — Cosmetic, recorded once.** The `B1` box's left edge is one column off between
`logical-components.md:26` and `:27` (the `┤` sits at column 23, the `┌` at column 22), and lines `:42`
and `:43` are 82 and 83 characters. The text fallback at `:50-56` is semantically faithful to the
diagram, which is what matters, and `NFR14.1`'s eighty-column rule binds generated output rather than
documents.

### Claims I verified as true

- **`GovernedClaim` really lacks `unrounded_value`** — `contract-summary.md:1397-1408`, eight fields,
  none of them the value. `MetricResultRecord.unrounded_value` exists. `SD4`'s diagnosis is exact.
- **`tests/synthetic_data/test_confinement.py` is 13 tests and in the default selection** — 13
  collected alone; 13 of the 293 in a full default collection.
- **`RunRecordStore._append` opens the file per call** (`run_record.py:342-345`) **and the
  seen-identifier set is an unguarded plain `set`** (`:293`, `:333`), with no `threading` import and no
  lock anywhere in the module. `SD6`'s "sequential is a specification, not a preference" is correctly
  grounded, and its statement that making it concurrent requires a change in U2 is right.
- **`FATAL_ERROR_CLASSES` and `RETRYABLE_ERROR_CLASSES` partition every `ModelErrorClass` member** —
  `{ACCESS_DENIED, MODEL_NOT_ENABLED, OTHER}` and `{THROTTLED, TIMEOUT}` against a five-member enum,
  disjoint and exhaustive (`run_record.py:83-107`).
- **`C6` really specifies `retry_attempts` incrementing on `ModelThrottled`/`ModelTimeout`** —
  `contract-summary.md:826-828`, verbatim. `SD6`'s reading is the contract's own.
- **The transport types tool arguments `tuple[tuple[str, str], ...]`** (`model_client.py:129`) **and
  `_to_response` stringifies every key and value** (`:255-262`), so `SD3`'s "every governed invocation
  begins as a pair of strings" is structurally enforced, not merely observed. The tool list really is
  names only (`:115`, `:216`).
- **`SD5`'s deliberate exception is enforced in built code** — `MissingProviderRequestIdentifier`
  (`:250-253`) refuses to "mint a local substitute", so the provider identifier cannot be derived.
- **`SD6`'s fatal-abandon path leaves a record U8 and U9 can interpret** — `ReadRunRecord.completion`
  is optional, `read()` succeeds without it, and `is_complete` exists with the docstring "False for a
  crashed run. That file is well-formed; only the completed-run invariants do not apply to it"
  (`run_record.py:187-200`). The claim at `:312-316` is true.
- **`SD10`'s `NFR7.2` repair is right and is the model for the other two.** `RunIteration` carries
  `answer_value: str | None` and no numeric field (`:164-174`), so the extracted figure reaches no file;
  deciding the prohibition over assertion expressions rather than test names removes exactly the
  substring-over-source-text shape the project forbids, and keeping the naming convention as a review
  obligation is the honest disposition. Note only that the extractor does not yet exist in U2 — placing
  it there is `D6`'s already-reviewed decision, but "living in U2" is present tense about unwritten code,
  the same tense problem as F4's "already exists".
- **`SD2`'s mechanism table is accurate**, including that `read_only` alone blocks none of the
  filesystem probes — I reproduced that directly (F3's second row), and it is the strongest single
  argument in the document.
- **No implementation code.** Two ASCII diagrams and one four-line flow sketch; nothing that belongs to
  code generation.

### What must change before this proceeds

F1 and F2 are the blocking pair, and both are paragraph-sized. F1: name the unit that owes the provider
request/response mapping and, if it is this one, place it against `B1` and say what it may log — the
security design of the only egress cannot leave the egress body unowned. F2: say which client entry
point the single call site uses, and if `SD6`'s per-loop append means bypassing `invoke_and_record`, say
that `BR1.5`'s failure branch and the `error:` identifier convention come with it, and where the
iteration timestamp originates.

F3 is a decision I would also want made before the check list is written: a two-line in-unit probe over
the injected connection is cheap, discriminating, and guards a proposition U3's factory guard cannot
reach. F4 and F5 are corrections to what the artifacts *claim* rather than to what gets built — two
traceability statuses, one dangling scan pointer, two thin mappings, and one open question restored to
open. F6 through F11 are accuracy repairs, the `W3` count and the inverted digest rationale being the
two a future reader would otherwise act on.
