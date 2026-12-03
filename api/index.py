"""Vercel serverless entry: exposes the FastAPI app as an ASGI handler."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app  # noqa: F401  (Vercel's Python runtime serves this ASGI app)
