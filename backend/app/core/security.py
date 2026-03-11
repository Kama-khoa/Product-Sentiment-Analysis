import os
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)
VALID_API_KEY = os.environ.get("API_SECRET_KEY", "dev-key-change-in-production")


async def verify_api_key(api_key: str = Security(API_KEY_HEADER)) -> str:
    if not api_key or api_key != VALID_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key không hợp lệ",
        )
    return api_key
