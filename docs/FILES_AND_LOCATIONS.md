# Files, locations and what was changed

## Patch target

- Music Assistant server **2.10.14 and 2.10.15** (both tested; the five patched Python files are identical in both)
- Patch paths are relative to the `music-assistant/server` source root.
- The patch is source-only: no database schema, migration, asset, or configuration change.

## Modified source files (7)

| Path | Why |
|---|---|
| `music_assistant/models/music_provider.py` | Slot-holder registry, `ProviderStreamHeldError`, `acquire_stream_slot(..., holder=...)` |
| `music_assistant/controllers/streams/audio.py` | `get_media_stream(..., holder=...)`; call `prepare_source_slot()` before a real start |
| `music_assistant/controllers/streams/audio_buffer.py` | Record `queue_id`/`queue_item_id`; pass the buffer as the holder |
| `music_assistant/controllers/player_queues/stream_feeder.py` | Paused/preload/playing holder decisions |
| `music_assistant/controllers/player_queues/base.py` | Type-checking stubs for the calls into the controller |
| `music_assistant/translations/en.json` | Runtime `provider_stream_held` string |
| `music_assistant/strings.json` | Source string for the same key |

## Modified test files (7)

| Path | Why |
|---|---|
| `tests/controllers/player_queues/test_stream_slot_handover.py` | New: 15 hand-over tests |
| `tests/controllers/streams/test_stream_capacity.py` | Add `prepare_source_slot` mock |
| `tests/controllers/streams/test_stream_capacity_provider_match.py` | Add mock |
| `tests/controllers/streams/test_audio_buffer.py` | Add mock |
| `tests/controllers/streams/test_buffer_session_stamp.py` | Add mock |
| `tests/controllers/streams/test_normalization_limiter.py` | Add mock |
| `tests/controllers/streams/test_normalization_override.py` | Add mock |

## Where the patch and tests live in this repository

```
patches/spotify_stream_slot_handover.patch   # the exact unified diff
patches/CHANGED_FILES.txt                    # machine-readable list
tests/test_stream_slot_handover.py           # copy of the new test file
tests/stubs/                                 # Windows-only test stubs
tests/requirements-test.txt                  # test environment requirements
scripts/apply_patch.ps1 / .sh                # apply + check
scripts/run_tests.ps1 / .sh                  # run the relevant tests
```

## Reference working locations (original session)

These are the paths on the machine that produced the patch. They are documented for
reproducibility, not as requirements for users.

| Item | Location |
|---|---|
| Workspace | `%USERPROFILE%\Documents\deepseek-harness\default-workspace` |
| Pristine 2.10.14 reference source | `...\ma_investigate\server_tmp\server` |
| Patched working tree | `...\ma_fix\server` |
| Test virtualenv | `...\ma_fix\.venv\Scripts\python.exe` |
| Patch | `...\ma_fix\spotify_stream_slot_handover.patch` |
| Staging repository | `...\ma_github_repo` (this repository) |
| Applied-patch verification copy | `...\ma_fix\apply_check` |

## Where the files were sent during the live test

No files were uploaded to GitHub or to an official Music Assistant repository.

For the temporary live test:

1. The five patched source files and `translations/en.json` were copied to the HA host under
   `/tmp` with `scp`.
2. They were copied into the running container:
   `app_<music-assistant-addon>:/app/venv/lib/python3.14/site-packages/music_assistant/...`
   with `docker cp`.
3. The container was restarted with `docker restart` (not `ha addons restart`, which recreates
   the container and reverts the copy).
4. The five original source files and the original `translations/en.json` were restored from a
   backup / pristine copy.
5. The container was restarted again; all six files were verified byte-for-byte against the
   pristine 2.10.14 tree.
6. The temporary `/tmp` files were removed.

The live add-on is therefore back to pristine 2.10.14; the patch exists only in this staging
repository and the local working tree.

## Full patch contents

`patches/spotify_stream_slot_handover.patch`:

- 14 files changed
- 672 insertions, 4 deletions
- SHA256 `10FDA93798FA244A428271669FF1E24E75B4156B6E21B277C0A37CADCCA0ADA4`
