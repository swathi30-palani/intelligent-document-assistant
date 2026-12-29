"""Project-wide logging setup."""

from __future__ import annotations

import logging

from config import PROJECT_ROOT, get_settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_configured = False


def get_logger(name: str) -> logging.Logger:
    """Return a logger that writes to the console and logs/app.log."""
    global _configured
    if not _configured:
        level = getattr(logging, get_settings().log_level.upper(), logging.INFO)
        log_dir = PROJECT_ROOT / "logs"
        log_dir.mkdir(exist_ok=True)
        logging.basicConfig(
            level=level,
            format=_LOG_FORMAT,
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(log_dir / "app.log", encoding="utf-8"),
            ],
        )
        _configured = True
    return logging.getLogger(name)
