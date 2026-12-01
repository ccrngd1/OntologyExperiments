# Business Overview

> Code knowledge base for the repository at `~/aidlc-trial`
> (store name `aidlc-trial`). Synthesized from a full reverse-engineering scan
> at commit `ace5e59`. Reflects **what exists in the repository today**, not
> what has been decided for the future.

## Headline

The repository contains **one application source file** — `six-denial-rates.py`,
127 lines, standard library only. That file is the entire product surface today.
The MeaningGate system the project intends to build is **unwritten**.

Everything else in the repository is either the installed AI-DLC development
framework (`.claude/`) or this workflow's own records (`aidlc/`). Neither is
product code. See `code-structure.md` for the content classification that
governs every other artifact in this knowledge base.

## Business Domain

**Domain**: US healthcare payor claim adjudication — specifically, the
measurement of **claim denial rates** from post-adjudication remittance data
(X12 835 / 277CA vocabulary).

The domain problem is not computational, it is **semantic**. A denial rate is
not a single fact that can be read out of a warehouse; it is the product of a
chain of definitional choices:

| Definitional choice | Business consequence |
|---|---|
| **Grain** — claim header vs service line | A three-line claim counts once or three times |
| **Population** — are front-end rejections included? | 277CA rejections are never adjudicated and have no 835 line, so unioning them in inflates the numerator against a denominator they do not belong to |
| **Eligibility** — are duplicates and payment reversals in the denominator? | Administrative artifacts masquerade as clinical or contractual denials |
| **Denial semantics** — which CARC codes actually mean "denied"? | CARC 45 is an expected fee-schedule reduction, not a denial; CARC 18 is a duplicate; CARC 197 is a genuine authorization denial |
| **Responsibility group** — is patient responsibility a denial? | `PR` lines are patient liability, not payor refusal |

Each of those choices is individually defensible. Together they mean that the
same rows support several materially different, individually correct answers to
the question "what is our denial rate?"

## Purpose of the Code That Exists

`six-denial-rates.py` is a **de-risking spike**, not a product component. Its
stated purpose, in its own module docstring, is to prove the initiative's
load-bearing claim **without any LLM involvement**:

> "Prove the crux of the Meaning-Before-Models demo WITHOUT any LLM: one
> synthetic quarter of payor claim lines -> six defensible denial-rate
> definitions -> six very different numbers. If this diverges, the demo thesis
> (semantics, not the model, drive the answer) is real and buildable."

The thesis it tests: **the definition, not the model, determines the answer.**
If six honest definitions over byte-identical rows produce a wide spread, then
an unconstrained agent answering a denial-rate question is not merely
occasionally wrong — it is *undetectably* wrong, because every number it can
produce is defensible in isolation.

## Key Functionality

The one file delivers exactly three capabilities, all of them in-process and
all of them synthetic:

1. **Deterministic synthetic-quarter generation** — `gen()` builds one quarter
   of adjudicated payor claim lines from a fixed seed (`random.seed(42)`),
   with weighted per-claim line counts, an 8% front-end rejection rate, a
   per-line outcome ladder covering real denials, fee-schedule reductions,
   patient responsibility, duplicates, reversals and clean payments, and a
   header-level denial flag rolled up from the line outcomes.
2. **Six parallel denial-rate computations** — `six_definitions()` applies six
   different eligibility filters and numerator rules to the *same* generated
   rows, returning a label, rate and denominator for each.
3. **A human-readable stdout report** — a fixed-width table plus a `SPREAD:`
   line quantifying the gap between the lowest and highest rate.

Determinism is deliberate and load-bearing: the file's own comment on the seed
reads `# deterministic: same numbers every run == the whole point`. Reproducible
figures are what make the spike citable as evidence.

## The Business Result, Verified

The spike was **executed during this scan** on the only available interpreter
(Python 3.9.25, standard library only), not read for its figures. It produced
5,904 line rows across 4,000 claims:

| # | Definition | Rate | Denominator |
|---|---|---|---|
| 1 | Naive header + rejections unioned — the ungoverned default | 25.7% | 4,000 |
| 2 | Header grain, duplicates and reversals still counted | 22.8% | 3,696 |
| 3 | Line grain, patient responsibility + duplicates + reversals all counted | 20.3% | 5,600 |
| 4 | Line grain, reversals and duplicates excluded, patient responsibility kept | 15.8% | 5,296 |
| 5 | **Governed** `first_pass_line_denial_rate` v4.2 | 12.8% | 4,745 |
| 6 | Auth-defect-only root-cause slice, CARC 197 family | 7.6% | 4,745 |

**Spread: 7.6% → 25.7%, a 3.4x range on identical data.**

The business reading: the naive ungoverned definition (1) reports **twice** the
governed definition (5). A payor acting on 25.7% would conclude it has a
systemic adjudication failure; a payor acting on 12.8% would conclude it has a
normal first-pass denial rate with a concentrated authorization defect worth
7.6% of eligible lines. Same quarter, same rows, opposite decisions.

These figures match the previously published figures for this spike to the
decimal. **No divergence between the code and the claims made about it.** The
thesis is demonstrably executable in this repository today with zero
third-party dependencies.

## What the Business Does Not Have Yet

Stated plainly, because downstream stages plan against this file:

- **No semantic layer, no ontology, no validation gate.** The governed
  definition exists as a hand-written Python comprehension with a version
  number in a string literal (`"5. GOVERNED first_pass_line_denial_rate v4.2"`),
  not as a declared, machine-checkable contract.
- **No warehouse.** Data is generated in memory each run; nothing is persisted.
- **No agent, governed or ungoverned.** The spike deliberately excludes LLMs.
  The comparison it demonstrates is between *definitions*, not between agents.
- **No user interface, no API, no service.** The only output is stdout, read by
  a human. See `api-documentation.md`.

The spike therefore proves the *problem* is real. It does not implement any
part of the *solution*.

## Business Value of This Knowledge Base

For the stages that follow, the operative facts are:

1. The problem statement is **evidence-backed and reproducible**, not
   aspirational — the numbers can be regenerated on demand in under a second.
2. Construction begins from a **blank slate with one working reference script
   beside it**. There is no legacy system to preserve, no existing contract to
   honour, and no test baseline to protect.
3. The domain vocabulary in the spike (`clp02`, `carc`, `group`, `header_denied`,
   `is_rejection`) is **domain-faithful and worth carrying forward**; it maps to
   real X12 semantics rather than genericized column names.
4. The governed definition encoded in `six_definitions()` case 5 is the closest
   thing to a specification the project currently has, and it is expressed as
   code and comments rather than as a governable artifact.

## Sources

- `six-denial-rates.py` — read in full and executed during this scan
  (`python3 six-denial-rates.py`); all figures, domain vocabulary, and purpose
  statements above come from that file and that run
- Developer code scan handoff for this stage — content classification, census,
  and comparison of observed output against previously published figures
- `aidlc-state.md` — recorded project intent and scope
