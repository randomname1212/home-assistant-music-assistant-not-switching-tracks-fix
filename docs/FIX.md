# Fix design

The patch is a small, provider-agnostic change in the queue/source-slot layer. It is not a
Spotify provider change and not an HA integration change.

## Behaviour

For a provider with `max_concurrent_streams == 1`, before a **real** playback start asks for an
audio buffer:

| Holder state | Action |
|---|---|
| Paused queue | Acquire the group/player lock, re-check the holder is still paused, `_handle_stop()` it, then let the new play take the freed slot |
| Playing, realtime, current item | Raise `ProviderStreamHeldError` immediately, naming the player; do not interrupt audible playback |
| Playing, preload for a later item | Clear only the preload buffer; keep the queue playing |
| Playing, buffered/non-realtime | Leave the normal wait; the slot frees when the buffer completes |
| Not ready / cancelled / no session | Ignore it |
| Caller lacks player permission | Do not stop it; fall through to the normal capacity path |

Speculative preloads (`reason == "prepare_next"`) do not take a slot away from a paused player.

## Mechanism

1. **Provider holder registry**
   `MusicProvider` keeps the `AudioBuffer`s that currently hold a slot. The slot is registered
   only after the semaphore is acquired and released in the context-manager `finally`, so a
   source that fails before producing audio is never a holder.

2. **Buffer identity**
   `AudioBuffer` records `queue_id` and `queue_item_id`. `AudioBuffer.get_buffer()` passes itself
   into `get_media_stream(..., holder=audio_buffer)`, which passes it into
   `provider.acquire_stream_slot(..., holder=holder)`.

3. **Queue decision**
   `StreamFeederMixin.prepare_source_slot(provider_instance, queue_id)` looks at the provider's
   ready, non-cancelled holders from other queues:
   - paused → stop the holder queue (session ends, buffers clear, slot releases);
   - preload (holder item is not the queue's current item) → `holder.clear()`;
   - audibly playing realtime → raise `ProviderStreamHeldError`;
   - otherwise → return and let the normal budget handle it.

4. **Hook placement**
   `StreamsAudio._get_audio_buffer()` calls `prepare_source_slot()` immediately before the
   `AudioBuffer.get_buffer()` block, and only when `reason != "prepare_next"`. It is outside the
   `try` that catches `ProviderStreamLimitError`, so a `ProviderStreamHeldError` is not swallowed
   and retried as ordinary capacity.

5. **Fail-fast error**
   `ProviderStreamHeldError` subclasses `ProviderStreamLimitError` (so existing callers still
   handle it) and carries the holder's name. It has its own translation key
   `provider_stream_held` and `translation_args=[provider.name, holder_name]`.

## Why this shape

- **No new stream.** A paused holder is stopped before the new play starts; a playing holder is
  never interrupted. The account still uses exactly one stream.
- **Same-queue behaviour unchanged.** `_abort_superseded_source_buffers()` remains in place for
  skips/replacements within the queue.
- **Non-1-slot providers unchanged.** The hand-over only runs when
  `max_concurrent_streams == 1`; providers with spare slots keep their existing wait/reselect
  logic.
- **Preloads are harmless.** `prepare_next` never stops a paused player or takes a slot from
  another queue.
- **Stop-then-play is safe.** A stop that is still running reports `PLAYING` briefly. The
  `_is_audibly_playing()` check requires `PLAYING` + no `ATTR_PLAY_ACTION_IN_PROGRESS` + player
  `PLAYING`, so the new play waits for the in-flight stop instead of refusing it.

## Spotify's one-stream rule

The patch does not touch it. See [SPOTIFY_POLICY.md](SPOTIFY_POLICY.md). In short:

- `max_concurrent_streams` remains 1 for Soloist;
- no second stream is opened;
- no audio is downloaded, exported or retained;
- the patch only chooses which queue owns the one permitted stream, or refuses immediately.

## What is not included

- The separate pause-watch bug (`MA-PAUSE-WATCH-01`).
- Account-level ownership across two provider instances.
- A real grouped/sync integration test and a forced preload-at-boundary live test.
