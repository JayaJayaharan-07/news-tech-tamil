import threading
import time


class TTLCache:
    def __init__(self, max_items: int = 512):
        self._data: dict = {}
        self._lock = threading.Lock()
        self.max_items = max_items

    def get(self, key):
        with self._lock:
            hit = self._data.get(key)
            return hit[1] if hit and hit[0] > time.monotonic() else None

    def set(self, key, value, ttl: int):
        with self._lock:
            if len(self._data) >= self.max_items:
                self._data.clear()
            self._data[key] = (time.monotonic() + ttl, value)

    def clear(self):
        with self._lock:
            self._data.clear()


cache = TTLCache()
