# Test-only stubs

These modules exist only to run the Music Assistant test suite on a Windows host:

- `aiolibdatachannel/` — the real package is a native libdatachannel binding with no Windows
  cp314 wheel. The queue/stream tests never touch WebRTC; this stub only satisfies the import in
  `music_assistant.controllers.webserver.remote_access.gateway`.
- `resource.py` — the Unix-only `resource` module imported by the diagnostics controller. The
  tests never call the peak-RSS helper.

**Do not ship these in an add-on or production installation.** They are placed on `PYTHONPATH`
only by the test scripts.
