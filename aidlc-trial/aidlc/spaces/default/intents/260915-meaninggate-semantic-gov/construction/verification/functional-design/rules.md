# Business Rules — unit `verification`

Eleven groups. `BR1` covers correctness against the manifest (`VC-1`), `BR2` run-to-run identity (`VC-2`),
`BR3` the validation gate as a verification check (`VC-4`), `BR4` the six-rate shape check (`VC-3`),
`BR5` the run record's integrity, and `BR6` the ungoverned distribution (`VC-5`, `NFR7`). `BR7` covers
the scored evaluation results (`C14`), `BR8` the reference implementation and its pin (`US9.5`), `BR9`
the package-wide structural constraints (`US9.2`, `US9.3`), `BR10` the negative-control register
(`US9.4`), and `BR11` the report handed to U9 (`C15`).

Six rules depended on open questions. All were answered on 2026-09-28 with the recommended option
(`functional-design-questions.md`, `Q1`–`Q8`). Each such rule now cites its decision as "Decided Q<n>".

Two words are used exactly. A **row** is one `CheckResult` in the runtime report that U9 renders. A
**suite check** is an assertion in the default `pytest` run. Every row has a suite check behind it, but
not every suite check is a row.

```yaml
rules:

  # ------------------------------------------------------------ BR1: correctness against the manifest

  - id: BR1.1
    statement: >
      The manifest is read through U3's reader, which is given the complete list of definitions about
      to be verified. Absence, a parse failure, a schema_version mismatch, an incomplete definition
      set and an internally inconsistent value are all fatal.
    category: validation
    applies_to: SelfVerificationSuite reading C4
    trigger: Start of every verification
    logic: >
      IF U3's reader raises any of its five typed errors, THEN verification stops and the error
      propagates to U9 unchanged, naming the file and the cause. It is never caught and turned into a
      row. The expected-definitions list is this unit's own spelling of the six names plus
      dollars_at_risk where the manifest carries it, and is never read from the manifest itself.
    violation_behaviour: >
      Fatal (C4 read-failure policy). A stale oracle that parses cleanly is the realistic failure, and
      only the completeness check catches it.
    source: C4, FR1.4, NFR3

  - id: BR1.2
    statement: >
      This unit reads the generator-emitted manifest and never produces, recomputes, rewrites or
      supplements it.
    category: constraint
    applies_to: every module of meaninggate/verification/
    trigger: Suite check over this unit's source
    logic: >
      IF any verification module imports U3's manifest accumulator, writer or serializer, or calls
      the generator to obtain a manifest, THEN the zero diff compares a path against itself.
    violation_behaviour: >
      The suite check fails. The manifest's own independence from the warehouse and the semantic layer
      is U3's property and U3's tests. This rule stops the verifier from becoming a second source of
      truth.
    source: AC3.1.2, FR1.5, VC-1, team.md Testing Posture

  - id: BR1.3
    statement: >
      The governed claim path is evaluated without a model. U5's executor computes
      first_pass_line_denial_rate 4.2, dollars_at_risk and the six denial-rate definitions over this
      run's warehouse and graph. U4's traversal concludes from absence for the bound governed cohort and
      resolves the governed policy citation.
    category: calculation
    applies_to: GovernedClaimPathEvaluation
    trigger: Every verification, on both paths
    logic: >
      IF the verification needs a governed value, THEN it comes from a U5 record or a U4 result
      produced here, not from prose, and no model client is constructed. Each evaluation opens its
      queries afresh through the executor, so repeated evaluations are separate executions against the
      engine.
    violation_behaviour: >
      An ExecutionError or TraversalError propagates as fatal. A metric over an empty population is
      an explicit undefined, which the comparing row reports as FAIL naming the metric, never as zero.
    source: AC3.2.4, AC1.1.5, FR4.1, FR4.5, NFR8, C9, C11

  - id: BR1.4
    statement: >
      The four answer fields are compared exactly. Root cause and accountable party are compared by
      identity. Decided Q2 (2026-09-28).
    category: validation
    applies_to: governed_answer_matches_ground_truth_manifest, governed_claim_path_matches_ground_truth_manifest
    trigger: Every verification
    logic: >
      Denial rate. The governed record's numerator and denominator equal, as integers, those the
      manifest records for first_pass_line_denial_rate. repr of its unrounded_value equals the
      manifest's governed_denial_rate string character for character. If the integers and the string
      disagree, the integers win and the field fails.
      Dollar figure. The dollars_at_risk record's amount_minor_units equals dollars_at_risk as an
      integer.
      Root cause. An absence finding exists, and its expected_relation value equals the manifest's
      root_cause_relation.
      Accountable party. The finding's accountable_party equals the manifest's
      accountable_party_identifier.
      A null finding, or an undefined record, is a difference.
    violation_behaviour: >
      Any difference fails the row. The two identity fields are an additive C4 amendment written by U3
      (Q2 option A). A drift guard asserts that U3's relation literal equals U4's ExpectedRelation
      member. Measured basis: the manifest's root-cause sentence and name are not string-equal to the
      traversal's sentence and identifier at seeds 3, 7 and 42, though they denote the same health
      system.
    source: AC3.1.1, FR1.4, FR8.1, NFR3, VC-1, C4, C11, Q2

  - id: BR1.5
    statement: >
      On a full run, every claim of every governed answer must be bound to a verified record by its
      full four-part provenance. A manifest field counts as compared only when a bound claim states it.
    category: validation
    applies_to: governed_answer_matches_ground_truth_manifest
    trigger: Full run, for each governed answer
    logic: >
      IF a claim's ClaimProvenance is not among the verified provenances that the model-free
      evaluation built (numeric claim takes its record's four parts; absence claim takes the finding's
      path with the governed record's other three; policy claim takes the citation with the governed
      record's other three), THEN the claim is unverified.
      A field is compared for an answer only if a claim of that answer is bound to the record or
      finding carrying it. A field no claim states is reported as "not stated by the governed answer"
      and is not compared.
      No answer at all is itself a difference.
    violation_behaviour: >
      An unverified claim fails the row and is named by its marker. An unstated field lowers the
      compared count, and BR1.6 then fails the row. This check compares records against the
      manifest. U6's gate check 5 has already bound each marked figure to its record's presented
      string, so the prose is never re-read here.
    source: AC3.1.1, FR8.1, VC-1, VC-6, C16, harnesses security design (the claim-to-record split)

  - id: BR1.6
    statement: >
      Every top-level manifest field is accounted for, either as compared or as recorded envelope, and
      the accounted count equals the manifest's own field_count. Decided Q3 (2026-09-28).
    category: validation
    applies_to: ManifestFieldAccounting, governed_answer_matches_ground_truth_manifest, governed_claim_path_matches_ground_truth_manifest
    trigger: Every verification
    logic: >
      Compared fields: governed_denial_rate, dollars_at_risk, root_cause_relation and
      accountable_party_identifier (BR1.4, the four answer fields); definitions (BR1.8); seed and
      generator_parameters' claim_count (compared with the run's generation request).
      Envelope, each with its recorded reason: schema_version (checked on read), field_count (must
      equal the key count), counts and generated_at_logical_time (not truth claims about the answer),
      root_cause and accountable_party (display text of the two identity fields), and
      manifest_identifier (provenance of the manifest itself; U3 writes it per NFR-requirements Q2,
      making 14 top-level fields).
      IF any present field is neither compared nor envelope, OR the accounted count differs from
      field_count, OR fewer than four answer fields were compared, THEN fail.
    violation_behaviour: >
      Fails the row, naming each unaccounted field. The detail prints "4 of 4 answer fields compared"
      and "N of N manifest fields accounted for". A comparison whose scope silently shrinks is the
      tautology AC3.1.1 was rewritten to close. Consequence: a live governed answer that states no
      dollar figure compares 3 of 4 answer fields and fails.
    source: AC3.1.1, C4, Q3

  - id: BR1.7
    statement: >
      A comparing row reports every field on its own labelled line, and its first detail line names
      what was compared against what.
    category: policy
    applies_to: every comparing row
    trigger: Assembling the row
    logic: >
      Each field gets one line with its expected and observed values, and fields that agreed are
      included. The count of fields compared is stated. The first line names both sides, for example
      "governed claim path (U5 records, U4 traversal) vs ground-truth manifest (U3, emitted during
      generation)". Any non-zero difference makes the row FAIL.
    violation_behaviour: >
      A bare verdict with no detail satisfies AC3.1.4 nowhere and is refused by BR11.2.
    source: AC3.1.1, AC3.1.4, AC3.4.1, FR9.7, interaction-spec CheckRow

  - id: BR1.8
    statement: >
      Each of the six definitions matches the manifest exactly, with no tolerance, on its own row
      separate from the shape check.
    category: validation
    applies_to: six_definitions_match_ground_truth_manifest_exactly
    trigger: Every verification
    logic: >
      For each definition, the numerator and denominator are equal as integers. repr of the record's
      unrounded_value equals the manifest string. An undefined value requires both sides undefined
      with matching reasons. Definition names are matched by this unit's own spelling of U5's six
      names, never by position.
    violation_behaviour: >
      Fails the row, naming each definition and field that differed. The detail states
      "N of 6 numerators and denominators match exactly". This is the correctness oracle. The band in
      BR4 is never a substitute for it.
    source: FR4.1, NFR3, VC-1, C4 canonical comparison, ADR-017

  - id: BR1.9
    statement: >
      The verifier's correctness rows are proved able to fail. A deliberately wrong metric definition
      substituted into the governed path makes them fail with a non-zero difference.
    category: constraint
    applies_to: suite check (negative control for BR1.4, BR1.8)
    trigger: Default test run
    logic: >
      A registry holding one mutated definition (a changed exclusion that alters at least one line's
      eligibility) is handed to a real executor over a small world. This unit's verifier runs against
      the unmutated manifest. Its governed-rate or six-definition row must be FAIL with a non-zero
      difference. A mutation that changes no outcome makes the control fail loudly rather than pass.
    violation_behaviour: >
      Without this, the zero diff is unproven. The subject under test is THIS unit's verifier. U5's
      own check 3 proves U5's test can fail, and is registered rather than duplicated (BR10).
    source: AC3.1.3, FR8.7, US9.4, team.md Testing Posture

  # ------------------------------------------------------------ BR2: run-to-run identity

  - id: BR2.1
    statement: >
      A governed answer's claim set is compared as a ClaimSetSignature: the sorted multiset of its
      claims' four-part provenance. Claim text, markers and prose are never part of it.
    category: calculation
    applies_to: ClaimSetSignature
    trigger: Any identity comparison
    logic: >
      Signature equals the sorted tuple of (metric_version, graph_path_identifier,
      policy_citation_identifier, lineage_identifier), one per claim. The values behind a claim follow
      from its provenance: U6's gate check 5 binds each figure to its record, and BR1.5 binds each
      record to the manifest.
    violation_behaviour: >
      Comparing claim_text would re-assert prose identity, which user stories Q7 narrowed away. At the
      temperature NFR7 needs, wording varies while governance does not.
    source: AC3.2.2, NFR2 as reworded by Q7, VC-2, C16

  - id: BR2.2
    statement: >
      A full run needs three governed answers to compare. Fewer is a failure reported with what the
      record shows, never a precondition error.
    category: validation
    applies_to: governed_claim_set_reproducible_across_runs
    trigger: Full run
    logic: >
      IF fewer than three governed answers were handed over, THEN the row is FAIL. Its detail states
      how many answers exist, and how many governed iterations the run record holds as answered and as
      error. The error iterations include those the harness appends itself before raising on a gate
      rejection, the turn ceiling, an ExecutionError or a TraversalError. They are counted and named,
      never dropped.
    violation_behaviour: >
      A failed governed run is an error outcome and stays visible, so U6's obligation 4 reaches the
      report. Two answers that agree prove nothing about three.
    source: AC3.2.1, FR8.2, FR8.5, VC-2, C6

  - id: BR2.3
    statement: >
      On a full run, the three governed answers' claim-set signatures are identical, or the row fails.
    category: validation
    applies_to: governed_claim_set_reproducible_across_runs
    trigger: Full run, three answers present
    logic: >
      IF any two signatures differ, THEN FAIL, naming the differing provenances and the answers that
      hold them. Otherwise PASS with "3 of 3 governed runs produced an identical claim set".
    violation_behaviour: Fails the run (exit 1 through U9).
    source: AC3.2.2, FR8.2, NFR2, VC-2

  - id: BR2.4
    statement: >
      Prose identity across the three governed runs is a REPORTED observation computed only from
      prose_rendering_digest, never from answer_value.
    category: policy
    applies_to: governed_prose_identity_across_runs
    trigger: Full run
    logic: >
      Observed is the count of distinct prose_rendering_digest values among the answers, with
      "claim sets identical" or "claim sets differ" taken from BR2.3. Expected is "not asserted". The
      state is REPORTED, and SKIPPED on model_free.
    violation_behaviour: >
      Never PASS or FAIL and never counted in failed_count. The run record's answer_value holds the
      model's verbatim prose with tool-order markers, while the digest covers the rendered prose and
      its reference block, so comparing answer_value would report a difference governance did not make
      (harnesses review N5).
    source: AC3.2.6, Q7, VC-2, harnesses code-generation review-02 N5

  - id: BR2.5
    statement: >
      The governed claim path is evaluated three times with no model, and the three evaluations are
      identical in every field of every record and finding. This is both a row on a model-free run and
      a default-suite check.
    category: validation
    applies_to: governed_claim_path_reproducible_across_evaluations
    trigger: Model-free run, and the default test run
    logic: >
      Three evaluations under BR1.3 must produce equal records (values, integers, versions, lineage,
      graph paths, citations, identifiers) and equal findings. Each evaluation re-executes against the
      engine, so the comparison detects row-order instability, which the engine shows within one
      process (21 orderings in 30 runs measured). It is not one expression compared with itself.
    violation_behaviour: >
      FAIL, naming the first differing field. Without this suite check VC-2 has no home in the default
      command, because AC3.2.1 and AC3.2.2 need credentials.
    source: AC3.2.4, NFR2, NFR8, VC-2, project.md ORDER BY rule

  - id: BR2.6
    statement: >
      Two separate invocations at the same seed produce the same governed claim-path signature. This
      is asserted across two fresh interpreters, with a different-seed control.
    category: validation
    applies_to: suite check
    trigger: Default test run
    logic: >
      Two subprocesses each build the same small world, evaluate the claim path and print its
      canonical signature text. The two outputs must be byte-identical. A third subprocess at a
      different seed must print a different text, or the comparison proves nothing. Each subprocess
      derives GovernedClaimPathHandles, the governed cohort identifier included, from its own generated
      world, never from a fixed value, so the different-seed control cannot pass through a shared
      constant.
    violation_behaviour: >
      Fails the suite. A same-process comparison is the tautology the project's testing correction
      forbids, and the comparison table's "Reproducible?" row promises exactly this across invocations.
    source: AC3.2.7, NFR2, TC-7, project.md Testing Posture

  - id: BR2.7
    statement: >
      A live, marker-gated check runs three live governed answers. It asserts that their run record is
      well-formed and complete and that their three claim-set signatures agree. Decided Q6 (2026-09-28).
    category: validation
    applies_to: suite check marked live_model
    trigger: The opt-in live command only
    logic: >
      The three C16 answers and their C6 record are read in the same process. BR5.2 and BR5.3 must
      pass, and the signatures under BR2.1 must be equal. The wording change owed to AC3.2.5, from
      "the recorded transcript" to "a live run's three governed answers", is recorded against User
      Stories. The transcript is not persisted by design (harnesses review N5).
    violation_behaviour: >
      Fails the live command only. It never runs in the default selection, which needs no model
      (NFR8).
    source: AC3.2.5, NFR8, Q6

  - id: BR2.8
    statement: >
      On a full run, every claim of every governed answer carries all four provenance parts, and every
      reference marker resolves to exactly one reference-block entry.
    category: validation
    applies_to: governed_claims_carry_four_part_provenance
    trigger: Full run
    logic: >
      IF any claim has an empty metric version, graph path, policy citation or lineage identifier, OR
      a marker resolves to zero or several entries, OR an entry is unreferenced, THEN FAIL. The row is
      SKIPPED on model_free, with the detail "no model access; the governed prose was not generated".
    violation_behaviour: >
      Fails the row, naming the claim. U6's gate enforces the same thing inside the harness. This row
      is VC-6 re-observed on the handed-over C16 object, where auditability is a test target rather
      than a claim.
    source: VC-6, NFR4, FR9.5, C16

  # ------------------------------------------------------------ BR3: the validation gate as a check

  - id: BR3.1
    statement: >
      The gate is run on three small generated worlds, each carrying exactly one seeded violation
      shape. Each is asserted independently: non-conformant, naming exactly its own shape.
    category: validation
    applies_to: validation_gate_rejects_each_seeded_violation
    trigger: Every verification
    logic: >
      For each ViolationShape, U3's injector builds a world carrying that shape alone at the small
      claim count AC3.3.4 prescribes. After materialisation, U4's gate must return outcome_kind
      NON_CONFORMANT, and its violated_shape_names must equal the set holding only that shape's name.
      Shapes are matched by value. The row passes only if all three do.
    violation_behaviour: >
      FAIL, listing each shape with its outcome. The detail names all three shapes, as AC3.3.1 to
      AC3.3.3 require. A single combined dirty world is never used, because it passes a gate that
      detects one shape of three.
    source: AC3.3.1, AC3.3.2, AC3.3.3, FR5.2, FR5.3, FR5.4, VC-4, C5, C10, team.md Testing Posture

  - id: BR3.2
    statement: A small clean generated world is accepted.
    category: validation
    applies_to: validation_gate_accepts_clean_data
    trigger: Every verification
    logic: IF the gate's outcome_kind on the clean world is not CONFORMANT, THEN FAIL, naming the shapes it reported.
    violation_behaviour: >
      FAIL. A gate that rejects everything passes BR3.1, so this row is what distinguishes a working
      gate from a stuck one.
    source: AC3.3.4, FR5.5, VC-4

  - id: BR3.3
    statement: >
      A validation error is its own FAIL row and is never read as a semantic rejection. The two
      gate rows then report SKIPPED.
    category: validation
    applies_to: validation_gate_could_not_run
    trigger: Any of the four gate runs returns VALIDATION_ERROR
    logic: >
      The branch is on outcome_kind, never on the type and never inside a try block. IF any gate run
      returns VALIDATION_ERROR, THEN emit validation_gate_could_not_run as FAIL with its error_cause
      and the sentence "This is a validation ERROR, not a semantic rejection. No conclusion about the
      data is available from this run", and set the other two gate rows to SKIPPED with the detail
      "the gate could not run". Anything the gate raises propagates as fatal.
    violation_behaviour: >
      FAIL. A gate that "fails" because its shapes will not parse must never look like VC-4 satisfied.
    source: AC3.3.5, FR5.6, C10, team.md Code Style (three gate outcomes)

  - id: BR3.4
    statement: >
      This unit's three gate rows are each proved able to fail with stub gates. The gate's own
      two-direction behaviour is U4's to test and is registered here, not duplicated.
    category: constraint
    applies_to: suite check (negative controls for BR3.1 to BR3.3)
    trigger: Default test run
    logic: >
      Four stub gates are used. One returns CONFORMANT on every world, so BR3.1 must FAIL. One names
      the wrong shape, so BR3.1 must FAIL. One returns NON_CONFORMANT on the clean world, so BR3.2
      must FAIL. One returns VALIDATION_ERROR, so BR3.3 must FAIL and the other two rows must be
      SKIPPED, never PASS.
    violation_behaviour: >
      Without these, a verifier that ignored the gate's outcome would pass while U4's tests stayed
      green.
    source: US9.4, FR8.7, AC9.4.1

  # ------------------------------------------------------------ BR4: the six-rate shape check

  - id: BR4.1
    statement: >
      Each of the six rates falls within plus or minus 1 percentage point of the pinned reference
      figure. Each rate is its own sub-result.
    category: validation
    applies_to: six_definitions_keep_reference_shape
    trigger: Every verification where BR4.4 applies
    logic: >
      The rate is 100 times the numerator over the denominator, as an exact rational. IF its absolute
      difference from the pinned decimal figure exceeds 1, THEN that sub-result fails. The boundary is
      inclusive and no float is compared at the edge. An undefined rate fails its sub-result.
    violation_behaviour: The row is FAIL when any sub-result fails, and each sub-result has its own detail line.
    source: FR4.2, NFR5, VC-3 as narrowed 2026-09-22, team.md Testing Posture

  - id: BR4.2
    statement: >
      The six rates are strictly descending in the reference order, asserted separately from the
      individual values.
    category: validation
    applies_to: six_definitions_keep_reference_shape
    trigger: Every verification where BR4.4 applies
    logic: >
      IF the rates, taken in PinnedReferenceOutput.descending_ordering, are not strictly decreasing,
      THEN the ordering sub-result fails. An undefined rate never sorts as zero; it fails the ordering.
    violation_behaviour: Ordering failure, reported on its own line.
    source: FR4.3, NFR5, AC7.1.9

  - id: BR4.3
    statement: >
      The spread ratio, highest rate over lowest, lies between 2.87 and 4.05 inclusive, asserted
      separately.
    category: validation
    applies_to: six_definitions_keep_reference_shape
    trigger: Every verification where BR4.4 applies
    logic: >
      The ratio is computed exactly from the integers. IF it lies outside the band, THEN the spread
      sub-result fails. The observed ratio is carried to two decimal places on the detail line, so U9
      prints it and never computes it.
    violation_behaviour: Spread failure, reported on its own line.
    source: AC1.1.3, AC7.1.9, FR4.3, NFR5

  - id: BR4.4
    statement: >
      The shape check is subordinate to the exact diff. It is evaluated only at the world size its band
      was calibrated for, and is SKIPPED, saying why, otherwise.
    category: policy
    applies_to: six_definitions_keep_reference_shape
    trigger: Every verification
    logic: >
      The band compares the generated world with the reference world, which are deliberately different
      (ADR-017), so it is never read as correctness. IF the run's claim count is not U3's default of
      20,000, THEN the row is SKIPPED with a detail naming that default and the reason. U3 measured 12
      of 40 seeds failing the band on sampling noise alone at 4,000 claims, and 0 of 60 at 20,000.
      The exact diff (BR1.8) still runs at any size.
    violation_behaviour: >
      A band applied where it measures noise would turn sampling variance into "the demo is broken".
    source: ADR-017, NFR5, team.md Testing Posture (the band subordinate to the exact diff)

  - id: BR4.5
    statement: >
      Each shape sub-result is proved able to fail against planted records: one rate shifted by
      2 points, one swapped adjacent pair, and a spread outside the band.
    category: constraint
    applies_to: suite check (negative controls for BR4.1 to BR4.3)
    trigger: Default test run
    logic: >
      Each planted set must fail exactly the sub-result it targets and no other. A swapped pair fails
      the ordering while every value stays inside its band.
    violation_behaviour: >
      A shape row that cannot fail is unproven. U5's parallel tests prove U5's assertions, and are
      registered rather than duplicated.
    source: US9.4, FR8.7, AC9.4.1

  # ------------------------------------------------------------ BR5: the run record's integrity

  - id: BR5.1
    statement: >
      On a full run, the run record is read through U2's store, and U2's read errors are fatal. A
      model-free run reads no record, and the record row is SKIPPED.
    category: validation
    applies_to: ungoverned_run_record_well_formed_and_complete
    trigger: Every verification
    logic: >
      On full_run, read run_record_path. An absent, malformed or version-mismatched file propagates
      as fatal. On model_free the row is SKIPPED, with the detail "no model access; no run record is
      written for a model-free run".
    violation_behaviour: >
      Fatal on full_run (C6 read-failure policy). This unit never parses C6 itself: the store owns the
      format (ADR-007).
    source: C6, FR8.4, VC-5, ADR-007

  - id: BR5.2
    statement: >
      Every iteration, and the completion record, belong to the header's run. Model and temperature
      match the header on every line.
    category: validation
    applies_to: ungoverned_run_record_well_formed_and_complete, refusal_evaluation_results_well_formed
    trigger: Any record read
    logic: >
      IF any iteration's run_record_identifier differs from the header's, THEN fail and count the
      foreign iterations. IF the completion's run_record_identifier differs, THEN fail. IF any
      iteration's model_identifier or temperature differs from the header's, THEN fail. U2's writer
      refuses such a line on append, but its reader does not check it.
    violation_behaviour: >
      FAIL. Five abandoned iterations plus a re-run read as one complete run through U2's reader,
      which is the gap U7's test E41 pins. This rule is the check U7 recorded as owed.
    source: C6, TC-5, refusal-evaluation Q10 and its owed-to-U8 table

  - id: BR5.3
    statement: >
      The record is complete, and the completion's iteration_count equals the iterations actually
      present.
    category: validation
    applies_to: ungoverned_run_record_well_formed_and_complete, refusal_evaluation_results_well_formed
    trigger: Any record read
    logic: >
      IF the completion record is absent, THEN fail with "the run did not end normally". U9 appends
      the completion before it invokes verification, and that ordering is owed by U9. IF
      completion.iteration_count differs from the number of iterations read, THEN fail and state both
      numbers.
    violation_behaviour: >
      FAIL. U2's reader reports a completed run whose declared count and actual lines disagree without
      complaint.
    source: C6, AC4.1.3, refusal-evaluation owed-to-U8 table

  - id: BR5.4
    statement: >
      U2's completed-run invariants apply, selected by command_name, and every violation is reported.
    category: validation
    applies_to: ungoverned_run_record_well_formed_and_complete
    trigger: A complete full-run record
    logic: >
      Call U2's completed_run_invariant_errors. Every string it returns becomes a detail line and fails
      the row. For a full run these are an iteration count equal to the expected 23, and at least 20
      ungoverned iterations, each a distinct call. The distinct provider-request identifiers are
      enforced by U2's reader and restated in the detail.
    violation_behaviour: >
      FAIL. The suite asserts that the artifact is well-formed and covers the required number of runs,
      which is VC-5's measurement half.
    source: VC-5, OC-1, FR8.3, FR8.4, NFR6, AC4.1.3

  - id: BR5.5
    statement: >
      This unit does not change U2's reader. U7's characterisation test E41 stays accurate, and its
      record shape is this unit's negative control.
    category: constraint
    applies_to: suite check (negative control for BR5.2, BR5.3)
    trigger: Default test run
    logic: >
      The E41 record is rebuilt in a temporary directory: an abandoned five-iteration scoring run,
      then a 45-iteration re-run onto the same file. This unit's check must FAIL on both counts (five
      foreign iterations, and 45 declared against 50 present). A single well-formed complete record
      must PASS.
    violation_behaviour: >
      If U2's reader is ever fixed, E41 inverts (U7's instruction), and this control still holds,
      because it tests this unit's check rather than the reader.
    source: refusal-evaluation code-summary, E41, US9.4

  # ------------------------------------------------------------ BR6: the ungoverned distribution

  - id: BR6.1
    statement: >
      The distribution is computed over ungoverned iterations only. Governed iterations, including the
      error iterations the governed harness appends itself, never enter it.
    category: calculation
    applies_to: DistributionObservation
    trigger: Full run
    logic: IF harness_kind is governed, THEN the iteration is excluded from every distribution count and statistic.
    violation_behaviour: >
      Mixing the two would put the governed answer inside the ungoverned spread. Governed iterations
      are reported through BR2.2 and BR5.
    source: FR8.3, FR8.6, C6, C15

  - id: BR6.2
    statement: >
      Every ungoverned iteration is exactly one of three outcomes: error, answered with one extracted
      rate, or answered with no single rate. None is dropped, each is counted, and retries stay visible.
    category: calculation
    applies_to: DistributionObservation
    trigger: Full run
    logic: >
      error_outcome_count counts outcome_kind error. rated_run_count counts answered iterations with an
      extracted rate. no_rate_stated_count counts answered iterations with none. Their sum is
      ungoverned_iteration_count. retry_attempt_total sums retry_attempts.
      distinct_provider_request_identifier_count is stated for the record line.
    violation_behaviour: >
      A failed call is an error outcome in the distribution, never retried away and never dropped.
      Discarding it biases the distribution in the demo's favour. An answer with no rate gets its own
      counted row, excluded from the statistics (harnesses decision Q3).
    source: FR8.5, AC2.2.5, AC2.2.7, VC-5, harnesses Q3, team.md Testing Posture

  - id: BR6.3
    statement: Rates are extracted only by U2's extract_rate over answer_value, the one extractor.
    category: constraint
    applies_to: DistributionObservation
    trigger: Full run
    logic: >
      IF a verification module extracts a figure by any other means, OR imports the ungoverned
      harness's own code, THEN the verifier's figure and the harness's are two measurements.
    violation_behaviour: >
      The suite check fails. One pure extractor means one figure recovered twice (harnesses rule 2.11).
    source: AC2.2.3, AC9.2.1, C15, harnesses functional design (the shared extractor)

  - id: BR6.4
    statement: >
      Range, median, spread and distinct-value count are computed over rated runs only, as exact
      decimals. With no rated runs they are undefined, with a reason, and never zero.
    category: calculation
    applies_to: DistributionObservation
    trigger: Full run
    logic: >
      Values are the extracted rates as exact decimals. Distinct means distinct exact value. Spread is
      highest minus lowest, in percentage points. Median is the middle value, or the mean of the two
      middle values. IF rated_run_count is 0, THEN the four statistics are null and
      statistics_undefined_reason is set.
    violation_behaviour: >
      A zero spread over no runs would read as a degenerate distribution: a finding produced by an
      absence of data.
    source: AC2.2.3, AC2.2.6, AC2.2.7, AC3.6.1, team.md Code Style (never a zero)

  - id: BR6.5
    statement: >
      The histogram has five equal-width numeric buckets, with even-integer percentage edges, over the
      observed range. A degenerate distribution has one bucket.
    category: calculation
    applies_to: DistributionObservation.histogram_buckets
    trigger: Full run with at least one rated run
    logic: >
      The lower edge is the largest even integer at or below the lowest value. The width is the
      smallest even integer at or above (highest minus lower edge) over 5, and at least 2. Buckets are
      half-open, and the last is closed. Labels read "a-b%". IF every rated value is identical, THEN a
      single bucket of width 2 holds them all, labelled by that value's even band.
    violation_behaviour: >
      Error and no-rate outcomes are never buckets. They sit outside the numeric axis and travel as
      counts that U9 always prints, even at zero. Checked against the mockup: 23.1 to 41.4 gives
      22-26% to 38-42%, and a degenerate 28.7 gives 28-30%.
    source: AC3.6.4, AC2.2.7, FR9.6, interaction-spec Histogram, mockups.md 6.3

  - id: BR6.6
    statement: >
      Variance attributable to engine row order is separated from model or semantic variance, never
      suppressed.
    category: calculation
    applies_to: DistributionObservation
    trigger: Full run
    logic: >
      distinct_authored_query_count is the number of distinct non-null authored_query_text values
      among answered ungoverned iterations. same_query_different_answer_count counts the rated
      iterations in any group that shares one query text and holds two or more distinct rates.
    violation_behaviour: >
      Without the split, the distribution conflates the thesis with engine noise. This may make the
      ungoverned result look less impressive, which is the correct direction of error.
    source: C6 query_attribution, C15, VC-7

  - id: BR6.7
    statement: >
      The expectation's numbers are NFR7's, recorded as literal constants before any run. No code path
      derives them from observed output.
    category: constraint
    applies_to: DistributionObservation.expected_distinct_value_count, expected_spread_points
    trigger: Suite check over this unit's source
    logic: >
      The two constants are literals (5 and 5.0). IF either is assigned from any expression that reads
      an observation, a record, or a function result, THEN the suite check fails.
    violation_behaviour: >
      The structural defence of VC-7: a band fitted after a disappointing run would rig the finding.
    source: AC3.6.6, NFR7, VC-7

  - id: BR6.8
    statement: >
      The distribution row is REPORTED. It is labelled a thesis expectation, carries expected and
      observed side by side, and is never PASS or FAIL. No single run is ever presented as the
      ungoverned result.
    category: policy
    applies_to: ungoverned_distribution_against_thesis_expectation
    trigger: Full run
    logic: >
      The name ends "(thesis expectation, not a check)". Expected reads ">=5 distinct, >=5pp spread".
      Observed gives the distinct count and spread, or "undefined" with its reason. The detail states
      "statistics computed over N of M". No accessor of this unit returns one iteration as the
      ungoverned answer.
    violation_behaviour: >
      A shortfall never increments failed_count and never yields exit 1. A well-behaved ungoverned
      agent is an honest negative result, not a red build.
    source: AC3.6.1, AC3.6.2, FR8.6, FR8.8, VC-5, mockups.md superseding note

  - id: BR6.9
    statement: >
      The thesis outcome is demonstrated, not_demonstrated or not_evaluated. It is separate from
      pass and fail.
    category: calculation
    applies_to: VerificationReport.thesis_outcome
    trigger: Every verification
    logic: >
      On full_run, the outcome is demonstrated IF the observed distinct count is at least 5 AND the
      observed spread is at least 5 points; otherwise, including when there are no rated runs, it is
      not_demonstrated. On model_free it is not_evaluated, and the distribution row is SKIPPED with the
      detail "no model access; no runs were made, so nothing was observed against the expectation".
    violation_behaviour: >
      U9 maps not_demonstrated to exit 2 unless a FAIL outranks it. A bool could not represent a
      model-free run, which is C15 amendment 2.
    source: AC3.6.5, AC3.6.3, AC3.4.5, NFR7, C15

  # ------------------------------------------------------------ BR7: the scored evaluation results

  - id: BR7.1
    statement: >
      An absent results file is the normal case, and the row reports SKIPPED, naming the opt-in
      command that would produce it.
    category: policy
    applies_to: refusal_evaluation_results_well_formed
    trigger: Every verification
    logic: IF refusal-evaluation-results.json is absent at scoring_results_path, THEN SKIPPED, and nothing else about it is checked.
    violation_behaviour: >
      Never FAIL and never fatal. A clean clone has no such file by design, and SKIPPED keeps an
      absent check visibly absent.
    source: C14 read policy, unit-of-work.md U8, interaction-spec StatusToken, AC3.4.4

  - id: BR7.2
    statement: >
      A present results file is read by this unit's own reader against its own literal copy of C14's
      fields. A structural defect is fatal.
    category: validation
    applies_to: EvaluationResultsReading
    trigger: The results file is present
    logic: >
      Fatal, naming the file and the defect, IF any of the following holds: it does not parse; its
      schema_version is not 1; its top-level keys are not exactly C14's eight; an entry's keys are not
      exactly C14's eight; any value is a JSON float; a field has the wrong type; an enumerated field
      holds a value outside expected_behaviour, observed, verdict or adversarial_kind's declared
      values.
    violation_behaviour: >
      Fatal (C14 read policy for a malformed file). U7's writer is atomic, so a malformed file is
      tampering or a crash, not a stale run.
    source: C14, project.md no-persisted-float rule

  - id: BR7.3
    statement: >
      C14's invariants hold on a present, well-formed file.
    category: validation
    applies_to: refusal_evaluation_results_well_formed
    trigger: The results file is present and well-formed
    logic: >
      The file must hold 45 to 55 entries; exactly one entry with correctness_scored true, whose
      rationale is not empty; at least one entry of each adversarial kind; and question identifiers
      that are all unique. Each violation is its own detail line.
    violation_behaviour: FAIL, naming each broken invariant.
    source: C14 invariants, FR11.1, FR11.3, FR11.4

  - id: BR7.4
    statement: >
      The results file's run_record_identifier must equal the scoring record header's. A mismatch, or
      an absent scoring record, is FAIL. Decided Q4 (2026-09-28).
    category: validation
    applies_to: refusal_evaluation_results_well_formed
    trigger: The results file is present
    logic: >
      IF the scoring record at scoring_record_path is absent, OR its header's identifier differs from
      the file's, THEN FAIL. The detail names both identifiers, or the missing file, and the remedy:
      move the stale results file aside, or re-run scoring. A committed fixture identifier copied to
      the runner's path cannot match a real scoring record, so it fails here too.
    violation_behaviour: >
      FAIL (Q4 option A). A scored set that cannot be traced to its run is the provenance failure VC-5
      forbids, and U9 would otherwise render it with a date and identifier nobody can check.
    source: C14, refusal-evaluation Q10, VC-5, Q4

  - id: BR7.5
    statement: >
      When the results file is present, the scoring record is held to BR5.2, BR5.3 and U2's scoring-run
      invariants, and it agrees with the file.
    category: validation
    applies_to: refusal_evaluation_results_well_formed
    trigger: The results file and its scoring record are both present
    logic: >
      Apply BR5.2 and BR5.3, and U2's scoring-run invariants: 45 to 55 governed iterations and none
      ungoverned. The number of scoring iterations must equal the number of entries, one per question.
      The file's seed must equal the header's seed. Its model_identifier and temperature must equal the
      header's.
    violation_behaviour: FAIL, naming each disagreement.
    source: C6, C14, refusal-evaluation owed-to-U8 table, TC-5

  - id: BR7.6
    statement: >
      This unit's literal copy of C14's field lists is spelled independently of U7's constants, and a
      suite check asserts that the two are equal.
    category: constraint
    applies_to: suite check
    trigger: Default test run
    logic: >
      The reader's eight top-level and eight entry field names are literals copied from C14. A test
      asserts set equality with U7's TOP_LEVEL_KEYS and ENTRY_KEYS. Importing U7's constants into the
      reader would check the file against its own writer.
    violation_behaviour: >
      The test fails when either side drifts. U7's committed fixture must PASS this unit's reader.
    source: C14, project.md Corrections (declared entities, not parallel shapes), US9.4

  # ------------------------------------------------------------ BR8: the reference implementation

  - id: BR8.1
    statement: >
      The digest pin runs the reference script as a subprocess, by path, in a fresh interpreter, and
      the sha256 of its stdout equals the pinned digest.
    category: validation
    applies_to: ReferenceDenialRateSpike, suite check
    trigger: Default test run
    logic: >
      Exactly one of the pre-rename and post-rename paths exists. The project interpreter executes it
      by path, from a temporary working directory, with bytecode writing disabled. It must exit 0 with
      an empty stderr, and the sha256 of its stdout must equal
      096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7. The six rates, their order
      and the spread are all inside that digest.
    violation_behaviour: >
      Fails the suite. A fresh interpreter gets a fresh random stream, which is why the check never
      imports the script (the script seeds the global generator at import).
    source: AC9.5.2, AC9.3.4, FR12.2, AC7.1.12

  - id: BR8.2
    statement: No module and no test ever imports the reference implementation.
    category: constraint
    applies_to: meaninggate/**, tests/**
    trigger: Suite check
    logic: >
      An AST scan over every module and test must find no Import or ImportFrom naming it, and no
      importlib or runpy call with its name as a literal. Separately, a fresh interpreter importing
      meaninggate.verification must have no key for it in sys.modules. Package-wide import checks
      exclude it by path, never by filename alone.
    violation_behaviour: >
      Fails the suite. This clause is what lets FR12.1's importable name hold as a latent property
      while AC9.3.2 stays true.
    source: AC9.5.5, AC9.3.2, FR12.1, team.md Code Style (key exclusions to a glob)

  - id: BR8.3
    statement: >
      The six committed figures, their denominators, the ordering and the spread ratio are literal
      constants beside the pinned digest. A check sourced from the pinned stdout proves them.
    category: validation
    applies_to: PinnedReferenceOutput
    trigger: Default test run
    logic: >
      A subprocess run's stdout is parsed for its six rates and denominators, which must equal the
      constants. 25.7 over 7.6, rounded to two places, must equal the recorded 3.38. U3's
      REFERENCE_RATES and SPREAD_RATIO_BAND must equal the constants by name, as a drift guard across
      independent spellings.
    violation_behaviour: >
      Fails the suite. BR4 reads its reference figures from these constants and no other copy.
    source: AC9.5.5, AC9.5.2, FR12.3

  - id: BR8.4
    statement: >
      Until the digest check passes, the file is frozen. Exactly two modifications are exempt, and the
      order is pin, then rename, then comment.
    category: policy
    applies_to: ReferenceDenialRateSpike
    trigger: Any change touching the file
    logic: >
      Before BR8.1 passes, no lint autofix, refactor, import reordering or reflow is permitted. The
      rename to an importable module name inside meaninggate/verification/, and the comment BR8.6
      requires, are exempt. Both come after the pin, because each is a commit that modifies the file
      (BR8.5).
    violation_behaviour: >
      A measured reorder of the line-count draw shifts all six rates by 1.3 to 2.2 points. Only the
      digest catches it.
    source: AC9.5.4, FR12.2, team.md Code Style

  - id: BR8.5
    statement: >
      The commit that introduces the pin holds the file byte-identical to its pristine blob, and every
      commit or working-tree state that modifies it descends from that commit. Decided Q1 (2026-09-28).
    category: validation
    applies_to: suite check over git history
    trigger: Default test run
    logic: >
      P is the first commit whose tree contains the digest check. At P, the file sits at its
      pre-rename path with blob 38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb. For every reachable commit
      whose copy of the file differs from that blob, or sits at the post-rename path, P must be a
      strict ancestor. IF the working tree or index holds such a copy while P is not in HEAD's history,
      THEN fail: "modified before the pin was committed". IF there is no git work tree, or the clone is
      shallow, THEN skip with a reason that names what is missing.
    violation_behaviour: >
      Fails the suite. Under Q1 option A the pin lands as its own commit before the rename. A
      reflexive ancestor, meaning one commit holding both, would satisfy AC9.5.1 in letter only.
    source: AC9.5.1, FR12.2, FR12.4, Q1

  - id: BR8.6
    statement: >
      The statement that takes the load-bearing line-count draw carries a comment saying that the draw
      is load-bearing and why. The statement is found by syntax, not by line number.
    category: validation
    applies_to: ReferenceDenialRateSpike, suite check
    trigger: Default test run, after the comment lands
    logic: >
      Locate the assignment whose value draws the line count from the global random module. The same
      line, or the line immediately above, must carry a comment stating that the draw advances the
      shared seeded stream for every claim, and that moving it changes every published figure.
    violation_behaviour: >
      Fails the suite. A control copy without the comment must fail the check. A comment keyed to line
      36 would drift away from the draw.
    source: AC9.5.3, team.md Code Style

  - id: BR8.7
    statement: >
      U1's lint and type exclusions stay until the pin commit. They are lifted in the rename change,
      and U1's expiring guard tests are deleted in that same change.
    category: policy
    applies_to: pyproject.toml, tests/test_packaging.py
    trigger: The change after the pin commit
    logic: >
      The pin commit keeps both of U1's ruff and mypy entries, and both of its guard tests. The rename
      change removes the four exclusion entries, deletes the exclusion guard and its explicit-path
      control, and keeps force-exclude, which still serves the record-tree exclusion. After that, lint
      and format fixes to the file are ordinary modifications, made only with BR8.1 green in the same
      change.
    violation_behaviour: >
      A guard left in place after the rename checks a file that is no longer there, and looks present
      while doing nothing.
    source: AC9.5.4, FR12.2, C2, tests/test_packaging.py docstring, team.md Code Style

  - id: BR8.8
    statement: >
      The digest check is proved able to fail. A scratch copy with the draw moved below the rejection
      branch must produce a different digest.
    category: constraint
    applies_to: suite check (negative control for BR8.1)
    trigger: Default test run
    logic: >
      Copy the file to a temporary directory, move the line-count draw below the front-end rejection
      branch, run the copy as a subprocess, and assert that the digest differs. The file itself is never
      touched.
    violation_behaviour: A digest check that passes on the perturbed copy is not a pin.
    source: US9.4, FR8.7, bolt-plan Bolt 2 expected demo

  # ------------------------------------------------------------ BR9: package-wide structure

  - id: BR9.1
    statement: >
      Across the whole package, no governed, semantic, ontology, graph or verification module reaches
      the ungoverned harness. Only the runner imports it.
    category: constraint
    applies_to: meaninggate/**
    trigger: Suite check
    logic: >
      The static half: the runtime-import closure (Import and ImportFrom from the full syntax tree,
      function-local imports included, TYPE_CHECKING blocks excluded) of every module outside the
      runner package and the ungoverned module itself must not contain meaninggate.harnesses.ungoverned.
      The runtime half: in a fresh interpreter, importing each such root must leave that key absent
      from sys.modules. The reverse: every module whose runtime imports name it must lie in the runner
      package.
    violation_behaviour: >
      Fails the suite. A planted import in a scratch module must be detected. Each unit's own scan
      covers its own tree, and this one covers the tree none of them reaches, including this unit and
      U9.
    source: AC9.2.1, FR3.3, FR7.1, ADR-011

  - id: BR9.2
    statement: >
      Across the whole package, cursor-execute call sites, database-driver imports and SQL construction
      lie only in their recorded roles. Decided Q5 (2026-09-28).
    category: constraint
    applies_to: meaninggate/**
    trigger: Suite check
    logic: >
      The recorded allowlist is by role and asserted by set equality. Every allowlisted module must
      hold at least one site, so the scan cannot pass vacuously.
      Construction (as measured, NFR-design Q1, 2026-09-28): semantic_layer/compiler.py,
      semantic_layer/predicates.py, synthetic_data/warehouse.py. The ungoverned harness constructs no
      SQL: the model authors it, and the harness only executes it.
      Execution: semantic_layer/executor.py, harnesses/ungoverned.py, synthetic_data/warehouse.py.
      Runtime driver import: synthetic_data/warehouse.py.
      In the warehouse's fixed-text role, every execute-family call's first argument must be built only
      from literals and from names that resolve, through local assignment or a `for` target, only to
      module-level literals (as warehouse.py's loop over CONFINEMENT_SETTINGS and its local DDL
      placeholders do). A name that resolves to a parameter of the enclosing function, or to anything
      else, is a violation. Planted controls: a
      call built from a function parameter, and a call built from a loop variable iterating over a
      function parameter, must each be flagged; the real CONFINEMENT_SETTINGS loop must not be. The scan
      is about SQL. It excludes SPARQL by directory glob (meaninggate/ontology/**), and it excludes
      docstrings.
    violation_behaviour: >
      Fails the suite. A planted execute call in a scratch module must be detected. The amendment to
      AC9.2.2's wording, adding the executor and the loader, is owed to User Stories.
    source: AC9.2.2, FR3.3, TC-8, ADR-011, ontology code-summary (the SPARQL exclusion owed), Q5

  - id: BR9.3
    statement: >
      This unit's own modules reach no harness, no model client, no database driver and no clock. They
      construct no SQL and write no file. The reference implementation is excluded by path.
    category: constraint
    applies_to: meaninggate/verification/**
    trigger: Suite check
    logic: >
      The scan fails IF a verification module, other than the reference implementation, imports
      meaninggate.harnesses (C16 is read through a Protocol this unit declares), the model client,
      boto3 or duckdb; constructs a SQL string; opens a file for writing; or reads a clock, uuid or
      global random.
    violation_behaviour: >
      Fails the suite. Planted forms of each violation must be detected. The verifier's honesty
      depends on it having no path to the thing it measures.
    source: AC9.2.1, AC1.1.5, NFR8, C15, contract-summary in-process convention

  - id: BR9.4
    statement: >
      Importing every package module, except the reference implementation, mutates no global random
      state and constructs no model client.
    category: constraint
    applies_to: meaninggate/**
    trigger: Suite check
    logic: >
      In a fresh interpreter, record the global random state and patch client construction to raise.
      Import every module, then assert the state is unchanged and that nothing was constructed. U3 and
      U4 check their own trees, and this check covers the rest.
    violation_behaviour: >
      Fails the suite. A planted import-time reseed must be detected. The model-client clause is what
      makes AC1.1.5's "no credential error" true.
    source: AC9.3.2, NFR13, AC1.1.5

  - id: BR9.5
    statement: >
      A separate order-independence command runs the default selection twice, under two recorded
      shuffle seeds, with per-test reseeding disabled. Both runs exit 0.
    category: constraint
    applies_to: the documented order-independence command
    trigger: Invoked explicitly; never a member of the suite
    logic: >
      The command prints both seeds, so each green run can be reproduced. A suite check asserts that
      the shuffle mechanism reorders: under a recorded seed, the collected order differs from file
      order. The mechanism is chosen at NFR Requirements. If it is a plugin, it is a new pin, verified
      real and published first.
    violation_behaviour: >
      A shuffler that reseeds random before each test would mask the global-state problem AC9.3.2
      exists to catch. A shuffler that does not reorder proves nothing.
    source: AC9.3.3, NFR13, TC-2, TC-3

  - id: BR9.6
    statement: >
      The default test run needs no model, no credentials, no network and no spend. This unit's only
      live check is marked live_model.
    category: constraint
    applies_to: every test of this unit
    trigger: Default test run
    logic: >
      IF a test of this unit needs a live call, THEN it carries the live_model marker, which the
      default addopts deselect. U6's check 61 runs the default selection with sockets refused, and it
      covers this unit's tests too.
    violation_behaviour: A clean clone that needs model access to go green breaks LC-2.
    source: NFR8, LC-2, team.md Testing Posture

  # ------------------------------------------------------------ BR10: the negative-control register

  - id: BR10.1
    statement: >
      Every register entry classified as a gate names its criterion and its negative-control test.
      Every named test is collected and passes.
    category: validation
    applies_to: NegativeControlRegisterEntry, suite check
    trigger: Default test run
    logic: >
      One child pytest run (no cache provider) executes exactly the registered control node ids. Every
      one must be reported as passed, and the number passed must equal the number of gate entries. A
      node id that is not collected fails the check.
    violation_behaviour: >
      Fails the suite. Grepping for a test name is not the test working (AC9.4.1's own note).
    source: AC9.4.1, FR8.7, US9.4

  - id: BR10.2
    statement: >
      The register is complete over a mechanically enumerated universe. A new gate cannot ship
      unclassified.
    category: validation
    applies_to: NegativeControlRegisterEntry, suite check
    trigger: Default test run
    logic: >
      The universe has three parts: every CheckIdentifier that can carry FAIL; every class under
      meaninggate/** that derives, transitively in the syntax tree, from Exception; and every suite
      check this unit's rules define that fails the suite on a condition (the digest pin, the
      ancestry check, the import-graph and SQL scans, and the others), excluding the controls
      themselves. IF any member has no entry, OR any entry names no member, THEN fail. A not_a_gate
      entry needs a stated reason.
    violation_behaviour: >
      Fails the suite, naming the unclassified member or the stale entry. The per-unit controls of U2
      to U7 are registered here, not re-written.
    source: AC9.4.2, US9.4, ontology code-generation traceability (the register owed)

  # ------------------------------------------------------------ BR11: the report handed to U9

  - id: BR11.1
    statement: >
      A row's state is one of the four tokens and is never derived from a boolean. REPORTED and SKIPPED
      are not "not passed".
    category: policy
    applies_to: CheckResult.state
    trigger: Assembling every row
    logic: >
      The state comes from U2's derive_check_state, given what is known: whether the check could not
      run, whether it carries a verdict, and whether it passed.
    violation_behaviour: >
      Collapsing to a boolean would put a verdict on the distribution line and make a correct clean
      clone report itself broken.
    source: interaction-spec StatusToken, AC3.4.4, AC3.6.2, C8

  - id: BR11.2
    statement: >
      Every row has at least one detail line. No detail line begins with a token word. A REPORTED row
      carries expected before observed.
    category: validation
    applies_to: CheckResult
    trigger: Assembling every row
    logic: >
      A row with no details, or a detail line starting PASS, FAIL, REPORTED or SKIPPED, is refused at
      construction. A SKIPPED row's detail states why the check could not run.
    violation_behaviour: >
      The row is refused before it reaches U9. Without this, a reader cannot tell a detail line from a
      new row.
    source: AC3.4.1, AC3.1.4, interaction-spec CheckRow, C15

  - id: BR11.3
    statement: failed_count counts rows whose state is FAIL, and only those.
    category: calculation
    applies_to: VerificationReport.failed_count
    trigger: Report assembly
    logic: >
      REPORTED and SKIPPED rows are excluded. The count never includes a distribution shortfall or an
      absent evaluation file.
    violation_behaviour: >
      Counting SKIPPED would make every clean clone exit 1. Counting REPORTED would put a verdict on
      the distribution.
    source: AC3.4.1, AC3.4.4, AC3.6.2, unit-of-work.md U8, C15

  - id: BR11.4
    statement: >
      The row set depends on the mode, and rows are always emitted in catalogue order.
    category: policy
    applies_to: VerificationReport.checks
    trigger: Report assembly
    logic: >
      full_run emits governed_answer_matches_ground_truth_manifest,
      governed_claim_set_reproducible_across_runs, governed_claims_carry_four_part_provenance, the gate
      rows, both six-definition rows, the run-record row, the results row, and the two REPORTED rows.
      model_free replaces the first two with their claim-path counterparts, and reports SKIPPED for
      four-part provenance, the run record, the distribution and prose identity.
      validation_gate_could_not_run appears only under BR3.3. No identifier appears twice.
    violation_behaviour: >
      A check that could not run is visibly absent rather than silently missing. This row list extends
      the mockup's illustrative list with the run-record and results rows. No criterion enumerates the
      rows, and AC4.1.7's seven section headers are untouched.
    source: mockups.md 8.2 and 8.5, C15, AC4.1.7, unit-of-work.md U9

  - id: BR11.5
    statement: >
      This unit never produces a value it also checks, and writes no file. U9 turns the report into
      output and an exit status without re-deriving any verdict or statistic.
    category: constraint
    applies_to: SelfVerificationSuite, VerificationReport
    trigger: Design-wide
    logic: >
      Every compared value is produced by U3, U4, U5, U6 or U7 and read here. Every statistic is
      computed here and read by U9. The report is an in-process value, so no persisted-float question
      arises.
    violation_behaviour: >
      A verifier that produced its own oracle would prove that code equals itself. Two implementations
      of a statistic could diverge in the presenter.
    source: unit-of-work.md U8 boundary, C15, VC-1, project.md no-persisted-float rule

  - id: BR11.6
    statement: >
      C15 is amended in four places by its owner: a row identifier, a three-valued thesis outcome, six
      added distribution counts with nullable statistics, and an optional distribution.
    category: constraint
    applies_to: C15
    trigger: Approval of this design
    logic: >
      U9, which is not yet built, is designed against the amended C15. No built consumer exists. Each
      amendment's reason is recorded in entities.md.
    violation_behaviour: >
      Without the amendments, the model-free path is unrepresentable (packaging corrections register
      item 2), and harnesses decision Q3 has no field to land in.
    source: C15, contract ownership rules, packaging corrections register item 2, harnesses Q3
```

## Rules summary

| Group | Rules | Concern |
|---|---|---|
| `BR1` | 9 | The oracle read fail-closed and never produced here; the four answer fields compared by value and identity; every claim bound to a verified record; every manifest field accounted for; the six-definition exact diff; the wrong-definition negative control |
| `BR2` | 8 | Claim-set signatures; three answers needed; claim-set identity asserted; prose identity reported from the digest; the model-free claim path three times; fresh-interpreter identity; the live three-answer check; four-part provenance on every claim |
| `BR3` | 4 | Three violation shapes each alone; clean data accepted; a validation error on its own row; stub-gate controls for this unit's rows |
| `BR4` | 5 | ±1 point per rate; strict ordering; the spread band; subordinate to the exact diff and bound to the calibrated world size; one control per sub-result |
| `BR5` | 5 | The record read through U2 and fatal on read failure; every line belonging to its run; completion present and counting truly; U2's completed-run invariants; the E41 record as the control |
| `BR6` | 9 | Ungoverned iterations only; three outcomes, none dropped; the one extractor; statistics over rated runs, undefined rather than zero; the bucket rule; engine noise separated; NFR7's literals; REPORTED and never one run; the three-valued thesis outcome |
| `BR7` | 6 | Absent means SKIPPED; own reader, structural defects fatal; C14's invariants; identifier match; scoring-record integrity; the field-list drift guard |
| `BR8` | 8 | The subprocess digest pin; never imported; figures proved from stdout; the freeze and its order; strict ancestry; the comment on the statement; the exclusions' end; the perturbation control |
| `BR9` | 6 | Package-wide import graph; package-wide SQL roles; this unit's own purity; package-wide import purity; the order-independence command; a default run with no model |
| `BR10` | 2 | Every registered control collected and passing; the register complete over an enumerated universe |
| `BR11` | 6 | Tokens never from a boolean; detail-line rules; FAIL-only count; the mode-dependent row set; no value produced and checked here; the four C15 amendments |

Sixty-eight rules. Six rest on a human decision taken at this stage: `BR1.4` (`Q2`), `BR1.6` (`Q3`),
`BR2.7` (`Q6`), `BR7.4` (`Q4`), `BR8.5` (`Q1`) and `BR9.2` (`Q5`). `BR4.4` rests on `Q8` and `BR11`'s
`C15` amendments on `Q7`.

## Sources

- `<record>/inception/units-generation/unit-of-work.md` § U8; `unit-of-work-story-map.md` (U8's spans:
  `US1.1`, `US3.4`, `US9.1`, `US9.2`, `US9.3`).
- `<record>/inception/user-stories/stories.md` — `US3.1`, `US3.2`, `US3.4`, `US3.6`, `US9.1`–`US9.5`,
  and `US1.1`, `US3.3`, `US7.1` where cited.
- `<record>/inception/requirements-analysis/requirements.md` — `FR1`, `FR3`–`FR5`, `FR7`–`FR9`, `FR12`,
  `NFR1`–`NFR8`, `NFR13`.
- `<record>/inception/domain-design/components.md`; `decisions.md` `ADR-007`, `ADR-011`, `ADR-017`.
- `<record>/inception/contract-design/contract-summary.md` — `C4`, `C5`, `C6`, `C8`–`C11`, `C14`, `C15`,
  `C16`, the query rules and the file rules.
- `<record>/inception/refined-mockups/interaction-spec.md`, `mockups.md` § 6 and § 8.
- `<record>/inception/delivery-planning/bolt-plan.md` — Bolts 2 and 9.
- `<record>/construction/harnesses/` — functional design (`Q1`, `Q3`, the shared extractor, the U8
  obligations) and code-generation review-02 (`N4`, `N5`).
- `<record>/construction/refusal-evaluation/` — functional design `Q4`, `Q10` and rule 3.9;
  nfr-requirements "Owed to other units"; code-summary; test E41.
- `<record>/construction/ontology/code-generation/` — the owed register and the SPARQL exclusion.
- `<record>/construction/semantic-layer/code-generation/code-summary.md` — the dollars-at-risk diff
  target this unit owes.
- `<record>/construction/synthetic-data/code-generation/code-summary.md` — the band's sensitivity to
  world size.
- `<record>/construction/packaging/nfr-requirements/corrections-register.md` item 2.
- `aidlc/spaces/default/memory/team.md`, `project.md` — Testing Posture, Code Style, Forbidden,
  Mandated and Corrections.
- **Built source read:** `meaninggate/foundations/run_record.py`, `answer_extraction.py`,
  `output_vocabulary.py`; `meaninggate/harnesses/governed.py`, `__init__.py`, `ungoverned.py`;
  `meaninggate/synthetic_data/manifest.py`, `generator.py`, `warehouse.py`, `parameters.py`,
  `violations.py`; `meaninggate/ontology/gate.py`, `traversal.py`; `meaninggate/semantic_layer/executor.py`,
  `terms.py`; `meaninggate/refusal_evaluation/results.py`; `pyproject.toml`; `tests/test_packaging.py`;
  and the per-unit boundary and determinism tests.
- **Executed under `/tmp/u8fd/`:** the reference spike under two interpreters, and manifest against
  traversal at three seeds.

## Assumptions & Open Questions

- **Six rules rest on decisions `Q1`–`Q6`**, listed under the summary. Each follows the option the human chose.
- **U9 owes an ordering:** it appends the full run's completion record before invoking verification
  (`BR5.3`). Without that ordering, every full run fails `BR5.3`.
- **U3 owes an additive `C4` change under `Q2` option A**, made at this unit's code generation: two
  identity fields, and a drift guard against U4's relation literal. U6 and U7 set the precedent of a
  unit changing another unit's code as a recorded obligation.
- **Two wording amendments are owed to User Stories**: `AC9.2.2` (`BR9.2`, `Q5`) and `AC3.2.5`
  (`BR2.7`, `Q6`). They are recorded, not applied.
- **The register's universe is large.** Every exception class in the package, across U2 to U7, needs
  an entry or a not-a-gate reason. That work belongs to code generation. This design fixes only the
  rule.
- **Runtime cost is not bounded here.** The gate runs four times on small worlds, the claim path three
  times, and `BR10.1` and `BR2.6` start child interpreters. U6's check 61 already re-runs the whole
  default selection. NFR Requirements owns any bound.
