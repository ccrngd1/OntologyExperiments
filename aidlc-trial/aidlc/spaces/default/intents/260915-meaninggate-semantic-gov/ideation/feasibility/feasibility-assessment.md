# Feasibility Assessment — MeaningGate (provisional working name)

## Inputs

This assessment builds on the approved intent statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`),
which confirmed the problem framing, the audience, five measurable success criteria, and a
seven-item product boundary, and left five assumptions open. Three of those assumptions —
model provider routing, the repository home, and the identity of the prior spike — are
resolved here. Market research was not run for this initiative, so no competitive analysis,
market trends, or build-versus-buy artifact informs this assessment.

## Verdict

**Feasible, with two environment gaps to close before the build starts and one risk that
cannot be retired in advance.**

The load-bearing claim is not merely plausible — it is already demonstrated in this
workspace. Everything else is ordinary engineering against libraries that exist, with one
genuinely open question about whether the ungoverned agent will fail as expected.

## Evidence: the thesis is already proven here

The initiative's central claim is that semantics, not the model, drive the answer. That claim
was proven before this workflow began and it was re-verified during this assessment rather
than taken on trust.

The prior spike is present in this workspace at the project root as `six-denial-rates.py`
(127 lines, seeded with 42). Running it produces:

| Definition | Rate | Denominator |
|---|---|---|
| Naive header with rejections unioned | 25.7% | 4,000 |
| Header grain, plus duplicates and reversals | 22.8% | 3,696 |
| Line grain, patient-responsibility plus duplicates and reversals counted | 20.3% | 5,600 |
| Line grain, excluding reversals and duplicates, keeping patient-responsibility | 15.8% | 5,296 |
| Governed first-pass line denial rate v4.2 | 12.8% | 4,745 |
| Auth-defect-only slice, CARC 197 family | 7.6% | 4,745 |

A 3.4x spread across six defensible definitions over identical rows, with no model involved.
These match the figures the reference documents publish, exactly. Two consequences follow.
First, the riskiest part of the initiative — whether the semantic divergence is real — needs
no de-risking; it is done. Second, the observed exactness is why a tolerance could be set
with confidence at plus or minus 2 percentage points per rate rather than guessed. [Q10]

This also means the demo has a working fallback: even in the worst case where the LLM
harnesses disappoint, the LLM-free thesis proof stands on its own.

## Technical viability by layer

The initiative is structured as four data layers with two agent harnesses over them. Each is
assessed for whether it can be built as intended.

### Layer 1 — the seeded generator and its ground-truth manifest

Viable with no external dependency. Deterministic synthetic data generation from a fixed seed
is standard Python, and the existing spike already demonstrates the pattern working in this
environment. The novel part is not the generation but the manifest: the generator must record
what it knows to be true — the correct rate, the dollar figure, the root cause, the
accountable party — so the demo can check itself later. That is bookkeeping, not research.

The hard constraint here is that synthetic data is the only permitted source of data; no real
protected health information or personally identifiable information may enter the repository
at any point. [Q5]

### Layer 2 — the warehouse

Viable, dependent on installing `duckdb`. DuckDB is a mature, widely used in-process
analytical database with no server to run, which suits a clone-and-run demo. The wide,
deliberately unhelpful table it holds is a flattening exercise over Layer 1's output.

### Layer 3 — the ontology, the validation gate, and graph traversal

Viable, dependent on installing `rdflib` and `pyshacl`, with `networkx` optional. This is the
layer carrying the most technical uncertainty, for two reasons.

The first is the validation gate. The confirmed success criterion requires the gate to fail
the test suite on seeded semantic violations and pass on clean data. This is achievable —
that is what the tool is for — but it means writing constraint shapes precise enough to catch
exactly the three seeded violations without producing false failures on legitimate data. That
is careful work rather than uncertain work.

The second is inference from absence. Concluding something from the *lack* of an
authorization request is the demo's most distinctive move, and it is the part most likely to
need iteration to express cleanly in graph terms.

### Layer 4 — the semantic layer and its compiler

Viable with no dependency beyond Layer 2's. Turning a structured metric request into
deterministic SQL over a known schema is well-trodden ground; the metric definitions
themselves already exist in prose in the reference documents, and the reference
implementation for all six is in the spike. The compiler's correctness is directly checkable
against that reference within the confirmed tolerance.

### The two harnesses

Viable, dependent on installing `boto3` and on AWS Bedrock access. Both harnesses must use
the same model at the same temperature — that shared configuration is what makes the
divergence attributable to semantics rather than to the model, so it is a correctness
requirement, not a convenience.

The governed harness is the more predictable of the two: typed tools with enumerated values
constrain the model's options, which is the point. The ungoverned harness is where the
initiative's one irreducible uncertainty lives, addressed below.

## Risk analysis

### The one risk that cannot be retired in advance

Whether the ungoverned agent actually fails is unknowable until it runs. A capable model,
given a realistically ambiguous schema, may reason its way to the correct answer — and the
confirmed approach forbids making the schema worse to prevent that. This risk is
distinctive in that the mitigation is constrained: the obvious fix is the one thing that is
not allowed.

The confirmed handling is to monitor and report rather than hard-stop, and if the ungoverned
agent answers correctly and stably, to iterate once on the schema's realism and then report
the negative result honestly rather than continuing to adjust. [Q8, Q9]

Two observations make this an acceptable risk to carry. First, the spike's own numbers
suggest the ambiguity is real: the naive reading of the same data produces 25.7% against a
governed 12.8%, and the naive reading is the reasonable one for someone with no definitions
available. Second, the initiative retains its value even if this risk materialises, because
the LLM-free thesis proof and the self-verifying governed path stand independently.

### Environment gaps

Two gaps exist and both are closable before the build starts. Neither is a blocker; both are
tasks.

The interpreter available here is Python 3.9.25, against a design that calls for 3.11 or
newer. The confirmed approach is a dedicated virtual environment on 3.11+, with 3.9 remaining
the system interpreter only. [Q1] Notably the spike runs correctly on 3.9, so this is a
forward-looking constraint driven by the ontology libraries rather than an existing failure.

Four required libraries — `duckdb`, `rdflib`, `pyshacl`, and `networkx` — are absent, as are
`boto3` and `litellm`. `pytest` and `PyYAML` are present. The confirmed approach is exact
version pinning in `requirements.txt` inside that virtual environment, which also serves the
clone-and-run criterion. [Q2]

### Verification burden

The success criteria are unusually demanding in a specific way: four of the five require the
artifact to check *itself* rather than be checked by a reader. Byte-identical reruns, a
validation gate that fails on purpose, a zero diff against generated truth, and identical
governed answers across runs are all assertions the test suite must make. This raises the
build's verification burden above a typical demo of comparable size, and it is deliberate —
it is what distinguishes this from an artifact that merely asserts its thesis.

### Effort and cost

No cost or time cap applies. The confirmed approach runs 20 or more ungoverned iterations to
show an honest variance distribution, with caching permitted for reproducibility only. [Q6]
Bedrock inference for that volume of runs on a single question is a modest cost.

## Organizational feasibility

No organizational blockers exist. There is no integration with any existing system, no change
freeze, and no competing approval to obtain. The LLM provider is the only external
dependency. [Q7] Decision authority rests with the person running this workflow, which
removes the coordination risk that would otherwise attend an artifact with several named
stakeholders.

## What would change this verdict

Stated plainly so the assessment can be revisited rather than trusted indefinitely:

- If Python 3.11+ turned out to be unavailable on the target machine and the ontology
  libraries proved incompatible with 3.9, Layer 3 would need rework or substitution.
- If Bedrock access were unavailable, the two harnesses could not run, though Layers 1 through
  4 and the thesis proof would remain buildable.
- If the ungoverned agent proved correct and stable even after one iteration on schema
  realism, one of the five success criteria would go unmet and the demo's contrast would be
  weaker than intended — reported as such rather than engineered around.

## Assumptions & Open Questions

- The precise real-payor column-naming conventions the warehouse should imitate are not
  documented in this workspace; grounding them will require external reference material or
  domain judgement at build time. [assumption]
- Bedrock model availability and access in this account were not verified during this
  assessment — only that `boto3` is absent. Whether the intended model is enabled remains
  unconfirmed. [assumption]
- The licence choice (Apache-2.0, with MIT named as an acceptable alternative) carried forward
  from the intent statement as unresolved; it is not a feasibility blocker. [assumption]
- Whether the working name `MeaningGate` stays provisional for a customer-facing proof of
  concept carried forward from the intent statement as unresolved. [assumption]
- The spike at the project root reproduces the reference documents' published figures exactly,
  which is strong evidence it is the same artifact they describe, but that identity was
  inferred from matching output rather than confirmed by provenance. [assumption]
