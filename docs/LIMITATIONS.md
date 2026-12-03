# Limitations and out-of-scope cases

## Two Spotify provider instances on one account

The patch tracks slots **per provider instance**. The semaphore in `MusicProvider` is created
per instance, so two provider instances signed into the same Spotify account would each believe
they may run one stream. The account would still only allow one.

This is an architectural limitation of 2.10.14, not something this patch changes. The 2.11 branch
handles account ownership/`_gives_way` in its reworked slot-holder design.

Not tested live: this house has one Spotify account. Adding a second provider instance would
require a second OAuth setup and duplicate library sync, and would test Spotify's account limit
rather than this patch.

## Real grouped/sync pair

The live test used two separate players (Player A and Player B), not a grouped/sync pair. A grouped
pair normally has one queue, so the full cross-queue hand-over needs a third active queue. A
group-only pause/play smoke test would not prove the cross-queue path, so it was not run.

The code uses `get_group_and_player_lock()` and a permission check, and the unit tests cover the
decision logic with fake players. A staged group test is still recommended before relying on it
with grouped AirPlay.

## Forced preload-at-boundary

The `_is_preload_holder()` branch is unit-tested (clear the preload buffer, do not stop the
queue). Forcing the exact live window — a next-track buffer holding the only slot at a track
boundary, then starting another queue — is timing-sensitive and was not run after live testing
stopped.

## Pause-watch issue (`MA-PAUSE-WATCH-01`)

A separate, intermittent bug: a paused queue can keep its Spotify stream open beyond the intended
30 s pause timeout. In one session it ran until natural EOF 3 m 46 s later; in another live run
the 30 s watch did fire. This is **not fixed by this patch**. The slot hand-over rescues a new
play, but if nobody starts anything else the paused stream can remain.

See [PAUSE_WATCH_ISSUE.md](PAUSE_WATCH_ISSUE.md) for evidence, hypotheses, diagnosis steps, fix
options and acceptance tests.

## Translation coverage

`provider_stream_held` is added to English (`translations/en.json`) and the source `strings.json`.
Other locales fall back to English. A production PR should add the key to the translation
pipeline/Lokalise and may add structured `data` for the holder.

## Compatibility

- Target: Music Assistant server **2.10.14 and 2.10.15** (both tested).
- Nearby 2.10.x may apply but is untested.
- 2.11 has a different `stream_slot_holder` design; do not apply without adapting.
- Not a Home Assistant integration or HACS package.

## Test environment

The local tests ran on Windows with two test-only stubs:

- `tests/stubs/aiolibdatachannel` — no Windows/cp314 wheel, and WebRTC is not used by these tests;
- `tests/stubs/resource.py` — the Unix-only `resource` module imported by diagnostics.

They must not be included in a production add-on.
