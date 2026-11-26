#!/usr/bin/env python3
"""
Run the Sentinel backend server (local development).

Usage:
    python run.py              # auto-activates .venv if needed
    .venv\\Scripts\\python run.py  # explicit venv

For production, Render uses:
    uvicorn app.main:app --host 0.0.0.0 --port $PORT
and injects env vars directly (no .env needed).
"""
import os
import sys

# ---------------------------------------------------------------------------
# Venv guard: if the script is running under the system Python instead of
# the project venv, re-exec with the venv interpreter so that all
# dependencies (openai, fastapi, etc.) are found.
# This is the most common local dev failure mode.
# ---------------------------------------------------------------------------
_venv_python = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), ".venv", "Scripts", "python.exe"
)
if os.path.exists(_venv_python) and os.path.abspath(sys.executable) != os.path.abspath(_venv_python):
    print(f"[run.py] System Python detected. Re-launching with venv: {_venv_python}")
    os.execv(_venv_python, [_venv_python] + sys.argv)

import uvicorn
from dotenv import load_dotenv

# Load .env file for local dev (no-op if not present)
load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    print(
        "WARNING: OPENAI_API_KEY is not set.\n"
        "  Local dev  : copy .env.example to .env and add your key.\n"
        "  Production : set OPENAI_API_KEY in the Render dashboard.\n"
        "  The server will start, but POST /chat will return HTTP 500."
    )

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))

    print(f"\U0001f680 Starting Sentinel backend on {host}:{port}")
    print(f"  Python:    {sys.executable}")
    print(f"  Audit log: {os.getenv('LOG_FILE', 'stdout')}")
    print(f"\n\U0001f4d6 API docs:  http://localhost:{port}/docs")

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
