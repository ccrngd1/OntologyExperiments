# MeaningGate x2: the original build vs the AI-DLC trial

Written 2026-11-14. Read-only comparison: no venv, no install, nothing from `aidlc-trial/` executed.

- **A** = `meaninggate/`: the original build, Sep 14-15 2026. About 2,000 lines of Python.
- **B** = `aidlc-trial/`: the AI-DLC 2.9.0 build, Sep 15 to Oct 21 2026. 22.7k lines of app code, 38k lines of tests, an 11 MB workflow record.

## 0. They come from the same spec

B was built from A's inputs. `aidlc/spaces/default/knowledge/documents/requirements.md` is A's 2026-09-14 requirements doc with only its paths localised. `buildPlan.md` is A's build plan, and A's background and concept notes came along too. B's `meaninggate/verification/reference_six_denial_rates.py` is A's de-risking spike (seed 42), pinned by digest. The AI-DLC intent was opened on 2026-09-15, the day A finished.

So this is a natural experiment: **one spec, two build processes.** A is fast, shipped, and verified weakly. B is rigorous and slow, and its final live run failed. Most of what follows comes from that.

## 1. What each models

| | A | B |
|---|---|---|
| TBox | `payor.ttl`: 17 classes. `AdjudicationOutcome` has the subclasses Denial, Rejection, Paid and PatientResponsibility. CARC families are classes (auth 197/198/199, clinical 96/16, contractual 45). Also Member, Coverage, MedicalPolicy. Properties have domain and range. | `model.py`, built in Python: 9 flat classes and one subclass axiom, `DenialClass ⊑ ClaimLineClass`. Denial ⊥ Rejection is asserted in both directions. The CARC taxonomy is data: instances carrying a `semanticRole` literal and a parent family. There are 4 terminology mappings. **PatientResponsibility is not a class**, only the literal group code "PR". |
| ABox | Loaded from DuckDB warehouse rows (about 48k triples). A line `hasOutcome` an outcome node. | Materialised from the generator's records (one entry point). It holds the facts the warehouse deliberately lacks: provider → parent health system, each health system's auth-request expectation, notification-cohort membership, the contract notice term, and policy documents with body text and section ids. |
| Root cause in the graph? | **No.** `graph.py` prints "HS-14 omitted from cohort NC-2026-03" and "UM-RAD-2026, MP-RAD-114 §4.2, contract §7.3" as hard-coded strings. The "absence" it computes is "health systems with CARC-197 denials minus health systems with any auth request". | **Yes.** It computes expected minus submitted *for this cohort*, and returns an `AbsenceFinding` that carries the path that established it. A citation resolves to a document, a section and a quoted span, and a test asserts that the span appears in the body. |

A has the better TBox. B has the better ABox: it is the one that puts its headline conclusion into the graph.

## 2. How the ontology is represented and validated

- **A:** 3 SHACL shapes, inference `none`, returning a bool and a text report. Two shapes use `sh:property`, so pyshacl reports a blank-node source shape and the violation can't be named. The violations are 2 hand-added triples. The third rule (service date outside coverage) was skipped "for simplicity". **The PR shape can't fire on real data.** The loader's `elif` order types a PR-group, status-4 line as Denial only, so the shape catches only the hand-injected doubly-typed node. Denial ⊥ Rejection is declared, but nothing checks it.
- **B:** 4 *named node-level* shapes, so every violation is named. The coverage-span relationship rule uses `sh:sparql`. The gate has three outcomes, Conformant, NonConformant and ValidationError, and catches only narrow exception types, so a broken shapes file can't pass as a caught violation. The generator injects each violation alone, with a clean control. That control is what caught an inverted shape flagging 2,000 of 2,000 clean claims. The gate takes about 148 s at 20k claims.
- **Neither one does OWL reasoning on the app path.** In B, `owlrl` is pinned only for a negative test.

### Finding: B's owlrl claim is wrong (reproduced)

`model.py`, `shapes.ttl` and test 24 (`test_owlrl_does_not_detect_the_disjointness_violation`) all say that owlrl does not detect the disjointness violation. The evidence is that the closure produced 0 `rdf:type owl:Nothing` triples. I re-ran their exact case with owlrl 7.6.2 and rdflib 7.6.0, the versions they pin, from an existing install; nothing new was installed.

- Triples before and after: 5 → 126, matching their measurement.
- `owl:Nothing` triples: 0, also matching.
- **But owlrl DID flag it.** Rule `cax-dw` emits an `err:ErrorMessage`: "Disjoint classes …DenialClass and …RejectionClass have a common individual …LN000DOUBLYTYPED". owlrl reports inconsistencies that way, not as `owl:Nothing`.

The true statement is narrower: *pyshacl's `inference='owlrl'` ignores owlrl's inconsistency report.* Keeping the SHACL shape is still the right call, because it gives named results and one mechanism. But the stated reason is false, and test 24 asserts less than its docstring claims. This is a "measured against the wrong observable" error.

## 3. Where the LLM sits, and where it is kept out

- **Both:** the six-rate computation is LLM-free, and both sides use the same model.
- **A:** litellm. The governed side has 3 tools. `metric_name`, `starting_point` and `policy_type` are enums, but **`filter_state` and `keyword` are free text**. The answer is free prose, with up to 15 turns. **No temperature is set**, so both sides run at the provider default and nothing records it per call.
- **B:** boto3. The governed side has 4 tools, every parameter an enum, and one coercion site where a bad value goes back to the model as a tool result. The *harness* assigns the citation markers, and the model copies presented strings; it never formats, rounds or computes. There are no derived figures. The ungoverned side has `run_query` and `describe_schema` on a read-only, locked DuckDB connection that is probed at construction, and the model's SQL runs verbatim at one site, with no retry-until-success. Temperature is explicit (or `unset` for Opus 5.5 / Sonnet 5) and recorded on every iteration.

## 4. How each verifies itself

- **A:** `eval/verify.py` extracts figures from prose with regexes and compares them at 1% / 5% tolerance. It takes "the largest dollar figure in the text" as the exposure, and checks keyword presence for HS-14, notification gap and policy id. **A wrong answer using the right words passes.** The blog's "diff_count=0" rests on this. The ungoverned check is stdev > 0.5.
- **B:** the V1 output gate runs 5 fatal checks:
  1. every figure has a marker;
  2. every marker resolves;
  3. every claim carries four-part provenance;
  4. the root cause and the policy citation are in the same sentence;
  5. each figure *equals* its tool-presented string.

  VC-1 is an exact diff against the generator's manifest, whose eligibility rules are implemented twice on purpose to act as an independent oracle. VC-2 checks that the claim sets of 3 runs are identical. Beyond that: the reference is pinned by digest, a CI gate runs in a fresh clone, there are 1,020 tests, and a 49-question refusal evaluation. The known limits are printed in the output itself.

## 5. What each set out to prove, and what it showed

- **A:** a 2.6x spread (8.0 → 20.7%). Ungoverned (Sonnet 4.6, default temperature): "19 of 20 distinct rate-sets, 5.7-48.6%". Each answer listed 2 to 16 rates while it explored. The governed side cited policy. Blog-ready.
- **B:** the same thesis, made falsifiable: the run exits 2 if no contrast appears.
  - **Run 6 (Opus 5.5):** governed passed VC-1 with 0 diffs (12.6%, $2.1M, HS0007), and the six rates spread 3.62x. **The ungoverned answers converged:**
    - 10/20 declared about 17.3%;
    - 2 declared 23.8%;
    - 4 declined to give a rate;
    - 2 hit the turn ceiling.

    The extractor needs exactly one percentage in the prose, so it read none of them, and the run exited 2 on that bug.
  - **Run 7 (final, 2026-10-21):** refused at governed answer 2 of 3, because check 4 rejected a root cause split across two sentences. The run was "FAILED, accepted by the human", with 4 loop-backs against a bound of 3.

## 6. What each could borrow from the other (the point of this doc)

### A ← B (most valuable first)
1. **Put the root cause in the graph.** Materialise the cohort, the expectation, submitted-for-cohort, and the policy body and sections as triples. Compute the absence for *this* cohort, return a finding with its path, and quote a span that is checked against the body. Today A's headline inference is partly print statements.
2. **Replace the regex verifier with harness-assigned markers and exact equality** to the tool-presented strings. This is the single biggest credibility gap.
3. **Make every governed parameter an enum** (`filter_state`, `keyword`).
4. **Fix the shapes:**
   - make them node-level, so violations are named;
   - add the coverage-span `sh:sparql` rule;
   - have the PR shape test the line's group code and status, so it fires on data;
   - add a clean control, and inject each violation alone.
5. **Pin the temperature and record model and temperature per call, then re-score before publishing "a different number every time".** A's metric is distinct *rate-sets* (exploration prose). B's is the *declared* rate, and on Opus 5.5 that converged. Different models, so this isn't a refutation, but the headline is at risk. B's framing is stronger anyway: the ungoverned agent picks a wrong-but-defensible definition *consistently* (17.3% vs 12.6%). That is "a definition, not noise".
6. **Record the expectation before the run, and exit 2 if there's no contrast.**

### B ← A
1. **The TBox.** Make the outcome a node with sibling outcome classes, instead of `DenialClass ⊑ ClaimLineClass` (which says a denial *is* a line). In B, "PR is not a denial" lives only in a shape over literal codes. A states it in the ontology. Add **PatientResponsibility ⊥ Denial** to both projects: neither has it, though A's shape message claims it does.
2. **The business question.** A asked "imaging denials *spiked in Ohio last quarter*: why, and what is it costing?". B narrowed it on purpose (review finding F3) because V1 can't verify a scope claim made in prose. Bring the scope back as enumerated metric dimensions (state, period), so the scope becomes a provenance part instead of prose.
3. **End-to-end first, then harden.** A had a live contrast in 2 days. B has 1,020 green tests and no complete passing live run, and gate revisions 4-11 were mostly prose typography: sentence boundaries, markup around figures, ordinals. *My suggestion, not something A did:* have the model submit a structured answer (claims that reference markers) through a final tool, and render the prose deterministically. V1 would then check data, not sentences. That ends the gate churn, and it fixes the ungoverned extractor the same way ("declared answer lines", loop-back 4, untested live).
4. **owlrl:** drop it, or use its `cax-dw` error report as a second, independent detector beside the shape. Either way, correct the docstrings and test 24.

### Both
"Ontology is load-bearing" is true of the *RDF graph plus SHACL*. In both projects the OWL vocabulary is declarative only. Say exactly that in any write-up.
