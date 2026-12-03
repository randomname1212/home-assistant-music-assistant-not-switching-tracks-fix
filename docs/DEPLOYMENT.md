# Deploying the fix

The fix is a **Music Assistant server** change. It is not a Home Assistant custom integration,
HACS package, or standalone add-on. It must be built into the server image/add-on, or upstreamed
into a Music Assistant server release.

## 1. Apply to source

```bash
git -C /path/to/music-assistant-server apply --check /path/to/spotify_stream_slot_handover.patch
git -C /path/to/music-assistant-server apply /path/to/spotify_stream_slot_handover.patch
```

Target: **2.10.14 and 2.10.15**. Do not apply blindly to 2.11; that branch has a different
`stream_slot_holder` design. No database migration is required.

## 2. Build a test add-on (recommended for a permanent deployment)

1. Fork `music-assistant/server` and apply the patch.
2. Build/publish the server image (for example to GHCR) using the project's Dockerfile.
3. Fork `music-assistant/home-assistant-addon`.
4. In the add-on folder (`music_assistant/config.yaml`), point `image:` at your image and bump
   `version:`.
5. Add your fork's repository URL in Home Assistant → Add-ons → Add-on store → Repositories.
6. Install/start the add-on.

This is effectively maintaining a distribution. For a long-term fix, submit the patch upstream
instead (see [UPSTREAM.md](UPSTREAM.md)).

## 3. Upstream route (best long-term)

- Open a PR against `music-assistant/server` targeting `dev`.
- Use the `bugfix` and `backport-to-stable` labels.
- Let the maintainers decide whether the minimal 2.10 shape or the 2.11 design is the right
  backport.
- Once released, the official add-on repository (`music-assistant/home-assistant-addon`) bumps
  `music_assistant/config.yaml` (`version:` and `image:`) and users update normally.

The add-on version and the server version are coupled: a server release alone does not update
the add-on until its `config.yaml` is bumped.

## 4. Temporary live test on an existing add-on

This was used only for testing. It is **not** a supported deployment.

1. Back up the five original source files (plus `translations/en.json`) from the container.
2. `docker cp` the patched files into
   `app_<music-assistant-addon>:/app/venv/lib/python3.14/site-packages/music_assistant/...`.
3. Remove stale `.pyc` for the changed modules.
4. Restart with **`docker restart app_<music-assistant-addon>`**.
   **Do not use `ha addons restart`**: Supervisor recreates the container from the image and
   reverts the `docker cp` changes.
5. Verify the container hashes after the restart.
6. After testing, restore the backups and the original `translations/en.json`, then
   `docker restart` again and verify the hashes.

The full live-test timeline and the exact failure of the first `ha addons restart` attempt are
in [LIVE_TEST.md](LIVE_TEST.md).

## 5. Rollback

- Source: `git apply -R patches/spotify_stream_slot_handover.patch`.
- Add-on: reinstall the official 2.10.14/2.10.15 add-on, or restore the five original files and
  `translations/en.json` and restart.
- No database/schema state is changed by the patch, so there is no data rollback.

## 6. Compatibility

- Tested: Music Assistant server **2.10.14 and 2.10.15**.
- The patch may apply to nearby 2.10.x, but that is untested.
- 2.11 has a larger reworked slot-holder design; adapt rather than apply.
- Python 3.14 is the project's pinned runtime.
