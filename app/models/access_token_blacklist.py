from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.database import Base


class AccessTokenBlacklist(Base):
    __tablename__ = "access_token_blacklist"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    jti = Column(
        String(36),
        unique=True,
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    revoked_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
