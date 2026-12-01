"""The `--shuffle-seed` hook (`D1`, `BR9.5`). It does NOTHING without the option.

With `--shuffle-seed S`, collection order is shuffled with an OWNED `random.Random(S)`:
module order first, then the items within each module, so a module's own fixtures
stay together. The seed is written into the report header, so a failing order can be
reproduced exactly. The global `random` module is never called and never reseeded:
a shuffler that reseeded before each test would mask the very order dependence the
order-independence command (`tests/order_independence.py`) exists to find.

Without the option the default selection, and check 61's child, are unaffected.
"""

from __future__ import annotations

import random

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--shuffle-seed",
        action="store",
        type=int,
        default=None,
        help="shuffle module order, then items within each module, with this seed",
    )


def pytest_report_header(config: pytest.Config) -> str | None:
    seed = config.getoption("--shuffle-seed")
    return None if seed is None else f"shuffle seed: {seed}"


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    seed = config.getoption("--shuffle-seed")
    if seed is None:
        return
    generator = random.Random(seed)
    modules: dict[str, list[pytest.Item]] = {}
    for item in items:
        modules.setdefault(item.nodeid.split("::", 1)[0], []).append(item)
    order = list(modules)
    generator.shuffle(order)
    shuffled: list[pytest.Item] = []
    for module in order:
        members = modules[module]
        generator.shuffle(members)
        shuffled.extend(members)
    items[:] = shuffled
