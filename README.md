# Fix for Home Assistant Music Assistant not switching tracks

A community patch for **Music Assistant server 2.10.14 and 2.10.15** that stops a Spotify track change
from waiting 15 seconds and failing when another queue already holds the account's single
Soloist stream. The patch is provider-agnostic but was designed and tested against Spotify.

> **Not an official Music Assistant project.** This repository is a community patch, not
> affiliated with or endorsed by Music Assistant, Spotify, or Home Assistant. Do not report it
> as an official Music Assistant release.

## The problem

Music Assistant's Spotify provider can use the **Soloist** playback backend. Spotify permits one
concurrent stream per account, and Soloist enforces that with one source-stream slot
(`max_concurrent_streams = 1`). On 2.10.14:

- a queue that is paused keeps its source session/buffer open;
- the buffer cleanup for a new track only walks the **same queue**;
- a new play on a different queue therefore waits the full 15 s and fails with:

```
Spotify has reached its limit of 1 concurrent source streams after waiting 15 seconds.
```

A normal successful Spotify track start is about 1.5–1.9 s to first audio and 2.4–2.7 s to the
stream-start log line. The 15 s failure is not a slow source; it is queue/slot contention.

Reproduction (one Spotify account, two Music Assistant players):

1. Play Spotify on player A.
2. Pause player A.
3. Play Spotify on player B.

Expected before this patch: player B waits 15 s, then fails; player A still owns the stream.

The same failure occurs while A is playing (a second player is impossible with one stream), but
before the patch it still waits 15 s before reporting a generic error.

## Root cause in the 2.10.14 code

| Area | File | What happens |
|---|---|---|
| Account limit | `music_assistant/providers/spotify/provider.py:284-294` | Soloist returns `max_concurrent_streams = 1` |
| Slot semaphore | `music_assistant/models/music_provider.py:202-265` | `acquire_stream_slot()` blocks on an `asyncio.BoundedSemaphore` |
| 15 s budget | `music_assistant/controllers/streams/constants.py:171-174` | `STREAM_SLOT_PLAYBACK_WAIT_TIMEOUT = 15.0` |
| Same-queue cleanup only | `music_assistant/controllers/player_queues/queue_loader.py:1148-1224` | `_abort_superseded_source_buffers()` only walks the starting queue |
| Pause keeps session | `music_assistant/controllers/player_queues/controller.py:736-759,1849-1857` | 30 s pause watch; an open session keeps buffers producing |
| Queue selection | `homeassistant/components/music_assistant/media_player.py:616-624` | The HA integration chooses the queue from `player.active_source`; a play can land on a different queue than the one holding the stream |

The full analysis, log excerpts and line-by-line reasoning are in
[docs/PROBLEM.md](docs/PROBLEM.md) and [docs/ROOT_CAUSE.md](docs/ROOT_CAUSE.md).

## What the fix does

For providers with `max_concurrent_streams == 1`, before a real playback start asks for a buffer:

| Holder state | Action |
|---|---|
| Paused queue | Stop that queue's session under the group/player lock, hand the slot over, then start the new play |
| Playing, realtime, current item | Raise `ProviderStreamHeldError` immediately, naming the player; never interrupt audible playback |
| Playing, preload for a later item | Clear only the preload buffer, keep the playing queue |
| Playing, buffered/non-realtime | Leave the normal wait; the slot frees when the buffer completes |
| Not ready / cancelled / no session | Ignore it |
| Caller lacks permission for the holder | Do not stop it; fall through to the normal capacity path |

Speculative preloads (`reason == "prepare_next"`) never take a slot from a paused player.

### Spotify's one-stream rule is untouched

This patch **does not** change Spotify's one-concurrent-stream rule, and does not bypass it:

- `SpotifyProvider.max_concurrent_streams` still returns **1** for the Soloist backend.
- `MusicProvider.max_concurrent_streams` and the semaphore semantics are unchanged.
- It never opens a second stream. It either stops a paused holder before starting the new one, or
  refuses the new request immediately.
- It does not download, export, cache, or retain Spotify audio; it only releases/reuses the one
  stream Music Assistant is already allowed to play.
- It does not alter Spotify's subscription, region or account limits.

This is the intended behaviour under Spotify's concurrent-stream requirement and Music
Assistant's usage policy. See [docs/SPOTIFY_POLICY.md](docs/SPOTIFY_POLICY.md).

## Files changed

14 files: 5 Python source files, 2 translation files, 7 test files. Paths are relative to the
`music-assistant/server` source root.

| File | Change |
|---|---|
| `music_assistant/models/music_provider.py` | `ProviderStreamHeldError`; `stream_slot_holders` registry; `acquire_stream_slot(..., holder=...)` |
| `music_assistant/controllers/streams/audio.py` | `get_media_stream(..., holder=...)`; calls `prepare_source_slot()` before a real start; passes `queue_item_id` |
| `music_assistant/controllers/streams/audio_buffer.py` | Buffer records `queue_id`/`queue_item_id`; registers as the slot holder |
| `music_assistant/controllers/player_queues/stream_feeder.py` | `prepare_source_slot()`, holder iteration, paused/preload/playing decisions |
| `music_assistant/controllers/player_queues/base.py` | Type-checking stubs for the cross-mixin calls |
| `music_assistant/translations/en.json` | `provider_stream_held` runtime translation |
| `music_assistant/strings.json` | Source string for the same key |
| `tests/controllers/player_queues/test_stream_slot_handover.py` | 15 new tests |
| `tests/controllers/streams/test_stream_capacity.py` | Add `prepare_source_slot` mock |
| `tests/controllers/streams/test_stream_capacity_provider_match.py` | Add mock |
| `tests/controllers/streams/test_audio_buffer.py` | Add mock |
| `tests/controllers/streams/test_buffer_session_stamp.py` | Add mock |
| `tests/controllers/streams/test_normalization_limiter.py` | Add mock |
| `tests/controllers/streams/test_normalization_override.py` | Add mock |

The exact diff is [patches/spotify_stream_slot_handover.patch](patches/spotify_stream_slot_handover.patch)
(14 files, 672 insertions, 4 deletions). The machine-readable file list is
[patches/CHANGED_FILES.txt](patches/CHANGED_FILES.txt). Exact locations and the live-test send
paths are in [docs/FILES_AND_LOCATIONS.md](docs/FILES_AND_LOCATIONS.md).

## Where the files are

This repository is the staging location:

```
ma_github_repo/
├── README.md
├── LICENSE, NOTICE
├── CHANGELOG.md
├── PUBLISHING.md
├── docs/
├── patches/
├── tests/
└── scripts/
```

During the live test, five patched source files plus `translations/en.json` were sent to the Home
Assistant host at `/tmp`, then copied with `docker cp` into
`app_<music-assistant-addon>:/app/venv/lib/python3.14/site-packages/music_assistant/...`.
They were **temporarily** used for testing and then replaced with the original files; the
container was restarted and every restored file was verified byte-for-byte. The temporary host
files were removed. No files were uploaded to GitHub or to an official Music Assistant
repository by this session.

## Apply the patch

Prerequisites:

- a clean **Music Assistant server 2.10.14 or 2.10.15** source checkout;
- Git (or `patch`);
- Python 3.14 and the project test dependencies if you want to run the tests.

```bash
git -C /path/to/music-assistant-server apply --check \
  /path/to/spotify_stream_slot_handover.patch

git -C /path/to/music-assistant-server apply \
  /path/to/spotify_stream_slot_handover.patch
```

PowerShell:

```powershell
.\scripts\apply_patch.ps1 -ServerRoot C:\path\to\music-assistant-server
```

Do **not** apply this patch blindly to 2.11: that branch has a larger reworked
`stream_slot_holder`/`ProviderStreamHeldError` design. This patch targets the 2.10 stable line and
was tested on **2.10.14 and 2.10.15**. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for building
a test add-on.

## Test it

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r tests/requirements-test.txt
.venv/bin/python -m pip install --no-deps -e /path/to/music-assistant-server
PYTHONPATH="$PWD/tests/stubs:/path/to/music-assistant-server" \
  .venv/bin/python -m pytest \
    /path/to/music-assistant-server/tests/controllers/player_queues/test_stream_slot_handover.py \
    /path/to/music-assistant-server/tests/controllers/streams/test_stream_capacity.py -q
```

PowerShell:

```powershell
.\scripts\run_tests.ps1 -ServerRoot C:\path\to\music-assistant-server
```

Expected on 2.10.14/2.10.15: the new hand-over tests and the capacity tests pass. The full targeted
regression suite run during development was **144 passed**; the whole `player_queues` folder was
**601 passed**. See [docs/TESTING.md](docs/TESTING.md).

## Live test

The patch was tested live on 2026-12-02 against Music Assistant 2.10.14, one Spotify account,
with Player A and Player B, both via AirPlay:

- Paused Player A → play Player B: hand-over, Player B started; no 15 s failure. Playback began **2.94 s** after
  the request.
- Player B playing → start Player A: **2.89 s** to a named refusal (`Spotify is already playing on
  Player B…`); Player B kept playing.
- Production `music_assistant_on_<player>` script: HTTP 200; playback ~2.4 s after the play request.
  The script total was 19 s because it stops three players and powers/switches the receiver.
- The five source files and the translation were restored; all six hashes matched pristine
  2.10.14.

On **2026-12-03** the add-on updated to **2.10.15**. The five patched Python files are
byte-identical between 2.10.14 and 2.10.15; only `translations/en.json` changed (new release
strings), and the same patch applied cleanly. Retest:

- paused Player A → play Player B: HTTP 200, hand-over log, playback started ~3.6 s after the
  request;
- Player B playing → start Player A: **2.94 s** to the named refusal; Player B kept playing;
- production script: HTTP 200, playback ~3.0 s after the play request;
- 144 targeted tests passed on a patched 2.10.15 tree.

The patch is currently applied to the running 2.10.15 container for evaluation. A normal add-on
restart/update recreates the container and reverts it; use the built add-on route for a permanent
deployment. The original 2.10.15 files are kept locally for rollback.

The full timeline, the `docker restart` vs `ha addons restart` pitfall, and the translation bug
found during the live run are in [docs/LIVE_TEST.md](docs/LIVE_TEST.md).

## Tools used

Reference environment (full paths are in [docs/TOOLS.md](docs/TOOLS.md)):

| Tool | Version / role |
|---|---|
| Python | 3.14.10 via `uv` |
| uv | 0.13.12 |
| pytest / pytest-asyncio | 9.2.0 / 1.5.0 |
| Ruff | 0.15.22 (lint + format) |
| Git | 2.56.1 |
| Home Assistant | 2026.11.3 |
| Music Assistant | 2.10.14 / 2.10.15 add-on/server |
| SSH / Docker | temporary live test on the HA host; 2.10.15 patch currently applied for evaluation |

To apply the fix you need Git/`patch`, Python 3.14, and the Music Assistant build/add-on tooling
if you want to deploy it. The patch has no database or schema changes.

## Compatibility and limitations

- Target: **Music Assistant server 2.10.14 and 2.10.15** (both tested).
- Nearby 2.10.x may apply, but only 2.10.14 and 2.10.15 were tested.
- 2.11 has a different stream-slot design; do not apply this patch there without adapting it.
- Not a Home Assistant custom integration or HACS package; it is a server patch.
- Two Spotify provider instances on one account are **not** handled; the semaphore is
  per instance. This is an architectural limitation and was not testable with one account.
- A real grouped/sync pair and the preload-at-boundary case were not exercised live; reasons and
  partial coverage are in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).
- A separate, intermittent pause-watch issue (`MA-PAUSE-WATCH-01`) is out of scope; see
  [docs/PAUSE_WATCH_ISSUE.md](docs/PAUSE_WATCH_ISSUE.md).

## Upstream context

Related upstream work (not part of this patch):

- [PR #6607 — Let a paused player give up its stream when another player starts](https://github.com/music-assistant/server/pull/6607)
- [PR #7382 — Tell which player holds Spotify instead of waiting 15 seconds](https://github.com/music-assistant/server/pull/7382)

The 2.11 branch contains a broader `stream_slot_holder`/`ProviderStreamHeldError` mechanism.
See [docs/UPSTREAM.md](docs/UPSTREAM.md).

## License

The upstream Music Assistant server is Apache-2.0. This repository keeps the upstream
[LICENSE](LICENSE) and [NOTICE](NOTICE). The patch and original documentation/tests here are
provided under the same Apache-2.0 terms. Music Assistant, Spotify and Home Assistant are
trademarks of their respective owners.

## Publishing

This repository has not been pushed to GitHub yet. See [PUBLISHING.md](PUBLISHING.md) for the
exact `git init`, `gh repo create`, and `git push` commands. Remove/change the placeholder
repository name first.
