"""Security helpers: API key auth and rate limiting."""

import secrets

from fastapi import HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_config

API_KEY_HEADER = "X-API-Key"
# The Vercel proxy names the browser's address here. Without it, every user
# reaching the backend through the proxy shares the proxy's address.
CLIENT_IP_HEADER = "X-Client-IP"

api_key_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)
config = get_config()


def _has_valid_api_key(api_key: str | None) -> bool:
    current_config = get_config()
    return bool(api_key) and secrets.compare_digest(
        api_key.encode(), current_config.api_key.encode()
    )


def rate_limit_key(request: Request) -> str:
    """Key rate limits on the end user's address.

    The client-IP header is trusted only when the request carries the API key,
    so a caller without the key cannot pick its own rate-limit bucket.
    """
    client_ip = request.headers.get(CLIENT_IP_HEADER, "").strip()
    if (
        client_ip
        and get_config().require_api_key
        and _has_valid_api_key(request.headers.get(API_KEY_HEADER))
    ):
        return client_ip
    return get_remote_address(request)


limiter = Limiter(key_func=rate_limit_key, enabled=config.rate_limit_enabled)


def require_api_key(api_key: str | None = Security(api_key_header)) -> None:
    """Enforce API key authentication when enabled in settings."""
    current_config = get_config()
    if not current_config.require_api_key:
        return

    if not _has_valid_api_key(api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized.",
        )
