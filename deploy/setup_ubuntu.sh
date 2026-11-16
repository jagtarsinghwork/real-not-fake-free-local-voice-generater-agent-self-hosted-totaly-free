#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "$(uname -s)" != Linux ]]; then echo 'Linux only' >&2; exit 1; fi
exec "${PYTHON_BIN:-python3.11}" setup.py --cuda "$@"
