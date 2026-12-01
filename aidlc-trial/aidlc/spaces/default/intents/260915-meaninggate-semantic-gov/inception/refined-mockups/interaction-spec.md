# Interaction Specification — MeaningGate (provisional working name)

Component-level specifications for the command-line runner's output. Renderings are in `mockups.md`;
the shared vocabulary is in `design-system-mapping.md`; the accessibility bar is in
`accessibility-checklist.md`.

## How the template is adapted, and why

This document uses `.claude/knowledge/aidlc-design-agent/component-spec-template.md` as its format,
with two of its sections replaced. The replacements are stated rather than silently made:

| Template section | Here | Reason |
|---|---|---|
| States (default / hover / focus / disabled / loading / error / empty) | **States** — kept, with the render-state set that applies to a non-interactive text surface: `default`, `empty`, `degenerate`, `error`, `skipped`, `undefined` | There is no pointer and no focus. `hover`, `focus` and `disabled` have no referent in a stream of characters. |
| Props / Inputs | **Inputs** — kept as-is | Unchanged in meaning: what the renderer is given. |
| Responsive Behaviour (mobile / tablet / desktop breakpoints) | **Output-context behaviour** — piped, 80-column TTY, narrower TTY, `TERM=dumb` | There is no viewport. The equivalent axis is the output context, and it has four values, resolved once at start-up (`mockups.md` § 1.3). |
| Accessibility (ARIA role / keyboard interaction / contrast ratio / focus management) | **Accessibility** — the three stated properties from `[Q7]` | `[Q7]` settled that the web guidelines are cited as inspiration, never as the applicable standard. There is no ARIA role, no focus order, no computable contrast ratio, and the keyboard entry point is the shell. Faking those rows would produce a checklist that passes while checking nothing. |
| Usage Example | **Usage** — the renderer's call shape | Unchanged in meaning. |

There is **no interaction** in the sense the template assumes: no element is activated, dismissed or
navigated. The interaction surface is the shell — one command, three exit statuses, two flags and one
environment variable — and it is specified once in § "OutputContext". Everything else is a rendering
contract: given this data, emit exactly these characters.

---

## OutputContext

| Field | Value |
|---|---|
| Component | OutputContext |
| Description | Resolves colour and progress behaviour once at start-up; every other component reads it |
| Category | layout |

This is the one decision behind the two output paths. `[Q3]` and `[Q6]` were answered separately and
both resolve here, which is why the consolidated summary recorded the consequence: two paths to test.

### States

| State | Description | Trigger |
|---|---|---|
| default | resolved and frozen for the run's lifetime | start-up, before the first byte is written |

Resolution is **once**, before any output. It is never re-checked: a run whose stdout is a terminal
does not become piped, and re-checking mid-run would make output depend on when a line was written.

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `isatty(stdout)` | boolean | yes | — | whether stdout is a terminal |
| `NO_COLOR` | env var | no | unset | any non-empty value disables colour, per the de-facto convention |
| `TERM` | env var | no | unset | the literal value `dumb` disables colour and progress rewriting |
| `--color` | `auto` \| `always` \| `never` | no | `auto` | `[Q3]`'s explicit force-on / force-off flag; `--no-color` is an alias for `never` |
| `--progress` | `auto` \| `inline` \| `append` | no | `auto` | `[Q6]`'s two behaviours, forceable |

Resolution:

```
colour  = --color=always            -> true
        | --color=never             -> false
        | auto                      -> isatty and no NO_COLOR and TERM != "dumb"

rewrite = --progress=inline         -> true
        | --progress=append         -> false
        | auto                      -> isatty and TERM != "dumb"
```

`--color=always` forces colour even when piped, because a reader piping into `less -R` has a
legitimate reason to want it. It never changes what any line *says*.

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped (`isatty` false) | colour off, progress appends one line per event |
| 80-column TTY | colour on, progress rewrites the in-flight counter in place |
| narrower TTY | identical to 80-column TTY; no width detection, no adaptive layout (`[Q4]`) |
| `TERM=dumb` | colour off, progress appends — treated as piped for both consequences |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | this component is the only place colour is enabled; every consumer is forbidden from encoding meaning in it (`design-system-mapping.md` § "Colour") |
| Every visual element has a text equivalent in the same output | not applicable — this component emits nothing |
| Section boundaries are text a screen reader announces | not applicable |
| Additional | disabling colour and disabling progress rewriting are **independently** reachable, so a reader who wants stable, appendable output on a terminal can have it with `--progress append` without giving up colour, and vice versa |

### Usage

```
context = OutputContext.resolve(argv, environ, stdout)
```

---

## SectionHeader

| Field | Value |
|---|---|
| Component | SectionHeader |
| Description | Opens each of the seven output sections with a text header naming it |
| Category | layout |

### States

| State | Description | Trigger |
|---|---|---|
| default | rule printed at the start of a section | section begins |

There is no collapsed, hidden or empty state. All seven headers print on every completed run, in
order, regardless of whether their section has content (`AC4.1.7`). A model-free run prints
`--- UNGOVERNED ---` followed by a line saying no runs were made, rather than omitting the section.

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `name` | one of seven literals | yes | — | `RUN`, `PROGRESS`, `CONTRAST`, `UNGOVERNED`, `GOVERNED`, `VERIFICATION`, `SIX DEFINITIONS` |

Rendering: `"--- " + name + " "` then `-` repeated until the line is exactly 76 characters. Nothing
else on the line.

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped | plain characters |
| 80-column TTY | identical characters; may be dimmed (redundant emphasis only) |
| narrower TTY | wraps; the name is at the start of the line so it survives the wrap |
| `TERM=dumb` | plain characters |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | the section's identity is the word in the header; the hyphens and any dimming carry nothing |
| Every visual element has a text equivalent in the same output | the rule **is** text; there is nothing else to equate |
| Section boundaries are text a screen reader announces | this is the component that delivers the property. Every boundary is a word, never a blank line, an indentation change or a colour change (`AC4.1.8`) |

### Usage

```
emit(SectionHeader("VERIFICATION"))
```

---

## StatusToken

| Field | Value |
|---|---|
| Component | StatusToken |
| Description | The fixed-width word that opens a row in the verification report |
| Category | display |

### States

There are exactly four, closed by `[Q5]`. A fifth is not added: fatal errors use `ErrorBlock`, which
is not a check result.

| State | Word | Meaning | Counted as |
|---|---|---|---|
| pass | `PASS` | the check ran and its condition held | passed |
| fail | `FAIL` | the check ran and its condition did not hold | failed; forces exit 1 |
| reported | `REPORTED` | a measurement carrying no verdict | neither; never affects the exit status |
| skipped | `SKIPPED` | the check could not run | skipped; visibly absent rather than silently missing |

`SKIPPED` exists so that an absent check cannot be mistaken for a check that was never written
(`[Q5]`). `REPORTED` exists because `FR8.6` forbids passing or failing on the distribution, and
`AC3.6.2` forbids any pass/fail token on that line.

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `state` | one of the four | yes | — | never derived from a boolean: `REPORTED` and `SKIPPED` are not "not passed" |

Rendering: the word, left-aligned, padded with spaces to exactly 8 characters (`REPORTED` is the
longest at 8). Row prefix is 2 spaces, then the padded token, then 2 spaces: content begins at
column 13.

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped | the word, uncoloured |
| 80-column TTY | the word, coloured per `design-system-mapping.md` § "Colour" |
| narrower TTY | unchanged; the token is at the start of the line and never wraps |
| `TERM=dumb` | the word, uncoloured |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | the word carries the entire signal. Colour is redundant, and `PASS`/`FAIL` is the one pair a reader with deuteranopia cannot distinguish by colour — which is exactly why `[Q5]` fixed the vocabulary as words and forbade symbols |
| Every visual element has a text equivalent in the same output | the token is text; there is no glyph, tick, cross or bracket to equate |
| Section boundaries are text a screen reader announces | not applicable |
| Additional | token-first ordering means a screen reader announces the outcome before the check name, and there are no leader dots to read out |

### Usage

```
emit(CheckRow(StatusToken.REPORTED, "Ungoverned distribution ...", details))
```

---

## CheckRow

| Field | Value |
|---|---|
| Component | CheckRow |
| Description | One row of the verification report: a status token, a check name, and indented detail |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| default | token, name, one or more detail lines | a check ran |
| reported | token `REPORTED`, name ending in `(thesis expectation, not a check)`, detail carrying `expected ... \| observed ...` | `FR8.6` / `AC3.6.1` |
| error | token `FAIL`, name states the gate could not run, detail names the cause and says no conclusion follows | `AC3.3.5` |
| skipped | token `SKIPPED`, detail states why it could not run | `[Q5]` |
| undefined | token `FAIL`, detail names the metric that was undefined and reports fewer comparable fields than the manifest carries | `AC2.1.5` with `AC3.1.1` |

A row **always** has at least one detail line. A bare `PASS` with no detail would satisfy `AC3.1.4`'s
letter ("names what was compared against what") nowhere, and it is the shape a reader cannot check.

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `token` | StatusToken | yes | — | see above |
| `name` | string | yes | — | names what was checked, in domain terms |
| `details` | list of strings | yes | — | at least one; each wrapped to 76 columns at indent 14 |
| `expected` / `observed` | string pair | for `reported` | — | rendered as `expected X \| observed Y`, in that order, with the `\|` separator preserved across a wrap (`[Q1]`) |

Failure detail for a per-field comparison is one line per field, each naming the field and its
expected and observed values, including fields that agreed (`AC3.4.1`, `AC3.1.1`).

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped | identical characters, token uncoloured |
| 80-column TTY | identical characters, token coloured |
| narrower TTY | detail lines wrap; the token line does not |
| `TERM=dumb` | as piped |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | outcome is the token word; the check's identity is the name; a detail line's relationship to its row is carried by indentation **and** by the row order being token-first, so a reader hears `PASS`, then the name, then the detail |
| Every visual element has a text equivalent in the same output | the row is entirely words and numbers |
| Section boundaries are text a screen reader announces | the row belongs to `--- VERIFICATION ---`; rows are not separated by rules, and the token at the start of each is the row boundary |
| Residual | indentation is the only thing distinguishing a detail line from a row. That is position-carried, and it is mitigated rather than eliminated: a detail line never begins with one of the four tokens, so a reader can always tell which is which from the words alone |

### Usage

```
emit(CheckRow(PASS, "Governed answer vs ground-truth manifest",
              ["4 of 4 manifest fields compared, 0 differences"]))
```

---

## ComparisonTable

| Field | Value |
|---|---|
| Component | ComparisonTable |
| Description | The five-second read: the two harnesses' key claims side by side |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| default | six rows, both columns populated | a completed full run |
| undefined | a governed cell reads `undefined (no eligible population)` on two lines | `AC2.1.5`, `AC7.1.11` |
| empty | an ungoverned cell reads `not run (no model access)` | model-free run |

**No blank, dash, zero or symbol ever appears in a cell.** Every state has words. This is the single
rule that makes `AC2.1.5` hold, and it applies to the ungoverned column in a model-free run for the
same reason it applies to an undefined metric.

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | list of (label, ungoverned, governed) | yes | — | six rows; the first five are required by `FR9.4` / `AC2.1.2`, `Accountable party` is additive |
| `ungoverned` values | distributional | yes | — | a range and a run count, never a single run's value (`AC2.2.4`) |

Grid: `+` and `-` rules; column content widths 18 / 24 / 24; total line width 76 (`AC2.1.4`). A rule
line between **every** row, not only under the header. Cell text wraps within its column; a wrapped
row's continuation lines leave earlier cells blank.

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped | identical |
| 80-column TTY | identical; no colour anywhere in the table |
| narrower TTY | the grid wraps and looks broken. Accepted per `[Q4]`; the text fallback paragraph beneath the table is what a reader falls back to |
| `TERM=dumb` | identical |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | no colour in this block at all. **Column position does carry the harness attribution**, and that is mitigated, not solved: a text fallback paragraph immediately below the table states every cell attributed by name, and every value in the table reappears attributed by name in `--- UNGOVERNED ---` or `--- GOVERNED ---` |
| Every visual element has a text equivalent in the same output | the text fallback paragraph is the table's equivalent, and it is **not optional decoration**. `AC2.1.3` requires the verdict cells to be words; the fallback paragraph is what carries their pairing |
| Section boundaries are text a screen reader announces | `--- CONTRAST ---` above it; the row rules are characters, so every row boundary is announced as punctuation rather than silence |
| Restatement rule | every value in this table must appear again, attributed by name, in section 4 or section 5. This is a derived design rule, not a criterion; no acceptance criterion covers it, and it is what demotes the table from sole carrier to summary |

### Usage

```
emit(ComparisonTable(rows, undefined_metrics=[...]))
```

---

## Histogram

| Field | Value |
|---|---|
| Component | Histogram |
| Description | The shape of the ungoverned answer distribution across runs |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| default | five buckets over the observed range, plus an `errors` row | 20 successful runs |
| degenerate | one bucket holding every run | all observed values identical (`AC3.6.4`) |
| error | `errors` row with a non-zero count and no bar | one or more model calls failed (`AC2.2.5`, `AC2.2.7`) |
| empty | not rendered; the section states that no runs were made | model-free run |

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `values` | list of numbers | yes | — | one per successful run |
| `error_count` | integer | yes | — | rendered even when zero |
| `buckets` | integer | no | 5 | fixed so the block's height does not vary with the data |

Rendering rules:

- Bucket label 8 characters, then ` |`, then a bar field of **exactly 20 characters**, then 2 spaces,
  then the count right-aligned in 2. Total 36.
- Bar length = `round(count / max_bucket_count * 20)`, floored at 1 for any non-zero count. The
  fullest bucket is therefore always exactly 20 wide, and the field width never changes — which is why
  a degenerate distribution "renders without collapsing or misaligning" (`AC3.6.4`).
- When every observed value is identical the axis has zero width: one bucket is rendered, labelled by
  the observed value's own band.
- The `errors` row **always prints, even at zero**, so a reader can distinguish "no failed calls" from
  "failed calls not reported".
- The `errors` row **never draws a bar**, because it sits outside the numeric axis (`AC2.2.7`) and a
  bar would imply a position on it.

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped | identical |
| 80-column TTY | identical; no colour |
| narrower TTY | 36 characters, fits everywhere down to 36 columns |
| `TERM=dumb` | identical |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | the bucket label and the count are text on the same line as the bar. Ignore every `#` and the row still reads `22-26%  4` |
| Every visual element has a text equivalent in the same output | the **count numeral is the bar's text equivalent, on the same line**. This is why the bars are redundant emphasis in the same sense colour is |
| Section boundaries are text a screen reader announces | the histogram sits under `--- UNGOVERNED ---` and is introduced by a text line naming what it distributes |
| Residual | the bar glyphs read aloud as a run of "hash". They carry nothing, so nothing is lost, but they are noise. A `--plain` flag suppressing them was considered and not adopted (no confirmed answer authorises a third flag); recorded as an open item |

### Usage

```
emit(Histogram(values, error_count=0, buckets=5))
```

---

## SummaryStatisticsLine

| Field | Value |
|---|---|
| Component | SummaryStatisticsLine |
| Description | The distribution's numbers, self-sufficient without the histogram |
| Category | display |

**This component is load-bearing and must not be deleted as redundant precision beside a histogram.**
`AC2.2.6` exists specifically to defend it, and `personas.md` records why: for a reader who cannot see
the bars it is the histogram's only equivalent.

### States

| State | Description | Trigger |
|---|---|---|
| default | successful-run count, range, median, spread, distinct-answer count | any distribution |
| error | adds `Error outcomes:` line and reports statistics over successes only | `error_count > 0` (`AC2.2.7`) |
| degenerate | range collapses to a single value, spread `0.0pp`, distinct answers `1 of N` | `AC3.6.4` |

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `successful` | integer | yes | — | rendered as `Successful runs N of M; statistics computed over N` |
| `total` | integer | yes | — | recorded iterations, including errored ones |
| `range` | pair | yes | — | lowest and highest observed |
| `median` | number | yes | — | over successes only |
| `spread` | number | yes | — | in percentage points, suffixed `pp`, so a reader does not subtract |
| `distinct` | integer | yes | — | rendered as `Distinct answers N of M` |

All four of `AC2.2.6`'s required facts — range, median, distinct count, number of runs — are present,
plus the spread because `AC3.6.1` reports against a spread expectation.

### Output-context behaviour

Identical in every context. Never coloured.

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | every value is labelled in words on the same line |
| Every visual element has a text equivalent in the same output | this component **is** the equivalent, for the histogram above it |
| Section boundaries are text a screen reader announces | not applicable |
| Additional | `Successful runs 17 of 20; statistics computed over 17` prevents a median over seventeen successes being read beside a header saying twenty — the `VC-5` bias arriving through the presentation layer |

### Usage

```
emit(SummaryStatisticsLine(successful=17, total=20, range=(24.0, 39.6),
                           median=29.1, spread=15.6, distinct=12))
```

---

## CitationMarker and ReferenceBlock

| Field | Value |
|---|---|
| Component | CitationMarker, ReferenceBlock |
| Description | Footnote-style inline markers in the governed prose, and the numbered block resolving each |
| Category | display |

### States

| State | Description | Trigger |
|---|---|---|
| default | `[n]` inline; a four-field entry per marker in the block | a governed answer |
| empty | the block prints with a line stating no governed prose was generated | model-free run |
| error | a marker with no resolvable entry is a defect, not a render state: the run fails the citation check | `AC2.3.3` |

There is no state in which a marker exists without an entry, and no state in which an entry carries
fewer than four fields. Both would be silent failures of `NFR4`.

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `marker` | integer | yes | — | rendered `[n]`, immediately after the token it supports, with no space |
| `metric` | string | yes | — | metric name and version |
| `graph` | string | yes | — | graph path, `->` between nodes |
| `policy` | string | yes | — | policy or contract citation with section |
| `lineage` | string | yes | — | run lineage identifier |

**All four fields per entry.** `AC2.3.2` and `AC2.3.3` contradict each other on this; resolved in
favour of four because `NFR4`, `FR9.5` and the mandated `VC-6` rule all say "and" — see `mockups.md`
§ 7.1. Field labels are `metric`, `graph`, `policy`, `lineage`, left-aligned and padded to 7
characters, at indent 6.

Placement rule: **every numeric, percentage, currency and date token in the governed prose is
immediately followed by a marker** (`AC2.3.3`). This constrains how the governed answer may be
phrased, and the constraint belongs to the harness rather than to the renderer.

### Output-context behaviour

Identical in every context. Never coloured — a citation is the demo's evidence, and evidence that
disappears when piped into a ticket is not evidence.

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | `[n]` is text; the entry it resolves to is found by the same number, not by proximity or colour |
| Every visual element has a text equivalent in the same output | the marker is text and the block is text; there is no superscript, no glyph, no rule linking them |
| Section boundaries are text a screen reader announces | the block sits under `--- GOVERNED ---`, introduced by the lineage line |
| Residual | 28 lines of reference block read aloud is long. It is the cost of `NFR4`'s four fields per claim and is accepted; a `--brief` suppression mode was considered and rejected, because hiding provenance is the wrong thing for this artifact to make easy |

### Usage

```
emit(ReferenceBlock(entries))
# entries: marker -> (metric, graph, policy, lineage)
```

---

## ProgressReporter

| Field | Value |
|---|---|
| Component | ProgressReporter |
| Description | Per-stage and per-iteration progress, so no interval longer than one model call is silent |
| Category | feedback |

### States

| State | Description | Trigger |
|---|---|---|
| default | stage line printed on completion | a stage finishes |
| loading | in-flight counter line, rewritten in place or appended | a model call starts |
| error | a retry line naming the cause | a call was throttled or timed out (`AC4.3.3`, `AC2.2.5`) |

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `stage` | pair (n, total) | yes | — | rendered `[n/6]` |
| `label` | string | yes | — | names the stage in domain terms |
| `iteration` | pair | for a harness stage | — | rendered `run n of m` |
| `outcome` | string | yes | — | `done` with a summary figure, or `retry n, <cause>` |
| `rewrite` | boolean | yes | from OutputContext | `[Q6]` |

Rules:

- **No leader dots.** Alignment is by column. Dots read aloud one by one and carry nothing.
- The counter **never advances on a retry** (`AC4.1.3`): a retried iteration prints twice and is one
  iteration.
- In-place rewriting affects **only** the in-flight counter line. Stage-completion lines are appended
  and never rewritten, and the counter's final state is left on screen.
- Output at every stage boundary **and** every ungoverned iteration (`AC4.1.4`, `NFR15`).

### Output-context behaviour

| Context | Behaviour |
|---|---|
| piped | one appended line per event, including every iteration and every retry |
| 80-column TTY | stage lines appended; the in-flight counter rewritten via carriage return |
| narrower TTY | as TTY; a rewritten line longer than the terminal width leaves residue, which is why lines are 76 characters |
| `TERM=dumb` | as piped |

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | `done`, `retry` and the figures are words and numbers; progress is never a spinner, a bar or a colour change |
| Every visual element has a text equivalent in the same output | there is no visual element — no spinner, no bar, no animation |
| Section boundaries are text a screen reader announces | `--- PROGRESS ---` opens the section |
| Residual, and it is real | **in-place rewriting is hostile to a screen reader**: a rewritten line may be re-announced repeatedly. Three mitigations: the piped path (`--progress append`) is byte-identical in content and reachable independently of colour; only the transient counter rewrites, so the stage record is append-only either way; and the counter's final state is left on screen so the transcript is complete. A reader who wants stable output on a terminal sets `--progress append`. This residual is recorded in `accessibility-checklist.md` rather than claimed away |

### Usage

```
progress.stage(4, 6, "Governed harness", iteration=(3, 3), outcome="done")
```

---

## VerdictTrailer

| Field | Value |
|---|---|
| Component | VerdictTrailer |
| Description | The final line naming the run's outcome in words |
| Category | feedback |

### States

| State | Description | Trigger |
|---|---|---|
| default | `RESULT: all ... passed ...` | exit 0 |
| error | `RESULT: a verification check failed - the demo is broken; ...` | exit 1 |
| degenerate | `RESULT: no divergence appeared - the thesis was not demonstrated; ...` | exit 2 |
| skipped | `RESULT: all N runnable checks passed; M checks were skipped ...` | exit 0, model-free |
| empty | `RESULT: the demo could not run - no model access was configured; ...` | exit 1, missing prerequisite |

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `status` | 0 \| 1 \| 2 | yes | — | closed set (`AC3.4.5`) |
| `counts` | object | yes | — | passed, failed, skipped, reported |

Rules:

- Printed **last**, after section 7, separated by one blank line.
- **No section rule**, so `AC4.1.7`'s seven headings stay exactly seven.
- Begins with the literal `RESULT: `.
- **One sentence**, wrapped to 76 columns; continuation lines are not indented, so the sentence reads
  as one unit.
- Names the outcome in words. The status number never appears.
- Always printed, on every exit path including fatal ones.

### Output-context behaviour

Identical in every context. Never coloured — this is the one line a reader who skims everything else
will read, and it must survive a paste.

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | the outcome is a sentence. `[Q2]` exists precisely so a reader who does not check `$?` still knows which status happened |
| Every visual element has a text equivalent in the same output | there is no visual element |
| Section boundaries are text a screen reader announces | `RESULT: ` is the boundary, and it is a word |

### Usage

```
emit(VerdictTrailer(status=2, counts=counts))
```

---

## ErrorBlock

| Field | Value |
|---|---|
| Component | ErrorBlock |
| Description | A fatal condition that stops the run, with what to configure and what to run instead |
| Category | feedback |

### States

| State | Description | Trigger |
|---|---|---|
| empty | no credentials found | `AC4.3.1`, `FR9.8` |
| error | credentials found but access denied; names model id and region; not retried | `AC4.3.2` |
| default | any other fatal condition, naming its cause | — |

### Inputs

| Input | Type | Required | Default | Description |
|---|---|---|---|---|
| `cause` | string | yes | — | one sentence, plain |
| `remedy` | list of strings | yes | — | copy-pasteable environment variables or commands |
| `alternative` | string | for the credential states | — | the command that needs no credentials, as a runnable line |
| `model_id`, `region` | string | for the denied state | — | `AC4.3.2` requires both in the message |

Rules:

- Opens with the literal `ERROR: `. **`ERROR` is not a StatusToken** — the four tokens are row markers
  inside the verification report, and a fatal error is not a check result. `[Q5]` closed the token
  vocabulary at four and this component does not reopen it.
- Prints **after** the run header, so a reader has been told what the run intended before being told
  it cannot happen.
- Names the alternative as a **runnable command line**, not as a description.
- Goes to stdout like everything else (`mockups.md` § 1.2).

### Output-context behaviour

Identical in every context. Never coloured, because the reader most likely to hit this block is the
reader most likely to paste it into a message asking for help.

### Accessibility

| Property | Implementation |
|---|---|
| Meaning never by colour or position alone | `ERROR: ` is a word; the cause, the remedy and the alternative are sentences and command lines |
| Every visual element has a text equivalent in the same output | there is no visual element |
| Section boundaries are text a screen reader announces | `ERROR: ` is the boundary |

### Usage

```
emit(ErrorBlock(cause=..., remedy=[...],
                alternative="python -m meaninggate.six_definitions"))
```

---

## Composition

The runner emits components in exactly this order. Nothing is conditional except where noted.

| Order | Component | Conditional |
|---|---|---|
| 1 | SectionHeader `RUN` + run header body | no |
| 2 | ErrorBlock, then VerdictTrailer, then stop | only on a fatal prerequisite failure |
| 3 | SectionHeader `PROGRESS` + ProgressReporter | no |
| 4 | SectionHeader `CONTRAST` + ComparisonTable + text fallback | no |
| 5 | SectionHeader `UNGOVERNED` + harness header + representative run + Histogram + SummaryStatisticsLine + record pointer | Histogram and statistics absent on a model-free run; the header is not |
| 6 | SectionHeader `GOVERNED` + harness header + prose + ReferenceBlock + inline verdict | prose absent on a model-free run; the reference block is not |
| 7 | SectionHeader `VERIFICATION` + CheckRow per check + closing count + `AC3.6.3` note | the note only at exit 2 |
| 8 | SectionHeader `SIX DEFINITIONS` + the definitions block | no |
| 9 | VerdictTrailer | no |

The dedicated six-rate command emits 8 and 9 only (`AC1.2.1`: nothing else runs), which is 19 lines
(`AC1.2.4`).

---

## Assumptions & Open Questions

- **The template's `hover`, `focus`, `disabled`, ARIA-role, contrast-ratio and focus-management rows
  are replaced rather than filled.** A terminal stream has no pointer, no focus and no computable
  contrast, and `[Q7]` settled that the web guidelines are inspiration rather than the applicable
  standard. Filling those rows would produce a specification that passes review while specifying
  nothing.
- **`--color` and `--progress`, with three values each, are this document's proposal.** `[Q3]`
  confirmed that an explicit force-on/force-off flag exists and `[Q6]` confirmed the two progress
  behaviours; neither named the flags or their spelling. Owner: **NFR Requirements** or
  **Delivery Planning** to ratify the surface.
- **`NO_COLOR` and `TERM=dumb` are conventions, not confirmed requirements.** `[Q3]` says "a
  no-colour environment variable"; `NO_COLOR` is the de-facto one. `TERM=dumb` disabling progress
  rewriting is an addition by analogy, not a confirmed answer. [assumption]
- **The `ComparisonTable` restatement rule is a derived design rule with no acceptance criterion.**
  Every value in the table must reappear attributed by name in section 4 or 5. It is what mitigates
  the table's column-position dependency, and nothing currently checks it. Owner: **NFR
  Requirements**.
- **In-place progress rewriting has an unresolved residual for screen-reader readers.** Mitigated by
  `--progress append` and by keeping stage lines append-only; not eliminated. Recorded in
  `accessibility-checklist.md`. Owner: **NFR Requirements**.
- **A `--plain` flag suppressing histogram bar glyphs, and a `--brief` citation mode, were both
  considered and not adopted**, because no confirmed answer authorises either and both would let a
  reader turn off something load-bearing. Owner: **NFR Requirements**.
- **`AC2.3.2` and `AC2.3.3` contradict each other on provenance-field count.** Resolved in favour of
  four fields per entry; see `mockups.md` § 7.1. Owner: **NFR Requirements**.
- **The `Usage` blocks are illustrative call shapes, not an API contract.** Module and function
  boundaries belong to Domain Design and Code Generation; these show what each component is given, not
  where it lives. [assumption]
