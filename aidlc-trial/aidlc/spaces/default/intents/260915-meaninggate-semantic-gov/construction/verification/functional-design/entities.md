# Entities — unit `verification`

Two components. `SelfVerificationSuite` checks the other units' outputs and assembles `C15`'s report.
`ReferenceDenialRateSpike` is the frozen reference script, absorbed and pinned. This unit writes no
domain logic, writes no file, and never produces a value it also checks (`unit-of-work.md` § U8).

Four entities are declared upstream and reproduced here against that declaration: `VerificationCheck`
(as `C15`'s `CheckResult`), `DistributionObservation`, `NegativeControlRegisterEntry` and
`PinnedReferenceOutput`. `C15`'s `VerificationReport` is reproduced too. The rest are unit-local value
objects that the rules need in order to be stated exactly. **`C15` is this unit's contract (the provider
owns the spec).** Four amendments to it are proposed here, each with its reason inline. They take effect
when this design is approved, and U9, which is not yet built, is designed against the amended text.

```yaml
entities:

  # ------------------------------------------------------------------ inputs

  - name: VerificationRequest
    description: >
      What U9 hands this unit at the end of a run. It is unit-local and in-process only. Every handle is
      typed as a Protocol that this unit declares itself, so reading a governed answer imports nothing
      from the harnesses package. U8 reaches U5 and U4 through their declared public surfaces, which are
      declared unit edges.
    identifier: none (a value passed once per verification)
    owned_by: SelfVerificationSuite
    attributes:
      - name: command_name
        logical_type: U2 CommandName
        required: true
        allowed_values: [full_run, model_free]
        constraints: >
          Selects the row set (rule 11.4). A scoring_run never produces a VerificationReport. Its
          record is read only through the results-file check.
      - name: manifest_path
        logical_type: file path
        required: true
        constraints: The generator-emitted ground-truth-manifest.json for this run's world (C4).
      - name: generation_request
        logical_type: U3 GenerationRequest (seed, claim_count)
        required: true
        constraints: The request that produced the world the governed path ran over.
      - name: governed_claim_path
        logical_type: GovernedClaimPathHandles
        required: true
        constraints: >
          U5's executor over this run's warehouse and graph, U4's traversal, and the governed cohort
          identifier U9 bound for the canonical question. Used on both paths, with no model.
      - name: run_record_path
        logical_type: file path or null
        required: false
        constraints: Required for full_run and null for model_free, because a model_free run writes no record (C6).
      - name: governed_answers
        logical_type: ordered collection of GovernedAnswerView (0 to 3)
        required: true
        constraints: >
          C16's GovernedAnswer objects the run produced, read through a Protocol U8 declares:
          iteration_identifier, claim_set, reference_block_entries and prose_rendering_digest. Empty
          on model_free. Fewer than three on a full run is a failure the identity row reports, never
          a precondition error (rule 2.2).
      - name: gate_fixture_seed
        logical_type: integer
        required: true
        constraints: >
          The seed for the small clean and seeded-violation worlds, built through U3's injector at the
          small claim count AC3.3.4 prescribes.
      - name: scoring_results_path
        logical_type: file path
        required: true
        constraints: Where U9 would find refusal-evaluation-results.json. The file may be absent.
      - name: scoring_record_path
        logical_type: file path
        required: true
        constraints: Where U9 would find refusal-evaluation-run-record.jsonl. The file may be absent.

  - name: GovernedClaimPathHandles
    description: The three handles the model-free claim path needs, grouped so the request stays flat.
    identifier: none
    owned_by: SelfVerificationSuite
    attributes:
      - name: metric_executor
        logical_type: U5 MetricQueryExecutor (C11 records out)
        required: true
      - name: graph_traversal
        logical_type: U4 SemanticGraphTraversal (C9)
        required: true
      - name: governed_cohort_identifier
        logical_type: U4 CohortIdentifier
        required: true

  # ------------------------------------------------------------------ the check catalogue

  - name: CheckIdentifier
    description: >
      The closed catalogue of rows this unit can emit, in report order. It is the universe that rule
      10.2 enumerates, so a new row cannot be added without a register entry. Identifiers are
      domain-faithful.
    declared_in: this unit (C15 amendment 1, which gives each row an identifier)
    allowed_values:
      - governed_answer_matches_ground_truth_manifest        # full_run
      - governed_claim_path_matches_ground_truth_manifest    # model_free
      - governed_claim_set_reproducible_across_runs          # full_run
      - governed_claim_path_reproducible_across_evaluations  # model_free
      - governed_claims_carry_four_part_provenance           # SKIPPED on model_free
      - validation_gate_could_not_run                        # emitted only on a validation error
      - validation_gate_rejects_each_seeded_violation
      - validation_gate_accepts_clean_data
      - six_definitions_match_ground_truth_manifest_exactly
      - six_definitions_keep_reference_shape
      - ungoverned_run_record_well_formed_and_complete       # SKIPPED on model_free
      - refusal_evaluation_results_well_formed               # SKIPPED when the file is absent
      - ungoverned_distribution_against_thesis_expectation   # REPORTED; SKIPPED on model_free
      - governed_prose_identity_across_runs                  # REPORTED; SKIPPED on model_free
    constraints: >
      The last two can never carry PASS or FAIL. Every other row can carry FAIL and therefore needs a
      register entry with a negative control.

  - name: CheckResult
    description: >
      One row of the VERIFICATION section. C15's CheckResult, amended to carry its identifier. This is
      the declared VerificationCheck entity. check_name maps to name, outcome_token to state, and
      expected_value and observed_value to expected and observed. The declared fields_compared_count and
      what_was_compared_against_what are carried as detail lines, because C15 froze details as the
      carrier. Recorded as a deviation rather than silently dropped.
    identifier: check_identifier
    owned_by: SelfVerificationSuite
    declared_in: components.md (VerificationCheck), C15 (CheckResult)
    attributes:
      - name: check_identifier
        logical_type: CheckIdentifier
        required: true
        unique: true
        constraints: >
          C15 amendment 1. The register pairs rows with controls by this identifier, and a name meant
          for reading is not a stable key.
      - name: name
        logical_type: string
        required: true
        constraints: >
          Names what was checked, in domain terms. A REPORTED row's name ends in
          "(thesis expectation, not a check)" when it is the distribution row.
      - name: state
        logical_type: U2 CheckState
        required: true
        allowed_values: [PASS, FAIL, REPORTED, SKIPPED]
        constraints: Never derived from a boolean (rule 11.1).
      - name: expected
        logical_type: string
        required: true
        constraints: Empty only when state is SKIPPED.
      - name: observed
        logical_type: string
        required: true
        constraints: Empty only when state is SKIPPED.
      - name: details
        logical_type: ordered collection of string
        required: true
        min: 1
        constraints: >
          Each line wraps to 76 columns at indent 14. No line begins with one of the four token words.
          For a per-field comparison there is one line per field, agreeing fields included, and the
          first line names what was compared against what (AC3.1.4).

  - name: ThesisOutcome
    description: >
      Whether the ungoverned distribution met NFR7's stated expectation. It is separate from pass and
      fail, and drives exit 2, never exit 1. This is C15 amendment 2: it replaces
      thesis_demonstrated as a bool, which could not represent a model-free run. That run has no
      distribution, so "not demonstrated" would be false and "demonstrated" would be a lie.
    declared_in: this unit (C15 amendment 2)
    allowed_values: [demonstrated, not_demonstrated, not_evaluated]
    constraints: not_evaluated if and only if the request is model_free.

  - name: DistributionObservation
    description: >
      The declared entity, computed here and handed to U9. U9 never computes a statistic from C6. C15
      amendment 3 adds six counts. Two come from harnesses decision Q3, which is an obligation on this
      unit: a run that answered without stating a rate is its own counted row, excluded from the
      statistics. Three come from the UNGOVERNED section's record line, which C15 otherwise leaves for
      U9 to compute. The sixth is this unit's own undefined-statistic rule.
    identifier: observation_identifier
    owned_by: SelfVerificationSuite
    declared_in: components.md, C15
    attributes:
      - { name: observation_identifier, logical_type: string, required: true, unique: true }
      - name: expected_distinct_value_count
        logical_type: integer
        required: true
        default: 5
        constraints: A literal from NFR7, never derived (rule 6.7).
      - name: expected_spread_points
        logical_type: decimal
        required: true
        default: 5.0
        constraints: A literal from NFR7, never derived (rule 6.7).
      - name: ungoverned_iteration_count
        logical_type: integer
        required: true
        constraints: ADDED. Every ungoverned iteration in the record, whatever its outcome.
      - name: error_outcome_count
        logical_type: integer
        required: true
      - name: no_rate_stated_count
        logical_type: integer
        required: true
        constraints: ADDED (harnesses Q3). Answered, but no single rate could be extracted.
      - name: successful_run_count
        logical_type: integer
        required: true
        constraints: Answered iterations, including those with no rate.
      - name: rated_run_count
        logical_type: integer
        required: true
        constraints: >
          ADDED. The runs the statistics are computed over. Equals successful_run_count minus
          no_rate_stated_count, and it is the denominator AC2.2.7's summary line must state.
      - name: observed_distinct_value_count
        logical_type: integer
        required: true
        constraints: Over rated runs only.
      - name: observed_spread_points
        logical_type: decimal or null
        required: true
        constraints: Null, with statistics_undefined_reason set, when rated_run_count is 0. Never zero.
      - { name: observed_range_low, logical_type: decimal or null, required: true }
      - { name: observed_range_high, logical_type: decimal or null, required: true }
      - { name: observed_median, logical_type: decimal or null, required: true }
      - name: statistics_undefined_reason
        logical_type: string or null
        required: true
        constraints: ADDED. Set if and only if rated_run_count is 0.
      - name: distinct_authored_query_count
        logical_type: integer
        required: true
      - name: same_query_different_answer_count
        logical_type: integer
        required: true
      - name: distinct_provider_request_identifier_count
        logical_type: integer
        required: true
        constraints: ADDED. For the record pointer line, so U9 computes nothing from C6.
      - name: retry_attempt_total
        logical_type: integer
        required: true
        constraints: ADDED. Retries stay visible (FR8.5, AC2.2.5).
      - name: histogram_buckets
        logical_type: ordered collection of (label, count)
        required: true
        constraints: >
          Numeric buckets only (rule 6.5). Error and no-rate outcomes are carried by their counts,
          never as buckets, because they sit outside the numeric axis.
    constraints:
      - successful_run_count + error_outcome_count == ungoverned_iteration_count
      - rated_run_count + no_rate_stated_count == successful_run_count
      - the numeric bucket counts sum to rated_run_count

  - name: VerificationReport
    description: >
      C15's report. C15 amendment 4 makes distribution optional (null if and only if model_free), and
      adds thesis_outcome in place of the bool.
    identifier: none (one per verification)
    owned_by: SelfVerificationSuite
    declared_in: C15
    attributes:
      - name: checks
        logical_type: ordered collection of CheckResult
        required: true
        constraints: In CheckIdentifier order, one row per emitted identifier, and no identifier twice.
      - name: distribution
        logical_type: DistributionObservation or null
        required: true
        constraints: Null if and only if the request is model_free.
      - name: thesis_outcome
        logical_type: ThesisOutcome
        required: true
      - name: failed_count
        logical_type: integer (derived)
        required: true
        constraints: Counts rows whose state is FAIL, and only those (rule 11.3).

  # ------------------------------------------------------------------ comparison value objects

  - name: ClaimProvenance
    description: One governed claim reduced to what governance makes reproducible, which is its four VC-6 parts.
    identifier: none (value object; equality is all four fields)
    owned_by: SelfVerificationSuite
    attributes:
      - { name: metric_version, logical_type: string, required: true }
      - { name: graph_path_identifier, logical_type: string, required: true }
      - { name: policy_citation_identifier, logical_type: string, required: true }
      - { name: lineage_identifier, logical_type: string, required: true }
    constraints: >
      Deliberately excludes claim_text and reference_marker. Both are the model's prose and its
      first-appearance numbering, and they vary at the temperature NFR7 needs (user stories Q7).

  - name: ClaimSetSignature
    description: The comparable form of one governed answer's claim set.
    identifier: none (value object)
    owned_by: SelfVerificationSuite
    attributes:
      - name: provenances
        logical_type: collection of ClaimProvenance, sorted by all four fields
        required: true
        constraints: >
          A multiset, so two answers that mention the same claims in a different order are equal.
          C16 orders claims by first appearance in the prose, which is wording rather than governance.
      - name: canonical_text
        logical_type: string
        required: true
        constraints: >
          One line per provenance, fields joined in a fixed order. This is what two fresh interpreters
          compare (rule 2.6).

  - name: GovernedClaimPathEvaluation
    description: >
      One model-free evaluation of the governed claim path. It holds records produced by U5 and U4, and
      this unit produces none of its values.
    identifier: none (value object)
    owned_by: SelfVerificationSuite
    attributes:
      - { name: governed_rate_record, logical_type: U5 MetricResultRecord (first_pass_line_denial_rate 4.2), required: true }
      - { name: dollars_at_risk_record, logical_type: U5 MetricResultRecord (dollars_at_risk), required: true }
      - { name: six_definition_records, logical_type: six U5 MetricResultRecord, required: true }
      - name: absence_finding
        logical_type: U4 AbsenceFinding or null
        required: true
        constraints: Null means the traversal found nothing to conclude. That is compared, never read as agreement.
      - { name: policy_citation, logical_type: U4 PolicyCitation, required: true }
      - name: verified_provenances
        logical_type: collection of ClaimProvenance
        required: true
        constraints: >
          The provenance each governed claim may legitimately carry, built from the records above by
          U6's documented rule. A numeric claim takes its record's four parts. The absence claim takes
          the finding's graph path with the governed record's other three. The policy claim takes the
          citation's identifier with the governed record's other three.

  - name: ManifestFieldAccounting
    description: >
      How every top-level manifest field was used, so the AC3.1.1 comparison scope is checked rather
      than trusted. Decided Q3 (2026-09-28).
    identifier: none (value object)
    owned_by: SelfVerificationSuite
    attributes:
      - { name: manifest_field_count, logical_type: integer, required: true, constraints: "the manifest's own field_count" }
      - { name: manifest_field_names, logical_type: set of string, required: true, constraints: "the keys actually present" }
      - { name: compared_field_names, logical_type: set of string, required: true }
      - { name: envelope_field_names, logical_type: set of string, required: true, constraints: "U8's recorded literal set, each with a reason" }
      - { name: unaccounted_field_names, logical_type: set of string, required: true, constraints: "present minus compared minus envelope; must be empty" }

  - name: EvaluationResultsReading
    description: >
      This unit's reading of C14 and of the scoring run's C6 record. U7 ships a writer and no reader,
      so the reader is this unit's own. It checks against its own literal field list, which is spelled
      from C14 and not imported from U7's constants (rule 7.6).
    identifier: none (value object)
    owned_by: SelfVerificationSuite
    attributes:
      - name: presence
        logical_type: enumeration
        required: true
        allowed_values: [absent, present]
      - { name: results_run_record_identifier, logical_type: string or null, required: true }
      - { name: scored_at, logical_type: string or null, required: true }
      - { name: entry_count, logical_type: integer or null, required: true }
      - name: scoring_record
        logical_type: U2 ReadRunRecord or null
        required: true
        constraints: Null when the scoring record file is absent.
      - name: invariant_violations
        logical_type: ordered collection of string
        required: true

  # ------------------------------------------------------------------ the register and the pin

  - name: NegativeControlRegisterEntry
    description: >
      One member of the universe that rule 10.2 enumerates. A literal table owned by this unit and
      read only by the test suite. The declared attributes are kept. Three are ADDED so the entry can
      also record a member that is not a gate, which AC9.4.2's completeness needs.
    identifier: register_entry_identifier
    owned_by: SelfVerificationSuite
    declared_in: components.md
    attributes:
      - { name: register_entry_identifier, logical_type: string, required: true, unique: true }
      - name: subject_kind
        logical_type: enumeration
        required: true
        allowed_values: [verification_row, exception_class, suite_assertion]
        constraints: ADDED.
      - name: subject
        logical_type: string
        required: true
        unique: true
        constraints: ADDED. A CheckIdentifier value, a fully qualified exception class, or a test node id.
      - name: gate_name
        logical_type: string
        required: true
      - name: criterion_reference
        logical_type: string
        required: true
        constraints: The AC, FR, NFR or VC it enforces. Never empty.
      - name: negative_control_test_identifier
        logical_type: pytest node id or null
        required: true
        constraints: Null if and only if classification is not_a_gate.
      - name: classification
        logical_type: enumeration
        required: true
        allowed_values: [gate, not_a_gate]
        constraints: ADDED.
      - name: not_a_gate_reason
        logical_type: string or null
        required: true
        constraints: Set if and only if classification is not_a_gate, for example a misconfiguration guard or a programmer error.

  - name: PinnedReferenceOutput
    description: >
      The reference script's pinned output and its figures, recorded as literal constants beside the
      digest (AC9.5.5). The six rates are decimal strings, so the band comparison uses exact rational
      arithmetic.
    identifier: pinned_output_identifier
    owned_by: ReferenceDenialRateSpike
    declared_in: components.md
    attributes:
      - { name: pinned_output_identifier, logical_type: string, required: true, unique: true }
      - name: stdout_sha256
        logical_type: string
        required: true
        allowed_values: ["096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7"]
      - name: committed_rates
        logical_type: six (definition name, decimal string) pairs
        required: true
        constraints: 25.7, 22.8, 20.3, 15.8, 12.8, 7.6, in that order, keyed by U5's six definition names.
      - name: committed_denominators
        logical_type: six integers
        required: true
        constraints: 4000, 3696, 5600, 5296, 4745, 4745
      - name: descending_ordering
        logical_type: ordered collection of definition names
        required: true
      - name: spread_ratio
        logical_type: decimal string
        required: true
        allowed_values: ["3.38"]
        constraints: 25.7 over 7.6. The stdout prints it rounded to 3.4x.
      - name: spread_ratio_band
        logical_type: two decimal strings
        required: true
        allowed_values: [["2.87", "4.05"]]
        constraints: ADDED. AC1.1.3 and AC7.1.9 state the band in these numbers.
      - name: interpreters_verified
        logical_type: collection of string
        required: true
        allowed_values: [["3.9.25", "3.12.13"]]
      - name: pristine_source_git_blob
        logical_type: string
        required: true
        allowed_values: ["38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb"]
        constraints: ADDED. What "unmodified" means for the ancestry check (rule 8.5).
      - name: pre_rename_path
        logical_type: path
        required: true
        allowed_values: ["six-denial-rates.py"]
        constraints: ADDED.
      - name: post_rename_path
        logical_type: path
        required: true
        constraints: >
          ADDED. An importable module name inside meaninggate/verification/, matching U1's exclusion
          glob meaninggate/**/*denial*rate*.py, for example reference_six_denial_rates.py.

relationships:
  - { from: VerificationRequest, to: GovernedClaimPathHandles, cardinality: one-to-one, direction: the request carries the handles }
  - { from: VerificationReport, to: CheckResult, cardinality: one-to-many, direction: the report holds its rows in catalogue order }
  - { from: CheckResult, to: CheckIdentifier, cardinality: many-to-one, direction: each row names one catalogue member }
  - { from: VerificationReport, to: DistributionObservation, cardinality: one-to-zero-or-one, direction: absent on model_free }
  - { from: VerificationReport, to: ThesisOutcome, cardinality: many-to-one, direction: each report states one outcome }
  - { from: DistributionObservation, to: RunRecord, cardinality: one-to-one, direction: summarises the ungoverned iterations of one U2 RunRecord }
  - { from: ClaimSetSignature, to: ClaimProvenance, cardinality: one-to-many, direction: a signature is a sorted multiset of provenances }
  - { from: GovernedClaimPathEvaluation, to: ClaimProvenance, cardinality: one-to-many, direction: the evaluation yields the verified provenances }
  - { from: ManifestFieldAccounting, to: GroundTruthManifest, cardinality: one-to-one, direction: accounts for one U3 manifest }
  - { from: EvaluationResultsReading, to: RunRecord, cardinality: one-to-zero-or-one, direction: the scoring run's U2 record }
  - { from: NegativeControlRegisterEntry, to: CheckIdentifier, cardinality: many-to-zero-or-one, direction: a verification_row entry names one catalogue member }
  - { from: PinnedReferenceOutput, to: CheckResult, cardinality: one-to-many, direction: supplies the reference figures to six_definitions_keep_reference_shape }
```

## The entity set in plain terms

Fourteen entries. **Declared upstream and reproduced (five):** `CheckResult` (the declared `VerificationCheck`),
`DistributionObservation`, `VerificationReport`, `NegativeControlRegisterEntry`, `PinnedReferenceOutput`.
**Enumerations (two):** `CheckIdentifier` (fourteen rows) and `ThesisOutcome` (three values).
**Unit-local value objects (seven):** `VerificationRequest`, `GovernedClaimPathHandles`, `ClaimProvenance`, `ClaimSetSignature`,
`GovernedClaimPathEvaluation`, `ManifestFieldAccounting`, `EvaluationResultsReading`.

**The four `C15` amendments, in one place:**

1. `CheckResult` gains `check_identifier`. The negative-control register pairs a row with its control by
   that identifier, and a name meant for reading is not a stable key.
2. `thesis_demonstrated: bool` becomes `thesis_outcome`, with three values. This is the model-free
   contradiction the packaging corrections register (item 2) recorded. A model-free run has no
   distribution, so a bool can only lie about it.
3. `DistributionObservation` gains `no_rate_stated_count`, `rated_run_count`,
   `statistics_undefined_reason`, `ungoverned_iteration_count`,
   `distinct_provider_request_identifier_count` and `retry_attempt_total`. Its four statistics become
   nullable. The first two carry harnesses decision `Q3`, which that unit recorded as an obligation on
   this one. The third applies the project's never-a-zero rule to a distribution with no rated runs.
   The last three stop U9 computing statistics from `C6`, which `C15` forbids.
4. `VerificationReport.distribution` becomes optional: null if and only if the run is model-free.

**No entity here is persisted.** `C15` is an in-process value type, so the project's no-JSON-float rule
does not bind it. The statistics stay decimal-valued in-process and round at presentation only.

## Sources

- `<record>/inception/domain-design/components.md` — `SelfVerificationSuite`,
  `ReferenceDenialRateSpike`, and their declared entities.
- `<record>/inception/contract-design/contract-summary.md` — `C4`, `C6`, `C10`, `C11`, `C14` (amended
  2026-09-28), `C15`, `C16`, the file rules, and the rule that consumers declare their own Protocols.
- `<record>/inception/refined-mockups/interaction-spec.md` § StatusToken, § CheckRow, § Histogram,
  § SummaryStatisticsLine; `mockups.md` § 6 and § 8.
- `<record>/inception/units-generation/unit-of-work.md` § U8.
- `<record>/construction/harnesses/functional-design/functional-design-questions.md` `Q3`, and
  `entities.md` (the obligation on `DistributionObservation`).
- `<record>/construction/packaging/nfr-requirements/corrections-register.md` item 2.
- **Built source read:** `meaninggate/foundations/run_record.py` (`ReadRunRecord`,
  `completed_run_invariant_errors`), `answer_extraction.py`, `output_vocabulary.py` (`CheckState`,
  `derive_check_state`); `meaninggate/harnesses/governed.py` (`GovernedAnswer`, `GovernedClaim`,
  `prose_rendering_digest`); `meaninggate/synthetic_data/manifest.py`, `parameters.py`;
  `meaninggate/ontology/traversal.py`, `gate.py`; `meaninggate/semantic_layer/executor.py`, `terms.py`;
  `meaninggate/refusal_evaluation/results.py`.
- **Executed:** the reference spike (digest reproduced); `git ls-files -s six-denial-rates.py`, which
  gives blob `38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb`.

## Assumptions & Open Questions

- **`ManifestFieldAccounting` exists because of `Q3`** (option A, chosen 2026-09-28).
- **`GovernedClaimPathHandles` needs the governed cohort from U9.** U9 binds it for the canonical
  question through U6's term binding. This unit reads the identifier and never re-derives it.
- **Each `C15` amendment is a change to a frozen contract by its owner.** It is listed here so the
  approval gate sees it. U9 is unbuilt, so no built consumer breaks.
- **`post_rename_path` is fixed only by its constraints.** It must be an importable name that matches
  U1's glob. The exact file name is a code-generation choice.
