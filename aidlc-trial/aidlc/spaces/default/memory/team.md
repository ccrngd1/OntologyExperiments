# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance; contradictions with broader policy are rejected.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

We work **trunk-based**. One trunk, all work merged into it through short-lived
branches that resolve within a day or two; no long-lived integration or release
branches. We **squash-merge** each Construction Bolt into the trunk, so the trunk
carries one commit per Bolt named by the Bolt slug and the Bolt's intermediate
history stays on its source branch until the worktree is discarded. We accept
losing intermediate commits on the trunk because the workflow's audit log
preserves the full event sequence.

**Our trunk is named `main`** (`Q2`). The repository's single branch is currently
`master`; it is renamed to `main` before the first Construction Bolt, because
every branching default and the Construction worktree tooling resolve the Bolt
base and merge target to `main`, and because `master` is a term we avoid. The rename is a one-command change while there is one branch
and no remote.

**We are one operator, not a team.** Decision authority rests with the single
person running this workflow (`OC-3`), so a practice that requires a second
person's pull-request review cannot be honoured and we do not claim one. Our
review gate is the workflow's own approval gates.

**The application source is version-controlled, starting now** (`Q8`). The one
existing application file is untracked, in a single copy, on one machine; that is
the immediate gap and it closes with a commit. The licence is settled in the same
pass, because a repository shared with a prospective customer under no licence
conveys no usage grant and so defeats the value `LC-2` exists to deliver.
**Choosing a publication target is a separate, later step**, and no remote is
configured today — until one exists, "merge to trunk" means a local merge and
nothing is published anywhere.

## Walking Skeleton

**We run no walking-skeleton ceremony** (`Q1`). The active scope file declares
`skeleton: on`, and the human has resolved that conflict against it: the
confirmed scope document sequences strictly bottom-up, treats nothing before the
two harnesses as showable, and records that an early thin slice through the
riskiest end of the system was offered and declined. Reversing that sequencing to
satisfy a default would undo an approved decision.

**The first build increment is the seeded generator and its ground-truth
manifest, run as an ordinary gated increment** — layer 1 of the confirmed build
order, with no thin end-to-end slice ahead of it and no throwaway work.

The ladder prompt still applies after the first increment ships: we choose whether
the remaining increments run autonomously or each one gates, and the choice
persists as `Construction Autonomy Mode`.

## Testing Posture

- **Methodology**: custom
- **Ordering**: For each layer in the confirmed build order we implement the layer and then write and run its own assertions before the next layer begins, except where the expected answer already exists — the reference spike's pinned output, the ground-truth manifest that is the oracle for the governed answer, and the six already-measured reference rates — in which case we write that check first, and the cross-cutting self-verification suite is written last as scope item 6.

`custom` is the honest value, and it is what the human affirmed (`Q3`): the
cadence genuinely differs by layer. Most layers are test-after. Some are
test-first at no extra cost because their expected values exist before the code
that produces them — `VC-1`'s ground-truth manifest is delivered in layer 1, long
before the governed path in layers 3 and 5, and `VC-3`'s tolerance is set against
figures the reference implementation produces today. `VC-4` specifies the
validation gate's behaviour in both directions before the gate exists, which is
specification-first in shape. Recording `test-after` would misdescribe all three.

- **No numeric coverage floor** (`Q7`). The confirmed verification criteria
  (`VC-1` through `VC-7`) are our bar instead: they are stronger and far more
  specific than a percentage. This project's verification risk is not concentrated
  in unexecuted lines but in four properties — byte-identical reruns, a gate that
  bites in both directions, a zero diff that is not a tautology, and run-to-run
  identity of the governed answer. A suite could reach 90% line coverage while
  getting every one of those wrong. Line coverage may be reported as a number; it
  is not a gate.
- **Per-layer assertions are the definition of done.** No layer counts as
  delivered until its own assertions pass. The validation gate's two-direction
  behaviour belongs to layer 4's definition of done specifically.
- **Every gate gets a negative control.** Any check whose value lies in failing
  when something is wrong is paired with a test proving that it does fail: the
  validation gate is asserted to reject each seeded violation shape and to accept
  clean data; the self-verifier is asserted to produce a non-zero diff when fed a
  deliberately wrong metric definition. A gate with no negative control is
  unproven however green the suite looks.
- **A test that asserts a failure is itself a passing test.** We satisfy
  `VC-4` with a green test whose subject under test is the gate: the gate exits
  non-zero on a violation fixture and the report names the expected violated
  shape; it exits zero on a clean fixture. We never satisfy a fail-on-violation
  requirement by leaving the suite red.
- **Three violation shapes, asserted independently, plus one clean control.** The
  register names a denied line with no reason code, patient responsibility typed
  as a denial, and a service date outside the coverage span. One combined dirty
  fixture would pass even if two of the three were never detected.
- **Correctness is verified, never asserted** (`VC-1`), and the diff compares two
  independent paths. The ground-truth manifest is emitted by the generator from
  the generative process — it knows what it created as it created it — and never
  by querying the warehouse through the semantic layer. A manifest produced by the
  path under test would make the zero diff prove that code equals itself.
- **Determinism is checked, not described.** Reruns are byte-identical (`TC-7`);
  the governed answer is identical across repeated runs, asserted in tests
  (`VC-2`). The reference spike's stdout is pinned by digest, which is what makes
  it safe to touch that file at all.
- **Tests are independent and order-free.** No test may depend on being the first
  to draw from a shared random stream. Until the generator takes its seed
  per-call, a check over the reference spike runs it as a subprocess rather than
  importing it, because a fresh interpreter gets a fresh stream.
- **Tolerance for the six-rate reproduction** (`VC-3`): each rate within plus or
  minus 2 percentage points of the reference implementation's committed figures,
  with the descending ordering of the six definitions holding and the spread ratio
  inside its confirmed band, each asserted separately rather than as one combined
  check.
- **Every one of the at least 20 ungoverned iterations is a distinct model call**
  (`Q4`, `OC-1`). A cache may replay a recorded set of distinct runs for someone
  who cannot make live calls; it may never manufacture variance that was not
  observed. Replaying one cached response twenty times is a distribution produced
  by the cache, not a finding about the agent.
- **The ungoverned result is a measurement, not an assertion** (`VC-5`, `OC-1`).
  Each run's answer, run identifier, model, and temperature are recorded to an
  artifact, and the suite asserts that artifact is well-formed and covers at least
  the required number of runs. Whether the distribution is non-degenerate is a
  separately labelled thesis expectation, reported as a finding rather than
  triaged as a defect — so a well-behaved ungoverned agent yields an honest
  negative result instead of a red build, and instead of pressure to rig the
  schema (`VC-7`).
- **A failed model call is recorded as an error outcome in the distribution, never
  silently retried away and never dropped.** Discarding failed iterations biases
  the distribution in the demo's favour, which is exactly the dishonesty `VC-5`
  and `VC-7` exist to prevent. Retries, where used, are visible in the record.
- **The everyday test run needs no model access, no credentials, and no
  spend.** That follows from `LC-2` together with `Q4`: clone-and-run is a
  confirmed success criterion, and if the default test command made live calls a
  prospective customer would need their own model access and their own budget to
  see a green result. The live runs that produce the ungoverned distribution are a
  separate opt-in, marker-gated command.
- **Every governed claim resolves to a metric version, a graph path, a policy
  citation, and a lineage identifier** (`VC-6`) — auditability is a test target,
  not a narrative.
- **The ungoverned failure must emerge from a realistically ambiguous schema
  modelled on real payor naming, never from a rigged trap** (`VC-7`). This is the
  constraint most easily satisfied dishonestly, and it is deliberately the harder
  road.
- **Tooling: `pytest`, pinned exactly** (`Q7`, `TC-2`), configured in
  `pyproject.toml`. Nothing exists yet: `pytest` is importable only under the
  ambient Python 3.9.25 and is absent under the Python 3.12.13 interpreter this
  project targets, and no virtual environment exists. Runner and environment are
  both created from zero before any test runs.
- **The active `Test Strategy` is `Standard`** and governs volume and types
  independently of the methodology above. The pyramid is deliberately flatter here
  than usual: most of the confirmed success criteria are cross-layer
  verifications, so the load-bearing tests are integration-shaped by nature.
  Nobody should later "correct" that shape, and Standard volume is not licence to
  pad with shallow unit tests while the hard assertions go unwritten.
- **There is no test baseline to protect.** Nothing imports, tests, or references
  the existing spike, so the brownfield Test Baseline safeguard has no suite to run
  before changes — which is precisely why the digest pin over that file comes
  early.

- The six-rate reproduction band is plus or minus 1 percentage point per rate, narrowing the plus-or-minus-2 figure recorded earlier under this heading and in constraint VC-3. The band is a shape sanity check subordinate to the exact diff against the ground-truth manifest, not the correctness oracle: it compares the generated world's rates against the reference world's committed figures, and those two worlds are deliberately different, so the band's centre is not the generated world's true value. (learned 2026-09-22) <!-- cid:260915-meaninggate-semantic-gov:contract-design:a18a3ae8a1d94cee9f861448d4aa55b0b6581b6aa2dd0727273630daa9c4ac9d -->

## Change Control

<!-- Affirmed by the team. Mode: strict or relaxed. Strict here holds for every intent and cannot be changed from chat. -->

## Deployment

**This project has no deployment** (`Q9`). Distribution is the repository itself,
and "shipping" means the demo runs correctly from a clean clone. There is no
service, no environment, no integration boundary, no infrastructure-as-code and no
container, and every Operation-phase stage is out of scope for this workflow. The
framework default — deploy on merge to staging, gate production on a separate
approval — presumes environments and a running service, so we do not carry it
here, not even as a placeholder.

What release means for us, from confirmed decisions:

- **The unit of delivery is a clone that runs.** `pip install -r requirements.txt`
  followed by the documented run command works from a clean clone, with no manual
  setup step that is not documented (`LC-2`).
- **We verify that claim rather than assuming it**: a fresh virtual environment on
  Python 3.11 or newer, a clean clone, the install, and the documented command.
  This is the same discipline the rest of the project applies to its own
  correctness.
- **One command produces the result.** Scope item 7 is the command-line runner
  that produces the side-by-side contrast and the verification report; item 8 is
  the README carrying the run instructions.
- **The code lives in a `meaninggate/` subdirectory at the repository root**
  (`LC-1`). That directory does not exist yet.
- **Rollback is `git revert` plus re-running the demo.** With no environment and no
  persisted state there is nothing to drain, shift, or roll back beyond the source
  itself.
- **The licence lands before the repository is shared with anyone outside the
  team** (`Q8`). Without it the recipient has no grant to use what they cloned.
- **There is no continuous integration and nothing gates a merge today.** The
  checks we adopt run locally. A dependency manifest has to exist before any
  runner, linter, or type checker can, and that manifest is Construction's first
  act.

## Code Style

**Names carry their meaning.** Python identifiers, metric definition names,
ontology classes and terms, test names, and CLI flags are domain-faithful: prefer
the full X12 term over an abbreviation or a generic word. This is the one naming
rule (`Q6`), and it is load-bearing rather than cosmetic in a project whose whole
thesis is that meaning lives in the data. The existing spike earns this already
with `clp02`, `carc`, `header_denied`, and `is_rejection`. One field in it does
not: `Line.group` is the X12 Claim Adjustment Group Code, reads as generic English
"grouping", and will collide with the grain and grouping vocabulary the metric
definitions need — new code uses `adjustment_group_code`.

> **The one exception, and it is not debt.** The generated warehouse's column
> names (`PU-2`) are **deliberately cryptic**, with mixed grain and meaning
> carried in values rather than labels. That is a confirmed requirement, not a
> defect: `VC-7` makes it a success criterion that the ungoverned agent's failure
> emerge from a realistically ambiguous schema modelled on real payor naming
> conventions rather than from a rigged trap, and an agent handed a clear schema
> has nothing to be confused by. Those column names are **never renamed for
> clarity, never linted for naming, and never tidied by a style pass.** Anyone who
> "improves" them has destroyed the demonstration's premise while appearing to
> comply with the naming rule above. If you are reading this because a naming
> check flagged the wide table: the check is wrong, the table is right.

**Realism lives in the schema; the values are obviously fictional.** What `VC-7`
needs is realistic column naming, real code systems (`CLP02`, `CARC`, `277CA`,
the `CO`/`PR` responsibility groups) and the header-versus-line grain ambiguity.
It needs nothing realistic about the *values*, so generated member and subscriber
identifiers, provider names, National Provider Identifiers, and payor and health
system names stay plainly invented. This mitigates the recorded risk that the
synthetic world is mistaken for real data; it costs `VC-7` nothing.

**Tooling** (`Q7`): **`ruff`** for both lint and format at 88 columns, **`mypy`**
over `meaninggate/`, and **`pytest`** for tests. Tool configuration lives in
`pyproject.toml`; exact dependency pins live in `requirements.txt` (`TC-2`).
Those are separate concerns and coexist normally — `TC-2` mandates the pins, it
does not forbid a `pyproject.toml`, and without one there is nowhere to configure
any of the tools. Type annotations are required on new function signatures at
package boundaries.

**Nothing modifies the reference spike until its output is pinned.** At
`six-denial-rates.py:36` a line-count draw is taken and then goes unused on the 8%
front-end-rejection branch. Any linter will flag it as an unused variable, and it
is not dead: the *draw* advances the shared seeded random stream for every one of
the 4,000 claims, confirmed empirically. Removing or relocating it silently
changes every figure this project cites as evidence. So no lint autofix, no
refactor, no import reordering and no reflow touches that file until a
golden-output check pins its six figures, their ordering, and the spread — and
that pin is cheap, interpreter-independent, and comes early precisely so the
freeze is short-lived. Two safe moves that cannot perturb the stream: renaming the
file to an importable name (`six-denial-rates.py` cannot be imported by name at
all, which obstructs the very test meant to protect it), and adding an inline
comment at line 36 stating that the draw is load-bearing.

**Suppressions are permitted when they are load-bearing and explained.** We do
not leave `TODO`, `FIXME`, `HACK`, or `XXX` without a stated rationale, and we do
not use a suppression to make a tool quiet about a real problem. But a `noqa` or a
`type: ignore` **is** the correct fix where a tool is wrong about the code — the
load-bearing draw above is exactly that case — and such a suppression is narrow,
specific to one rule, and carries a comment saying why. The existing file's clean
suppression count is a consequence of having no tooling, not a practice anyone
chose, so we do not promote it into a prohibition that would forbid the correct
fix for the highest-severity trap in the codebase.

**Randomness is owned, never global.** Generators take an explicit seed and draw
from their own `random.Random` instance, passed in as a parameter; per-entity
randomness derives from a stable function of the root seed and the entity's own
identity, so generation order and newly added fields cannot perturb unrelated
entities. **No module-level side effects at import, and no mutation of
process-global state at import** — the existing spike seeds the global RNG at
import time, which makes any suite that imports it order-dependent. Under `TC-7`
and `VC-1` a single shared stream means any later edit invalidates the whole
manifest, so this convention is what keeps the manifest trustworthy as the
generator grows.

**The ground-truth manifest is produced in the same pass that produces the
data**, never recomputed by a second implementation — otherwise the zero diff
compares two artifacts that can silently drift apart.

**No semantic literal appears in a computation.** Every eligibility decision
cites a named value set or a metric-definition field. The spike does this
partly — `DENIAL_CARCS`, `CONTRACTUAL_REDUCTION`, `DUPLICATE` — while the `clp02`
status codes and the `PR` literal are still inline; finishing the job is the
obvious extension, and an enumeration for the status and group codes makes the
remaining literals unrepresentable. Under the metric layer these sets stop being
module constants and become fields of the metric definitions themselves.

**Comment the intent of a rule, not the mechanics of the code** — then migrate the
comment into data. The spike is legible because every record field and every
definition carries a comment stating its eligibility rule and its intent. Under
the metric layer each of those comments becomes structured data (grain, numerator,
exclusions, time anchor, owner, version, confusable neighbours). That is this
project's own thesis applied to its own source.

**Each eligibility rule has exactly one implementation** — authored as data in the
metric definition and executed by the compiler, never additionally re-implemented
as a Python filter. Two divergent versions of the same exclusion would let
`VC-3`'s tolerance quietly absorb the difference.

**Free-form SQL exists in exactly two places and is structurally unreachable from
everywhere else.** Query strings are constructed only in the semantic compiler
(deterministically, from a typed metric request) and in the ungoverned harness
(the one general query tool it is required to have). No governed, semantic,
ontology, graph, or verification module imports the ungoverned harness, and no
governed tool signature accepts a free-text query, an SQL fragment, or an
arbitrary predicate — governed tool parameters are enumerated types. Both halves
are checkable: an import-graph assertion over the package tree, and a scan for SQL
construction outside the two permitted modules. Governed SQL is built with
parameter binding, never by string-interpolating model-supplied text.

**Errors surface at every integration boundary, and the three coming boundaries do
not share a policy.** The spike has no error handling, which is accurate rather
than culpable for a script with no I/O — it stops being acceptable at the
warehouse, ontology, validation, and model boundaries we are about to build.

- **An empty or degenerate metric population is never a zero.** `pct()` currently
  returns a well-formatted `0.0` on an empty denominator, which is precisely the
  condition a governed denial-rate layer exists to surface, dressed up as a
  publishable number. Do not inherit it. The governed metric layer returns a
  record rather than a bare float — numerator, denominator, an explicit undefined
  where the population is empty, metric version, lineage identifier, policy
  citation, and graph path — so the presentation layer cannot read a number out of
  it without deciding what to render, `VC-6`'s four-part provenance is satisfied
  structurally rather than per call site, and the unrounded value survives for
  `VC-3` to check (round at presentation only). A denominator shared between two
  definitions is explicit on the record, not implied by the order of the code.
- **The validation gate has three distinguishable outcomes**: conformant,
  non-conformant with its violations (the designed failure `VC-4` tests for), and
  a validation error with its cause, which fails the run loudly and is never
  reported as a caught semantic violation. Never wrap the validation invocation in
  a bare or broad `except` — a gate that "fails" because its shapes file would not
  parse satisfies `VC-4`'s letter while proving nothing.
- **Model access fails closed and fails informatively.** Throttling and timeouts
  are retryable with backoff; access denied and model-not-enabled are fatal and
  fail fast with the model id and region in the message. We never substitute a
  canned, stubbed, or cached-as-if-live answer for a live call on either harness —
  a silent fallback would make the whole contrast theatre.

**File organization follows the layer boundaries, because here the layers are the
features.** Generation, warehouse, semantic definitions and compiler, ontology and
validation, graph, the two harnesses, verification, and the CLI are distinct
problem domains rather than horizontal slices of one, so a layer-shaped tree under
`meaninggate/` is also the feature-shaped tree and Code Generation should not be
told to fight it. One package per proto-Unit boundary, with the ungoverned harness
the only module permitted to hold free-form SQL; `tests/` mirrors the package
tree. Module names are importable — lowercase, underscores, no hyphens — one
primary concept per module, and `__init__.py` carries only the package's public
surface, never internal wiring.

**Magic numbers become configuration the moment a second dataset shape is
needed.** The spike's probability ladder, its 8% rejection rate, its line-count
weights, and its CARC bag are inline literals; defensible in a fixed-seed spike,
and note that changing any of them changes every published figure.
- Key a protective lint or type-check exclusion to a directory or glob, never to a filename another requirement will change. A filename-keyed entry silently stops matching after the rename, so the guard looks present while doing nothing. (learned 2026-09-17) <!-- cid:260915-meaninggate-semantic-gov:units-generation:a82a2820dc62da95956096e2dd079c1e090a52d197f014dcb3771993c0647b89 -->

## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
