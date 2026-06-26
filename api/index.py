"""Vercel serverless entry point.

Vercel's @vercel/python runtime detects the ASGI ``app`` object and serves it.
All routes are rewritten here (see ../vercel.json), so this single function
backs the whole portal: the HTML page, /api/* and /docs.
"""
import os
import sys

# Make the project root importable regardless of the function's CWD.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app.main import app  # noqa: E402  (ASGI app picked up by Vercel)
