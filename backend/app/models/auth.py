"""
Authentication, RBAC, and Multi-Tenant Models
Role-based access control with tenant isolation for SaaS architecture.
"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Float, Integer, DateTime, Boolean, Text, ForeignKey, Enum as SAEnum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

from app.database import Base


# ── ROLES ─────────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    ADMIN = "admin"                    # Platform administrator — full access
    AUDITOR = "auditor"                # Energy auditor — audit/ECM/report access
    FELLOW = "fellow"                  # GridHack/training fellow — read + limited write
    BUILDING_OWNER = "building_owner"  # Building owner — their buildings only
    PROPERTY_MANAGER = "property_manager"  # PM — manages assigned buildings
    VIEWER = "viewer"                  # Read-only access to assigned buildings


# Permission definitions per role
ROLE_PERMISSIONS = {
    UserRole.ADMIN: {
        "buildings": ["create", "read", "update", "delete"],
        "audits": ["create", "read", "update", "delete"],
        "ecm": ["create", "read", "update", "delete"],
        "energy_data": ["create", "read", "update", "delete", "bulk_upload"],
        "reports": ["create", "read", "update", "delete", "export"],
        "risk_scores": ["create", "read", "update"],
        "esg": ["create", "read", "update", "export"],
        "grants": ["create", "read", "update"],
        "bms": ["create", "read", "update", "delete"],
        "users": ["create", "read", "update", "delete"],
        "tenants": ["create", "read", "update", "delete"],
        "settings": ["read", "update"],
        "audit_log": ["read"],
    },
    UserRole.AUDITOR: {
        "buildings": ["read", "update"],
        "audits": ["create", "read", "update"],
        "ecm": ["create", "read", "update"],
        "energy_data": ["create", "read", "update", "bulk_upload"],
        "reports": ["create", "read", "export"],
        "risk_scores": ["create", "read"],
        "esg": ["create", "read", "export"],
        "grants": ["read", "update"],
        "bms": ["read"],
        "users": [],
        "tenants": [],
        "settings": ["read"],
        "audit_log": ["read"],
    },
    UserRole.FELLOW: {
        "buildings": ["read"],
        "audits": ["read"],
        "ecm": ["read"],
        "energy_data": ["read", "create"],
        "reports": ["read"],
        "risk_scores": ["read"],
        "esg": ["read"],
        "grants": ["read"],
        "bms": ["read"],
        "users": [],
        "tenants": [],
        "settings": [],
        "audit_log": [],
    },
    UserRole.BUILDING_OWNER: {
        "buildings": ["read"],
        "audits": ["read"],
        "ecm": ["read", "update"],
        "energy_data": ["read", "create"],
        "reports": ["read", "export"],
        "risk_scores": ["read"],
        "esg": ["read", "export"],
        "grants": ["read"],
        "bms": ["read"],
        "users": [],
        "tenants": [],
        "settings": [],
        "audit_log": [],
    },
    UserRole.PROPERTY_MANAGER: {
        "buildings": ["read", "update"],
        "audits": ["read"],
        "ecm": ["read", "update"],
        "energy_data": ["create", "read", "update", "bulk_upload"],
        "reports": ["read", "export"],
        "risk_scores": ["read"],
        "esg": ["read"],
        "grants": ["read"],
        "bms": ["read", "update"],
        "users": [],
        "tenants": [],
        "settings": [],
        "audit_log": [],
    },
    UserRole.VIEWER: {
        "buildings": ["read"],
        "audits": ["read"],
        "ecm": ["read"],
        "energy_data": ["read"],
        "reports": ["read"],
        "risk_scores": ["read"],
        "esg": ["read"],
        "grants": ["read"],
        "bms": [],
        "users": [],
        "tenants": [],
        "settings": [],
        "audit_log": [],
    },
}


# ── TENANT (Organization) ────────────────────────────────────────────────────

class Tenant(Base):
    """
    Multi-tenant organization.
    Each client sees only their buildings — complete data isolation.
    """
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)  # URL-safe identifier
    plan: Mapped[str] = mapped_column(String(50), default="standard")  # "free", "standard", "enterprise", "government"

    # Contact
    contact_name: Mapped[Optional[str]] = mapped_column(String(255))
    contact_email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(50))

    # Limits
    max_buildings: Mapped[int] = mapped_column(Integer, default=50)
    max_users: Mapped[int] = mapped_column(Integer, default=20)
    max_storage_gb: Mapped[float] = mapped_column(Float, default=10.0)
    storage_used_gb: Mapped[float] = mapped_column(Float, default=0.0)

    # SOC 2 / compliance flags
    soc2_required: Mapped[bool] = mapped_column(Boolean, default=False)
    data_retention_days: Mapped[int] = mapped_column(Integer, default=2555)  # ~7 years
    require_mfa: Mapped[bool] = mapped_column(Boolean, default=False)
    ip_allowlist: Mapped[Optional[list]] = mapped_column(JSONB, default=list)  # CIDR ranges

    # Encryption
    encryption_key_id: Mapped[Optional[str]] = mapped_column(String(255))  # KMS key reference

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Settings
    settings: Mapped[Optional[dict]] = mapped_column(JSONB, default=dict)

    # Relationships
    users: Mapped[list["User"]] = relationship("User", back_populates="tenant", cascade="all, delete-orphan")


# ── USER ──────────────────────────────────────────────────────────────────────

class User(Base):
    """
    Platform user with role-based access and tenant binding.
    Each user belongs to exactly one tenant; admins can manage cross-tenant.
    """
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)

    # Identity
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # Role
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), nullable=False, default=UserRole.VIEWER)

    # MFA
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(String(255))  # TOTP secret (encrypted)
    mfa_backup_codes: Mapped[Optional[list]] = mapped_column(JSONB)  # Hashed backup codes

    # Building access (for non-admin roles)
    # If empty, user has access to ALL buildings in their tenant
    assigned_building_ids: Mapped[Optional[list]] = mapped_column(JSONB, default=list)

    # Session / security
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_login_ip: Mapped[Optional[str]] = mapped_column(String(45))
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    password_changed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    force_password_change: Mapped[bool] = mapped_column(Boolean, default=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="users")
    sessions: Mapped[list["UserSession"]] = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")

    def has_permission(self, resource: str, action: str) -> bool:
        """Check if user's role grants a specific permission."""
        perms = ROLE_PERMISSIONS.get(self.role, {})
        return action in perms.get(resource, [])

    def can_access_building(self, building_id: uuid.UUID) -> bool:
        """Check if user can access a specific building."""
        if self.role == UserRole.ADMIN:
            return True
        if not self.assigned_building_ids:
            return True  # No restrictions = all tenant buildings
        return str(building_id) in [str(b) for b in self.assigned_building_ids]


class UserSession(Base):
    """Active user sessions for security monitoring and SOC 2 audit trail."""
    __tablename__ = "user_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # SHA-256 of JWT
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[Optional[str]] = mapped_column(String(500))
    device_fingerprint: Mapped[Optional[str]] = mapped_column(String(64))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    revoked_reason: Mapped[Optional[str]] = mapped_column(String(100))

    user: Mapped["User"] = relationship("User", back_populates="sessions")


class SecurityAuditLog(Base):
    """
    Immutable security audit log for SOC 2 compliance.
    Tracks all authentication events, permission checks, and data access.
    """
    __tablename__ = "security_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    user_email: Mapped[Optional[str]] = mapped_column(String(255))

    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    # "login_success", "login_failed", "logout", "password_change",
    # "mfa_enabled", "mfa_challenge", "permission_denied",
    # "data_export", "building_access", "user_created", "user_role_changed",
    # "api_key_created", "session_revoked", "account_locked"

    resource_type: Mapped[Optional[str]] = mapped_column(String(100))
    resource_id: Mapped[Optional[str]] = mapped_column(String(100))
    action: Mapped[Optional[str]] = mapped_column(String(50))
    result: Mapped[str] = mapped_column(String(20), default="success")  # "success", "denied", "error"

    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    user_agent: Mapped[Optional[str]] = mapped_column(String(500))
    details: Mapped[Optional[dict]] = mapped_column(JSONB)

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
