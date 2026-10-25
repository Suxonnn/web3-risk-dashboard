
import threading
import time

_store = {}
_lock = threading.Lock()


def cached(key, ttl, func):
    """Kembalikan hasil func() dari cache bila belum lewat ttl detik; kalau sudah, hitung ulang."""
    now = time.time()
    with _lock:
        item = _store.get(key)
        if item and now - item[0] < ttl:
            return item[1]
    value = func()
    with _lock:
        _store[key] = (time.time(), value)
    return value