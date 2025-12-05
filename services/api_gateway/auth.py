from fastapi import Request, HTTPException

from .config import GATEWAY_API_KEY


async def verify_api_key(request: Request) -> None:
    """
    FastAPI dependency that validates the X-API-Key header.

    If GATEWAY_API_KEY environment variable is empty or not set,
    authentication is disabled and all requests are allowed.

    If GATEWAY_API_KEY is set, requests must include a matching
    X-API-Key header.

    Raises:
        HTTPException: 401 if API key is invalid or missing
    """
    # If no API key is configured, auth is disabled
    if not GATEWAY_API_KEY:
        return

    # Check the X-API-Key header
    api_key = request.headers.get("X-API-Key")

    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Provide X-API-Key header."
        )

    if api_key != GATEWAY_API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
