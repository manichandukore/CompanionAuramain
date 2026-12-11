import threading
import time
from typing import Dict, List
from fastapi import HTTPException, status
from app.core.config import settings


class InMemoryRateLimiter:
    """Thread-safe sliding window rate limiter for sensitive authentication endpoints."""

    def __init__(self):
        self._lock = threading.Lock()
        self._attempts: Dict[str, List[float]] = {}

    def check(
        self,
        key: str,
        max_attempts: int = settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS,
        window_seconds: int = settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
    ) -> None:
        now = time.time()
        with self._lock:
            timestamps = self._attempts.get(key, [])
            # Purge timestamps outside the sliding window
            valid_timestamps = [t for t in timestamps if now - t < window_seconds]
            self._attempts[key] = valid_timestamps

            if len(valid_timestamps) >= max_attempts:
                retry_after = int(window_seconds - (now - valid_timestamps[0]))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Too many failed attempts. Rate limit exceeded. Please try again in {max(retry_after, 1)} seconds.",
                    headers={"Retry-After": str(max(retry_after, 1))},
                )

    def record_attempt(self, key: str) -> None:
        now = time.time()
        with self._lock:
            if key not in self._attempts:
                self._attempts[key] = []
            self._attempts[key].append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()


auth_rate_limiter = InMemoryRateLimiter()

