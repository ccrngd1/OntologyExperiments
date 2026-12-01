**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1

### Summary

Most of the code matches the approved plan, and much of it is careful work. I confirmed the following by running it myself:

- 367 passed and 2 deselected in 387 s, using the no-cache flags.
- `ruff check`, `ruff format --check` and `mypy` (39 files) are clean.
- Check 1 exits 0 with 17/17.
- The 22 manifest writes match the files on disk.
- All 116 traceability rows with status `OK` point at single files that exist.
- C16 matches the frozen shape.
- No runtime `duckdb` import exists in the unit.
- The ungoverned import closure reaches no governed module and no register symbol except `COLUMN_NAMES`.
- Neither harness imports the adapter.

Four problems block the verdict. Each one is shown below with a mutation or input that runs.

1. Two of the three N3 confinement controls cannot fail.
2. V1 check 1 does not see several realistic kinds of figure, including the derived figures the human decided to forbid.
3. Deviation 9 lets a governed answer pass V1 with no provenance at all. One case is an empty answer recorded as `answered`.
4. Deviation 8 attaches the wrong metric's provenance to the root-cause claim, and which metric it picks depends on the order of tool calls.

Every probe script lives under `/tmp/cgrev/`. Nothing in the workspace was changed except this file. A raw before/after walk showed only framework session files, the audit shard, and an mtime change on `.ruff_cache`. The fingerprint walk excludes `.ruff_cache`.

### Findings

**B1 (blocking): checks 4 and 5 (N3) cannot tell the probe's mechanisms apart, so two of the three settings it reads are untested.** Each control is refused on two grounds, and the second ground is always `lock_configuration = false`.

- Check 4 uses `read_only=True`, which leaves external access on AND the configuration unlocked.
- Check 5 uses a read-write connection with external access off, which is also unlocked.

So `lock_configuration` alone decides checks 4, 5 and 6. I replaced `_probe_connection` with a version that ignores `access_mode`: checks 3–7 all pass (`/tmp/cgrev/probe_mut.py`). They also all pass with a version that ignores `enable_external_access`.

The shape that mutant accepts is real. A read-write connection with `SET enable_external_access=false; SET lock_configuration=true` reports `('automatic', False, True)` and still runs `CREATE TABLE`. The real probe refuses it, but no test would notice if that part of the probe were removed. The same holds for `read_only` + external access on + locked, which reports `('read_only', True, True)`.

This matters because `cicd-pipeline.md` names check 5 as one of the five checks that matter most, "the only thing stopping a well-meaning simplification" (`tests/harnesses/test_confinement_probe.py:137-161`).

Fix: each control should differ from the confined shape in exactly one setting, and be locked. Check 4 should be read-only + external ON + locked. Check 5 should be read-write + external off + locked. Check 6 stays as it is.

**B2 (blocking): the V1 check 1 tokeniser does not see signed, bracketed, colon-joined, leading-dot or letter-prefixed-currency figures.** The lookbehind in `_FIGURE` (`meaninggate/harnesses/governed.py:230-234`) excludes `- . / : $ [` so that identifiers like `CARC-197` are not read as figures. The side effect is that each of these passes V1 with no marker (`/tmp/cgrev/v1probe.py`):

- `It fell -3.3% versus last quarter.`
- `a change of -3.3 points`
- `The prior quarter was [9.0%].`
- `Prior quarter:9.0%.`
- `Excess of .5% over baseline.`
- `It costs US$4.7M.`
- `It costs $$4.7M.`

The first two are exactly the derived "up/down 3.3 points" figure the human forbade at infrastructure-design review 2. BR5.1 says every numeric, percentage and currency token. Check 48's control plants only one bare integer (`Across 12 claims`), so it cannot catch this.

Fix:
- Treat a leading sign as part of the token unless a word character comes directly before it (`CARC-197` stays excluded).
- Treat a bracketed figure that is not `\[\d+\]` as a figure.
- Accept an alphabetic currency prefix.
- Add one negative-control fixture per shape to check 48.

**B3 (blocking): deviation 9 lets a governed answer carry no provenance and still pass V1.** Check 4 runs only when the literal `Root cause:` appears (`governed.py:616-626`), and `claim_set min: 1` (`functional-design/entities.md`) is not enforced. Every one of these passes V1:

- `The rate was 12.3%[1]. The cause is that Riverside stopped submitting notifications.`
- `...\nRoot cause - Riverside stopped submitting notifications.`
- A wholly unmarked causal answer: `Denials spiked because Riverside stopped submitting prior authorizations; it is costing millions.` It has an empty claim set.
- The approved mockup's own governed prose (`mockups.md:477`) writes `Root cause is the plan's notification gap`. Under this rule, the causal claim the whole demonstration turns on is never checked.

Worse, a governed run that uses up `TURN_CEILING` on tool calls is recorded as `outcome_kind: answered` with `answer_value: ""` and zero claims (`/tmp/cgrev/ceiling.py`). Three such runs would give one digest, so U8's VC-2 identity check would pass on three empty answers.

BR5.5 has no condition. V1 is documented as "deliberately stricter than the model is reliable", and making the check depend on the model obeying a formatting instruction reverses that. The stated reason, U7's refusal path, is a future need. It is being met today by making a refusal look the same as an unsupported answer.

Fix:
- On the canonical question, require a non-empty claim set and a root-cause sentence, and fail check 4 when there is none.
- Fail empty prose.
- When U7 needs refusals, give them an explicit, distinguishable outcome of their own.

Check 44's and 46's fixtures currently rely on the relaxation (`assert answer.claim_set == ()`). They will need a different subject.

**B4 (blocking): deviation 8 breaks BR5.9 and makes the claim set depend on tool-call order.** BR5.9 binds a non-numeric claim's version and lineage to "the metric result record whose figure that claim explains". `_record_in_scope` (`governed.py:455-461`) instead takes the lowest-marker metric record. With the same four tools called in a different order (`/tmp/cgrev/scope_probe.py`):

- Rate first: the root-cause claim carries `4.2` / `lin-first_pass_line_denial_rate-4.2-…`.
- Money first: it carries `1.0` / `lin-dollars_at_risk-1.0-…`.

In the second case the causal claim cites the dollars metric, not the denial rate. Because `render_reference_entry` feeds the digest, runs that differ only in tool order give different digests. That is the VC-2 risk the earlier design review raised. Check 54 tests only the rate-first order, so it is not a control for this.

Fix: bind deterministically. Either use the `GOVERNED_METRIC` record, or use the metric record(s) marked in the same sentence, and fail the run when that is ambiguous. Add a money-first fixture to check 54.

**F1 (should fix): check 13 takes its rows from the implementation's own tables.** `_client_error_rows` iterates `transport_module.THROTTLED_ERROR_CODES` and the other code tables, and pins only six codes. With `ServiceUnavailableException`, `ModelNotReadyException`, `UnrecognizedClientException` and `ExpiredTokenException` removed, check 13 still passes. A 503 then translates to `ProviderCallFailed`, which is fatal (`/tmp/cgrev/t13.py`). "One fixture per row of SD1's table" needs SD1's table written out literally in the test (`tests/harnesses/test_transport.py:200-232`).

**F2 (human decision): seed 42, the mockup's seed, cannot yield a cited root cause.** `bind_governed_terms` binds neither the advanced-imaging cohort nor the policy on seed 42 ("this generated world holds no advanced imaging policy"). Seeds 3 and 7 bind. Once B3 is fixed, a seed-42 governed run will correctly fail. Today it can only pass by leaving out the root cause. U9's default seed must not be 42, or the generator must guarantee the policy.

**F3 (human decision): the Ohio / last-quarter qualifiers.** Both harnesses get identical bytes, so the input is fair. The output is not held to the same honesty standard, though. The governed answer will present a figure for the whole world and the whole period in reply to "Ohio last quarter", and V1 cannot detect a scope claim in prose. The mockup's governed text says "for Ohio outpatient imaging … last quarter", and nothing on this path makes that true. The options are:

- reword the question, or
- have the governed answer state the scope it actually computed, and have U9 render that scope.

Keeping the wording and letting the governed side appear to answer it would present a scope the governed side never computed.

**F4 (human decision): `$0.0M`.** In the 300-claim test world, check 5's money path is only ever exercised against `$0.0M`, since $24,943.77 rounds to zero at one decimal of a million. The default 20,000-claim world will probably render a real figure. Still, a non-zero amount presented as a zero is the pattern `team.md` warns against. Consider a `PresentationError` below 0.05M, or a unit that changes with magnitude. SD4 pins the rule, so this is not blocking.

**F5 (minor): the limits of check 61.**
- The guard reaches grandchildren only when they keep `PYTHONPATH`, as the summary states.
- The control proves the guard is armed only for a direct `socket.create_connection` call. `_RefusedSocket` also covers urllib3's path, but no test asserts that.
- `--deselect` does prevent recursion: collection shows 365/369, 4 deselected.

**F6 (minor): check 62 reverses file order only.** Order inside each file is unchanged, which is weaker than "in reverse order" suggests.

**F7 (minor): deviation 10 loses the rejected prose.** When V1 rejects an answer, the rejected prose and the successful call are persisted nowhere, although the failure itself is loud. U9 should keep a diagnostic, outside the record.

**F8 (minor): the U2 change is sound, with one edge case.** The type is preserved on all three raise paths, `invoke_and_record` behaves as before, and `retry_attempts_of` returns `None` rather than a default. The edge case: `_attach_retry_attempts` uses `setattr`, so an exception class with `__slots__` and no `__dict__` would raise `AttributeError` there and hide the original error. This is theoretical for today's transports.

**Deviations, judged:**
- #1 legitimate.
- #2 legitimate. The guard that no match is converted to a number is present and was checked.
- #3 legitimate. A traversal start node would need free text.
- #4 acceptable. It adds a real enumerated filter with behaviour, and it weakens nothing, even though it was added to satisfy the check's floor.
- #5 legitimate, but see F2.
- #6: see F3.
- #7 legitimate.
- #8 blocking (B4).
- #9 blocking (B3).
- #10 acceptable (F7).
- #11 legitimate. `""` for the absent query follows C16's `str`.
- #12 legitimate.

**Honesty rules I checked and found intact:**
- No client or credential is resolved at import (check 16's poisoned import).
- Nothing substitutes a canned response.
- Each loop records one iteration with summed tokens and the final provider identifier.
- Failures are appended before any raise.
- Fatal classes abandon the run; retryable ones continue.
- `retry_attempts` counts only repeats after a failure.
- The extractor never selects between candidate figures, and nothing branches on an extracted figure.
- The governed side does no arithmetic, and `present` rounds half-even over a `Fraction`.
- Model SQL runs at one site, verbatim.
