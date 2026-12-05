"""Small, dependency-free protections for public API endpoints."""

from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

from database.db import Resume


class SlidingWindowRateLimiter:
    """In-memory rate limiter.

    Cloud Run instances do not share memory, so production should also enforce
    equivalent limits at the load balancer or API gateway.
    """

    def __init__(self):
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        now = monotonic()
        with self._lock:
            events = self._events[key]
            while events and events[0] <= now - window_seconds:
                events.popleft()
            if len(events) >= limit:
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Please try again shortly.",
                    headers={"Retry-After": str(window_seconds)},
                )
            events.append(now)


rate_limiter = SlidingWindowRateLimiter()


def _client_key(request: Request, action: str) -> str:
    client_host = request.client.host if request.client else "unknown"
    return f"{action}:{client_host}"


async def limit_upload(request: Request) -> None:
    rate_limiter.check(_client_key(request, "upload"), limit=10, window_seconds=60)


async def limit_chat(request: Request) -> None:
    rate_limiter.check(_client_key(request, "chat"), limit=30, window_seconds=60)


async def limit_job_match(request: Request) -> None:
    rate_limiter.check(_client_key(request, "job-match"), limit=20, window_seconds=60)


def get_owned_resume(db: Session, resume_id: int, access_token: str | None) -> Resume:
    """Return a resume only when its opaque browser-held token matches."""
    if not access_token:
        raise HTTPException(status_code=401, detail="A resume access token is required")

    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.access_token == access_token)
        .first()
    )
    if not resume:
        # Avoid confirming whether an arbitrary numeric ID exists.
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume
