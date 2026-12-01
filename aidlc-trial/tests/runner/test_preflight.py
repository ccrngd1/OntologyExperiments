"""Checks R7-R14: settings, the credential check, refusals, and empty listings.

Every test of the REAL credential check runs in a guarded child whose environment is
built from nothing, with instance metadata disabled: on this host an IAM role would
otherwise resolve through instance metadata, and a test of the ambient chain would
test the host, not the code. Unit tests stub `RunnerDependencies.credential_check`.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from meaninggate.runner.model_settings import (
    MODEL_IDENTIFIER_PATTERN,
    MODEL_REGION_PATTERN,
    MODEL_TEMPERATURE_PATTERN,
    RawModelSettings,
    setting_is_valid,
    validate,
)
from meaninggate.runner.refusals import (
    MESSAGE_BUILDERS,
    MODEL_FREE_COMMAND,
    RefusalKind,
    StartRefused,
    credentials_not_found,
    model_identifier_not_configured,
)
from tests.runner._guard import (
    REPO_ROOT,
    guarded_environment,
    python_argv,
    read_report,
    run_child,
)
from tests.runner._support import (
    Counter,
    RecordingEnvironment,
    assert_portable_capture,
    build_small_world,
    configured_environment,
    run_in_process,
    stubbed_dependencies,
    tree_listing,
    unresolvable,
)

RUNNER = REPO_ROOT / "meaninggate" / "runner"


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def test_settings_patterns_are_matched_in_full() -> None:
    """R7 (`NFR9.4`, `D4`): anchored patterns, matched by `fullmatch` only.

    The accepted values are the controls. `"0.7 "` is the control against a
    `re.match` regression: `match` accepts it, `setting_is_valid` does not.
    """
    for value in ("nan", "1e-1", "-0.1", " 0.7", "0.7 ", "abc", "inf", "", "+1"):
        assert not setting_is_valid(MODEL_TEMPERATURE_PATTERN, value), value
    for value in ("0.7", "0", "1.0"):
        assert setting_is_valid(MODEL_TEMPERATURE_PATTERN, value), value
    assert not setting_is_valid(MODEL_REGION_PATTERN, "us east 1")
    for value in ("us-east-1", "eu-central-2", "us-gov-west-1"):
        assert setting_is_valid(MODEL_REGION_PATTERN, value), value
    for value in ("model\x1b[2J", "   ", "a b", "modéle"):
        assert not setting_is_valid(MODEL_IDENTIFIER_PATTERN, value), repr(value)
    assert MODEL_TEMPERATURE_PATTERN.match("0.7 ") is not None, "the control's premise"

    tree = ast.parse((RUNNER / "model_settings.py").read_text(encoding="utf-8"))
    pattern_names = {
        "MODEL_IDENTIFIER_PATTERN",
        "MODEL_REGION_PATTERN",
        "MODEL_TEMPERATURE_PATTERN",
    }
    users = set()
    method_calls = set()
    for function in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        for node in ast.walk(function):
            if isinstance(node, ast.Name) and node.id in pattern_names:
                users.add(function.name)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                if node.value.id == "pattern":
                    method_calls.add(node.attr)
    assert users <= {"setting_is_valid", "validate"}
    assert method_calls == {"fullmatch"}


def _stdout_sections(stdout: str) -> tuple[int, int, int]:
    """(index of RUN, of the ERROR block, of "[1/6]", or -1)."""
    return (
        stdout.find("--- RUN "),
        stdout.find("ERROR: "),
        stdout.find("[1/6]"),
    )


def test_a_missing_or_malformed_identifier_refuses_before_stage_one(
    small, tmp_path: Path
) -> None:
    """R8 (`NFR9.3`, `NFR9.4`): refused after RUN, before `[1/6]`, with the remedy.

    Unset, three spaces and empty give `model_identifier_not_configured`. A set but
    malformed identifier gives `model_setting_invalid`, naming the variable, its ESC
    rendered `\\x1b`. Counting stubs show no generator call and no transport call.
    Control: both settings configured pass the preflight and reach the generator.
    """
    cases = {
        "unset": ({}, RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED),
        "spaces": (
            {"MEANINGGATE_MODEL_IDENTIFIER": "   "},
            RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED,
        ),
        "empty": (
            {"MEANINGGATE_MODEL_IDENTIFIER": ""},
            RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED,
        ),
        "malformed": (
            {"MEANINGGATE_MODEL_IDENTIFIER": "model\x1b[2J"},
            RefusalKind.MODEL_SETTING_INVALID,
        ),
    }
    for label, (values, kind) in cases.items():
        directory = tmp_path / label
        directory.mkdir()
        dependencies = stubbed_dependencies(
            small, directory, environment=RecordingEnvironment(values)
        )
        captured = run_in_process([], dependencies)
        assert captured.status == 1, label
        run, error, stage = _stdout_sections(captured.stdout)
        assert 0 <= run < error and stage == -1, label
        assert MODEL_FREE_COMMAND in captured.stdout, label
        assert dependencies.generate.calls == 0, label
        assert dependencies.model_client.transport.invocations == 0, label
        assert "MEANINGGATE_MODEL_IDENTIFIER" in captured.stdout, label
        if kind is RefusalKind.MODEL_SETTING_INVALID:
            assert "\\x1b[2J" in captured.stdout and "\x1b" not in captured.stdout
    configured = stubbed_dependencies(small, tmp_path / "configured")
    (tmp_path / "configured").mkdir()
    assert run_in_process([], configured).status in (0, 2)
    assert configured.generate.calls == 1


def test_no_resolvable_credential_refuses_before_stage_one(
    small, tmp_path: Path
) -> None:
    """R9 (`NFR9.3`): `credentials_not_found`, naming what to set, before any work.

    The control is R8's configured run, which resolves and proceeds.
    """
    dependencies = stubbed_dependencies(
        small, tmp_path, credential_check=Counter(unresolvable)
    )
    captured = run_in_process([], dependencies)
    assert captured.status == 1
    assert "no model credentials found" in captured.stdout
    assert "AWS_PROFILE" in captured.stdout and "AWS_ACCESS_KEY_ID" in captured.stdout
    assert "ProfileNotFound" in captured.stdout
    assert MODEL_FREE_COMMAND in captured.stdout
    assert dependencies.generate.calls == 0
    assert (
        RefusalKind.CREDENTIALS_NOT_FOUND
        is credentials_not_found("", "ProfileNotFound").refusal_kind
    )


CREDENTIAL_PROBE = """
import json

from meaninggate.harnesses.transport import resolve_credential_source

source = resolve_credential_source("us-east-1")
print(json.dumps([source.method, source.error_class_name]))
"""


def _probe(tmp_path: Path, **environment: object) -> tuple[list, object]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    child_environment = guarded_environment(tmp_path, **environment)  # type: ignore[arg-type]
    completed = run_child(
        python_argv("-c", CREDENTIAL_PROBE), cwd=tmp_path, environment=child_environment
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout), read_report(child_environment)


def test_the_real_credential_check_resolves_nothing_under_the_guard(
    tmp_path: Path,
) -> None:
    """R10 (`NFR8.3`): the real check, guarded: not resolvable, and no connect.

    Control: sentinel keys give `env`, again with no connect recorded.
    """
    from tests.runner._support import sentinel_credentials

    result, report = _probe(tmp_path / "nothing")
    assert result == [None, None]
    assert report.connects == ()
    keys = sentinel_credentials()
    result, report = _probe(
        tmp_path / "sentinel",
        AWS_ACCESS_KEY_ID=keys["AWS_ACCESS_KEY_ID"],
        AWS_SECRET_ACCESS_KEY=keys["AWS_SECRET_ACCESS_KEY"],
    )
    assert result == ["env", None]
    assert report.connects == ()


def test_instance_metadata_is_what_keeps_the_guard_report_empty(tmp_path: Path) -> None:
    """R11 (`NFR8.3`, `NFR8.1`): the control for R10.

    With `AWS_EC2_METADATA_DISABLED` removed, the same child records at least one
    connect to the metadata address, although botocore swallows the refusal and
    reports no credentials. A guard that only raised would not see it.
    """
    tmp_path.mkdir(parents=True, exist_ok=True)
    environment = guarded_environment(tmp_path, metadata_disabled=False)
    completed = run_child(
        python_argv("-c", CREDENTIAL_PROBE), cwd=tmp_path, environment=environment
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == [None, None]
    assert any("169.254.169.254" in line for line in read_report(environment).connects)


def test_model_free_commands_read_no_meaninggate_setting(small, tmp_path: Path) -> None:
    """R12 (`NFR8.2`): the model-free and six-rate runs never read `MEANINGGATE_*`.

    Control: a stubbed full run with the same mapping refuses at start-up with
    `model_setting_invalid`, so the value would have been read.
    """
    for argv, six in ((["--model-free"], False), ([], True)):
        directory = tmp_path / ("six" if six else "model-free")
        directory.mkdir()
        environment = RecordingEnvironment({"MEANINGGATE_MODEL_TEMPERATURE": "nan"})
        dependencies = stubbed_dependencies(
            small, directory, model_free=True, environment=environment
        )
        captured = run_in_process(argv, dependencies, six_definitions=six)
        # The six-rate status is U8's band verdict (`BR9.9`), and this 300-claim world
        # is not the size the band was calibrated at, so the expected status is read
        # from the command's own band word rather than assumed to be 0.
        outside = "outside the expected band" in " ".join(captured.stdout.split())
        assert captured.status == (1 if six and outside else 0), captured.stdout[-2000:]
        assert "No model was used" in captured.stdout or not six
        assert not [key for key in environment.reads if key.startswith("MEANINGGATE_")]
        assert dependencies.credential_check.calls == 0
    control = tmp_path / "full"
    control.mkdir()
    refused = run_in_process(
        [],
        stubbed_dependencies(
            small,
            control,
            environment=configured_environment(MEANINGGATE_MODEL_TEMPERATURE="nan"),
        ),
    )
    assert refused.status == 1
    assert "MEANINGGATE_MODEL_TEMPERATURE" in refused.stdout


PRECLAIM_CHILD = """
import sys
from pathlib import Path

from meaninggate.harnesses.transport import CredentialSource
from meaninggate.runner.dependencies import RunnerDependencies
from meaninggate.runner.entry import run_command

case = sys.argv[1]
argv = sys.argv[2:]
environment = {"MEANINGGATE_MODEL_IDENTIFIER": "planted.model-v1"}
if case == "identifier_unset":
    environment = {}
if case == "setting_invalid":
    environment["MEANINGGATE_MODEL_REGION"] = "us east 1"
check = (lambda region: CredentialSource("env", None))
if case == "credentials":
    check = None
clock = lambda: "2026-09-29T12:00:00Z"
values = dict(environment=environment, clock=clock)
if check is not None:
    values["credential_check"] = check
sys.exit(run_command(argv, dependencies=RunnerDependencies(**values)))
"""

PRECLAIM_CASES = {
    "argument_seed": ("argument", ["--seed", "é"], None),
    "argument_colour": ("argument", ["--color", "x"], None),
    "argument_unknown": ("argument", ["--nope"], None),
    "argument_two_commands": (
        "argument",
        ["--model-free", "--score-refusal-evaluation"],
        None,
    ),
    "argument_zero_count": (
        "argument",
        ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "0"],
        None,
    ),
    "argument_no_seed": (
        "argument",
        ["--score-refusal-evaluation", "--claim-count", "300"],
        None,
    ),
    RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED.value: ("identifier_unset", [], None),
    RefusalKind.MODEL_SETTING_INVALID.value: ("setting_invalid", [], None),
    RefusalKind.CREDENTIALS_NOT_FOUND.value: ("credentials", [], None),
    RefusalKind.SEED_BINDS_NO_GOVERNED_TERM.value: (
        "configured",
        ["--model-free", "--seed", "11"],
        None,
    ),
    RefusalKind.RUN_DIRECTORY_EXISTS.value: (
        "configured",
        [],
        "meaninggate-output/runs/run-20260929T120000Z-s7",
    ),
    RefusalKind.SCORING_RECORD_EXISTS.value: (
        "configured",
        ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"],
        "meaninggate-output/refusal-evaluation-run-record.jsonl",
    ),
    RefusalKind.SCORING_RESULTS_EXIST.value: (
        "configured",
        ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"],
        "meaninggate-output/refusal-evaluation-results.json",
    ),
}


@pytest.mark.parametrize("case", [*sorted(PRECLAIM_CASES), "control_listing_moves"])
def test_a_pre_claim_refusal_writes_nothing(case: str, small, tmp_path: Path) -> None:
    """R13 (`NFR9.5`): every argument error and seven kinds, in an empty directory.

    The listing, sizes and times included, is identical before and after. A
    pre-existing file for a P8 pre-check is part of the listing and stays byte for
    byte. `warehouse_file_exists` is R17's, because it fires after the claims.
    Control: a stubbed model-free run in the same kind of directory creates the
    output root, so the listing is shown to move.
    """
    if case == "control_listing_moves":
        work = tmp_path / "work"
        work.mkdir()
        before = tree_listing(work)
        captured = run_in_process(
            ["--model-free"], stubbed_dependencies(small, work, model_free=True)
        )
        assert captured.status == 0
        assert tree_listing(work) != before
        assert (work / "meaninggate-output").is_dir()
        return
    mode, argv, existing = PRECLAIM_CASES[case]
    work = tmp_path / "work"
    work.mkdir()
    if existing is not None:
        target = work / existing
        if existing.endswith((".jsonl", ".json")):
            target.parent.mkdir(parents=True)
            target.write_text("{}\n", encoding="ascii")
        else:
            target.mkdir(parents=True)
    before = tree_listing(work)
    completed = run_child(
        python_argv("-c", PRECLAIM_CHILD, mode, *argv),
        cwd=work,
        environment=guarded_environment(tmp_path / "guard"),
    )
    assert completed.returncode == 1, completed.stdout[-1500:]
    assert completed.stderr == b""
    assert tree_listing(work) == before
    text = assert_portable_capture(completed.stdout, completed.stderr)
    if not case.startswith("argument"):
        assert RefusalKind(case).value  # every kind case is named by its kind
        assert "ERROR: " in text


def unraised_kinds(members: list[str], sources: dict[str, str]) -> list[str]:
    """Kinds that no test module outside this check names as `RefusalKind.<NAME>`."""
    return [
        member
        for member in members
        if not any(f"RefusalKind.{member}" in text for text in sources.values())
    ]


def test_the_refusal_catalogue_is_closed_at_nine_kinds() -> None:
    """R14 (`SD4`, `NFR9.3`): nine kinds, each with a builder and a raising test.

    Each is found raised by searching the runner's test sources for its name. The
    two credential kinds carry the model-free command. Control: a planted tenth
    member, with no raising test, is reported by name.
    """
    assert [kind.value for kind in RefusalKind] == [
        "invalid_arguments",
        "model_identifier_not_configured",
        "model_setting_invalid",
        "credentials_not_found",
        "run_directory_exists",
        "scoring_results_exist",
        "scoring_record_exists",
        "seed_binds_no_governed_term",
        "warehouse_file_exists",
    ]
    assert set(MESSAGE_BUILDERS) == set(RefusalKind)
    sources = {
        path.name: path.read_text(encoding="utf-8")
        for path in (REPO_ROOT / "tests" / "runner").glob("test_*.py")
    }
    own = sources.pop("test_preflight.py")
    body = own.split("def test_the_refusal_catalogue_is_closed_at_nine_kinds")[0]
    sources["test_preflight.py (other tests)"] = body
    members = [kind.name for kind in RefusalKind]
    assert unraised_kinds(members, sources) == []
    assert unraised_kinds([*members, "PLANTED_TENTH_KIND"], sources) == [
        "PLANTED_TENTH_KIND"
    ]
    assert model_identifier_not_configured().alternative_command == MODEL_FREE_COMMAND
    assert credentials_not_found("x", None).alternative_command == MODEL_FREE_COMMAND
    refused = StartRefused(model_identifier_not_configured())
    assert refused.refusal.refusal_kind is RefusalKind.MODEL_IDENTIFIER_NOT_CONFIGURED
    assert str(refused) == refused.refusal.cause


# --- loop-back 1 step 51: `unset`, and one reading of an empty variable ---------


def _validated_temperature(value: str | None) -> str:
    return validate(
        RawModelSettings(
            model_identifier="planted.model-v1", region=None, temperature=value
        )
    ).temperature


def test_the_temperature_accepts_unset_and_both_commands_read_an_empty_one_alike(
    small, tmp_path: Path
) -> None:
    """Loop-back 1 step 51 (`TC-5`, `NFR9.4`, `D4`).

    `unset` is the explicit way to say "send no temperature", which a model that
    rejects the parameter needs. It is accepted by `validate` only - the anchored
    pattern is NOT widened, so `fullmatch` stays the whole gate for a decimal.

    The empty-variable case is the pair's control. Both commands refuse it, and
    neither header may claim `0.7`: the scoring command substituted the default
    into its header with `or`, so a reader was shown a temperature nobody set.
    """
    assert _validated_temperature("unset") == "unset"
    assert _validated_temperature(None) == "0.7", "the default is unchanged"
    for value in ("0.7", "0", "1.0"):
        assert _validated_temperature(value) == value

    for value in ("Unset", "UNSET", "none", "", " unset", "unset "):
        with pytest.raises(StartRefused) as raised:
            _validated_temperature(value)
        assert "MEANINGGATE_MODEL_TEMPERATURE" in raised.value.refusal.cause

    assert not setting_is_valid(MODEL_TEMPERATURE_PATTERN, "unset"), (
        "the pattern itself is not widened; `validate` is the only gate"
    )

    for argv, label in (
        (
            ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"],
            "score",
        ),
        ([], "full"),
    ):
        directory = tmp_path / label
        directory.mkdir()
        captured = run_in_process(
            argv,
            stubbed_dependencies(
                small,
                directory,
                environment=configured_environment(MEANINGGATE_MODEL_TEMPERATURE=""),
            ),
        )
        assert captured.status == 1, captured.stdout[-2000:]
        assert "MEANINGGATE_MODEL_TEMPERATURE" in captured.stdout
        header = [
            line for line in captured.stdout.splitlines() if "Temperature:" in line
        ]
        assert len(header) == 1, captured.stdout[:2000]
        assert "0.7" not in header[0], f"{label} showed a temperature nobody set"
