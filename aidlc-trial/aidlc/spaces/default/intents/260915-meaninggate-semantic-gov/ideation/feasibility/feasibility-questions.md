# Feasibility & Constraints — Questions

Context: the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
confirmed five success criteria and a seven-item product boundary, and left five
assumptions open. Several of those assumptions are feasibility questions, so they are asked
here.

Findings from inspecting this workspace, offered as context for the questions below:

- Python on PATH is 3.9.25. The reference documents call for Python 3.11 or newer.
- `duckdb`, `rdflib`, `pyshacl`, and `networkx` are all absent from the current environment.
  `pytest` and `PyYAML` are present. `boto3` and `litellm` are absent.
- The prior spike is present at the project root as `six-denial-rates.py` (127 lines,
  seeded with 42). Running it reproduces the documented figures exactly: 25.7%, 22.8%,
  20.3%, 15.8%, 12.8%, 7.6% — a 3.4x spread on identical data.

## Q1. Python version — the environment is 3.9.25 but the design calls for 3.11+

The reference documents specify Python 3.11 or newer. This workspace's `python3` is 3.9.25.
The spike itself runs fine on 3.9, so nothing yet forces 3.11 — but `pyshacl` and recent
`rdflib` releases have their own floors, and match statements or newer typing syntax would
break on 3.9. How should this be resolved?

A. Install and target Python 3.11+ in a dedicated virtual environment for this project;
   treat 3.9 as the system interpreter only.
B. Target the available 3.9 and constrain library versions to those that still support it,
   accepting that some `pyshacl`/`rdflib` versions become unavailable.
C. Target 3.11+ but leave the installation to whoever runs the demo; document the floor in
   the README and let `pip` fail loudly on an older interpreter.
D. Not yet decided — record as a risk and resolve before the build starts.
X. Other (please specify)

[Answer]: A

## Q2. Dependency installation — how should the four missing libraries be provided?

`duckdb`, `rdflib`, `pyshacl`, and `networkx` are not installed. The acceptance criterion
about cloning and running requires `pip install -r requirements.txt` followed by
`python demo.py` to work from a clean clone.

A. A project-local virtual environment with a pinned `requirements.txt` — exact versions
   pinned so the demo is reproducible for anyone who clones it.
B. A `requirements.txt` with minimum-version constraints rather than exact pins, so it stays
   installable as upstream moves.
C. Both: pinned versions in `requirements.txt` for reproducibility, plus a documented
   looser constraint set for people who want current libraries.
D. Not yet decided — record as a dependency and resolve at build time.
X. Other (please specify)

[Answer]: A

## Q3. LLM access — what provider routing should the two harnesses use?

Both harnesses must use the same model and the same temperature; this is what makes the
divergence attributable to semantics rather than to the model. The reference documents say
"existing provider routing (litellm/Bedrock as already wired)", but neither `litellm` nor
`boto3` is installed here and no routing is configured. This was left open in the intent
statement.

A. AWS Bedrock via `boto3`, using the credentials already on this machine's default
   credential chain.
B. `litellm` as a provider-agnostic layer, configured by environment variable so the demo
   works against whatever provider the person running it has.
C. Bedrock for this build, with the harness written behind a thin interface so another
   provider can be swapped in later without touching the demo logic.
D. Defer the decision: build the layers below the harnesses first (generator, warehouse,
   semantic layer, ontology), which need no LLM at all, and settle provider routing before
   the harness work begins.
X. Other (please specify)

[Answer]: B

## Q4. Where does the code live?

The reference documents name a build target of `meaninggate/` and a
clone URL of `github.com/cc/ProtoGensis` with a `meaninggate/` subdirectory. This
workflow is running in `~/aidlc-trial`, which is a git repository on
branch `master` with the spike already at its root. The intent statement left this open.

A. Build in this workspace, in a `meaninggate/` subdirectory at the repository root; the
   paths in the reference documents describe a different machine and do not bind this build.
B. Build in this workspace at the repository root itself (no `meaninggate/` subdirectory),
   since the repository is already dedicated to this work.
C. Build in this workspace under `meaninggate/`, and treat pushing to the named external
   repository as a separate later step outside this workflow.
D. Not yet decided — record as a dependency.
X. Other (please specify)

[Answer]: A

## Q5. Compliance and data-handling constraints

The demo models healthcare payor claims — members, coverage spans, claim lines, 835
remittance advice, X12 278 authorization requests, and medical policy documents. The
reference documents state the data is entirely synthetic and fictional, with no real
protected health information. Which constraints apply (select all that apply)?

A. Synthetic data only, enforced as a hard constraint: no real protected health information
   or personally identifiable information may enter the repository at any point, and the
   generator is the only source of data.
B. HIPAA does not apply, because no real protected health information is present — but the
   demo should still avoid teaching patterns that would be unsafe with real data.
C. The synthetic data must avoid resembling any real payor, health system, provider, or
   member closely enough to be mistaken for real data, including in names and identifiers.
D. No compliance constraints apply at all; it is a demo.
X. Other (please specify)

[Answer]: A (options A-D presented; only A selected)

## Q6. Budget, timeline, and effort constraints

The reference documents record a decision not to cap the number of ungoverned LLM runs,
because cost was not a concern at that time, and recommend at least 20 runs to show an
honest variance distribution. What constraints apply now?

A. No hard cost or time budget; the honest-variance requirement wins, so run enough
   ungoverned iterations to show a real distribution (20 or more), with caching allowed
   purely for reproducibility.
B. Cost is now a concern: cap the ungoverned run count at a specific number and document
   the cap as a limitation of the demo.
C. No cost constraint, but a timeline constraint exists that should shape how much is built
   in one pass.
D. Not yet defined.
X. Other (please specify)

[Answer]: A

## Q7. Organizational blockers and integration surface

A. None: this is a self-contained repository with no integration into any existing system,
   no change freeze, and no competing approvals needed. The only external dependency is
   whatever LLM provider the harnesses use.
B. There are approvals or reviews required before this can be published or shared
   externally.
C. There are competing priorities that constrain when this work can proceed.
D. Not yet defined.
X. Other (please specify)

[Answer]: A

## Q8. The "earned divergence" bar — how should it be verified?

The reference documents set a non-negotiable condition: if the ungoverned path can only be
made to fail through a rigged schema rather than a realistically ambiguous one, the demo
should not ship. This is a real risk, because it can only be judged after the ungoverned
harness runs against the real schema. How should it be handled?

A. Treat it as a build-time gate with an explicit abort: if the ungoverned agent answers
   correctly and stably against a schema built on real payor naming conventions, stop and
   report that rather than making the schema worse.
B. Treat it as a risk to monitor and report on, without a hard stop — document whatever the
   ungoverned distribution turns out to be, even if it is narrower than expected.
C. Reduce the risk up front by grounding the schema's column naming in documented real payor
   conventions before the harness is built, so the ambiguity is defensible by construction.
D. Both A and C: ground the naming up front, and keep the abort condition if divergence
   still fails to appear.
X. Other (please specify)

[Answer]: B

## Q9. Follow-up to Q8 — what happens if the ungoverned agent turns out to be right?

Q8 chose to monitor the divergence risk and report whatever distribution emerges, without a
hard stop. That leaves one case unresolved. The approved intent statement's fifth success
criterion states that the ungoverned agent's *wrong* answer emerges from a realistically
ambiguous schema. If the ungoverned agent instead answers correctly and stably, that
criterion is not met — and Q8 says not to abort. So what should happen?

A. Report the negative result honestly as a finding of the demo: the governed path still
   verifies itself against known ground truth, and the write-up states plainly that the
   ungoverned path did not diverge on this schema. Success criterion 5 is then recorded as
   not met rather than the schema being adjusted to force it.
B. Treat it as a signal that the schema is not yet realistic enough in the ways real payor
   schemas are ambiguous, and iterate on the schema's realism (never on rigging it) before
   concluding anything.
C. Both: iterate once on schema realism, and if divergence still does not appear, report the
   negative result honestly rather than continuing to adjust.
X. Other (please specify)

[Answer]: C

## Q10. Tolerance for reproducing the six rates through the semantic layer

The approved success criterion for the six-rate reproduction says the numbers must match the
spike "within a documented tolerance", but no tolerance value has been set. Relevant
evidence: running the spike in this workspace reproduces its published figures exactly —
25.7%, 22.8%, 20.3%, 15.8%, 12.8%, 7.6% — because it is seeded. The semantic layer will
compute these over a differently-generated world, so exactness is not guaranteed the same
way. What tolerance should apply?

A. Exact match on the same generated data: the semantic layer's `query_metric` results must
   equal the six-rate reference implementation's results to the last digit when both run
   over the identical seeded world. Any deviation is a defect in the compiler.
B. Plus or minus 0.5 percentage points per rate, allowing for rounding and minor grain
   differences between the reference script and the compiled metric.
C. Plus or minus 2 percentage points per rate, with the ordering and the overall spread ratio
   (roughly 3x) being what actually has to hold.
D. Not the individual rates but the shape: the six definitions must remain distinctly ordered
   and the spread must stay at or above 3x; individual values are free to move.
X. Other (please specify)

[Answer]: C

## Consolidated Summary Confirmation

Summary of confirmed answers:

- Python: target 3.11+ in a dedicated virtual environment; the system 3.9.25 interpreter is
  not the build target. [Q1]
- Dependencies: project-local virtual environment with exact pinned versions in
  `requirements.txt`. [Q2]
- LLM access: AWS Bedrock via `boto3`, using this machine's default credential chain. [Q3]
- Location: build in this workspace under a `meaninggate/` subdirectory; the reference
  documents' build-target path and external clone URL describe a different machine and do not
  bind this build. [Q4]
- Compliance: synthetic data only as a hard constraint — no real protected health information
  or personally identifiable information enters the repository, and the generator is the only
  source of data. [Q5]
- Budget: no cost or time cap; 20 or more ungoverned runs to show honest variance, with
  caching allowed for reproducibility only. [Q6]
- Blockers: none — self-contained repository, no integration surface, and the LLM provider is
  the only external dependency. [Q7]
- Divergence risk: monitor and report rather than hard-stop. If the ungoverned agent answers
  correctly and stably, iterate once on schema realism, then report the negative result
  honestly rather than continuing to adjust. [Q8, Q9]
- Six-rate tolerance: plus or minus 2 percentage points per rate, with the ordering of the six
  definitions and the roughly 3x overall spread being what must hold. [Q10]

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
