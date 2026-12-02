#!/bin/sh
set -eu

if [ "$#" -ne 1 ]; then
  echo "usage: $0 /path/to/music-assistant-server" >&2
  exit 2
fi

SERVER_ROOT=$1
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
PATCH="$SCRIPT_DIR/../patches/spotify_stream_slot_handover.patch"

if [ ! -d "$SERVER_ROOT/music_assistant" ]; then
  echo "Not a Music Assistant server checkout: $SERVER_ROOT" >&2
  exit 2
fi

echo "Checking patch against $SERVER_ROOT ..."
git -C "$SERVER_ROOT" apply --check "$PATCH"

echo "Applying patch ..."
git -C "$SERVER_ROOT" apply "$PATCH"

echo "Applied: $PATCH"
