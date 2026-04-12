#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-python3.10}"

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "Cannot run '${PYTHON_BIN}'. Install Python 3.10, then retry."
  exit 1
fi

echo "[1/4] Creating virtual environment (.venv) with ${PYTHON_BIN}..."
"${PYTHON_BIN}" -m venv .venv

if [[ -f ".venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
else
  echo "Virtual environment not created correctly."
  exit 1
fi

echo "[2/4] Upgrading pip..."
python -m pip install --upgrade pip

echo "[3/4] Installing runtime dependencies..."
python -m pip install -r requirements.txt

echo "[4/4] Starting game..."
python main.py
