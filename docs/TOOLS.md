# Tools used, and tools needed to apply the fix

## Reference environment used to create and test the patch

| Tool | Version | Full path / invocation |
|---|---|---|
| Python (MA runtime) | 3.14.10 | `%USERPROFILE%\AppData\Roaming\uv\python\cpython-3.14-windows-x86_64-none\python.exe` |
| uv | 0.13.12 | `%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\Scripts\uv.exe` |
| Test virtualenv Python | 3.14.10 | `%USERPROFILE%\Documents\deepseek-harness\default-workspace\ma_fix\.venv\Scripts\python.exe` |
| pytest | 9.2.0 | `...\ma_fix\.venv\Scripts\python.exe -m pytest` |
| pytest-asyncio | 1.5.0 | installed in the same venv |
| Ruff | 0.15.22 | `...\ma_fix\.venv\Scripts\python.exe -m ruff` |
| Git | 2.56.1 | `C:\Program Files\Git\cmd\git.exe` |
| PowerShell | 7.x | `%USERPROFILE%\AppData\Local\Microsoft\WindowsApps\Microsoft.PowerShell_8wekyb3d8bbwe\pwsh.exe` |
| winget (installed Git) | — | `%USERPROFILE%\AppData\Local\Microsoft\WindowsApps\winget.exe` |
| robocopy (clean source copies) | — | `C:\WINDOWS\system32\Robocopy.exe` |
| OpenSSH client (live test) | Windows OpenSSH | `C:\Windows\System32\OpenSSH\ssh.exe`, `scp.exe` |
| Docker CLI (live test) | HA host | `docker` on the Home Assistant host |
| Home Assistant | 2026.11.3 | `http://<home-assistant>:8123` |
| Music Assistant | 2.10.14 / 2.10.15 | add-on `<music-assistant-addon>`, image `ghcr.io/music-assistant/server` |

The live container's code path:

```
app_<music-assistant-addon>:/app/venv/lib/python3.14/site-packages/music_assistant
```

The Docker container was accessed over the existing **Advanced SSH & Web Terminal** add-on with
Docker access. The SSH private key is deliberately **not** included in this repository.

## Tools needed to apply the patch

Minimum:

- Git (or `patch`) to apply the unified diff;
- a clean Music Assistant server 2.10.14 or 2.10.15 source checkout;
- a text editor only if you need to resolve context.

To run the tests:

- Python **3.14** (the project's pinned runtime);
- `pytest` and `pytest-asyncio`;
- the project's core dependencies (see `tests/requirements-test.txt`);
- optional: Ruff for lint/format.

To build/deploy a Music Assistant add-on:

- the `music-assistant/home-assistant-addon` repository and its build tooling;
- Docker/buildx or the Home Assistant Supervisor local-add-on build;
- a way to publish the resulting server image (for example GHCR) if the add-on is pointed at a
  custom image.

To test on a live HA OS host:

- SSH access with Docker permission (the Advanced SSH & Web Terminal add-on was used here);
- `docker cp` and **`docker restart`** for a temporary test (see DEPLOYMENT.md for why
  `ha addons restart` is wrong for a copied patch).

## Commands used to create the patch

The patch was produced by diffing the patched working tree against a pristinely extracted
2.10.14 source tree, then applied to a fresh copy and compared byte-for-byte. The generator is
not required to apply the patch; the result is the checked-in unified diff.

## Commands to apply and test

```bash
# from a clean music-assistant/server 2.10.14 or 2.10.15 checkout
git apply --check /path/to/spotify_stream_slot_handover.patch
git apply /path/to/spotify_stream_slot_handover.patch

# tests (project dependencies + Python 3.14)
python3.14 -m venv .venv
.venv/bin/python -m pip install -r tests/requirements-test.txt
.venv/bin/python -m pip install --no-deps -e /path/to/music-assistant-server
PYTHONPATH="$PWD/tests/stubs:/path/to/music-assistant-server" \
  .venv/bin/python -m pytest \
    /path/to/music-assistant-server/tests/controllers/player_queues/test_stream_slot_handover.py \
    /path/to/music-assistant-server/tests/controllers/streams/test_stream_capacity.py -q
```

PowerShell helpers are in `scripts/`.
