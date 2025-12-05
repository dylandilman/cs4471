import time
from collections import defaultdict
from threading import Lock

from fastapi import Request, HTTPException

from .config import RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS


class InMemoryRateLimiter:
    """
    Simple in-memory rate limiter using a sliding window algorithm.

    Tracks requests per client (by IP address) and enforces a maximum
    number of requests within a configurable time window.

    Thread-safe implementation using a lock.
    """

    def __init__(self, max_requests: int, window_seconds: int):
        """
        Initialize the rate limiter.

        Args:
            max_requests: Maximum requests allowed per window
            window_seconds: Size of the sliding window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def is_allowed(self, client_id: str) -> bool:
        """
        Check if a client is allowed to make a request.

        Args:
            client_id: Unique identifier for the client (e.g., IP address)

        Returns:
            True if request is allowed, False if rate limit exceeded
        """
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            # Remove requests outside the current window
            self.requests[client_id] = [
                t for t in self.requests[client_id] if t > window_start
            ]

            # Check if limit exceeded
            if len(self.requests[client_id]) >= self.max_requests:
                return False

            # Record this request
            self.requests[client_id].append(now)
            return True

    def get_remaining(self, client_id: str) -> int:
        """
        Get the number of remaining requests for a client.

        Args:
            client_id: Unique identifier for the client

        Returns:
            Number of requests remaining in the current window
        """
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            # Clean old requests
            self.requests[client_id] = [
                t for t in self.requests[client_id] if t > window_start
            ]
            return max(0, self.max_requests - len(self.requests[client_id]))


# Global rate limiter instance
rate_limiter = InMemoryRateLimiter(
    max_requests=RATE_LIMIT_REQUESTS,
    window_seconds=RATE_LIMIT_WINDOW_SECONDS
)


async def rate_limit_dependency(request: Request) -> None:
    """
    FastAPI dependency for rate limiting by client IP.

    Raises:
        HTTPException: 429 if rate limit is exceeded
    """
    # Get client IP (handle proxy headers if needed)
    client_ip = request.client.host if request.client else "unknown"

    # Check forwarded header for proxied requests
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Take the first IP in the chain
        client_ip = forwarded_for.split(",")[0].strip()

    if not rate_limiter.is_allowed(client_ip):
        remaining = rate_limiter.get_remaining(client_ip)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Try again in {RATE_LIMIT_WINDOW_SECONDS} seconds.",
            headers={
                "X-RateLimit-Limit": str(RATE_LIMIT_REQUESTS),
                "X-RateLimit-Remaining": str(remaining),
                "X-RateLimit-Reset": str(RATE_LIMIT_WINDOW_SECONDS)
            }
        )
