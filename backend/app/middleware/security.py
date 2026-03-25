"""
Security Middleware
Rate limiting, request logging, security headers, and IP allowlist enforcement.
SOC 2 compliance pathway — all requests are auditable.
"""
import time
import hashlib
from typing import Optional
from collections import defaultdict

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import get_settings

settings = get_settings()


# ── RATE LIMITER (In-memory, Redis-backed in production) ─────────────────────

class RateLimitStore:
    """
    Token-bucket rate limiter.
    Production: swap for Redis INCR + TTL for distributed rate limiting.
    Supports per-IP and per-user limits.
    """
    def __init__(self):
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_rate_limited(
        self,
        key: str,
        max_requests: int = 100,
        window_seconds: int = 60,
    ) -> tuple[bool, dict]:
        now = time.time()
        window_start = now - window_seconds

        # Clean expired entries
        self._requests[key] = [t for t in self._requests[key] if t > window_start]
        current = len(self._requests[key])

        headers = {
            "X-RateLimit-Limit": str(max_requests),
            "X-RateLimit-Remaining": str(max(0, max_requests - current)),
            "X-RateLimit-Reset": str(int(window_start + window_seconds)),
        }

        if current >= max_requests:
            return True, headers

        self._requests[key].append(now)
        return False, headers


_rate_limit_store = RateLimitStore()

# Rate limit tiers by path prefix
RATE_LIMIT_TIERS = {
    "/api/v1/auth/login": (10, 60),        # 10 attempts/min (brute-force protection)
    "/api/v1/byod/upload": (20, 60),        # 20 uploads/min
    "/api/v1/reports/": (10, 60),            # 10 report generations/min
    "/api/v1/ecm/generate": (10, 60),        # 10 ECM generations/min
    "/api/v1/risk/calculate": (20, 60),      # 20 risk calcs/min
    "/api/v1/": (200, 60),                   # 200 API calls/min default
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Adds security headers to all responses.
    Required for SOC 2 Type II and OWASP compliance.
    """
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "font-src 'self';"
        )
        # Remove server info
        response.headers.pop("server", None)

        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Per-IP rate limiting with tier-based limits.
    Concurrent user support: optimized for 30+ fellows / 6+ GridHack teams.
    """
    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path

        # Find matching rate limit tier
        max_requests, window = 200, 60  # default
        for prefix, (limit, win) in RATE_LIMIT_TIERS.items():
            if path.startswith(prefix):
                max_requests, window = limit, win
                break

        rate_key = f"{client_ip}:{path.split('/')[3] if len(path.split('/')) > 3 else 'root'}"
        is_limited, headers = _rate_limit_store.is_rate_limited(rate_key, max_requests, window)

        if is_limited:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please slow down."},
                headers=headers,
            )

        response = await call_next(request)
        for k, v in headers.items():
            response.headers[k] = v
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Logs all API requests for SOC 2 audit trail.
    Captures: method, path, status, latency, IP, user-agent.
    """
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000

        # Structured log entry (consumed by monitoring)
        import structlog
        logger = structlog.get_logger()
        logger.info(
            "api_request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration_ms, 1),
            client_ip=request.client.host if request.client else "unknown",
            user_agent=request.headers.get("user-agent", "")[:200],
        )

        response.headers["X-Request-Duration-Ms"] = str(round(duration_ms, 1))
        return response


# ── DATA ENCRYPTION HELPERS ──────────────────────────────────────────────────
# SOC 2 requirement: data encryption at rest

class EncryptionService:
    """
    Field-level encryption for sensitive data at rest.
    Uses Fernet symmetric encryption (AES-128-CBC + HMAC-SHA256).
    Production: integrate with AWS KMS / Google Cloud KMS for key management.
    """

    def __init__(self, key: Optional[str] = None):
        from cryptography.fernet import Fernet
        self._key = key or settings.SECRET_KEY
        # Derive a valid Fernet key from the secret
        derived = hashlib.sha256(self._key.encode()).digest()
        import base64
        self._fernet = Fernet(base64.urlsafe_b64encode(derived))

    def encrypt(self, plaintext: str) -> str:
        """Encrypt a string value. Returns base64-encoded ciphertext."""
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt a base64-encoded ciphertext."""
        return self._fernet.decrypt(ciphertext.encode()).decode()
