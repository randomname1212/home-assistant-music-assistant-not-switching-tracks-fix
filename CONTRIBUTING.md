# Contributing

This repository is a focused backport for Music Assistant server **2.10.14**. Keep changes small
and queue/slot-specific.

## Rules

- Do **not** change Spotify's `max_concurrent_streams` or add a way to open a second stream.
- Do not bypass a provider's concurrent-stream limit. The patch must work within it.
- Do not change the 15 s budget as a "fix"; the point is to avoid needing it.
- Keep the same-queue skip path (`_abort_superseded_source_buffers`) intact.
- Speculative preloads (`prepare_next`) must never stop a paused player.
- No database/schema changes in this patch.

## Tests

- Add or update tests under `tests/`.
- Run `scripts/run_tests.sh` (or `.ps1`) against a clean 2.10.14 checkout.
- Run `ruff check` and `ruff format --check` on changed Python files.
- If you change the patch, regenerate
  `patches/spotify_stream_slot_handover.patch` and update `patches/CHANGED_FILES.txt`.

## Upstream

For a durable fix, open a PR against `music-assistant/server` (`dev`, `bugfix` +
`backport-to-stable`). See `docs/UPSTREAM.md`. Do not post on the user's behalf without explicit
consent.

## Security

Never include Home Assistant tokens, Spotify credentials, SSH keys, passwords, or private logs
in this repository. Test logs must be redacted.
