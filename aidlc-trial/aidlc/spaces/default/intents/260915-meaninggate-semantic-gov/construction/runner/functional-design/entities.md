# Entities — unit `runner`

Two components. `DemonstrationRunner` sequences a run, states its cost, and owns the exit status.
`ReportComposer` assembles the seven sections from values it is handed. The unit holds no domain logic
and computes no statistic. It writes no JSON file itself, and every persisted file it causes is written
by that file's owner (`unit-of-work.md` § U9).

Four entities are declared upstream and reproduced here against that declaration, with the additions
each one needs marked inline: `RunInvocation` and `StageProgressEvent` (`DemonstrationRunner`), and
`ReportSection` and `ComparisonTableRow` (`ReportComposer`). The rest are unit-local value objects the
rules need in order to be stated exactly. **No entity here is persisted.** They are in-process values,
so the no-JSON-float rule does not bind them. It binds the files U9 causes, whose writers are U2, U3 and
U7.

U9 **consumes** `C15`'s `VerificationReport`, `CheckResult` and `DistributionObservation` as amended on
2026-09-28, `C16`'s answers, `C11`'s records and `C14`'s file. Their definitions are not repeated here.
Where an entity below reads one of them, it names the field it reads.

```yaml
entities:

  # ------------------------------------------------------------------ the invocation

  - name: RunnerCommand
    description: >
      The closed set of commands this unit exposes. C1 is amended by its owner to match (Decided Q2
      (2026-09-28)): before the amendment, C1 listed three names and called model_free "the six-rate
      divergence only".
    declared_in: this unit (C1 surface)
    allowed_values:
      - full_run          # python -m meaninggate
      - model_free        # python -m meaninggate --model-free (Decided Q2, 2026-09-28)
      - six_definitions   # python -m meaninggate.six_definitions (AC1.2.1)
      - scoring_run       # python -m meaninggate --score-refusal-evaluation --seed N --claim-count N
    constraints: >
      full_run, model_free and scoring_run map to C6 CommandName FULL_RUN, MODEL_FREE and SCORING_RUN.
      six_definitions has no C6 command name, because it opens no run and asks for no verification.

  - name: RunInvocation
    description: >
      One execution of one command. Declared in components.md with identifier invocation_identifier and
      seven attributes. It is reproduced here, and three attributes are added, each marked. It is
      in-process only and never written to disk. The C6 RunRecord is the persisted record of a full or
      scoring run.
    identifier: invocation_identifier
    owned_by: DemonstrationRunner
    attributes:
      - name: invocation_identifier
        logical_type: string
        required: true
        unique: true
        constraints: >
          For full_run and scoring_run this is also C6's run_record_identifier:
          run-<UTC ISO 8601 basic>-s<seed>. It is unique per run, and it names the run directory.
      - name: command_name
        logical_type: RunnerCommand
        required: true
      - name: seed
        logical_type: integer
        required: true
        default: 7 (Decided Q1, 2026-09-28) for full_run, model_free and six_definitions
        constraints: >
          scoring_run has no default: its seed is a required argument (refusal-evaluation Q2). A seed
          whose world binds no governed cohort or policy is refused before any model call (BR1.4).
      - name: claim_count
        logical_type: integer
        required: true
        constraints: >
          ADDED to the declared entity. It is fixed at the generator default, 20,000, for full_run,
          model_free and six_definitions, and there is no option to change it (BR1.3). For scoring_run
          it is a required argument, with no default. C17's GenerationRequest carries it.
      - name: question_text
        logical_type: string
        required: true
        constraints: >
          For full_run, U6's CANONICAL_QUESTION, unmodified (BR2.6). For scoring_run,
          evaluation_set_identifier() (BR11.2). model_free carries the canonical question but asks no
          model. six_definitions prints no question.
      - name: expected_model_call_count
        logical_type: integer
        required: true
        constraints: >
          full_run: GOVERNED_RUN_COUNT + UNGOVERNED_ITERATION_COUNT, read from U6 (23). scoring_run:
          len(EVALUATION_SET) (49 today). model_free and six_definitions: 0.
      - name: expected_duration_seconds
        logical_type: pair of integers (low, high)
        required: true
        constraints: >
          A range fixed at code generation from measurement (BR3.2). It is never computed from the
          current run.
      - name: exit_status
        logical_type: ExitStatus
        required: false
        constraints: Set once, by BR10.1, after the last section is composed.
      - name: failed_check_count
        logical_type: integer
        required: false
        constraints: >
          Read from VerificationReport.failed_count. U9 never computes it (BR8.3). It is null where no
          report exists: six_definitions, scoring_run, and any run that stopped before verification.
      - name: exit_reason
        logical_type: ExitReason
        required: false
        constraints: ADDED. The words of the trailer are chosen from it (BR10.3).
      - name: output_layout
        logical_type: OutputLayout
        required: true
        constraints: ADDED. Every path the invocation reads or causes to be written.
    references:
      - entity: RunRecord
        owned_by: RunRecordStore (U2)
        relationship: a full_run or scoring_run invocation opens exactly one RunRecord; other commands open none

  - name: ModelAccessSettings
    description: >
      Where the model configuration comes from. It is unit-local, and it is turned into U2's
      ModelInvocationConfiguration once per invocation. model_free and six_definitions never build one.
      Decided Q11 (2026-09-28).
    identifier: none
    owned_by: DemonstrationRunner
    attributes:
      - name: model_identifier
        logical_type: string
        required: true
        constraints: From MEANINGGATE_MODEL_IDENTIFIER. It has no default (Decided Q11, 2026-09-28), and an unset value is a start-up failure (BR1.6).
      - name: region
        logical_type: string
        required: true
        default: us-east-1
        constraints: From MEANINGGATE_MODEL_REGION.
      - name: temperature
        logical_type: decimal string
        required: true
        default: "0.7"
        constraints: From MEANINGGATE_MODEL_TEMPERATURE. It is carried as a string end to end and never parsed to a float (no-JSON-float rule, C6).
      - name: max_tokens
        logical_type: integer
        required: true
        constraints: A module constant, the same for both harnesses (TC-5).

  - name: OutputFlags
    description: The two output flags, resolved once at start-up into U2's TerminalCapabilityProfile.
    identifier: none
    owned_by: DemonstrationRunner
    attributes:
      - name: colour
        logical_type: enumeration
        required: true
        allowed_values: [auto, always, never]
        default: auto
        constraints: --no-color is an alias for never (C1, interaction-spec OutputContext).
      - name: progress
        logical_type: enumeration
        required: true
        allowed_values: [auto, inline, append]
        default: auto
        constraints: >
          A C1 addition by its owner (Decided Q5 (2026-09-28)). TERM=dumb resolves auto to append. Colour and progress
          are independently reachable.

  - name: OutputLayout
    description: Every path an invocation touches, fixed before any work starts.
    identifier: none
    owned_by: DemonstrationRunner
    attributes:
      - name: output_root
        logical_type: directory path
        required: true
        default: meaninggate-output/ under the invocation directory
        constraints: >
          Not ignored by git, following .gitignore's recorded decision that run-record.jsonl stays
          visible (refusal-evaluation NFR9.1).
      - name: run_directory
        logical_type: directory path or null
        required: false
        constraints: >
          output_root/runs/<invocation_identifier>/ for full_run and model_free. It must not already
          exist. It is null for six_definitions and scoring_run.
      - name: manifest_path
        logical_type: file path or null
        required: false
        constraints: run_directory/ground-truth-manifest.json, written by U3's writer (C4).
      - name: run_record_path
        logical_type: file path or null
        required: false
        constraints: run_directory/run-record.jsonl for full_run, written by U2's store (C6). Null for model_free, because C6 writes no record for it.
      - name: warehouse_path
        logical_type: file path
        required: true
        constraints: >
          meaninggate-warehouse/<invocation_identifier>.duckdb. The directory is ignored by git. The
          file is created fresh for each run (SR-3) and removed when the run ends.
      - name: scoring_results_path
        logical_type: file path
        required: true
        constraints: output_root/refusal-evaluation-results.json (C14). It has the same fixed path for the writer (scoring_run) and every reader (full_run, model_free).
      - name: scoring_record_path
        logical_type: file path
        required: true
        constraints: output_root/refusal-evaluation-run-record.jsonl. scoring_run creates it with exclusive create (BR11.3).

  - name: PreflightRefusal
    description: A reason not to start, detected after the header is printed and before any generation or model call.
    identifier: none
    owned_by: DemonstrationRunner
    attributes:
      - name: refusal_kind
        logical_type: enumeration
        required: true
        allowed_values:
          - model_identifier_not_configured
          - credentials_not_found
          - seed_binds_no_governed_term
          - scoring_record_exists
          - run_directory_exists
          - invalid_arguments
      - name: message_lines
        logical_type: ordered collection of string
        required: true
        constraints: >
          Project-authored text. The credential kinds name what to configure and the model-free command,
          as a runnable line (FR9.8, AC4.3.1). A scoring_record_exists refusal names the file and says to
          move it aside, never delete it.

  # ------------------------------------------------------------------ progress

  - name: StageProgressEvent
    description: >
      One stage boundary. It is declared in components.md, and four attributes are added, each marked.
      It is rendered on stdout by U9 and by nothing else (BR4.5).
    identifier: event_identifier
    owned_by: DemonstrationRunner
    attributes:
      - name: event_identifier
        logical_type: string
        required: true
      - name: invocation_identifier
        logical_type: string
        required: true
      - name: stage_name
        logical_type: enumeration
        required: true
        allowed_values:
          - generating_world
          - building_warehouse
          - validating_ontology       # Decided Q4, 2026-09-28
          - governed_harness          # the governed claim path on model_free
          - ungoverned_harness        # "not run (no model access)" on model_free
          - verifying_against_ground_truth
          - scoring_evaluation_set    # scoring_run only
      - name: boundary_kind
        logical_type: enumeration
        required: true
        allowed_values: [started, finished, not_run]
      - name: emitted_at
        logical_type: ISO 8601 string
        required: true
      - name: stage_ordinal
        logical_type: integer
        required: true
        constraints: ADDED. Rendered as [n/total].
      - name: stage_total
        logical_type: integer
        required: true
        constraints: ADDED. Six for full_run and model_free (Decided Q4, 2026-09-28). Four for scoring_run.
      - name: summary_text
        logical_type: string or null
        required: false
        constraints: >
          ADDED. The figure shown on a finished line, for example the line count, the column count, the
          gate outcome, or the row counts. It is project-authored and taken from values other units
          returned.

  - name: IterationProgressEvent
    description: >
      One model-call iteration starting or finishing, received from a harness or from U7's scoring
      through the progress callback (Decided Q6, 2026-09-28). It is unit-local.
    identifier: none
    owned_by: DemonstrationRunner
    attributes:
      - name: harness_kind
        logical_type: U2 HarnessKind
        required: true
      - name: ordinal
        logical_type: integer
        required: true
        constraints: 1-based. It never advances on a retry (AC4.1.3).
      - name: total
        logical_type: integer
        required: true
      - name: boundary_kind
        logical_type: enumeration
        required: true
        allowed_values: [started, finished]
      - name: outcome_kind
        logical_type: U2 OutcomeKind or null
        required: false
        constraints: Null on started.
      - name: error_class
        logical_type: U2 ModelErrorClass or null
        required: false
      - name: retry_attempts
        logical_type: integer
        required: false
        constraints: From the iteration's RunIteration. C6 records no per-retry cause, so none is rendered.
      - name: presented_rate
        logical_type: string or null
        required: false
        constraints: >
          Ungoverned only. It comes from the UngovernedAnswer's extracted_rate, which U6 obtained through
          U2's one extractor, and it is formatted to one decimal place with a % suffix. U9 never extracts
          a figure from prose.

  # ------------------------------------------------------------------ composition

  - name: ReportSection
    description: One of the seven sections. It is declared in components.md and reproduced here.
    identifier: section_identifier
    owned_by: ReportComposer
    attributes:
      - name: section_identifier
        logical_type: string
        required: true
      - name: section_name
        logical_type: enumeration
        required: true
        allowed_values: [RUN, PROGRESS, CONTRAST, UNGOVERNED, GOVERNED, VERIFICATION, SIX DEFINITIONS]
        constraints: >
          These seven, in this order (FR9.2, AC4.1.7). The scoring command's summary heading is
          REFUSAL EVALUATION. It is emitted only by scoring_run, so the seven-heading sequence that a
          completed full run must show is untouched (BR11.5).
      - name: ordinal
        logical_type: integer
        required: true
        min: 1
        max: 7
      - name: heading_text
        logical_type: string
        required: true
        constraints: '"--- " + name + " " then hyphens to exactly 76 characters.'
      - name: body_lines
        logical_type: ordered collection of string
        required: true
        constraints: Each line is ASCII and at most 80 characters, with no trailing whitespace (BR13.1, BR13.2).

  - name: ComparisonTableRow
    description: >
      One row of CONTRAST. It is declared in components.md and reproduced here, with the labels fixed.
    identifier: row_identifier
    owned_by: ReportComposer
    attributes:
      - name: row_identifier
        logical_type: enumeration
        required: true
        allowed_values:
          - denial_rate
          - dollars_at_risk
          - root_cause
          - accountable_party
          - reproducible
          - verifiable
        constraints: Six rows. FR9.4's five, plus accountable_party, which is additive (mockups.md § 5.1).
      - name: row_label
        logical_type: string
        required: true
      - name: governed_cell
        logical_type: string
        required: true
        constraints: Never blank, a dash, a zero or a symbol (AC2.1.5).
      - name: ungoverned_cell
        logical_type: string
        required: true
        constraints: >
          Never a single run's value (AC2.2.4). It is a range with its run count, a statement that the
          value is not summarised, or "not run (no model access)".

  - name: EvaluationSubsection
    description: >
      The lines U9 adds beneath the refusal_evaluation_results_well_formed row. They are unit-local (Decided
      Q8 (2026-09-28)).
    identifier: none
    owned_by: ReportComposer
    attributes:
      - name: row_state
        logical_type: U2 CheckState
        required: true
        constraints: Read from the C15 row, which is found by check_identifier.
      - name: canonical_correctness_line
        logical_type: string or null
        required: false
        constraints: Present only when the row is PASS. Its wording follows BR8.7.
      - name: refusal_token_limit_line
        logical_type: string or null
        required: false
        constraints: Present when the row is PASS (refusal-evaluation Q8).
      - name: absent_line
        logical_type: string or null
        required: false
        constraints: Present only when the row is SKIPPED. It names the opt-in scoring command.

  - name: ErrorBlockContent
    description: A fatal condition that stops the run, rendered after the header (interaction-spec ErrorBlock).
    identifier: none
    owned_by: DemonstrationRunner
    attributes:
      - name: cause
        logical_type: string
        required: true
        constraints: >
          One plain sentence. Provider text never reaches it: U6 translates provider errors, and U2's
          fatal_message supplies the model identifier and region.
      - name: remedy_lines
        logical_type: ordered collection of string
        required: true
      - name: alternative_command
        logical_type: string or null
        required: false
        constraints: >
          The model-free command as a runnable line, for the credential kinds (FR9.8). The command is
          python -m meaninggate --model-free (Decided Q2 (2026-09-28)).
      - name: diagnostic_lines
        logical_type: ordered collection of string
        required: false
        constraints: >
          The V1 check and the rejected governed prose, passed through render_untrusted. Shown for
          diagnosis and never written to any file (harnesses finding F7, BR10.5).

  - name: ExitStatus
    description: The closed register (C1, AC3.4.5).
    declared_in: this unit
    allowed_values: [0, 1, 2]
    constraints: 1 outranks 2, and 2 outranks 0. No run produces a status outside this set, including an argument error (BR10.2).

  - name: ExitReason
    description: Why the status was chosen. The words of the trailer come from it.
    declared_in: this unit
    allowed_values:
      - all_good                   # 0, full_run
      - model_free_complete        # 0, model_free (Decided Q9, 2026-09-28)
      - six_definitions_complete   # 0, six_definitions
      - scoring_complete           # 0, scoring_run
      - check_failed               # 1
      - could_not_start            # 1, a PreflightRefusal
      - could_not_complete         # 1, a fatal error after start-up (Decided Q9, 2026-09-28)
      - spread_outside_band        # 1, six_definitions only
      - thesis_not_demonstrated    # 2

relationships:
  - { from: RunInvocation, to: RunnerCommand, cardinality: many-to-one, direction: each invocation runs one command }
  - { from: RunInvocation, to: OutputLayout, cardinality: one-to-one, direction: fixed before work starts }
  - { from: RunInvocation, to: ModelAccessSettings, cardinality: one-to-zero-or-one, direction: full_run and scoring_run only }
  - { from: RunInvocation, to: OutputFlags, cardinality: one-to-one, direction: resolved once at start-up }
  - { from: RunInvocation, to: PreflightRefusal, cardinality: one-to-zero-or-one, direction: a refused invocation carries its reason }
  - { from: RunInvocation, to: StageProgressEvent, cardinality: one-to-many, direction: emitted in stage order }
  - { from: RunInvocation, to: IterationProgressEvent, cardinality: one-to-many, direction: received from the harnesses and U7 }
  - { from: RunInvocation, to: ReportSection, cardinality: one-to-many, direction: seven for full_run and model_free, one for six_definitions }
  - { from: ReportSection, to: ComparisonTableRow, cardinality: one-to-many, direction: CONTRAST holds exactly six }
  - { from: ReportSection, to: EvaluationSubsection, cardinality: one-to-zero-or-one, direction: VERIFICATION holds at most one }
  - { from: RunInvocation, to: ErrorBlockContent, cardinality: one-to-zero-or-one, direction: a stopped run carries one }
  - { from: RunInvocation, to: ExitReason, cardinality: one-to-one, direction: every invocation ends with exactly one }
  - { from: ExitReason, to: ExitStatus, cardinality: many-to-one, direction: each reason maps to one status }
```

## The entity set in plain terms

There are fourteen entries.

- **Declared upstream and reproduced (four):** `RunInvocation`, `StageProgressEvent`, `ReportSection`
  and `ComparisonTableRow`.
- **Enumerations (three):** `RunnerCommand` (four commands), `ExitStatus` (three statuses) and
  `ExitReason` (nine reasons).
- **Unit-local value objects (seven):** `ModelAccessSettings`, `OutputFlags`, `OutputLayout`,
  `PreflightRefusal`, `IterationProgressEvent`, `EvaluationSubsection` and `ErrorBlockContent`.

**Additions to declared entities, in one place.**

- `RunInvocation` gains `claim_count`, `exit_reason` and `output_layout`.
- `StageProgressEvent` gains `stage_ordinal`, `stage_total` and `summary_text`.

Each addition is needed to state a rule exactly. None changes a contract another unit reads.

**What U9 reads rather than owns.**

- It reads each C15 row by `check_identifier`, never by name. This is C15 amendment 1.
- It reads `thesis_outcome`, never a boolean. This is amendment 2, and it is the only input to exit
  `2`.
- It reads `failed_count`, which counts FAIL only. This is amendment 3, and it is the only input to
  exit `1` from a check.
- It reads `distribution` as None exactly when the run is model-free. This is amendment 4, and a report
  that breaks it is refused (BR8.4).

## Sources

- `<record>/inception/domain-design/components.md` — `DemonstrationRunner`, `ReportComposer`, and the
  four declared entities.
- `<record>/inception/contract-design/contract-summary.md` — `C1`, `C6`, `C11`, `C14`, `C15` (amended
  2026-09-28), `C16`, `C17`, and the file rules.
- `<record>/inception/refined-mockups/interaction-spec.md` — `OutputContext`, `SectionHeader`,
  `ComparisonTable`, `ErrorBlock` and `VerdictTrailer`. `design-system-mapping.md` § 9 and § 10.
- `<record>/inception/units-generation/unit-of-work.md` § U9.
- `<record>/construction/refusal-evaluation/nfr-requirements/security-requirements.md` — Owed to other
  units.
- `<record>/construction/verification/nfr-design/security-design.md` — Owed to other units.
- **Built source read:** `meaninggate/foundations/run_record.py` (`CommandName`, `HarnessKind`,
  `OutcomeKind`, `ModelErrorClass`, `RunRecordStore.open_run`), `output_vocabulary.py`,
  `model_client.py` (`ModelInvocationConfiguration`); `meaninggate/harnesses/governed.py`
  (`GOVERNED_RUN_COUNT`), `ungoverned.py` (`UNGOVERNED_ITERATION_COUNT`), `question.py`;
  `meaninggate/refusal_evaluation/evaluation_set.py`, `questions.py`, `scoring.py`
  (`SCORING_RECORD_FILE_NAME`); `meaninggate/verification/request.py`, `report.py`, `catalogue.py`;
  `tests/harnesses/test_live.py` (the environment variables).

## Assumptions & Open Questions

- **Decided 2026-09-28.** `RunnerCommand.model_free` follows `Q2`, `OutputFlags.progress` `Q5`,
  `ModelAccessSettings` `Q11`, the `validating_ontology` stage `Q4`, `IterationProgressEvent` `Q6`,
  `EvaluationSubsection` `Q8`, the default seed `Q1`, and `could_not_complete` and
  `model_free_complete` `Q9`. `IterationProgressEvent` relies on the callback U6 and U7 gain first at
  code generation (`Q12`).
- **The run identifier embeds a wall-clock time.** It is unique per run on one machine. It is not
  deterministic, and nothing requires it to be: `TC-7` binds generation, and `C6` and `C14` are never
  byte-identical.
- **`REFUSAL EVALUATION` is an eighth heading literal, used by the scoring command only.**
  `interaction-spec.md` types `SectionHeader.name` as one of seven, and that type is widened here. No
  acceptance criterion enumerates the scoring command's headings. `AC4.1.7` binds a completed full run.
