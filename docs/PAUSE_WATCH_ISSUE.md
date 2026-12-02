# Out of scope: pause watch can fail to release the source stream

**Issue ID:** `MA-PAUSE-WATCH-01`  
**Status:** Open; deliberately not fixed by this patch  
**Area:** Music Assistant 2.10.14 `player_queues.pause()` / `_watch_pause`

## Symptom

A paused queue can keep its Spotify source stream open, so the account's only Soloist slot stays
occupied while nothing is playing. In the original session:

```
pause 1  Handling command cmd_pause for Player A
pause 2  Handling command cmd_pause for Player A
EOF      End of media stream reached for spotify--<instance>://track/<track-id>
```

There was no `stop`, no `Cleared … audio buffer(s)` and no idle transition between the pause and
EOF. The stream stayed open for **3 m 46 s** and ended only at natural EOF.

**The behaviour is intermittent.** In a later live run, a pause was followed about 31 s later by
`Audio streamer cancelled after 30.0s` and `Cleared 1 audio buffer(s)` — the watch
did fire. Any fix must explain both outcomes.

## Intended code

`music_assistant/controllers/player_queues/controller.py:736-759`:

```python
async def _watch_pause(player: Player) -> None:
    count = 0
    while count < 5 and player.state.playback_state == PlaybackState.PLAYING:
        count += 1
        await asyncio.sleep(1)
    if player.state.playback_state != PlaybackState.PAUSED:
        return
    count = 0
    while count < 30 and player.state.playback_state == PlaybackState.PAUSED:
        count += 1
        await asyncio.sleep(1)
    if player.state.playback_state == PlaybackState.PAUSED:
        await self.stop(queue_id)
```

The watch is only created when `queue_active` is true and the player lookup succeeds. It returns
early if the player does not report `PAUSED`. An open session keeps buffers producing until
`stop()` → `_handle_stop()` → `_end_session()` → `_cleanup_queue_audio_data()`.

## Hypotheses (not verified)

1. AirPlay reports `IDLE` rather than `PAUSED` after a pause, so the first loop exits and the
   `!= PAUSED` check returns.
2. `queue_active` was false when `pause()` ran (group/child/inactive queue), so no watch was
   created.
3. The queue is a grouped child; the player/state belongs to the group/leader.
4. The watch task was cancelled during group/protocol changes.

## Diagnosis steps

Add debug logs at every early return and at watch creation:

- `queue_id`, `queue.display_name`, `queue.active`, `queue.state`, `session_id`;
- `player.state.playback_state`, `player.state.active_source`, group/sync ids;
- whether the task started, returned early, or reached the stop;
- provider slot holders / buffer count at pause time.

Reproduce with a normal pause, a grouped child, an announcement, and a short pause/resume.

## Fix options

- Make the watch independent of `queue_active` when the queue has a session and a source buffer,
  with announcement guards.
- Treat `IDLE` after a confirmed pause as paused for the release, after a grace period.
- Release the session after a configurable grace period on an explicit pause, preserving
  `resume_pos`.
- Add a provider-level idle-stream watchdog as a backstop.

Do not clear buffers synchronously on every pause; that forces a re-buffer on every short pause
and changes pause semantics for every provider.

## Acceptance tests

1. Pause a Spotify queue >30 s → session ends, slot free, log explains it.
2. Resume → restarts from the paused position with a fresh stream.
3. Pause <5 s then resume → no stop/re-buffer.
4. Pause a grouped child → group playback not interrupted; child session released as intended.
5. Pause during an announcement → announcement not stopped.
6. A paused holder still hands over through the slot patch when a new play starts.
7. Non-Spotify providers keep existing pause behaviour unless the same single-slot problem applies.
