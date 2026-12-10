
import os
import secrets

from dotenv import load_dotenv
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

load_dotenv()

API_KEY_HEADER = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="Enter your API key"
)


def _load_api_key() -> str:
    key = os.getenv("Key")

    if not key or not key.strip():
        raise RuntimeError(
            "API key is missing. Add Key=<your-key> to .env"
        )

    return key.strip()


VALID_API_KEY = _load_api_key()


async def require_api_key(
    api_key: str | None = Security(API_KEY_HEADER)
):
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key",
        )

    if not secrets.compare_digest(
        api_key.strip(),
        VALID_API_KEY
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )

    return True
