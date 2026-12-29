# Copyright 2026 SCI Semiconductor Ltd.
# Licensed under the Apache License, Version 2.0, see LICENSE for details.
# SPDX-License-Identifier: Apache-2.0

"""Keep console colour on screen while saving plain job diagnostics."""

import re

_SGR = re.compile(r"\x1b\[[0-9;:]*m")
_PARTIAL_SGR = re.compile(r"\x1b(?:\[[0-9;:]*)?\Z")


class ColourStripper:
    """Remove SGR styling, including sequences split across terminal reads."""

    def __init__(self) -> None:
        """Start without a pending terminal sequence."""
        self.pending = ""

    def feed(self, text: str) -> str:
        """Return plain text, retaining only a possible incomplete sequence."""
        text = self.pending + text
        self.pending = ""
        match = _PARTIAL_SGR.search(text)
        if match is not None:
            self.pending = match.group()
            text = text[: match.start()]
        return _SGR.sub("", text)

    def finish(self) -> str:
        """Preserve any literal incomplete sequence when the stream closes."""
        pending, self.pending = self.pending, ""
        return pending
