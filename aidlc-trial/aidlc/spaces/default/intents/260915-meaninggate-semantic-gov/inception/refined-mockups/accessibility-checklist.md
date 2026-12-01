# Accessibility Checklist — MeaningGate (provisional working name)

## The applicable standard, stated

`[Q7]` settled this. **This project's accessibility bar is three stated properties, not a web-standard
conformance claim.**

1. **Meaning is never carried by colour or position alone.**
2. **Every visual element that conveys information has a text equivalent in the same output.**
3. **Section boundaries are text a screen reader announces.**

WCAG 2.1 AA is **cited as inspiration, not as the applicable standard**, and no conformance to it is
claimed anywhere in this project. It is written for browsers: it assumes a document object model, a
focus order, landmark regions, a viewport, and a computable contrast ratio between a foreground and a
background colour. A terminal artifact has none of those. The keyboard entry point is the shell; there
is no element to focus, nothing to activate or dismiss, and the runner does not control the terminal's
colours so it cannot compute a contrast ratio against them.

The three properties above are what WCAG's underlying intent reduces to for this surface — they are
recognisably descended from SC 1.4.1 (Use of Colour), SC 1.1.1 (Non-text Content) and SC 2.4.6
(Headings and Labels) — but they are stated in their own terms so they can actually be checked. A
mapping onto AA criteria would have produced a table where most rows read "not applicable" and the
three that matter would have been buried among them.

**Why this is not "plain text is accessible by construction".** That was considered and rejected. Three
things in this output are not accessible by construction: a row of `#` characters conveys nothing read
aloud; a three-column table carries harness attribution by column position; and `[Q3]` adds colour.
Each needs a decision, and none of the three is made by the output happening to be text.

---

## Who this is for

From `personas.md`, and load-bearing rather than ceremonial:

> Some readers reach this output through a screen reader, a braille display, or a monochrome or
> high-contrast terminal, and some pipe it to a file or paste it into a ticket where colour does not
> survive. Nothing in the output should depend on being seen as a shape.

That paragraph exists in `personas.md` because without it three design choices have no person behind
them, and a reviewer reading two sighted, high-tech-comfort personas would reasonably conclude that a
summary-statistics line beside a histogram is redundant precision and delete it. It is not redundant;
it is the histogram's only equivalent for a reader who cannot see the bars.

`personas.md` records this context as an **assumption** — inferred from the audience being external
readers on unknown terminals, not observed. It carries three design decisions, so it is worth
confirming with a real reader.

---

## Property 1 — Meaning is never carried by colour or position alone

| # | Check | How verified | Criterion |
|---|---|---|---|
| 1.1 | Every verification outcome is a word, never a symbol, tick, cross or bracket | scan the verification block for any character outside the permitted glyph inventory | `[Q5]`, `design-system-mapping.md` § 1.1 |
| 1.2 | The comparison table's `Verifiable?` row states verified/not-verifiable in words on both sides | read the rendered row | `AC2.1.3` |
| 1.3 | The comparison table's `Reproducible?` row states reproducibility in words on both sides | read the rendered row | `AC2.1.3` by extension |
| 1.4 | Colour is disabled and the output's meaning is unchanged, byte for byte except the SGR sequences | run twice, `--color never` and `--color always`, strip SGR sequences from the second, diff | `[Q3]` |
| 1.5 | Colour touches only the four status tokens and the section rules | scan for SGR sequences outside those two spans | `design-system-mapping.md` § 8.2 |
| 1.6 | No SGR sequence is left open at the end of a line | scan for a line containing a set without a following reset | `design-system-mapping.md` § 8.1 |
| 1.7 | Colour is off when stdout is not a terminal | pipe to a file, scan for any byte `0x1b` | `[Q3]` |
| 1.8 | Colour is off when the no-colour environment variable is set, even on a terminal | set `NO_COLOR=1` on a TTY, scan for `0x1b` | `[Q3]` |
| 1.9 | The explicit flag forces colour on and off | `--color always` piped produces SGR; `--color never` on a TTY produces none | `[Q3]` |
| 1.10 | No cell, field or value is ever blank, a dash, a zero or a symbol standing for a state | render the undefined-population state and the model-free state; both read in words | `AC2.1.5` |
| 1.11 | An undefined metric reads `undefined (no eligible population)` and the verification report names it | render both places | `AC2.1.5`, `AC7.1.11` |
| 1.12 | No section is distinguished only by blank lines, indentation or colour | see property 3 | `AC4.1.8` |
| 1.13 | The histogram's bucket count is text on the same line as its bar | delete every `#` from the output and confirm each row still reads label and count | `AC2.2.6` |
| 1.14 | Progress uses no spinner, no bar, no percentage-complete indicator | inspect the progress vocabulary | `design-system-mapping.md` § 6 |
| 1.15 | `PASS` and `FAIL` are distinguishable without colour | they are different words; colour is decoration | `[Q5]` |

**Residual, recorded rather than claimed away.** The comparison table's harness attribution **is**
carried by column position. It is mitigated in two ways and eliminated in neither:

- A **text fallback paragraph** immediately below the table states every cell attributed by name.
- Every value in the table **reappears attributed by name** in `--- UNGOVERNED ---` or
  `--- GOVERNED ---`. This is the restatement rule in `interaction-spec.md` § "ComparisonTable"; it is
  a derived design rule and **no acceptance criterion covers it**.

The residual is accepted because the alternative — deleting the table — would remove the five-second
read that `AC2.1.1` and Dana's primary journey both depend on. What makes it acceptable is that the
table is a *summary of prose that follows*, not the sole carrier of anything.

A second residual: a check row's detail lines are distinguished from the rows themselves by
**indentation**. Mitigated by the rule that a detail line never begins with one of the four status
tokens, so the distinction is available from the words alone.

---

## Property 2 — Every visual element that conveys information has a text equivalent in the same output

"In the same output" is the load-bearing phrase. An equivalent in a README, a docstring or a separate
file does not count: a reader working through a transcript has only the transcript.

| # | Visual element | Its text equivalent | How verified | Criterion |
|---|---|---|---|---|
| 2.1 | Histogram bars | the bucket count numeral, on the same line | delete every `#`; each row still reads label and count | `AC2.2.6` |
| 2.2 | Histogram overall shape | the summary block: successful-run count, range, median, spread, distinct answers | delete the whole histogram; all five facts survive | `AC2.2.6`, `AC2.2.3` |
| 2.3 | Comparison table grid | the text fallback paragraph below it | delete the table; the paragraph carries every cell attributed by name | derived rule, no criterion |
| 2.4 | Comparison table values | restated attributed by name in sections 4 and 5 | cross-check each of the twelve cells against sections 4 and 5 | derived rule, no criterion |
| 2.5 | Section rules | the rule **is** text; nothing to equate | — | `AC4.1.8` |
| 2.6 | Progress column alignment | each line's words and figures are self-describing | read one line in isolation | `AC4.1.4` |
| 2.7 | Citation markers | the numbered reference block, resolvable by number rather than by proximity | follow each marker | `AC2.3.2`, `AC2.3.3` |
| 2.8 | Status token colour | the token word | strip colour | `[Q5]`, `[Q3]` |
| 2.9 | Indented detail beneath a check row | the detail's own sentences, which never begin with a status token | read one detail line in isolation | derived rule |
| 2.10 | Error-outcome count in the distribution | the `errors` row's label and count, plus the `Error outcomes:` sentence naming causes | render the error state | `AC2.2.7` |

**Residual.** The histogram's bar glyphs read aloud as a run of "hash". They carry nothing — 2.1
establishes that — so nothing is lost, but they are noise. A `--plain` flag suppressing bar glyphs was
considered and **not adopted**: no confirmed answer authorises a third output flag beyond `[Q3]`'s
colour flag and `[Q6]`'s progress mode, and inventing one here would exceed this stage's mandate. This
is recorded as an open item.

**The 28-line reference block** is long to hear read aloud. It is the cost of `NFR4`'s four provenance
fields per claim and it is accepted; a `--brief` mode was rejected because hiding provenance is the
wrong thing for this artifact to make easy.

---

## Property 3 — Section boundaries are text a screen reader announces

| # | Check | How verified | Criterion |
|---|---|---|---|
| 3.1 | Each of the seven sections opens with a text header naming it | collect the section headers from a completed run | `AC4.1.8` |
| 3.2 | The seven headers appear in the required order | compare against `FR9.2`'s list | `AC4.1.7` |
| 3.3 | No section is distinguished only by blank lines, indentation or colour | remove every blank line and every SGR sequence; all seven boundaries still readable | `AC4.1.8` |
| 3.4 | All seven headers print even when a section has no content | render the model-free state; `--- UNGOVERNED ---` prints with a sentence saying no runs were made | `AC4.1.7`, `[Q5]` |
| 3.5 | There is exactly one heading level; no second rule style, no underlines | scan for any rule form other than `--- NAME ---...` | `design-system-mapping.md` § 3.1 |
| 3.6 | Sub-structure inside a section is introduced by a sentence, not by a glyph or a blank line | read the introductions to the histogram, the reference block and the comparison table | `design-system-mapping.md` § 3.1 |
| 3.7 | The trailer verdict begins with the literal `RESULT: ` and carries no rule | read the last line; confirm exactly seven rules in the run | `[Q2]`, `AC4.1.7` |
| 3.8 | A fatal error block begins with the literal `ERROR: ` | render the missing-credentials state | `AC4.3.1` |
| 3.9 | Blank lines are never load-bearing: exactly one between blocks, never two, never a boundary marker | scan for consecutive blank lines | `AC4.1.8` extended |
| 3.10 | No trailing whitespace on any line | scan | `design-system-mapping.md` § 9 |

---

## Both paths

`[Q3]` and `[Q6]` together mean the runner behaves differently piped than live. The consolidated
summary recorded the consequence: two output paths, and the three properties must hold on both.

| | Property 1 | Property 2 | Property 3 |
|---|---|---|---|
| **Piped path** | holds. No colour is emitted at all, so 1.4 through 1.9 are trivially satisfied; every other check is path-independent | holds. Every equivalent is a text line, and none of them depends on being a terminal | holds. Headers are characters |
| **Live path (TTY)** | holds. Colour touches four tokens and the section rules and is redundant on both; 1.4 verifies that stripping it changes nothing | holds, **with one residual**: in-place progress rewriting means intermediate counter states are overwritten, so a screen reader may re-announce a rewritten line | holds. Headers are appended and never rewritten |

### The one path-specific residual, and what is done about it

**In-place progress rewriting is hostile to a screen reader.** A rewritten line may be announced
repeatedly as it changes, which is noise at best and disorienting at worst. `[Q6]` chose in-place
updating on a terminal, so this is a consequence of a confirmed decision rather than an oversight.

Three mitigations, none of which is a fix:

1. **The piped behaviour is reachable on a terminal, independently of colour.** `--progress append`
   gives append-only output with colour intact; `TERM=dumb` disables both. A reader who wants stable
   output does not have to give up anything else to get it.
2. **Only the transient counter rewrites.** Stage-completion lines are appended and never rewritten, so
   the stage-level record is append-only on both paths and the scrollback is complete either way.
3. **The counter's final state is left on screen**, so a transcript captured from the terminal is not
   missing the last iteration.

**Residual risk, stated:** a screen-reader reader on a terminal who does not know about
`--progress append` gets a noisy progress section. It does not affect any of the seven sections'
content, and it does not affect the properties on the piped path. The README should name the flag
beside the model-free command. Recorded as an open item.

---

## What this checklist does not cover

Stated so nobody reads a broader claim into it.

- **Keyboard navigation, focus order, focus management, keyboard traps.** There is no interactive
  element. The keyboard entry point is the shell, and the shell is not this project's to specify.
- **Contrast ratios.** The runner does not control the terminal's foreground and background colours,
  so no ratio is computable. This is why colour is redundant emphasis and never a signal — the
  mitigation is structural rather than numeric.
- **Screen magnification and zoom.** A terminal's font size is the reader's setting. The 76-column
  content width is what the runner contributes: it survives a narrower viewport at a larger font
  better than a 100-column layout would.
- **Braille displays specifically.** They are named in `personas.md` and are served by the same three
  properties as a screen reader; no braille-specific check is claimed.
- **Localisation and language declaration.** Output is English; nothing declares a language because
  there is nowhere to declare it.
- **Alternative input methods.** There is no input beyond the command line.
- **Actual testing with a screen reader.** **Nothing here has been tested with assistive technology.**
  Every check above is a property of the specified output that a person or a script can verify by
  reading or scanning it. That is a real limitation: a checkable property is not the same as a
  confirmed experience, and `personas.md` already records that Dana's accessibility context is
  inferred rather than observed.

---

## Verification summary

| Property | Checks | Verifiable by scanning output | Verifiable by reading a rendering | Covered by an acceptance criterion |
|---|---|---|---|---|
| 1 — no meaning by colour or position alone | 15 | 9 | 6 | 11 of 15 |
| 2 — text equivalent in the same output | 10 | 4 | 6 | 8 of 10 |
| 3 — section boundaries are text | 10 | 8 | 2 | 5 of 10 |

The uncovered checks are the derived design rules — the comparison table's text fallback paragraph and
the restatement rule, the single-heading-level rule, the sentence-introduces-sub-structure rule, the
one-blank-line rule, and the no-trailing-whitespace rule. They are specified in
`design-system-mapping.md` and `interaction-spec.md` and nothing currently requires them.

---

## Assumptions & Open Questions

- **No non-functional requirement covers any of the three properties.** This is the central gap and it
  is not this stage's to close. The three properties were designed at Rough Mockups and lost before
  Requirements Analysis; they are carried in `stories.md` as `AC2.1.3`, `AC2.2.6` and `AC4.1.8`, tagged
  as observable accessibility targets rather than mis-cited against `NFR14`, which is plain ASCII plus
  an 80-column table and carries neither non-colour-dependence nor text equivalence. **Owner: the NFR
  Requirements stage.** Carried forward from `stories.md` and `personas.md` unchanged.
- **`[Q7]` was first answered `C` ("no accessibility section; a command-line tool's output is plain
  text and therefore accessible by construction") and then changed to `A`.** Recorded because the
  reasoning is worth preserving: a character-bar histogram has no read-aloud equivalent, and `[Q3]`
  had just added colour. Neither is fixed by the output being text.
- **Dana's accessibility context is an assumption, not an observation.** Inferred from the audience
  being external readers on unknown terminals. It carries three design decisions. Worth confirming
  with a real reader. [assumption] Carried forward from `personas.md`.
- **Nothing has been tested with assistive technology.** Every check is a property of the specified
  output rather than a confirmed experience. Owner: **Build and Test** may adopt the scannable checks;
  the experiential half has no owner and no budget. [assumption]
- **In-place progress rewriting has an unresolved residual for screen-reader readers**, mitigated by
  `--progress append` and by keeping stage lines append-only, not eliminated. The README should name
  the flag. Owner: **NFR Requirements** for the requirement, **Delivery Planning** for the README
  line.
- **A `--plain` flag suppressing histogram bar glyphs was considered and not adopted.** No confirmed
  answer authorises a third output flag. The bucket-count numeral already makes the bars redundant, so
  nothing is lost — but they are noise read aloud. Owner: **NFR Requirements**.
- **The comparison table's text fallback paragraph and the restatement rule have no acceptance
  criterion**, and they are the only mitigations for the one place meaning is carried by position.
  Owner: **NFR Requirements**.
- **The source for real payor column-naming conventions is unresolved (`OQ1`, assumption `A1`)**, and
  no non-functional requirement covers the three accessibility properties. Both are recorded here
  because both were named as carry-forward items for this stage; the first does not touch the runner's
  output — warehouse column names never appear in it — and remains owned by the `OQ1` owner named in
  `requirements.md`.
