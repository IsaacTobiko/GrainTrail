import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from app.logging_setup import security_log

hits: dict[str, deque] = defaultdict(deque)


def limit(name: str, max_calls: int, seconds: int):
    def check(request: Request) -> None:
        ip = request.client.host if request.client else "unknown"
        key = f"{name}:{ip}"
        now = time.monotonic()
        window = hits[key]
        while window and now - window[0] > seconds:
            window.popleft()
        if len(window) >= max_calls:
            security_log.warning("rate_limit group=%s ip=%s path=%s", name, ip, request.url.path)
            raise HTTPException(status_code=429, detail="Too many requests. Try again in a minute.")
        window.append(now)

    return check


def reset() -> None:
    hits.clear()