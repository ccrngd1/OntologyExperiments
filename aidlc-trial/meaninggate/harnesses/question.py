"""The canonical question, defined once and read by both harnesses (`BR3.1`, `BR3.2`).

BYTE FOR BYTE THE SAME ON BOTH SIDES (`FR7.5`, `AC8.1.4`). Neither harness may
template or decorate this text; each places it verbatim into its prompt. If the two
strings differed in any byte, a divergence in the answers would not be attributable
to semantics.

BUSINESS LANGUAGE, NAMING NO COLUMN (`Q4`, answer A, and `VC-7`). It names the metric
in domain terms and names no warehouse column, table or code value. If it did, the
ambiguity would have moved out of the schema and into the prompt, and the ungoverned
failure would be manufactured by the question - which `VC-7` forbids. Check 58
asserts that none of the seventeen column names occurs in it.

THE WORDING WAS CHANGED FROM THE APPROVED MOCKUP, BY HUMAN DECISION AT CODE-GENERATION
REVIEW ITERATION 1 (finding F3). The mockup asked "Our outpatient imaging denials
spiked in Ohio last quarter. Why, and what is it costing us?". No harness can
express a state or a period: the generated world has no state dimension, and U5's
typed metric request has no period field. The governed side would then have
presented a figure computed over the whole world and the whole period as if it
answered "Ohio, last quarter", and `V1` cannot detect a scope claim made in prose.
The question now asks only for what the data can compute.

The response-format line is shared for the same reason as the question: both agents
are asked to label their causal conclusion the same way, so neither is helped.
"""

from __future__ import annotations

#: The one canonical question (`BR3.1`). Read, never rebuilt.
CANONICAL_QUESTION = (
    "What is our first-pass line denial rate for outpatient imaging, what is the "
    "allowed-dollar exposure, and what is the root cause?"
)

#: The label both agents are asked to put in front of their causal conclusion.
ROOT_CAUSE_LABEL = "Root cause:"

#: The answer-format instruction both harnesses append after the question.
ANSWER_FORMAT_INSTRUCTION = (
    "State the rate you found, what it is costing, and end with one sentence "
    f"beginning '{ROOT_CAUSE_LABEL}'."
)
