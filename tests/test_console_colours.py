# Copyright 2026 SCI Semiconductor Ltd.
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

"""Interactive jobs retain terminal colour without colouring saved diagnostics."""

import io
import os
import shlex
import sys
from pathlib import Path

import pytest
from hamcrest import assert_that, equal_to, has_property

from dvsim.job.status import JobStatus
from dvsim.runtime.console import ColourStripper
from dvsim.runtime.local import LocalRuntimeBackend
from tests.test_scheduler import job_spec_factory


@pytest.mark.parametrize("size", [1, 2, 3, 4, 7, 11, 64, 1024])
def test_colour_sequences_can_cross_read_boundaries(size: int) -> None:
    """Read boundaries must not leave fragments of colour escapes in the log."""
    text = "before \x1b[31mred\x1b[0m \x1b[1;34mwarning\x1b[m \x1b[38:2:0:1:2:3mRGB\x1b[0m after\n"
    stripper = ColourStripper()
    plain = "".join(stripper.feed(text[i : i + size]) for i in range(0, len(text), size))
    assert_that(plain + stripper.finish(), equal_to("before red warning RGB after\n"))


def test_other_terminal_controls_and_incomplete_input_are_preserved() -> None:
    """Preserve cursor operations and incomplete input while removing styling."""
    stripper = ColourStripper()
    assert_that(stripper.feed("clear\x1b[2Ktext\x1b["), equal_to("clear\x1b[2Ktext"))
    assert_that(stripper.finish(), equal_to("\x1b["))
    assert_that(stripper.finish(), equal_to(""))
    assert_that(stripper.feed("literal\x1b[\n"), equal_to("literal\x1b[\n"))


def test_interactive_console_keeps_colour_and_log_patterns_see_plain_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise the real PTY tee and fail-pattern check with single-byte reads."""
    console = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    coloured = "\x1b[31m[stage] ERROR: fixture failure\x1b[0m\n"
    code = "import sys; sys.stdout.write(" + repr(coloured) + "); sys.stdout.flush()"
    logfile = tmp_path / "build.log"
    job = job_spec_factory(
        tmp_path,
        cmd=shlex.join([sys.executable, "-c", code]),
        log_path=logfile,
        interactive=True,
        fail_patterns=[r"^\[stage\] ERROR:"],
    )
    backend = LocalRuntimeBackend()
    backend.INTERACTIVE_TEE_READ_SIZE = 1
    with Path(os.devnull).open(encoding="utf-8") as stdin:
        monkeypatch.setattr(sys, "stdin", stdin)
        monkeypatch.setattr(sys, "stdout", console)
        with logfile.open("w", encoding="utf-8", errors="surrogateescape") as output:
            _, completion = backend._launch_interactive_job(job, output, dict(os.environ))  # noqa: SLF001
    assert_that(coloured.encode() in console.buffer.getvalue(), equal_to(True))
    assert_that(logfile.read_text(), equal_to("[stage] ERROR: fixture failure\n"))
    assert_that(completion, has_property("status", equal_to(JobStatus.FAILED)))
