"""Schema-versioning, module-registry and licensing tables.

These belong to the shared core and exist in every customer database
regardless of the selected business profile.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from zenith.core.database.base import Base, TimestampMixin


class SystemVersion(Base):
    """Tracks the core schema version currently applied to this database."""

    __tablename__ = "system_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    component: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class MigrationHistory(Base):
    """One row per migration that has been applied. Guarantees run-once."""

    __tablename__ = "migration_history"
    __table_args__ = (
        UniqueConstraint("group_name", "version", name="uq_migration_group_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    group_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)


class BusinessProfileRow(Base, TimestampMixin):
    """The business profile selected during first-run setup (single row)."""

    __tablename__ = "business_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ProfileVersion(Base):
    """Applied version per installed profile (for profile migrations)."""

    __tablename__ = "profile_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class InstalledModule(Base, TimestampMixin):
    """Registry of modules enabled for this installation."""

    __tablename__ = "installed_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    module_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LicenseInformation(Base, TimestampMixin):
    """Local licence record. The signing secret never lives in the client."""

    __tablename__ = "license_information"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    license_type: Mapped[str] = mapped_column(String(16), nullable=False)
    license_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    machine_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    max_users: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_branches: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    allowed_profile: Mapped[str | None] = mapped_column(String(64), nullable=True)
    allowed_modules: Mapped[str | None] = mapped_column(Text, nullable=True)


class BackupHistory(Base):
    """Audit trail of backups taken (manual, automatic, pre-migration)."""

    __tablename__ = "backup_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str] = mapped_column(String(64), default="manual", nullable=False)
    app_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    profile_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
