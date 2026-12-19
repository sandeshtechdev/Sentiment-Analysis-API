#!/usr/bin/env bash
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
export PORT="${PORT:-5001}"   # 5001 because macOS uses 5000 for AirPlay
echo "Open http://localhost:$PORT"
python wsgi.py
