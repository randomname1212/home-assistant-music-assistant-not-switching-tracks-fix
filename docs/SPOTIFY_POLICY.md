# Spotify's one-stream rule — explicitly untouched

This patch **does not change, raise, bypass, or work around Spotify's one-concurrent-stream
rule**. It is designed to operate within it.

## What stays the same

- `SpotifyProvider.max_concurrent_streams` remains **1** on the Soloist backend
  (`music_assistant/providers/spotify/provider.py:284-294`).
- `MusicProvider.max_concurrent_streams` and the `asyncio.BoundedSemaphore` semantics are
  unchanged (`music_assistant/models/music_provider.py:202-265`).
- `STREAM_SLOT_PLAYBACK_WAIT_TIMEOUT` remains 15 s. No budget was increased.
- No second `soloist` process or second source stream is started.
- No Spotify audio is downloaded, exported, archived, or retained. The patch does not touch the
  stream read path or the provider's audio handling.

## What the patch does instead

- If a **paused** queue holds the one slot, it stops that queue's session and lets the new play
  reuse the freed slot. The paused queue resumes later with a fresh stream.
- If a **playing** realtime queue holds the slot, the new request is refused immediately with
  the holder's name. The playing queue is not interrupted and no second stream is opened.
- If a **speculative preload** holds the slot, only that preload buffer is released.

In every case the account still has at most one active Spotify stream. The patch changes **which
queue owns that one stream**, not how many streams may exist.

## Why this is the right behaviour

Spotify's requirement is that an account has one concurrent playback stream. A paused queue that
keeps its stream open is still that one stream. The correct fix is to hand the ownership over (or
refuse the request), not to open another stream. This also matches Music Assistant's documented
usage policy for streaming providers: do not bypass a service's stated concurrent-stream limit.

## Verification

The unit tests include:

- `test_acquire_stream_slot_lists_and_releases_the_holder` — one holder at a time;
- `test_acquire_stream_slot_timeout_does_not_list_the_holder` — a timed-out request is not a
  holder;
- `test_paused_holder_is_stopped_to_hand_over_the_slot` — the old holder is stopped before the
  new one starts;
- `test_playing_realtime_holder_is_refused_without_being_stopped` — no second stream is opened;
- `test_provider_with_spare_slots_is_not_touched` — the logic is limited to 1-slot providers.

The patch does not add a configuration option to raise the limit. There is no code path that
sets `max_concurrent_streams` above 1 for Soloist.
