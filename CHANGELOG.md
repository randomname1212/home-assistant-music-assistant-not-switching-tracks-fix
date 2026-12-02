# Changelog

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
