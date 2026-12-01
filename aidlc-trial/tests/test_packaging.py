"""Assertions for the `packaging` unit (Bolt 1).

Three of these were written BEFORE the files they check, because their expected
values already existed - the affirmed `custom` methodology's ordering clause:
"except where the expected answer already exists ... in which case we write that
check first."

Every assertion here runs with no credentials and no spend (LC-2, NFR8).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"
PYPROJECT = ROOT / "pyproject.toml"
README = ROOT / "README.md"
LICENSE = ROOT / "LICENSE"


def _requirement_lines() -> list[str]:
    return [
        line.strip()
        for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


# --- Written first: expected values known in advance ------------------------


def test_interpreter_floor() -> None:
    """NFR10, TC-1: the package runs on Python 3.11 or newer.

    The ambient interpreter on the authoring machine is 3.9.25 and is below the
    floor, so this is a real check rather than a tautology.
    """
    assert sys.version_info >= (3, 11), f"needs 3.11+, running {sys.version}"


def test_requirements_is_fully_pinned() -> None:
    """TC-2, NFR11: EVERY dependency pinned exactly - transitive included.

    Asserting only the direct dependencies would pass against a manifest that
    had lost its transitive pins, which is the exact regression this project
    already observed: `wcwidth` moved 0.8.4 -> 0.8.5 -> 0.9.0 across three clean
    freezes on one day.
    """
    lines = _requirement_lines()
    assert len(lines) >= 20, f"expected a full transitive lock, found {len(lines)}"
    for line in lines:
        assert "==" in line, f"not an exact pin: {line!r}"
        for loose in (">=", "<=", "~=", ">", "<", "*"):
            assert loose not in line, f"non-exact specifier {loose!r} in {line!r}"


def test_the_model_sdk_is_pinned() -> None:
    """TC-6: model access goes through boto3 on the default credential chain.

    This exists because an adversarial review found boto3 absent from the lock
    while the component catalogue declared it ModelClient's dependency. A clean
    clone would have installed the whole stack and still been unable to reach
    FR7 - the one gap that makes the demo's central comparison unrunnable.
    """
    names = {line.split("==")[0].lower() for line in _requirement_lines()}
    assert "boto3" in names, "boto3 is required for Bedrock access (TC-6)"
    assert "botocore" in names, "botocore is boto3's transitive dependency"


# --- Written after the files they check ------------------------------------


def test_no_credential_shaped_strings() -> None:
    """SR-2: no credential appears in any file a reader copies from.

    The pattern list is deliberately narrow. It catches a pasted AWS key and a
    credentialed index URL; it does not attempt to catch an arbitrary secret in
    an arbitrary format, because a broader pattern set produces false positives
    on legitimate base64-looking content.
    """
    patterns = [
        re.compile(r"--(?:extra-)?index-url\s+\S*://\S*:\S*@"),  # creds in a URL
        re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key id
        re.compile(r"aws_secret_access_key\s*=\s*\S+"),  # secret with a value
    ]
    for path in (REQUIREMENTS, PYPROJECT, README):
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for pattern in patterns:
            assert not pattern.search(text), f"{pattern.pattern} matched in {path.name}"


def _is_ignored(relative_path: str) -> bool:
    return (
        subprocess.run(
            ["git", "check-ignore", "-q", relative_path],
            cwd=ROOT,
            capture_output=True,
            check=False,
        ).returncode
        == 0
    )


def test_gitignore_excludes_the_environment_and_the_warehouse() -> None:
    """C2's only `must_exclude`, and an explicit Bolt 1 definition-of-done clause.

    This failed before Bolt 1: `.venv/` showed as untracked. An adversarial
    review found that the design had called this unverifiable while
    `git check-ignore` verifies it in one command.
    """
    assert _is_ignored(".venv/lib/x"), "the virtual environment must be excluded"
    assert _is_ignored("__pycache__/x.pyc"), "bytecode must be excluded"
    assert _is_ignored("mg.duckdb"), "the disposable warehouse must be excluded"


def test_gitignore_does_not_hide_the_evidence() -> None:
    """The NEGATIVE half, and the point of the pair.

    Per the affirmed rule that every gate gets a negative control: asserting
    only the exclusions above would pass against a `.gitignore` that also hid
    the run record, removing the project's only per-iteration evidence. It would
    also silently resolve OQ3 - whether the ground-truth manifest is committed -
    which is still open and owned by another unit.
    """
    assert not _is_ignored("run-record.jsonl"), "the run record must stay visible"
    assert not _is_ignored("ground-truth-manifest.json"), (
        "the manifest must stay visible - OQ3 is open"
    )
    # Re-keyed at the rename (BR8.7) to the reference's post-rename path. The
    # existence assertion is what keeps this line meaningful: without it, a path
    # that no longer exists would pass however `.gitignore` changed.
    reference = "meaninggate/verification/reference_six_denial_rates.py"
    assert (ROOT / reference).is_file(), f"{reference} must exist"
    assert not _is_ignored(reference), (
        "the reference implementation must be trackable (FR12.4)"
    )


def test_licence_exists_and_grants_use() -> None:
    """The affirmed practice: a repository shared under no licence conveys no
    usage grant, which defeats what LC-2 exists to deliver.

    The suite can confirm the file exists and names a licence; it cannot confirm
    the grant is legally what was intended - that is a judgement, not an
    assertion.
    """
    assert LICENSE.exists(), "LICENSE is required before the repo is shared"
    text = LICENSE.read_text(encoding="utf-8")
    assert "Apache License" in text, "expected Apache-2.0 per the human's choice"
    assert len(text) > 5000, "expected the full licence text, not a stub"


# --- R93 (unit runner SD1 step 12): the installed set equals the pins -----------------

#: What a virtual environment installs for itself, which no project pin names.
IGNORED = frozenset({"pip", "setuptools", "wheel"})


def canonical(name: str) -> str:
    """A distribution name in PEP 503's normal form."""
    return re.sub(r"[-_.]+", "-", name).lower()


def installed_set_differences(
    pins: list[tuple[str, str]], installed: list[tuple[str, str]]
) -> list[str]:
    """Every installed distribution not pinned, then every pin not installed."""
    wanted = {(canonical(name), version) for name, version in pins}
    have = {
        (canonical(name), version)
        for name, version in installed
        if canonical(name) not in IGNORED
    }
    return [f"unpinned {n}=={v}" for n, v in sorted(have - wanted)] + [
        f"not installed {n}=={v}" for n, v in sorted(wanted - have)
    ]


def _pins() -> list[tuple[str, str]]:
    return [
        (name.strip(), version.strip())
        for name, version in (line.split("==") for line in _requirement_lines())
    ]


def test_installed_distributions_equal_the_pins() -> None:
    """R93 (unit runner SD1 step 12, `NFR11.2`, decided `Q1`): the lock is the venv.

    Every distribution installed in the running interpreter's environment, apart
    from the installer's own `pip`, `setuptools` and `wheel`, is pinned at exactly its
    version, and every pin is installed. Measured: on CPython 3.11 `pyshacl` pulls
    `importlib_metadata` and `zipp`, which a 3.12-only freeze drops. The control is
    the same comparison fed a planted extra distribution, which it names.
    """
    import importlib.metadata

    installed = [
        (str(d.metadata["Name"]), d.version) for d in importlib.metadata.distributions()
    ]
    assert installed_set_differences(_pins(), installed) == []

    planted = [*installed, ("Planted_Extra", "1.0")]
    assert installed_set_differences(_pins(), planted) == [
        "unpinned planted-extra==1.0"
    ]
    missing = [pair for pair in installed if canonical(pair[0]) != "pytest"]
    assert "not installed pytest==9.1.1" in installed_set_differences(_pins(), missing)
