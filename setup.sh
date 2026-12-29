#!/bin/bash
# Opens the Jarvis setup window. Nothing is installed until you press Install there.
command -v python3 >/dev/null || { echo "Please install Python 3.11 or newer first."; exit 1; }
exec python3 "$(cd "$(dirname "$0")" && pwd)/gui.py" "$@"
