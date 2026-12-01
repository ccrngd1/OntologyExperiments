"""`OutputStream`: the only object in the runner that writes to stdout (`SD3`).

Every section, progress line, error block and trailer goes through here, and nothing
in the runner writes to stderr. Each write is asserted ASCII, and flushed when asked,
so a stage's start line is on screen before its work begins (`NFR15.1`).

A CLOSED STDOUT (`python -m meaninggate | head`) raises `BrokenPipeError`. The stream
then points the underlying file descriptor at `os.devnull`, which is the Python
documentation's recipe: without it, interpreter shutdown flushes the dead pipe again
and writes an "Exception ignored" line to stderr. The error is re-raised, so the entry
point stops the run as `could_not_complete` and exits 1.
"""

from __future__ import annotations

import io
import os
from typing import TextIO

from meaninggate.foundations.output_vocabulary import assert_ascii


class OutputStream:
    """One writer for one text stream."""

    def __init__(self, target: TextIO) -> None:
        self._target = target
        self._closed = False

    @property
    def closed(self) -> bool:
        """True once the reader went away and output is going to `os.devnull`."""
        return self._closed

    def isatty(self) -> bool:
        try:
            return self._target.isatty()
        except (AttributeError, ValueError):
            return False

    def write(self, text: str, *, flush: bool = False) -> None:
        """Write `text` exactly, asserted ASCII; flush when told to."""
        if self._closed:
            return
        assert_ascii(text)
        try:
            self._target.write(text)
            if flush:
                self._target.flush()
        except BrokenPipeError:
            self._divert_to_devnull()
            raise

    def line(self, text: str = "", *, flush: bool = False) -> None:
        self.write(text + "\n", flush=flush)

    def lines(self, lines: tuple[str, ...] | list[str], *, flush: bool = True) -> None:
        for text in lines:
            self.line(text)
        if flush:
            self.flush()

    def flush(self) -> None:
        if self._closed:
            return
        try:
            self._target.flush()
        except BrokenPipeError:
            self._divert_to_devnull()
            raise

    def _divert_to_devnull(self) -> None:
        """Point the stream's descriptor at `os.devnull`, so shutdown writes nothing."""
        self._closed = True
        try:
            descriptor = self._target.fileno()
        except (AttributeError, OSError, io.UnsupportedOperation):
            return  # an in-memory stream has no descriptor and no shutdown flush
        devnull = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(devnull, descriptor)
        finally:
            os.close(devnull)
