"""Minimal test stub for the Unix-only `resource` module on Windows.

Music Assistant's diagnostics controller imports `resource` at module import.
The player-queue/stream tests never call the peak-RSS helper, so this stub only
needs to satisfy the import and return a zero reading.
"""

from __future__ import annotations

RUSAGE_SELF = 0


class _Usage:
    ru_maxrss = 0


def getrusage(_who: int) -> _Usage:
    return _Usage()
