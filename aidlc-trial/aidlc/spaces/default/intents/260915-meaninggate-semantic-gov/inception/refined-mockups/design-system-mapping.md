# Design System Mapping — MeaningGate (provisional working name)

**There is no design system to map to.** No component library, no design tokens, no style guide, no
existing product surface. A web user interface is out of scope and deferred, and the only user-facing
surface is one command's terminal output.

So this document does the equivalent job for a terminal artifact: it defines the **output vocabulary**
— the small, closed set of tokens, glyphs, layout rules and formats that every part of the output
draws from — and records what is reused where. The purpose is the same purpose a design system
serves: one decision per pattern, made once, so nothing is invented per call site.

Renderings are in `mockups.md`. Component behaviour is in `interaction-spec.md`. The accessibility bar
is in `accessibility-checklist.md`.

---

## 1. Character set

| Rule | Value | Source |
|---|---|---|
| Encoding | US-ASCII only; every byte's ordinal below 128 | `AC4.1.5`, `NFR14`, `FR9.9` |
| Box-drawing characters | forbidden | `NFR14`, `FR9.9` |
| Em dash, en dash, curly quotes, ellipsis character | forbidden — use `-`, `--`, `"`, `...` | follows from ASCII-only |
| Non-ASCII in any output path | forbidden, including in error messages and model-authored prose | `AC4.1.5` is unconditional |

**The last row is the one that bites.** `AC4.1.5` says "any output the run produces", and the governed
and ungoverned prose is written by a model, which will happily emit an em dash or a curly quote. The
runner therefore **transliterates model-authored text to ASCII before printing it**, and the
transliteration is lossy by design: an em dash becomes `--`, a curly quote becomes `"`, an ellipsis
becomes `...`, and anything with no ASCII equivalent is dropped rather than substituted with a
question mark. This is a renderer responsibility, not a prompt instruction, because a prompt cannot
guarantee it.

### 1.1 The permitted glyph inventory

Every non-alphanumeric character that appears in the output, and its one job. A character outside this
list appearing in output is a defect.

| Glyph | Job | Where |
|---|---|---|
| `-` | section rules, table rules, ranges, the `-` in `not verifiable - no ...` | everywhere |
| `+` | table corners and junctions | comparison table only |
| `\|` | table cell separators; the `expected \| observed` separator | comparison table, `REPORTED` rows |
| `#` | histogram bar fill | histogram only |
| `[` `]` | citation markers, stage counters `[1/6]` | governed answer, progress |
| `<` `>` | placeholders in this document (`<model-id>`); `>=` in the stated expectation | expectation lines |
| `(` `)` | parenthetical qualification | everywhere |
| `"` | quoting the verbatim question and the harness answers | run header, both answers |
| `.` `,` `;` `:` | sentence punctuation, thousands separators | prose |
| `$` `%` | currency and percentage units | figures |
| `/` | `n of m` alternative in `[1/6]`; file paths | progress, record pointer |
| `_` | identifier names (`first_pass_line_denial_rate`) | metric names |
| `->` | graph path edges | reference block |
| `*` | **not used** | — |

`*`, `=`, `~`, `^`, `&`, backtick and tilde are deliberately unused. Keeping the inventory small is
what makes "scan the output for a forbidden character" a cheap check.

---

## 2. Status tokens

Four, fixed width 8, always words, never symbols. Closed set (`[Q5]`).

| Token | Padded form | Meaning | Counted as | Affects exit status |
|---|---|---|---|---|
| `PASS` | `PASS    ` | the check ran and its condition held | passed | yes — all pass gives 0 |
| `FAIL` | `FAIL    ` | the check ran and its condition did not hold | failed | yes — forces 1 |
| `REPORTED` | `REPORTED` | a measurement carrying no verdict | neither | **never** |
| `SKIPPED` | `SKIPPED ` | the check could not run | skipped | no |

Rules:

- **Never derived from a boolean.** `REPORTED` and `SKIPPED` are not "not passed". A renderer that
  takes a boolean cannot express either, which is how the concept sketches ended up printing `PASS` on
  a measurement.
- **Never abbreviated, never symbolised.** No `OK`, no `[x]`, no tick, no cross. `[Q5]` fixed this so
  the vocabulary is not invented per call site, and it is also the first accessibility property: the
  word carries the whole signal.
- **`REPORTED` is not a pass/fail token**, which is what makes it legal on the distribution line under
  `AC3.6.2` and on the prose-identity line under `AC3.2.6`.
- **`ERROR` is not a status token.** A fatal error is not a check result; it uses `ErrorBlock`. Adding
  a fifth token would dilute a set `[Q5]` deliberately closed at four.

### 2.1 Reuse

| Used in | Which tokens |
|---|---|
| Verification report rows | all four |
| Comparison table | none — the table's verdict cells are sentences (`AC2.1.3`), not tokens |
| Governed answer's inline verdict | none — `VERIFIED against ground truth: 0 differences over 4 fields compared` is a sentence, so `AC3.2.6`'s prohibition cannot be breached by proximity |
| Progress lines | none — `done` and `retry` are their own small vocabulary (§ 6) |
| Trailer verdict | none — a sentence (`[Q2]`) |
| Error block | none |

The tokens live in exactly one place. That is deliberate: a token appearing in two places invites a
reader to compare them, and the comparison would be meaningless.

---

## 3. Section headers

| Property | Value |
|---|---|
| Form | `--- ` + NAME + ` ` + hyphens to exactly column 76 |
| Names | `RUN`, `PROGRESS`, `CONTRAST`, `UNGOVERNED`, `GOVERNED`, `VERIFICATION`, `SIX DEFINITIONS` |
| Case | upper, always |
| Count | exactly seven per completed run, in that order (`AC4.1.7`, `FR9.2`) |
| Nothing else on the line | no counts, no timings, no status |

Rendered:

```
--- RUN --------------------------------------------------------------------
--- PROGRESS ---------------------------------------------------------------
--- CONTRAST ---------------------------------------------------------------
--- UNGOVERNED -------------------------------------------------------------
--- GOVERNED ---------------------------------------------------------------
--- VERIFICATION -----------------------------------------------------------
--- SIX DEFINITIONS --------------------------------------------------------
```

### 3.1 There is exactly one heading level

No sub-headers, no second rule style, no underlines. Everything below a section header is either a
plain content line, a table, or an indented detail line. A second heading level would be a hierarchy
carried by glyph shape, and a reader would have to learn it.

Sub-structure inside a section is carried by a **sentence** instead — `Distribution of the denial-rate
answer across 20 runs:` introduces the histogram, `Lineage for every citation below:` introduces the
reference block. That is the third accessibility property applied inside a section as well as between
sections.

### 3.2 Reuse

The same header component renders all seven. The trailer verdict is **not** a section and gets no rule
(`AC4.1.7` requires exactly seven headings). The dedicated six-rate command emits one header,
`SIX DEFINITIONS`.

---

## 4. Tables

Two tables exist, and they use **different** styles on purpose.

### 4.1 The ruled table — comparison only

| Property | Value |
|---|---|
| Where | comparison table (`--- CONTRAST ---`) only |
| Total width | 76 characters (`AC2.1.4`) |
| Column content widths | 18 / 24 / 24 |
| Rules | `+` corners, `-` fills, `\|` separators |
| Rule placement | above the header, below the header, and **between every row** |
| Cell padding | one space either side of content |
| Wrapping | within the column; continuation lines leave earlier cells blank |
| Empty cells | never. Every state has words (`AC2.1.5`) |

Rule-between-every-row is the accessibility decision: wrapped cells continue on lines whose label cell
is blank, and without a rule between rows, row membership is carried by position alone.

### 4.2 The columnar list — six definitions

| Property | Value |
|---|---|
| Where | six-definitions block only |
| Total width | 70 characters |
| Columns | indent 2, `#` 1, gap 2, definition 44, gap 2, rate right-aligned 6, gap 2, denominator right-aligned 11 |
| Rules | none |
| Continuation | a definition too long for 44 characters wraps to a second line indented a further 4, with the numeric columns blank |

No rules here because there is nothing to pair across columns: each row is one definition and its own
two numbers. Adding rules would cost seven lines against `AC1.2.4`'s 24-line budget for no gain.

**Neither table style is used anywhere else.** The verification report is not a table — it is rows of
token, name and indented detail — because a check has one outcome rather than two values to compare.

---

## 5. Histogram

| Property | Value |
|---|---|
| Row form | label 8, ` \|`, bar field exactly 20, 2 spaces, count right-aligned 2 |
| Total width | 36 characters |
| Fill glyph | `#`, and only `#` |
| Bar length | `round(count / max_bucket_count * 20)`, floored at 1 for any non-zero count |
| Bucket count | fixed at 5, so block height does not vary with the data |
| `errors` row | always printed, even at zero; **never draws a bar** |
| Degenerate case | one bucket labelled by the observed value's band; field width unchanged |

The count numeral is on the same line as the bar and is the bar's text equivalent. That relationship
is the whole reason the histogram is permitted at all under the second accessibility property.

**Reuse: none.** There is one histogram in the output. No progress bars, no sparklines, no second bar
style. The progress reporter deliberately has no bar (§ 6) — a second bar style would set up a
comparison between two things that are not comparable.

---

## 6. Progress vocabulary

A separate, smaller vocabulary from the status tokens, because progress reports an event rather than a
verdict.

| Word | Meaning |
|---|---|
| `done` | the stage or iteration completed |
| `retry n, <cause>` | the call failed and is being retried; the cause is named |

| Property | Value |
|---|---|
| Stage prefix | `[n/6]`, square brackets, no padding |
| Iteration form | `run n of m`, words not slashes |
| Alignment | by column; **no leader dots** |
| Trailing summary | a figure and its unit (`5,904 lines`, `73 columns`, `0 violations`, `28.4%`) |
| Animation | none. No spinner, no bar, no percentage-complete indicator |

`[n/6]` uses a slash while iterations use `of`. That is deliberate: the stage counter is a fixed
denominator a reader learns once, and the iteration counter is a sentence fragment inside a line of
prose.

**Leader dots are removed from the concept sketches' progress lines and check rows.** A screen reader
announces each one, and they carry nothing that column alignment does not.

---

## 7. Citation markers

| Property | Value |
|---|---|
| Inline form | `[n]`, immediately after the token it supports, **no space** |
| Numbering | sequential from 1, in order of first appearance |
| Multiple markers | adjacent, no separator: `[3][4][6]` |
| Block entry | four lines, one per provenance field |
| Field labels | `metric`, `graph`, `policy`, `lineage`, left-aligned, padded to 7 |
| Entry indent | marker at 2, fields at 6 |
| Graph path edges | `->` with a space either side |
| Lineage form | `L-<ISO8601 basic>-s<seed>-r<run>` |

**Four fields per entry, always.** `NFR4`, `FR9.5` and the mandated `VC-6` rule all say "and"; the
contradiction with `AC2.3.2` is resolved in `mockups.md` § 7.1.

Reuse: markers appear in the governed answer only. The ungoverned answer has none, and their absence
is part of the contrast — a reader can see that one answer cites and the other cannot.

---

## 8. Colour

`[Q3]`: strictly redundant emphasis, auto-disabled when output is not a terminal and when a no-colour
environment variable is set, plus an explicit flag to force it on or off. Nothing means anything by
colour alone.

### 8.1 The palette

Eight-colour ANSI SGR codes only. No 256-colour, no true colour, no background colours, no blink, no
underline.

| Element | Attribute | SGR | Reason for the choice |
|---|---|---|---|
| `PASS` | green | `32` | conventional |
| `FAIL` | red | `31` | conventional |
| `REPORTED` | cyan | `36` | visibly neither green nor red, so it does not read as a soft pass |
| `SKIPPED` | dim | `2` | recedes without implying an outcome |
| Section rules | dim | `2` | structure, not content |
| Everything else | none | — | see § 8.2 |

Reset is `0` and is emitted after every coloured span. No sequence is left open at the end of a line.

Only 8-colour codes are used because they are the set every terminal, `less -R`, and CI log viewer
renders. A palette that degrades unpredictably is worse than no palette when the thing being coloured
is a verdict.

### 8.2 The colour surface is two things, and that is the design

Colour touches the four status tokens and the section rules. **Nothing else is ever coloured** — not
the comparison table, not the histogram, not the citations, not the trailer verdict, not the error
block.

That is not minimalism for its own sake. It is the smallest surface on which colour-dependent meaning
could ever develop, and it means the answer to "could this be misread without colour?" is
structurally no rather than a judgement made per call site. The trailer verdict is uncoloured
specifically because it is the one line a skimming reader reads, and it must survive a paste
identically.

`red PASS` / `green FAIL` is the one pair a reader with deuteranopia cannot distinguish. That is
precisely why `[Q5]` made them words and forbade symbols: the colour is decoration on a word that
already says everything.

### 8.3 Enable and disable

Specified once in `interaction-spec.md` § "OutputContext". Summary: `--color auto|always|never`
(`--no-color` aliases `never`), `NO_COLOR` set to any non-empty value disables, `TERM=dumb` disables,
and `auto` requires stdout to be a terminal.

---

## 9. Layout grid

| Level | Indent | Used for |
|---|---|---|
| 0 | 0 | section rules, run header body, trailer verdict, table lines |
| 1 | 2 | content inside a section; check rows; histogram rows; six-definition rows |
| 2 | 3 | continuation of a quoted answer, aligning under the opening `"` |
| 3 | 6 | citation entry fields; six-definition continuation lines |
| 4 | 14 | detail lines beneath a check row |

| Property | Value |
|---|---|
| Content width | 76 |
| Hard limit | 80 |
| Blank lines | exactly one between blocks; never two; never used as a boundary marker |
| Trailing whitespace | none, on any line |

**Blank lines are never load-bearing.** `AC4.1.8` forbids a section being distinguished only by blank
lines, and the rule is extended to sub-structure: every block that needs introducing gets a sentence.

---

## 10. Number and text formats

One format per kind of number, so nothing is formatted per call site.

| Kind | Format | Example |
|---|---|---|
| Percentage | one decimal, `%` suffix | `11.2%` |
| Percentage-point difference | one decimal, `pp` suffix | `18.3pp` |
| Percentage range | low `-` high, unit once | `23.1-41.4%` |
| Currency | one decimal, `$` prefix, `M`/`K` magnitude suffix | `$4.7M` |
| Currency range | both endpoints carry `$` | `$41.2M-$68.7M` |
| Count | thousands comma | `5,904` |
| Ratio | two decimals, `x` suffix | `3.38x` |
| Threshold | `>=` or `<=`, no spaces | `>=5pp` |
| Tolerance | `+/- n point(s)` | `+/- 1 point` |
| Timestamp, prose | ISO 8601 with `Z` | `2026-09-16T18:00:00Z` |
| Timestamp, identifier | ISO 8601 basic, no punctuation | `20260916T180000Z` |
| Metric name | the identifier verbatim, then `v<major>.<minor>` | `first_pass_line_denial_rate v4.2` |
| Duration estimate | a range with a unit | `3-5 min` |
| Undefined value | `undefined (no eligible population)` | never blank, dash, zero or symbol |

**Rounding happens at presentation only.** The affirmed practice requires the unrounded value to
survive on the metric record so `VC-3` can check it. A formatter that rounds on the way into the
record would destroy that.

**Metric names are printed verbatim**, snake_case and all. The affirmed naming rule makes them
domain-faithful, so `first_pass_line_denial_rate` tells a reader more than "First-pass line denial
rate" would — it is the identifier they will find in the semantic layer.

---

## 11. Reuse matrix

What each section draws from the vocabulary. Empty means "does not use it", and the empties are as
deliberate as the fills.

| | Rules | Status tokens | Ruled table | Columnar list | Histogram | Citations | Colour |
|---|---|---|---|---|---|---|---|
| 1 RUN | yes | — | — | — | — | — | rule only |
| 2 PROGRESS | yes | — | — | — | — | — | rule only |
| 3 CONTRAST | yes | — | **yes** | — | — | — | rule only |
| 4 UNGOVERNED | yes | — | — | — | **yes** | — | rule only |
| 5 GOVERNED | yes | — | — | — | — | **yes** | rule only |
| 6 VERIFICATION | yes | **yes** | — | — | — | — | rule + tokens |
| 7 SIX DEFINITIONS | yes | — | — | **yes** | — | — | rule only |
| trailer | — | — | — | — | — | — | — |
| error block | — | — | — | — | — | — | — |

Each of the five specialised patterns — ruled table, columnar list, histogram, citations, status
tokens — appears in exactly one section. Nothing is reused across sections except the section rule and
the layout grid. For an output this small that is the right shape: a pattern used twice invites a
reader to look for a relationship between its two uses.

---

## 12. What Construction must not do

Consequences of this vocabulary that are easy to breach while appearing to improve the output.

- **Do not add a fifth status token.** `[Q5]` closed the set at four.
- **Do not print `PASS` or `FAIL` on the ungoverned distribution.** `FR8.6`, `AC3.6.2`, and the
  supersession notice at the top of `mockups.md`.
- **Do not reintroduce leader dots** on progress lines or check rows.
- **Do not colour anything outside the four tokens and the section rules.**
- **Do not delete the summary-statistics lines** as redundant beside the histogram. `AC2.2.6` exists
  to prevent exactly that, and `personas.md` records why.
- **Do not delete the comparison table's text fallback paragraph.** It is the table's only equivalent
  for a reader who cannot see the columns.
- **Do not compress the reference block to one line per marker.** Four fields per entry is `NFR4`.
- **Do not omit the `errors` row when the count is zero.** Its absence would be indistinguishable from
  suppression.
- **Do not let a cell be blank, a dash, a zero or a symbol.** Every state has words.
- **Do not use a Unicode character anywhere**, including in transliterated model prose.
- **Do not rename the generated warehouse's columns for clarity.** Not an output rule, but the one
  naming prohibition most likely to be breached by someone tidying, and the warehouse's schema dump is
  reachable from the ungoverned harness — so it is restated here. Confirmed requirement `VC-7`,
  product unit `PU-2`.

---

## Assumptions & Open Questions

- **There is no design system, and this document is its substitute rather than a mapping to one.** If
  a web interface is ever built (out of scope and deferred), none of this transfers: the output
  vocabulary is specific to a character stream.
- **The 8-colour ANSI palette and the specific SGR codes are this document's proposal.** `[Q3]`
  confirmed that colour is redundant emphasis with auto-disable and an explicit flag; it did not name
  colours. Owner: **NFR Requirements** to ratify, or Code Generation to adopt as specified.
- **The ASCII transliteration of model-authored prose is a design decision with no requirement behind
  it.** `AC4.1.5` requires every output byte's ordinal to be below 128 and the model's output is part
  of the output, so something must do it; nothing says what. The lossy rules in § 1 are proposed here.
  Owner: **NFR Requirements**. [assumption]
- **The glyph inventory in § 1.1 is derived from the renderings, not from a requirement.** It exists to
  make "scan for a forbidden character" cheap. A block that needs a glyph outside it should add the
  glyph here rather than use it silently. [assumption]
- **`NFR14` scopes the 80-column guarantee to the comparison table only**, and this document applies
  the content width to every line. Carried forward from `stories.md`; owner: **NFR Requirements**.
- **No non-functional requirement covers the three accessibility properties** that this vocabulary is
  built to satisfy. Owner: **NFR Requirements**. See `accessibility-checklist.md`.
- **The source for real payor column-naming conventions remains unresolved (`OQ1`, assumption `A1`).**
  It does not constrain this document — warehouse column names never appear in the runner's output —
  but § 12's final bullet is the point at which the two touch. Owner: the `OQ1` owner named in
  `requirements.md`.
