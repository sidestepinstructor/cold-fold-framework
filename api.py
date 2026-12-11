"""Kept for compatibility: the service lives in server.py (which also has /health and /ready).
Importing this module no longer starts a server."""
from server import app

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
