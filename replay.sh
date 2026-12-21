#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 check.py
ROOT="$PWD"
T=$(mktemp -d)
echo "Workspace: $T (kept for inspection)"
cd research/delegation/medium
bash setup.sh "$T"
python3 replay.py "$T" "$ROOT/edits"
