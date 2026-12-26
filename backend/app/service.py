"""Unified news processing: run every configured adapter, normalize, dedupe, store."""
import logging
import threading
import time

import httpx

from . import db
from .cache import cache
from .config import get_settings
from .processing import normalize
from .sources import SOURCES

log = logging.getLogger("seithi")
status: dict[str, dict] = {}
_lock = threading.Lock()


def refresh_all() -> dict:
    if not _lock.acquire(blocking=False):
        return {"skipped": "a refresh is already running"}
    try:
        with httpx.Client(timeout=15, follow_redirects=True) as client:
            for src in SOURCES.values():
                if not src.configured:
                    continue
                try:
                    new = rejected = 0
                    for raw in src.fetch(client):
                        row = normalize(raw, src)
                        if row is None:
                            rejected += 1
                        elif db.upsert(row):
                            new += 1
                    status[src.key] = {"ok": True, "new": new, "rejected": rejected, "at": int(time.time())}
                except Exception as exc:  # one broken publisher must not stop the others
                    log.warning("%s refresh failed: %s", src.key, exc)
                    status[src.key] = {"ok": False, "error": str(exc), "at": int(time.time())}
        db.purge(get_settings().retention_days)
        cache.clear()
        return {"sources": status}
    finally:
        _lock.release()
