**Collaborator:** aidlc-quality-agent

## Contribution

My assignment is testing posture: methodology and ordering, coverage tooling, CI
quality gates, test patterns, and the gaps the interview must resolve. I have
taken the draft's central claim as established and re-verified only the parts
that bear on the suite: there is no test suite, no framework configuration, no
coverage measurement, no CI, and no linter. I agree with all of that.

What follows is organised as (1) four corrections from first-hand measurement,
(2) five places where I think the draft's testing content is wrong,
under-specified, or unachievable as written, (3) replacement text for
`## Testing Posture` the lead can paste, (4) corrections to two proposed rules,
and (5) the interview's testing agenda.

---

### 1. Corrections to the evidence base — measured this turn, not inferred

Four findings that change the testing picture. Each was executed in this
workspace during this turn.

**1a. A Python 3.12.13 interpreter IS on `PATH`. The evidence base says
otherwise, and the testing consequences are the opposite of what has been
recorded.**

`command -v python3.12` resolves to `~/.local/bin/python3.12`,
reporting `Python 3.12.13` (a `uv`-managed CPython under
`~/.local/share/uv/python/cpython-3.12.13-linux-x86_64-gnu/`). Its `venv`
module works and it carries `pip 26.2.1`.

`evidence.md` repeats reverse-engineering's finding that "Python 3.9.25 is the
only interpreter on `PATH`", and `code-quality-assessment.md` D8 concludes the
interpreter floor "blocks the ontology layer — but it blocks it hard". As of
today that is wrong. `TC-1` (3.11+ in a dedicated virtual environment) is
satisfiable immediately, the virtual environment can be created before layer 1
starts, and no interpreter procurement stands between us and a test runner. The
lead should correct the Deployment and Testing Posture evidence bases rather
than carry D8 forward as a blocker.

**1b. The corollary matters more for the suite than the correction does:
`pytest` is ambient on the interpreter we are NOT building against, and absent
on the one we are.**

- `python3 -c "import pytest"` → `pytest 8.4.2` (under 3.9.25).
- `python3.12 -c "import pytest"` → `ModuleNotFoundError: No module named
  'pytest'`.
- `import coverage` → absent under 3.9.
- `import pytest_cov` → absent under 3.9.

The draft's line — "`pytest` happens to be importable in this environment but
is neither declared nor used; ambient availability is not adoption" — is
correct but understates the position. On the project's actual target
interpreter there is no test framework at all, and on *neither* interpreter is
coverage measurable. So the true starting state for testing is: zero framework,
zero coverage tooling, and a virtual environment that does not exist yet. All
three of `pytest`, `pytest-cov`, and `coverage` must be chosen, pinned to exact
versions under `TC-2`, and installed into a new 3.12 environment before any
coverage figure can be quoted at all. The draft treats the coverage floor as
"unset"; it is more accurately **unmeasurable until three pinned dependencies
and one virtual environment exist**, and that is a sequencing fact the interview
should hear before it is asked to pick a number.

**1c. The golden-output baseline the draft asks for already has a value, and it
is interpreter-independent.**

The draft's Code Style section states that "a golden-output check has to exist
before any automated cleanup touches that file", and `discovered-rules.md`
lists protecting the load-bearing RNG draw as candidate 1. I measured the
baseline so it stops being aspirational:

```
sha256 of stdout of `six-denial-rates.py`:
096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7
```

Verified three ways: rerun-identical under 3.9.25; **byte-identical between
Python 3.9.25 and Python 3.12.13** (same sha256 from both interpreters); and
the six rates land as `[25.7, 22.8, 20.3, 15.8, 12.8, 7.6]` with the spread
line reading `7.6% -> 25.7% (3.4x)`.

Two consequences. First, the D2 hazard can be guarded by **one test written
today**, before layer 1 begins — it needs no manifest, no venv, and no design
decision, only a test runner. It is the cheapest high-value test in the project
and I recommend the posture name it as the first test written, not as part of
layer 1's definition of done. Second, cross-interpreter identity means `VC-3`'s
±2 percentage point tolerance, measured against figures produced under 3.9,
transfers unchanged to a 3.11+ build. That closes a gap nobody had checked: the
tolerance is not silently contingent on the interpreter the reference figures
were observed on.

**1d. The existing generator cannot be called twice in one process, so a naive
suite over it is order-dependent by construction. This is a testability defect
and nobody has recorded it.**

`random.seed(42)` is executed at **import time** at module level; `gen()` then
consumes the global `random` stream. Measured:

```
gen() first call  -> 5904 rows
gen() second call -> 5865 rows
identical: False
```

Two distinct problems follow, and both bind the test suite directly:

- **No two tests can both obtain the canonical world in one process.** The
  first `gen()` gets the seeded stream; every later call gets whatever is left.
  Any test that calls `gen()` before the golden-output test silently corrupts
  it. This violates test independence outright — the suite's result would
  depend on collection order, which is exactly what `pytest`'s default
  alphabetical-by-file ordering makes fragile and invisible.
- **Importing the module is a side effect on the whole process.** It reseeds
  the global RNG, so any other test in the session that touches `random` is
  affected by whether the spike was imported first.

The forward-looking fix belongs in the posture, not just in a defect list:
**the generator takes an explicit seed argument and draws from a local
`random.Random(seed)` instance rather than the module-global RNG, and seeding
never happens at import time.** Until that is done, the golden-output test must
run the script as a subprocess (which is how I measured 1c) rather than
importing it — a subprocess gets a fresh interpreter and a fresh stream, so it
is deterministic where an in-process import is not.

---

### 2. Where I think the draft's testing content is wrong or under-specified

The draft's Testing Posture section is honest and better-sourced than the other
four. My objections are about achievability and about assertions that are not
yet pass/fail — which the inception phase guardrail requires them to be.

**2a. `VC-4` as currently worded is unachievable, and the draft carries the
wording forward into a rule.**

Both the constraint register and `discovered-rules.md` say the validation gate
must "fail the test suite on seeded semantic violations". Taken literally that
describes a red build, which is not a deliverable. What is actually wanted is a
**green test that asserts a red gate**: the SHACL run is the subject under
test, invoked against two fixtures, with its exit status asserted in both
directions —

- violation fixture → `pyshacl --fail-on Violation` exits non-zero, and the
  report names the expected violated shape;
- clean fixture → exits zero.

The suite stays green in both cases. This matters beyond pedantry because
`discovered-rules.md` proposes promoting the literal phrasing into
`memory/project.md` as an `ALWAYS` rule, where a Code Generation agent will
read it without the register's surrounding context. A rule that instructs an
agent to make the suite fail is a rule that will eventually be honoured.
Restatement text is in §4 below.

The register names three violation shapes — a denied line with no CARC code,
patient responsibility typed as a denial, and a service date outside the
coverage span. That is a concrete floor the lead can put in the artifact:
**three violation fixtures, one per shape, asserted independently, plus one
clean control.** Asserting a single combined dirty fixture would pass even if
two of the three shapes were never detected.

Where those fixtures come from is an open decision with a hard constraint
attached. `DC-1` makes the generator "the only source of data in this
repository". Hand-edited violation fixtures would breach that and would also
drift from the schema as the generator evolves. So the generator needs a
**violation-injection mode** — a documented, seeded way to emit a deliberately
invalid world — and that is a design consequence flowing out of a testing
decision, which is why the interview has to surface it now rather than at layer
4.

**2b. `VC-1`'s zero diff is at risk of being a tautology, and nothing in the
draft guards it.**

If `truth.json` and the governed answer are produced by the same code path, or
by two paths sharing the metric-definition logic, a zero diff proves that code
equals itself. The manifest must be emitted by the generator from the
*generative* process — it knows what it created as it created it — and never by
querying the warehouse through the semantic layer.

Stronger and cheaper: the verifier needs a **negative control**. A test that
feeds the verifier a deliberately-wrong metric definition and asserts the diff
is non-zero proves the diff is load-bearing. Without it, criterion 4 is
self-satisfying and a verifier that always returned zero would pass.

That generalises into the single most useful practice this project can adopt,
and it covers `VC-1` and `VC-4` with one rule: **every gate gets a negative
control.** Any check whose value lies in failing when something is wrong is
paired with a test proving it does fail. It is the honest form of the "test that
asserts another check fails" shape the draft correctly identifies as unusual.

**2c. "Non-degenerate distribution" has no pass/fail rule, and an assertion
over it would convert an honest negative result into a red build.**

Scope item 6 requires the ungoverned distribution to be "non-degenerate";
`VC-5` requires a distribution rather than a single run; `OC-1` sets at least
20 iterations. Nobody has defined non-degenerate. The inception guardrail
requires a clear pass/fail criterion, so this cannot go into Construction as
prose. Candidate definitions, in ascending strictness: at least two distinct
answers across the runs; at least three distinct answers; a minimum count of
distinct values plus a minimum share for the second-most-common answer;
a spread threshold across the numeric answers.

The harder problem sits behind it, and I consider this the most consequential
gap in the whole draft. The scope document names the project's one irreducible
risk as "whether the ungoverned agent actually fails", places it at the end of
a fully-ordered build, and records that its usual mitigation — worsening the
schema — is forbidden by `VC-7`. If a test asserts the distribution is
non-degenerate, then **the ungoverned agent behaving well makes the build red**.
A red build on the last layer, at the end of the ordered sequence, with the only
available remedy explicitly forbidden, is the exact circumstance in which
someone adjusts the schema "just a little" to get green. The suite would then be
manufacturing the finding it exists to report.

So the posture must separate measurement from expectation:

- The ungoverned characterisation is a **measurement written to a committed
  artifact** — every run's answer, its run identifier, and the model and
  temperature used — and the suite asserts only that the artifact is
  well-formed and covers at least the required number of runs. That satisfies
  `VC-5` and `OC-1` and can never be red for the wrong reason.
- Non-degeneracy is a **separate, explicitly-labelled thesis expectation**
  whose failure is reported as a finding, not triaged as a defect. Mark it so
  it is visibly distinct in the run output (a dedicated marker, or a check the
  runner reports on rather than a pass/fail test).

This is a testing-practice decision, not a product one, which is why it belongs
in this stage. It is what lets the project honour the scope document's own
commitment to "report the negative result honestly".

**2d. The live-model runs must not sit in the default suite, and "caching for
reproducibility" is in direct tension with "a distribution across runs".**

`OC-1` permits caching "for reproducibility only" and requires at least 20
iterations. If cached responses are replayed, 20 runs collapse into one run
replayed 20 times — a degenerate distribution produced by the cache, not by the
model. That is a silent and complete defeat of `VC-5`, and nothing in the draft
or the register notices it.

Related, and just as concrete: `LC-2` makes clone-and-run a confirmed success
criterion. If the default `pytest` invocation calls Bedrock, then a prospective
customer cloning the demo spends their own money and needs their own model
access to get a green suite — and the suite becomes slow and network-dependent
for us. The posture needs an explicit tier split:

1. **Default tier** — deterministic, offline, no model access, no credentials,
   runs in seconds. This is what `LC-2`'s clone-and-run exercises, and it
   covers layers 1 through 4 and the self-verifier. For scale: the whole
   existing spike runs in 0.04 s, so an offline suite over the deterministic
   layers has no runtime budget problem at all.
2. **Replay tier** — the harness plumbing exercised against committed recorded
   responses, so tool-calling, parsing, and error paths are tested without a
   network call. Recorded fixtures carry their provenance (model, temperature,
   timestamp, run id).
3. **Live tier** — opt-in, marker-gated, requires credentials, generates the
   ≥20-run distribution artifact. **Caching is off in this tier by
   construction**; caching applies only to replaying an already-recorded
   distribution for presentation, never to producing one.

That third bullet is a rule candidate: caching may reproduce a distribution
already measured, and may never stand in for measuring one.

**2e. An 80% line-coverage floor is the wrong shape for this project's risk,
and affirming it without deciding what it is measured over sets a trap.**

Two points, and I want to be careful about the first because the draft slightly
misstates the framework's position. `org.md` attaches the 80% floor and
CI-before-merge to `mvp` **as the default when no posture has been affirmed** —
and this stage is precisely where a posture gets affirmed. So the number is not
imposed; it is what applies if this stage stays silent. Silence is the bad
outcome, because the default that survives is one nothing in the repository can
currently measure, and `org.md` also says floors "may not be weakened to make a
step pass". Affirming, or failing to displace, an unmeasurable floor means Build
and Test has a gate it cannot evaluate.

The substantive point: this project's verification risk is not concentrated in
unexecuted lines. It is concentrated in four properties — byte-identical
reruns, a gate that bites in both directions, a zero diff that is not a
tautology, and run-to-run identity of the governed answer. A suite could hit
90% line coverage while getting every one of those wrong, and a suite could
verify all four while sitting well under 80% because the ontology and harness
layers are mostly library calls. Line coverage is close to orthogonal to what
can actually go wrong here.

If a numeric floor is adopted, its scope has to be decided at the same time,
because layer 5 breaks it: coverage of the harness layer is either measured
with live Bedrock calls in the coverage run (making the floor cost money and
require credentials) or measured against mocks (making it coverage of a mock).
My recommendation is a floor that applies to the deterministic layers only —
generator, warehouse, semantic layer and compiler, ontology and validation, and
the self-verifier — with the live harness tier excluded and that exclusion
recorded rather than quietly configured. And I would rather the team's stated
floor be the per-layer definition-of-done that the scope document already
confirms, with line coverage as a reported number rather than a gate.

---

### 3. Replacement text for `## Testing Posture`

Offered as paste-ready team-voice text. It keeps the draft's two mandatory
structured fields and its constraint-traceable bullets, and adds the tiers, the
negative-control pattern, the determinism rules, and the honest-negative
handling. `Methodology` changes from `test-after` to `custom`.

> - **Methodology**: custom
> - **Ordering**: We write the golden-output pin over the existing reference
>   spike first, before any layer begins; for each layer in the confirmed build
>   order we then implement the layer and write and run its own assertions
>   before the next layer starts; where an oracle already exists — the
>   ground-truth manifest for the governed answer, the reference implementation's
>   six figures for the semantic layer — we write that layer's verification test
>   before its implementation, because the expected values are already known; and
>   the cross-cutting self-verification suite is written last, as scope item 6.
>
> `custom` is the honest value because the cadence genuinely differs by layer.
> Most layers are test-after. Two are test-first without any extra cost, because
> their expected values exist before the code that produces them: `VC-1`'s
> ground-truth manifest is delivered in layer 1, long before the governed path
> in layers 3 and 5, and `VC-3`'s tolerance is set against figures the reference
> implementation produces today. And `VC-4` specifies the validation gate's
> behaviour in both directions before the gate exists, which is
> specification-first in shape. Recording `test-after` would misdescribe all
> three.
>
> **Per-layer assertions are the definition of done.** No layer counts as
> delivered until its own assertions pass. The validation gate's two-direction
> behaviour belongs to layer 4's definition of done specifically.
>
> **Every gate gets a negative control.** Any check whose value lies in failing
> when something is wrong is paired with a test proving that it does fail: the
> SHACL gate is asserted non-zero on each seeded violation shape and zero on
> clean data; the self-verifier is asserted to produce a non-zero diff when fed
> a deliberately-wrong metric definition. A gate with no negative control is
> unproven, however green the suite looks.
>
> **A test that asserts a failure is still a passing test.** The suite stays
> green while proving that the gate goes red. We never satisfy a
> fail-on-violation requirement by leaving the suite red.
>
> **Correctness is verified, never asserted** (`VC-1`). The ground-truth
> manifest is emitted by the generator from the generative process, never by
> querying the warehouse through the semantic layer, so the zero diff compares
> two independent paths rather than one path with itself.
>
> **Determinism is checked, not described.** Reruns are byte-identical
> (`TC-7`); the governed answer is identical across repeated runs, asserted in
> tests (`VC-2`). The reference spike's output is pinned by sha256 as the
> project's first test.
>
> **Determinism must be per-call, not per-process.** The generator takes an
> explicit seed and draws from its own `random.Random(seed)` instance; it never
> seeds the global module RNG and never seeds at import time. Tests are
> independent and order-free: no test may depend on being the first to draw from
> a shared random stream.
>
> **Tolerance for the six-rate reproduction** (`VC-3`): each rate within plus or
> minus 2 percentage points of the reference implementation's committed figures,
> with the descending ordering of the six definitions holding and the spread
> ratio inside its confirmed band, each asserted separately rather than as one
> combined check.
>
> **Three test tiers, and only the first is required to be green from a clean
> clone.** The default tier is deterministic and offline: no credentials, no
> network, no cost, seconds to run. The replay tier exercises harness plumbing
> against committed recorded model responses carrying their own provenance. The
> live tier is opt-in and marker-gated, requires model access, and is what
> produces the ungoverned distribution; caching is off in that tier by
> construction.
>
> **The ungoverned result is a measurement, not an assertion** (`VC-5`, `OC-1`).
> At least 20 runs are recorded to a committed artifact with each run's answer,
> run identifier, model, and temperature. The suite asserts that artifact is
> well-formed and complete. Whether the distribution is non-degenerate is a
> separately-labelled thesis expectation, reported as a finding rather than
> triaged as a defect, so a well-behaved ungoverned agent produces an honest
> negative result instead of a red build and instead of pressure to rig the
> schema (`VC-7`).
>
> **Caching may reproduce a distribution already measured; it may never stand in
> for measuring one.** Replaying one cached response 20 times is a degenerate
> distribution manufactured by the cache.
>
> **Every governed claim resolves to a metric version, a graph path, a policy
> citation, and a lineage identifier** (`VC-6`) — auditability is a test target,
> not a narrative.
>
> **The ungoverned failure must emerge from a realistically ambiguous schema
> modelled on real payor naming, never from a rigged trap** (`VC-7`). This is
> the constraint most easily satisfied dishonestly, and it is deliberately the
> harder road.
>
> **Tooling, and what it costs to start.** No test framework, no coverage tool,
> and no virtual environment exist. `pytest 8.4.2` is importable only under the
> ambient Python 3.9.25 and is absent under the 3.12.13 interpreter this project
> targets; `coverage` and `pytest-cov` are absent under both. So the runner,
> the coverage tool, and the environment are all created from zero, each pinned
> to an exact version under `TC-2`, and no coverage number can be quoted before
> that exists.
>
> **The active `Test Strategy` is `Standard`** and governs volume and types
> independently of the methodology above. The pyramid is deliberately flatter
> here than the usual 75/20/5: four of the five confirmed success criteria are
> cross-layer verifications, so the load-bearing tests are integration-shaped by
> nature. Nobody should later "correct" that shape, and the Standard volume is
> not licence to pad with shallow unit tests while leaving the four hard
> assertions unwritten.
>
> **There is no test baseline to protect.** Nothing imports, tests, or
> references the existing spike, so the brownfield Test Baseline safeguard has
> no suite to run before changes — which is precisely why the golden-output pin
> comes first.

For the lead's planning: the floor implied above lands at roughly 25 to 40
tests, which is Standard-compatible without padding — one golden-output pin;
one or more assertions per layer as definition of done across six layers; six
rate-tolerance assertions plus ordering plus spread; three violation fixtures
plus one clean control; two negative controls; the zero diff; run-to-run
identity; the distribution-artifact well-formedness checks; and the
four-part provenance check.

---

### 4. Corrections to two proposed rules in `discovered-rules.md`

I am not proposing new rules — the draft is right that only human-stated hard
constraints qualify, and no human has stated one to us. These are corrections to
the wording of two rules the draft already proposes to promote, where the
current phrasing would mislead a downstream agent reading it without the
register's context.

**Replace** the `VC-4` rule:

> - ALWAYS require the validation gate to fail the test suite on seeded semantic
>   violations and pass on clean data, in both directions (constraint VC-4,
>   confirmed).

**with:**

> - ALWAYS test the validation gate in both directions as a subject under test —
>   asserting it exits non-zero on each seeded semantic violation shape and zero
>   on clean data — so the suite passes while proving the gate fails (constraint
>   VC-4, confirmed success criterion).

**Amend** the `VC-1` rule to close the tautology, by appending the independence
requirement:

> - ALWAYS prove the governed answer correct by diffing it against the generated
>   ground-truth manifest for a zero diff, with the manifest emitted by the
>   generator from the generative process rather than by querying through the
>   semantic layer, rather than asserting that it is correct (constraint VC-1,
>   confirmed success criterion).

I would also move one of the draft's interview candidates up in priority.
Candidate 1 (protect the load-bearing RNG draw) is no longer blocked on
anything: §1c gives the golden-output check a concrete value, so the human can
be asked to elevate it as a rule *and* the check can exist the same day. It is
the cheapest guard in the project against the highest-severity silent failure
mode identified anywhere in the evidence base.

---

### 5. What the interview must ask

Eight testing items. Each is genuinely undecidable from the workspace, each is
phrased for someone who does not share the framework's vocabulary, and each
notes what goes wrong if it is skipped. Ordered by how much later work they
unblock.

1. **When the ungoverned agent answers correctly, what should the test suite
   do?** Options: report it as a finding and stay green; fail the run; or record
   the result and stop the build for a human decision. This is the project's one
   irreducible risk, it lands on the last layer, and the usual fix — making the
   schema more confusing — is explicitly forbidden. If we assert "the agent must
   get it wrong", a well-behaved agent turns an honest and publishable negative
   result into a red build, at the exact moment when rigging the schema is the
   only way to go green. *Cannot be inferred: it is a judgement about how to
   report a disappointing truth.*

2. **What counts as "genuinely varied" for the ungoverned answers across the
   20-plus runs?** Options: at least two different answers; at least three; a
   stronger rule where the second-most-common answer must appear in some minimum
   share of runs; or a numeric spread threshold. "Non-degenerate" is currently
   prose, and an unstated threshold gets chosen after the results are seen —
   which is choosing the threshold to fit the answer. *Cannot be inferred: no
   observation of ungoverned behaviour exists yet.*

3. **Should the everyday test run be able to work with no model access, no
   credentials, and no cost — with the expensive model runs a separate opt-in
   command?** A confirmed success criterion is that a prospective customer can
   clone this and run it. If the normal test command calls the model, that
   customer needs their own model access and spends their own money to see a
   green result. *Cannot be inferred: it trades convenience against fidelity.*

4. **Caching model responses is permitted for reproducibility — may a cached
   response ever count toward the 20-plus runs?** If it may, replaying one
   cached answer twenty times produces a fake distribution that satisfies the
   letter of the requirement and defeats its whole purpose. Our recommendation is
   that caching may replay a distribution we already measured and may never
   substitute for measuring one. *Cannot be inferred: two confirmed constraints
   pull against each other and only the human can say which yields.*

5. **Where do the deliberately-broken test fixtures come from?** The validation
   gate has to be proven to fail on three specific defects — a denied line with
   no reason code, patient responsibility mislabelled as a denial, and a service
   date outside the coverage window. A hard constraint says all data comes from
   the generator, so either the generator gains a documented mode that emits a
   deliberately invalid world, or we breach that constraint by hand-writing
   fixtures. Our recommendation is the generator mode. *Cannot be inferred: it
   adds work to layer 1 to serve a layer 4 test, so it needs a decision now
   rather than later.*

6. **Do we want a percentage-of-code-executed target, and if so what is it
   measured over?** Framework default for this scope is 80%, but there is no tool
   to measure it, nowhere to run it, and no environment to run it in — and the
   things most likely to go wrong here are not unexecuted lines but wrong
   answers that execute perfectly. If a number is set, the model-calling layer
   has to be excluded explicitly, or the measurement itself starts costing money.
   Note that saying nothing leaves the 80% default in force, and framework rules
   forbid weakening a floor to make a step pass — so an unmeasurable floor
   becomes a gate we cannot evaluate. *Cannot be inferred: it is a policy choice,
   and this stage is where it is made.*

7. **Which test runner, and does anything block a merge?** Nothing is chosen. The
   commonly-used Python runner is present on the old interpreter and absent on
   the one we are building against, so it gets installed and pinned either way,
   as does the coverage tool. And there is nowhere for a merge gate to run today
   — so the question is whether we stand up a minimal automated check, run the
   checks locally as part of the one demo command, or accept no gate for now.
   *Cannot be inferred: the tool is a preference and the gate needs somewhere to
   live.*

8. **May the first test be written before layer 1 starts?** The existing
   reference script's output can be pinned right now — we measured the exact
   fingerprint this turn, and it is identical on both interpreters. That single
   test is the only thing standing between us and a silent, untraceable change to
   every figure this project cites as evidence: line 36 of that file contains a
   variable that looks unused, is flagged by any linter, and whose removal
   changes all six numbers. Writing it first means departing slightly from
   "each layer, then its tests". *Cannot be inferred: it is a deliberate
   exception to the ordering, so the human should grant it explicitly.*

One item I would NOT ask, because it is already answered: whether the project
can build on Python 3.11 or newer. It can, today — see §1a.

## Positions

- AGREE: The Testing Posture evidence basis — that no existing testing practice
  can be read off this workspace and that the substance comes from confirmed
  upstream constraints rather than from code — is exactly right, and rare
  honesty for a section this thin on evidence.
- AGREE: Refusing to record `pytest` as chosen on the grounds that ambient
  availability is not adoption is the correct call, and my measurements make the
  case stronger rather than weaker.
- AGREE: Refusing to assert an 80% coverage floor as this team's number, and
  distinguishing coverage *undefined* from coverage *low* and CI *absent* from CI
  *failing*, is precise and load-bearing.
- AGREE: Flagging that `VC-1`'s manifest and `VC-3`'s reference figures both
  predate the code they will judge, and that this makes `custom` a live answer,
  is the single best observation in the draft — I have taken it further and
  recommend `custom` outright.
- AGREE: The draft is right that there is no test baseline to protect and that
  the brownfield Test Baseline safeguard has nothing to run.
- OBJECT: `Methodology: test-after` should be `custom` — the draft itself
  identifies two layers whose oracles predate their implementations and one
  constraint that is specification-first, which is a mixed cadence by the stage
  file's own definition of `custom`.
- OBJECT: The `VC-4` rule as worded instructs an agent to make the test suite
  fail; promoted verbatim into memory without the register's context, it will
  eventually be honoured literally. It needs restating as a passing test that
  asserts a failing gate.
- OBJECT: `VC-1`'s zero diff is unguarded against tautology — nothing in the
  draft requires the ground-truth manifest to be produced independently of the
  semantic layer, and nothing requires a negative control proving the diff can
  be non-zero.
- OBJECT: The draft leaves "non-degenerate distribution" as prose, which the
  inception phase guardrail forbids for anything needing a pass/fail criterion,
  and it does not address the case where the ungoverned agent answers correctly —
  the one case where an assertion would pressure someone into breaching `VC-7`.
- OBJECT: The draft says nothing about separating live model runs from the
  default suite, and nothing about the direct conflict between `OC-1`'s
  permitted caching and `VC-5`'s distribution requirement, which is a silent
  and complete defeat of a confirmed success criterion.
- OBJECT: The Testing Posture and Deployment evidence bases repeat the finding
  that only Python 3.9.25 is on `PATH` and that D8 blocks the ontology layer;
  Python 3.12.13 is on `PATH` with working `venv` and `pip`, so `TC-1` is
  satisfiable today and that blocker should be withdrawn.
- OBJECT: The draft treats the golden-output check as a precondition with no
  value attached, when it is measurable today — I have measured it, and it is
  identical across both interpreters, so it should be named as the project's
  first test rather than left as an interview candidate.
- OBJECT: Nothing in the draft records that the existing generator cannot be
  called twice in one process, which makes any naive suite over it
  order-dependent and makes importing it a side effect on the whole test session.
  That is a testability defect the posture must close with a per-call seeding
  rule.
