"""Rate limiting middleware for the Heat Risk Score API.

Provides per-IP rate limiting using sliding window algorithm.
For production, replace with Redis-backed solution for distributed deployments.
"""

import time
from collections import defaultdict

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.models.schemas.responses import ErrorResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiter using sliding window algorithm.

    Tracks request timestamps per client IP and enforces a configurable
    requests-per-minute limit. Exempt paths (like /health, /docs) are
    not counted against the limit.

    For production deployments with multiple instances, replace with
    a Redis-backed solution.

    Example:
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=60,
            exempt_paths=["/health", "/docs"]
        )
    """

    def __init__(
        self,
        app,
        requests_per_minute: int = 60,
        exempt_paths: list[str] | None = None,
    ):
        """Initialize rate limiter.

        Args:
            app: FastAPI/Starlette application
            requests_per_minute: Maximum requests allowed per IP per minute
            exempt_paths: URL paths exempt from rate limiting
        """
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self.exempt_paths = exempt_paths or ["/health", "/docs", "/openapi.json"]
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._last_cleanup = time.time()
        self._cleanup_interval = 300  # 5 minutes

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP, considering X-Forwarded-For for proxied requests.

        Args:
            request: Incoming request

        Returns:
            Client IP address string
        """
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            # Take the first IP in the chain (original client)
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def _cleanup_old_entries(self) -> None:
        """Remove expired entries to prevent memory leak.

        Only runs if cleanup_interval has passed since last cleanup.
        """
        now = time.time()
        if now - self._last_cleanup < self._cleanup_interval:
            return

        cutoff = now - self.window_seconds
        for ip in list(self._requests.keys()):
            self._requests[ip] = [t for t in self._requests[ip] if t > cutoff]
            if not self._requests[ip]:
                del self._requests[ip]
        self._last_cleanup = now

    def _is_rate_limited(self, client_ip: str) -> tuple[bool, int]:
        """Check if client is rate limited.

        Args:
            client_ip: Client IP address

        Returns:
            Tuple of (is_limited, retry_after_seconds)
        """
        now = time.time()
        cutoff = now - self.window_seconds

        # Get requests in current window
        self._requests[client_ip] = [
            t for t in self._requests[client_ip] if t > cutoff
        ]

        if len(self._requests[client_ip]) >= self.requests_per_minute:
            # Calculate retry-after from oldest request in window
            oldest = min(self._requests[client_ip])
            retry_after = int(oldest + self.window_seconds - now) + 1
            return True, max(1, retry_after)

        # Record this request
        self._requests[client_ip].append(now)
        return False, 0

    def reset(self) -> None:
        """Reset all rate limit state. Useful for testing."""
        self._requests.clear()
        self._last_cleanup = time.time()

    async def dispatch(self, request: Request, call_next) -> Response:
        """Process request through rate limiter.

        Args:
            request: Incoming request
            call_next: Next middleware/route handler

        Returns:
            Response (either from rate limiter or downstream handler)
        """
        # Skip rate limiting for exempt paths
        if any(request.url.path.startswith(p) for p in self.exempt_paths):
            return await call_next(request)

        self._cleanup_old_entries()

        client_ip = self._get_client_ip(request)
        is_limited, retry_after = self._is_rate_limited(client_ip)

        if is_limited:
            return JSONResponse(
                status_code=429,
                content=ErrorResponse(
                    error="rate_limit_exceeded",
                    message=f"Rate limit exceeded. Try again in {retry_after} seconds.",
                    details={"retry_after": retry_after},
                ).model_dump(),
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)
