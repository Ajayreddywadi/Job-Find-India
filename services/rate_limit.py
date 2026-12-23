"""Small in-memory limiter for failed logins (per process, resets on restart)."""
import threading
import time

WINDOW_SECONDS = 15 * 60
MAX_PER_ACCOUNT = 5   # failures for one IP + email
MAX_PER_IP = 20       # failures from one IP across all emails

_failures: dict[str, list[float]] = {}
_lock = threading.Lock()


def _keys(ip: str, email: str):
    return ((f"account:{ip}:{email}", MAX_PER_ACCOUNT), (f"ip:{ip}", MAX_PER_IP))


def reserve_attempt(ip: str, email: str) -> int:
    """Count an attempt. Return 0 if allowed, else seconds to wait."""
    now = time.monotonic()
    with _lock:
        for key in list(_failures):
            _failures[key] = [t for t in _failures[key] if now - t < WINDOW_SECONDS]
            if not _failures[key]:
                del _failures[key]
        for key, limit in _keys(ip, email):
            if len(_failures.get(key, [])) >= limit:
                return int(WINDOW_SECONDS - (now - _failures[key][0])) + 1
        for key, _ in _keys(ip, email):
            _failures.setdefault(key, []).append(now)
    return 0


def record_success(ip: str, email: str) -> None:
    """A correct password clears the account counter and refunds the IP attempt."""
    (account, _), (ip_key, _) = _keys(ip, email)
    with _lock:
        _failures.pop(account, None)
        if _failures.get(ip_key):
            _failures[ip_key].pop()


def reset() -> None:
    with _lock:
        _failures.clear()
