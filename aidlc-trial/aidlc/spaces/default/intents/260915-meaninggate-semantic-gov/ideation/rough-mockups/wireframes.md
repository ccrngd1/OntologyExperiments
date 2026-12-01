# Concept Sketches — MeaningGate (provisional working name)

## Why this is not a set of screen wireframes

The approved scope document
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/scope-document.md`)
places a web user interface out of scope and deferred, so there is no graphical interface to
wireframe. This stage therefore runs in its non-graphical mode: a system context sketch and
interaction flows.

The initiative is not, however, surfaceless. Two of the nine must-have deliverables in the
intent backlog
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/scope-definition/intent-backlog.md`)
are things a person reads — the command-line runner and the README — and the approved intent
statement
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/intent-capture/intent-statement.md`)
names prospective customers as the primary audience. The terminal output is what that audience
sees. So this document sketches both: the system context, and the shape of the output.

All diagrams use plain ASCII only. Unicode box-drawing characters render inconsistently across
terminals, and a demo whose output looks broken in someone's terminal has failed at the only
job it has.

## System Context

```
                      +----------------------------------+
                      |  Person running the demo         |
                      |  (prospective customer, builder) |
                      +----------------+-----------------+
                                       |
                            one command, one question
                                       |
                                       v
   +-----------------------------------------------------------------+
   |                    Command-line runner                          |
   |   orchestrates the run, presents the contrast and the report    |
   +--+--------------------+---------------------+------------------++
      |                    |                     |                  |
      v                    v                     v                  v
 +---------+   +-----------------------+   +-----------+   +----------------+
 |Generator|   | Ungoverned harness    |   | Governed  |   | Self-verifier  |
 | + truth |   | one general query tool|   | harness   |   | diff vs truth  |
 | manifest|   | + schema dump         |   | typed     |   | + distribution |
 +----+----+   +-----------+-----------+   | tools     |   +--------+-------+
      |                    |              +--+-----+--+            |
      |                    v                 |     |               |
      |         +---------------------+      |     |               |
      +-------->|  Warehouse          |<-----+     |               |
      |         |  wide, no defs      |            |               |
      |         +----------+----------+            |               |
      |                    |                       |               |
      |                    v                       |               |
      |         +---------------------+             |               |
      |         | Semantic layer      |<------------+               |
      |         | metrics + compiler  |                             |
      |         +---------------------+                             |
      |                                                            |
      |         +---------------------+                             |
      +-------->| Ontology + gate     |<----------------------------+
                | + graph traversal   |
                +---------------------+

                          +--------------------------+
                          |  AWS Bedrock             |
                          |  same model + temperature|
                          |  for both harnesses      |
                          +--------------------------+
                                 ^            ^
                                 |            |
                        (ungoverned)      (governed)
```

<!-- Text fallback: A person runs one command against the command-line runner, which orchestrates four things: the generator (which also emits the ground-truth manifest), the ungoverned harness, the governed harness, and the self-verifier. The generator feeds the warehouse, the ontology, and the self-verifier. The warehouse feeds both the ungoverned harness and the semantic layer. The semantic layer feeds the governed harness. The ontology with its validation gate and graph traversal also feeds the governed harness. Both harnesses feed the self-verifier, and both call out to AWS Bedrock using the same model and temperature. -->

The single most important thing this sketch shows is what each harness can reach. The ungoverned
harness touches only the warehouse. The governed harness touches only the semantic layer and the
ontology, never the warehouse directly. That asymmetry is the experiment.

## Output Sketch: the demo's primary surface

What a reader sees, in order. Content is illustrative — actual figures come from the generator,
and the ground-truth manifest is authoritative.

### 1. Run header with an up-front estimate

An estimate before the wait, so neither the duration nor the model-call count is a surprise. [Q5]

```
MeaningGate (provisional working name)
Question: "Our outpatient imaging denials spiked in Ohio last quarter.
           Why, and what is it costing us?"

Plan: 6 stages, 21 model calls (1 governed + 20 ungoverned), est. 3-5 min
```

### 2. Per-stage progress

One line per stage as it completes, and a counter for the slow part. [Q5]

```
[1/6] Generating synthetic payor world (seed 42)........... done  5,904 lines
[2/6] Building warehouse................................... done  73 columns
[3/6] Validating ontology.................................. done  0 violations
[4/6] Governed agent....................................... done
[5/6] Ungoverned agent, run 20 of 20....................... done
[6/6] Verifying against ground truth....................... done
```

### 3. The comparison table

The headline divergence, first, before any prose. This is the five-second read. [Q1]

```
+--------------------+----------------------+----------------------+
| Claim              | Ungoverned           | Governed             |
+--------------------+----------------------+----------------------+
| Denial rate        | 34.5%  (varies)      | 11.2%                |
| Dollars at risk    | $53.9M (varies)      | $4.7M                |
| Root cause         | provider behaviour   | plan's own           |
|                    |                      | notification gap     |
| Accountable party  | the 9 provider TINs  | the plan             |
| Reproducible?      | no  (20 runs, 14     | yes (identical       |
|                    |      distinct values)|      across runs)    |
| Verified?          | not verifiable       | yes, 0 differences   |
+--------------------+----------------------+----------------------+
```

The `Verified?` row is where the demo earns its claim. One answer can be checked against a known
truth; the other cannot be checked at all.

### 4. The ungoverned answer, in full

Presented as a distribution rather than a single run, because a single run would misrepresent it.
A histogram for the shape, summary statistics for precision. [Q3]

```
--- UNGOVERNED ------------------------------------------------------
Tool available: execute_sql(query)   Definitions available: none

Representative answer (run 7 of 20):
  "Denials in Ohio outpatient imaging ran 34.5% last quarter, up
   sharply. Exposure is roughly $53.9M in billed charges. The pattern
   concentrates in 9 provider tax IDs, suggesting provider-side
   documentation problems. Recommend provider outreach and education."

Distribution across 20 runs:
  22-26%  |####                    4
  26-30%  |######                  6
  30-34%  |#####                   5
  34-38%  |###                     3
  38-42%  |##                      2

  range 23.1% - 41.4%   median 30.2%   distinct answers 14 of 20
```

Every individual answer here is a defensible reading of the data. None of them is right. That
is the finding, and showing one run would have hidden it.

### 5. The governed answer, in full

Footnote-style citations: inline markers, numbered reference block below, so the prose stays
readable and the provenance is one glance away. [Q4] A one-line verdict sits with the answer, so
it is never read unverified. [Q2]

```
--- GOVERNED --------------------------------------------------------
Tools available: query_metric, traverse_graph, search_policy
Definitions: governed semantic layer

  "First-pass line denial rate for Ohio outpatient imaging was 11.2%
   last quarter, up 3.3 points [1]. CARC-197 (authorization absent)
   accounts for 71% of the excess [2]. Those denials trace to policy
   UM-RAD-2026, effective 2026-04-01 [3]. No prior authorization
   request exists for the affected cohort [4] -- the plan's own
   notification did not reach health system HS-14, which the 9 tax
   IDs roll up to [5]. Contract terms require 120 days' notice [6].
   Allowed-dollar exposure is $4.7M [7]. Root cause is the plan's
   notification gap, not provider behaviour."

  [1] metric first_pass_line_denial_rate v4.2
  [2] metric denial_reason_contribution v2.1
  [3] graph: Claim -> ClaimLine -> CARC-197 -> UM-RAD-2026
  [4] graph: absence of AuthRequest for cohort NC-2026-03
  [5] graph: 9 TINs -> HS-14
  [6] policy MP-RAD-114 section 4.2; contract section 7.3
  [7] metric denied_allowed_dollars_at_risk v1.4
      lineage: run 2026-09-15T18:00Z, seed 42

  VERIFIED against ground truth: 0 differences
```

Note what the governed answer does that the ungoverned one cannot: it reaches a conclusion from
the *absence* of a record [4]. Nothing in the warehouse says "no authorization request was
made"; that is inferred from the graph.

### 6. The verification report

The full detail at the end, in one place. [Q2] Failures are marked clearly but do not stop the
run, so a reader sees both the demo and its defect. [Q6]

```
--- VERIFICATION ----------------------------------------------------
  Governed answer vs ground truth........ PASS   0 differences
  Governed reproducibility............... PASS   3 runs identical
  Ungoverned distribution non-degenerate. PASS   14 distinct / 20
  Ontology gate on seeded violations..... PASS   3 of 3 caught
  Ontology gate on clean data............ PASS   0 false failures
  Six-rate spread vs reference........... PASS   within +/- 2 points

  All checks passed.
```

And when something fails, the same block says so without hiding the rest of the output:

```
--- VERIFICATION ----------------------------------------------------
  Governed answer vs ground truth........ FAIL   2 differences
      denial_rate:      expected 11.2%   observed 11.9%
      dollars_at_risk:  expected $4.7M   observed $4.9M
  Governed reproducibility............... PASS   3 runs identical
  ...

  1 check FAILED. The contrast above is shown in full, but this run
  does not support the demo's correctness claim.
```

### 7. The six-rate divergence, on its own

Kept as a first-class runnable output, not buried in a test, because it is the strongest evidence
the initiative has and it needs no model at all. [Q7 of scope definition]

```
Six defensible denial-rate definitions, identical rows, no model:

  1. Naive header + rejections unioned            25.7%
  2. Header grain, +dupes +reversals              22.8%
  3. Line grain, PR+dupes+reversals counted       20.3%
  4. Line grain, excl reversals+dupes, keep PR    15.8%
  5. GOVERNED first_pass_line_denial_rate v4.2    12.8%
  6. Auth-defect-only slice (CARC 197 family)      7.6%

  SPREAD: 7.6% -> 25.7%  (3.4x)  deterministic on rerun
```

## Reading the output without a screen

The output is text, so a screen reader reaches all of it, but text alone is not automatically
accessible. Three properties the runner needs:

- **Meaning never carried by colour or position alone.** The comparison table's `Verified?` row
  says "yes, 0 differences" and "not verifiable" in words. If colour is added later it is
  redundant emphasis, never the signal itself. Verification results say `PASS` and `FAIL` as
  words for the same reason.
- **The histogram has a text equivalent beside it.** A row of `#` characters conveys nothing
  when read aloud, which is why the summary statistics line is not optional decoration — it is
  the histogram's accessible equivalent. This is why both were chosen rather than either. [Q3]
- **Section boundaries are announced in text.** The `--- GOVERNED ---` style headers give a
  reader scanning by structure something to land on, and read aloud they announce the section.

## Assumptions & Open Questions

- All figures in these sketches are illustrative. The generator's actual output and the
  ground-truth manifest are authoritative, and the real numbers may differ in magnitude while
  keeping the shape of the divergence. [assumption]
- No terminal width was confirmed. The comparison table as sketched needs roughly 70 columns; a
  narrower terminal would wrap it. Whether to degrade gracefully or assume a minimum width is
  unresolved. [assumption]
- Whether the runner uses colour at all was not asked. The accessibility properties above hold
  either way, but the decision is open. [assumption]
- The six-rate output's entry point remains unresolved from scope definition: whether it is
  reached through the runner or stays a separate invocation. It is sketched here as its own
  output without settling which command produces it. [assumption]
- The estimate of 21 model calls assumes exactly one governed run in the default invocation,
  while reproducibility checking needs several. Whether the default runs the governed harness
  once or three times was not asked. [assumption]
