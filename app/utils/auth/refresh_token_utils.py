from datetime import datetime, timezone
from fastapi import HTTPException

def to_utc(dt: datetime) -> datetime:
    """Convert a naive datetime to UTC or ensure it's in UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

async def validate_refresh_token(user, refresh_token: str) -> None:
    """Validate the refresh token and its expiration."""
    if user.refresh_token != refresh_token:
        raise HTTPException(status_code=401, detail="Invalid refresh token.")

    current_time = datetime.now(timezone.utc)
    refresh_token_expires = to_utc(user.refresh_token_expires)

    if refresh_token_expires < current_time:
        raise HTTPException(status_code=400, detail="Refresh token has expired. Please request a new one.")
