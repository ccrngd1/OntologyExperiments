"""Committed evidence for unit `synthetic-data` decision D3.

D3 forbids Python's built-in `hash()` on any generation path and requires
`hashlib` instead. That is not a style preference. `hash()` over a `str` is
randomised per process by PYTHONHASHSEED, so a sub-seed derived from it would
produce a DIFFERENT world on every run of the same seed - breaking TC-7 and
NFR1 silently, intermittently, and only across process boundaries. That is the
hardest failure shape to notice, because a determinism check inside one process
passes against it.

This script proves three things by execution:

  1. built-in `hash()` over a str DIFFERS between processes started with
     different PYTHONHASHSEED values  - so it is unusable for sub-seeds;
  2. `hashlib.blake2b` over the same input is IDENTICAL across those processes
     - so it is usable;
  3. `random.Random(seed)` yields the same sequence regardless of
     PYTHONHASHSEED - so the RNG itself is not the risk; the sub-seed
     derivation is.

Run it:  .venv/bin/python <this file>
Exits 0 if every recorded claim still reproduces, non-zero with a named
failure otherwise.

NO CREDENTIALS, NO NETWORK, NO SPEND. It spawns subprocesses of the current
interpreter and nothing else.

NOT collected by pytest: `pyproject.toml` sets `testpaths = ["tests"]` and this
file defines no `test_*` callable. It is a script, run by hand or by a runner,
consistent with the project's three existing evidence scripts.
"""

from __future__ import annotations

import subprocess
import sys

FAILURES: list[str] = []

# Two deliberately different hash seeds. Any two distinct values would do; the
# point is only that they differ.
HASH_SEEDS = ("1", "2")

SUBJECT = "claim-0001"
ROOT_SEED = 42


def check(label: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label}" + (f" -- {detail}" if detail else ""))
        FAILURES.append(label)


def run_under_hash_seed(programme: str, hash_seed: str) -> str:
    completed = subprocess.run(
        [sys.executable, "-c", programme],
        capture_output=True,
        text=True,
        env={"PYTHONHASHSEED": hash_seed, "PATH": "/usr/bin:/bin"},
        check=True,
    )
    return completed.stdout.strip()


def main() -> int:
    print(f"python {sys.version.split()[0]}")
    print(f"PYTHONHASHSEED values compared: {HASH_SEEDS[0]} and {HASH_SEEDS[1]}")

    # --- 1. built-in hash() is NOT stable across processes ------------------
    print("\nD3: built-in hash() over a str differs between processes")
    hash_results = [
        run_under_hash_seed(f"print(hash({SUBJECT!r}))", seed) for seed in HASH_SEEDS
    ]
    check(
        "hash() gives DIFFERENT values under different PYTHONHASHSEED",
        hash_results[0] != hash_results[1],
        f"both runs returned {hash_results[0]} - if this ever passes, the "
        "randomisation was disabled in this environment and the check is "
        "no longer meaningful; D3's prohibition still stands on the documented "
        "behaviour",
    )
    print(f"        ({hash_results[0]} vs {hash_results[1]})")

    # --- 2. hashlib IS stable across processes -----------------------------
    print("\nD3: hashlib.blake2b over the same input is identical across processes")
    digest_programme = (
        "import hashlib;"
        f"print(int.from_bytes(hashlib.blake2b(b'{ROOT_SEED}:{SUBJECT}', "
        "digest_size=8).digest(), 'big'))"
    )
    digest_results = [
        run_under_hash_seed(digest_programme, seed) for seed in HASH_SEEDS
    ]
    check(
        "blake2b gives the SAME value under different PYTHONHASHSEED",
        digest_results[0] == digest_results[1],
        f"got {digest_results[0]} and {digest_results[1]}",
    )
    print(f"        ({digest_results[0]})")

    # --- 3. random.Random itself is not the risk --------------------------
    print("\nD3: random.Random(seed) is stable regardless of PYTHONHASHSEED")
    rng_programme = (
        "import random;"
        f"r=random.Random({ROOT_SEED});"
        "print([r.random() for _ in range(3)])"
    )
    rng_results = [run_under_hash_seed(rng_programme, seed) for seed in HASH_SEEDS]
    check(
        "random.Random(seed) yields an identical sequence across processes",
        rng_results[0] == rng_results[1],
        f"got {rng_results[0]} and {rng_results[1]}",
    )
    print(f"        ({rng_results[0]})")

    # --- 4. the conclusion D3 draws from the three above ------------------
    print("\nD3's conclusion")
    check(
        "the RNG is safe and the SUB-SEED DERIVATION is the risk",
        rng_results[0] == rng_results[1] and hash_results[0] != hash_results[1],
        "one of the two premises no longer holds; re-read D3 before trusting it",
    )

    print()
    if FAILURES:
        print(f"{len(FAILURES)} claim(s) no longer reproduce:")
        for name in FAILURES:
            print(f"  - {name}")
        return 1
    print("All recorded claims reproduce.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
