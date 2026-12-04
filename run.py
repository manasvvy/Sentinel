#!/usr/bin/env python3
"""
Run the Sentinel backend server.

Usage:
    python run.py

For production, Render uses:
    uvicorn app.main:app --host 0.0.0.0 --port $PORT
"""

import os
import sys

# Re-exec under project venv locally when invoked with system Python.
_venv_python = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), ".venv", "Scripts", "python.exe"
)
if os.path.exists(_venv_python) and os.path.abspath(sys.executable) != os.path.abspath(_venv_python):
    print(f"[run.py] System Python detected. Re-launching with venv: {_venv_python}")
    os.execv(_venv_python, [_venv_python] + sys.argv)

import uvicorn
from dotenv import load_dotenv

load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    print(
        "WARNING: OPENAI_API_KEY is not set.\n"
        "  Local dev  : copy .env.example to .env and add your key.\n"
        "  Production : set OPENAI_API_KEY in the Render environment panel.\n"
        "  Server will start, and POST /chat will return HTTP 500 until configured."
    )

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    is_dev = os.getenv("ENVIRONMENT", "development").lower() == "development" and not os.getenv("RENDER")

    print(f"Starting Sentinel backend on {host}:{port}")
    print(f"Python: {sys.executable}")
    print(f"Audit logs: {os.getenv('LOG_FILE') or 'stdout'}")
    print(f"API Documentation: http://localhost:{port}/docs")

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=is_dev,
        log_level="info",
    )
