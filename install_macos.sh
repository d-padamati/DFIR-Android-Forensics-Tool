#!/bin/sh
set -eu

PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$PROJECT_DIR"

PYTHON=$(command -v python3 || true)
if [ -z "$PYTHON" ]; then
  echo "Python 3.10 or newer is required. Install Python from python.org or with Homebrew." >&2
  exit 1
fi

"$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || {
  echo "Cybrot requires Python 3.10 or newer." >&2
  exit 1
}
"$PYTHON" -c 'import tkinter' 2>/dev/null || {
  echo "Tkinter is missing. Install a Python distribution that includes Tcl/Tk (the Python.org macOS installer is recommended)." >&2
  exit 1
}

if [ ! -x "$PROJECT_DIR/.venv/bin/python" ]; then
  "$PYTHON" -m venv "$PROJECT_DIR/.venv"
fi
"$PROJECT_DIR/.venv/bin/python" -m pip install -r "$PROJECT_DIR/requirements.txt"
"$PROJECT_DIR/.venv/bin/python" -c "import tkinter; from PIL import Image, ImageTk"
echo "Cybrot is installed. Start it with: ./run_cybrot.sh"
