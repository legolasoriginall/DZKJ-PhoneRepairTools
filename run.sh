#!/usr/bin/env bash
# ===== DZKJ PhoneRepairTools - Linux / macOS 1-click launcher =====
set -e
cd "$(dirname "$0")"
echo "[DZKJ] Preparing virtual environment..."
if [ ! -x ".venv/bin/python" ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
echo "[DZKJ] Installing requirements..."
python -m pip install --upgrade pip >/dev/null 2>&1 || true
python -m pip install -r requirements.txt
echo "[DZKJ] Starting server on http://127.0.0.1:5000 ..."
exec python run.py
