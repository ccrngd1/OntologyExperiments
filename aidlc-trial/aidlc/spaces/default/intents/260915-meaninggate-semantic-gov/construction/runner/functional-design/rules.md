# Business Rules — unit `runner`

There are sixteen groups:

| Group | Covers |
|---|---|
| `BR1` | The command surface (`C1`) |
| `BR2` | Run sequencing |
| `BR3` | The run header and its estimate |
| `BR4` | Progress |
| `BR5` | The comparison table |
| `BR6` | The ungoverned section |
| `BR7` | The governed section |
| `BR8` | The verification section |
| `BR9` | The six definitions and the dedicated command |
| `BR10` | Exit statuses, the trailer and the error block |
| `BR11` | The scoring command |
| `BR12` | Output files |
| `BR13` | Text, width and colour |
| `BR14` | The README and `--help` |
| `BR15` | U9's own suite obligations |
| `BR16` | Changes owed to other units and to upstream text |

Two principles run through every group:

- **U9 computes no statistic and re-derives no verdict.** Every number it prints was produced by U3, U5,
  U6, U7 or U8, and every token it prints is the state of a `C15` row.
- **U9 holds no SQL, no cache and no model fallback.**

Rules that depend on a question in `functional-design-questions.md` follow the answer the human chose
on 2026-09-28, and cite it as "Decided Q<n> (2026-09-28)".

```yaml
rules:

  # ------------------------------------------------------------ BR1: the command surface

  - id: BR1.1
    statement: >
      Four commands exist, all run with python -m from the repository root: the full run
      (python -m meaninggate), the model-free run (python -m meaninggate --model-free), the dedicated
      six-rate command (python -m meaninggate.six_definitions), and the opt-in scoring run
      (python -m meaninggate --score-refusal-evaluation --seed N --claim-count N). Decided Q2 (2026-09-28).
    category: policy
    applies_to: RunnerCommand, C1
    trigger: Every invocation
    logic: >
      IF the invocation names none of the four, THEN it is an argument error (BR1.9). No console script
      is declared, because that would add an install step beyond pip install -r requirements.txt
      (LC-2). The scoring run is never reached from the full or model-free run.
    violation_behaviour: >
      An unrecognised command exits 1 with the usage and the trailer. C1 is amended by its owner,
      because as written it names three commands and calls model_free "the six-rate divergence only".
    source: C1, FR9.1, FR4.4, AC1.2.1, AC4.1.1, LC-2, packaging corrections register item 2, Q2

  - id: BR1.2
    statement: >
      The model-free run executes every stage without a model and renders all seven sections. It
      generates the world, builds the warehouse, gates the world (Decided Q4, 2026-09-28), evaluates the governed
      claim path, and verifies through U8's verify_model_free. It writes no run record. Decided Q2 (2026-09-28).
    category: policy
    applies_to: RunnerCommand.model_free
    trigger: python -m meaninggate --model-free
    logic: >
      IF the command is model_free, THEN no ModelAccessSettings is read, no credential is resolved, no
      ModelClient is built, no RunRecord is opened, and the ungoverned side of every section states
      "not run (no model access)". The rows that need a model are SKIPPED by U8, and U9 renders them.
    violation_behaviour: >
      Constructing a client or opening a socket on this path fails U9's guarded test (BR15.1). Opening
      a record raises U2's RunRecordError, because C6 writes none for model_free.
    source: FR4.5, NFR8, C6, C15 amendment 4, mockups.md 8.5, verification NFR Q1, Q2

  - id: BR1.3
    statement: >
      The full run, the model-free run and the six-rate command default to seed 7 (Decided Q1, 2026-09-28), and
      --seed overrides it. They always use the generator's default claim count of 20,000, and offer no
      option to change it.
    category: policy
    applies_to: RunInvocation.seed, RunInvocation.claim_count
    trigger: Argument parsing
    logic: >
      IF --seed is absent, THEN the seed is 7. The claim count is GeneratorParameters' default, read from
      U3 and never restated as a literal. A fixed size keeps three things true: U8's shape row is
      evaluated at its calibrated size (verification Q8), the six-rate command and the full run use the
      same world (AC1.2.3), and U6's money rule never meets a sub-$0.05M figure (harnesses finding F4;
      $2.1M was measured at seed 7).
    violation_behaviour: >
      With seed 42 the default run would fail every canonical governed answer, because that world binds
      no governed policy (harnesses finding F2). BR1.4 refuses such a seed before any model call.
    source: harnesses code-generation review-01 F2 and F4, verification functional-design Q8, AC1.2.3, Q1

  - id: BR1.4
    statement: >
      The full, model-free and scoring runs bind the governed cohort and policy from the generated world
      through U6's bind_governed_terms, straight after generation and before the warehouse load or any
      model call. A world that binds neither is refused.
    category: validation
    applies_to: full_run, model_free, scoring_run
    trigger: Stage 1, immediately after generation
    logic: >
      IF cohort_identifier or policy_identifier raises GovernedTermUnavailable, THEN the run stops with a
      PreflightRefusal of kind seed_binds_no_governed_term. The refusal names the seed and U6's reason,
      and says that the default seed binds. The six-rate command binds nothing and is not refused.
    violation_behaviour: >
      Exit 1, could_not_start. No warehouse is loaded and no model is called (refusal-evaluation Q2's
      preflight, applied to every command that needs the terms). Measured: seeds 1, 3 and 7 bind; seeds
      2, 5, 11 and 42 do not, at 300 and at 20,000 claims.
    source: harnesses F2, refusal-evaluation functional-design Q2, verification code-summary (the fourth handle)

  - id: BR1.5
    statement: >
      The model configuration comes from the environment. MEANINGGATE_MODEL_IDENTIFIER is required.
      MEANINGGATE_MODEL_REGION defaults to us-east-1, and MEANINGGATE_MODEL_TEMPERATURE defaults to the
      decimal string "0.7". Decided Q11 (2026-09-28).
    category: policy
    applies_to: ModelAccessSettings
    trigger: full_run and scoring_run start-up
    logic: >
      IF the command is full_run or scoring_run, THEN the settings are read once, and one U2
      ModelInvocationConfiguration is built from them. The temperature is never parsed to a float. The
      model-free run and the six-rate command never read these variables.
    violation_behaviour: >
      An unset model identifier is a PreflightRefusal of kind model_identifier_not_configured (BR1.6).
      The repository never stores a credential or a key (construction phase Security).
    source: U2 tech-stack decisions (the model identifier and region are U9's configuration surface), tests/harnesses/test_live.py, TC-5, Q11

  - id: BR1.6
    statement: >
      The full and scoring runs check model access after the header prints and before stage 1. That
      means the model identifier is set, and credentials resolve through the standard AWS chain. The
      check goes through a function U6's transport module exports, so boto3 stays inside the one egress
      module.
    category: validation
    applies_to: DemonstrationRunner start-up
    trigger: After the RUN section, before any generation
    logic: >
      IF the identifier is unset or no credentials resolve, THEN the run prints an ErrorBlock and the
      trailer, and exits 1. The ErrorBlock names what to configure, and names the model-free command as
      a runnable line. The check constructs no client and calls no model. Credentials that are present
      but denied are detected at the first call instead, and U2 and U6 fail it fast, naming the model
      identifier and region (AC4.3.2).
    violation_behaviour: >
      Exit 1, could_not_start (C1 startup_failure). Without the check, a missing credential surfaces as
      U6's access-denied translation after an 85-second warehouse load, with the wrong message.
    source: FR9.8, AC4.3.1, C1 startup_failure, mockups.md 11, harnesses transport (NoCredentialsError is translated as access denied)

  - id: BR1.7
    statement: >
      Output is controlled by --color auto|always|never (--no-color is an alias for never) and by
      --progress auto|inline|append (Decided Q5, 2026-09-28). Both are resolved once, at start-up, into U2's
      TerminalCapabilityProfile.
    category: policy
    applies_to: OutputFlags
    trigger: Start-up, before the first byte is written
    logic: >
      Colour is on if --color is always, or if it is auto and stdout is a terminal, NO_COLOR is unset and
      TERM is not dumb. In-place rewriting is on if --progress is inline, or if it is auto and stdout is
      a terminal and TERM is not dumb. The decision is never re-checked mid-run.
    violation_behaviour: >
      Re-checking mid-run would make the output depend on when a line was written. U2's built
      resolution ignores TERM=dumb for progress and has no progress override; U2 gains both
      (BR16.2).
    source: C1 flags, interaction-spec OutputContext, mockups.md 1.3, U2 resolve_terminal_capability, Q5

  - id: BR1.8
    statement: >
      --help states the four commands, the three exit statuses with their precedence, and the 80-column
      assumption.
    category: policy
    applies_to: C1
    trigger: --help
    logic: >
      IF --help is given, THEN the text lists 0 all good, 1 the demo is broken or could not run, and 2
      the thesis was not demonstrated, and states that 1 outranks 2. It exits 0.
    violation_behaviour: The help text is asserted against the exit register literal (BR15.3).
    source: AC3.4.5, C1 documented_in

  - id: BR1.9
    statement: >
      An argument error exits 1, never 2. The argument parser's default status of 2 is overridden.
    category: constraint
    applies_to: ExitStatus
    trigger: Unparseable or conflicting arguments
    logic: >
      IF arguments do not parse, a scoring run lacks --seed or --claim-count, or two commands are
      combined, THEN the usage is printed with the trailer "the demo could not run", and the status is 1.
    violation_behaviour: >
      Left alone, the parser's status 2 would tell a script "the thesis was not demonstrated" about a
      typo, and would break AC3.4.5's closed register.
    source: AC3.4.5, C1 closed_set

  # ------------------------------------------------------------ BR2: run sequencing

  - id: BR2.1
    statement: >
      A full run proceeds in a fixed order:
      1. the header and preflight;
      2. generation, and the manifest written by U3;
      3. the warehouse loaded fresh;
      4. the graph materialised, and the world gated (Decided Q4, 2026-09-28);
      5. three governed runs;
      6. twenty ungoverned iterations;
      7. the completion record;
      8. verification;
      9. composition, then the trailer.
    category: policy
    applies_to: DemonstrationRunner
    trigger: python -m meaninggate
    logic: >
      The seven sections are composed after the work, from values, and printed in FR9.2's order. The
      PROGRESS section streams while the work runs. The governed harness runs before the ungoverned one,
      following the mockup's stage order.
    violation_behaviour: >
      Any other order either verifies an open record (BR2.8) or breaks the connection rule (BR2.2).
    source: FR9.1, FR9.2, AC4.1.1, AC4.1.7, components.md DemonstrationRunner

  - id: BR2.2
    statement: >
      At most one connection to the run's warehouse file is open at any time. The governed phase's
      writable connection is closed before the ungoverned phase opens its confined one. Verification
      then opens a fresh writable connection and a fresh executor.
    category: constraint
    applies_to: ClaimWarehouse connections
    trigger: Stages 4 to 6
    logic: >
      IF a connection with one configuration is open, THEN none with another configuration is opened on
      the same file. Each phase closes its connection in a finally block.
    violation_behaviour: >
      Measured: DuckDB raises "Can't open a connection to same database file with a different
      configuration than existing connections", in either order. U6's live check L1 opens both at once,
      has never run, and would fail on this. That is recorded in functional-spec.md and is not U9's to fix.
    source: SR-3 (packaging corrections register item 8), harnesses cicd-pipeline (the confined connection), measured at this stage

  - id: BR2.3
    statement: >
      One ModelClient, built once by U6's build_model_client from one ModelInvocationConfiguration,
      serves both harnesses. U9 constructs no ModelClient, transport or provider client any other way.
    category: constraint
    applies_to: DemonstrationRunner
    trigger: Before stage 5 of a full run, and before scoring
    logic: >
      IF the runner needs a model client, THEN it calls build_model_client(configuration) exactly once.
      Both harnesses receive that instance.
    violation_behaviour: >
      A U9 suite check scans the runner package for ModelClient(, BedrockConverseTransport( and boto3
      use, with a planted violation as its control (harnesses cicd-pipeline, U9 row).
    source: TC-5, AC8.1.3, harnesses cicd-pipeline U9 obligation, harnesses security-design (one constructor)

  - id: BR2.4
    statement: >
      The full and model-free runs pass the run's own world through U4's gate at stage 3, before any
      model call. Decided Q4 (2026-09-28).
    category: validation
    applies_to: full_run, model_free
    trigger: Stage 3
    logic: >
      IF the outcome is Conformant, THEN the run continues and the stage line reads "0 violations". IF it
      is NonConformant, THEN the run stops with its violated shapes named. IF it is a ValidationError,
      THEN the run stops with the error's cause, stated as a validation error and not as a semantic
      rejection. The gate call is never wrapped in a broad except. The six-rate command does not gate.
    violation_behaviour: >
      Exit 1, could_not_complete (Decided Q9, 2026-09-28). Measured cost is 142.8 s on the default world, which was
      Conformant.
    source: FR5 (the build gate), FR5.6, mockups.md 4.1 stage 3, team.md Code Style (three gate outcomes), Q4

  - id: BR2.5
    statement: >
      U9 supplies one UTC wall-clock callable. It returns an ISO 8601 string to the second, suffixed Z.
      Both harnesses and U7 receive it and call it once per invocation. U9 calls it itself only for the
      header's started_at and the completion's completed_at.
    category: policy
    applies_to: clock injection
    trigger: Harness and scoring construction
    logic: >
      IF a harness is constructed, THEN it receives the clock and never a fixed timestamp. No iteration's
      timestamp is derived from the run header.
    violation_behaviour: >
      A shared start time on all twenty iterations would be fabricated evidence in an anti-replay
      criterion (harnesses security-design, human decision at review iteration 2).
    source: AC2.2.2, harnesses security-design (runner-injected clock), harnesses cicd-pipeline U9 obligation

  - id: BR2.6
    statement: >
      The header's question_text is U6's CANONICAL_QUESTION, passed unmodified. U9 never builds, trims,
      re-wraps or re-encodes it before handing it on. Both harnesses read it from U6's single definition.
    category: constraint
    applies_to: RunRecord.question_text, the RUN section
    trigger: Opening a full run
    logic: >
      IF a full run opens its record, THEN question_text is CANONICAL_QUESTION, byte for byte. The header
      display wraps a copy for printing and never changes what was recorded.
    violation_behaviour: >
      A U9 test asserts byte equality between the recorded question_text and CANONICAL_QUESTION. U6's
      check 58 already asserts both harnesses send the same bytes.
    source: FR7.5, AC8.1.4, AC4.1.6, harnesses functional-design BR3.1, harnesses F3 (the reworded question)

  - id: BR2.7
    statement: >
      The full run's RunRecord header has command_name FULL_RUN, the run seed, CANONICAL_QUESTION, the
      configuration's model identifier and temperature, and an expected_model_call_count of
      GOVERNED_RUN_COUNT plus UNGOVERNED_ITERATION_COUNT, both read from U6. Its run_record_identifier is
      the invocation identifier.
    category: calculation
    applies_to: RunRecord for full_run
    trigger: Stage 4 begins
    logic: >
      The estimate is the sum of two U6 constants: 3 + 20 = 23. It is never a U9 literal, so the header
      cannot drift from the harnesses.
    violation_behaviour: >
      A literal 23 would survive a change to either constant, and AC4.1.3 would then compare the record
      against a stale estimate.
    source: FR9.3, AC4.1.2, AC4.1.3, C6 run_record

  - id: BR2.8
    statement: >
      When both harnesses return normally, U9 appends the RunCompletion before it invokes verification.
      Its iteration_count is the number of iterations the two harnesses reported, counted from their
      return values, and never from reading the file back.
    category: constraint
    applies_to: RunCompletion, verify_full_run
    trigger: After stage 5, before stage 6
    logic: >
      iteration_count is the number of UngovernedRunOutcome.iterations plus the number of governed runs
      the harness completed. THEN store.close_run is called, and only after that verify_full_run.
    violation_behaviour: >
      Verifying first fails every full run on U8's BR5.3. Deriving the count from the file would turn
      U8's comparison of completion count against iterations present into a tautology (project.md
      Testing Posture).
    source: verification BR5.3 and NFR4.4 (owed to U9), C6 run_completion, project.md Testing Posture

  - id: BR2.9
    statement: >
      If a stage raises one of the typed errors, the run stops. No completion record is appended,
      verification is not invoked, and the ErrorBlock and trailer print. The typed errors are U3's
      ManifestError or WarehouseError, U4's ValidationError or TraversalError, U5's ExecutionError, U6's
      GovernedRunFailed, GovernedAnswerRejected, GovernedTurnCeilingExhausted or UngovernedRunAbandoned,
      U2's RunRecordError, U7's ScoringRefused or EvaluationSetInvalid, and U8's
      EvaluationResultsMalformed.
    category: policy
    applies_to: DemonstrationRunner
    trigger: Any stage raising a typed error
    logic: >
      Each typed error maps to an ErrorBlock naming its cause. U9 never retries a call, never catches an
      error in order to continue, never turns one into a row, and never substitutes an answer. A missing
      completion record is itself the record that the run stopped (C6).
    violation_behaviour: >
      Exit 1, could_not_complete (Decided Q9, 2026-09-28). A retried or defaulted failure would be the silent
      fallback FR7.7 forbids.
    source: FR7.6, FR7.7, AC4.3.4, C4 and C6 read-failure policy, construction phase Error Handling, Q9

  - id: BR2.10
    statement: >
      U9 builds the VerificationRequest from the run's own objects:
      - the manifest path U3 wrote;
      - the run's GenerationRequest;
      - handles with a fresh executor and a traversal over the run's graph;
      - the cohort and policy identifiers bound by bind_governed_terms, never a literal;
      - the record path, for a full run only;
      - the three GovernedAnswer objects, unmodified and in run order;
      - gate_fixture_seed equal to the run seed;
      - the two fixed scoring paths.
    category: constraint
    applies_to: VerificationRequest
    trigger: Stage 6
    logic: >
      IF the run is model_free, THEN run_record_path is None and governed_answers is empty, which U8's
      request refuses otherwise.
    violation_behaviour: >
      A cohort or policy passed as a constant would let a different seed pass through a shared value,
      which U8's BR2.6 exists to catch.
    source: verification code-summary (governed_policy_identifier owed to U9), verification entities GovernedClaimPathHandles, C17

  - id: BR2.11
    statement: >
      The runner lives in meaninggate/runner/. It is the only package that imports U6's ungoverned
      harness, and it reaches every harness name through meaninggate.harnesses, never through
      governed_terms directly. ReportComposer imports only U2's output vocabulary and its own value
      types, never a harness, the verifier, the semantic layer or the ontology.
    category: constraint
    applies_to: meaninggate/runner/
    trigger: The package-wide import-graph checks
    logic: >
      IF any module outside meaninggate/runner/ reaches meaninggate.harnesses.ungoverned, OR the composer
      imports beyond the vocabulary, THEN the confinement claim or the composer's boundary is false.
    violation_behaviour: >
      This makes U8's check V20 bite in both directions for the first time: the reverse half has been
      vacuous until the runner existed.
    source: ADR-011, AC9.2.1, harnesses BR6.2, verification SD4 (owed to U9), harnesses code-summary item 12, components.md ReportComposer

  - id: BR2.12
    statement: >
      The runner holds no SQL. It builds no query text, makes no execute call, and imports no database
      driver except under TYPE_CHECKING. It obtains connections only through ClaimWarehouse, and every
      figure only through MetricQueryExecutor.compute or a harness.
    category: constraint
    applies_to: meaninggate/runner/
    trigger: U8's package-wide SQL-role scan
    logic: >
      IF the scan finds an execute-family call or a driver import in the runner, THEN the recorded SQL
      roles are breached.
    violation_behaviour: >
      Fails U8's V26, whose measured role counts stay unchanged: construction 4/2/5, execution 2/2/4,
      and 3 driver imports.
    source: team.md Code Style (free-form SQL in exactly two places), TC-8, ADR-011, verification BR9.2

  - id: BR2.13
    statement: >
      Importing meaninggate.runner or meaninggate.six_definitions has no side effect. It resolves no
      credential, constructs no client, opens no file, draws no random number and mutates no global
      state.
    category: constraint
    applies_to: meaninggate/runner/, meaninggate/six_definitions.py
    trigger: Import
    logic: >
      Every side effect happens inside a function called by the entry point.
    violation_behaviour: Fails U8's package-wide import-purity check, and U6's check 16 pattern applied to the runner.
    source: team.md Code Style (no module-level side effects), US9.3, NFR8

  - id: BR2.14
    statement: >
      The runner holds no response cache, no replay path and no recorded distribution for display.
      Every ungoverned iteration shown is a live, distinct model call made in this run.
    category: constraint
    applies_to: DemonstrationRunner
    trigger: Design-wide
    logic: >
      IF model access is absent, THEN the full run fails at start-up and names the model-free command.
      It never falls back to earlier results.
    violation_behaviour: >
      A cache would manufacture variance that was not observed. That is forbidden, and harnesses Q1
      decided that no cache exists.
    source: project.md Forbidden (cache), FR7.7, AC4.3.4, harnesses functional-design Q1, OC-1

  # ------------------------------------------------------------ BR3: header and estimate

  - id: BR3.1
    statement: >
      The RUN section prints before any work begins. It carries:
      - the name, marked provisional;
      - the seed;
      - the question, verbatim;
      - the plan: the stage count, the model calls itemised (governed 3, ungoverned 20), and the
        duration estimate;
      - for full and scoring runs, the model identifier, temperature and region.
    category: policy
    applies_to: the RUN section
    trigger: Every full, model-free and scoring run
    logic: >
      The header is written and flushed before preflight, so a reader has been told what the run
      intended before any refusal. The model-free plan states 0 model calls. The six-rate command prints
      no RUN section (AC1.2.1).
    violation_behaviour: The seven-heading test fails on a missing or late header (BR15.2).
    source: FR9.3, AC4.1.2, AC4.1.6, AC3.2.3, mockups.md 3 and 11

  - id: BR3.2
    statement: >
      The duration estimate is a range fixed at code generation. It is built from the measured model-free
      work on the documented environment plus an allowance per model call, and the allowance is stated
      as unmeasured until a live run measures it.
    category: calculation
    applies_to: RunInvocation.expected_duration_seconds
    trigger: Composing the header
    logic: >
      The estimate is rendered as "est. a-b min" and never computed from this run. Measured parts on the
      measuring machine are about 70 s for the model-free path with U3's batched load (100.0 s measured with
      the row-by-row load), plus 142.8 s for the gate (Decided Q4 (2026-09-28)). The
      model-call allowance is an assumption, recorded as such, because L1 has never run.
    violation_behaviour: >
      The mockup's "3-5 min" is unbacked (mockups.md open question owned by Delivery Planning). A figure
      presented as measured when it is not would be the inherited-claim failure project.md warns about.
    source: FR9.3, AC4.1.2, mockups.md open questions (est. 3-5 min), project.md Corrections

  - id: BR3.3
    statement: >
      The header states iterations, not provider round trips. Retries are never added to the estimate.
      They are reported separately, in progress and in U8's run-record row.
    category: calculation
    applies_to: the RUN section, AC4.1.3
    trigger: Composing the header
    logic: >
      The expected model call count is BR2.7's. A retried iteration is still one iteration.
    violation_behaviour: >
      Folding retries into the estimate would fail AC4.1.3 on a perfectly good throttled run.
    source: AC4.1.3, AC2.2.5, C6 definitions

  - id: BR3.4
    statement: >
      The question is printed verbatim inside quotation marks and wrapped at indent 2. The printed copy
      is never shortened or paraphrased.
    category: validation
    applies_to: the RUN section
    trigger: Composing the header
    logic: >
      The wrapped lines, rejoined with single spaces, equal the question text.
    violation_behaviour: >
      A test rejoins the printed lines and compares them with CANONICAL_QUESTION, or with
      evaluation_set_identifier() for scoring.
    source: AC4.1.6, AC8.1.4

  - id: BR3.5
    statement: >
      The scoring run's header uses evaluation_set_identifier() as its question_text, len(EVALUATION_SET)
      as its expected_model_call_count, command_name SCORING_RUN, and the seed given as its required
      argument.
    category: calculation
    applies_to: RunRecord for scoring_run
    trigger: Opening a scoring run
    logic: >
      U9 opens the run and U7 closes it (refusal-evaluation BR3.2). The set identifier carries the set's
      digest, so any edit to a question changes the identifier the results trace to.
    violation_behaviour: >
      A test asserts both values against U7's functions, with a control that edits one question in a copy.
    source: refusal-evaluation NFR1.1 and BR3.2 (owed to U9), C6 scoring-run invariants

  # ------------------------------------------------------------ BR4: progress

  - id: BR4.1
    statement: >
      PROGRESS prints each stage's start and finish as "[n/total] <label>" lines on stdout. A finished
      line adds "done" and a summary figure. Stage lines are appended and never rewritten, and there are
      no leader dots.
    category: policy
    applies_to: StageProgressEvent
    trigger: Every stage boundary
    logic: >
      The start of a long single operation is announced. The warehouse load (about 53 s, batched) and the gate
      (about 143 s) have no inner progress, so no interval passes silently except inside one announced
      operation. Stage 6's summary is the row counts from BR8.3.
    violation_behaviour: >
      Leader dots are read aloud one by one and carry nothing (mockups.md 4.1). A silent multi-minute
      stretch reads as a hang.
    source: NFR15, AC4.1.4, mockups.md 4, interaction-spec ProgressReporter

  - id: BR4.2
    statement: >
      Full and model-free runs have six stages (Decided Q4, 2026-09-28): generating the world, building the
      warehouse, validating the ontology, the governed harness, the ungoverned harness, and verifying
      against ground truth.
    category: policy
    applies_to: StageProgressEvent.stage_name
    trigger: Every full or model-free run
    logic: >
      On a model-free run, stage 4 reads "Governed claim path (no model)", and stage 5 prints one line
      reading "not run (no model access)". The scoring run has four stages: generating the world,
      building the warehouse, the governed harness and scoring. The six-rate command prints no progress.
    violation_behaviour: A stage that is skipped silently would read as a stage that was never written.
    source: mockups.md 4.1, 8.5, interaction-spec ProgressReporter, Q4

  - id: BR4.3
    statement: >
      Per-iteration progress comes from a callback that U9 passes to both harnesses and to U7's scoring.
      Each iteration prints a line such as "[5/6] Ungoverned harness, run k of 20" followed by its
      outcome. Decided Q6 (2026-09-28).
    category: policy
    applies_to: IterationProgressEvent
    trigger: Each iteration's start and finish
    logic: >
      The outcome is one of four:
      - "done" and the presented rate;
      - "done, no rate stated";
      - "error: <class>";
      - "done" alone, for governed runs and scoring questions.
      When in-place rewriting is resolved on, only the in-flight line rewrites; finished lines are
      appended. When it is off, one line per event is appended. The counter never advances on a retry.
    violation_behaviour: >
      Without per-iteration lines, twenty model calls pass under one stage line, which breaks NFR15.
      Had Q6 taken option B, the lines would have gone to stderr and drop out of a pasted transcript.
    source: NFR15, AC4.1.4, AC4.1.3, mockups.md 4.1 and 4.2, Q6

  - id: BR4.4
    statement: >
      An iteration with retry_attempts greater than zero shows "retry n" on its progress line. No retry
      cause is shown, because C6 records none per retry.
    category: policy
    applies_to: IterationProgressEvent.retry_attempts
    trigger: An iteration finishes after retries
    logic: >
      The count comes from the iteration the harness recorded. The mockup's "retry 1, throttled" is
      rendered as "retry 1", and that is recorded as a deviation.
    violation_behaviour: >
      Inventing a cause would present an unrecorded fact. Hiding the retry would break AC2.2.5's
      visibility.
    source: AC2.2.5, AC4.3.3, FR8.5, C6 run_iteration

  - id: BR4.5
    statement: >
      Every other unit's own progress output is off: U4's gate and U5's executor (which print to
      stdout), and U6's harnesses, U7's scoring and U8's verifier (which print to stderr). Every
      progress line the runner emits is U9's own, on stdout.
    category: constraint
    applies_to: report_progress arguments
    trigger: Constructing each unit's object
    logic: >
      Every report_progress argument is False. Stderr stays empty on every path.
    violation_behaviour: >
      Left on, [gate] and [metric] lines interleave with the sections on stdout, and [ungoverned],
      [evaluation] and [verify] lines leave the one stream. A U9 test captures both streams separately.
    source: verification SD14 (owed to U9), refusal-evaluation NFR15.1 (owed to U9), mockups.md 1.2, harnesses tech-stack D7

  # ------------------------------------------------------------ BR5: comparison table

  - id: BR5.1
    statement: CONTRAST follows PROGRESS and precedes both UNGOVERNED and GOVERNED.
    category: policy
    applies_to: the CONTRAST section
    trigger: Composition
    logic: The seven sections are emitted in FR9.2's order, and nothing else is emitted between them.
    violation_behaviour: The heading-order test fails.
    source: AC2.1.1, FR9.2, AC4.1.7

  - id: BR5.2
    statement: >
      The table has exactly six rows: denial rate, dollars at risk, root cause, accountable party,
      reproducible, and verifiable.
    category: validation
    applies_to: ComparisonTableRow
    trigger: Composition
    logic: The first five are FR9.4's. Accountable party is the additive sixth (mockups.md 5.1).
    violation_behaviour: A missing row fails AC2.1.2.
    source: FR9.4, AC2.1.2, mockups.md 5

  - id: BR5.3
    statement: >
      An ungoverned cell never shows a single run's value.
      - The rate cell is "<low>-<high>% (<rated> rated of <N> runs)", taken from C15's observed range and
        counts.
      - The dollar cell is "$<low>-$<high> (<stated> of <N> runs)", from C15's
        observed_dollar_range_low_minor_units, observed_dollar_range_high_minor_units and
        dollar_figure_stated_count, each bound presented by U6's present(MoneyFigure). With no run
        stating a figure, it reads "no run stated a dollar figure" (Decided Q7, 2026-09-28).
      - The root-cause and accountable-party cells read "one statement per run, not summarised - see
        UNGOVERNED".
      - A model-free run reads "not run (no model access)" in every ungoverned cell.
    category: constraint
    applies_to: ComparisonTableRow.ungoverned_cell
    trigger: Composition
    logic: >
      IF C15's statistics are undefined, THEN the cell reads "undefined: " followed by
      statistics_undefined_reason. U9 computes no range, reads no C6 line and summarises no answer text.
    violation_behaviour: >
      A single value would be the smuggled headline AC2.2.4 forbids. A range U9 computed would be a
      second implementation of U8's statistics.
    source: AC2.2.4, FR8.8, VC-5, C15, project.md Forbidden (single selected run), Q7

  - id: BR5.4
    statement: >
      The governed rate and dollar cells come from U5's records for first_pass_line_denial_rate 4.2 and
      dollars_at_risk. U9's executor computes those records over this run's warehouse, and U6's present()
      presents them. The root-cause cell is U4's absence-finding conclusion. The accountable-party cell
      is the finding's health-system identifier, followed by that health system's name from the world's
      records.
    category: calculation
    applies_to: ComparisonTableRow.governed_cell
    trigger: Composition, on both full and model-free runs
    logic: >
      The same presentation rule that put the figure into the governed prose puts it into the cell. The
      name is looked up, not computed. The governed prose itself is verified by U8's row 1.
    violation_behaviour: >
      A U9 formatter would be a second rounding rule that could disagree with the prose.
    source: FR9.4, FR3.4, harnesses presentation.py (the one presentation rule), C11, C9

  - id: BR5.5
    statement: >
      The governed reproducible and verifiable cells state the word of a C15 row, found by
      check_identifier:
      - reproducible reads the claim-set row on a full run, or the claim-path row on a model-free run;
      - verifiable reads the answer-versus-manifest row on a full run, or the claim-path-versus-manifest
        row on a model-free run.
      The ungoverned reproducible cell states C15's distinct-value count over the rated runs, without a
      yes or no. The ungoverned verifiable cell reads "not verifiable - no known truth to check against".
    category: constraint
    applies_to: the reproducible and verifiable rows
    trigger: Composition
    logic: >
      PASS renders "yes - " followed by the row's observed text. FAIL renders "no - see VERIFICATION".
      SKIPPED renders "not checked - " followed by the reason. No cell is derived from a boolean or from
      a row's name.
    violation_behaviour: >
      A cell that said "yes" while its row said FAIL would re-derive a verdict. Colour or a symbol
      standing in for the word would break AC2.1.3.
    source: AC2.1.3, C15 amendment 1, C8 (never from a boolean)

  - id: BR5.6
    statement: >
      The table is a ruled grid with column widths 18, 24 and 24, and a total width of 76. A rule line
      separates every row, cell text wraps inside its column and is never truncated, and the ungoverned
      column comes first. Decided Q5 (2026-09-28).
    category: validation
    applies_to: the CONTRAST section
    trigger: Composition
    logic: >
      Every line is at most 80 characters. This is U2's render_comparison_table, amended in place
      (BR16.2).
    violation_behaviour: >
      U2's built renderer truncates cells with [:value_width], which silently drops words, puts GOVERNED
      first, and draws no rules. Used as built, it breaks mockups.md 5.
    source: AC2.1.4, NFR14, interaction-spec ComparisonTable, mockups.md 5.1, Q5

  - id: BR5.7
    statement: >
      A governed record that is undefined renders as "undefined (no eligible population)" through U2's
      render_undefined. present() is never called on it.
    category: validation
    applies_to: governed cells
    trigger: MetricResultRecord.is_undefined
    logic: >
      IF figure_from_record returns None, THEN the cell reads render_undefined(). U8's row names the
      undefined metric.
    violation_behaviour: >
      Printing 0.0% is the exact failure the never-a-zero rule forbids. present() raises
      PresentationError rather than print it.
    source: AC2.1.5, AC7.1.11, team.md Code Style (never a zero), U2 BR3.6

  - id: BR5.8
    statement: >
      A text fallback paragraph follows the table. It restates every cell, attributed by harness name.
      Every value in the table also reappears in UNGOVERNED or GOVERNED.
    category: constraint
    applies_to: the CONTRAST section
    trigger: Composition
    logic: The paragraph is built from the same cell values, never from a second source.
    violation_behaviour: >
      Column position would then be the only carrier of attribution, which breaks the first
      accessibility property.
    source: interaction-spec ComparisonTable (restatement rule), design-system-mapping 12, packaging corrections register item 3

  # ------------------------------------------------------------ BR6: ungoverned section

  - id: BR6.1
    statement: >
      UNGOVERNED opens with U6's UngovernedCapabilityLine.render(): model, temperature, tools and
      available definitions.
    category: policy
    applies_to: the UNGOVERNED section
    trigger: Composition
    logic: The lines are U6's, printed unchanged.
    violation_behaviour: A U9 rewording could make the two opening lines differ in a way AC8.1.5 does not intend.
    source: AC8.1.5, AC8.1.3, harnesses entities HarnessCapabilityLine (rendered by U9)

  - id: BR6.2
    statement: >
      Exactly one run is shown: the lowest-numbered iteration whose outcome is answered. It is labelled
      "One run among <N> (run k of <N>). This is not the ungoverned result:" and its answer text passes
      through render_untrusted.
    category: constraint
    applies_to: the representative run
    trigger: Composition, full run
    logic: >
      The choice ignores the answer's content, so it cannot be a selection. IF no iteration answered,
      THEN the section says so and shows none.
    violation_behaviour: >
      Choosing by value, such as the median or the most dramatic answer, would be selecting a
      screenshot. So would an unlabelled run.
    source: AC2.2.4, FR8.8, VC-5, project.md Forbidden

  - id: BR6.3
    statement: >
      The histogram draws C15's histogram_buckets in order, with a bar field of exactly 20 characters and
      a count numeral on every row. Two further rows always print, even at zero and never with a bar:
      errors (error_outcome_count) and no rate stated (no_rate_stated_count). Decided Q5 (2026-09-28).
    category: validation
    applies_to: the histogram
    trigger: Composition, full run
    logic: >
      A bar's length is round(count / max_count * 20), with a minimum of 1 for any non-zero count. A
      degenerate single bucket renders without misaligning.
    violation_behaviour: >
      U2's built render_histogram scales the bar to the width and has no separator or errors row. Used
      as built, it breaks mockups.md 6 and interaction-spec Histogram.
    source: FR9.6, AC2.2.3, AC2.2.5, AC2.2.7, AC3.6.4, harnesses Q3 (a no-rate row), Q5

  - id: BR6.4
    statement: >
      The summary-statistics block prints four lines under the histogram:
      - "Successful runs S of N; statistics computed over R." (R is rated_run_count);
      - the range;
      - the median;
      - the spread in pp, and "Distinct answers D of R".
      Every value comes from C15. Undefined statistics print "statistics undefined: <reason>".
    category: constraint
    applies_to: the summary statistics
    trigger: Composition, full run
    logic: The block is never removed as redundant beside the histogram.
    violation_behaviour: >
      Without it, a reader who cannot see the bars has no equivalent. A median over rated runs, beside a
      header saying twenty, is the VC-5 bias arriving through presentation.
    source: AC2.2.3, AC2.2.6, AC2.2.7, C15 amendment 3, design-system-mapping 12

  - id: BR6.5
    statement: >
      A line breaking error outcomes down by class prints from C15's error_outcome_counts_by_class, in
      its order, one "<count> <class>" entry per class (Decided Q7, 2026-09-28).
    category: constraint
    applies_to: the error outcomes line
    trigger: error_outcome_count is greater than 0
    logic: >
      U9 never counts classes from C6. IF the class counts do not sum to error_outcome_count, THEN the
      report is refused, like BR8.3's cross-check.
    violation_behaviour: Counting in U9 would be a second implementation of the distribution.
    source: mockups.md 6.2, C15, AC2.2.7, Q7

  - id: BR6.6
    statement: >
      A pointer names the run record's path and prints three counts from C15: ungoverned_iteration_count,
      distinct_provider_request_identifier_count and retry_attempt_total. A sentence lists the fields each
      iteration carries.
    category: policy
    applies_to: the record pointer
    trigger: Composition, full run
    logic: The file is the record. The printed counts summarise U8's reading of it.
    violation_behaviour: >
      Without the pointer, AC2.2.2's inspected property has no route from the output to the evidence.
    source: AC2.2.1, AC2.2.2, NFR6, mockups.md 6.1

  - id: BR6.7
    statement: >
      Every number in UNGOVERNED comes from C15 or from a U6 constant. U9 never reads C6 to count, and
      never extracts a figure from prose.
    category: constraint
    applies_to: the UNGOVERNED section
    trigger: Design-wide
    logic: >
      IF a value is not on C15, THEN it is not printed as a statistic. It is either pointed to, or added to C15
      by U8 (Decided Q7 (2026-09-28)).
    violation_behaviour: Two implementations of AC2.2.7's denominator could diverge (C15).
    source: C15, unit-of-work.md U8 and U9 boundaries

  - id: BR6.8
    statement: >
      On a model-free run, UNGOVERNED prints its header and one line: no runs were made, because this run
      had no model access, and the README says what to configure.
    category: policy
    applies_to: the UNGOVERNED section
    trigger: model_free
    logic: The heading always prints, so the seven-heading sequence holds.
    violation_behaviour: Omitting the section breaks AC4.1.7.
    source: interaction-spec SectionHeader, mockups.md 8.5

  # ------------------------------------------------------------ BR7: governed section

  - id: BR7.1
    statement: GOVERNED opens with U6's GovernedCapabilityLine.render(), unchanged.
    category: policy
    applies_to: the GOVERNED section
    trigger: Composition, full run
    logic: The model and temperature line matches UNGOVERNED's, and the tool lines differ as intended.
    violation_behaviour: Same as BR6.1.
    source: AC8.1.5, AC8.1.3

  - id: BR7.2
    statement: >
      The prose shown is the prose of governed run 1, the first returned. It passes through
      render_untrusted with its markers intact, under the label "Governed run 1 of 3; the three claim
      sets are compared in VERIFICATION".
    category: constraint
    applies_to: GovernedAnswer.prose
    trigger: Composition, full run
    logic: >
      The first run is shown by position, not by content. Neutralising control characters is the only
      change made to the prose.
    violation_behaviour: >
      Rewording or re-marking the prose would break AC2.3.3's marker placement, which U6's V1 already
      proved on this exact text.
    source: AC2.3.1, AC2.3.3, FR9.5, U2 render_untrusted

  - id: BR7.3
    statement: >
      The reference block prints a lineage line, then every entry of the shown answer's
      reference_block_entries, verbatim, with all four fields. A note beneath it says that each entry's
      policy field is the governed metric's policy citation, which can differ from a policy cited
      alongside it in the same sentence.
    category: constraint
    applies_to: the reference block
    trigger: Composition, full run
    logic: The block is never compressed to one line per marker, and never has a field dropped.
    violation_behaviour: >
      Fewer than four fields breaks NFR4. The unstated policy distinction is harnesses review finding
      N7, owed to U9's rendering.
    source: FR9.5, NFR4, AC2.3.2, harnesses code-generation review-02 N7

  - id: BR7.4
    statement: >
      GOVERNED states the limit of the root-cause check: "The checks prove every figure is cited and a
      cited root cause exists. They cannot prove that the root-cause sentence is the only causal statement
      in the prose."
    category: policy
    applies_to: the GOVERNED section, the README
    trigger: Composition, full run
    logic: The limit is printed after the reference block, and repeated in the README.
    violation_behaviour: >
      Implying the limit away is what harnesses review finding N4 asked U9 not to do.
    source: AC2.3.4, harnesses code-generation review-02 N4

  - id: BR7.5
    statement: >
      Three inline lines follow, each built from a C15 row found by check_identifier:
      - the verdict: the answer-versus-manifest row's token word and observed text;
      - the claim-set row's token word;
      - the prose-identity row's observed text, labelled "Observation, no verdict:".
    category: constraint
    applies_to: the inline verdict
    trigger: Composition, full run
    logic: U8's text is printed verbatim. U9 parses nothing out of it and adds no count of its own.
    violation_behaviour: >
      A U9-authored "0 differences" would be a second verdict. The prose-identity line carries no token,
      as AC3.2.6 requires.
    source: AC3.1.4, AC3.2.2, AC3.2.6, C15 amendment 1

  - id: BR7.6
    statement: >
      On a model-free run, GOVERNED prints two things, followed by a line saying no model prose was
      generated in this run:
      - the governed claim values, from the records of BR5.4 and presented by present();
      - each record's four provenance parts: metric version, graph path, policy citation and lineage.
    category: policy
    applies_to: the GOVERNED section
    trigger: model_free
    logic: The records are the ones U8's claim-path row verifies.
    violation_behaviour: An empty section would make the model-free run show no governed evidence at all.
    source: mockups.md 8.5, AC3.2.4, VC-6

  # ------------------------------------------------------------ BR8: verification section

  - id: BR8.1
    statement: >
      Every C15 row prints in U8's order as the two-space indent, render_token(row.state), two spaces,
      and then the row's name.
      - A FAIL row then prints two labelled lines, "expected: ..." and "observed: ...", followed by its
        details.
      - A REPORTED row prints "expected <e> | observed <o>" first.
      - PASS and SKIPPED rows print their details.
      Detail lines sit at indent 14, wrapped to 76. No detail line, including one U9 adds, begins with a
      token word.
    category: validation
    applies_to: CheckResult rendering
    trigger: Composition
    logic: >
      Rows are addressed by check_identifier. The name and the details are U8's text, and U9 changes
      neither.
    violation_behaviour: >
      A detail line that starts with a token word reads as a new row. Printing a FAIL without its
      expected and observed values breaks AC3.4.1.
    source: AC3.4.1, AC3.1.4, C15, verification NFR14.1 (wrapping owed to U9), interaction-spec CheckRow

  - id: BR8.2
    statement: >
      The token is always the row's own state. U9 never turns REPORTED or SKIPPED into PASS or FAIL,
      never derives a state from a boolean, and never recolours a verdict.
    category: constraint
    applies_to: status tokens
    trigger: Composition
    logic: render_token is called with row.state and nothing else.
    violation_behaviour: >
      A PASS or FAIL on the distribution line is exactly what the superseded concept sketch did, and what
      FR8.6 forbids.
    source: FR8.6, AC3.6.1, AC3.6.2, C8, mockups.md supersession notice

  - id: BR8.3
    statement: >
      The closing line reads "P checks passed, F failed, S skipped. R items reported without a verdict;
      they do not affect the exit status." F is VerificationReport.failed_count. P, S and R are tallied
      from row states. The word FAILED is capitalised when F is greater than zero.
    category: calculation
    applies_to: the closing count
    trigger: Composition
    logic: >
      IF the tally of FAIL rows differs from failed_count, THEN the report is refused as an internal
      contract violation, because the two come from independent routes.
    violation_behaviour: >
      A refused report is fatal, and the run exits 1, could_not_complete. Counting SKIPPED or REPORTED
      among the failures would make a clean clone exit 1.
    source: AC3.4.1, AC3.6.2, C15 amendment 3 (FAIL only), mockups.md 8.2 and 8.3

  - id: BR8.4
    statement: >
      A report must have the shape its command implies. A full run's report carries a distribution and a
      thesis_outcome other than not_evaluated. A model-free run's report carries no distribution and a
      thesis_outcome of not_evaluated.
    category: validation
    applies_to: VerificationReport
    trigger: Receiving the report
    logic: IF the shape and the command disagree, THEN the report is refused.
    violation_behaviour: >
      Fatal, exit 1. Rendering such a report would print a distribution for a run that made no calls, or
      hide one that exists.
    source: C15 amendments 2 and 4

  - id: BR8.5
    statement: >
      At exit 2, VERIFICATION ends with three paragraphs:
      - on this schema the ungoverned path did not diverge;
      - the governed answer still verified against ground truth;
      - what is missing is the contrast, not the correctness.
      A final sentence says the expectation was recorded before any run and is not adjusted to fit an
      observation. The expectation's numbers come from C15's expected fields.
    category: policy
    applies_to: the exit-2 note
    trigger: The exit status is 2
    logic: >
      The note is printed only at exit 2. The numbers are C15's expected_distinct_value_count and
      expected_spread_points, which are NFR7's literals held by U8. They never come from the observation.
    violation_behaviour: A threshold derived from observed output is the fitting AC3.6.6 forbids.
    source: AC3.6.3, AC3.6.6, NFR7, VC-7

  - id: BR8.6
    statement: >
      The evaluation subsection sits beneath the refusal_evaluation_results_well_formed row. Decided Q8 (2026-09-28).
      - If the row is SKIPPED, U9 adds one line: "No evaluation run is recorded. The opt-in scoring
        command produces one:" followed by the command.
      - If the row is PASS, U9 renders the per-expectation met and not-met counts from U8's row, the
        canonical correctness line (BR8.7) and the refusal-token limit (BR8.9). It adds that gate catches
        are listed only in the scoring command's own output.
      - If the row is FAIL, U9 renders nothing from the file.
    category: policy
    applies_to: EvaluationSubsection
    trigger: Composition
    logic: >
      C14 is read only through U8's reader, which is exported under Q8, and never by a U9 reader of its
      own. Counts come from U8, never from a U9 tally over the entries.
    violation_behaviour: >
      Rendering the content of a failed or untraceable file would present unverifiable evidence as
      evidence (verification Q4).
    source: C14 consumer notes, AC3.5.5, unit-of-work-story-map A2, verification Q4, Q8

  - id: BR8.7
    statement: >
      The canonical entry's correctness is shown only on a full run, and only when the results file's
      seed and claim_count equal this run's. It is then shown as the governed answer's row token, with
      the words "by this run's ground-truth diff". Otherwise the subsection states that correctness was
      not verified on this world, and names both worlds.
    category: validation
    applies_to: canonical_correctness_line
    trigger: Composition, when the results row is PASS
    logic: >
      IF the command is full_run AND the seeds are equal AND the claim counts are equal, THEN the line
      shows the verdict. IF the command is model_free, THEN it says the governed answer was not generated
      in this run.
    violation_behaviour: >
      A verdict from one world beside a score from another would claim a correctness that nothing
      checked.
    source: refusal-evaluation functional-design Q6 and BR2.3 (owed to U9), AC3.5.5

  - id: BR8.8
    statement: >
      A fixture is never rendered. The runner reads C14 only from the output-root path, never from
      tests/. IF the file's run_record_identifier begins with "fixture-", THEN nothing from the file is
      rendered, and U9 adds the line "this is the committed test fixture, not a scoring run".
    category: validation
    applies_to: EvaluationSubsection, C14
    trigger: A results file is present
    logic: U8 already reports that file as FAIL. U9's guard stops its own rendering independently.
    violation_behaviour: >
      A fixture shown as a result would make a clean clone appear to have a scoring run it never had.
    source: refusal-evaluation NFR8.4 and BR3.7 (owed to U9), verification evaluation_results (fixture prefix)

  - id: BR8.9
    statement: >
      The refusal-token limit is stated wherever scored results are rendered: "A refusal is recognised by
      its opening CANNOT ANSWER: token. What follows the token is not checked, so a causal claim made
      after it still scores as a refusal."
    category: policy
    applies_to: EvaluationSubsection, the scoring output, the README
    trigger: Rendering scored results
    logic: The same sentence is used in all three places.
    violation_behaviour: Hiding the limit is what refusal-evaluation Q8 decided against.
    source: refusal-evaluation functional-design Q8 and BR2.1 (owed to U9)

  - id: BR8.10
    statement: >
      A model-free run's VERIFICATION ends with "Skipped checks need model access. The two-agent contrast
      was not produced in this run."
    category: policy
    applies_to: the VERIFICATION section
    trigger: model_free
    logic: The sentence follows the closing count line.
    violation_behaviour: >
      Without it, six SKIPPED rows read as six missing checks rather than as checks that need a
      credential.
    source: mockups.md 8.5, [Q5] of refined mockups

  # ------------------------------------------------------------ BR9: six definitions

  - id: BR9.1
    statement: >
      SIX DEFINITIONS is the full and model-free runs' seventh section. The dedicated command prints that
      section and the trailer, and nothing else. It prints no RUN, no PROGRESS, no gate, no verification
      and no model call.
    category: policy
    applies_to: six_definitions, the SIX DEFINITIONS section
    trigger: Every full, model-free and dedicated run
    logic: >
      One composer function renders the section in both places, so AC1.2.3's identical rates are
      identical by construction.
    violation_behaviour: Anything else the dedicated command runs breaks AC1.2.1.
    source: AC1.2.1, AC1.2.2, AC1.2.3, FR4.4, interaction-spec Composition

  - id: BR9.2
    statement: >
      The six rows are U5's records for DENIAL_RATE_METRICS, in that order, computed by
      MetricQueryExecutor.compute. Each row shows the rate presented by U6's present(RateFigure) and the
      denominator with a thousands comma. An undefined record renders in words.
    category: calculation
    applies_to: the six rows
    trigger: Composition
    logic: The six are never computed outside the semantic layer (FR4.1).
    violation_behaviour: A U9 rate would be a second implementation of every eligibility rule.
    source: FR4.1, AC1.1.1, team.md Code Style (one implementation per eligibility rule)

  - id: BR9.3
    statement: >
      Each row names its definition by its U5 identifier and version, verbatim, and by its grain from
      the definition data. The governed row is marked GOVERNED.
    category: policy
    applies_to: row labels
    trigger: Composition
    logic: >
      The identifiers are domain-faithful by the team's naming rule, so they state grain and inclusions
      (for example line_grain_excluding_reversals_and_duplicates). An identifier too long for its column
      puts the rate and denominator on a second line. U9 holds no label table of its own.
    violation_behaviour: >
      A U9-written label would be a second human description of each definition, able to drift from the
      data, which U5's MetricDescriptor exists to prevent.
    source: AC1.1.2, design-system-mapping 10 (metric names verbatim), team.md Code Style (names carry meaning), U5 registry MetricDescriptor

  - id: BR9.4
    statement: >
      The spread line shows the ratio of the highest rate to the lowest and its band. The ratio comes
      from U8's spread function, exported under BR16.2 and presented to two places with an x suffix. The
      band comes from U8's pinned reference output. The words "within" or "outside" come from U8's
      band check.
    category: calculation
    applies_to: the spread line
    trigger: Composition
    logic: U9 computes no maximum, no minimum, no quotient and no band membership.
    violation_behaviour: >
      A U9 ratio would be a second implementation of U8's _spread. Measured at seed 7, U8 gives 3.62x
      within [2.87, 4.05].
    source: AC1.1.3, FR4.3, verification reference_shape.py, BR16.2

  - id: BR9.5
    statement: >
      The shared-denominator line names the definitions that share one. It is built from U5's
      shared_denominator_with data and the records' own denominators.
    category: constraint
    applies_to: the shared-denominator line
    trigger: Composition
    logic: >
      IF a definition declares a shared denominator, THEN the line states the two identifiers and the
      value. The claim is data, not an inference from two equal numbers.
    violation_behaviour: >
      A line inferred from equal numbers would state a coincidence as a shared population.
    source: AC7.1.13, FR3.4 (shared denominator explicit), mockups.md 9

  - id: BR9.6
    statement: >
      The dedicated command's output contains nothing specific to the run: no timestamp, path or run
      identifier. Two runs at one seed print byte-identical output.
    category: constraint
    applies_to: six_definitions
    trigger: Every invocation
    logic: >
      The determinism line names the seed and says the suite asserts reruns are byte-identical. It never
      states determinism the suite does not check.
    violation_behaviour: >
      A timestamp would break AC1.1.4. Claiming determinism in words without a check is what
      team.md forbids.
    source: AC1.1.4, NFR1, team.md Testing Posture (determinism checked, not described)

  - id: BR9.7
    statement: >
      The dedicated command runs on the default world and completes within AC1.2.4's 60 seconds, as
      written. It relies on U3's batched, parameter-bound warehouse load (BR16.2). Its measured duration
      is stated in the README. Decided Q3 (2026-09-28), option B.
    category: validation
    applies_to: six_definitions
    trigger: Every invocation
    logic: >
      Measured parts on the measuring machine: the batched load 53.4 s, generation 0.9 s, the graph 2.4 s
      and the six records 0.7 s, about 58 s in all. The total is re-measured end to end at code
      generation, and a test asserts that the output fits within 24 lines of 80 columns. No timing
      assertion enters the default suite, because one would fail on a slower machine that is working
      correctly; the measured figure is recorded instead.
    violation_behaviour: >
      STATED RISK: the margin is about 2 s on one machine. A slower machine may exceed 60 s while
      working correctly, and that would be a finding at the measuring step, not a reason to shrink the
      world (AC1.2.3 needs the same world as the full run). AC1.2.4 is not amended. The row-by-row load
      it replaces measured about 84 s, which could not meet the bound.
    source: AC1.2.4, AC1.2.3, FR4.1, measured at this stage, Q3

  - id: BR9.8
    statement: >
      The model-free run and the dedicated command construct no model client, read no model settings and
      open no socket.
    category: constraint
    applies_to: model_free, six_definitions
    trigger: Every invocation
    logic: Neither path imports U6's transport at run time, and neither calls bind_governed_terms for a model.
    violation_behaviour: >
      U9's guarded test fails if the guard is triggered (BR15.1).
    source: AC1.1.5, FR4.5, NFR8, project.md Mandated (clone-and-run)

  - id: BR9.9
    statement: >
      The dedicated command exits 0 when its six rates are computed and U8's band check says within. It
      exits 1 on a fatal error, or when the band check says outside. Exit 2 is unreachable from it.
    category: policy
    applies_to: six_definitions exit
    trigger: The command ends
    logic: >
      The trailer states the ratio and whether it is within the band, and that no model was used.
    violation_behaviour: >
      Exiting 0 on a spread outside the band would print a thesis the figures do not show.
    source: AC1.1.1, AC1.1.3, mockups.md 9.1

  # ------------------------------------------------------------ BR10: exit, trailer, error block

  - id: BR10.1
    statement: >
      The exit status is 1 if the run could not start, could not complete, or has a failed_count above
      zero. Otherwise it is 2 if thesis_outcome is not_demonstrated. Otherwise it is 0. Broken outranks
      not-demonstrated, which outranks all good. Decided Q9 (2026-09-28) for a model-free run and for a stop mid-run.
    category: calculation
    applies_to: ExitStatus, ExitReason
    trigger: After composition
    logic: >
      IF could_not_start OR could_not_complete OR failed_count > 0, THEN 1. ELSE IF thesis_outcome is
      not_demonstrated, THEN 2. ELSE 0, for both demonstrated and not_evaluated. REPORTED and SKIPPED
      never withhold 0. thesis_outcome never produces 1.
    violation_behaviour: >
      Any other mapping either reports a clean clone as broken, or reports as tested a thesis that was
      never tested.
    source: AC3.4.3, AC3.4.4, AC3.4.5, AC3.6.5, C1 exit_status, C15 amendments 2 and 3, verification BR6.9 (owed to U9), packaging corrections register item 6, Q9

  - id: BR10.2
    statement: >
      Every path ends in 0, 1 or 2. That includes argument errors (BR1.9) and an unexpected exception,
      which prints its traceback, the ErrorBlock and the trailer, and exits 1.
    category: constraint
    applies_to: the entry points
    trigger: Any termination
    logic: >
      The last-resort handler maps an error that has already propagated. It never continues the run and
      never produces a row. It is not a handler around the validation call, which stays unwrapped
      (BR2.4).
    violation_behaviour: >
      Python's default status for an uncaught exception is 1, which is inside the set but has no trailer.
      The handler adds the trailer.
    source: AC3.4.5, mockups.md 10 (always printed), team.md Code Style (no broad except on validation)

  - id: BR10.3
    statement: >
      The trailer is printed last, after one blank line, on every path. It begins "RESULT: " and is one
      sentence, wrapped to 76 columns, with no rule, no colour and no status number. Its words come from
      the ExitReason.
    category: policy
    applies_to: VerdictTrailer
    trigger: Every termination
    logic: >
      The texts follow mockups.md 10. Two are added:
      - could_not_complete reads "the demo could not complete - <stage> stopped with an error; see the
        message above" (Decided Q9, 2026-09-28);
      - spread_outside_band reads "six definitions computed, but the spread ratio is outside the expected
        band".
    violation_behaviour: >
      A trailer with a rule would read as an eighth section. A missing trailer leaves a reader who never
      checks the status without the outcome.
    source: mockups.md 10, interaction-spec VerdictTrailer, AC4.1.7

  - id: BR10.4
    statement: >
      The ErrorBlock opens "ERROR: " and prints after the header, on stdout, without colour. It names the
      cause, the remedy lines, and, for the credential states, the model-free command as a runnable line.
      For denied access it names the model identifier and region from U2's fatal_message.
    category: policy
    applies_to: ErrorBlockContent
    trigger: A PreflightRefusal or a fatal error
    logic: >
      Provider text never appears in the block, because U6 translates it. ERROR is not a status token.
    violation_behaviour: >
      A fifth token would reopen a vocabulary [Q5] closed at four. A remedy described but not given as a
      runnable line leaves a reader stuck.
    source: FR9.8, AC4.3.1, AC4.3.2, interaction-spec ErrorBlock, harnesses NFR12.3

  - id: BR10.5
    statement: >
      When V1 rejects a governed answer, the ErrorBlock also names the check and its detail, and shows the
      rejected prose through render_untrusted, under the label "Rejected governed prose, not recorded,
      shown for diagnosis". It is never written to the run record or to any other file.
    category: policy
    applies_to: ErrorBlockContent.diagnostic_lines
    trigger: GovernedAnswerRejected
    logic: The prose is read from the exception's prose attribute.
    violation_behaviour: >
      Without it, the rejected prose is lost, which is harnesses review finding F7. Writing it to the
      record would record an answer V1 refused.
    source: harnesses code-generation review-01 F7, harnesses code-summary deviation 10

  # ------------------------------------------------------------ BR11: scoring command

  - id: BR11.1
    statement: >
      The scoring command is opt-in and separate. It requires --seed and --claim-count, with no defaults,
      and it requires model access. It generates and loads the named world, binds the governed terms
      before any model call (BR1.4), and then calls U7's score_evaluation_set.
    category: policy
    applies_to: scoring_run
    trigger: python -m meaninggate --score-refusal-evaluation
    logic: >
      The full run never reaches it, so the default run stays at 23 model calls.
    violation_behaviour: >
      Scoring inside the full run would take it to roughly 68 to 78 calls (C13).
    source: AC3.5.4, FR9.3, C13, refusal-evaluation functional-design Q2

  - id: BR11.2
    statement: >
      U9 opens the scoring run's RunRecord under BR3.5, and hands that header and store to both the
      harness and U7. U7 closes the run.
    category: constraint
    applies_to: scoring_run record
    trigger: Before scoring
    logic: >
      The harness and U7 receive one header and one store instance. Every iteration identifier then
      begins with the header's run_record_identifier.
    violation_behaviour: >
      U7 refuses before any model call when its seed argument differs from the header's seed
      (refusal-evaluation BR3.2).
    source: refusal-evaluation BR3.2, C6 scoring-run invariants

  - id: BR11.3
    statement: >
      The scoring record is created with exclusive create, before any model call. If the file already
      exists, the command refuses: it names the file and says to move it aside, never to delete it.
    category: validation
    applies_to: OutputLayout.scoring_record_path
    trigger: Scoring start-up
    logic: >
      IF exclusive create raises because the file exists, THEN a PreflightRefusal of kind
      scoring_record_exists is raised, with exit 1. The refusal explains that the file holds an earlier
      run's recorded iterations. Exclusive create leaves no gap between the check and the open.
    violation_behaviour: >
      Measured by U7: five abandoned iterations plus a 45-iteration re-run read as one complete run,
      because the store appends.
    source: refusal-evaluation NFR4.3 and BR3.9 (owed to U9)

  - id: BR11.4
    statement: >
      The harness is built for scoring with report_progress False, and U7 is called with
      report_progress False. Per-question progress reaches stdout through U9's callback (Decided Q6, 2026-09-28).
    category: constraint
    applies_to: scoring_run progress
    trigger: Scoring
    logic: >
      The harness's own "run k of 3" line never appears during a 49-question scoring run.
    violation_behaviour: >
      A progress line counting three runs during a 49-question pass misreports progress
      (refusal-evaluation NFR15.1).
    source: refusal-evaluation NFR15.1 (owed to U9), Q6

  - id: BR11.5
    statement: >
      The scoring command prints RUN, PROGRESS and a REFUSAL EVALUATION section. That section holds:
      - render_scoring_summary(outcome.summary), verbatim;
      - the results path and run identifier;
      - the refusal-token limit (BR8.9);
      - a note that the canonical entry's correctness is verified only by a full run over the same seed
        and claim count.
      The trailer follows.
    category: policy
    applies_to: scoring output
    trigger: Scoring completes
    logic: >
      The split summary, with gate catches counted separately, comes from U7's own renderer, because C14
      has no reason field.
    violation_behaviour: >
      Reconstructing the summary from C14 would lose the gate catches and create a second implementation.
    source: refusal-evaluation BR2.7 and Q7 (owed to U9), C14

  - id: BR11.6
    statement: >
      The scoring command exits 0 when scoring completes and the results are written, whatever the met
      and not-met counts. It exits 1 on a refusal or a fatal error. Exit 2 is unreachable from it.
    category: policy
    applies_to: scoring_run exit
    trigger: The command ends
    logic: The scores are a measurement, not a verdict on the run.
    violation_behaviour: >
      Exiting 1 on a low score would triage a finding as a defect, which is the pressure VC-7 exists to
      remove.
    source: team.md Testing Posture (a measurement, not an assertion), VC-7

  # ------------------------------------------------------------ BR12: output files

  - id: BR12.1
    statement: >
      Everything a run causes to be written sits under a named output root, meaninggate-output/, in the
      invocation directory.
      - Each full and model-free run has its own directory, runs/<run identifier>/. It holds the
        ground-truth-manifest.json, and a full run also holds run-record.jsonl.
      - The scoring files sit at the root under fixed names: refusal-evaluation-results.json and
        refusal-evaluation-run-record.jsonl.
    category: policy
    applies_to: OutputLayout
    trigger: Every run
    logic: >
      Full and model-free runs read the two scoring files from their fixed root paths. A run directory
      that already exists is refused.
    violation_behaviour: >
      A fixed full-run record path would append a second run into the first run's file, which is U7's
      measured defect in another place.
    source: refusal-evaluation NFR9.1 (owed to U9), C4, C6, C14, mockups.md 6 (a per-run directory)

  - id: BR12.2
    statement: >
      The output root is not ignored by git, following .gitignore's recorded decision that
      run-record.jsonl stays visible. The warehouse sits under the ignored meaninggate-warehouse/, is
      created fresh for each run, and is removed when the run ends.
    category: constraint
    applies_to: .gitignore, OutputLayout
    trigger: Code generation, and every run
    logic: >
      U9 adds no ignore rule. git status is DC-1's only detection mechanism, so run artifacts stay
      visible.
    violation_behaviour: A broad ignore rule would remove the only PHI detection the project has (.gitignore note).
    source: .gitignore, refusal-evaluation NFR9.1, SR-3, DC-1

  - id: BR12.3
    statement: >
      Every file a run causes to be written is named on stdout: the run record, the manifest, and the
      scoring files.
    category: policy
    applies_to: stdout
    trigger: Composition
    logic: The record pointer (BR6.6) and the scoring section (BR11.5) name their paths.
    violation_behaviour: An unnamed file is evidence a reader cannot find.
    source: AC2.2.2, mockups.md 6.1

  - id: BR12.4
    statement: >
      U9 writes no JSON file itself. Every persisted file is written by its owner: U3's manifest writer,
      U2's store and U7's results writer. U9 passes them integers and strings only, and the temperature
      as a decimal string.
    category: constraint
    applies_to: persisted files
    trigger: Design-wide
    logic: IF a value U9 hands to a writer is a float, THEN the writer's own guard refuses it.
    violation_behaviour: A JSON float would break byte-identical reruns of the manifest.
    source: project.md Code Style (no JSON float), C4, C6, C14 file rules

  - id: BR12.5
    statement: U9 never deletes or overwrites anything under the output root.
    category: constraint
    applies_to: OutputLayout
    trigger: Design-wide
    logic: >
      Runs create new directories. The scoring record is exclusive-create. Removing the warehouse is the
      only deletion U9 makes, and the warehouse lives outside the root.
    violation_behaviour: Deleting an earlier record would destroy an audit trail of error iterations.
    source: refusal-evaluation BR3.9 (move aside, never delete), C6 append-only

  # ------------------------------------------------------------ BR13: text, width, colour

  - id: BR13.1
    statement: >
      Every emitted line passes assert_ascii. Text that came from outside the project, meaning model prose
      and ungoverned answers, passes only through render_untrusted.
    category: validation
    applies_to: stdout
    trigger: Every write
    logic: Neutralise, then assert, then wrap, in U2's order.
    violation_behaviour: >
      ESC is ASCII, so an unneutralised answer could clear the screen or recolour a verdict.
    source: FR9.9, NFR14, AC4.1.5, U2 render_untrusted

  - id: BR13.2
    statement: >
      Content is 76 columns and the hard limit is 80. Detail lines wrap to 76 at indent 14. A single token
      longer than the space left may run to 80. A token that would pass 80 is split at 80.
    category: validation
    applies_to: every line
    trigger: Composition
    logic: >
      Measured: U8's longest unbreakable token is 64 characters, which reaches column 78 at indent 14.
      U8 emits single-line details up to 172 characters, which U9 wraps.
    violation_behaviour: A line past 80 breaks the layout contract and AC2.1.4 inside the table.
    source: AC2.1.4, NFR14, mockups.md 1, verification NFR14.1 (owed to U9)

  - id: BR13.3
    statement: >
      Full and model-free runs print exactly seven headings, in FR9.2's order. Each heading is
      "--- NAME " followed by hyphens to 76 characters. The trailer has no rule. Everything goes to
      stdout. There is exactly one blank line between blocks, and no trailing whitespace.
    category: validation
    applies_to: ReportSection
    trigger: Composition
    logic: >
      Blank lines are never the only boundary. Every block that needs introducing gets a sentence.
    violation_behaviour: >
      A missing or extra heading breaks AC4.1.7. A boundary made only of blank lines breaks AC4.1.8.
    source: FR9.2, AC4.1.7, AC4.1.8, mockups.md 1.2 and 2, design-system-mapping 9

  - id: BR13.4
    statement: >
      Colour is eight-colour SGR, applied only to the four tokens and the section rules. PASS is 32, FAIL
      31, REPORTED 36, and SKIPPED and rules 2. It is reset after every span, and applied only when the
      resolved profile has colour on.
    category: constraint
    applies_to: colour
    trigger: Composition
    logic: >
      The two output paths are byte-identical apart from colour and in-place rewriting.
    violation_behaviour: Colour anywhere else is a surface on which colour-only meaning could grow.
    source: design-system-mapping 8, mockups.md 13, C1 colour_resolution

  - id: BR13.5
    statement: >
      Three accessibility properties hold on both the piped path and the terminal path:
      - no meaning is carried by colour or position alone;
      - every visual element has a text equivalent in the same output;
      - section boundaries are text a screen reader announces.
    category: validation
    applies_to: both output paths
    trigger: U9's suite
    logic: Each property is asserted on both paths, because the terminal decision drives both colour and progress.
    violation_behaviour: >
      Testing one path proves nothing about the other (story map, U9's intra-unit order).
    source: packaging corrections register item 3 (the runner's half), accessibility-checklist, unit-of-work.md U9

  # ------------------------------------------------------------ BR14: README and help

  - id: BR14.1
    statement: >
      The README's path from a clean clone is complete: create the virtual environment, run pip install -r
      requirements.txt, then run the documented command, with no step it does not state. The path is
      verified from a clean clone at code generation. The stale statements are removed: "Bolt 1 of 10",
      and "six-denial-rates.py is frozen until Bolt 2". The README now says the reference output is
      pinned by digest at meaninggate/verification/reference_six_denial_rates.py.
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: The clean-clone run is executed, not described.
    violation_behaviour: An undocumented step breaks LC-2 and NFR9.
    source: LC-2, NFR9, AC4.2.1, FR10.1, team.md Deployment, project.md Mandated

  - id: BR14.2
    statement: The README's first run instruction is the model-free run. Decided Q2 (2026-09-28).
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: >
      The six-rate command comes second, as the over-the-shoulder view. The full run and the scoring run
      follow, with their costs.
    violation_behaviour: >
      Leading with a credentialed command meets a failure before the thesis. The current README leads
      with the six-rate command.
    source: FR10.2, AC4.2.2, Q2

  - id: BR14.3
    statement: >
      The README lists the prerequisites: Python 3.11 or newer, and model access through AWS Bedrock with
      the configuration variables of BR1.5 (Decided Q11, 2026-09-28). It states that the model-free run and the six-rate command
      need none of them.
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: The variable names are the ones the code reads.
    violation_behaviour: A prerequisite missing from the list is an undocumented step.
    source: FR10.1, AC4.2.3, NFR10, Q11

  - id: BR14.4
    statement: The README states that the working name MeaningGate is provisional.
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: The statement sits in the introduction. The current README lacks it.
    violation_behaviour: Its absence fails AC4.2.4.
    source: FR10.3, AC4.2.4

  - id: BR14.5
    statement: >
      The README documents three test commands:
      - the default test command, with its duration measured at U9's code generation (663 s, about
        11 minutes, before U9's own tests);
      - the live command, -m live_model, and what it needs;
      - the order-independence command, with its two recorded seeds, 1729 and 90210, and its measured
        cost (1,315.5 s, about 22 minutes, for both passes).
      Decided Q10 (2026-09-28), which changes the default run's cost.
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: >
      Each duration is re-measured after U9's tests land, and stated as that machine's figure.
    violation_behaviour: >
      "About 11 minutes" stops being true the moment U9's default-world test enters the selection, so it
      is re-measured rather than copied.
    source: AC4.2.6, AC4.2.7, verification NFR13.3 and D2 (owed to U9), verification code-summary (663 s, the two seeds), Q10

  - id: BR14.6
    statement: >
      The README states four more things:
      - the three exit statuses and their precedence;
      - the 80-column assumption, and what happens on a narrower terminal;
      - the output root and its files;
      - that those files are deliberately not ignored.
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: The exit table already present is kept, and extended with "or the run could not complete" (Decided Q9, 2026-09-28).
    violation_behaviour: A README and --help that disagree break AC3.4.5.
    source: AC3.4.5, mockups.md 1.1, BR12.1

  - id: BR14.7
    statement: >
      The README states the demonstration's known limits:
      - the root-cause uniqueness limit (BR7.4);
      - the refusal-token limit (BR8.9);
      - the policy field of a reference entry (BR7.3);
      - that the ungoverned result is a measurement, which may honestly show no contrast.
    category: policy
    applies_to: README.md
    trigger: Code generation
    logic: The same sentences are used as in the output.
    violation_behaviour: A limit stated only in code is implied away.
    source: harnesses review-02 N4 and N7, refusal-evaluation Q8, VC-5, US3.6

  # ------------------------------------------------------------ BR15: U9's suite obligations

  - id: BR15.1
    statement: >
      One default-path test runs the model-free command end to end on the default 20,000-claim world. It
      runs under a guard that raises on any ModelClient construction or socket open. It asserts four
      things:
      - exit 0;
      - the seven headings;
      - U8's shape row evaluated, not SKIPPED;
      - the guard never triggered.
      Its world is a module-scoped fixture that every U9 default-world assertion shares. Decided Q10 (2026-09-28).
    category: validation
    applies_to: tests/runner/
    trigger: The default test run
    logic: >
      Check 61's child deselects this module by node ID (BR16.2). The test's own guard
      already proves the property the child would re-prove.
    violation_behaviour: >
      Without it, U8's rows are never seen evaluated at the size their band was calibrated for.
    source: verification NFR9.4 and NFR-requirements Q1 (owed to U9), AC1.1.5, AC4.2.6, Q10

  - id: BR15.2
    statement: >
      Both output paths are exercised, piped and pseudo-terminal. On each path the suite asserts:
      - the seven headings in order;
      - ASCII only;
      - every line at most 80;
      - the three accessibility properties.
      Progress is appended on the piped path and rewritten in place on the terminal path.
    category: validation
    applies_to: tests/runner/
    trigger: The default test run
    logic: Both paths are built together, as the story map orders.
    violation_behaviour: A path left untested can break every property silently.
    source: unit-of-work-story-map (U9's intra-unit order), AC4.1.5, AC4.1.7, AC4.1.8, AC2.1.4, BR13.5

  - id: BR15.3
    statement: >
      The exit register is tested with planted VerificationReports, and each status has a negative
      control:
      - a FAIL row gives 1;
      - not_demonstrated with no FAIL gives 2;
      - both together give 1;
      - all PASS, REPORTED or SKIPPED gives 0;
      - a model-free report gives 0;
      - a start-up refusal and an argument error each give 1.
    category: validation
    applies_to: tests/runner/
    trigger: The default test run
    logic: Each control plants the input that must move the status, and asserts that it moves.
    violation_behaviour: An exit rule with no control is unproven, however green the suite looks.
    source: team.md Testing Posture (every gate gets a negative control), AC3.4.3, AC3.4.4, AC3.4.5, AC3.6.5

  - id: BR15.4
    statement: >
      Structural checks cover the runner, each with a planted violation as its control:
      - the ungoverned-import boundary, and the composer's imports;
      - no SQL and no driver import in the runner;
      - no ModelClient, transport or boto3 construction except through build_model_client;
      - no import-time side effect.
    category: validation
    applies_to: tests/runner/, tests/verification/
    trigger: The default test run
    logic: U8's package-wide checks pick up the runner automatically. U9 adds the constructor scan.
    violation_behaviour: A boundary with no planted control is a check that may never bite.
    source: BR2.3, BR2.11, BR2.12, BR2.13, harnesses cicd-pipeline U9 row

  - id: BR15.5
    statement: >
      Each obligation from U7 and U8 has a test with a control:
      - the fixture copied to the output path renders nothing from the file;
      - an existing scoring record is refused before any call;
      - the header question_text equals evaluation_set_identifier(), and the expected count equals the
        set size;
      - a stub verifier asserts that the record already carries its completion when it is called;
      - a mismatched world suppresses the canonical correctness line.
    category: validation
    applies_to: tests/runner/
    trigger: The default test run
    logic: >
      Every control uses planted files or a planted harness. None makes a model call.
    violation_behaviour: An obligation with no test is an obligation recorded and not met.
    source: refusal-evaluation Owed to other units, verification Owed to other units

  - id: BR15.6
    statement: >
      U8's structural literals are updated in the same change that adds the runner:
      - the module count;
      - the import-closure literal;
      - a negative-control register entry for every new exception class, either a control or a
        not-a-gate reason.
    category: constraint
    applies_to: tests/verification/
    trigger: Code generation
    logic: The register's universe is every exception class in the package, so a new class needs an entry.
    violation_behaviour: U8's V20, V22 and V71 fail until the literals match the measured tree.
    source: verification code-summary (58 modules, the closure literal, 47 exception classes), verification BR10.2

  - id: BR15.7
    statement: >
      No U9 test makes a live model call unless it carries the live_model marker. The default selection
      needs no credentials and costs nothing.
    category: constraint
    applies_to: tests/runner/
    trigger: The default test run
    logic: An optional live full-run observation, if written, is marked live_model and asserts no distribution shape.
    violation_behaviour: An unmarked live call breaks NFR8 and AC4.2.6.
    source: NFR8, AC4.2.6, AC4.2.7, team.md Testing Posture

  # ------------------------------------------------------------ BR16: owed changes

  - id: BR16.1
    statement: >
      Two wording amendments are owed to User Stories, and are listed rather than applied: AC9.2.2, which
      gains the executor, the loader and predicates.py, and AC3.2.5, which becomes "a live run's three
      governed answers". Both come from U8. AC1.2.4 is NOT amended: it is met as written (Decided Q3
      (2026-09-28), BR9.7). The C1 amendments by its owner, U9, are made in the contract summary: the
      four commands, the model-free command's meaning (Decided Q2 (2026-09-28)) and the progress flag
      (Decided Q5 (2026-09-28)).
    category: constraint
    applies_to: upstream text
    trigger: This design's approval
    logic: Each amendment is recorded with its reason, and applied by its owner.
    violation_behaviour: A criterion left contradicting the built system is a gap every later reader re-derives.
    source: verification Owed to other units (User Stories row), C1 ownership, Q2, Q3, Q5

  - id: BR16.2
    statement: >
      U9 needs values or hooks that other units do not expose yet. The human approved every change
      below (Decided Q12 (2026-09-28)). They are made FIRST at U9's code generation, before any runner
      module, one at a time:
      - U8 exports its spread function, its band check, its C14 reader and its per-expectation counts
        (Decided Q8 (2026-09-28)), and adds the C15 fields (Decided Q7 (2026-09-28));
      - U6's transport exports a credentials-resolvable check. Both harnesses gain the progress callback
        (Decided Q6 (2026-09-28)), and check 61 deselects U9's default-world module (Decided Q10
        (2026-09-28));
      - U7's scoring gains the progress callback (Decided Q6 (2026-09-28));
      - U2's renderers and terminal resolution change to the fixed layouts (Decided Q5 (2026-09-28));
      - U3's warehouse load becomes batched and parameter-bound (Decided Q3 (2026-09-28)).
    category: constraint
    applies_to: U2, U3, U6, U7, U8
    trigger: U9 code generation, before any runner module
    logic: >
      For each change in turn: write its test first and see it fail; make the change; then run the
      changed unit's whole suite and every suite that imports it, and require them green before the next
      change starts. Every change is additive except two. U2's renderers change layout to the fixed spec,
      with U2's tests updated in the same change. U3's load changes statement shape: it keeps every value
      bound as a parameter, and uses exactly two statement texts, both module-level literals - a fixed
      1,000-row INSERT for full batches, and the existing one-row statement through executemany for the
      remainder - so U8's fixed-text loader role (V26) still holds, and U3's row-count check and its
      byte-identical rerun tests stay green.
    violation_behaviour: >
      Changes batched together could not tell which one broke a suite. Without these changes U9 would
      have to re-implement a statistic or a reader, which the binding rules forbid, or miss AC1.2.4.
    source: verification reference_shape.py (_spread is private), verification evaluation_results.py (unexported reader), verification BR9.2 (the loader role), BR9.4, BR8.6, BR1.6, BR9.7, Q3, Q5, Q6, Q7, Q8, Q10, Q12
```

## Rules summary

| Group | Rules | Concern |
|---|---|---|
| `BR1` | 9 | Four commands; the model-free scope; the default seed and a fixed world size; the governed-term preflight; model settings from the environment; the credential preflight; the two flags; `--help`; argument errors exit 1 |
| `BR2` | 14 | Run order; one warehouse connection at a time; one model client; gating the run's world; the injected clock; the canonical question unmodified; the header record; completion before verification; fatal stops; the verification request; import boundaries; no SQL; no import-time effects; no cache |
| `BR3` | 5 | The header first; a measured duration range; iterations, not retries; the question verbatim; the scoring header |
| `BR4` | 5 | Stage lines; six stages; per-iteration lines by callback; retries visible; every other unit's progress off |
| `BR5` | 8 | Table position; six rows; ungoverned cells never one run; governed cells through the one presentation rule; the two verdict rows from `C15`; the ruled grid; undefined in words; the text fallback |
| `BR6` | 8 | U6's opening lines; one content-blind run; the histogram with its errors and no-rate rows; the summary block; the error breakdown; the record pointer; no U9 statistic; the model-free line |
| `BR7` | 6 | U6's opening lines; run 1's prose, untouched; the four-field reference block and the policy note; the root-cause limit; inline lines from `C15`; the model-free governed values |
| `BR8` | 10 | Row rendering; tokens from state; the closing count with a cross-check; the report's shape; the exit-2 note; the evaluation subsection; canonical correctness only when the worlds match; no fixture; the refusal-token limit; the model-free closing line |
| `BR9` | 9 | Section 7 and the dedicated command; U5's six records; labels from definition data; the spread from U8; the shared denominator from data; byte-identical output; within 60 s on the batched load, with a thin margin; no model; the dedicated command's exit |
| `BR10` | 5 | The exit mapping; a closed set on every path; the trailer; the error block; the rejected-prose diagnostic |
| `BR11` | 6 | Opt-in scoring; one header and one store; exclusive create; progress off; the scoring section; the scoring exit |
| `BR12` | 5 | One output root; not ignored; files named on stdout; no JSON written by U9; nothing deleted |
| `BR13` | 5 | ASCII and untrusted text; 76 and 80; seven headings on stdout; colour on tokens and rules only; accessibility on both paths |
| `BR14` | 7 | The clean-clone path; the model-free run first; prerequisites; the provisional name; the test commands and their measured costs; statuses, width and outputs; the stated limits |
| `BR15` | 7 | The default-world model-free test; both paths; the exit register with controls; structural checks; the U7 and U8 obligation controls; U8's literals; no unmarked live call |
| `BR16` | 2 | Wording amendments owed upstream; the approved changes to U2, U3, U6, U7 and U8, made first and one at a time |

There are 111 rules in all. Twenty-eight of them rest on at least one of the twelve human decisions of
2026-09-28, and each cites its decision. A rule that rests on two decisions appears in both rows:

| Decision | Rules |
|---|---|
| `Q1` | `BR1.3` |
| `Q2` | `BR1.1`, `BR1.2`, `BR14.2`, `BR16.1` |
| `Q3` | `BR9.7`, `BR16.1`, `BR16.2` |
| `Q4` | `BR1.2`, `BR2.1`, `BR2.4`, `BR3.2`, `BR4.2` |
| `Q5` | `BR1.7`, `BR5.6`, `BR6.3`, `BR16.1`, `BR16.2` |
| `Q6` | `BR4.3`, `BR11.4`, `BR16.2` |
| `Q7` | `BR5.3`, `BR6.5`, `BR6.7`, `BR16.2` |
| `Q8` | `BR8.6`, `BR16.2` |
| `Q9` | `BR2.4`, `BR2.9`, `BR10.1`, `BR10.3`, `BR14.6` |
| `Q10` | `BR14.5`, `BR15.1`, `BR16.2` |
| `Q11` | `BR1.5`, `BR14.3` |
| `Q12` | `BR16.2` |

## Obligations placed on U9 by earlier units

Every obligation is listed here with the rule that honours it. None is refused outright. Three are
honoured in a narrowed form, and the reason for each is stated.

| # | From | Obligation | Honoured by |
|---|---|---|---|
| 1 | U6 FD `BR3.1`, review F3 | The canonical question passed unmodified | `BR2.6` |
| 2 | U6 review-01 `F2` | A default seed that binds a governed cohort and policy (not 42) | `BR1.3`, `BR1.4` (seed 7, decided Q1) |
| 3 | U6 cicd-pipeline | Build the model client only through `build_model_client`, and carry a check for it | `BR2.3`, `BR15.4` |
| 4 | U6 security-design | Inject the clock, called once per invocation | `BR2.5` |
| 5 | U6 cicd-pipeline | Hand the ungoverned harness a confined connection | `BR2.2` |
| 6 | U6 `BR6.2`, U8 `SD4` | The only importer of the ungoverned harness, living in `meaninggate/runner/` | `BR2.11` |
| 7 | U6 code-summary item 12 | Never import `governed_terms` directly | `BR2.11` |
| 8 | U6 review-01 `F7` | Keep a rejected-prose diagnostic outside the record | `BR10.5` |
| 9 | U6 review-02 `N4` | State the root-cause uniqueness limit | `BR7.4`, `BR14.7` |
| 10 | U6 review-02 `N7` | Make the reference entry's policy distinction clear | `BR7.3` |
| 11 | U7 `NFR1.1` | The header's question_text from `evaluation_set_identifier()` | `BR3.5`, `BR15.5` |
| 12 | U7 `BR3.2` | `expected_model_call_count` equals the set size | `BR3.5`, `BR15.5` |
| 13 | U7 `NFR4.3`, `BR3.9` | Refuse an existing scoring record, say "move it aside", use exclusive create | `BR11.3`, `BR15.5` |
| 14 | U7 `NFR9.1` | A named output directory whose ignore status follows `.gitignore` | `BR12.1`, `BR12.2` |
| 15 | U7 `NFR8.4`, `BR3.7` | Never render a `fixture-` identifier or the fixture | `BR8.8`, `BR15.5` |
| 16 | U7 `Q6`, `BR2.3` | Show `VC-1` beside the canonical entry only when the worlds match | `BR8.7`, `BR15.5` |
| 17 | U7 `Q8`, `BR2.1` | Render the refusal-token limit | `BR8.9`, `BR14.7` |
| 18 | U7 `BR2.7`, `Q7` | The split summary, reproduced from the command's output with `render_scoring_summary` | `BR11.5`. Narrowed: the full run's `VERIFICATION` cannot reproduce gate catches, because `C14` has no reason field, so it says where they are shown (`BR8.6`) |
| 19 | U7 `NFR15.1` | The harness's own progress line off | `BR11.4`, `BR4.5` |
| 20 | U8 `BR5.3`, `NFR4.4` | Append the completion record before verification | `BR2.8`, `BR15.5` |
| 21 | U8 `NFR9.4`, NFR `Q1` | A model-free command test, end to end on the default world | `BR15.1` (a shared fixture, decided Q10) |
| 22 | U8 `NFR13.3`, `D2` | The README documents the order command, its two seeds and its cost | `BR14.5`. Narrowed: the measured cost is stated (1,315.5 s, about 22 minutes), not the "about 20" written earlier |
| 23 | U8 code-summary | The README states the default test run's duration | `BR14.5`. Narrowed: "about 11 minutes" is re-measured after U9's tests land, rather than copied, because U9's own default-world test changes it |
| 24 | U8 `NFR14.1` | Wrap detail lines to 76 columns at indent 14 | `BR8.1`, `BR13.2` |
| 25 | U8 `BR6.9` | Map `failed_count` and `thesis_outcome` to the exit statuses, and decide the model-free status | `BR10.1` (model-free exits 0, decided Q9) |
| 26 | U8 `SD14` | Decide how U4's and U5's stdout progress lines sit beside the report | `BR4.5` |
| 27 | U8 code-summary | Bind `governed_policy_identifier` and the cohort through U6's term binding | `BR1.4`, `BR2.10` |
| 28 | U8 Owed table | List the `AC9.2.2` and `AC3.2.5` wording amendments owed to User Stories | `BR16.1` |
| 29 | Packaging corrections register item 2 | Define the model-free mode's scope | `BR1.2` (decided Q2) |
| 30 | Packaging corrections register item 3 | The runner's half of the accessibility properties | `BR13.5`, `BR5.8`, `BR6.4`, `BR13.3` |
| 31 | Packaging corrections register item 6 | Close the exit register against every outcome | `BR10.1`, `BR10.2`, `BR1.9` |
| 32 | `C15` amendment 1 | Rows keyed by `check_identifier` | `BR8.1`, `BR5.5`, `BR7.5` |
| 33 | `C15` amendment 2 | `thesis_outcome` drives exit 2 and never exit 1 | `BR10.1` |
| 34 | `C15` amendment 3 | `failed_count` counts FAIL only | `BR8.3`, `BR10.1` |
| 35 | `C15` amendment 4 | `distribution` is None if and only if the run is model-free | `BR8.4` |

## Sources

- `<record>/inception/units-generation/unit-of-work.md` § U9; `unit-of-work-story-map.md`; and
  `unit-of-work-dependency.md`, which gives U9's eight incoming edges and its integration points.
- `<record>/inception/user-stories/stories.md` — `US1.1`, `US1.2`, `US2.1`–`US2.3`, `US3.4`–`US3.6`,
  `US4.1`–`US4.3`, plus `AC7.1.13`, `AC8.1.3`–`AC8.1.5` and `AC9.2.1` where cited.
- `<record>/inception/requirements-analysis/requirements.md` — `FR3.4`, `FR4`, `FR5`, `FR7.5`–`FR7.7`,
  `FR8`, `FR9`, `FR10`, `NFR1`, `NFR4`, `NFR6`–`NFR10`, `NFR14`, `NFR15`, and `LC-2`.
- `<record>/inception/refined-mockups/mockups.md`, `interaction-spec.md` and `design-system-mapping.md`.
- `<record>/inception/contract-design/contract-summary.md` — `C1`, `C4`, `C6`, `C8`, `C11`, `C13`, `C14`,
  `C15` (amended 2026-09-28), `C16` and `C17`, with the file rules and the ownership rules.
- `<record>/inception/domain-design/components.md` and `decisions.md` `ADR-011`.
- `<record>/construction/harnesses/` — functional design, `nfr-design/security-design.md`,
  `infrastructure-design/cicd-pipeline.md`, `code-generation/code-summary.md` and its reviews 01 and 02.
- `<record>/construction/refusal-evaluation/` — functional-design questions and rules;
  `nfr-requirements/security-requirements.md` (the Owed table); `code-generation/code-summary.md`.
- `<record>/construction/verification/` — functional-design rules; `nfr-requirements/` (questions and
  the Owed table); `nfr-design/security-design.md` (`SD4`, `SD14`, and the Owed table);
  `infrastructure-design/cicd-pipeline.md`; `code-generation/code-summary.md`.
- `<record>/construction/packaging/nfr-requirements/corrections-register.md`.
- `aidlc/spaces/default/memory/team.md` and `project.md` — Testing Posture, Code Style, Deployment,
  Forbidden, Mandated and Corrections.
- **Built source read at `1b68411`:** as listed in `functional-design-questions.md`, plus
  `meaninggate/semantic_layer/definitions.py`, `terms.py` and `executor.py`, `meaninggate/ontology/gate.py`,
  `meaninggate/verification/verifier.py` and `tests/order_independence.py`.
- **Executed under `/tmp/u9fd/`:** the probes listed in `functional-design-questions.md`.

## Assumptions & Open Questions

- **Twenty-eight rules rest on decisions `Q1`–`Q12`** (2026-09-28), listed under the summary. Every
  question took option A except `Q3`, which took option B.
- **`BR9.7` carries a stated risk.** The dedicated command's measured parts sum to about 58 s against
  `AC1.2.4`'s 60 s, on one machine. It is re-measured end to end at code generation.
- **`BR16.2` lists approved changes to five other units** (decided `Q12`). Each is additive except U2's
  renderers and U3's load statement. None is made at this stage; they come first at code generation.
- **`BR3.2`'s model-call allowance is an assumption.** No live run has been measured. U6's `L1` and U7's
  `EL1` have never run.
- **U6's `L1` would fail as written** (`BR2.2`). It opens a writable and a confined connection to one
  file in one process, and DuckDB refuses that. The fix belongs to U6 and is recorded here, not applied.
