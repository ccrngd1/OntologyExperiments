# Refined Mockups — MeaningGate (provisional working name)

Mid-to-high fidelity renderings of the command-line runner's terminal output. There is no graphical
interface: a web user interface is out of scope and deferred, so the runner's stdout is the whole
user-facing surface. These renderings supersede the output sketches in
`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/rough-mockups/wireframes.md`
and are the artifact Construction builds from.

Companion artifacts in this directory: `interaction-spec.md` (component-level behaviour),
`design-system-mapping.md` (the output vocabulary), `accessibility-checklist.md` (the three stated
properties and how each is checked).

---

## THIS DOCUMENT SUPERSEDES THE CONCEPT SKETCHES' VERIFICATION BLOCK

**Read this before building anything from the concept sketches.**

The concept sketches (`ideation/rough-mockups/wireframes.md`, section 6, "The verification report")
print this line:

```
  Ungoverned distribution non-degenerate. PASS   14 distinct / 20
```

**That line is wrong and must not be built.** It contradicts two things that both postdate it:

- **`FR8.6`** — "The system shall report the ungoverned distribution's shape against a stated
  expectation, comparing expected with observed, **and shall not pass or fail on it.**"
- **`AC3.6.2`** — "Given that line, When I look for a verdict, Then it carries neither `PASS` nor
  `FAIL` nor any other pass/fail token, and a shortfall is not counted among the run's failed
  verification checks."

and the affirmed team practice that the distribution "is a separately labelled thesis expectation,
reported as a finding rather than triaged as a defect".

The sketch predates `FR8.6`, `AC3.6.2` and the affirmed practice. It is also the only upstream
artifact that carries the verification block's layout, so leaving the contradiction unaddressed
would have Construction implement it exactly as drawn. The sketch is an approved upstream artifact
and is **not edited**; this document overrides it.

**Which document is authoritative, line by line:**

| Concept sketch section | Status here | Where to look instead |
|---|---|---|
| 6, verification block, distribution line | **Superseded — do not build** | § 8 of this document, `REPORTED` row |
| 6, verification block, layout and leader dots | **Superseded** | § 8, token-first layout |
| 1–5, 7, output content and order | Refined, not contradicted | § 3–§ 7, § 9 |
| System Context diagram | Unchanged and still current | the sketch itself |
| "Reading the output without a screen" | Carried forward and formalised | `accessibility-checklist.md` |

The replacement line, per confirmed answer `[Q1]`:

```
  REPORTED  Ungoverned distribution (thesis expectation, not a check)
              expected >=5 distinct, >=5pp spread | observed 14
              distinct, 18.3pp
```

`REPORTED` is a distinct token in the same column as the other rows, so the line aligns with them
and scans alongside them while being visibly not a verdict. A shortfall against the expectation
never increments the failed-check count and never produces exit status `1`; it produces exit status
`2` (§ 12), which is a finding rather than a defect.

---

## 1. Layout contract

Every rendering below obeys this grid. It is the same grid on both output paths.

| Property | Value | Source |
|---|---|---|
| Assumed terminal width | **80 columns** | `[Q4]` |
| Hard limit, every line | 80 characters, no exceptions | `AC2.1.4`, `NFR14`, extended |
| Content width | **76 characters** | design decision, § 1.1 |
| Character set | US-ASCII only; every byte's ordinal below 128 | `AC4.1.5`, `NFR14`, `FR9.9` |
| Section rule | `--- NAME ` then hyphens to column 76 | design decision |
| Top-level content indent | 0 | — |
| Content inside a section | 2 spaces | — |
| Detail beneath a check row | 14 spaces | § 8 |
| Streams | everything on stdout, single stream | § 1.2 |

### 1.1 Why 76 and not 80

`[Q4]` fixes the assumption at 80 columns. Output is built to 76 so that the two things readers
actually do to it survive without reflowing: prefixing every line with `> ` in a ticket or an email
(78), and indenting every line by four spaces to make a Markdown code block (80). The comparison
table is 76 characters wide for the same reason, which also satisfies `AC2.1.4` with four columns to
spare.

Below 76 columns the output wraps however the terminal wraps. `[Q4]` chose to document the
assumption rather than detect and adapt, so there is no stacked fallback layout and no width
detection. The comparison table is the one block that looks broken when wrapped; `AC2.1.4` is
satisfied at 80 and the degradation below that is accepted, stated, and belongs in the README.

### 1.2 One stream, deliberately

Every one of the seven sections, the trailer verdict, and every fatal error block goes to **stdout**.
stderr carries nothing that stdout lacks.

This is a deliberate deviation from the convention of routing errors to stderr. The reason: the whole
artifact's purpose is a transcript a reader pastes into a ticket or a message, and `AC4.1.7` requires
all seven section headings to appear **in order in the output**. Splitting streams guarantees an
incomplete paste and would put § 4 (progress) on a different stream from the sections around it.
Scripts get the outcome from the exit code (`AC3.4.3`, `AC3.4.4`, `AC3.6.5`), not from stream
routing, so nothing needs stderr to detect failure.

### 1.3 The two output paths

`[Q3]` and `[Q6]` together mean the runner behaves differently piped than live. Both derive from one
terminal-detection decision, resolved once at start-up and never re-checked:

```
tty     = isatty(stdout)
colour  = (--color=always) or (tty and NO_COLOR unset and TERM != "dumb")
         ; forced off by --color=never
rewrite = (--progress=inline) or (tty and TERM != "dumb")
         ; forced off by --progress=append
```

| | Live path (TTY) | Piped path |
|---|---|---|
| Colour | on, as redundant emphasis only | off |
| Progress | in-place rewrite of the in-flight counter | one appended line per event |
| Section content | identical | identical |
| Line widths | identical | identical |
| Exit status | identical | identical |

Everything except colour and the progress counter is byte-identical between the two paths. That is
the property that keeps the accessibility bar checkable on both (see `accessibility-checklist.md`
§ "Both paths").

### 1.4 Illustrative figures

Every number in these renderings is illustrative, carried forward from the concept sketches and, for
the six definitions, from the measured reference figures in `stories.md`. The generator's output and
the ground-truth manifest are authoritative. The renderings pin **layout, vocabulary, and which
facts appear where** — not the values.

---

## 2. Section inventory and order

`FR9.2` and `AC4.1.7` fix seven sections in one order. `AC4.1.8` requires each to open with a text
header naming it, with no section distinguished only by blank lines, indentation or colour. The
concept sketches gave headers to only three sections; all seven carry one here.

| # | `FR9.2` name | Header rendered | § |
|---|---|---|---|
| 1 | run header with estimate | `--- RUN ---...` | § 3 |
| 2 | per-stage progress | `--- PROGRESS ---...` | § 4 |
| 3 | comparison table | `--- CONTRAST ---...` | § 5 |
| 4 | ungoverned answer with distribution | `--- UNGOVERNED ---...` | § 6 |
| 5 | governed answer with citations and inline verdict | `--- GOVERNED ---...` | § 7 |
| 6 | verification report | `--- VERIFICATION ---...` | § 8 |
| 7 | six-rate divergence | `--- SIX DEFINITIONS ---...` | § 9 |

**The trailer verdict (§ 10) is not a section and carries no rule.** `[Q2]` requires a final one-line
verdict printed last; `AC4.1.7` requires exactly those seven headings in that order. Giving the
trailer a `--- ... ---` rule would make it read as an eighth section and break the criterion, so it
is a bare line separated by one blank line.

---

## 3. Section 1 — Run header

Carries: `AC4.1.2` (expected model calls, twenty-three by default, and expected duration, before any
work begins), `AC4.1.6` (question verbatim and seed), `AC3.2.3` (the estimate accounts for all three
governed runs), `FR9.3`.

```
--- RUN --------------------------------------------------------------------
MeaningGate (provisional working name)

Seed: 42
Question, verbatim:
  "Our outpatient imaging denials spiked in Ohio last quarter. Why, and
   what is it costing us?"

Plan: 6 stages, 23 model calls, est. 3-5 min
  governed harness    3 calls  (3 runs, for reproducibility)
  ungoverned harness 20 calls  (20 runs, for the distribution)
Model: <model-id>   Temperature: 0.7   Region: <region>
```

Notes on what is load-bearing here:

- **23 = 3 + 20, itemised rather than totalled.** `FR9.3` names twenty-three; `AC3.2.1` requires
  three governed runs and `AC2.2.1`/`NFR6` at least twenty ungoverned. Printing the breakdown makes
  `AC3.2.3` observable — a reader can see the estimate accounts for all three governed runs — and it
  is the only place a reader learns what the calls are for before committing them.
- **The seed and the verbatim question** are what make a second run comparable (`AC3.2.7`) and make
  `AC8.1.4` (both harnesses asked the same thing) visible to a reader who never opens the source.
- **Model and temperature appear here and again on both harness opening lines** (§ 6, § 7), which is
  how `AC8.1.3` (identical model and temperature on both harnesses) becomes reader-visible instead of
  an internal assertion.
- `est. 3-5 min` is a range, not a promise. No requirement bounds the runner's duration.

---

## 4. Section 2 — Per-stage progress

Carries: `AC4.1.4`, `NFR15` (progress at each stage boundary and per ungoverned iteration, so no
interval longer than one model call passes silently), `[Q6]`.

### 4.1 Live path, final state

In-place rewriting affects only the in-flight counter. Stage-completion lines are appended and never
rewritten, so the scrollback holds a complete record either way.

```
--- PROGRESS ---------------------------------------------------------------
[1/6] Generating synthetic payor world (seed 42)     done  5,904 lines
[2/6] Building warehouse                             done  73 columns
[3/6] Validating ontology                            done  0 violations
[4/6] Governed harness, run 3 of 3                   done
[5/6] Ungoverned harness, run 20 of 20               done
[6/6] Verifying against ground truth                 done  6 checks
```

While stage 5 is in flight, one line is rewritten in place:

```
[5/6] Ungoverned harness, run 7 of 20                28.4%
```

and on completion it is overwritten one last time with the `done` form above, which is then left on
screen. **No leader dots.** The concept sketches used dot runs
(`Generating synthetic payor world.........`); they are removed because a screen reader announces
them one by one and they carry no information. Alignment is by column, not by fill.

### 4.2 Piped path

Identical content, one appended line per event, including one line per ungoverned iteration:

```
--- PROGRESS ---------------------------------------------------------------
[1/6] Generating synthetic payor world (seed 42)     done  5,904 lines
[2/6] Building warehouse                             done  73 columns
[3/6] Validating ontology                            done  0 violations
[4/6] Governed harness, run 1 of 3                   done
[4/6] Governed harness, run 2 of 3                   done
[4/6] Governed harness, run 3 of 3                   done
[5/6] Ungoverned harness, run 1 of 20                done  28.4%
[5/6] Ungoverned harness, run 2 of 20                done  31.9%
[5/6] Ungoverned harness, run 3 of 20                retry 1, throttled
[5/6] Ungoverned harness, run 3 of 20                done  26.2%
[5/6] Ungoverned harness, run 4 of 20                done  24.8%
...
[5/6] Ungoverned harness, run 20 of 20               done  35.1%
[6/6] Verifying against ground truth                 done  6 checks
```

- **Retries are visible in the progress stream**, which is one of the two places `AC2.2.5` ("any
  retries are visible in the record") and `AC4.3.3` (retry with backoff) surface to a reader; the
  other is the per-iteration record file named in § 6.
- The `...` above is this document's elision, not output. The real piped stream prints all 20.
- A retried iteration prints twice and is still **one** iteration. `AC4.1.3` requires the recorded
  iteration count to equal the estimate with retries reported separately, so the counter never
  advances on a retry.

---

## 5. Section 3 — Comparison table

Carries: `AC2.1.1` (before either answer in full), `AC2.1.2`/`FR9.4` (the five row groups),
`AC2.1.3` (verifiability in words), `AC2.1.4` (every line at most 80 characters), `AC2.1.5`
(undefined population in words).

```
--- CONTRAST ---------------------------------------------------------------
The five-second read. Both answers appear in full below, attributed by name.

+--------------------+--------------------------+--------------------------+
| Claim              | Ungoverned               | Governed                 |
+--------------------+--------------------------+--------------------------+
| Denial rate        | 23.1-41.4% (20 runs)     | 11.2%                    |
+--------------------+--------------------------+--------------------------+
| Dollars at risk    | $41.2M-$68.7M (20 runs)  | $4.7M                    |
+--------------------+--------------------------+--------------------------+
| Root cause         | provider behaviour       | the plan's own           |
|                    |                          | notification gap         |
+--------------------+--------------------------+--------------------------+
| Accountable party  | the 9 provider tax IDs   | the plan                 |
+--------------------+--------------------------+--------------------------+
| Reproducible?      | no - 14 distinct values  | yes - claim set          |
|                    | across 20 runs           | identical across 3 runs  |
+--------------------+--------------------------+--------------------------+
| Verifiable?        | not verifiable - no      | yes - 0 differences vs   |
|                    | known truth to check     | the ground-truth         |
|                    | against                  | manifest                 |
+--------------------+--------------------------+--------------------------+
```

Text fallback, in case the grid does not survive: over the same rows, with the same model at the same
temperature, the ungoverned harness returned denial rates from 23.1% to 41.4% across 20 runs and
dollar exposure from $41.2M to $68.7M, blamed provider behaviour, held the 9 provider tax IDs
accountable, produced 14 distinct values across 20 runs, and cannot be verified because there is no
known truth to check it against. The governed harness returned 11.2% and $4.7M, attributed the cause
to the plan's own notification gap, held the plan accountable, produced an identical claim set across
3 runs, and differs from the ground-truth manifest in 0 fields.

### 5.1 Design decisions in this block

- **The ungoverned cells carry a range and a run count, never a single value.** `AC2.2.4` forbids any
  single run being presented as the ungoverned result, and the comparison table is the one place a
  single headline number would most naturally be smuggled in. A range plus `(20 runs)` makes the cell
  honest at the point of maximum temptation. The concept sketches' `34.5% (varies)` did the opposite:
  it printed one run's value and annotated it.
- **A rule between every row, not only under the header.** Wrapped cells continue on lines whose
  label cell is blank. Without a rule between rows, which row a continuation belongs to is carried by
  *position alone* — exactly what the first accessibility property forbids. The rules cost eight
  lines and make every row boundary a character rather than a blank.
- **Six rows, not five.** `AC2.1.2` and `FR9.4` name five row groups; `Accountable party` is a sixth,
  carried forward from the concept sketches and matching the fourth field `AC3.1.1` requires the
  manifest to record. It is additive — `FR9.4`'s criterion is "all five rows present" — and it is the
  row that makes the divergence concrete rather than numeric.
- **Column pairing is carried by position, and that is mitigated rather than solved.** A reader who
  cannot see the columns gets the pairing from the text fallback paragraph above, and from § 6 and
  § 7, where every value in this table reappears attributed by name. That restatement rule is
  specified in `interaction-spec.md` § "ComparisonTable" and is what makes this block a *summary* of
  prose that follows rather than the sole carrier of anything.

### 5.2 State: a metric over an empty eligible population

`AC2.1.5` requires the cell to state `undefined (no eligible population)` in words — never a blank, a
dash, a zero, or a symbol — and requires the verification report to name the metric that was
undefined. The phrase is exactly 24 characters and fits the governed cell on one line.

```
+--------------------+--------------------------+--------------------------+
| Denial rate        | 23.1-41.4% (20 runs)     | undefined                |
|                    |                          | (no eligible population) |
+--------------------+--------------------------+--------------------------+
```

and in § 8:

```
  FAIL      Governed answer vs ground truth
              metric first_pass_line_denial_rate v4.2 was undefined
              (no eligible population); 3 of 4 manifest fields
              compared, 1 not comparable
```

This is the presentation-layer half of the affirmed practice that an empty population is never a
zero. `AC7.1.11` makes the data layer return an explicit undefined; `AC2.1.5` stops the presentation
layer from rendering it as `0.0%`.

---

## 6. Section 4 — Ungoverned answer and distribution

Carries: `AC8.1.5` (opening lines name tools and definitions and differ in exactly the intended way),
`AC2.2.1`, `AC2.2.2`, `AC2.2.3`, `AC2.2.4`, `AC2.2.6`, `AC2.2.7`, `FR9.6`, `AC8.1.3`.

```
--- UNGOVERNED -------------------------------------------------------------
Model: <model-id>   Temperature: 0.7
Tools: execute_sql(query), dump_schema()
Definitions available: none

One run among 20 (run 7 of 20). This is not the ungoverned result:
  "Denials in Ohio outpatient imaging ran 34.5% last quarter, up
   sharply. Exposure is roughly $53.9M in billed charges. The pattern
   concentrates in 9 provider tax IDs, suggesting provider-side
   documentation problems. Recommend provider outreach and education."

Distribution of the denial-rate answer across 20 runs:
  22-26%   |#############          4
  26-30%   |####################   6
  30-34%   |#################      5
  34-38%   |##########             3
  38-42%   |#######                2
  errors   |                       0

  Successful runs 20 of 20; statistics computed over 20.
  Range 23.1% - 41.4%   median 30.2%   spread 18.3pp
  Distinct answers 14 of 20

  Per-iteration record: runs/2026-09-16T18-00-00Z/ungoverned.jsonl
    20 iterations, 20 distinct provider request ids, 0 retries.
    Each row carries: answer, provider request id, model, temperature,
    invocation timestamp, token usage.
```

### 6.1 Design decisions in this block

- **`One run among 20 (run 7 of 20). This is not the ungoverned result:`** is the whole of `AC2.2.4`
  in one label. The concept sketches said `Representative answer (run 7 of 20):`, which reads as an
  endorsement — "representative" is a claim that this run stands for the set, and the finding is that
  no run does.
- **The bucket count numeral is the bar's text equivalent, on the same line.** Ignore the `#`
  characters entirely and each row still reads `22-26%  4`. The bars are redundant emphasis in
  exactly the way `[Q3]` makes colour redundant emphasis. This is what `AC2.2.6` is defending, and it
  is why the summary-statistics lines below must never be deleted as redundant precision.
- **The summary block is self-sufficient.** `AC2.2.6` requires range, median, distinct-answer count
  and number of runs to survive the bars being ignored. All four are there, plus the spread in
  percentage points because `AC3.6.1` reports against a spread expectation and the reader should not
  have to subtract.
- **The `errors` row always prints, even at zero, and never draws a bar.** Always printing means a
  reader can distinguish "no failed calls" from "failed calls not reported" — the bias `VC-5` exists
  to prevent, arriving through the presentation layer. Never drawing a bar is because the row sits
  *outside* the numeric axis (`AC2.2.7`); a bar would imply it has a position on that axis.
- **The per-iteration record is named in the output, not just written.** `AC2.2.2` is inspected
  rather than read, and `AC2.2.8`'s distinct-provider-request-id property lives in that file. Naming
  the path, the iteration count, the distinct request-id count and the retry count on stdout is how
  Sam gets from the summary to the evidence without reading the source. The stdout counts are a
  summary of the file, and the file is the record.

### 6.2 State: the distribution contains error outcomes

`AC2.2.5` (an errored iteration appears as an error outcome, never retried away or omitted) and
`AC2.2.7` (labelled row outside the buckets, with the successful-run count in the summary line).

```
  22-26%   |################       4
  26-30%   |####################   5
  30-34%   |################       4
  34-38%   |############           3
  38-42%   |####                   1
  errors   |                       3

  Successful runs 17 of 20; statistics computed over 17.
  Range 24.0% - 39.6%   median 29.1%   spread 15.6pp
  Distinct answers 12 of 17
  Error outcomes: 2 access denied, 1 timed out after 3 retries.

  Per-iteration record: runs/2026-09-16T18-00-00Z/ungoverned.jsonl
    20 iterations, 20 distinct provider request ids, 5 retries.
```

`Successful runs 17 of 20; statistics computed over 17` is the line `AC2.2.7` exists for: without it,
a median over seventeen successes is reported beside a header saying twenty.

### 6.3 State: a degenerate distribution

`AC3.6.4` — one bucket holds every run; the histogram renders without collapsing or misaligning and
the summary line reports the distinct-answer count as observed.

```
Distribution of the denial-rate answer across 20 runs:
  28-30%   |####################  20
  errors   |                       0

  Successful runs 20 of 20; statistics computed over 20.
  Range 28.7% - 28.7%   median 28.7%   spread 0.0pp
  Distinct answers 1 of 20
```

Alignment cannot break because the bar field is a fixed 20 characters and the fullest bucket is
always exactly 20 wide (bar length = `round(count / max_count * 20)`, floored at 1 for any non-zero
count). When every observed value is identical the axis has zero width, so a single bucket is
rendered, labelled by the observed value's own 2-point band. That is stated here because "renders
without collapsing" needs a definition of what it renders instead.

---

## 7. Section 5 — Governed answer with citations

Carries: `AC2.3.1`–`AC2.3.4`, `FR9.5`, `NFR4`, `AC3.2.2`, `AC3.2.6`, `AC8.1.5`, `AC8.1.3`.

```
--- GOVERNED ---------------------------------------------------------------
Model: <model-id>   Temperature: 0.7
Tools: query_metric(metric, grain, period, filter),
       traverse_graph(start, relation, depth), search_policy(topic, date)
Definitions available: governed semantic layer, 7 metric definitions

  "First-pass line denial rate for Ohio outpatient imaging was 11.2% [1]
   last quarter, up 3.3 points [1]. CARC-197 (authorization absent)
   accounts for 71% [2] of the excess. Those denials trace to policy
   UM-RAD-2026 [3], effective 2026-04-01 [3]. No prior authorization
   request exists for the affected cohort [4] -- the plan's own
   notification did not reach health system HS-14, which the 9 [5] tax
   IDs roll up to [5]. Contract terms require 120 [6] days' notice.
   Allowed-dollar exposure is $4.7M [7]. Root cause is the plan's
   notification gap, not provider behaviour [3][4][6]."

  Lineage for every citation below: L-2026-09-16T180000Z-s42-r1

  [1] metric  first_pass_line_denial_rate v4.2
      graph   Claim -> ClaimLine -> AdjustmentReasonCode
      policy  MP-RAD-114 s4.2
      lineage L-2026-09-16T180000Z-s42-r1
  [2] metric  denial_reason_contribution v2.1
      graph   ClaimLine -> AdjustmentReasonCode -> CARC-197
      policy  MP-RAD-114 s4.2
      lineage L-2026-09-16T180000Z-s42-r1
  [3] metric  first_pass_line_denial_rate v4.2
      graph   ClaimLine -> CARC-197 -> UM-RAD-2026
      policy  UM-RAD-2026 effective 2026-04-01
      lineage L-2026-09-16T180000Z-s42-r1
  [4] metric  auth_request_coverage v1.0
      graph   absence of AuthRequest for cohort NC-2026-03
      policy  UM-RAD-2026 s2.1 (prior authorization required)
      lineage L-2026-09-16T180000Z-s42-r1
  [5] metric  provider_rollup_count v1.1
      graph   9 tax IDs -> HS-14
      policy  contract s7.3 (notification recipient)
      lineage L-2026-09-16T180000Z-s42-r1
  [6] metric  notice_period_days v1.0
      graph   HS-14 -> Contract -> NoticeTerm
      policy  contract s7.3; MP-RAD-114 s4.2
      lineage L-2026-09-16T180000Z-s42-r1
  [7] metric  denied_allowed_dollars_at_risk v1.4
      graph   Claim -> ClaimLine -> AllowedAmount
      policy  MP-RAD-114 s4.2
      lineage L-2026-09-16T180000Z-s42-r1

  VERIFIED against ground truth: 0 differences over 4 fields compared
  Claim set identical across 3 governed runs
  Observation, no verdict: the 3 prose renderings were not
    character-identical; their extracted claim sets were.
```

### 7.1 A contradiction between two acceptance criteria, resolved

`AC2.3.2` and `AC2.3.3` disagree about what a reference-block entry carries.

- **`AC2.3.2`**: each marker "resolves to a metric version, a graph path, a policy citation, **or** a
  lineage identifier **as appropriate to the claim**" — one of four.
- **`AC2.3.3`**: "every marker resolves to a reference-block entry carrying **all four** provenance
  fields" — four of four.

Both cannot be built. Resolved in favour of **all four**, because three other sources say "and":

- `NFR4`: claims resolve to "a metric version, a graph path, a policy citation, **and** a lineage
  identifier".
- `FR9.5`: markers resolve "to a metric version, graph path, policy citation, **and** lineage
  identifier".
- The mandated project rule: "ALWAYS resolve every governed claim to a metric version, a graph path,
  a policy citation, and a lineage identifier (constraint `VC-6`)."

`AC2.3.2`'s "as appropriate to the claim" is therefore read as naming which field is the **primary**
one for that claim, and the rendering above puts it first in the entry. The concept sketches showed
one field per marker, matching the weaker reading; that block is refined here rather than
contradicted, since the sketches predate `NFR4`.

**This resolution is recorded rather than assumed.** It is in this document's open questions with the
NFR Requirements stage named as owner for aligning `AC2.3.2`'s wording, because a later stage reading
`AC2.3.2` alone would re-derive the weaker form.

### 7.2 Other design decisions in this block

- **The reference block is 28 lines, and that cost is accepted.** Four fields times seven markers is
  what `AC2.3.3` and `NFR4` demand. A compact single-line-per-marker form was considered and rejected
  because it cannot carry four fields inside 76 columns. A `--brief` citation mode was considered and
  **not adopted**: no confirmed answer authorises a flag that suppresses provenance, and a flag that
  hides the thing the demo exists to prove is the wrong flag to invent here.
- **Lineage is identical for every entry in a run, and is stated once above the block as well as in
  every entry.** The header line is a convenience for a reader; the per-entry repetition is what
  `AC2.3.3`'s "all four provenance fields" per entry requires. Removing the per-entry line to save
  seven lines would break the criterion.
- **Every numeric, percentage and currency token is immediately followed by a marker** — `11.2% [1]`,
  `3.3 points [1]`, `71% [2]`, `2026-04-01 [3]`, `9 [5]`, `120 [6]`, `$4.7M [7]`. `AC2.3.3` makes
  this the decidable half of `AC2.3.1`. Note the consequence for the prose: figures cannot be phrased
  in a way that separates the number from its marker, and the model's output is post-processed or
  constrained to satisfy it. That constraint belongs to `US2.3`'s implementation, and it is stated
  here because the rendering is what makes it visible.
- **The root-cause sentence carries three markers** (`[3][4][6]`), satisfying `AC2.3.4`: the
  conclusion is supported by a graph path and a policy citation rather than asserted.
- **The inline verdict names what was compared against what** (`AC3.1.4`): "0 differences over 4
  fields compared", not "verified".
- **`Observation, no verdict:`** is `AC3.2.6`. The label is prose; the line carries no status token at
  all. It reports honestly that hosted-model prose is not character-identical while the claim set is,
  which is `[Q7]`'s resolution made visible to Sam without failing the run.

---

## 8. Section 6 — Verification report

Carries: `AC3.4.1` (`FAIL` token, expected and observed on separate labelled lines beneath, closing
line with the failed count), `AC3.1.1`, `AC3.1.4`, `AC3.2.2`, `AC3.3.1`–`AC3.3.5`, `AC3.6.1`,
`AC3.6.2`, `AC3.6.3`, `FR8.6`, `FR9.7`, `[Q1]`, `[Q5]`.

### 8.1 The row layout

```
  <TOKEN padded to 8><2 spaces><check name>
              <detail line, indented 14>
```

Four tokens, fixed width 8, always words, never symbols (`[Q5]`): `PASS`, `FAIL`, `REPORTED`,
`SKIPPED`.

**Token first, left column, no leader dots.** This is a change from the concept sketches, which put
the token at the right end of a run of dots. Three reasons: `[Q5]`'s fixed-width vocabulary makes a
left column natural; a reader (and a screen reader) reaches the outcome before the label rather than
after a run of full stops; and a left column stays aligned when a check name is long enough to wrap,
which a right-aligned token does not.

### 8.2 State: a clean run (exit 0)

```
--- VERIFICATION -----------------------------------------------------------
  PASS      Governed answer vs ground-truth manifest
              4 of 4 manifest fields compared, 0 differences
              (denial rate, dollars at risk, root cause,
               accountable party)
  PASS      Governed claim-set reproducibility
              3 of 3 governed runs produced an identical claim set
  PASS      Ontology gate on seeded violations
              3 of 3 injected shapes rejected and named:
              denied line without adjustment reason code;
              patient responsibility typed as denial;
              service date outside coverage span
  PASS      Ontology gate on clean data
              small clean world accepted, 0 false rejections
  PASS      Six definitions, exact diff vs manifest
              6 of 6 numerators and denominators match exactly
  PASS      Six definitions, shape vs reference implementation
              6 of 6 within +/- 1 point; descending order held;
              spread ratio 3.38x within band 2.87x to 4.05x
  REPORTED  Ungoverned distribution (thesis expectation, not a check)
              expected >=5 distinct, >=5pp spread | observed 14
              distinct, 18.3pp
  REPORTED  Governed prose identity across 3 runs
              expected not asserted | observed wording differs,
              claim sets identical

  6 checks passed, 0 failed, 0 skipped. 2 items reported without a
  verdict; neither affects the exit status.
```

Notes:

- **The two `REPORTED` rows sit in the check list and are excluded from its counts.** They appear here
  because § 8 is where a reader goes for the complete account of what the run established; leaving
  them out would make a list of six look complete when two more things were determined. The closing
  line counts them separately and says plainly that they do not affect the exit status — which is
  `FR8.6` and `AC3.6.2` at the same time.
- **`expected ... | observed ...`** keeps `[Q1]`'s exact shape, with the `|` separator and expected
  before observed. It wraps only because 80 columns cannot hold it on one line (`[Q4]`); the order and
  the separator are preserved across the wrap.
- **`(thesis expectation, not a check)`** is required by `AC3.6.1`, which says the line must label the
  comparison a thesis expectation rather than a check.
- **Six-rate verification is two rows, not one.** `[Q8]` in `stories.md` split it deliberately: the
  exact diff against the manifest's own numerators and denominators (`AC7.1.3`–`AC7.1.8`, first half)
  is the correctness oracle, and the plus-or-minus-1-point band against the reference implementation
  (second half, `NFR5`) is the weaker claim that the generated world has the reference world's shape.
  One combined row would let a reader think the band was the correctness check. The band shown is 1
  point, per `[Q8]`'s narrowing, not `NFR5`'s 2 points — flagged in the open questions.
- **The gate rows name the violation shapes** (`AC3.3.1`–`AC3.3.3` each require the report to name
  its shape), and the three are listed separately because three independently asserted shapes is an
  affirmed practice.
- **`REPORTED` on the prose-identity row is not a pass/fail token.** `AC3.2.6` forbids a pass/fail
  verdict token on it and `[Q5]` establishes `REPORTED` as the token for a measurement carrying no
  verdict. The human-readable sentence form of the same observation is in § 7.

### 8.3 State: a verification check failed (exit 1)

`AC3.4.1`, `AC3.4.2` (the full contrast is still shown), `FR9.7`.

```
--- VERIFICATION -----------------------------------------------------------
  FAIL      Governed answer vs ground-truth manifest
              4 of 4 manifest fields compared, 2 differences
              denial rate       expected 11.2%   observed 11.9%
              dollars at risk   expected $4.7M   observed $4.9M
              root cause        expected and observed agree
              accountable party expected and observed agree
  PASS      Governed claim-set reproducibility
              3 of 3 governed runs produced an identical claim set
  PASS      Ontology gate on seeded violations
              3 of 3 injected shapes rejected and named
  PASS      Ontology gate on clean data
              small clean world accepted, 0 false rejections
  PASS      Six definitions, exact diff vs manifest
              6 of 6 numerators and denominators match exactly
  PASS      Six definitions, shape vs reference implementation
              6 of 6 within +/- 1 point; descending order held;
              spread ratio 3.38x within band 2.87x to 4.05x
  REPORTED  Ungoverned distribution (thesis expectation, not a check)
              expected >=5 distinct, >=5pp spread | observed 14
              distinct, 18.3pp
  REPORTED  Governed prose identity across 3 runs
              expected not asserted | observed wording differs,
              claim sets identical

  5 checks passed, 1 FAILED, 0 skipped. 2 items reported without a
  verdict.
  The contrast above is shown in full, but this run does not support the
  demo's correctness claim.
```

- **`expected` and `observed` are separate labelled lines indented beneath the row**, per `AC3.4.1`,
  and each names its field.
- **Fields that agreed are listed too.** `AC3.1.1` requires the count of fields compared to be
  reported and the run to fail if fewer fields were compared than the manifest carries. Printing all
  four outcomes is what lets a reader see that the comparison's *scope* was complete, which is the
  tautology `AC3.1.1` was rewritten to close.
- **`1 FAILED` is capitalised in the count line.** The word carries the signal; capitalisation is
  redundant emphasis, exactly like colour.
- The closing sentence is the concept sketches' wording, kept.

### 8.4 State: the thesis was not demonstrated (exit 2)

`AC3.6.3`, `AC3.6.5`. Every check passes; the observed distribution falls short of `NFR7`'s stated
expectation. Nothing failed.

```
--- VERIFICATION -----------------------------------------------------------
  PASS      Governed answer vs ground-truth manifest
              4 of 4 manifest fields compared, 0 differences
  PASS      Governed claim-set reproducibility
              3 of 3 governed runs produced an identical claim set
  PASS      Ontology gate on seeded violations
              3 of 3 injected shapes rejected and named
  PASS      Ontology gate on clean data
              small clean world accepted, 0 false rejections
  PASS      Six definitions, exact diff vs manifest
              6 of 6 numerators and denominators match exactly
  PASS      Six definitions, shape vs reference implementation
              6 of 6 within +/- 1 point; descending order held;
              spread ratio 3.38x within band 2.87x to 4.05x
  REPORTED  Ungoverned distribution (thesis expectation, not a check)
              expected >=5 distinct, >=5pp spread | observed 1
              distinct, 0.0pp
  REPORTED  Governed prose identity across 3 runs
              expected not asserted | observed wording differs,
              claim sets identical

  6 checks passed, 0 failed, 0 skipped. 2 items reported without a
  verdict.

  On this schema the ungoverned path did not diverge. Every one of the 20
  ungoverned runs landed on the same answer, so the contrast this demo
  exists to show did not appear.

  The governed answer still verified against ground truth with 0
  differences, and it was still reproducible across 3 runs. What is
  missing is the contrast, not the correctness.

  This is a finding, not a defect. The expectation in NFR7 was recorded
  before any run and is not adjusted to fit an observation.
```

The three-paragraph note is `AC3.6.3` verbatim in substance: on this schema the ungoverned path did
not diverge; the governed answer still verified against ground truth; the missing element is the
contrast rather than the correctness. The fourth sentence carries `AC3.6.6` — the expectation's
numbers come from `NFR7` before any run and no code path derives them from observed output — into the
reader's view, because the structural defence against fitting the band is worth stating where a
reader can see it.

### 8.5 State: a model-free run, governed model checks `SKIPPED` (exit 0)

`[Q5]` introduced `SKIPPED` for "a check that could not run — for example the governed-answer checks
in a model-free run — so an absent check is visibly absent rather than silently missing".

**What runs without a model, and what does not.** `AC3.2.4` establishes that the governed *claim
path* — compiled queries and metric evaluation — runs with no model access. Only the model-authored
prose, its inline citation placement, and the entire ungoverned section need credentials. So a
model-free run still verifies the governed claim values against the manifest.

```
--- VERIFICATION -----------------------------------------------------------
  PASS      Governed claim path vs ground-truth manifest
              4 of 4 manifest fields compared, 0 differences
              (computed without a model, per AC3.2.4)
  PASS      Governed claim-path reproducibility
              3 of 3 evaluations produced an identical claim set
  PASS      Ontology gate on seeded violations
              3 of 3 injected shapes rejected and named
  PASS      Ontology gate on clean data
              small clean world accepted, 0 false rejections
  PASS      Six definitions, exact diff vs manifest
              6 of 6 numerators and denominators match exactly
  PASS      Six definitions, shape vs reference implementation
              6 of 6 within +/- 1 point; descending order held;
              spread ratio 3.38x within band 2.87x to 4.05x
  SKIPPED   Governed prose citations resolve
              no model access; the governed prose was not generated
  SKIPPED   Ungoverned distribution (thesis expectation, not a check)
              no model access; no runs were made, so nothing was
              observed against the expectation
  SKIPPED   Governed prose identity across 3 runs
              no model access; no prose renderings to compare

  6 checks passed, 0 failed, 3 skipped. 0 items reported without a
  verdict.
  Skipped checks need model access. The two-agent contrast was not
  produced in this run.
```

Sections 3, 4 and 5 in a model-free run: § 3 (`--- CONTRAST ---`) prints the governed column and
`not run (no model access)` in every ungoverned cell — never a blank. § 4
(`--- UNGOVERNED ---`) prints its header and a single line stating no runs were made and naming what
to configure. § 5 (`--- GOVERNED ---`) prints the governed claim values and the full reference block,
with a line stating that no model prose was generated. All seven headers still appear in order, so
`AC4.1.7` holds.

**Exit status for a model-free run is 0, and that is a design decision the acceptance criteria do not
settle.** `AC3.6.5` gives status 2 to a run whose "observed distribution fell short of the
expectation". A model-free run has no observed distribution, so nothing fell short: the expectation
was not evaluated rather than unmet. Reporting 2 would tell a script the thesis failed when it was
never tested. See the open questions — this needs ratifying, along with the existence of the
model-free mode itself.

### 8.6 State: a validation error, distinct from a semantic rejection

`AC3.3.5` — an unparseable shapes file reports a validation error naming the cause, distinguishable
from a semantic rejection. The affirmed practice is that this fails the run loudly and is never
reported as a caught semantic violation.

```
  FAIL      Ontology gate could not run: validation error
              cause: shapes file meaninggate/ontology/shapes.ttl line
              42, unexpected token ')'
              This is a validation ERROR, not a semantic rejection. No
              conclusion about the data is available from this run.
  SKIPPED   Ontology gate on seeded violations
              the gate could not run
  SKIPPED   Ontology gate on clean data
              the gate could not run
```

The three-way distinction the affirmed practice requires is carried by three different renderings:
conformant is `PASS`; non-conformant is `PASS` on the seeded-violations row (the gate did its job);
a validation error is `FAIL` on a separately named row whose detail says so in capitals and states
that no conclusion about the data follows. A gate that "failed" because its shapes file would not
parse must never look like `VC-4` being satisfied.

---

## 9. Section 7 — Six definitions

Carries: `AC1.1.1` (six definitions with rates and denominators, exit zero), `AC1.1.2` (each named in
domain terms), `AC1.1.3` (spread ratio printed explicitly, band 2.87 to 4.05), `AC1.2.2`, `AC1.2.4`,
`AC7.1.13` (the shared denominator stated explicitly), `FR4`.

```
--- SIX DEFINITIONS --------------------------------------------------------
Six defensible denial-rate definitions over identical rows, no model.

  #  Definition                                      Rate  Denominator
  1  Header grain, front-end rejections unioned     25.7%        4,000
  2  Header grain, duplicates and reversals in      22.8%        3,696
  3  Line grain, patient responsibility plus        20.3%        5,600
       duplicates and reversals counted
  4  Line grain, excluding reversals and            15.8%        5,296
       duplicates, patient responsibility kept
  5  GOVERNED first_pass_line_denial_rate v4.2      12.8%        4,745
  6  Authorization-defect slice (CARC 197 family)    7.6%        4,745

  Definitions 5 and 6 share the denominator 4,745.
  Spread: 7.6% to 25.7% = ratio 3.38x (expected band 2.87x to 4.05x).
  Deterministic: byte-identical on rerun at seed 42.
```

- **Each row names its grain and what it includes or excludes** (`AC1.1.2`), which is why rows 3 and
  4 wrap onto a second line rather than compressing to `PR + dupes`. The affirmed naming rule wants
  the domain term, not the abbreviation.
- **The spread ratio is printed, not left to the reader to compute** (`AC1.1.3`), with the band
  alongside it so the figure means something.
- **The shared denominator is stated explicitly** (`AC7.1.13`), naming both definitions, rather than
  being implied by two identical numbers in a column.
- **`GOVERNED` marks row 5** because the governed definition being the fifth of six — not the highest,
  not the lowest — is the point of the whole block.

### 9.1 The dedicated command's complete output

`AC1.2.1` (nothing else runs), `AC1.2.4` (completes within 60 seconds, no model call, complete output
fits within 24 lines of 80 columns).

The block above plus the trailer verdict is the whole of it: **19 lines**, every one at most 76
characters, with 5 lines of headroom against the 24-line limit.

```
--- SIX DEFINITIONS --------------------------------------------------------
Six defensible denial-rate definitions over identical rows, no model.

  #  Definition                                      Rate  Denominator
  1  Header grain, front-end rejections unioned     25.7%        4,000
  2  Header grain, duplicates and reversals in      22.8%        3,696
  3  Line grain, patient responsibility plus        20.3%        5,600
       duplicates and reversals counted
  4  Line grain, excluding reversals and            15.8%        5,296
       duplicates, patient responsibility kept
  5  GOVERNED first_pass_line_denial_rate v4.2      12.8%        4,745
  6  Authorization-defect slice (CARC 197 family)    7.6%        4,745

  Definitions 5 and 6 share the denominator 4,745.
  Spread: 7.6% to 25.7% = ratio 3.38x (expected band 2.87x to 4.05x).
  Deterministic: byte-identical on rerun at seed 42.

RESULT: six definitions computed over identical rows; spread ratio 3.38x
is within the expected band. No model was used.
```

The verdict is two lines here, not one. `[Q2]` asks for "a final one-line verdict"; at 80 columns a
sentence naming the outcome does not always fit on one line, so the trailer is **one sentence**,
wrapped. See § 10.

Exit status `2` is unreachable from this command: there is no ungoverned distribution to fall short
of an expectation. Only `0` and `1` occur, both inside `AC3.4.5`'s closed set.

---

## 10. The trailer verdict

`[Q2]`: a final verdict is always printed last, naming the outcome in words, so a reader who does not
check the shell's exit code knows which of the three statuses happened.

Rules:

- Printed **last**, after § 9, separated by one blank line.
- **No section rule**, so `AC4.1.7`'s seven headings stay exactly seven.
- Begins with the literal `RESULT: `.
- **One sentence**, wrapped to 76 columns if it does not fit on one line. Continuation lines are not
  indented, so the sentence reads as one unit rather than as a heading with detail.
- Names the outcome in words. The exit status number never appears — a reader who does not know about
  exit codes should not be handed one, and a reader who does can read `$?`.
- Always printed, on every exit path including the fatal ones.

| Exit | Trailer |
|---|---|
| 0 | `RESULT: all 6 verification checks passed; the governed answer verified against ground truth with 0 differences and the two agents diverged as expected.` |
| 1 | `RESULT: a verification check failed - the demo is broken; the contrast above is shown in full but this run does not support the correctness claim.` |
| 2 | `RESULT: no divergence appeared - the thesis was not demonstrated; every verification check passed and the governed answer still verified against ground truth.` |
| 0, model-free | `RESULT: all 6 runnable checks passed; 3 checks were skipped for lack of model access, so the two-agent contrast was not produced in this run.` |
| 1, no credentials | `RESULT: the demo could not run - no model access was configured; see the message above for what to set and for the command that needs none.` |

Rendered, wrapped:

```
RESULT: no divergence appeared - the thesis was not demonstrated; every
verification check passed and the governed answer still verified against
ground truth.
```

---

## 11. State: no model credentials (exit 1)

`AC4.3.1` (fails with a message naming what to configure and naming the model-free command),
`AC4.3.2` (credentials present but denied: fail fast with the model identifier and region),
`FR9.8`.

The run header prints first — the reader has already been told what the run intends before being told
it cannot happen — then the error block, then the trailer.

```
--- RUN --------------------------------------------------------------------
MeaningGate (provisional working name)

Seed: 42
Question, verbatim:
  "Our outpatient imaging denials spiked in Ohio last quarter. Why, and
   what is it costing us?"

Plan: 6 stages, 23 model calls, est. 3-5 min
  governed harness    3 calls  (3 runs, for reproducibility)
  ungoverned harness 20 calls  (20 runs, for the distribution)
Model: <model-id>   Temperature: 0.7   Region: <region>

ERROR: no model credentials found. This run needs model access and
cannot continue.

  To configure, set one of:
    AWS_PROFILE=<profile-name>
    AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY and AWS_REGION
  and confirm that model <model-id> is enabled in region <region>.

  This needs no credentials, no network access and no spend, and it
  shows the thesis:
    python -m meaninggate.six_definitions

RESULT: the demo could not run - no model access was configured; see the
message above for what to set and for the command that needs none.
```

Access denied rather than absent (`AC4.3.2`) uses the same block with the first paragraph replaced:

```
ERROR: model access denied. Credentials were found but are not permitted
to invoke model <model-id> in region <region>. This is fatal and is not
retried.
```

Notes:

- **No `--- VERIFICATION ---` section and no seven-heading sequence.** `AC4.1.7` binds "a completed
  full run"; this run did not complete, so the criterion does not apply. The trailer still prints,
  because `[Q2]`'s "always printed last" has no exception.
- **`ERROR:` is not one of the four status tokens.** The tokens are row markers inside § 8's check
  list; a fatal error is not a check result. Adding a fifth token would dilute a vocabulary `[Q5]`
  deliberately closed at four.
- **The model-free command is named as a runnable command line**, not described. A reader who has
  just hit a wall should be able to copy the next line.
- **Exit status 1, and this is the weakest link in the exit-status design.** See § 12.

---

## 12. Exit statuses

`[Q9]` in `stories.md`, `AC3.4.3`, `AC3.4.4`, `AC3.4.5`, `AC3.6.5`.

| Status | Meaning | Criterion |
|---|---|---|
| 0 | All good | `AC3.4.4` |
| 1 | The demo is broken (a verification check failed) | `AC3.4.3` |
| 2 | The thesis was not demonstrated (no divergence appeared) | `AC3.6.5` |

Precedence, per `AC3.4.5`: when a run both failed a verification check and fell short of the
distribution expectation, it exits **1** — broken outranks not-demonstrated. The set is closed: no run
produces a status outside `{0, 1, 2}`, and the README and the command's help text state all three.

Two cases the criteria do not settle, resolved here and flagged:

1. **A model-free run exits 0** (§ 8.5). No distribution was observed, so nothing fell short of the
   expectation; 2 would tell a script the thesis failed when it was never tested.
2. **A missing-prerequisite failure exits 1** (§ 11). This is the least-wrong member of a closed set
   that has no "could not start" member. It stretches `AC3.4.3`, which defines 1 as "any verification
   check failed" — and no check failed here, none ran. The alternatives are worse: 0 would report
   success, 2 would claim the thesis was tested, and a fourth status is forbidden by `AC3.4.5`. The
   trailer and the error block both say plainly that this is a missing prerequisite rather than a
   defect, so a human is not misled; a script cannot tell the two apart from the status alone.

Both are in the open questions with an owner.

---

## 13. Colour

`[Q3]`: colour is strictly redundant emphasis, auto-disabled when output is not a terminal and when a
no-colour environment variable is set, plus an explicit flag to force it on or off. Nothing means
anything by colour alone.

The full colour surface is **two things**: the four status tokens in § 8, and the section rules. That
is deliberately the smallest surface that gives the live path any scannability at all, and it means
there is almost nowhere for colour-dependent meaning to creep in later. Palette, codes and the
enable/disable rules are in `design-system-mapping.md` § "Colour".

Every rendering in this document is the colourless form. There is no rendering that exists only in
colour, and no rendering whose meaning changes when colour is removed — which is the property, not a
side effect of how these mockups were drawn.

---

## 14. Traceability

Every criterion in `stories.md` that constrains observable output, and where it is rendered.

| Criterion | Where | Note |
|---|---|---|
| AC1.1.1 | § 9 | six rows with rates and denominators |
| AC1.1.2 | § 9 | rows 3 and 4 wrap to keep domain terms |
| AC1.1.3 | § 9 | ratio 3.38x and band 2.87x-4.05x printed |
| AC1.2.1, AC1.2.4 | § 9.1 | 19 lines, 76 columns, 5 lines headroom |
| AC1.2.2 | § 2, § 9 | section 7 of the full run |
| AC2.1.1 | § 2, § 5 | contrast precedes both answers |
| AC2.1.2, FR9.4 | § 5 | 5 required rows plus accountable party |
| AC2.1.3 | § 5 | `not verifiable`, `yes - 0 differences` in words |
| AC2.1.4 | § 1, § 5 | table is 76 characters wide |
| AC2.1.5 | § 5.2 | `undefined (no eligible population)`, and § 8 names it |
| AC2.2.1 | § 6 | 20 runs |
| AC2.2.2 | § 6 | record path, field list, distinct request-id count |
| AC2.2.3, FR9.6 | § 6 | histogram plus summary statistics |
| AC2.2.4 | § 6 | `This is not the ungoverned result`; ranged table cells |
| AC2.2.5 | § 4.2, § 6.2 | retries in progress; errors in the distribution |
| AC2.2.6 | § 6 | bucket numerals plus 4-field summary block |
| AC2.2.7 | § 6.2 | `errors` row outside buckets; successful-run count |
| AC2.2.8 | § 6 | distinct provider request ids named on stdout |
| AC2.3.1, AC2.3.3 | § 7 | marker after every numeric token |
| AC2.3.2, NFR4, FR9.5 | § 7, § 7.1 | all four provenance fields per entry |
| AC2.3.4 | § 7 | root cause carries `[3][4][6]` |
| AC3.1.1, AC3.1.4 | § 8.2, § 8.3 | field count, per-field expected/observed |
| AC3.2.2 | § 7, § 8.2 | claim set identical across 3 runs |
| AC3.2.3 | § 3 | estimate itemised as 3 + 20 |
| AC3.2.6 | § 7, § 8.2 | prose identity, no verdict token |
| AC3.3.1-AC3.3.4 | § 8.2 | three shapes named; clean world accepted |
| AC3.3.5 | § 8.6 | validation error distinguished from rejection |
| AC3.4.1 | § 8.3 | `FAIL`, labelled expected/observed, failed count |
| AC3.4.2 | § 8.3 | full contrast still shown |
| AC3.4.3, AC3.4.4, AC3.4.5 | § 12 | statuses and precedence |
| AC3.6.1 | § 8.2 | expectation, observation, `thesis expectation` label |
| AC3.6.2, FR8.6 | supersession notice, § 8.2 | `REPORTED`, excluded from counts |
| AC3.6.3 | § 8.4 | three-paragraph note |
| AC3.6.4 | § 6.3 | fixed 20-character bar field |
| AC3.6.5 | § 8.4, § 12 | exit 2 |
| AC3.6.6 | § 8.4 | expectation recorded before any run |
| AC4.1.1 | § 3-§ 9 | contrast and verification report |
| AC4.1.2, FR9.3 | § 3 | 23 calls and duration before work begins |
| AC4.1.3 | § 4.2 | counter does not advance on a retry |
| AC4.1.4, NFR15 | § 4 | stage boundaries and per iteration |
| AC4.1.5, FR9.9, NFR14 | § 1 | ASCII only, every ordinal below 128 |
| AC4.1.6 | § 3 | verbatim question and seed |
| AC4.1.7, FR9.2 | § 2 | seven headers, in order, trailer is not a section |
| AC4.1.8 | § 2 | every section opens with a text header |
| AC4.3.1, FR9.8 | § 11 | names what to configure and the model-free command |
| AC4.3.2 | § 11 | model id and region, fail fast |
| AC4.3.3 | § 4.2 | retry visible in the progress stream |
| AC7.1.13 | § 9 | shared denominator stated, naming both definitions |
| AC8.1.3 | § 3, § 6, § 7 | model and temperature on both harness headers |
| AC8.1.5 | § 6, § 7 | tool and definition lines differ, model lines match |

**Criteria this stage cannot render, and why.** `AC2.3.1` ("every factual and causal claim carries an
inline reference marker") is labelled human review in `stories.md` and stays that way: a rendering can
show markers on every numeric token (`AC2.3.3`) but cannot establish that no unmarked claim exists.
`AC2.2.2`'s field list and `AC2.2.8`'s distinct-identifier property live in a record file rather than
on stdout; § 6 renders the pointer and the summary counts, which is the most a terminal mockup can
carry. `AC6.1.3` (human sign-off on realistic column naming) has no output surface at all.

---

## Assumptions & Open Questions

Carried forward and newly raised. Each names an owner.

- **The verification block's distribution line in the concept sketches is superseded by this
  document.** Recorded at the top rather than buried here, because it is the correction this stage
  owed. The sketches are not edited. Owner: closed here.
- **`AC2.3.2` and `AC2.3.3` contradict each other on how many provenance fields a reference-block
  entry carries** — one-of-four "as appropriate" against all four. Resolved here in favour of all
  four, because `NFR4`, `FR9.5` and the mandated `VC-6` rule all say "and" (§ 7.1). `AC2.3.2`'s
  wording still carries the weaker reading and a later stage could re-derive it. Owner: **NFR
  Requirements** — align `AC2.3.2`, or state that "as appropriate" means primary-field ordering.
- **A model-free mode of the runner is presupposed by `[Q5]` and defined by nothing.** `[Q5]`'s
  confirmed answer names "the governed checks in a model-free run" as `SKIPPED`'s reason to exist, so
  such a mode must exist; but `AC1.2.1` binds the dedicated six-rate command to run "nothing else", so
  the model-free run is a third entry point, and `AC4.3.1`'s "the model-free command" is ambiguous
  between the two. § 8.5 renders the mode as `[Q5]` implies it. Owner: **NFR Requirements** for the
  requirement, **Delivery Planning** for which entry points exist.
- **A model-free run's exit status is 0 by design decision, not by criterion.** `AC3.6.5` gives 2 to a
  run whose observed distribution fell short; a model-free run observed nothing. § 8.5, § 12. Owner:
  **NFR Requirements**.
- **A missing-prerequisite failure exits 1, which stretches `AC3.4.3`.** `AC3.4.5` closes the status
  set at three and none of the three means "could not start". § 11, § 12. Owner: **NFR Requirements**
  — either widen `AC3.4.3`'s definition of 1 to "this invocation did not deliver the demo", or add a
  fourth status and reopen `AC3.4.5`.
- **`NFR5` says plus or minus 2 percentage points; `[Q8]` narrowed it to 1 and `AC7.1.3`-`AC7.1.8` are
  written to 1.** § 8.2 renders 1 point, following the criteria. The requirements artifact still
  carries 2. Owner: **NFR Requirements** — align `NFR5`. (Already recorded in `stories.md`; restated
  because it is now rendered in output text a reader sees.)
- **`NFR14` scopes the 80-column guarantee to the comparison table only.** § 1 applies the limit to
  every line, which is a design decision beyond `NFR14`'s scope and is what a reader on an 80-column
  terminal actually needs, given that the governed answer's footnoted prose is the longest continuous
  text in the output. Owner: **NFR Requirements** — widen `NFR14`, or confirm the narrow scope and
  accept that this document over-delivers against it. (Carried forward from `stories.md`.)
- **No non-functional requirement covers the three accessibility properties.** They are the confirmed
  bar per `[Q7]` and are specified and checked in `accessibility-checklist.md`, carried in
  `AC2.1.3`, `AC2.2.6` and `AC4.1.8` as observable targets, and covered by no NFR. Owner: **NFR
  Requirements**. (Carried forward from `stories.md` and `personas.md`.)
- **A `--plain` flag suppressing histogram bar glyphs was considered and not adopted.** No confirmed
  answer authorises a third output flag beyond `[Q3]`'s colour flag and `[Q6]`'s progress mode, and
  the bucket-count numeral already makes the bars redundant. Recorded because a reader on a screen
  reader hears the bar glyphs as noise even though they carry nothing. Owner: **NFR Requirements**.
- **The source for real payor column-naming conventions is unresolved (`OQ1`, assumption `A1`).** It
  does not affect this document — the wide table's column names never appear in the runner's output —
  but it is the open item that `VC-7`'s credibility rests on and it remains open. Owner: the `OQ1`
  owner named in `requirements.md`.
- **Whether a replay cache exists is unresolved (`OQ4`).** § 6 names distinct provider request ids on
  stdout, which is where `AC2.2.8` would be observed if the cache path is admitted. If `OQ4` resolves
  against a cache, that line still holds for live runs. Owner: the `OQ4` owner named in
  `requirements.md`.
- **All figures in these renderings are illustrative** except the six committed rates, denominators
  and spread ratio in § 9, which are the measured reference figures from `stories.md`. The generator's
  output and the ground-truth manifest are authoritative for everything else. [assumption]
- **`est. 3-5 min` in § 3 is unbacked by any requirement.** `AC4.1.2` requires the header to state an
  expected duration; nothing bounds what it must be, and no measurement exists because neither
  harness has been built. It is rendered as a range for that reason. Owner: **Delivery Planning** —
  replace with a measured figure once the harnesses run. [assumption]
- **`--color` and `--progress` flag names and their three values each are this document's proposal.**
  `[Q3]` confirmed that an explicit flag exists and `[Q6]` confirmed the two progress behaviours;
  neither named the flags. `interaction-spec.md` § "OutputContext" carries the full specification.
  [assumption]
