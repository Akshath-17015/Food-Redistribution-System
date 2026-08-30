"""
Centralized logging setup (Step 32). Import and call `configure_logging()`
once at app startup (backend/main.py) instead of every module setting up
its own handlers.
"""

import logging
import sys


def configure_logging(level=logging.INFO):
    root = logging.getLogger()
    if root.handlers:
        return  # already configured, don't duplicate handlers
    root.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    ))
    root.addHandler(handler)
