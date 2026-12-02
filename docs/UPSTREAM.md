# Upstream context

This repository is a minimal backport for the 2.10.14 stable source. Upstream Music Assistant has
related work on the `dev`/2.11 branch.

## Related upstream PRs

- **#6607 — Let a paused player give up its stream when another player starts**
  https://github.com/music-assistant/server/pull/6607
  Merged 2026-09-30 (base `dev`). The body describes the exact failure: a paused player keeps a
  single-stream service occupied until the 30 s pause timeout, so starting elsewhere within that
  window fails with the one-stream error.

- **#7382 — Tell which player holds Spotify instead of waiting 15 seconds**
  https://github.com/music-assistant/server/pull/7382
  Merged 2026-11-05 (base `dev`). It refuses immediately when a playing realtime holder owns the
  slot and names the player; a paused holder is still stopped and hands the slot over.

These are **not** part of the 2.10.14 stable release at the time of investigation. The 2.10.14
release notes do not list either PR.

## 2.11 design

The 2.11 branch has a broader mechanism:

- `ProviderStreamHeldError` plus a `stream_slot_holder` / `AudioBuffer` holder relationship;
- `_stream_slot_to_take_over`, `_gives_way`, `refuse_held_stream_slot`;
- stream-slot reservations and buffer-user bookkeeping.

This patch uses the minimal shape that fits 2.10.14: a provider holder set, a queue-level
`prepare_source_slot()`, and a typed fail-fast error. It is not a copy of the 2.11
implementation and should not be applied to 2.11 without adapting it.

## Why not just upgrade?

If a 2.11 stable/beta release includes the upstream fix, upgrading is preferable to maintaining
a private backport. This patch exists because the installed stable add-on was 2.10.14 and the
user needed a tested, minimal change for that version.

## Contribution path

- Open a PR against `music-assistant/server` targeting `dev`.
- Use `bugfix` + `backport-to-stable` labels if the maintainers agree the 2.10 stable line
  should receive it.
- Do not post to GitHub issues/PRs on the user's behalf without explicit consent.
