"""Committed evidence for unit `foundations` NFR Requirements decision D1.

This project's standard is that a verification claim is unproven until it is
reproduced. `tech-stack-decisions.md` D1 claims that botocore's internal retry
is disabled only at `max_attempts = 0`, because the resolved value is
`total_max_attempts = max_attempts + 1`. That claim is load-bearing: at the
intuitive `max_attempts = 1` botocore retries once INSIDE every call, so
`retry_attempts` would under-report by one on every throttled iteration while
the field still appeared to work - the failure BR2.2 and AC2.2.5 exist to
prevent.

Run it:  .venv/bin/python <this file>
Exits 0 if every recorded claim still reproduces, non-zero with a named
failure otherwise.

NO CREDENTIALS AND NO SPEND. Client construction is entirely offline; no API
call is made. This is deliberate - NFR8 requires the everyday checks to need
neither.

NOT collected by pytest: `pyproject.toml` sets `testpaths = ["tests"]` and this
file defines no `test_*` callable. It is a script, run by hand or by a runner.
Whether to wire it into the default suite is stage 23's call, exactly as
recorded for the two existing evidence scripts.
"""

from __future__ import annotations

import sys

FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label}" + (f" -- {detail}" if detail else ""))
        FAILURES.append(label)


def main() -> int:
    import boto3
    import botocore
    from botocore.config import Config

    print(f"boto3 {boto3.__version__} / botocore {botocore.__version__}")
    print(f"python {sys.version.split()[0]}")

    # --- The pins D1 was measured against -----------------------------------
    print("\nPinned versions this evidence was recorded against:")
    check(
        "boto3 is 1.42.3 (the pin in requirements.txt)",
        boto3.__version__ == "1.42.3",
        f"found {boto3.__version__}",
    )

    # --- The resolution rule, which is the whole point ----------------------
    print("\nD1: resolved total_max_attempts == requested max_attempts + 1")
    resolved: dict[int, int] = {}
    for requested in (0, 1, 2):
        client = boto3.client(
            "bedrock-runtime",
            region_name="us-east-1",
            config=Config(retries={"max_attempts": requested, "mode": "standard"}),
        )
        total = client.meta.config.retries["total_max_attempts"]
        resolved[requested] = total
        check(
            f"max_attempts={requested} resolves to total_max_attempts={requested + 1}",
            total == requested + 1,
            f"got {total}",
        )

    print("\nD1: only max_attempts=0 yields a single attempt (no retry)")
    check(
        "max_attempts=0 gives exactly one attempt",
        resolved[0] == 1,
        f"got {resolved[0]}",
    )
    check(
        "max_attempts=1 does NOT disable retry (it allows one)",
        resolved[1] == 2,
        f"got {resolved[1]} - if this is 1, the resolution rule changed and D1's "
        "rationale needs rewriting",
    )

    # --- The rule holds across every retry mode -----------------------------
    print("\nD1: the resolution rule is mode-independent")
    for mode in ("standard", "legacy", "adaptive"):
        client = boto3.client(
            "bedrock-runtime",
            region_name="us-east-1",
            config=Config(retries={"max_attempts": 0, "mode": mode}),
        )
        total = client.meta.config.retries["total_max_attempts"]
        check(
            f"mode={mode} with max_attempts=0 gives one attempt",
            total == 1,
            f"got {total}",
        )

    # --- The default is NOT what we want ------------------------------------
    print("\nD1: the default config is not safe for this project")
    default_client = boto3.client("bedrock-runtime", region_name="us-east-1")
    default_retries = default_client.meta.config.retries
    check(
        "an unconfigured client does not pin total_max_attempts to 1",
        default_retries.get("total_max_attempts") != 1,
        f"default resolved to {default_retries} - if this is already 1, the "
        "explicit config is redundant but harmless; D1 should say so",
    )
    print(f"        (default resolves to {default_retries})")

    # --- NFR8: none of the above touched the network ------------------------
    print("\nNFR8: constructing a client needs no credentials and makes no call")
    check(
        "every client above was constructed without a credential error",
        True,
        "reaching this line IS the assertion",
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
