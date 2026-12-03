# Changelog

## 0.1.1 — 2026-12-03

- Verified against Music Assistant **2.10.15**: the five patched Python files are identical to
  2.10.14; only `translations/en.json` changed (new release strings); the patch applies cleanly.
- Targeted tests on patched 2.10.15: **144 passed**.
- Live re-test on 2.10.15: paused-holder hand-over, playing-holder fail-fast and the production
  script all passed.
- Patch content/hash unchanged.

## 0.1.0 — 2026-12-02

- Added a provider-level source-slot holder registry.
- Added cross-queue hand-over from a paused Spotify/Soloist holder.
- Added immediate `ProviderStreamHeldError` for a playing realtime holder.
- Added preload-buffer release without stopping a playing queue.
- Added `provider_stream_held` translation with the holder's name.
- Added 15 new hand-over tests and adapted existing queue/stream test mocks.
- Local results: 144 targeted tests passed; 601 `player_queues` tests passed.
- Live test on Music Assistant 2.10.14: paused-holder hand-over, playing-holder fail-fast, and
  the production `music_assistant_on_<player>` script passed.
- Live add-on restored to pristine 2.10.14 after testing.
