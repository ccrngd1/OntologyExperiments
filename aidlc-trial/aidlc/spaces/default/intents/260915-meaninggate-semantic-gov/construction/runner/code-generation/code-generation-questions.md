# Code Generation Questions — unit `runner`

## Plan Approval

The plan is in `./code-generation-plan.md`, with its embedded Testing Contract, and the test
instructions are in `./unit-test-instructions.md`.

**Loop-back 4, amended.** You approved Phase 19 (steps 166–176) on 2026-10-20. It ran and stopped for your commit:
- 964 tests pass, and lint and types are clean.
- The governed prompt digest and `question.py` are untouched.
- The 20 real answers, unlabelled, still yield no rate.
- A labelled answer yields exactly its labelled figure.

**What the amendment adds: step 177.** You chose "Lines first then commit" on 2026-10-21, and that edit to the plan
reopens approval. Nine of run 6's 18 answers end mid-sentence, so the two declared lines must open the final answer
rather than close it:
- `DECLARED_ANSWER_INSTRUCTION` asks the agent to begin with `Rate: …` and `Dollar exposure: …`, then explain, and
  still end with the `Root cause:` sentence.
- The extractor needs no change.
- The ungoverned digest moves once more, within the same uncommitted re-pin. The governed digest must not move.

**The new tests:**
- Each truncated run-6 answer with the lines prepended yields its figure.
- The same answer with the lines appended and then cut at its recorded length yields none. This is the failure the
  amendment prevents.

**Not in scope, and left to you as options:**
- raising the 2,048-token output cap, which both harnesses share;
- recording the stop reason.

Then the suite, lint and types, and **STOP for your commit**. After that come the nine reviews and live run 7.

[Approval Fingerprint]: sha256:v3:892d80b153a0fd670b89804258affe7e8080e349ee6d73a4017111615a3c7604
[Planned Source]: 77c2e03be328c4dc48b32c51d3679f54d0caddbf3c152d2982bcfc2befc4f64c

- "Approve Plan" — proceed to code generation
- "Request Changes" — revise the plan

[Answer]: Approve Plan
