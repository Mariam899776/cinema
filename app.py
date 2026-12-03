"""Vercel entrypoint: exposes the FastAPI app (framework auto-detection)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.main import app  # noqa: F401
