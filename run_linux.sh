#!/usr/bin/env bash
set -euo pipefail

# Lightweight host launcher for Vanilla OS / Linux (no container USB passthrough needed).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/arinst-studio-venv"

if command -v uv >/dev/null 2>&1; then
    if [ ! -d "$VENV_DIR" ]; then
        uv venv "$VENV_DIR"
    fi
    uv pip install --python "$VENV_DIR/bin/python" -r requirements.txt
    exec "$VENV_DIR/bin/python" -m arinst_studio.main
else
    if [ ! -d "$VENV_DIR" ]; then
        python3 -m venv "$VENV_DIR"
        "$VENV_DIR/bin/pip" install --upgrade pip
        "$VENV_DIR/bin/pip" install -r requirements.txt
    fi
    exec "$VENV_DIR/bin/python" -m arinst_studio.main
fi
