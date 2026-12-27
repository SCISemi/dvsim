# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

"""Test the DVSim cli."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from hamcrest import assert_that, calling, raises
from pytest_mock import MockerFixture

from dvsim.cli import main
from dvsim.job.status import JobStatus


def test_cli() -> None:
    """Test that the CLI can be called without args.

    This doesn't test anything specific, only that the cli module can be
    imported without errors and main function executes without errors. The
    expectation is that a usage message is presented.
    """
    assert_that(calling(main).with_args(), raises(SystemExit))


@pytest.mark.parametrize(
    ("status", "report_errors", "fails"),
    [
        (JobStatus.PASSED, False, False),
        (JobStatus.FAILED, False, True),
        (JobStatus.KILLED, False, True),
        (JobStatus.PASSED, True, True),
    ],
)
def test_cli_propagates_job_failure_even_without_report_errors(
    tmp_path: Path,
    mocker: MockerFixture,
    status: JobStatus,
    *,
    report_errors: bool,
    fails: bool,
) -> None:
    """A missing report error must not hide a failed or killed scheduler job."""
    config = tmp_path / "config.hjson"
    config.write_text("{}")
    cfg = mocker.Mock()
    cfg.deploy_objects.return_value = [SimpleNamespace(status=status)]
    cfg.has_errors.return_value = report_errors
    mocker.patch("dvsim.cli.run.make_cfg", return_value=cfg)
    mocker.patch("dvsim.cli.run.get_status_printer")
    args = [
        str(config),
        "--proj-root",
        str(tmp_path),
        "--scratch-root",
        str(tmp_path / "scratch"),
        "--branch",
        "test",
        "--local",
        "--max-parallel",
        "1",
    ]
    if fails:
        with pytest.raises(SystemExit) as error:
            main(args)
        assert error.value.code == 1
    else:
        main(args)
