# Refined Mockups & UX Design — Questions

How this stage applies. There is no graphical interface — it is out of scope and deferred. So this
runs in its non-graphical mode: refining the interaction design of the command-line runner, whose
terminal output is the whole user-facing surface. The concept sketches
(`aidlc/spaces/default/intents/260915-meaninggate-semantic-gov/ideation/rough-mockups/wireframes.md`)
already designed that output section by section, and the 144 acceptance criteria in
`stories.md` already pin much of its behaviour.

So the questions below cover only what is genuinely unresolved, plus one correction this stage owns.

**The correction.** The concept sketches print this line in the verification block:

```
  Ungoverned distribution non-degenerate. PASS   14 distinct / 20
```

That contradicts requirement FR8.6, which says the distribution is reported against a stated
expectation and **shall not pass or fail on it**, and it contradicts the affirmed practice that
non-degeneracy is "reported as a finding rather than triaged as a defect". The sketch predates both.
The sketch is also the only place that block's layout exists, so leaving it would have the build
implement the contradiction. Question Q1 settles what the line says instead.

## Q1. What does the distribution line say, if not PASS?

Every other line in the verification block is a check that passes or fails. This one is a
measurement reported against an expectation. It needs to look different enough that nobody reads a
verdict into it, while still being scannable alongside the others.

A. A distinct token in the same column, plus expected and observed side by side — for example
   `REPORTED   expected >=5 distinct, >=5pp spread | observed 14 distinct, 18.3pp` — so it aligns
   with the other rows but is visibly not a verdict.
B. Move it out of the check list into its own short block below, headed as an observation, so it is
   never read as a row in a pass/fail table.
C. Both: a `REPORTED` row in the list that points to its own block below carrying the expected and
   observed detail.
X. Other (please specify)

[Answer]: A

## Q2. How are the three exit statuses surfaced in the output?

The confirmed statuses are 0 all good, 1 the demo is broken, 2 the thesis was not demonstrated. A
reader who does not check `$?` should still know which happened.

A. A final one-line verdict as the last thing printed, naming the outcome in words — for example
   `RESULT: all checks passed` / `RESULT: a verification check failed` / `RESULT: no divergence
   appeared — the thesis was not demonstrated`.
B. No final line; the verification block already shows what happened, and a summary line risks
   being read as the only thing that matters.
C. A final line only in the two non-zero cases, so a clean run ends on its content rather than on a
   banner.
X. Other (please specify)

[Answer]: A

## Q3. Does the runner use colour?

Never asked. The accessibility properties recorded in the concept sketches hold either way, because
they require meaning never to be carried by colour alone — but whether colour exists as redundant
emphasis is open, and it interacts with piping output to a file or a ticket.

A. No colour at all. Simplest, survives every terminal and every pipe, and nothing can regress into
   colour-dependent meaning.
B. Colour as strictly redundant emphasis, auto-disabled when output is not a terminal and when a
   no-colour environment variable is set. Nothing means anything by colour alone.
C. Colour as in B, plus an explicit flag to force it on or off.
X. Other (please specify)

[Answer]: C

## Q4. What terminal width does the output assume?

Carried forward unresolved from the concept sketches. The comparison table as sketched needs about
70 columns; the governed answer's footnoted prose is the longest text in the output, and requirement
NFR14's 80-column guarantee covers only the table.

A. Assume 80 columns and wrap prose to it; the table is built to fit. Document the assumption.
B. Detect the terminal width and adapt: wrap prose to the actual width, and fall back to a stacked
   key-and-value layout for the comparison table below 70 columns.
C. Assume 80 columns for everything and let narrower terminals wrap however they wrap, accepting
   that the table may look broken below 70.
X. Other (please specify)

[Answer]: A

## Q5. What status vocabulary do the checks use?

The concept sketches use `PASS` and `FAIL`. With the distribution line no longer a verdict, and
three exit statuses rather than two, the vocabulary needs to be settled once so it is used
consistently rather than invented per call site.

A. Three tokens: `PASS`, `FAIL`, and `REPORTED` for the measurement that carries no verdict. Fixed
   width, always words, never symbols.
B. Four: add `SKIPPED` for a check that could not run — for example the governed-answer checks in a
   model-free run — so an absent check is visibly absent rather than silently missing.
C. Whatever reads best per line; a fixed vocabulary is over-engineering for one command's output.
X. Other (please specify)

[Answer]: B

## Q6. How do the progress lines behave?

The confirmed design has per-stage progress lines plus a counter for the twenty-plus ungoverned
runs. How they update matters: a carriage-return-updating counter looks good live and produces
unreadable noise in a log file or a pasted transcript.

A. Append-only, one line per event, no cursor tricks. Identical live and piped, and safe for a
   screen reader; the ungoverned counter prints one line per run rather than updating in place.
B. Update in place when attached to a terminal, append-only when piped. Best of both, at the cost of
   two code paths and two things to test.
C. Update in place always. Cleanest live output, worst logs.
X. Other (please specify)

[Answer]: B

## Q7. What accessibility standard applies to a terminal artifact?

The web accessibility guidelines the design discipline usually reaches for are written for browsers
and do not translate — there is no focus order, no landmark regions, no contrast ratio to compute.
The designer's review noted that no non-functional requirement covers the three properties the
concept sketches actually rely on. This stage produces the accessibility checklist, so the standard
needs stating.

A. State the three properties explicitly as this project's accessibility bar, and check them:
   meaning never carried by colour or position alone; every visual element that conveys information
   has a text equivalent in the same output; section boundaries are text a screen reader announces.
   Cite the web guidelines as inspiration rather than as the applicable standard.
B. Claim conformance to the web guidelines' AA level and map each criterion across as best it fits.
C. No accessibility section; a command-line tool's output is plain text and therefore accessible by
   construction.
X. Other (please specify)

[Answer]: A (first answered C; conductor surfaced the collision with the stage's required accessibility-checklist artifact, with the recorded reasoning that a character-bar histogram has no read-aloud equivalent, and with Q3's decision to add colour; human then chose to state the three properties as the bar)

## Consolidated Summary Confirmation

Summary of confirmed answers:

- The distribution line carries a distinct `REPORTED` token in the same column as the other checks,
  with expected and observed side by side, so it aligns with them but is visibly not a verdict. This
  is the correction this stage owed: the concept sketches printed `PASS` on it, which FR8.6 forbids.
  [Q1]
- A final one-line verdict is always printed last, naming the outcome in words, so a reader who does
  not check the shell's exit code still knows which of the three statuses happened. [Q2]
- Colour is used as strictly redundant emphasis, auto-disabled when output is not a terminal or when
  a no-colour environment variable is set, plus an explicit flag to force it on or off. Nothing means
  anything by colour alone. [Q3]
- The output assumes 80 columns and wraps prose to it; the comparison table is built to fit. The
  assumption is documented. [Q4]
- Four status tokens, fixed width and always words: `PASS`, `FAIL`, `REPORTED` for the measurement
  carrying no verdict, and `SKIPPED` so a check that could not run is visibly absent rather than
  silently missing. [Q5]
- Progress updates in place when attached to a terminal and appends when piped. [Q6]
- Accessibility is stated as three checkable properties rather than a web-standard mapping: meaning
  never carried by colour or position alone; every visual element conveying information has a text
  equivalent in the same output; section boundaries are text a screen reader announces. The web
  guidelines are cited as inspiration, not as the applicable standard. [Q7]

Consequence recorded rather than discovered later: Q3 and Q6 together mean the runner behaves
differently piped than live, from one terminal-detection decision. That is two output paths to test,
and the three accessibility properties must hold on both.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
