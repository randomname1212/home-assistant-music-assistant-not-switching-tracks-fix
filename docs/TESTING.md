# Testing

## Test matrix

### New tests — `tests/test_stream_slot_handover.py`

1. slot holder is listed only while the semaphore is held
2. a timeout does not list the holder
3. `ProviderStreamHeldError` names the player and carries translation args
4. `get_media_stream` registers the holder during streaming
5. paused holder is stopped and hands over
6. playing realtime holder is refused, not stopped
7. preload holder is cleared, not the queue
8. stop-in-progress waits instead of refusing
9. buffered holder keeps the normal wait
10. permission denied does not stop another user's player
11. provider with spare slots is untouched
12. holder without audio yet is not stopped
13. `prepare_source_slot` skipped for `prepare_next`
14. `prepare_source_slot` runs before the buffer for a real start
15. `ProviderStreamHeldError` is not swallowed by the capacity loop

### Existing tests adapted

The queue controller now calls `prepare_source_slot()`, so the following test mocks provide it:

- `test_stream_capacity.py`
- `test_stream_capacity_provider_match.py`
- `test_audio_buffer.py`
- `test_buffer_session_stamp.py`
- `test_normalization_limiter.py`
- `test_normalization_override.py`

## 2.10.15 compatibility (2026-12-03)

- The five patched Python files (`music_provider.py`, `audio.py`, `audio_buffer.py`,
  `stream_feeder.py`, `base.py`) are **byte-identical** between 2.10.14 and 2.10.15.
- `strings.json` is identical; `translations/en.json` differs only by new 2.10.15 release strings.
- The same patch applies cleanly to a pristine 2.10.15 tree (`git apply --check` exit 0).
- Targeted regression suite on patched 2.10.15: **144 passed**.

Live re-test on 2.10.15 (2026-12-03):

- paused Player A → play Player B: HTTP 200, hand-over log, playback started ~3.6 s after the
  request;
- Player B playing → start Player A: **2.94 s** to the named refusal; Player B kept playing;
- production script: HTTP 200, playback ~3.0 s after the play request.

The patch was applied to the running 2.10.15 container for this re-test. A normal add-on
restart/update recreates the container and reverts it.

## Local results (2.10.14, Python 3.14.10)

Targeted regression suite (new tests + queue/replacement + capacity/provider matching + audio
buffer + session stamp + normalization):

```
144 passed, 1 warning
```

Whole `tests/controllers/player_queues` folder:

```
601 passed
```

Whole `tests/controllers/streams` folder (two provider-dependency modules excluded because
`pychromecast`/`pyatv` were not installed):

```
1101 passed, 16 failed
```

The 16 failures were environment/platform failures unrelated to this patch:

- `smart_fades` numerical parity (6) — numerical stack difference;
- `test_audio_analysis` inference/concurrency (6) — no inference runtime / CPU environment;
- `test_audio_processing` convolution path (1) — Windows path separator (`\` vs `/`);
- `test_output_pacing` (3) — ffmpeg binary/pacing fixture unavailable.

Two modules could not be collected on the Windows test host because `pychromecast` and `pyatv`
were missing; they are provider-specific and unrelated.

Lint/format:

```
ruff check   -> All checks passed
ruff format  -> all changed files formatted
```

The patch was applied to a fresh pristine copy of 2.10.14 and compared byte-for-byte with the
working tree: **0 mismatches across 14 files**. The clean applied tree was then put first on
`PYTHONPATH` and its hand-over + capacity tests ran: **30 passed**.

## Live results (2026-12-02)

Environment: Music Assistant 2.10.14, one Spotify account, Player A via AirPlay and Player B via
AirPlay.

| Scenario | Result |
|---|---|
| Player A playing → pause → play Player B | HTTP 200; log `Stopping paused Player A … to hand its Spotify stream to Player B`; playback started **2.94 s** after the request; no 15 s error |
| Player B playing → start Player A | **2.89 s** to HTTP 500: `Spotify is already playing on Player B. Stop playback there first.`; Player B kept playing |
| Production `music_assistant_on_<player>` script | HTTP 200; Player A played; playback ~2.4 s after the play request; 19.02 s total because the script stops three players and powers/switches the receiver |
| Restore | all six files byte-identical to pristine 2.10.14; patch marker absent; add-on `state: started` |

Full timeline and the deployment pitfall are in [LIVE_TEST.md](LIVE_TEST.md).

## Not tested

- two Spotify provider instances on one account (needs a second provider setup; one account here)
- real grouped/sync pair (a grouped pair has one queue; full cross-queue hand-over needs a third
  active queue)
- forced preload-at-boundary timing

These are limitations, not failures. See [LIMITATIONS.md](LIMITATIONS.md).

## Reproduce the tests

See [TOOLS.md](TOOLS.md) for the full reference environment and commands. The repository includes:

- `scripts/apply_patch.ps1` / `.sh`
- `scripts/run_tests.ps1` / `.sh`
- `tests/requirements-test.txt`
- `tests/stubs/` — **test-only** stubs for `aiolibdatachannel` (no Windows/cp314 wheel) and the
  Unix-only `resource` module. Never ship them in the add-on.
