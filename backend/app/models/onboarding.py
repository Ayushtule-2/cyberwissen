from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow

# One-to-one children are eagerly loaded so they can be read after commit and
# safely accessed under async SQLAlchemy (no lazy I/O outside the greenlet).
_CHILD = dict(uselist=False, lazy="selectin", cascade="all, delete-orphan")


class OnboardingRequest(Base, TimestampMixin):
    """Top-level onboarding workflow record."""

    __tablename__ = "onboarding_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    customer_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    completed_steps: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    profile: Mapped[Optional["OnboardingProfile"]] = relationship(
        back_populates="request", **_CHILD
    )
    identity: Mapped[Optional["OnboardingIdentity"]] = relationship(
        back_populates="request", **_CHILD
    )
    consent: Mapped[Optional["OnboardingConsent"]] = relationship(
        back_populates="request", **_CHILD
    )
    mfa: Mapped[Optional["OnboardingMFA"]] = relationship(back_populates="request", **_CHILD)
    access: Mapped[Optional["OnboardingAccess"]] = relationship(
        back_populates="request", **_CHILD
    )


class OnboardingProfile(Base):
    __tablename__ = "onboarding_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    onboarding_id: Mapped[str] = mapped_column(
        ForeignKey("onboarding_requests.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    first_name: Mapped[str] = mapped_column(String(128), nullable=False)
    last_name: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    mobile_number: Mapped[str] = mapped_column(String(32), nullable=False)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False)

    request: Mapped["OnboardingRequest"] = relationship(back_populates="profile")


class OnboardingIdentity(Base):
    __tablename__ = "onboarding_identities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    onboarding_id: Mapped[str] = mapped_column(
        ForeignKey("onboarding_requests.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(32), nullable=False)
    # Document number is encrypted at rest; only a masked last-4 is kept in clear.
    document_number_encrypted: Mapped[str] = mapped_column(String(512), nullable=False)
    document_last4: Mapped[str] = mapped_column(String(8), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False)

    request: Mapped["OnboardingRequest"] = relationship(back_populates="identity")


class OnboardingConsent(Base):
    __tablename__ = "onboarding_consents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    onboarding_id: Mapped[str] = mapped_column(
        ForeignKey("onboarding_requests.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    terms_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    privacy_policy_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    marketing_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    request: Mapped["OnboardingRequest"] = relationship(back_populates="consent")


class OnboardingMFA(Base):
    __tablename__ = "onboarding_mfa"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    onboarding_id: Mapped[str] = mapped_column(
        ForeignKey("onboarding_requests.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    method: Mapped[str] = mapped_column(String(32), nullable=False)
    destination: Mapped[str] = mapped_column(String(320), nullable=False)

    request: Mapped["OnboardingRequest"] = relationship(back_populates="mfa")


class OnboardingAccess(Base):
    __tablename__ = "onboarding_access"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    onboarding_id: Mapped[str] = mapped_column(
        ForeignKey("onboarding_requests.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    application_code: Mapped[str] = mapped_column(String(64), nullable=False)
    roles: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    scopes: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)

    request: Mapped["OnboardingRequest"] = relationship(back_populates="access")


class AuditLog(Base):
    """Append-only audit trail for identity / consent / access actions."""

    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_onboarding_created", "onboarding_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    onboarding_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    client_ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    detail: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=func.now(),
        nullable=False,
    )
