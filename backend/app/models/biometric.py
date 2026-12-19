
from sqlalchemy import (
    Column,
    Integer,
    String,
    LargeBinary,
    Boolean,
    ForeignKey,
    DateTime
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.database.connection import Base


class BiometricCredential(Base):
    __tablename__ = "biometric_credentials"

    id = Column(Integer, primary_key=True, index=True)

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        unique=True,
        nullable=False
    )

    # Face recognition data
    face_encoding = Column(
        LargeBinary,
        nullable=True
    )

    face_enrolled = Column(
        Boolean,
        default=False,
        nullable=False
    )

    # WebAuthn / Passkey data
    credential_id = Column(
        LargeBinary,
        nullable=True,
        unique=True
    )

    public_key = Column(
        LargeBinary,
        nullable=True
    )

    sign_count = Column(
        Integer,
        default=0,
        nullable=False
    )

    passkey_enrolled = Column(
        Boolean,
        default=False,
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    employee = relationship("Employee")
