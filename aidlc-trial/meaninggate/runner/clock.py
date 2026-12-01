"""The one UTC wall clock (`BR2.5`).

The runner supplies it to both harnesses and to U7, which each call it once per
iteration, and it calls it itself only for the invocation identifier, the header's
`started_at` and the completion's `completed_at`. A clock is a callable returning ISO
8601 to the second with a `Z` suffix; tests inject a fixed one, so an invocation
identifier - and so a claimed path - is known in advance.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable

Clock = Callable[[], str]
ISO_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def utc_now() -> str:
    """Now, in UTC, to the second: `2026-09-29T12:00:00Z`."""
    return datetime.datetime.now(datetime.UTC).strftime(ISO_FORMAT)


def basic_form(timestamp: str) -> str:
    """The ISO 8601 basic form of one of this clock's readings: `20260929T120000Z`.

    Refuses anything that is not the extended form this clock produces, so a stub
    clock that returns another shape fails loudly rather than naming a strange file.
    """
    parsed = datetime.datetime.strptime(timestamp, ISO_FORMAT)
    return parsed.strftime("%Y%m%dT%H%M%SZ")
