@echo off
set FIXORA_LOCAL_DEMO=1
echo Starting Fixora local demo backend...
echo Keep this window open. API: http://localhost:8000
echo API docs: http://localhost:8000/docs
uv run python scripts/run_backend.py
pause
