#!/bin/bash
# Single-terminal launcher (macOS / Linux). See README for details.
cd "$(dirname "$0")"
exec python3 run.py "$@"
