"""The order-independence command (`D2`, `BR9.5`, `NFR13.3`). Never collected.

Runs the default selection once under each recorded shuffle seed, printing each seed
before its run, and exits non-zero naming every seed under which the suite failed.
Each green run is reproducible from its printed seed:

    .venv/bin/python -B tests/order_independence.py

It costs about two full default passes, roughly 20 minutes on the measuring machine.
Standard library only; it inherits the caller's environment.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

#: The two recorded seeds, chosen at code generation. Literals, never drawn.
SHUFFLE_SEEDS: tuple[int, ...] = (1729, 90210)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="the tree to run the default selection in (default: this repository)",
    )
    arguments = parser.parse_args(argv)
    failed: list[int] = []
    for seed in SHUFFLE_SEEDS:
        print(f"shuffle seed: {seed}", flush=True)
        completed = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-q",
                "--shuffle-seed",
                str(seed),
            ],
            cwd=arguments.root,
            check=False,
        )
        if completed.returncode != 0:
            failed.append(seed)
    for seed in failed:
        print(f"FAILED under shuffle seed: {seed}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
