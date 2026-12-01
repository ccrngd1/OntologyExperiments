# MeaningGate

**One business question. Two agents. The same model, the same data. Different answers.**

MeaningGate is a provisional working name.

An ungoverned agent and a governed agent are pointed at an identical synthetic payor-claims warehouse and
asked the same question, with identical model and identical temperature. They disagree, and the disagreement
is attributable to semantics rather than to the model, because the model is held constant.

The point is not that one agent is smarter. It is that **a denial rate is not a number, it is a definition**,
and six defensible definitions over one dataset produce rates spanning more than 3x. An agent with no semantic
layer picks one by accident. An agent with a governed one picks deliberately, and can say which.

## Prerequisites

| | |
|---|---|
| Python | **3.11 or newer.** The package will not install below it. |
| Model access | **AWS Bedrock**, for the full run and the refusal evaluation only. The one permission a run needs is `bedrock:InvokeModel` on the configured model, in the region `MEANINGGATE_MODEL_REGION` names. Credentials resolve through the standard AWS credential chain; no key is ever stored in this repository. |
| Configuration | `MEANINGGATE_MODEL_IDENTIFIER` (required: the Bedrock model identifier), `MEANINGGATE_MODEL_REGION` (default `us-east-1`) and `MEANINGGATE_MODEL_TEMPERATURE` (a decimal such as `0.7`, which is the default, or the literal `unset`). |
| Platform | The dependency lock is regenerated and verified on **Linux with CPython 3.11 and 3.12**. It has not been exercised on another platform. |

**Some models reject a temperature.** Set `MEANINGGATE_MODEL_TEMPERATURE=unset` for one of those, and the run
sends no temperature at all. Observed on 2026-10-01: `global.anthropic.claude-opus-5-5` and
`global.anthropic.claude-sonnet-5` both answer `ValidationException` for a request carrying a temperature,
while `global.anthropic.claude-sonnet-4-6` and `global.anthropic.claude-haiku-4-5-20251001-v1:0` accept one.
There is no automatic fallback: a run's temperature never depends on a provider's reply, and `unset` is what
the run header and every record line then carry on both harnesses, so the two sides stay identical.

**The model-free run and the six-rate command need none of the model prerequisites**: no model identifier, no
AWS credentials, no network and no spend.

## Install

From a clean clone, with any Python 3.11 or newer as `python3`:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

There is no other setup step. Every dependency is pinned exactly, transitive ones included, so two clones
install the same thing.

## Run it

Run these in this order. The first two need no model access.

```
.venv/bin/python -m meaninggate --model-free
.venv/bin/python -m meaninggate.six_definitions
.venv/bin/python -m meaninggate
.venv/bin/python -m meaninggate --score-refusal-evaluation --seed 7 --claim-count 20000
```

1. **The model-free run** runs every stage that needs no model: it generates the world, builds the warehouse,
   validates the ontology, computes the governed claim path and verifies it against ground truth. Checks that
   need a model are reported as skipped, and the two-agent contrast is not produced.
2. **The six-rate command** prints only the six denial-rate definitions over the same world, and a
   one-sentence result. It is the over-the-shoulder view.
3. **The full run** makes 23 model calls: 3 governed and 20 ungoverned. It needs the model prerequisites.
4. **The refusal evaluation** is opt-in. It makes 49 model calls, one per evaluation question, and needs the
   model prerequisites.

`--help` on either command lists every option.

## What it costs to run

Measured on a 16-vCPU AMD EPYC 9R14 Linux host, CPython 3.12.13.

| Command | Model calls | Credentials needed | Measured time |
|---|---|---|---|
| The model-free run | **0** | **No** | about 3 minutes |
| The six-rate command | **0** | **No** | about 10 s |
| The full run | **23** | Yes | see below |
| The refusal evaluation (opt-in) | **49** | Yes | not measured |

The full run's header estimates 6 to 19 minutes: the measured model-free parts plus an allowance of 10 to 40 s
for each of its 23 model calls. That allowance is unmeasured, because no live run has been timed.

No per-token price is quoted. It varies by model and region, and the exact call count is more useful.

**The long silences.** Some stages print one line and then nothing for a while. None of them is a hang:

- the warehouse load, about 5 s, prints `[2/6] Building warehouse` and then `done`;
- the ontology gate, about 2 minutes, prints `[3/6] Validating ontology` and then `done`, and is the longest
  silence in the model-free run;
- the six-rate command prints nothing at all until it finishes, about 10 s;
- one model iteration makes at most 8 model turns, each call gets at most 3 attempts in all, and each
  attempt can wait on a 60 s connect timeout and a 60 s read timeout before it fails. A retry is printed when
  it happens.

## Tests

```
.venv/bin/python -m pytest
.venv/bin/python -m pytest -m live_model
.venv/bin/python -B tests/order_independence.py
```

- **The default command** needs no model access, no credentials and no spend. It took about 16 minutes.
- **The live command**, `-m live_model`, makes real model calls. It needs the three `MEANINGGATE_MODEL_*`
  settings, AWS credentials, access to the model in Bedrock, and it spends money. It is never part of the
  default run.
- **The order-independence command** runs the default selection once under each recorded shuffle seed,
  1729 and 90210, and names any seed under which it failed. It took about 31 minutes for both passes.

Linting and types: `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` and `.venv/bin/mypy`.

## Exit statuses

| Status | Meaning |
|---|---|
| `0` | All good |
| `1` | The demo is broken or could not run, or the run could not complete |
| `2` | The thesis was not demonstrated |

`1 outranks 2`: when more than one applies, a broken run exits `1`, because broken outranks not demonstrated.
No run produces a status outside that set, and the last line printed always names the outcome in words.

**Status `2` is a real possible outcome, not a defensive hedge.** If the ungoverned agent happens to answer
consistently, the demonstration has failed to show its contrast and says so.

A failed model call names its class, the model and the region, and gives only the advice that fits that class.
No text from the provider is ever repeated. The classes a run can exit on:

| Class | What the message says |
|---|---|
| `access_denied` | Check that your AWS credentials are current, then that model access is enabled for that model in that region. |
| `model_not_enabled` | Configure model access for that model in that region. |
| `request_rejected` | The provider rejected the request for that model and region. Check the model's parameters; a model that does not accept a temperature needs `MEANINGGATE_MODEL_TEMPERATURE=unset`. |
| `throttled`, `timeout` | The provider would not serve the request, or did not respond in time, after every retry. |
| `other` | The cause is one this demo does not classify, so it has no specific remedy to offer. |

`request_rejected` is the one to read carefully: access was granted and the request itself was refused, so
configuring model access will not help.

## Output

The output assumes a terminal 80 columns wide. It is built to 76 columns; on a narrower terminal it wraps
however the terminal wraps, and nothing is truncated.

The model-free run, the full run and the refusal evaluation write their evidence under `meaninggate-output/` in
the directory they were started from. The six-rate command writes nothing.

- `meaninggate-output/runs/run-<UTC time>-s<seed>/ground-truth-manifest.json`, the generator's own record of
  what it created, which the governed answer is verified against;
- `meaninggate-output/runs/run-<UTC time>-s<seed>/run-record.jsonl`, every model iteration of a full run,
  including errors and retries;
- `meaninggate-output/refusal-evaluation-run-record.jsonl` and
  `meaninggate-output/refusal-evaluation-results.json`, written by the refusal evaluation.

These files are deliberately not ignored by git: they are the evidence a run produced, and they are yours to
keep, commit or delete. Nothing is ever overwritten; a run that would replace a file refuses to start. The
warehouse itself is a scratch DuckDB file under `meaninggate-warehouse/`, which is ignored and removed at the
end of every run.

## Known limits

The demonstration states these limits in its own output, with the same sentences:

- The checks prove every figure is cited and a cited root cause exists. They cannot prove that the root-cause
  sentence is the only causal statement in the prose.
- A refusal is recognised by its opening CANNOT ANSWER: token. What follows the token is not checked, so a
  causal claim made after it still scores as a refusal.
- Note: each entry's policy field is the governed metric's policy citation, which can differ from a policy
  cited alongside it in the same sentence.
- The ungoverned result is a measurement, not a verdict, and it may honestly show no contrast. This is a
  finding, not a defect. The expectation was recorded before any run and is not adjusted to fit an
  observation.

## What is synthetic, and what is not

**Every row of data is generated** by a seeded generator in this repository. There is no real protected health
information or personally identifiable information here, and there never will be; the generator is the only
permitted source of data.

The **schema** is realistic: real code systems, real header-versus-line grain ambiguity, column names modelled
on payor naming conventions. The **values** are plainly invented: member identifiers carry a synthetic prefix,
National Provider Identifiers deliberately fail check-digit validation, and organisation names come from a
curated fictional list.

Those deliberately unhelpful column names are a requirement, not debt. An agent handed a clear schema has
nothing to be confused by, so the confusion has to be honest: modelled on naming that really occurs, never
rigged. **Do not "improve" them.**

The reference implementation's output is pinned by digest at
`meaninggate/verification/reference_six_denial_rates.py`, so a change that would shift its six published rates
fails the suite.

## Licence

Apache-2.0. See `LICENSE`.
