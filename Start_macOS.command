#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:$PATH"
VENV_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/arinst-studio-venv"

find_python() {
    for candidate in /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3 "$(command -v python3 || true)"; do
        if [ -n "$candidate" ] && [ -x "$candidate" ]; then
            echo "$candidate"
            return 0
        fi
    done
    return 1
}

if command -v uv >/dev/null 2>&1; then
    if [ ! -d "$VENV_DIR" ]; then
        echo "[Arinst Studio] Создание окружения через uv..."
        uv venv "$VENV_DIR"
    fi
    if ! "$VENV_DIR/bin/python" -c "import dearpygui, serial, numpy, PIL" >/dev/null 2>&1; then
        echo "[Arinst Studio] Установка зависимостей..."
        uv pip install --python "$VENV_DIR/bin/python" -r requirements.txt
    fi
    exec "$VENV_DIR/bin/python" -m arinst_studio.main
fi

PY_BIN="$(find_python || true)"
if [ -z "$PY_BIN" ]; then
    echo "[Ошибка] Python 3.10+ не найден на macOS."
    echo "Установите Python через Homebrew: brew install python"
    echo "или скачайте установщик с https://www.python.org/downloads/macos/"
    read -r -p "Нажмите Enter для выхода..."
    exit 1
fi

if [ ! -d "$VENV_DIR" ]; then
    echo "[Arinst Studio] Первый запуск: создание виртуального окружения..."
    "$PY_BIN" -m venv "$VENV_DIR"
fi

if ! "$VENV_DIR/bin/python" -c "import dearpygui, serial, numpy, PIL" >/dev/null 2>&1; then
    echo "[Arinst Studio] Установка зависимостей из requirements.txt..."
    "$VENV_DIR/bin/python" -m pip install --upgrade pip
    "$VENV_DIR/bin/python" -m pip install -r requirements.txt
fi

exec "$VENV_DIR/bin/python" -m arinst_studio.main
