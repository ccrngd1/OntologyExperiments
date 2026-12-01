## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-09-25T16:22:40Z
**Iteration:** 1

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Minor | meaninggate/ontology/gate.py > module docstring line 6 | The docstring states "There is exactly one `try` in this module" but there are three `try` blocks: line 121 `except ParseException` (re-raise) in `_preparse_select_bodies`, line 159 `except ImportError` in `_progress`, line 174 `except SHAPES_FAILURE_TYPES` in `validate`. All three use narrow exception types; no structural invariant is violated and no test is broken. The code-summary table's wording "on the validation path" is defensible; the module docstring's "in this module" is not. A maintainer reading the docstring would have a false mental model of the file's exception-handling surface. | Correct the gate.py module docstring's claim from "exactly one `try` in this module" to "exactly one `try` in `validate()` itself" (or equivalent accurate wording). No code or test changes are needed. | New |
| R-02 | Minor | tests/ontology/test_traversal.py > test_every_compiled_query_carries_an_explicit_order_by > floor assertion | The `assert len(selects) >= 5` floor passes because the traversal.py module docstring (line 1) contains both "SELECT" and "ORDER BY" in its commentary text, supplying a 5th match alongside the 4 actual SPARQL queries. If that docstring were edited to remove the commentary, the floor would silently drop to 4 and would still pass, making it a weakened vacuity guard without any visible failure. The load-bearing per-query `missing` check is unaffected and would still catch any query added without ORDER BY; the fragility is in the floor's guarantor only. | Lower the floor constant to 4 (the actual SPARQL query count) or add an explicit comment stating the 5th match is the module docstring rather than a query. A floor of 4 is safe because the per-query `missing` check is the authoritative assertion. | New |

### Validation Tool Results

The following checks were run directly against the workspace:

- `pytest tests/ontology -q` — **65 passed** in approximately 36 seconds. Exact count
  matches the code-summary claim.
- Full suite `pytest -q` — **197 passed**. Matches the code-summary claim.
- `.venv/bin/ruff check meaninggate/ tests/` — **All checks passed.** Clean across 44 files.
- `.venv/bin/ruff format --check` — **44 files already formatted.**
- `.venv/bin/mypy meaninggate/` — **Success: no issues found in 22 source files.**
- Negative controls: grep confirmed **11 occurrences** of "NEGATIVE CONTROL" across the
  test files. Each was read; every one is genuinely discriminating (detailed below).
- File line counts: `wc -l` over all 7 source files matched the code-summary table
  exactly (terms.py 123, model.py 355, materialise.py 239, shapes.ttl 118, gate.py 217,
  traversal.py 311, __init__.py 141).
- Traceability: 78 rows verified — 69 OK, 7 Deferred, 2 N/A. All 69 OK rows have target
  paths that exist on disk (`os.path.exists` check over every OK row returned 0 bad
  targets).
- ORDER BY sweep: re-ran the `whole_strings` reassembly logic in isolation. Found 5
  SELECT-bearing strings in `traversal.py`; all 5 contain ORDER BY. The 4 actual SPARQL
  queries each have their ORDER BY in the constant-literal portion of the f-string and
  are correctly reassembled. The fifth is the module docstring.
- Try-block inventory in gate.py: `ast.walk` over `gate.py` found exactly 3 `Try` nodes
  (lines 121, 159, 174). None has a bare or broad handler (Exception\|BaseException).
- Clean-world degenerate check: `ViolationInjector().clean_world(7, claim_count=300)`
  materialises to 581 claim lines (87 denials, 11 rejections, 17 903 total triples).
  The SHACL shapes have ample focus nodes; the clean-control is not trivially satisfied.

### Negative-control audit

All 11 declared controls were examined. Each was verified to be genuinely
discriminating:

1. **Check 3** (`test_a_different_seed_yields_a_different_graph`) — passes only if
   `materialise` is NOT a constant function. Verified: two seeds produce
   `set(forty_two) != set(forty_three)`. A materialiser that returns a fixed graph would
   fail here.

2. **Check 6** (`test_the_clock_scan_detects_a_planted_call`) — asserts the AST scan
   flags a planted `datetime.now()` call. The planted fixture is never imported, only
   parsed. Would fail if the `FORBIDDEN_CALLS` frozenset or the `ast.Attribute` matching
   were wrong.

3. **Check 9** (`test_the_import_walk_sees_a_known_present_import`) — asserts the import
   graph walk sees `meaninggate.ontology.model` from `materialise.py`. Without this, the
   import-closure walk could pass vacuously by resolving no imports at all.

4. **Check 15** (`test_a_blank_node_shape_is_detected_as_such`) — runs a `sh:property`
   shape against clean data and asserts the violation is reported with the
   `<unnameable-blank-node-shape>` sentinel. Verifies the failure mode NFR16.1 forbids
   actually occurs, not just that named shapes exist.

5. **Check 20** (`test_clean_data_is_accepted`) — the primary gate control. A gate that
   rejects everything satisfies checks 17–19 and fails only here. The clean world is not
   degenerate (581 claim lines verified above).

6. **Check 24** (`test_owlrl_does_not_detect_the_disjointness_violation`) — asserts
   `owlrl` does NOT flag a doubly-typed instance. Verifies the named SHACL shape is doing
   the work, not hidden reasoning. Confirms `len(graph) > before` so the OWL closure
   actually ran before checking the negative result.

7. **Check 31** (`test_the_broad_except_scan_detects_a_planted_handler`) — asserts the
   `_broad_handlers` scan flags a planted `except Exception`. Ensures the scan cannot
   pass vacuously.

8. **Check 36** (`test_a_complete_cohort_yields_no_finding`) — constructs a graph where
   every expecting health system has a submitted request and asserts `None` is returned.
   Without this, a traversal that always reports an absence would pass check 35.

9. **Check 42** (`test_a_citation_whose_span_is_absent_is_rejected`) — appends a suffix
   not in the document and asserts the substring check correctly fails. Confirms the
   comparison in check 41 is actually comparing against real document content.

10. **Order-by sweep control** (`test_the_order_by_sweep_detects_a_planted_query`) —
    appends an f-string `SELECT` without ORDER BY to the module source and asserts the
    sweep detects it. Specifically validates the f-string reassembly path, not just plain
    string literals.

11. **Progress silent-by-default control** (`test_progress_is_silent_by_default`) — runs
    the gate with `report_progress=False` (the default) and asserts no output is printed.
    Without this, a gate that prints unconditionally would pass the progress test while
    polluting every other test's stdout.

### Summary

All 65 unit tests pass; the full suite of 197 passes. Every key claim was verified by
execution rather than reading: test counts, line counts, traceability targets, the ORDER
BY sweep, the clean-world focus-node count, and the negative-control discrimination. Two
minor documentation issues were found — an inaccurate `try`-count claim in the gate
module docstring and a fragile floor assertion in the ORDER BY sweep test — but neither
affects the structural or behavioral correctness of the implementation. The code is
ready for a developer to build on without architectural guidance beyond what is present.

READY
