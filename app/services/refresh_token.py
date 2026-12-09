import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken


# HASH REFRESH TOKEN
def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# STORE REFRESH TOKEN
# Does not commit. The router controls the transaction.
def store_refresh_token(
    db: Session,
    user_id: int,
    token: str,
    expires_at: datetime
):
    refresh_token = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(token),
        expires_at=expires_at,
        is_revoked=False
    )

    db.add(refresh_token)
    db.flush()

    return refresh_token


# GET VALID REFRESH TOKEN
def get_valid_refresh_token(
    db: Session,
    user_id: int,
    token: str
):
    token_hash = hash_refresh_token(token)

    stored_token = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.user_id == user_id,
            RefreshToken.token_hash == token_hash,
            RefreshToken.is_revoked.is_(False)
        )
        .first()
    )

    if not stored_token:
        return None

    expires_at = stored_token.expires_at
    now = datetime.now(timezone.utc)

    # Handle timezone-naive database datetime
    if expires_at.tzinfo is None:
        now = now.replace(tzinfo=None)

    if expires_at <= now:
        return None

    return stored_token


# REVOKE REFRESH TOKEN
# Does not commit. The router controls the transaction.
def revoke_refresh_token(
    db: Session,
    refresh_token: RefreshToken
):
    refresh_token.is_revoked = True

    db.flush()

    return refresh_token
