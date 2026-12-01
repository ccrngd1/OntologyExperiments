"""The reference script's pinned output, as literal constants beside its digest.

`PINNED_REFERENCE_OUTPUT` is the one source of the reference figures this project
cites (`BR8.3`, `AC9.5.5`). The six committed rates are decimal strings, not floats,
so every comparison against them is exact rational arithmetic (`D5`); nothing here is
ever serialised, and nothing here is computed.

These values were measured, not typed from a document. `test_reference_pin.py`
proves them twice, by two independent routes: once from the script's own stdout, run
as a subprocess in a fresh interpreter, and once against U3's separate spelling of
the same figures in `meaninggate.synthetic_data.parameters`, keyed by definition
name. An edit to either copy alone fails.

This module never imports, runs or reads the reference script. It only records where
the script lives - before and after its byte-identical move into this package - so
that every scan and import walk can exclude it by recorded path, never by filename
pattern (`team.md`, the learned rule on protective exclusions).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class PinnedReferenceOutput:
    """The reference script's stdout digest and the figures inside it.

    Every attribute is required. The six rates, their denominators and the descending
    ordering are all inside `stdout_sha256`; they are repeated here only so that
    readers can use them without re-running the script.
    """

    pinned_output_identifier: str
    stdout_sha256: str
    committed_rates: tuple[tuple[str, str], ...]
    committed_denominators: tuple[int, ...]
    descending_ordering: tuple[str, ...]
    spread_ratio: str
    spread_ratio_band: tuple[str, str]
    interpreters_verified: tuple[str, ...]
    pristine_source_git_blob: str
    pre_rename_path: str
    post_rename_path: str

    def __post_init__(self) -> None:
        """Refuse an internally inconsistent pin at construction, loudly."""
        if len(self.committed_rates) != 6 or len(self.committed_denominators) != 6:
            raise ValueError("the pin records exactly six rates and six denominators")
        names = tuple(name for name, _ in self.committed_rates)
        if len(set(names)) != 6:
            raise ValueError(f"definition names repeat in the pin: {names}")
        if self.descending_ordering != names:
            raise ValueError("descending_ordering must list the rates in their order")
        rates = [Decimal(rate) for _, rate in self.committed_rates]
        if rates != sorted(rates, reverse=True) or len(set(rates)) != 6:
            raise ValueError("the committed rates must be strictly descending")
        low, high = (Decimal(edge) for edge in self.spread_ratio_band)
        if not low <= Decimal(self.spread_ratio) <= high:
            raise ValueError("the committed spread ratio lies outside its own band")
        if any(denominator <= 0 for denominator in self.committed_denominators):
            raise ValueError("every committed denominator is a positive count")
        if self.pre_rename_path == self.post_rename_path:
            raise ValueError("the two reference paths must differ")

    @property
    def reference_paths(self) -> tuple[str, str]:
        """Both recorded locations, repository-relative, pre-rename first."""
        return (self.pre_rename_path, self.post_rename_path)


PINNED_REFERENCE_OUTPUT = PinnedReferenceOutput(
    pinned_output_identifier="reference-six-denial-rates:seed-42:claims-4000",
    # sha256 over the raw stdout bytes of `python -I -B <path>`, run from a
    # temporary working directory. Measured under Python 3.12.13 and 3.9.25, under
    # five PYTHONHASHSEED values, and under a different file name (`D4`).
    stdout_sha256="096eb20d63602fb9afe416947cd953906ab2313a237b26192231164d71783ee7",
    # Keyed by U5's six definition names, in the order the script prints them.
    committed_rates=(
        ("naive_header_with_front_end_rejections", "25.7"),
        ("header_grain_with_duplicates_and_reversals", "22.8"),
        ("line_grain_with_patient_responsibility_duplicates_and_reversals", "20.3"),
        ("line_grain_excluding_reversals_and_duplicates", "15.8"),
        ("first_pass_line_denial_rate", "12.8"),
        ("authorization_defect_slice", "7.6"),
    ),
    committed_denominators=(4000, 3696, 5600, 5296, 4745, 4745),
    descending_ordering=(
        "naive_header_with_front_end_rejections",
        "header_grain_with_duplicates_and_reversals",
        "line_grain_with_patient_responsibility_duplicates_and_reversals",
        "line_grain_excluding_reversals_and_duplicates",
        "first_pass_line_denial_rate",
        "authorization_defect_slice",
    ),
    # 25.7 over 7.6, rounded half-even to two places. The script prints it as 3.4x.
    spread_ratio="3.38",
    # AC1.1.3 and AC7.1.9 state the confirmed band in these numbers.
    spread_ratio_band=("2.87", "4.05"),
    interpreters_verified=("3.9.25", "3.12.13"),
    # What "unmodified" means for the ancestry check (BR8.5): the file's git blob.
    pristine_source_git_blob="38a09ac95e3aeb7b0ca38eb51774977a5e6a5feb",
    pre_rename_path="six-denial-rates.py",
    post_rename_path="meaninggate/verification/reference_six_denial_rates.py",
)
