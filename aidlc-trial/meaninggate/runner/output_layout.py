"""Every path an invocation touches, fixed before any work, and the claims (`SD5`).

Output lives under `meaninggate-output/`, which is deliberately NOT ignored by git:
`git status` is `DC-1`'s only detection mechanism, so run artifacts stay visible
(`BR12.2`). The warehouse lives under the ignored `meaninggate-warehouse/`.

Claim before work, check before claim, never overwrite:

- the run directory is claimed with `mkdir(exist_ok=False)`;
- the scoring record, and the warehouse, with `open(path, "x")`;
- the read-only pre-checks exist so that a refusal writes nothing (`NFR9.5`), and the
  atomic claim still decides.

`claimed_warehouse` is the ONLY deletion the runner makes, and it removes only the
file this invocation claimed, and its `.wal`, on every exit path (`NFR9.9`). Nothing
under the output root is ever deleted or overwritten (`BR12.5`).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from meaninggate.runner.clock import basic_form
from meaninggate.runner.composer.text import untrusted_inline
from meaninggate.runner.refusals import (
    StartRefused,
    run_directory_exists,
    scoring_record_exists,
    scoring_results_exist,
    warehouse_file_exists,
)

OUTPUT_ROOT_NAME = "meaninggate-output"
WAREHOUSE_ROOT_NAME = "meaninggate-warehouse"
RUNS_DIRECTORY_NAME = "runs"
MANIFEST_FILE_NAME = "ground-truth-manifest.json"
RUN_RECORD_FILE_NAME = "run-record.jsonl"
WAREHOUSE_SUFFIX = ".duckdb"
WAL_SUFFIX = ".wal"


def invocation_identifier(timestamp: str, seed: int) -> str:
    """`run-<UTC ISO 8601 basic>-s<seed>`, from one reading of the injected clock."""
    return f"run-{basic_form(timestamp)}-s{seed}"


def shown(path: Path, base: Path | None = None) -> str:
    """A path for a message, relative to the invocation directory when it is under it.

    It came from the environment, so U2 neutralises it. Relative, it fits a line: an
    absolute temporary path can pass 80 columns and would have to be split.
    """
    if base is not None and path.is_relative_to(base):
        path = path.relative_to(base)
    return untrusted_inline(str(path))


@dataclass(frozen=True, slots=True)
class OutputLayout:
    """The paths of one invocation, relative to the directory it was run in."""

    base_directory: Path
    invocation_identifier: str

    def display(self, path: Path) -> str:
        """`path` as a reader sees it: relative to the invocation directory."""
        return shown(path, self.base_directory)

    @property
    def output_root(self) -> Path:
        return self.base_directory / OUTPUT_ROOT_NAME

    @property
    def run_directory(self) -> Path:
        return self.output_root / RUNS_DIRECTORY_NAME / self.invocation_identifier

    @property
    def manifest_path(self) -> Path:
        return self.run_directory / MANIFEST_FILE_NAME

    @property
    def run_record_path(self) -> Path:
        return self.run_directory / RUN_RECORD_FILE_NAME

    @property
    def warehouse_path(self) -> Path:
        return (
            self.base_directory
            / WAREHOUSE_ROOT_NAME
            / f"{self.invocation_identifier}{WAREHOUSE_SUFFIX}"
        )

    @property
    def scoring_results_path(self) -> Path:
        from meaninggate.refusal_evaluation.results import RESULTS_FILE_NAME

        return self.output_root / RESULTS_FILE_NAME

    @property
    def scoring_record_path(self) -> Path:
        from meaninggate.refusal_evaluation.scoring import SCORING_RECORD_FILE_NAME

        return self.output_root / SCORING_RECORD_FILE_NAME

    # --- read-only pre-checks: a refusal here writes nothing -------------------------

    def refuse_existing_run_directory(self) -> None:
        if self.run_directory.exists():
            raise StartRefused(
                run_directory_exists(shown(self.run_directory, self.base_directory))
            )

    def refuse_existing_scoring_files(self) -> None:
        if self.scoring_results_path.exists():
            raise StartRefused(
                scoring_results_exist(
                    shown(self.scoring_results_path, self.base_directory)
                )
            )
        if self.scoring_record_path.exists():
            raise StartRefused(
                scoring_record_exists(
                    shown(self.scoring_record_path, self.base_directory)
                )
            )

    # --- the claims ------------------------------------------------------------------

    def claim_run_directory(self) -> None:
        try:
            self.run_directory.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            raise StartRefused(
                run_directory_exists(shown(self.run_directory, self.base_directory))
            ) from None

    def claim_scoring_record(self) -> None:
        """Create the record empty with `open(path, "x")`. U2's store appends to it."""
        self.output_root.mkdir(parents=True, exist_ok=True)
        try:
            self.scoring_record_path.open("x").close()
        except FileExistsError:
            raise StartRefused(
                scoring_record_exists(
                    shown(self.scoring_record_path, self.base_directory)
                )
            ) from None

    def refuse_results_after_claim(self) -> None:
        """The results re-check, after the record claim and before any model call.

        The record claim serialises scoring runs, so this trips only if a results
        file appeared some other way. The empty record this invocation claimed then
        stays in place, and is named; nothing is deleted (`D3`, `BR12.5`).
        """
        if self.scoring_results_path.exists():
            raise StartRefused(
                scoring_results_exist(
                    shown(self.scoring_results_path, self.base_directory),
                    shown_claimed_record=shown(
                        self.scoring_record_path, self.base_directory
                    ),
                )
            )


@contextmanager
def claimed_warehouse(
    path: Path, left_in_place: tuple[Path, ...] = (), base: Path | None = None
) -> Iterator[Path]:
    """Claim `path` with "x"; remove it and its `.wal` on every exit path.

    `left_in_place` names what this invocation's earlier claims left, for the one
    refusal that fires after them.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.open("x").close()
    except FileExistsError:
        raise StartRefused(
            warehouse_file_exists(
                shown(path, base), tuple(shown(p, base) for p in left_in_place)
            )
        ) from None
    try:
        yield path
    finally:
        for leftover in (path, path.with_name(path.name + WAL_SUFFIX)):
            leftover.unlink(missing_ok=True)
