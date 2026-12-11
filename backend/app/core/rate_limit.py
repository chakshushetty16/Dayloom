"""Small in-process sliding-window limiter for sensitive OAuth endpoints."""

import asyncio
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class SlidingWindowRateLimiter:
    """Process-local protection; use a shared gateway/Redis limiter when scaling workers."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(
        self, request: Request, bucket: str, limit: int, window_seconds: int = 60
    ) -> None:
        now = time.monotonic()
        identity = request.client.host if request.client else "unknown"
        key = f"{bucket}:{identity}"
        async with self._lock:
            events = self._events[key]
            while events and now - events[0] >= window_seconds:
                events.popleft()
            if len(events) >= limit:
                raise HTTPException(status_code=429, detail="Too many requests")
            events.append(now)


limiter = SlidingWindowRateLimiter()
