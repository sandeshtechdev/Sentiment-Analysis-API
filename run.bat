@echo off
cd /d %~dp0
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
pip install -q -r requirements.txt
if "%PORT%"=="" set PORT=5001
echo Open http://localhost:%PORT%
python wsgi.py
