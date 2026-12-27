# Copyright lowRISC contributors (OpenTitan project).
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

"""Configuration commands must not discard their failure diagnostics."""

import shlex
import subprocess
import sys

import pytest


def evaluate(code: str) -> subprocess.CompletedProcess[str]:
    """Evaluate a configuration wildcard through a fresh interpreter."""
    command = shlex.join([sys.executable, "-c", code])
    harness = (
        "from dvsim.utils import subst_wildcards; "
        f"value = subst_wildcards({('{eval_cmd} ' + command)!r}, {{}}); "
        "print(value)"
    )
    return subprocess.run(
        [sys.executable, "-c", harness], text=True, capture_output=True, check=False
    )


def test_configuration_command_failure_prints_both_streams_and_exit_status() -> None:
    """Helpers failing before deployment still explain the original problem."""
    result = evaluate(
        "import sys; print('core search details', flush=True); "
        "print('core_identity.py: missing core', file=sys.stderr); sys.exit(7)"
    )
    assert result.returncode == 7
    assert not result.stdout
    assert "Configuration command failed (exit status 7)" in result.stderr
    assert "core search details" in result.stderr
    assert "core_identity.py: missing core" in result.stderr
    assert sys.executable in result.stderr


def test_configuration_command_without_output_still_explains_failure() -> None:
    """A silent helper must identify its command and non-zero status."""
    result = evaluate("raise SystemExit(3)")
    assert result.returncode == 3
    assert not result.stdout
    assert "Configuration command failed (exit status 3)" in result.stderr
    assert "The command produced no output." in result.stderr


@pytest.mark.parametrize("value", ["", "scisemi_iceni_asic_0"])
def test_successful_configuration_commands_remain_quiet(value: str) -> None:
    """Extra output would corrupt a value queried by Make or another caller."""
    result = evaluate(f"print({value!r}, end='')")
    assert result.returncode == 0
    assert result.stdout == value + "\n"
    assert not result.stderr
