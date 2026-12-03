# Live test — 2026-12-02

The patch was tested live on a Home Assistant OS host through the existing Advanced SSH & Web
Terminal add-on, using Docker access. The container was temporarily patched, tested, and then
restored. No permanent change remains.

## Environment

- Home Assistant 2026.11.3
- Music Assistant add-on/server **2.10.14**
- container `app_<music-assistant-addon>`
- image `ghcr.io/music-assistant/server:2.10.14`
- one Spotify account, Soloist backend
- Player A via AirPlay; Player B via AirPlay (two separate players)

Before patching, the live container's source hashes matched the pristine 2.10.14 tree
byte-for-byte.

## Deployment

1. Backed up the five source files and the original `translations/en.json`.
2. Copied the five patched source files and `translations/en.json` into the container.
3. Removed stale bytecode for the changed modules.
4. Restarted with **`docker restart app_<music-assistant-addon>`**.
5. Verified the patched hashes in the container.

### Important pitfall

The first attempt used `ha addons restart <music-assistant-addon>`. Supervisor recreated the
container from the image, silently reverting all `docker cp` changes. That run therefore tested
the original 2.10.14 code and failed with the expected 15 s error. The second attempt used
`docker restart` (same container), which preserved the copied files. Always verify the hashes
after a restart before trusting a temporary live test.

## Results

| Scenario | Measurement | Result |
|---|---|---|
| Player A playing → pause → play Player B | request; holder stop; buffer cleared; first chunk after 1.58 s; stream start **2.94 s** after the request | HTTP 200; Player B played; log `Stopping paused Player A to hand its Spotify stream to Player B`; no 15 s error |
| Player B playing → start Player A | **2.89 s** to HTTP 500 | `Spotify is already playing on Player B. Stop playback there first.`; Player B kept playing; no 15 s wait |
| Production `music_assistant_on_<player>` script | **19.02 s** total; playback request→start **~2.4 s** | HTTP 200; Player A played; no script change needed |
| Restore | all six files checked | byte-identical to pristine 2.10.14; patch marker absent; add-on `state: started` |

## Translation bug found live

The first fail-fast response displayed:

```
{0} has reached its limit of {1} simultaneous streams. Stop playback on another player and try again.
```

`ProviderStreamHeldError` inherited the generic `provider_stream_limit` translation and had no
`translation_args`. The patch now adds:

- `provider_stream_held` to `translations/en.json` and `strings.json`;
- `translation_args=[provider.name, holder_name]`.

The retest returned the correct named message:
`Spotify is already playing on Player B. Stop playback there first.`

## Observations

- The paused-holder **service call** took 11.54 s even though playback started 2.94 s after the
  request. Home Assistant appears to wait for AirPlay clock/start confirmation. This is not the
  15 s slot failure, but it is a separate UX consideration.
- One attempt to start Player A immediately after a stop returned `There is nothing to play here`
  before any slot logic ran. The fail-fast test was repeated symmetrically with Player B as the
  playing holder, which passed. This is separate queue/resolution flakiness.

## Restore

The five original source files were copied back from the host backup, and the original
`translations/en.json` was copied from the pristine tree. The same container was restarted, all
six hashes matched the pristine 2.10.14 tree, and the temporary host files were removed.
Playback was stopped afterward.

## 2.10.15 re-test (2026-12-03)

The add-on updated to **2.10.15**. The five patched Python files are byte-identical between
2.10.14 and 2.10.15; only `translations/en.json` changed (new release strings). The same patch
applied cleanly. Live results:

| Scenario | Result |
|---|---|
| Player A playing → pause → play Player B | HTTP 200; log `Stopping paused Player A …`; playback started ~3.6 s after the request; no 15 s error |
| Player B playing → start Player A | **2.94 s** to HTTP 500: `Spotify is already playing on Player B. Stop playback there first.`; Player B kept playing |
| Production script | HTTP 200; Player A played; playback ~3.0 s after the play request; 19.90 s total because the script stops three players and powers/switches the receiver |

The patch was left applied to the running 2.10.15 container for evaluation. A normal add-on
restart/update recreates the container and reverts it. The original 2.10.15 files were backed up
locally; playback was stopped after the test.

## Not tested live

- two Spotify provider instances on one account (single account; not a safe/meaningful test)
- real grouped/sync pair (needs a third active queue for the full cross-queue path)
- forced preload-at-boundary timing

These are documented limitations; see [LIMITATIONS.md](LIMITATIONS.md).
