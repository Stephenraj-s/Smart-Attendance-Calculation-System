
from sqlalchemy import (
    Column,
    Integer,
    String,
    LargeBinary,
    ForeignKey,
    DateTime,
    Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.database.connection import Base


class PasskeyCredential(Base):
    __tablename__ = "passkey_credentials"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    credential_id = Column(
        LargeBinary,
        unique=True,
        nullable=False
    )

    public_key = Column(
        LargeBinary,
        nullable=False
    )

    sign_count = Column(
        Integer,
        default=0,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user = relationship("User")


Index("ix_passkey_user_id", PasskeyCredential.user_id)


class WebAuthnChallenge(Base):
    __tablename__ = "webauthn_challenges"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    challenge = Column(
        LargeBinary,
        nullable=False
    )

    purpose = Column(
        String(20),
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user = relationship("User")


Index("ix_webauthn_challenge_user_id", WebAuthnChallenge.user_id)
