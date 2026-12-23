import math
import threading
import time

from app.config import get_settings


class LoginThrottle:
    """Remembers failed logins per key (the email) and blocks repeated guessing.
    It lives in memory, so it resets when the server restarts. That is acceptable for this project."""

    def __init__(self, max_attempts, window_seconds, lock_seconds, clock=time.monotonic):
        self._max = max_attempts
        self._window = window_seconds
        self._lock_seconds = lock_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}
        self._locked_until: dict[str, float] = {}
        self._mutex = threading.Lock()

    def locked_for(self, key: str) -> int:
        """Seconds still blocked, or 0 if the key may try."""
        with self._mutex:
            until = self._locked_until.get(key)
            if until is None:
                return 0
            remaining = until - self._clock()
            if remaining <= 0:
                self._locked_until.pop(key, None)
                self._failures.pop(key, None)
                return 0
            return math.ceil(remaining)

    def record_failure(self, key: str) -> None:
        with self._mutex:
            now = self._clock()
            recent = [t for t in self._failures.get(key, []) if now - t < self._window]
            recent.append(now)
            self._failures[key] = recent
            if len(recent) >= self._max:
                self._locked_until[key] = now + self._lock_seconds

    def reset(self, key: str) -> None:
        with self._mutex:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)

    def reset_all(self) -> None:
        with self._mutex:
            self._failures.clear()
            self._locked_until.clear()


_settings = get_settings()
login_throttle = LoginThrottle(
    max_attempts=_settings.login_max_attempts,
    window_seconds=_settings.login_window_minutes * 60,
    lock_seconds=_settings.login_lock_minutes * 60,
)