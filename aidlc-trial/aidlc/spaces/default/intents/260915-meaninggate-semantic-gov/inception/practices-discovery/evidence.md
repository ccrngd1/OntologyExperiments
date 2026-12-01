# Practices Discovery — Evidence

> The record behind `team-practices.md` and `discovered-rules.md`: what each of the
> four participants inspected or inferred, what the interview settled, what was
> corrected along the way, and what remains uncertain. Four participants
> contributed — the lead (release engineering) plus three support agents who
> inspected the lead's draft independently and did not see each other's work — and
> the human's nine interview answers are authoritative over all four.

## Corrections to the evidence base

Two of these change conclusions that were already written down. They are recorded
first because everything downstream depends on them.

### The interpreter finding was wrong, and the version floor is not a blocker

**Python 3.12.13 is available** at `~/.local/bin/python3.12` — a
`uv`-managed CPython with a working `venv` module and `pip`. The quality reviewer
measured it, the orchestrator verified it independently, and the lead verified it a
third time during this integration turn (`python3.12 --version` → `Python
3.12.13`; `import venv` succeeds).

The lead's own draft of this file repeated the reverse-engineering finding that
"Python 3.9.25 is the only interpreter on `PATH`", inherited from
`codekb/aidlc-trial/technology-stack.md`, and the feasibility assessment carried
the same claim into defect `D8`, which concluded that the interpreter floor "blocks
the ontology layer — but it blocks it hard". **That conclusion is withdrawn.**
`TC-1` (Python 3.11+ in a dedicated virtual environment) is satisfiable today, the
environment can be created before the first layer starts, and no interpreter
procurement stands between this project and a test runner.

**The discrepancy is left in place upstream, deliberately.**
`codekb/aidlc-trial/technology-stack.md` and the `D8` row in
`codekb/aidlc-trial/code-quality-assessment.md` still carry the superseded claim.
Reverse-engineering artifacts are outside this stage's declared outputs, so this
stage does not edit them; anyone reading `D8` should read this section instead. The
correction is also stated at the head of the interview file, so the human saw it
before answering.

Two corollaries worth carrying forward, both measured rather than assumed:

- **`pytest` is ambient on the interpreter we are *not* building against and absent
  on the one we are.** `pytest 8.4.2` imports under 3.9.25; under 3.12.13 it is a
  `ModuleNotFoundError`. `coverage` and `pytest_cov` are absent under both. So the
  true starting state for testing is zero framework, zero coverage tooling, and no
  virtual environment — every one of which is created from scratch and pinned under
  `TC-2`. The draft's "ambient availability is not adoption" was right and
  understated.
- **The reference spike's output is identical across both interpreters.** The
  quality reviewer measured its stdout digest as
  `096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7`, rerun-identical
  under 3.9.25 and byte-identical between 3.9.25 and 3.12.13, with the six rates
  landing as `[25.7, 22.8, 20.3, 15.8, 12.8, 7.6]` and the spread line reading
  `7.6% -> 25.7% (3.4x)`. Two consequences: the golden-output pin can be written
  today with a concrete expected value, and `VC-3`'s plus-or-minus 2 percentage
  point tolerance — measured against figures observed under 3.9 — transfers
  unchanged to a 3.11+ build. Nobody had checked that the tolerance was not
  silently contingent on the interpreter.

### A rule of the lead's was unachievable as worded

The lead's draft promoted `VC-4` as `ALWAYS require the validation gate to fail the
test suite on seeded semantic violations and pass on clean data`. Taken literally
that describes a red build, which is not a deliverable — and promoted into team
memory, stripped of the register's surrounding context, a Code Generation agent
would eventually honour it literally. Both the quality reviewer and the developer
reviewer reached the same objection independently.

The promoted rule now states the achievable shape: a **passing** test whose subject
under test is the gate, asserting that it rejects each seeded violation shape and
accepts clean data. `team-practices.md` carries the same restatement plus the
concrete floor the register supports — three violation fixtures, one per named
shape (a denied line with no reason code, patient responsibility typed as a denial,
a service date outside the coverage span), asserted independently, plus one clean
control. A single combined dirty fixture would pass even if two of the three shapes
were never detected.

## What each participant inspected

### Lead (release engineering) — first-hand verification

Re-ran the previous stage's absence claims rather than trusting them, for the parts
bearing on practices:

- `git rev-parse HEAD` → `ace5e5952474ef79cc7d214ba947b718d69e76b2`;
  `git rev-list --count HEAD` → **1**, one author, message
  `Scaffold AI-DLC 2.9.0 (Claude Code harness)`, empty body.
- `git branch -a` → exactly one branch, named **`master`**. `git remote -v` →
  **empty, no remote configured**.
- `git status --porcelain` → `six-denial-rates.py` untracked;
  `memory/project.md` modified; `codekb/`, `intents/`, `knowledge/` untracked.
  `git ls-files` → 302 tracked files, none of them a `.py` file.
- `.git/hooks/` → sample hooks only, no active hook.
- Verified **absent**: `.github`, `.gitlab-ci.yml`, `buildspec.yml`, `Jenkinsfile`,
  `.pre-commit-config.yaml`, `pyproject.toml`, `requirements.txt`, `setup.py`,
  `setup.cfg`, `tox.ini`, `pytest.ini`, `conftest.py`, `.flake8`, `.ruff.toml`,
  `ruff.toml`, `mypy.ini`, `.coveragerc`, `.editorconfig`, `.prettierrc`,
  `README.md`, `docs/`, `Makefile`, `Dockerfile`, `tests/`, `test/`, and the
  confirmed build directory `meaninggate/`.
- `.gitignore` read in full; carries the `BEGIN AI-DLC:gitignore` marker and is
  therefore framework-generated, not team-authored style evidence.
- `.claude/scopes/aidlc-mvp.md` → `depth: Standard`, **`skeleton: on`**.
- `memory/templates/` → does not exist, so no artifact template constrains this
  stage's section shapes beyond the stage contract.

It also read all six reverse-engineering artifacts in full (`code-structure.md`,
`technology-stack.md`, `dependencies.md`, `code-quality-assessment.md`,
`architecture.md`, `business-overview.md`), the constraint register's 25
constraints, the scope document's nine must-have items and confirmed Testing
Boundary, and the three rule layers. On the rule layers: `team.md`'s five practice
sections are **empty** — this is a first run, so there is no affirmed baseline —
and `project.md`'s practice sections are empty while its `## Corrections` carries
six agent-behaviour learnings from earlier stages. Those six are not team
engineering practices and none was promoted into a practice; one of them did shape
the method, in that the environment checks were run before drafting rather than
asked of the human.

### Quality agent — testing posture

Measured four things in the workspace this turn: the 3.12.13 interpreter and its
`venv`/`pip` (§ Corrections), the absence of `pytest`/`coverage`/`pytest_cov` on
the target interpreter, the reference spike's stdout digest and its
cross-interpreter identity, and a **testability defect nobody had recorded** — the
spike cannot be called twice in one process. `random.seed(42)` runs at import time
at module level and `gen()` consumes the global stream, so a first call yields
5,904 rows and a second 5,865. Any test that calls `gen()` before the golden-output
test silently corrupts it, which makes a naive suite order-dependent by
construction and makes *importing* the module a side effect on the whole test
session. Hence the per-call seeding convention in the practice, and hence running
the pin as a subprocess until that convention lands.

It also identified the tautology exposure on `VC-1`, the missing pass/fail
definition of "non-degenerate", the caching-versus-distribution conflict, and the
tier split; supplied replacement `## Testing Posture` text and the two rule
rewordings; and argued that a line-coverage floor is close to orthogonal to this
project's actual verification risk.

### Developer agent — code-level conventions

Read `six-denial-rates.py` in full and re-verified every claim it relied on:
`pct(1, 0)` returns `0.0` (the empty-denominator defect, reproduced); seeding at 42
then drawing `random.choices([1,2,3], weights=[60,30,10])` then `random.random()`
yields `0.025010755222666936` against `0.6394267984578837` for a bare draw, proving
the line-36 draw advances the stream; importing the module leaves the global RNG
reseeded; `import six-denial-rates` is a `SyntaxError`, so **the file cannot be
imported by name at all** — which obstructs the very test the `D2` mitigation
depends on, and renaming it is safe *before* the pin exists because a rename cannot
perturb the stream. It also confirmed the file's longest lines are 91, 91 and 92
characters with no tabs and no trailing whitespace, and that definition 1's label
is 57 characters against a 52-character field.

Its substantive objections: the blanket naming rule collides with `VC-7`/`PU-2`;
`Line.group` is the one field name that violates the draft's own naming praise;
the draft is silent on file organization and layer boundaries though `LC-1` and the
proto-Units already fix them; `TC-8` was carried as a rule to remember rather than a
boundary to enforce; "no error handling" is three boundaries with incompatible
failure semantics, one of which carries an evidence-integrity consequence; the
empty-denominator remedy belongs in the metric layer's return type; the `D2` hazard
generalises to the much larger new generator; and the freeze on the spike was
scoped too broadly, since pure formatting cannot change a figure.

### DevSecOps agent — lint, security, supply chain

Read `.gitignore` in full and confirmed **zero data-shaped or secret-shaped
patterns** (`*.csv`, `*.tsv`, `*.parquet`, `*.duckdb`, `*.db`, `*.sqlite*`,
`*.xlsx`, `.env`, `*.pem` all absent) — it is a Node-flavoured default plus the
AI-DLC workspace layout and covers nothing about Python, with `?? __pycache__/`
untracked and unignored in the working tree as direct proof. Also: no active git
hook, no `.pre-commit-config.yaml`, a single author (`cc`) in all
commit metadata, `~/.aws/credentials` present as a long-lived static file at mode
600 with `AWS_REGION` and `AWS_EC2_METADATA_DISABLED` in the environment, and the
spike's only emitted identifier is `CLM-%06d` with no member, provider, or
organisation name anywhere.

Its central point was that the eight clean security rows in the quality assessment
are a consequence of a 127-line script's scope rather than a posture anyone built,
and that all of them invert at the three integration boundaries the confirmed build
adds (DuckDB file I/O, an LLM with an arbitrary-query tool, and Bedrock over the
network). It supplied the risk-R-7 resolution that realism belongs in schema and
code systems while values stay fictional, the `TC-6` credential-leak concerns, the
containment argument for the ungoverned harness, the supply-chain case for hashes,
the observation that a tripped resource limit is indistinguishable from a rigged
trap, and the licence gap. It also recorded two things as deliberate non-proposals:
the enterprise security tooling its role normally reaches for is disproportionate
here and would be theatre in an artifact a customer may read, dynamic scanning does
not apply at all, and the unpinned `uvx @latest` MCP servers in `.mcp.json` are
harness configuration outside the product boundary.

**It also caught a self-contradiction in the lead's `## Code Style`**, which is now
resolved. The draft listed "debt markers stay out" among conventions to keep, with
`noqa` and `type: ignore` named among the markers verified absent — while the
documented mitigation for the line-36 trap is an inline suppression plus an
explanatory comment, which would introduce this repository's first `noqa`. As
written, the convention forbade the correct fix for the highest-severity latent
trap in the codebase. The practice now **carves out documented load-bearing
suppressions** explicitly rather than dropping the bullet: unexplained debt markers
are still discouraged, and a narrow, rule-specific, commented suppression is the
right answer where a tool is wrong about the code. The clean suppression count was
a consequence of having no tooling, not a practice anyone chose.

## The interview decisions

Nine questions, all answered. These override both the lead's draft and every
reviewer recommendation.

| # | Decision | Effect on the artifacts |
|---|---|---|
| Q1 | **A — no walking-skeleton ceremony.** First increment is the generator plus its ground-truth manifest, as an ordinary gated increment | `## Walking Skeleton` now states this as affirmed rather than as the lead's reading. The `skeleton: on` scope default is resolved against, on the grounds that reversing the confirmed bottom-up sequencing would undo an approved decision |
| Q2 | **A — rename the trunk to `main`** | `## Way of Working` records `main` as the trunk; promoted as a rule. The rename itself is a later action, not this stage's |
| Q3 | **A — mixed cadence, stated honestly** | `Methodology` is `custom`, not `test-after`; `Ordering` is one sentence built on the quality reviewer's replacement wording |
| Q4 | **A — each of the 20+ runs is a distinct model call** | Resolves the caching-versus-distribution conflict. One `ALWAYS` and one `NEVER`; a cache may replay a recorded set of distinct runs and may never manufacture unobserved variance |
| Q5 | **D — synthetic-data-only stands on discipline alone.** All three proposed mechanisms declined | The constraint is recorded as the hard rule it already is. No mechanism was invented to fill the gap, and the rule was not softened to match the missing mechanism. See below |
| Q6 | **B — one naming rule, warehouse as an exception noted elsewhere** | One `ALWAYS` naming rule in the rule file; the exemption is stated unmissably in `## Code Style` as a block quote, and reinforced by a `NEVER` grounded in the confirmed `VC-7`/`PU-2` rather than invented |
| Q7 | **B — adopt `ruff`, `mypy`, `pytest`; drop the numeric coverage floor** | Tool config in `pyproject.toml`, exact pins in `requirements.txt`. The confirmed verification criteria are the bar. See below |
| Q8 | **A — commit the source and settle the licence now**; publication target is a separate later step | Two rules (source under version control; licence before external sharing). Publication target stays open |
| Q9 | **A — no deployment practice.** Distribution is the repository; shipping means the demo runs from a clean clone | `## Deployment` records that plainly, and the staging-and-production default is not carried, not even as a placeholder |

### Q5 in full: a hard rule with no mechanical enforcement, by explicit decision

This deserves stating plainly rather than in a table cell, because the gap is real
and the reasoning matters.

Synthetic-data-only (`DC-1`) is a **confirmed hard constraint**, and the project's
entire compliance position rests on it: `DC-2` concludes that no regulatory
framework attaches *because* the rule holds. The security reviewer verified that
the rule has **no mechanical enforcement whatever** — no data-shaped or
secret-shaped ignore pattern, no commit hook, no test — and that DuckDB will write
a database file on disk during every run, one `git add -A` away from being
committed. It also observed, correctly, that this is the one load-bearing claim in
the initiative that is asserted rather than verified, in a project whose own ethos
(`VC-1`) is that correctness is verified and never asserted.

Three mechanisms were put to the human: data and credential ignore rules before the
first commit, a test asserting no data file is under version control, and a
secret-and-data scan before any push. **All three were declined** (`Q5` = `D`): the
rule stands on discipline alone.

So, recorded honestly:

- **The rule is unchanged and unsoftened.** It is promoted as `NEVER allow real
  protected health information or personally identifiable information to enter this
  repository at any point`, with `DC-2`'s voiding consequence attached in the same
  line so the stakes are unmissable to anyone who reads only the rule.
- **It has no mechanical enforcement, and this was an explicit human decision, not
  an oversight.** The mechanisms were offered, described concretely, and refused.
  Nothing in the practice or the rules invents one in their place.
- **The residual exposure is what the reviewer described**: the realistic breach is
  not malice but a contributor dropping a real extract beside the generator to check
  the definitions against production, or an agent committing the working tree
  wholesale. Both are one command, both are silent, and git history is permanent if
  the repository is ever pushed to a public remote.
- The three declined mechanisms are recorded in `discovered-rules.md` § Candidates
  not promoted as **declined, not pending**, so a later stage does not re-propose
  them as if they had never been considered.

### Q7 in full: an affirmed posture replacing an unaffirmed default

`org.md` attaches an 80% line-coverage floor and CI-before-merge to the `mvp`
scope, and the lead's draft treated that as a framework position to be negotiated.
The quality reviewer corrected the reading, and the correction is load-bearing:
`org.md` states that default **"when no posture has been affirmed"**, and
practices-discovery is precisely where a posture gets affirmed. So the number was
never imposed — it is what applies if this stage stays silent.

Silence was the bad outcome, because the surviving default would have been one
nothing in this repository can measure: no coverage tool on either interpreter, no
virtual environment, no CI, and no dependency manifest from which any of them could
be built. `org.md` also holds that floors "may not be weakened to make a step
pass", so an unmeasurable floor would have handed Build and Test a gate it cannot
evaluate.

The human affirmed `Q7` = `B`: adopt the toolchain, drop the numeric floor, and let
the confirmed verification criteria be the bar. That is **legitimate precisely
because the framework default applies only where no posture has been affirmed** —
this is a replacement at the layer the framework designates for it, not a weakening
of a floor that was in force. It is also the substantively better bar here: the
project's verification risk sits in byte-identical reruns, a gate that bites in both
directions, a zero diff that is not a tautology, and run-to-run identity of the
governed answer, none of which a percentage of executed lines can speak to. Line
coverage may still be reported as a number; it is not a gate.

## Reviewer proposals accepted as practices rather than rules

The interview elevated no reviewer proposal to a rule beyond what it stated
directly, and two reviewers were explicit that parts of their own contributions
were candidates rather than rules. Four proposals were nonetheless adopted as
working conventions in `team-practices.md`, because a practice needs no human
elevation to be sound:

- **Every gate gets a negative control** (quality reviewer's unifying practice).
  Adopted, and judged sound. It closes the unguarded-tautology point in one move:
  nothing previously required the ground-truth manifest to be produced
  independently of the semantic layer, so a zero diff could have proved that code
  equals itself, and nothing required a test proving the diff can be non-zero. The
  same shape covers the validation gate. The independence requirement was strong
  enough to fold into the promoted `VC-1` rule as well, because it is what makes the
  confirmed criterion mean anything.
- **A failed model call is recorded in the ungoverned distribution as an error
  outcome, never silently retried away and never dropped** (developer reviewer).
  Adopted into `## Testing Posture` rather than `## Code Style`, because its
  consequence is the integrity of the distribution artifact: discarding failures
  biases the distribution in the demo's favour, which is the dishonesty `VC-5` and
  `VC-7` exist to prevent.
- **Non-degeneracy as a labelled thesis expectation rather than an assertion**
  (quality reviewer). Adopted because the alternative is actively dangerous: if a
  test asserts the ungoverned agent must fail, then a well-behaved agent turns an
  honest, publishable negative result into a red build on the last layer of a
  fully-ordered build — at the exact moment when rigging the schema is the only way
  to green, and `VC-7` forbids that. The suite therefore asserts the measurement
  artifact is well-formed and complete; the thesis expectation is reported as a
  finding.
- **Owned randomness, per-entity seeds, no import-time side effects** (both the
  quality and developer reviewers, from independent measurements). Adopted because
  the `D2` hazard generalises: on the much larger generator, under `TC-7` and
  `VC-1`, one shared global stream means any later edit — a new field, a reordered
  entity, an early-exit branch — shifts every subsequent draw and invalidates the
  entire manifest.

The freeze on the reference spike was **narrowed** as the developer reviewer asked:
it names lint autofix, refactor, import reordering, and reflow of that file until
the pin exists, rather than implying the team can run no tooling at all. Two moves
that cannot perturb the stream — renaming the file to an importable name, and
commenting line 36 as load-bearing — are called out as safe to do first.

## Declined, and why

- **The three `DC-1` enforcement mechanisms** — declined by the human at `Q5`. Not
  reinstated in any form.
- **Hash pinning and `--require-hashes`** — well argued (exact pins leave the
  transitive tree floating; a hash, not a version string, defeats a substituted
  artifact) but never put to the human. `Q7` adopted the toolchain without it, so it
  is a candidate. Adopting it silently would be inventing a constraint the human did
  not choose.
- **`pip-audit`, `bandit` scoped to the `TC-8` query boundary, and a pre-commit
  hook** — same reasoning: proportionate, unasked, therefore candidates. The
  reviewer's own recommendation that enterprise security tooling and dynamic
  scanning stay out of the practice is followed, and recorded so its absence is a
  decision rather than an oversight.
- **Risk R-7 as a rule** — the register records that converting R-7 into a
  constraint was offered and **not** selected upstream, so it stays a risk. Its
  mitigation is a convention in `## Code Style` (realism in schema and code
  systems, obviously fictional values), which is the right home for it.
- **Two co-equal naming registers** — the developer reviewer's preferred shape
  (`Q6` = `A`). The human chose `B`, one rule with the warehouse as an exception
  noted elsewhere. Honoured: there is one naming rule, and the exemption is a block
  quote in `## Code Style` written so that a contributor tempted to tidy the wide
  table reads why they must not, reinforced by a `NEVER` line drawn from the
  confirmed `VC-7`/`PU-2` rather than from the reviewer's proposal.
- **A skeleton or stubbed reach-every-layer first increment** (`Q1` options `B` and
  `C`) — declined by the human in favour of `A`.
- **A coverage floor with the model layer excluded** (`Q7` option `A`) — declined in
  favour of dropping the floor entirely.
- **`TC-4`, `TC-9`, `TC-10` as practice rules** — product-shaped requirements that
  bind through the constraint register and belong to requirements analysis. `TC-8` is
  the deliberate exception, admitted because it is the product constraint an agent is
  most likely to breach while writing code.

## What we inferred, and how far we would defend it

| Inference | Confidence | Basis |
|---|---|---|
| No branching, merge, review, or commit-message convention exists to discover | **High** | One commit, one branch, one author, no remote, no PR history — no signal to read, as opposed to a weak signal |
| Peer review cannot be a practice here | **High** | `OC-3` confirms a single decision-maker; there is no second person and no remote to open a review on |
| The staging/production deployment default is inapplicable rather than merely unaffirmed | **High**, and now affirmed at `Q9` | Zero integration boundaries, no remote, no environment, no IaC, no service, Operation phase entirely `SKIP` |
| "Release" means a clean clone that installs and runs | **High** | `LC-2` is a confirmed success criterion; scope items 7 and 8 are the runner and the README |
| The everyday test run should need no model access | **Medium-high** — derived, not asked | Follows from `LC-2` together with `Q4`: if the default command makes live calls, a customer needs their own access and budget to see green. Recorded as a practice, not a rule |
| The existing file's naming and value-set conventions are worth carrying forward | **Medium-high** | Judged good by the quality assessment and aligned with the project's own thesis. Still one file by one author — a habit, not a standard, which is why `## Code Style` presents these as conventions we adopt deliberately rather than as practice already established |
| A layer-shaped package tree is also the feature-shaped tree here | **Medium-high** | The layers are distinct problem domains rather than horizontal slices, and `LC-1` plus the proto-Units already fix the decomposition |
| `test-after` was the right methodology | **Withdrawn** | The draft recorded it as an `org.md` default, not a finding, and flagged that the confirmed criteria mix cadences. `Q3` settled it as `custom` |
| An 80% coverage floor is this team's number | **Withdrawn** | Never asserted, and `Q7` displaced it |
| The interpreter floor blocks the ontology layer | **Withdrawn** | Verified false. See § Corrections |

## Remaining uncertainty

Open items, and where each is expected to land. None of them blocks the affirmation
gate; all of them will be asked again by a later stage if they are not settled.

**Settled in principle, unsettled in detail**

- **Which licence.** `Q8` settled that the licence is settled now and that a licence
  file must exist before the repository is shared. The choice between Apache-2.0 and
  MIT is still recorded as open upstream, and no `LICENSE` file exists. Nothing in
  this environment has any of the decided libraries installed, so their licence
  compatibility has been argued but **not verified first-hand by anyone** — that
  verification belongs at the moment the manifest is written.
- **Where the repository is published.** Explicitly deferred by `Q8` as a separate
  later step. An unconfirmed repository home appears in the intent statement. Until a
  target exists, clone-and-run has nowhere to be cloned from, which is a tension
  between two confirmed things rather than a defect in either.
- **How strict `mypy` becomes**, and whether annotations are required beyond package
  boundaries. `Q7` adopted the tool; the settings are a Construction decision.

**Genuinely open, and each has a downstream consequence**

- **What counts as "non-degenerate"** for the ungoverned distribution. The scope
  document uses the word; nobody has defined a threshold. This was not asked, and it
  matters that it is settled *before* the runs are observed — a threshold chosen
  after the results are in is a threshold chosen to fit the answer. The practice
  makes it a reported finding rather than a pass/fail assertion, which buys time
  without settling it.
- **Where the deliberately-invalid validation fixtures come from.** `DC-1` makes the
  generator the only source of data in the repository, so hand-written violation
  fixtures would breach a hard constraint and would drift from the schema as the
  generator evolves. The clean answer is a documented, seeded violation-injection
  mode in the generator — which adds work to layer 1 to serve a layer 4 test, so it
  needs deciding early. Not asked in the interview.
- **Whether the ground-truth manifest is committed or regenerated.** `TC-7` makes
  generation byte-identical, so a committed copy buys little; leaving it out keeps
  the repository at zero data files. Not asked, and now lower-stakes because `Q5`
  declined the ignore rules that a committed manifest would have needed an exception
  from.
- **Where the model-response cache lives, what it contains, and whether it is
  committed.** `OC-1` permits caching for reproducibility; no artifact in this
  workflow has placed the cache. `Q4` bounds what a cache may be *used for* — replay
  a recorded set of distinct runs, never manufacture variance — but not where it
  sits. If it is committed so that a customer without model access can reproduce the
  distribution, it becomes a shipped artifact and needs the same scrub as any other:
  no credentials, no account identifiers, no request headers, no session tokens.
- **What happens to the existing spike.** Whether `six-denial-rates.py` moves into
  `meaninggate/`, is absorbed by the semantic layer, or is frozen as a reference
  oracle is unresolved, and the developer reviewer's reading — that `VC-3`'s
  tolerance exists to absorb the fact that the new generator produces a richer world
  than the reference's 4,000-claim quarter, which would make the reference a frozen
  oracle over its own dataset rather than a second live implementation — is a
  well-argued inference that no confirmed decision states. It determines whether the
  golden-output pin is a permanent regression guard or a one-time migration aid.
- **Authoring identity in git history.** Every commit carries
  `cc`. Raised by the security reviewer, not asked, cheap now and
  expensive after a public push.
- **Whether anything ever gates a merge.** `Q7` settled adoption, not enforcement.
  There is no CI and no manifest from which one could be built, and a manifest is
  Construction's first act. The practice records that the adopted checks run locally
  for now.
- **Resource limits on the ungoverned harness.** The security reviewer's point that
  a tripped timeout or row cap is indistinguishable from a rigged trap — and must be
  recorded as an excluded run to investigate rather than as a semantic failure — is
  sound and unasked. It interacts with `Q4`'s distinct-call requirement, since an
  excluded run is not a measured run.

## Method note

Four participants, one integration. The lead alone updated the four declared
artifacts under `inception/practices-discovery/`. No contribution file, no interview
questions file, no active-space memory under `aidlc/spaces/default/memory/` (a
deterministic tool promotes at the affirmation gate), no reverse-engineering
artifact, and no application source was edited. The trunk was not renamed and no
licence file was created — both are decisions recorded here and acted on later. The
timestamp artifact was refreshed at integration.
