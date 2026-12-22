"""Vercel entry point. All logic lives in server.py at the project root.

vercel.json sends every path here; Vercel keeps the original request path, so
POST /mcp, GET / and GET /files/<id> reach the same handler as when running
python3 server.py.
"""
import os
import sys
from http.server import BaseHTTPRequestHandler

# Hosted rules (no auth-off mode, Blob storage only, smaller limits) apply
# whatever the project settings say. Must be set before server is imported.
os.environ["VERCEL"] = "1"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import server  # noqa: E402


class handler(server.H, BaseHTTPRequestHandler):
    """Vercel looks for a class with this exact name."""
