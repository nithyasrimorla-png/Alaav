from fastapi import Header, HTTPException
from .config import settings


def require_key(x_alaav_key: str | None = Header(default=None)) -> None:
    if settings.shared_secret and x_alaav_key != settings.shared_secret:
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "detail": "Invalid X-Alaav-Key"})
