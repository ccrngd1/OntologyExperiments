"""The one git helper for this unit's suite (`D3`, `SD1`). Not collected.

Two halves share ONE subprocess call site, `_invoke`:

- `GitReader` reads a repository with plumbing only: `rev-parse`, `rev-list`,
  `ls-tree`, `merge-base`, `ls-files`, and `hash-object` without `-w`. Every command
  runs as `git --no-optional-locks -C <root> ...`, so not even an index refresh is
  written (`NFR9.3`). This is the only half the ancestry check (`V7`) uses.
- `ScratchRepositoryBuilder` builds throwaway repositories for the ancestry check's
  controls (`V8`, `V9`). It refuses, before any process starts, every root that is
  not inside the base directory it was given - in practice pytest's `tmp_path` - and
  every root inside the real repository. Its commits carry a fixed throwaway
  identity, so no developer identity reaches a fixture (`NFR12.1`).

Every child environment is `os.environ` minus `GIT_DIR`, `GIT_WORK_TREE` and
`GIT_INDEX_FILE`, so an inherited redirect cannot point a read at another
repository, plus `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`, so a
developer's hooks, aliases and signing configuration never run.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tarfile
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

PLUMBING_VERBS: frozenset[str] = frozenset(
    {"rev-parse", "rev-list", "ls-tree", "merge-base", "ls-files", "hash-object"}
)
# Verbs that write an index, an object store or a work tree. Scratch repositories
# only. `status` is here because a plain `git status` rewrites `.git/index`; `V9`'s
# liveness control runs it on purpose, in a scratch repository, to prove that its
# measurement of the index would see a write.
SCRATCH_ONLY_VERBS: frozenset[str] = frozenset(
    {"init", "add", "commit", "mv", "clone", "archive", "status"}
)
REDIRECTING_VARIABLES: tuple[str, ...] = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
THROWAWAY_NAME = "Scratch Repository"
THROWAWAY_EMAIL = "scratch-repository@example.invalid"
THROWAWAY_DATE = "2026-01-01T00:00:00+0000"
GIT_TIMEOUT_SECONDS = 60


class GitRefused(RuntimeError):
    """A git command this helper will not run, refused before any process starts."""


class GitCommandFailed(RuntimeError):
    """A scratch-repository command exited non-zero. Its stderr is in the message."""


def git_environment(*, throwaway_identity: bool = False) -> dict[str, str]:
    """The inherited environment, de-redirected and cut off from user git config."""
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in REDIRECTING_VARIABLES
    }
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    if throwaway_identity:
        environment.update(
            {
                "GIT_AUTHOR_NAME": THROWAWAY_NAME,
                "GIT_AUTHOR_EMAIL": THROWAWAY_EMAIL,
                "GIT_AUTHOR_DATE": THROWAWAY_DATE,
                "GIT_COMMITTER_NAME": THROWAWAY_NAME,
                "GIT_COMMITTER_EMAIL": THROWAWAY_EMAIL,
                "GIT_COMMITTER_DATE": THROWAWAY_DATE,
            }
        )
    return environment


def find_git(search_path: str | None = None) -> str | None:
    """`shutil.which("git")`, optionally over an explicit `PATH` string."""
    return shutil.which("git", path=search_path)


def _invoke(
    executable: str,
    root: Path,
    verb: str,
    arguments: tuple[str, ...],
    environment: dict[str, str],
    *,
    optional_locks: bool = False,
) -> subprocess.CompletedProcess[str]:
    """THE one subprocess call site in this module (`V9`).

    `--no-optional-locks` is passed unless `optional_locks` is set, which only
    `ScratchRepositoryBuilder.plain_status` does, in a scratch repository.
    """
    lock_flags = [] if optional_locks else ["--no-optional-locks"]
    return subprocess.run(
        [executable, *lock_flags, "-C", str(root), verb, *arguments],
        capture_output=True,
        text=True,
        env=environment,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )


@dataclass(frozen=True, slots=True)
class GitReader:
    """Read-only plumbing against one repository root."""

    root: Path
    executable: str

    def run(self, verb: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        if verb not in PLUMBING_VERBS:
            raise GitRefused(f"{verb!r} is not a read-only plumbing verb")
        if verb == "hash-object" and any(
            argument == "-w" or argument.startswith("--stdin-paths")
            for argument in arguments
        ):
            raise GitRefused("hash-object runs only without -w")
        return _invoke(self.executable, self.root, verb, arguments, git_environment())

    def output(self, verb: str, *arguments: str) -> str | None:
        """Stripped stdout on success, `None` on a non-zero exit."""
        completed = self.run(verb, *arguments)
        return completed.stdout.strip() if completed.returncode == 0 else None


@dataclass(frozen=True, slots=True)
class ScratchRepositoryBuilder:
    """Builds throwaway repositories strictly inside `base`."""

    base: Path
    executable: str

    def _refuse_unless_scratch(self, root: Path) -> Path:
        resolved = root.resolve()
        base = self.base.resolve()
        if not resolved.is_relative_to(base):
            raise GitRefused(f"{resolved} is outside the scratch base {base}")
        if resolved.is_relative_to(REPO_ROOT) or REPO_ROOT.is_relative_to(resolved):
            raise GitRefused(f"{resolved} overlaps the real repository {REPO_ROOT}")
        return resolved

    def run(
        self, root: Path, verb: str, *arguments: str, optional_locks: bool = False
    ) -> str:
        """Run a write verb in a scratch root; raise with stderr if it fails."""
        if verb not in SCRATCH_ONLY_VERBS | PLUMBING_VERBS:
            raise GitRefused(f"{verb!r} is not a scratch-repository verb")
        resolved = self._refuse_unless_scratch(root)
        completed = _invoke(
            self.executable,
            resolved,
            verb,
            arguments,
            git_environment(throwaway_identity=True),
            optional_locks=optional_locks,
        )
        if completed.returncode != 0:
            raise GitCommandFailed(
                f"git {verb} {' '.join(arguments)} in {resolved}: {completed.stderr}"
            )
        return completed.stdout

    def plain_status(self, root: Path) -> str:
        """A plain `git status`, WITH optional locks: it may rewrite the index.

        `V9`'s liveness control. It proves the index measurement would see a write,
        so the read-only half's unchanged index means something.
        """
        return self.run(root, "status", optional_locks=True)

    def init(self, root: Path) -> Path:
        root.mkdir(parents=True, exist_ok=True)
        self.run(root, "init", "-q", "-b", "main")
        return root

    def commit_all(self, root: Path, message: str) -> None:
        self.run(root, "add", "-A")
        self.run(root, "commit", "-q", "--no-verify", "-m", message)

    def clone_shallow(self, source: Path, destination: Path) -> Path:
        self._refuse_unless_scratch(source)
        self._refuse_unless_scratch(destination)
        self.run(
            destination.parent,
            "clone",
            "-q",
            "--depth",
            "1",
            f"file://{source.resolve()}",
            str(destination),
        )
        return destination

    def archive_extract(self, source: Path, destination: Path) -> Path:
        """`git archive HEAD`, extracted into `destination` with no `.git`."""
        destination = self._refuse_unless_scratch(destination)
        archive = self._refuse_unless_scratch(destination.parent / "extract.tar")
        self.run(source, "archive", "--format=tar", "-o", str(archive), "HEAD")
        destination.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive) as bundle:
            bundle.extractall(destination, filter="data")
        archive.unlink()
        return destination
