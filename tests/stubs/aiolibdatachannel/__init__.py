"""Minimal test stub for aiolibdatachannel.

The real package is a native libdatachannel binding that has no Windows wheel for
CPython 3.14, so it cannot be built in this workspace. The player-queue and stream
tests never touch WebRTC; this stub only satisfies the import in
``music_assistant.controllers.webserver.remote_access.gateway``.

Do not ship this stub. It exists only on PYTHONPATH for the local test run.
"""

from __future__ import annotations


class ConnectionClosedError(Exception):
    """Stub for aiolibdatachannel.ConnectionClosedError."""


class RTCError(Exception):
    """Stub for aiolibdatachannel.RTCError."""


class LogLevel:
    """Stub log levels."""

    VERBOSE = 0
    WARNING = 1
    ERROR = 2


class RTCState:
    """Stub peer-connection states."""

    FAILED = "failed"


class StateChangeEvent:
    """Stub state-change event."""

    def __init__(self, state: str | None = None) -> None:
        self.state = state


class IceServer:
    """Stub ICE server description."""

    def __init__(self, **kwargs: object) -> None:
        self.__dict__.update(kwargs)


class RTCConfiguration:
    """Stub peer-connection configuration."""

    def __init__(self, **kwargs: object) -> None:
        self.__dict__.update(kwargs)


class DataChannel:
    """Stub data channel."""


class PeerConnection:
    """Stub peer connection."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        self.__dict__.update(kwargs)


def install_python_logger(*args: object, **kwargs: object) -> None:
    """Stub logger installer."""
