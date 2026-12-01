"""Checks R67-R69: persisted-file integrity on stubbed runs (`SD10`).

The float scan parses every file with a hook that raises, rather than matching a
pattern: a pattern would flag version strings such as "4.2" and miss nothing useful
(`D6`). The default-world half of R67 and R68 is `test_default_world.py`'s.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.runner._guard import guarded_environment, python_argv, run_child
from tests.runner._support import (
    build_small_world,
    files_under,
    run_in_process,
    sentinel_credentials,
    stubbed_dependencies,
)


class PersistedFloat(ValueError):
    """A JSON number with a fraction or an exponent, in a persisted file."""


def refuse_float(text: str) -> float:
    raise PersistedFloat(text)


def json_float_files(root: Path) -> list[str]:
    """Every `.jsonl` line and `.json` file under `root` holding a JSON float."""
    found = []
    for path in files_under(root):
        if path.suffix not in {".json", ".jsonl"}:
            continue
        text = path.read_text(encoding="utf-8")
        pieces = text.splitlines() if path.suffix == ".jsonl" else [text]
        for piece in pieces:
            if not piece.strip():
                continue
            try:
                json.loads(piece, parse_float=refuse_float)
            except PersistedFloat as error:
                found.append(f"{path.name}: {error}")
    return found


def files_not_named(root: Path, stdout: str) -> list[str]:
    """Every file under `root` whose path, from the invocation directory, is unnamed."""
    base = root.parent
    return [
        path.relative_to(base).as_posix()
        for path in files_under(root)
        if path.relative_to(base).as_posix() not in stdout
    ]


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


def test_no_persisted_json_float(small, tmp_path: Path) -> None:
    """R67 (`NFR1.3`, `D6`): every persisted file after a stubbed full run parses.

    `ModelAccessSettings` refuses a temperature that is not a string. Controls: a
    planted file holding `0.7` is rejected; `"0.7"` and `"4.2"`, strings, pass.
    """
    from meaninggate.runner.model_settings import ModelAccessSettings

    captured = run_in_process([], stubbed_dependencies(small, tmp_path))
    assert captured.status == 0
    root = tmp_path / "meaninggate-output"
    assert len(files_under(root)) == 2
    assert json_float_files(root) == []
    with pytest.raises(TypeError):
        ModelAccessSettings("m", "us-east-1", 0.7)  # type: ignore[arg-type]
    planted = tmp_path / "planted" / "meaninggate-output"
    planted.mkdir(parents=True)
    (planted / "floating.json").write_text('{"temperature": 0.7}', encoding="ascii")
    (planted / "strings.jsonl").write_text(
        '{"t": "0.7"}\n{"v": "4.2"}\n', encoding="ascii"
    )
    assert json_float_files(planted) == ["floating.json: 0.7"]


def test_every_written_file_is_named_on_stdout(small, tmp_path: Path) -> None:
    """R68 (`NFR4.2`, `BR12.3`): the run record and the manifest, each named.

    Control: a planted extra file in the run directory is reported as unnamed.
    """
    captured = run_in_process([], stubbed_dependencies(small, tmp_path))
    root = tmp_path / "meaninggate-output"
    assert files_not_named(root, captured.stdout) == []
    run_directory = next((root / "runs").iterdir())
    (run_directory / "planted-extra.json").write_text("{}", encoding="ascii")
    assert files_not_named(root, captured.stdout) == [
        f"meaninggate-output/runs/{run_directory.name}/planted-extra.json"
    ]


def sentinel_hits(texts: dict[str, str], sentinels: dict[str, str]) -> list[str]:
    return [
        f"{name} in {where}"
        for where, text in texts.items()
        for name, value in sentinels.items()
        if value in text
    ]


def test_no_credential_or_environment_value_leaks(small, tmp_path: Path) -> None:
    """R69 (`NFR12.2`): sentinel credentials reach no stream and no file.

    A stubbed full run, and a refusal in a guarded child, each with sentinel
    `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN` in the
    environment. Control: a scratch file with one sentinel planted is found by the
    same scanner.
    """
    from tests.runner._support import configured_environment

    sentinels = sentinel_credentials()
    environment = configured_environment(**sentinels)
    (tmp_path / "full").mkdir()
    captured = run_in_process(
        [], stubbed_dependencies(small, tmp_path / "full", environment=environment)
    )
    texts = {"stdout": captured.stdout, "stderr": captured.stderr}
    for path in files_under(tmp_path / "full" / "meaninggate-output"):
        texts[path.name] = path.read_text(encoding="utf-8")
    assert sentinel_hits(texts, sentinels) == []

    (tmp_path / "refusal").mkdir()
    refused = run_child(
        python_argv("-m", "meaninggate"),
        cwd=tmp_path / "refusal",
        environment=guarded_environment(
            tmp_path / "guard",
            MEANINGGATE_MODEL_IDENTIFIER="planted.model-v1",
            MEANINGGATE_MODEL_REGION="us east 1",  # refused before any credential
            **sentinels,
        ),
    )
    assert refused.returncode == 1
    assert b"MEANINGGATE_MODEL_REGION" in refused.stdout
    assert (
        sentinel_hits(
            {
                "stdout": refused.stdout.decode("ascii"),
                "stderr": refused.stderr.decode(),
            },
            sentinels,
        )
        == []
    )
    planted = {"scratch": f"key={sentinels['AWS_SECRET_ACCESS_KEY']}"}
    assert sentinel_hits(planted, sentinels) == ["AWS_SECRET_ACCESS_KEY in scratch"]


# --- loop-back 1 step 52: `unset` reaches every record line ---------------------


def _record_path(root: Path) -> Path:
    return next((root / "runs").iterdir()) / "run-record.jsonl"


def test_an_unset_temperature_is_what_every_record_line_carries(
    small, tmp_path: Path
) -> None:
    """Loop-back 1 step 52 (`TC-5`, `BR2.7`). No source change beyond step 51.

    `unset` is carried as the string it is, from the one configuration into the
    run line and every iteration line, governed and ungoverned alike. The record
    never substitutes a guessed provider default: the provider's own default is
    not observable, so recording a number there would be inventing one.

    `TC-5` therefore still holds STRUCTURALLY, and U8's `record_integrity_findings`
    is what reads it. Control: the same record with the ungoverned iterations
    changed to `0.7` is reported as differing from the header.
    """
    from meaninggate.foundations.run_record import RunRecordStore
    from meaninggate.verification.record_integrity import record_integrity_findings
    from tests.runner._support import configured_environment

    captured = run_in_process(
        [],
        stubbed_dependencies(
            small,
            tmp_path,
            environment=configured_environment(MEANINGGATE_MODEL_TEMPERATURE="unset"),
        ),
    )
    assert captured.status == 0, captured.stdout[-2000:]
    path = _record_path(tmp_path / "meaninggate-output")
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    carrying = [line for line in lines if "temperature" in line]
    assert [line["record_kind"] for line in carrying][0] == "run"
    assert len(carrying) > 1, "the run line and its iterations"
    assert {line["temperature"] for line in carrying} == {"unset"}
    kinds = {
        line["harness_kind"] for line in carrying if line["record_kind"] == "iteration"
    }
    assert kinds == {"governed", "ungoverned"}, "both harnesses, one temperature"

    read = RunRecordStore(path).read()
    assert read.header.temperature == "unset"
    assert record_integrity_findings(read) == ()

    planted_directory = tmp_path / "planted"
    planted_directory.mkdir()
    planted = planted_directory / "run-record.jsonl"
    rewritten = []
    for line in lines:
        if line.get("harness_kind") == "ungoverned":
            line = {**line, "temperature": "0.7"}
        rewritten.append(json.dumps(line))
    planted.write_text("\n".join(rewritten) + "\n", encoding="utf-8")
    findings = record_integrity_findings(RunRecordStore(planted).read())
    assert any("temperature" in finding for finding in findings), findings
