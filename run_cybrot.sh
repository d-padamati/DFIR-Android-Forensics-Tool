#!/bin/sh
set -eu
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -x "$PROJECT_DIR/.venv/bin/python" ]; then
  exec "$PROJECT_DIR/.venv/bin/python" "$PROJECT_DIR/app.py"
fi
PYTHON=$(command -v python3 || true)
if [ -z "$PYTHON" ]; then
  echo "Python 3.10 or newer is required. Run ./install_macos.sh first." >&2
  exit 1
fi
exec "$PYTHON" "$PROJECT_DIR/app.py"
