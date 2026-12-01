**Verdict:** NOT-READY

**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 2

### Scope and what I executed

This pass covers `cicd-pipeline.md` (63 checks), `traceability.json`, and the edited `../nfr-design/security-design.md` and `logical-components.md`. I measured against the built source and against iteration 1 (`reviews/review-01.md`). Line numbers are `cat -n` numbering of the files as they are now. Scratch work went under `/tmp/rv2`. Every Python run set `PYTHONDONTWRITEBYTECODE=1`, and pytest ran with `-p no:cacheprovider`. The only file I wrote inside the workspace is this one.

What I executed (venv Python 3.12.13, boto3 1.42.3, botocore 1.42.97, DuckDB 1.5.5):

- **Retry settings.**
  - A default client resolves to `{'mode': 'legacy'}`.
  - `Config(retries={'max_attempts': 1})` resolves to `{'total_max_attempts': 2, 'mode': 'legacy'}`.
  - U2's `BOTOCORE_RETRY_CONFIG` resolves to `{'mode': 'standard', 'total_max_attempts': 1}`.
  - Check 12's main assertion and both of its controls are correct.
- **Tracebacks and `from None`.**
  - A translation raised `from None` inside `except ClientError`: the planted secret is absent from `traceback.format_exception`, and `__suppress_context__` is `True`.
  - The same translation without `from None` leaks the secret.
  - U2's bare `raise`, after attaching `retry_attempts` to the original exception, keeps the traceback clean and `__suppress_context__` true.
  - A harness that raises a new fatal exception from that one also stays clean.
- **botocore exception classes.** `ReadTimeoutError`, `ConnectTimeoutError`, `EndpointConnectionError`, `ConnectionClosedError` and `NoCredentialsError` are all **not** `ClientError` subclasses.
  - The bedrock-runtime service model declares these error shapes: `AccessDeniedException`, `ConflictException`, `InternalServerException`, `ModelErrorException`, `ModelNotReadyException`, `ModelStreamErrorException`, `ModelTimeoutException`, `ResourceNotFoundException`, `ServiceQuotaExceededException`, `ServiceUnavailableException`, `ThrottlingException` and `ValidationException`.
- **`sitecustomize` guard on `PYTHONPATH`.**
  - It blocks socket creation in the child and in a grandchild, and `urllib` fails with "socket blocked by guard".
  - A grandchild started with `-I` is **not** guarded.
  - The venv ships no `sitecustomize` of its own.
  - The child reports `sys.prefix != sys.base_prefix` and version (3, 12).
- **DuckDB connection shapes, read by the probe as (`access_mode`, `enable_external_access`, `lock_configuration`), against an empty warehouse under `/tmp`.**
  - Confined: `('read_only','False','True')`.
  - `read_only` only: `('read_only','True','False')`.
  - Read-write with external access off: `('automatic','False','False')`.
  - The new check 6 shape: `('read_only','False','False')`.
  - All four are distinguishable.
  - On the confined connection, `.sql()`, `.query()` and `.from_query()` execute. Both `.sql("select * from glob(...)")` and `.read_csv` raise `PermissionException`.
  - `DuckDBPyConnection` also has `from_csv_auto`, `from_parquet`, `table` and `view`.
- **Rounding, half-even over an exact `Decimal`.**
  - 45/400 gives "11.2%", 37/400 gives "9.2%" and 9/80 gives "11.2%". Half-up gives "11.3%", "9.3%" and "11.3%". Check 53's tie fixtures are correct.
  - Separately, over every denominator up to 4 000, **1 014 ties** differ between Python float formatting and exact half-even. The first is 23/80: exact half-even gives "28.8%", while `f"{23/80:.1%}"` gives "28.7%".
- **Built U5.** `TypedMetricRequest` (`meaninggate/semantic_layer/compiler.py:104-117`) has exactly three fields: `metric`, `version` and `time_anchor`. `MetricQueryExecutor.compute` (`executor.py:119-125`) takes the same three. `TimeAnchor` (`terms.py:118-126`) chooses a date **column**, not a window.
- **Existing checks.** `tests/synthetic_data/test_confinement.py` gives **13 passed**, and `confinement-verification.py` gives **17/17**, exit 0.

### Findings

**R1 (blocking; N4 and F1). `derive` cannot be built as specified. The design sends it to a tool that is not in the closed tool set, to a frozen contract with no field for it, and to U5 inputs that do not exist.**

`derive` is new in this pass, and check 55 requires it to exist, because the allowlist must hold "exactly those two functions" (`cicd-pipeline.md:111`). The design leaves four things about it contradictory or false.

1. **How the model reaches it contradicts a closed set.**
   - `security-design.md:564-567` says "`derive` widens the governed tool surface".
   - The functional design's governed tool set is closed at four names: `allowed_values: [list_metrics, query_metric, traverse_graph, search_policy]`, "The set is closed" (`functional-design/entities.md:196-198`).
   - Check 41 asserts four tools (`cicd-pipeline.md:92`), and `SD3` says "Four governed tools" (`security-design.md:192`).
   - If `derive` is a fifth tool, it breaks all three. If it is not a tool, nothing says how a model obtains a derived presented string. Yet `security-design.md:247` requires "Every figure the prose may state arrives from a governed tool".
2. **Where its provenance goes is not representable.** `security-design.md:263-264` says a derived result "carries the provenance of **every** record it came from, so check 3's four-part provenance still holds".
   - Frozen `C16`'s `GovernedClaim` has one `metric_version`, one `graph_path_identifier`, one `policy_citation_identifier` and one `lineage_identifier`, each a single `str` (`contract-summary.md:1398-1408`).
   - A share of two records carries two metric versions.
   - This is the same "add a field to a frozen contract without declaring a deviation" trap that `SD4` itself names for `NFR3.2` (`security-design.md:282-287`).
3. **Its stated inputs do not exist.** `security-design.md:267` says the "not stated" rule "bounds `derive` to what U5's typed requests can already express (a period, a reason-code subset)". That is false for the period: U5 has no period or window parameter (measured above).
   - So neither of the mockup's two derived figures can be derived. "up 3.3 points" is a difference against a prior period, and "71% of the excess" is a share of that difference (`mockups.md:470-472`).
   - The one derivation U5 can support is a same-period share over the two records with a shared denominator (`AUTHORIZATION_DEFECT_SLICE` over `FIRST_PASS_LINE_DENIAL_RATE`, `definitions.py:280, 309`), and the mockup contains no such figure.
   - The fallback, "if a mockup figure turns out to need something U5 cannot express, the answer is shorter" (`:268-269`), is stated as a hypothetical. It is already determinable today, and it applies to both derived figures.
   - A code generator reading the parenthetical will look for a period parameter, fail to find one, and be tempted to add it to built U5. That would be a fifth cross-unit change, and it is not in the table at `cicd-pipeline.md:196-201`.
4. **`NFR3.1` is marked `OK` while the design deviates from its text.**
   - `NFR3.1` says this unit "never recomputes, re-rounds, re-derives or reformats a numeric value" (`nfr-requirements/security-requirements.md:143`).
   - `derive` re-derives by design, and `A1` allowlists it.
   - `traceability.json` still marks `NFR3.1` `OK` against check 55, with no note. The human authorised the exception, but the deviation from the requirement's text is nowhere recorded against the requirement.

- **Required, before code generation.** One of these, stated in `SD4` and reflected in checks 53 and 55:
  - **(a) Withdraw `derive` for now.** `A1` then allowlists `present` only, check 53 drops its "3.3 points" and share fixtures, and `SD4` states plainly that the governed answer states no difference or share, because U5 expresses no period.
  - **(b) Specify `derive` fully.** Say whether it is a harness-internal step or a tool (and if a tool, record the change to the closed set and to check 41). Say exactly how a derived claim fills `GovernedClaim`'s single-valued fields (a declared `C16` deviation, or "the claim cites its primary record"). Say which derivations U5 can actually feed.
- **Either way:** correct `:267`, and add a note to `NFR3.1` in `traceability.json` naming the allowlisted exception or exceptions.

**R2 (the human should see this). Check 53 does not catch a float implementation, which the design explicitly forbids.**

- `SD4` pins half-even "applied to the exact rational value ... never to a float" (`security-design.md:257-259`), and check 53 claims to discriminate "the rounding mode" (`cicd-pipeline.md:109`).
- Its tie fixtures, 45/400 and 37/400, also give "11.2%" and "9.2%" under `f"{value:.1%}"` on the record's float `unrounded_value`. So a `present` built on the float passes check 53 unchanged.
- **Add 23/80, which must give "28.8%" (float gives "28.7%", measured).** 28.75% sits in the same band as the mockup's ungoverned figure.
- The sentence "Half-even agrees with the existing float formatting at the measured ties" (`:258-259`) is true only at those ties. It disagrees at 1 014 others, so any other unit that renders the same record with float formatting will print a different figure.

**R3 (the human should see this). Check 5 tests membership, not attribution, and the design does not specify how a marker resolves to its tool result.**

- Check 5 requires each marked token to "equal a presented string in the tool result its marker resolves to" (`security-design.md:249-251`). This closes **fabrication**, the "15%[1]" case, and that part is verified.
- It does **not** close misattribution:
  - a real presented string, correctly marked, but placed in a sentence about a different subject;
  - or, when a tool result carries more than one presented string, the wrong string from that result.
- The resolution step itself is not specified. `GovernedClaim` has no record identifier. The lineage is identical for every entry in a run (`mockups.md:479`). Entries [1] and [3] both cite `first_pass_line_denial_rate v4.2`. So nothing in `C16` maps a marker to a tool result.
- **Recommended:**
  - The harness assigns a marker to each tool result it returns, so the model cannot choose which result a marker points to.
  - Each metric tool result carries exactly one presented string.
  - `SD4` states the residual (right figure, wrong sentence) as a limit, not as closed.
- This gap is inherited from functional design step 3 ("read all four provenance parts off the governed value that produced it", `functional-spec.md:127-128`), so I am not blocking on it.

**R4 (non-blocking; live path only). `SD1`'s translation table sends transient provider failures to fatal `OTHER`.**

- `InternalServerException` (HTTP 500), `ModelErrorException`, `ServiceQuotaExceededException` and `ConnectionClosedError` all fall to "anything else, other (fatal)" (`security-design.md:96`). Bedrock documents `InternalServerException` as retryable, so one 500 abandons a live run. That is F7's defect one row over.
- `NoCredentialsError`, which is not a `ClientError`, becomes `OTHER` rather than access denied. The credential-less reader therefore gets U2's generic fatal message, not the access message.
- Both fail loudly, so the demonstration stays honest. Add rows for them, and add check 13 fixtures to match.

**R5 (non-blocking). The nested-run sentinel can hide a real failure, and the guard has one gap.**

- If `MEANINGGATE_NESTED_RUN=1` leaks into a developer's shell, the **top-level** default run skips checks 61 and 62 and still goes green. Prefer node-ID `--deselect` in the child command, or have the skip require a value only the parent can supply (for example, the parent's PID compared with `os.getppid()`).
- The `sitecustomize` guard does not reach a grandchild started with `-I` or `-E` (measured). Either forbid those flags in this unit's subprocess calls or state the limit.
- The design does not state that check 61 roughly doubles the default command's time, from about 180 s to about 360 s or more. It should.

**R6 (non-blocking; F3 residual). Check 9's method list is hand-enumerated and incomplete, and the probe's allowlisted call site is unconstrained.**

- `from_csv_auto`, `from_parquet`, `table` and `view` exist on `DuckDBPyConnection` (measured) and are missing from `cicd-pipeline.md:40`. Derive the method set from the connection type, or add them.
- Allowlisting the probe by call site lets model text run through the probe unless the check also requires the probe's arguments to be literals or module constants. Add that assertion, with a planted non-literal probe argument as its control.

**R7 (non-blocking; F12 residual). Stale wording left by the repairs:**

- `security-design.md:175-178`: "One negative control per mechanism" lists two shapes. The lock-off shape (check 6) is missing.
- `security-design.md:224-228`: check 5 is described as "equal to the value of the record", which is the superseded form. It is now an exact match against a presented string.
- `logical-components.md:108`: "Resolved-attempts assertion". Check 12 now reads `meta.config.retries` directly.
- `logical-components.md:110`: the absence assertion is on "the translated exception", with no mention of the formatted traceback.
- `logical-components.md:186-190`: "reading both `access_mode` and `enable_external_access`". The probe now reads three settings.
- `cicd-pipeline.md:244`: "Sixty-two checks". There are 63.

**R8 (minor; F9 residual).** A test file planted in a temporary directory only picks up the default `-m` expression if its collection uses the project's configuration. State `-c <project>/pyproject.toml` (or `--rootdir`), or the control can pass because no `addopts` applied.

### Iteration 1 findings, disposition

| Finding | Status | Basis |
|---|---|---|
| F1 | **Partly resolved** | Rounding is pinned, and the tie fixtures are correct (measured). `present` covers all seven figure kinds. The model copies presented strings. Check 5 is an exact match, which closes the fabrication case. The new `derive` is unbuildable as specified (R1), and check 53 cannot catch a float `present` (R2). |
| F2 | Resolved | Check 12 reads `meta.config.retries` on the exposed client. All three dictionaries measured exactly as stated. |
| F3 | Partly resolved (non-blocking) | Two allowlisted sites, argument passed unformatted, `.sql(` and f-string controls. The method list is incomplete and the probe site is unconstrained (R6). |
| F4 | Resolved | `from None` suppresses the leak, and the control leaks without it (measured). This survives U2's bare re-raise. |
| F5 | Resolved, with a residual | Sentinel self-exclusion, `sitecustomize` propagation (measured), AWS files pointed at an empty file, venv and 3.11 assertion. Sentinel leak and `-I` gap noted in R5. |
| F6 | Resolved | The lock-off shape is constructible and distinguishable (measured). It is a behavioural control, with no spy. |
| F7 | Partly resolved (non-blocking) | The timeout rows and "not enabled" handling are stated without reading provider text. Transient 500s and `NoCredentialsError` are misclassified (R4). |
| F8 | Resolved | One exported constructor. U9 must use only it and carries its own check. |
| F9 | Resolved | Default expression read from `pyproject.toml`, with a planted-copy control. Invocation detail in R8. |
| F10 | Resolved | The scan is scoped to extractor-output operands. Checks 21 and 25 are the scoping control. |
| F11 | Resolved | `SD6:358-363` pins the attribute on the original exception and the `MissingProviderRequestIdentifier` path. `:378-380` pins one clock call per iteration. Checks 22, 25 and 26 count clock calls. With `MAX_ATTEMPTS = 3`, check 22's scenario (two throttles, then a timeout) yields 2. |
| F12 | Partly resolved (non-blocking) | "Six" is consistent at `:146` and `:198`. The `W3` claim is replaced by check 63, and the probe text at `:106` and `:128` is fixed. Remnants in R7. |
| F13 | Resolved except `NFR3.1` | `NFR7.4` and `NFR7.5` are `OK` with scoped notes, and the `NFR10.1` and `NFR3.2` notes are honest. `NFR3.1` lacks a note on the `derive` exception (R1.4). |
| F14 | Resolved | Three units and four changes, consistent at `:194` and `:233`. The U9 row carries its own check. No `resolved_total_max_attempts` change is needed. Check 55 does not flag progress ordinals. |

### Job 2: the N1 to N4 repairs, re-stated

| Repair | Status | Basis |
|---|---|---|
| N1 (`SD1`) | **Verified** | The single constructor closes the wiring gap (checks 10 and 11). The exposed client and exact retries equality are measured correct (check 12). The translation table covers non-`ClientError` timeouts (check 13). `from None` is measured to suppress the leak (check 14). Check 63 backs the no-import claim. Residual in R4: live-only, fails loudly. |
| N2 (`SD6`) | **Verified** | The one compatible form is pinned, the second raise path is covered, and the clock is called once per iteration. Measured: an attribute on the original exception survives U2's re-raise, keeps its type, and keeps its traceback clean. |
| N3 (`SD2`) | **Verified** | Four shapes, one control per mechanism, all measured distinguishable. The check 9 and probe collision is resolved by the two-site allowlist. Residual wording at `security-design.md:175-178` (R7), and the probe-site constraint (R6). |
| N4 (`SD4`) | **Partly verified (blocking)** | For figures read directly off one record, the repair holds: one `present`, a pinned half-even rule over the exact value, presented strings in the tool result, and an exact-match check 5 with a working "15%[1]" control. The derived-figure half, added in this pass, is not buildable (R1). The mode control misses a float implementation (R2). Attribution is unchecked and unstated (R3). |

### Counts, recomputed

| Item | Claimed | Recomputed |
|---|---|---|
| Checks | 63, contiguous | 63, numbered 1 to 63 with no gaps, plus L1 and L2 |
| N-tagged | 16: N1 10-14 and 63; N2 22, 25, 26; N3 3-7; N4 52, 53 | 16, identical |
| Sub-requirements | 41 `OK` + 1 `Deferred` | 42; `upstream_ids` equals the coverage IDs; 41 `OK`, and `NFR12.5` `Deferred` against L2 |
| Targets against the Discharges column | equal | every `OK` target equals the set of checks whose Discharges cell names that ID; no Discharges ID falls outside `upstream_ids` |
| Cross-unit changes | three units, four changes | three units, four rows; two touch built U2 code. R1 option (b) could add a fifth (U5) |

### What must change before code generation

- **R1 only.** Choose (a) withdraw `derive`, or (b) specify its invocation path, its `C16` representation and its feasible inputs. Correct `security-design.md:267`. Add the `NFR3.1` deviation note. Each option is a paragraph plus check 53 and check 55 edits.
- **R2 to R8** are for the human at the gate. R2 (one fixture) and R6 (literal-only probe arguments) are cheap enough to fold into code generation's own check list.
