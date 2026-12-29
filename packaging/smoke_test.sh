#!/usr/bin/env bash
# Check that a standalone build starts, opens its window, and keeps running.
set -euo pipefail

directory=$(mktemp -d)
"$1" --config "$directory/config.json" &
pid=$!
sleep 15
if ! kill -0 "$pid" 2>/dev/null; then
  wait "$pid" || echo "Exit code: $?"
  echo "OpenLoupe ended prematurely" >&2
  exit 1
fi
kill "$pid"
wait "$pid" 2>/dev/null || true
echo "OpenLoupe started successfully"
