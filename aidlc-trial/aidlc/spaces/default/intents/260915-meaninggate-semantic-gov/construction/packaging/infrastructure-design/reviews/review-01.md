**Reviewer:** aidlc-architecture-reviewer-agent

**Iteration:** 1

**Verdict:** NOT-READY

Adversarial review of `cicd-pipeline` for stage 3.4 Infrastructure Design, unit `packaging`. Zero Critical,
four Major, seven Minor. The reviewer confirms the two infrastructure documents are correctly near-empty — no
invented infrastructure, no smuggled deployment, every "not applicable" row justified. The defects are
staleness and gaps between what these documents specify and what Bolt 1 actually built.

### Major

`F-01` — check 3 (`pip freeze` equals `requirements.txt`) is the load-bearing lock check, and the test that
`traceability.json` maps `TC-2`/`NFR11` to does not implement it. `test_requirements_is_fully_pinned` asserts a
floor of twenty lines each containing `==`; it never runs `pip freeze` and never compares. That passes against
a manifest that has lost transitive pins — the exact `wcwidth` regression the file's own header calls "NOT
HYPOTHETICAL". The reviewer confirmed the freeze equals the manifest today, but by its own check, not the
project's.

`F-02` — `monitoring-design.md`'s "reproducibility replaces retention" is false for the one artifact it calls
the only per-iteration evidence. `TC-7` governs data *generation*; the run record is at-least-twenty distinct
live model calls (`OC-1`), which by construction cannot be regenerated without the cache the project forbids.
The document argues no retention is needed and simultaneously spends its whole `packaging` contribution
protecting that record from `.gitignore`. `infrastructure-specification.md` repeats it from the other side by
omitting the run record from persistent state.

`F-03` — check 11 and its test no longer describe the guard that holds. `force-exclude = true` is now the
load-bearing part — the reviewer confirmed `--no-force-exclude` yields 17 errors — but neither check 11 nor
`test_reference_implementation_is_excluded_from_tooling` asserts it. The test reads only `extend-exclude` and
`mypy.exclude`, so it stays green with `force-exclude` deleted, at which point `ruff format six-denial-rates.py`
rewrites the frozen file. This is the exact "guard looks present while doing nothing" shape of the team's own
recorded learning, one level up.

`F-04` — `pyproject.toml` claims the two evidence scripts "are collected as ordinary tests rather than run by
hand", and they are not. `pytest --collect-only` finds 8 tests, all from `test_packaging.py`; both scripts
expose `main()` behind `__main__` and define no `test_*` callable, so the `python_files` config is inert. A
reader trusting that comment believes `pytest` gates checks 8 and 9; it does not. Side effect: `testpaths`
pointing at the intents tree makes every run traverse the record tree and write `__pycache__` into artifacts.

### Minor

`F-05` "twenty" is stale in three places; the lock is 27. `F-06` checks 4 and 5 are scoped to `meaninggate/`
and omit `tests/`, which the build lints in practice. `F-07` check 1 is a stdout comparison, not a gating
command, contrary to the table's own preamble. `F-08` `traceability.json` drops `NFR10`, `TC-6` and others the
upstream pass declared this unit's, two of which these documents directly address. `F-09` two rows (`TC-7`,
`VC-6`) are `OK` against paragraphs that narrate rather than discharge the ID, one of them the unsound one from
F-02. `F-10` none of the ten section anchors in `traceability.json` resolve, and two point at bold text rather
than headings. `F-11` see below.

### F-11 — the Bedrock probe, and it is good news

The reviewer challenged `infrastructure-specification.md`'s claim that the only mitigation for unverified model
access was "the failure is loud", and ran the control-plane probe the document said did not exist. Result:
credentials are present (`arn:aws:sts::000000000000:assumed-role/Admin/cc-REDACTED`), and
`bedrock:ListFoundationModels` in `us-east-1` returns **118 models, including 14 Anthropic Claude ids**. All
read-only, zero spend, no `InvokeModel`, so permitted by the credential-free rule.

This does not verify `InvokeModel` — model-not-enabled is a runtime-plane condition and stays genuinely
unverified — but it retires the three most likely failure classes: absent credentials, wrong region, and an
account with no Bedrock presence. The residual risk is invocation entitlement for a specific model id, not
blanket unverified access.

### Checked and clean

The reviewer ran everything: `ruff check`, `ruff format --check`, `mypy`, `pytest` (8 passed), both evidence
scripts (17 assertions each, exit 0), `force-exclude` in both directions with a working negative control, the
pinned digest (matches), `git check-ignore` for all six paths, the credential-string patterns, and confirmed
`pip freeze` literally equals the manifest today. The CI tension is honest rather than a dodge, and nothing in
the eleven checks is runner-hostile. The README carries the platform limitation the specification requires.
