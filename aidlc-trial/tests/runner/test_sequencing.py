"""Checks R21-R24 and R38: the run's own values, in the run's own order (`SD2`)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from meaninggate.foundations.run_record import RunRecordStore
from meaninggate.runner.refusals import RefusalKind
from tests.runner._support import (
    SEED,
    UNBOUND_SEED,
    StubGovernedHarness,
    StubVerifier,
    build_small_world,
    planted_governed_answer,
    planted_report,
    run_in_process,
    stubbed_dependencies,
)


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    return build_small_world(tmp_path_factory.mktemp("small-world"))


class RecordingGovernedFactory:
    """A governed-harness factory whose harness returns the given answers."""

    def __init__(self, prose: tuple[str, ...]) -> None:
        self.prose = prose
        self.answers: tuple = ()

    def __call__(self, **arguments):
        header = arguments["header"]
        self.answers = tuple(
            planted_governed_answer(n, header, prose=text)
            for n, text in enumerate(self.prose, start=1)
        )
        return StubGovernedHarness(arguments, answers=self.answers)


def test_the_three_governed_answers_reach_the_request_unmodified_and_in_order(
    small, tmp_path: Path
) -> None:
    """R21 (`NFR2.1`, `BR2.10`): each request element IS the stub's object, in order.

    GOVERNED shows answer 1's sentinel and neither of the others. Control: swapping
    the stub's order swaps what GOVERNED shows, so the choice is by position.
    """
    for label, prose in (
        (
            "in-order",
            ("SENTINEL-FIRST [1].", "SENTINEL-SECOND [1].", "SENTINEL-THIRD [1]."),
        ),
        (
            "swapped",
            ("SENTINEL-SECOND [1].", "SENTINEL-FIRST [1].", "SENTINEL-THIRD [1]."),
        ),
    ):
        directory = tmp_path / label
        directory.mkdir()
        factory = RecordingGovernedFactory(prose)
        verifier = StubVerifier(planted_report())
        captured = run_in_process(
            [],
            stubbed_dependencies(
                small, directory, governed_harness=factory, verify_full_run=verifier
            ),
        )
        (request,) = verifier.requests
        assert len(request.governed_answers) == 3
        for given, returned in zip(
            request.governed_answers, factory.answers, strict=True
        ):
            assert given is returned
        governed = captured.stdout.split("--- GOVERNED ")[1].split("--- VERIFICATION")[
            0
        ]
        first, *others = prose
        assert first.split(" ")[0] in governed
        for other in others:
            assert other.split(" ")[0] not in governed


@pytest.mark.parametrize("seed", [SEED, UNBOUND_SEED])
def test_the_verification_request_holds_the_runs_own_values(
    seed: int, small, tmp_path: Path
) -> None:
    """R22 (`NFR3.1`, `BR2.10`): every request field is the run's own object.

    Seed 11 binds nothing in U6's real binding, so its run is bound through a stub
    binding that returns the world's other identifiers: the two seeds' identifiers
    differ, so a literal in the runner would fail one of the two.
    """
    from meaninggate.harnesses.governed import bind_governed_terms

    real = bind_governed_terms(small.world)
    cohorts = [c for c in small.world.notification_cohorts]
    policies = [p for p in small.world.utilization_management_policies]

    class Binding:
        def __init__(self, cohort: str, policy: str) -> None:
            self._cohort, self._policy = cohort, policy
            self.cohorts, self.policies = real.cohorts, real.policies

        def cohort_identifier(self, member):
            return self._cohort

        def policy_identifier(self, member):
            return self._policy

    if seed == SEED:
        binding = real
    else:
        binding = Binding(
            cohorts[-1].notification_cohort_identifier,
            policies[-1].utilization_management_policy_identifier,
        )
    verifier = StubVerifier(planted_report())
    dependencies = stubbed_dependencies(
        small,
        tmp_path,
        bind_governed_terms=lambda world: binding,
        verify_full_run=verifier,
    )
    run_in_process(["--seed", str(seed)], dependencies)
    (request,) = verifier.requests
    identifier = f"run-20260929T120000Z-s{seed}"
    run_directory = tmp_path / "meaninggate-output" / "runs" / identifier
    assert request.manifest_path == run_directory / "ground-truth-manifest.json"
    assert request.run_record_path == run_directory / "run-record.jsonl"
    assert request.generation_request.seed == seed
    assert request.generation_request.claim_count is None
    assert request.gate_fixture_seed == seed
    handles = request.governed_claim_path
    from meaninggate.harnesses.governed import GovernedCohort, GovernedPolicyTopic

    assert handles.governed_cohort_identifier == binding.cohort_identifier(
        GovernedCohort.ADVANCED_IMAGING_NOTIFICATION_COHORT
    )
    assert handles.governed_policy_identifier == binding.policy_identifier(
        GovernedPolicyTopic.ADVANCED_IMAGING_PRIOR_NOTIFICATION
    )
    output = tmp_path / "meaninggate-output"
    assert request.scoring_results_path == output / "refusal-evaluation-results.json"
    assert request.scoring_record_path == output / "refusal-evaluation-run-record.jsonl"


def test_the_completion_is_appended_before_verification_from_return_values(
    small, tmp_path: Path
) -> None:
    """R23 (`NFR4.3`, `BR2.8`): the verifier finds the completion already there.

    The stub verifier reads the record with U2's store when it is called: the
    completion is present, with `iteration_count` 23 from the stub harnesses.
    Control: one extra iteration line planted in the file between the harness return
    and the completion leaves `iteration_count` at 23, so the count did not come
    from the file.
    """
    seen: list = []
    verifier = StubVerifier(
        planted_report(),
        on_call=lambda request: seen.append(
            RunRecordStore(request.run_record_path).read()
        ),
    )
    run_in_process(
        [], stubbed_dependencies(small, tmp_path / "plain", verify_full_run=verifier)
    )
    (record,) = seen
    assert record.completion is not None
    assert record.completion.iteration_count == 23
    assert len(record.iterations) == 23

    planted_dir = tmp_path / "planted"
    base = stubbed_dependencies(
        small,
        planted_dir,
        verify_full_run=StubVerifier(
            planted_report(),
            on_call=lambda r: seen.append(RunRecordStore(r.run_record_path).read()),
        ),
    )
    ungoverned = base.ungoverned_harness

    class PlantingHarness:
        def __init__(self, arguments):
            self._inner = ungoverned(**arguments)
            self._path = arguments["store"].path

        def run(self):
            outcome = self._inner.run()
            extra = dict(json.loads(self._path.read_text().splitlines()[-1]))
            extra["iteration_identifier"] += ":planted"
            extra["provider_request_identifier"] += ":planted"
            with self._path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(extra) + "\n")
            return outcome

        def capability_line(self):
            return self._inner.capability_line()

    (planted_dir).mkdir()
    run_in_process(
        [],
        dataclasses.replace(
            base, ungoverned_harness=lambda **arguments: PlantingHarness(arguments)
        ),
    )
    planted_record = seen[-1]
    assert len(planted_record.iterations) == 24
    assert planted_record.completion.iteration_count == 23


def test_binding_happens_before_any_write(small, tmp_path: Path) -> None:
    """R24 (`SD2`, `NFR9.5`): a seed that binds nothing is refused before any write.

    Full run: exit 1, no run directory and no manifest. Scoring: no record claimed.
    Control: a binding stub that succeeds reaches the claim and writes the manifest.
    """
    from meaninggate.harnesses.governed_terms import GovernedTermUnavailable

    assert (
        RefusalKind.SEED_BINDS_NO_GOVERNED_TERM.value == "seed_binds_no_governed_term"
    )

    def unbound(world):
        class Unbound:
            def cohort_identifier(self, member):
                raise GovernedTermUnavailable(
                    "this generated world holds no advanced imaging policy"
                )

            def policy_identifier(self, member):
                raise GovernedTermUnavailable("none")

        return Unbound()

    full = tmp_path / "full"
    full.mkdir()
    captured = run_in_process(
        [], stubbed_dependencies(small, full, bind_governed_terms=unbound)
    )
    assert captured.status == 1
    assert "binds no governed cohort or policy" in captured.stdout
    assert not (full / "meaninggate-output").exists()
    scoring = tmp_path / "scoring"
    scoring.mkdir()
    refused = run_in_process(
        ["--score-refusal-evaluation", "--seed", "7", "--claim-count", "300"],
        stubbed_dependencies(small, scoring, bind_governed_terms=unbound),
    )
    assert refused.status == 1
    assert not (scoring / "meaninggate-output").exists()
    control = tmp_path / "control"
    control.mkdir()
    run_in_process([], stubbed_dependencies(small, control))
    assert list(
        (control / "meaninggate-output" / "runs").glob("*/ground-truth-manifest.json")
    )


def test_without_model_access_there_is_no_fallback(small, tmp_path: Path) -> None:
    """R38 (`NFR6.4`, `BR2.14`): no model access, no answer, from anywhere.

    A full run with no model access, in a directory holding an earlier run's record,
    exits 1 and prints no UNGOVERNED or GOVERNED content. Control: the same
    directory with stubbed model access completes, and the earlier record is
    untouched.
    """
    from tests.runner._support import unresolvable

    earlier = tmp_path / "meaninggate-output" / "runs" / "run-20260101T000000Z-s7"
    earlier.mkdir(parents=True)
    record = earlier / "run-record.jsonl"
    record.write_text('{"planted": "an earlier run"}\n', encoding="ascii")
    before = record.read_bytes(), record.stat().st_mtime_ns
    refused = run_in_process(
        [], stubbed_dependencies(small, tmp_path, credential_check=unresolvable)
    )
    assert refused.status == 1
    assert "--- UNGOVERNED" not in refused.stdout
    assert "--- GOVERNED" not in refused.stdout
    completed = run_in_process([], stubbed_dependencies(small, tmp_path))
    assert completed.status == 0, completed.stdout[-1500:]
    assert "--- UNGOVERNED" in completed.stdout
    assert (record.read_bytes(), record.stat().st_mtime_ns) == before
