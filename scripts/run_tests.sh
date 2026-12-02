#!/bin/sh
set -eu

if [ "$#" -lt 1 ]; then
  echo "usage: $0 /path/to/music-assistant-server [python]" >&2
  exit 2
fi

SERVER_ROOT=$1
PYTHON=${2:-python3.14}
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
export PYTHONPATH="$SCRIPT_DIR/../tests/stubs:$SERVER_ROOT"

exec "$PYTHON" -m pytest \
  "$SERVER_ROOT/tests/controllers/player_queues/test_stream_slot_handover.py" \
  "$SERVER_ROOT/tests/controllers/player_queues/test_atomic_replace.py" \
  "$SERVER_ROOT/tests/controllers/streams/test_stream_capacity.py" \
  "$SERVER_ROOT/tests/controllers/streams/test_stream_capacity_provider_match.py" \
  "$SERVER_ROOT/tests/controllers/streams/test_audio_buffer.py" \
  "$SERVER_ROOT/tests/controllers/streams/test_buffer_session_stamp.py" \
  "$SERVER_ROOT/tests/controllers/streams/test_normalization_limiter.py" \
  "$SERVER_ROOT/tests/controllers/streams/test_normalization_override.py" \
  -q
