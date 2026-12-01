# Entities — unit `foundations`

The entity model for the three components `foundations` owns: `RunRecordStore` (the run-record
format), `ModelClient` (the model transport), and `OutputVocabulary` (the rendering primitives).
The block below is the **source of truth**; the prose after it is a reading aid.

Two framings coexist and are kept distinct on purpose. `components.md` captured *ownership and shape*
(`ModelInvocationOutcome`, `RunIteration`, `TerminalCapabilityProfile`); Contract Design then fixed the
*wire and call shapes* (`C6` the run-record file, `C7` the model call, `C8` the vocabulary) and **added
fields** to the declared entities because criteria that postdate the catalogue need them. Every added
field is marked `added_by` against its contract, in the same spirit the contract summary records its own
deviations — nothing is invented in parallel with the declaration.

`foundations` is transport and format, never policy: these entities carry no metric, no harness identity
beyond a tag, and no section meaning.

```yaml
value_sets:
  - name: HarnessKind
    description: Which harness produced an iteration. A tag on the record, not behaviour.
    allowed_values: [ungoverned, governed]
  - name: RecordKind
    description: Discriminator for the three line shapes in the append-only run-record file.
    allowed_values: [run, iteration, completion]
  - name: OutcomeKind
    description: Whether one model call answered or errored. An errored call is recorded, never dropped.
    allowed_values: [answered, error]
  - name: CommandName
    description: Which command opened the run. Fixes which completed-run invariants apply (BR1.9).
    allowed_values: [full_run, model_free, scoring_run]
  - name: ModelErrorClass
    description: >
      Classification of a model-boundary failure. access_denied and model_not_enabled are fatal
      (BR2.1); throttled and timeout are retryable with backoff (BR2.2); other is any residual fatal
      cause. Recorded on the iteration and the invocation outcome so a distribution can report it.
    allowed_values: [access_denied, model_not_enabled, throttled, timeout, other]
  - name: CheckState
    description: >
      The four status tokens the output vocabulary renders. REPORTED carries a measurement with no
      verdict (FR8.6); SKIPPED marks a check that could not run. Never derived from a boolean:
      REPORTED and SKIPPED are NOT "not passed" (BR3.2).
    allowed_values: [PASS, FAIL, REPORTED, SKIPPED]

entities:
  # ---- RunRecordStore (C6) --------------------------------------------------
  - name: RunRecord
    owner: RunRecordStore
    description: >
      The header line (line 0) of the append-only run-record file. Records the facts that make a rerun
      comparable. Never rewritten after it is written.
    attributes:
      - { name: schema_version, type: integer, required: true, constraint: "present on every line; checked on read" }
      - { name: record_kind, type: enum(RecordKind), required: true, allowed_values: [run] }
      - { name: run_record_identifier, type: string, required: true, unique: true }
      - { name: seed, type: integer, required: true }
      - { name: question_text, type: string, required: true, note: "the canonical question, verbatim (AC4.1.6)" }
      - { name: model_identifier, type: string, required: true }
      - { name: temperature, type: decimal-string, required: true, constraint: "decimal string, never a JSON float (BR1.10, BR2.7)" }
      - { name: command_name, type: enum(CommandName), required: true, added_by: C6, note: "selects the completed-run invariant set (BR1.9)" }
      - { name: expected_model_call_count, type: integer, required: true, added_by: C6, constraint: "23 for full_run, 0 for model_free (BR1.8)" }
      - { name: started_at, type: timestamp, required: true, note: "ISO 8601; a live wall-clock time, not a determinism input" }
    entity_constraints:
      - "Exactly one RunRecord per file, and it is line 0."
      - "A model_free run writes no file at all (BR1.9); RunRecord exists only for full_run and scoring_run."
    relationships:
      - "one RunRecord has many RunIteration (1..* for full_run and scoring_run)"
      - "one RunRecord is closed by at most one RunCompletion (0..1)"

  - name: RunIteration
    owner: RunRecordStore
    description: >
      One logical model call, appended as it happens. Carries what AC2.2.2 requires to make twenty
      distinct calls checkable rather than assertable.
    attributes:
      - { name: schema_version, type: integer, required: true }
      - { name: record_kind, type: enum(RecordKind), required: true, allowed_values: [iteration] }
      - { name: iteration_identifier, type: string, required: true, unique: true }
      - { name: run_record_identifier, type: string, required: true, references: RunRecord }
      - { name: harness_kind, type: enum(HarnessKind), required: true }
      - { name: provider_request_identifier, type: string, required: true, unique: true, note: "the provider's own id; the distinct-call invariant is over this (BR1.3)" }
      - { name: answer_value, type: "string | null", required: false, note: "null on an error outcome" }
      - { name: outcome_kind, type: enum(OutcomeKind), required: true }
      - { name: model_identifier, type: string, required: true, constraint: "identical across both harnesses (BR1.13, TC-5)" }
      - { name: temperature, type: decimal-string, required: true, constraint: "identical across both harnesses (BR1.13, TC-5)" }
      - { name: invocation_timestamp, type: timestamp, required: true, added_by: "AC2.2.2" }
      - { name: token_usage, type: "integer | null", required: false, added_by: "AC2.2.2" }
      - { name: retry_attempts, type: integer, required: true, default: 0, note: "additional provider round trips inside this one iteration (BR1.4, BR2.2)" }
      - { name: error_class, type: "enum(ModelErrorClass) | null", required: false, added_by: C6, constraint: "set iff outcome_kind == error (FR8.5, AC2.2.7)" }
      - { name: authored_query_text, type: "string | null", required: false, added_by: "C6 query_attribution", constraint: "set for harness_kind == ungoverned; null for governed (BR1.11)" }
    entity_constraints:
      - "count(distinct provider_request_identifier) == count(RunIteration) within a file (BR1.3, AC2.2.2)."
      - "outcome_kind == error implies answer_value is null and error_class is set; retry_attempts remains visible (BR1.4)."
      - "an iteration is one logical call; retries are counted in retry_attempts, never as extra iterations (BR1.4, AC4.1.3)."
    relationships:
      - "each RunIteration belongs to one RunRecord"
      - "each RunIteration records one ModelInvocationOutcome, by provider_request_identifier"

  - name: RunCompletion
    owner: RunRecordStore
    description: >
      The terminal line, appended when a run ends normally. Its ABSENCE is meaningful: it marks a run
      that crashed or was interrupted. Appended, never an update to line 0 (the file is append-only).
    attributes:
      - { name: schema_version, type: integer, required: true }
      - { name: record_kind, type: enum(RecordKind), required: true, allowed_values: [completion] }
      - { name: run_record_identifier, type: string, required: true, references: RunRecord }
      - { name: completed_at, type: timestamp, required: true, note: "ISO 8601" }
      - { name: iteration_count, type: integer, required: true }
    entity_constraints:
      - "at most one RunCompletion per file; present only for a run that ended normally (BR1.7)."
    relationships:
      - "each RunCompletion closes one RunRecord"

  # ---- ModelClient (C7) -----------------------------------------------------
  - name: ModelInvocationConfiguration
    owner: ModelClient
    description: >
      The single model configuration. Both harnesses draw model and temperature from this one object,
      which is what makes TC-5 structural rather than asserted across two configurations that could drift.
    attributes:
      - { name: configuration_identifier, type: string, required: true, unique: true }
      - { name: model_identifier, type: string, required: true }
      - { name: temperature, type: decimal-string, required: true, constraint: "decimal string, never a float (BR2.7)" }
      - { name: region, type: string, required: true, note: "named in every fatal error message (BR2.1)" }
      - { name: max_tokens, type: integer, required: true }
    entity_constraints:
      - "exactly one configuration supplies both harnesses; no caller supplies or overrides model or temperature (BR2.4)."
      - "constructed lazily: never built at import time (BR2.6)."

  - name: ModelInvocationOutcome
    owner: ModelClient
    description: >
      The client's own record of one invocation, keyed by the provider's request identifier. Written to
      the run record as a RunIteration by provider_request_identifier.
    attributes:
      - { name: provider_request_identifier, type: string, required: true, unique: true }
      - { name: configuration_identifier, type: string, required: true, references: ModelInvocationConfiguration }
      - { name: outcome_kind, type: enum(OutcomeKind), required: true }
      - { name: response_text, type: "string | null", required: false }
      - { name: token_usage, type: "integer | null", required: false }
      - { name: invocation_timestamp, type: timestamp, required: true }
      - { name: retry_attempts, type: integer, required: true, default: 0 }
      - { name: error_class, type: "enum(ModelErrorClass) | null", required: false, constraint: "set iff outcome_kind == error" }
    relationships:
      - "each ModelInvocationOutcome was produced under one ModelInvocationConfiguration"

  - name: ModelResponse
    owner: ModelClient
    description: >
      The return payload of one live call (C7). Declared at Contract Design; not in the component
      catalogue. Carries the provider request identifier, which is what makes AC2.2.2's distinct-call
      invariant checkable.
    attributes:
      - { name: provider_request_identifier, type: string, required: true, unique: true }
      - { name: text, type: string, required: true }
      - { name: tool_calls, type: list(ToolCall), required: true, note: "may be empty; carries what the model asked for" }
      - { name: token_usage, type: "integer | null", required: false }
      - { name: model_identifier, type: string, required: true }
      - { name: temperature, type: decimal-string, required: true }
    entity_constraints:
      - "collections are immutable tuples; the payload is frozen and no consumer mutates it (C7 payload convention)."

  - name: ToolCall
    owner: ModelClient
    description: >
      One tool invocation the model asked for (C7). A transport record of the request; the enforcement
      that governed tool parameters are enumerated types lives in the governed tool surface (U5/U6),
      not here.
    attributes:
      - { name: tool_name, type: string, required: true }
      - { name: arguments, type: "list of (name, value) string pairs", required: true, note: "empty for a tool taking no arguments" }

  # ---- OutputVocabulary (C8) ------------------------------------------------
  - name: OutputToken
    owner: OutputVocabulary
    description: >
      A renderable status token. The literal text is authoritative; colour and any symbol are strictly
      redundant emphasis over it (BR3.4).
    attributes:
      - { name: token_name, type: string, required: true, unique: true }
      - { name: literal_text, type: string, required: true, allowed_values: [PASS, FAIL, REPORTED, SKIPPED], constraint: "rendered fixed-width 8, left-aligned, always a word (BR3.1)" }
      - { name: semantic_role, type: string, required: true }
      - { name: non_colour_equivalent, type: string, required: true, note: "how the token reads with colour stripped; nothing is knowable by colour alone (BR3.4)" }
    entity_constraints:
      - "exactly four tokens, one per CheckState value (BR3.1)."

  - name: TerminalCapabilityProfile
    owner: OutputVocabulary
    description: >
      The resolved terminal capabilities for one run. NOT a boolean: four contexts resolve from three
      inputs (isatty, NO_COLOR, TERM), and NO_COLOR suppresses colour without changing whether progress
      updates in place (BR3.5).
    attributes:
      - { name: profile_identifier, type: string, required: true, unique: true }
      - { name: column_width, type: integer, required: true, default: 80, note: "the 80-column assumption (NFR14)" }
      - { name: colour_supported, type: boolean, required: true }
      - { name: ascii_only, type: boolean, required: true, constraint: "always true for this project; every output character ordinal < 128 (BR3.3, AC4.1.5)" }
    entity_constraints:
      - "colour_supported and the progress-update mode are resolved together from one terminal-detection decision (BR3.5)."
```

## The entity set, in prose

Ten entities across three components, plus six value sets.

- **The run record is three line shapes, not one.** `RunRecord` is the header (line 0), `RunIteration`
  is one logical model call, and `RunCompletion` is the terminal line whose *absence* signals a crash.
  The file is append-only, so a completed timestamp cannot live on the header — it is a separate
  appended record. The distinct-call invariant (`provider_request_identifier` unique, count equal to the
  iteration count) is the structural defence against one response being replayed as twenty.
- **The model client owns one configuration and returns one response type.**
  `ModelInvocationConfiguration` is the single source of model and temperature for both harnesses;
  `ModelResponse` is what one call returns; `ModelInvocationOutcome` is the client's own record of the
  call, written into the run record as a `RunIteration`. `ToolCall` is a transport record of what the
  model asked for — enumerated-parameter enforcement is not this unit's job.
- **The vocabulary owns tokens and terminal capability.** `OutputToken` is the four status words;
  `TerminalCapabilityProfile` is the resolved terminal context. Both exist so the three accessibility
  properties are testable against this component alone, without composing full output.

**Deviations from the component catalogue, recorded rather than silent.** `RunRecord` drops
`completed_at` (moved to `RunCompletion` because the file is append-only) and gains `command_name` and
`expected_model_call_count` (C6). `RunIteration` gains `invocation_timestamp` and `token_usage`
(AC2.2.2), `error_class` (C6), and `authored_query_text` (C6 query attribution — the field U8 reads to
separate engine-order noise from semantic disagreement). `ModelResponse` and `ToolCall` are C7 types the
catalogue did not carry. All are additions a criterion needs; none renames a declared attribute.

## Sources

- `../../../inception/domain-design/components.md` — `RunRecordStore`, `ModelClient`, `OutputVocabulary`
  and their declared entities, attributes and ownership.
- `../../../inception/contract-design/contract-summary.md` — `C6` (run record), `C7` (model call), `C8`
  (output vocabulary), the cross-cutting file-serialization rules, and every `added_by` field above.
- `../../../inception/units-generation/unit-of-work.md` § U2 — the transport-not-policy boundary and the
  four fixed-width word tokens.
- `../../../inception/requirements-analysis/requirements.md` — `FR7.4`, `FR7.6`, `FR7.7`, `FR8.4`,
  `FR8.5`, `FR9.9`, `NFR8`, `NFR14`.
- `../../../inception/user-stories/stories.md` — `AC2.2.2`, `AC2.2.5`, `AC2.2.7`, `AC2.2.8`, `AC4.1.5`,
  `AC4.1.6`, `AC4.3.2`–`AC4.3.4`, `AC8.1.3`, `AC9.3.2`, and the accessibility criteria `AC2.1.3`,
  `AC2.1.5`, `AC2.2.6`, `AC3.6.4`, `AC4.1.8`.
- `aidlc/spaces/default/memory/project.md` § Code Style — the decimal-string / no-JSON-float rule and the
  owned-randomness discipline.

## Assumptions & Open Questions

- **A1 — `authored_query_text` lives on `RunIteration`.** `C6`'s field list does not name it explicitly,
  but `C6` query attribution states it is "recorded per ungoverned iteration" and `C15`'s
  `DistributionObservation` (U8) derives `distinct_authored_query_count` by reading the run record, so
  the text must be persisted here. Modelled as an optional field set for ungoverned iterations only,
  recorded as an `added_by: C6` deviation. If Code Generation finds a cleaner home, it must keep U8's
  read path intact.
- **A2 — `AC2.2.8`'s cache is conditional on `OQ4`**, which is open. `error_class` and the cache-replay
  discipline are modelled so the record *can* express a replayed distinct-run set, but whether a cache
  exists at all is not this unit's decision. Owner: the `OQ4` owner in `requirements.md`.
- **A3 — logical types only.** `decimal-string`, `timestamp` and `enum(...)` are logical; the concrete
  Python types (`str`, ISO-8601 `str`, `Enum` subclasses, `frozen dataclass`) are Code Generation's, and
  `C6`/`C7`/`C8` already fix the wire and call shapes those must satisfy.
