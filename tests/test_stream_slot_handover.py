"""
Unit tests for the cross-queue source-stream-slot hand-over.

These tests deliberately avoid the full server boot (and the platform-specific
diagnostics/WebRTC imports) by exercising the queue mixin and provider slot
registry directly.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from music_assistant_models.enums import MediaType, PlaybackState
from music_assistant_models.errors import InsufficientPermissions

from music_assistant.constants import ATTR_PLAY_ACTION_IN_PROGRESS
from music_assistant.controllers.player_queues.stream_feeder import StreamFeederMixin
from music_assistant.controllers.streams.audio import StreamsAudio
from music_assistant.controllers.streams.audio_buffer import AudioBuffer
from music_assistant.models.music_provider import (
    MusicProvider,
    ProviderStreamHeldError,
    ProviderStreamLimitError,
)


class _FakeProvider(MusicProvider):
    """A provider with a real slot semaphore and a controllable holder list."""

    name = "Spotify"
    instance_id = "spotify--test"
    max_concurrent_streams = 1

    def __init__(self, holders: tuple[object, ...] = ()) -> None:
        self._holders = holders
        self._stream_semaphore = asyncio.BoundedSemaphore(1)
        self._stream_slot_holders: set[object] = set()

    @property
    def stream_slot_holders(self) -> tuple[object, ...]:
        return self._holders

    @stream_slot_holders.setter
    def stream_slot_holders(self, value: tuple[object, ...]) -> None:
        self._holders = value


class _Holder:
    """A hashable stand-in for the AudioBuffer a provider lists as a slot holder."""

    def __init__(
        self,
        queue_id: str,
        queue_item_id: str,
        *,
        realtime: bool,
        ready: bool,
    ) -> None:
        self.queue_id = queue_id
        self.queue_item_id = queue_item_id
        self.ready = asyncio.Event()
        self.cancelled = False
        self.is_realtime = realtime
        self.clear = AsyncMock()
        if ready:
            self.ready.set()


def _holder(
    queue_id: str = "player-a",
    queue_item_id: str = "item-1",
    *,
    realtime: bool = True,
    ready: bool = True,
) -> _Holder:
    return _Holder(queue_id, queue_item_id, realtime=realtime, ready=ready)


def _queue(
    state: PlaybackState,
    *,
    current_item_id: str = "item-1",
    action_in_progress: bool = False,
    display_name: str = "Player A",
) -> SimpleNamespace:
    return SimpleNamespace(
        queue=SimpleNamespace(
            state=state,
            display_name=display_name,
            current_item=SimpleNamespace(queue_item_id=current_item_id),
            extra_attributes=({ATTR_PLAY_ACTION_IN_PROGRESS: True} if action_in_progress else {}),
        ),
        session_id="session-1",
    )


def _player(state: PlaybackState, active_source: str) -> SimpleNamespace:
    return SimpleNamespace(state=SimpleNamespace(playback_state=state, active_source=active_source))


class _Feeder(StreamFeederMixin):
    """A queue-feeder host with just the collaborators prepare_source_slot needs."""

    def __init__(
        self,
        queues: dict[str, SimpleNamespace],
        players: dict[str, SimpleNamespace],
        provider: _FakeProvider,
    ) -> None:
        self._queue_data = queues
        self.mass = MagicMock()
        self.mass.get_provider.return_value = provider
        self.mass.players.get_player.side_effect = lambda queue_id: players.get(queue_id)
        self.mass.players.get_group_and_player_lock = _noop_lock
        self.logger = logging.getLogger("test.stream_slot")
        self.stopped: list[str] = []
        self.denied: set[str] = set()

    def _check_player_permission(self, queue_id: str) -> None:
        if queue_id in self.denied:
            raise InsufficientPermissions("denied")

    async def _handle_stop(self, queue_id: str) -> None:
        self.stopped.append(queue_id)


@asynccontextmanager
async def _noop_lock(_queue_id: str):
    yield


def _feeder(
    holder: _Holder,
    *,
    holder_state: PlaybackState = PlaybackState.PAUSED,
    holder_player_state: PlaybackState = PlaybackState.PAUSED,
    current_item_id: str = "item-1",
    action_in_progress: bool = False,
) -> _Feeder:
    provider = _FakeProvider((holder,))
    queues = {
        "player-a": _queue(
            holder_state,
            current_item_id=current_item_id,
            action_in_progress=action_in_progress,
        ),
        "player-b": _queue(PlaybackState.IDLE, display_name="Player B"),
    }
    players = {
        "player-a": _player(holder_player_state, "player-a"),
        "player-b": _player(PlaybackState.IDLE, "player-b"),
    }
    return _Feeder(queues, players, provider)


def test_acquire_stream_slot_lists_and_releases_the_holder() -> None:
    """A buffer is listed only while its source holds the slot."""

    async def scenario() -> None:
        provider = _FakeProvider()
        holder = _holder()
        async with MusicProvider.acquire_stream_slot(provider, 0.1, holder=holder):
            assert provider._stream_slot_holders == {holder}
        assert provider._stream_slot_holders == set()

    asyncio.run(scenario())


def test_acquire_stream_slot_timeout_does_not_list_the_holder() -> None:
    """A request that never got a slot must not be treated as a holder."""

    async def scenario() -> None:
        provider = _FakeProvider()
        first = _holder(queue_id="player-a")
        second = _holder(queue_id="player-b")
        async with MusicProvider.acquire_stream_slot(provider, 0.1, holder=first):
            with pytest.raises(ProviderStreamLimitError):
                async with MusicProvider.acquire_stream_slot(provider, 0.01, holder=second):
                    pass
            assert provider._stream_slot_holders == {first}
        assert provider._stream_slot_holders == set()

    asyncio.run(scenario())


def test_provider_stream_held_error_names_the_player() -> None:
    """The fail-fast error must name the player the user has to stop."""
    provider = _FakeProvider()
    err = ProviderStreamHeldError(provider, "Player A")
    assert "already playing on Player A" in str(err)
    assert "Stop playback there first" in str(err)
    assert err.provider_instance == "spotify--test"
    assert err.translation_key == "provider_stream_held"
    assert err.translation_args == ["Spotify", "Player A"]


def test_get_media_stream_registers_the_holder_while_streaming() -> None:
    """The provider must see the buffer as the slot holder for the stream's lifetime."""
    mass = MagicMock()
    provider = _FakeProvider()
    mass.get_provider.return_value = provider
    audio = StreamsAudio(mass)

    async def _fake_stream(*_args: object, **_kwargs: object):
        yield b"audio"

    audio._get_media_stream = _fake_stream  # type: ignore[method-assign]
    holder = _holder()
    details = SimpleNamespace(provider="spotify--test")

    async def scenario() -> None:
        seen: list[set[object]] = []
        async for _chunk in audio.get_media_stream(details, MagicMock(), holder=holder):
            seen.append(set(provider._stream_slot_holders))
        assert seen
        assert seen[0] == {holder}
        assert provider._stream_slot_holders == set()

    asyncio.run(scenario())


def test_paused_holder_is_stopped_to_hand_over_the_slot() -> None:
    """Paused playback gives its slot to a new play and resumes later."""
    holder = _holder()
    feeder = _feeder(holder)

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == ["player-a"]
    holder.clear.assert_not_awaited()


def test_playing_realtime_holder_is_refused_without_being_stopped() -> None:
    """Audible playback is never interrupted; the request fails at once."""
    holder = _holder()
    feeder = _feeder(
        holder,
        holder_state=PlaybackState.PLAYING,
        holder_player_state=PlaybackState.PLAYING,
    )

    with pytest.raises(ProviderStreamHeldError, match="already playing on"):
        asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == []
    holder.clear.assert_not_awaited()


def test_preload_holder_is_released_without_stopping_the_queue() -> None:
    """A next-track preload is not audible; drop the buffer, keep the queue playing."""
    holder = _holder(queue_item_id="item-2")
    feeder = _feeder(
        holder,
        holder_state=PlaybackState.PLAYING,
        holder_player_state=PlaybackState.PLAYING,
        current_item_id="item-1",
    )

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    holder.clear.assert_awaited_once()
    assert feeder.stopped == []


def test_stop_in_progress_waits_instead_of_refusing() -> None:
    """A stop that is still running must not make stop-then-play fail fast."""
    holder = _holder()
    feeder = _feeder(
        holder,
        holder_state=PlaybackState.PLAYING,
        holder_player_state=PlaybackState.PLAYING,
        action_in_progress=True,
    )

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == []
    holder.clear.assert_not_awaited()


def test_buffered_holder_keeps_the_normal_wait() -> None:
    """A source that fills ahead frees its slot on its own; do not refuse it."""
    holder = _holder(realtime=False)
    feeder = _feeder(
        holder,
        holder_state=PlaybackState.PLAYING,
        holder_player_state=PlaybackState.PLAYING,
    )

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == []
    holder.clear.assert_not_awaited()


def test_permission_denied_does_not_stop_another_users_player() -> None:
    """A caller who cannot control the holder must not stop it."""
    holder = _holder()
    feeder = _feeder(holder)
    feeder.denied.add("player-a")

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == []


def test_provider_with_spare_slots_is_not_touched() -> None:
    """Only a provider with a single slot uses the hand-over path."""

    class _MultiProvider(_FakeProvider):
        max_concurrent_streams = 3

    holder = _holder()
    provider = _MultiProvider((holder,))
    queues = {"player-a": _queue(PlaybackState.PAUSED), "player-b": _queue(PlaybackState.IDLE)}
    players = {
        "player-a": _player(PlaybackState.PAUSED, "player-a"),
        "player-b": _player(PlaybackState.IDLE, "player-b"),
    }
    feeder = _Feeder(queues, players, provider)

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == []


def test_holder_without_audio_yet_is_not_stopped() -> None:
    """A source that has not produced audio may still fail and give the slot back."""
    holder = _holder(ready=False)
    feeder = _feeder(holder)

    asyncio.run(feeder.prepare_source_slot("spotify--test", "player-b"))

    assert feeder.stopped == []


def test_prepare_source_slot_skipped_for_speculative_preload() -> None:
    """The audio controller must not hand over a slot for prepare_next."""
    mass = MagicMock()
    mass.streams.get_config_value.return_value = -17
    mass.player_queues.queue_data_or_none.return_value = SimpleNamespace(session_id="s1")
    mass.player_queues.prepare_source_slot = AsyncMock()
    audio = StreamsAudio(mass)

    details = SimpleNamespace(
        provider="spotify--test",
        queue_id="player-b",
        queue_session_id=None,
        uri="spotify--test://track/1",
        media_type=MediaType.TRACK,
        is_realtime=True,
        buffer=None,
        stream_error=False,
        seek_position=0,
        fade_in=False,
        prefer_album_loudness=False,
    )
    queue_item = SimpleNamespace(
        queue_id="player-b",
        queue_item_id="item-tv",
        name="Track",
        media_item=None,
        streamdetails=details,
    )
    audio.get_stream_details = AsyncMock(return_value=details)  # type: ignore[method-assign]
    buffer = MagicMock(spec=AudioBuffer)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(AudioBuffer, "get_buffer", AsyncMock(return_value=buffer))
        result = asyncio.run(audio.get_audio_buffer(queue_item, reason="prepare_next"))
        assert result is buffer
        mass.player_queues.prepare_source_slot.assert_not_awaited()


def test_prepare_source_slot_runs_before_the_buffer_for_a_real_start() -> None:
    """A real playback start asks the queue layer for the slot first."""
    mass = MagicMock()
    mass.streams.get_config_value.return_value = -17
    mass.player_queues.queue_data_or_none.return_value = SimpleNamespace(session_id="s1")
    mass.player_queues.prepare_source_slot = AsyncMock()
    audio = StreamsAudio(mass)

    details = SimpleNamespace(
        provider="spotify--test",
        queue_id="player-b",
        queue_session_id=None,
        uri="spotify--test://track/1",
        media_type=MediaType.TRACK,
        is_realtime=True,
        buffer=None,
        stream_error=False,
        seek_position=0,
        fade_in=False,
        prefer_album_loudness=False,
    )
    queue_item = SimpleNamespace(
        queue_id="player-b",
        queue_item_id="item-tv",
        name="Track",
        media_item=None,
        streamdetails=details,
    )
    audio.get_stream_details = AsyncMock(return_value=details)  # type: ignore[method-assign]
    buffer = MagicMock(spec=AudioBuffer)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(AudioBuffer, "get_buffer", AsyncMock(return_value=buffer))
        result = asyncio.run(audio.get_audio_buffer(queue_item, reason="prepare"))
        assert result is buffer
        mass.player_queues.prepare_source_slot.assert_awaited_once_with("spotify--test", "player-b")


def test_provider_stream_held_is_not_swallowed_by_the_capacity_loop() -> None:
    """The fail-fast error must reach the caller, not become a capacity retry."""
    mass = MagicMock()
    mass.streams.get_config_value.return_value = -17
    mass.player_queues.queue_data_or_none.return_value = SimpleNamespace(session_id="s1")
    mass.player_queues.prepare_source_slot = AsyncMock(
        side_effect=ProviderStreamHeldError(_FakeProvider(), "Player A")
    )
    audio = StreamsAudio(mass)

    details = SimpleNamespace(
        provider="spotify--test",
        queue_id="player-b",
        queue_session_id=None,
        uri="spotify--test://track/1",
        media_type=MediaType.TRACK,
        is_realtime=True,
        buffer=None,
        stream_error=False,
        seek_position=0,
        fade_in=False,
        prefer_album_loudness=False,
    )
    queue_item = SimpleNamespace(
        queue_id="player-b",
        queue_item_id="item-tv",
        name="Track",
        media_item=None,
        streamdetails=details,
    )
    audio.get_stream_details = AsyncMock(return_value=details)  # type: ignore[method-assign]
    buffer = MagicMock(spec=AudioBuffer)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(AudioBuffer, "get_buffer", AsyncMock(return_value=buffer))
        with pytest.raises(ProviderStreamHeldError):
            asyncio.run(audio.get_audio_buffer(queue_item, reason="prepare"))
        AudioBuffer.get_buffer.assert_not_awaited()
