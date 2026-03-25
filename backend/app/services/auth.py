"""
Authentication & Authorization Service
JWT-based auth with RBAC enforcement, tenant isolation, and SOC 2 audit logging.
"""
import hashlib
import uuid
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.database import get_db
from app.models.auth import (
    User, UserRole, Tenant, UserSession, SecurityAuditLog, ROLE_PERMISSIONS,
)

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_scheme = HTTPBearer()

# ── PASSWORD HASHING ──────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── JWT TOKEN MANAGEMENT ─────────────────────────────────────────────────────

def create_access_token(
    user_id: str,
    tenant_id: str,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "role": role,
        "exp": expire,
        "iat": datetime.utcnow(),
        "jti": str(uuid.uuid4()),  # Unique token ID for revocation
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ── CURRENT USER DEPENDENCY ──────────────────────────────────────────────────

class CurrentUser:
    """Parsed from JWT — carries user identity and tenant context."""
    def __init__(self, user_id: uuid.UUID, tenant_id: uuid.UUID, role: UserRole, token_jti: str):
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.role = role
        self.token_jti = token_jti

    def has_permission(self, resource: str, action: str) -> bool:
        perms = ROLE_PERMISSIONS.get(self.role, {})
        return action in perms.get(resource, [])

    def require_permission(self, resource: str, action: str):
        if not self.has_permission(resource, action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {action} on {resource}",
            )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """FastAPI dependency: extract and validate current user from JWT."""
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")
    role = payload.get("role")
    jti = payload.get("jti", "")

    if not all([user_id, tenant_id, role]):
        raise HTTPException(status_code=401, detail="Malformed token")

    # Verify user still exists and is active
    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User deactivated")

    # Verify tenant is active
    result = await db.execute(select(Tenant).where(Tenant.id == uuid.UUID(tenant_id)))
    tenant = result.scalar_one_or_none()
    if not tenant or not tenant.is_active:
        raise HTTPException(status_code=401, detail="Organization deactivated")

    # Check account lockout
    if user.locked_until and user.locked_until > datetime.utcnow():
        raise HTTPException(status_code=403, detail="Account locked")

    return CurrentUser(
        user_id=uuid.UUID(user_id),
        tenant_id=uuid.UUID(tenant_id),
        role=UserRole(role),
        token_jti=jti,
    )


# ── ROLE-SPECIFIC DEPENDENCIES ───────────────────────────────────────────────

async def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


async def require_auditor_or_above(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role not in (UserRole.ADMIN, UserRole.AUDITOR):
        raise HTTPException(status_code=403, detail="Auditor access required")
    return user


# ── TENANT ISOLATION FILTER ──────────────────────────────────────────────────

def tenant_filter(query, model, current_user: CurrentUser):
    """
    Apply tenant isolation to any SQLAlchemy query.
    Admin can optionally see cross-tenant; all others are strictly isolated.
    """
    if hasattr(model, "tenant_id"):
        return query.where(model.tenant_id == current_user.tenant_id)
    return query


# ── AUDIT LOGGING ────────────────────────────────────────────────────────────

async def log_security_event(
    db: AsyncSession,
    event_type: str,
    result: str = "success",
    user_id: Optional[uuid.UUID] = None,
    tenant_id: Optional[uuid.UUID] = None,
    user_email: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    action: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[dict] = None,
):
    """Write an immutable security audit log entry."""
    entry = SecurityAuditLog(
        tenant_id=tenant_id,
        user_id=user_id,
        user_email=user_email,
        event_type=event_type,
        resource_type=resource_type,
        resource_id=resource_id,
        action=action,
        result=result,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
    )
    db.add(entry)
    await db.flush()


# ── AUTH SERVICE ─────────────────────────────────────────────────────────────

class AuthService:
    """Handles login, registration, password management, and session tracking."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def authenticate(
        self, email: str, password: str, ip_address: str = "", user_agent: str = ""
    ) -> dict:
        """Authenticate user and return JWT + session info."""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(password, user.password_hash):
            if user:
                user.failed_login_attempts += 1
                # Lock after 5 failed attempts for 15 minutes
                if user.failed_login_attempts >= 5:
                    user.locked_until = datetime.utcnow() + timedelta(minutes=15)
                await self.db.flush()

            await log_security_event(
                self.db, "login_failed", result="denied",
                user_email=email, ip_address=ip_address, user_agent=user_agent,
            )
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not user.is_active:
            raise HTTPException(status_code=403, detail="Account deactivated")

        if user.locked_until and user.locked_until > datetime.utcnow():
            raise HTTPException(
                status_code=403,
                detail=f"Account locked until {user.locked_until.isoformat()}",
            )

        # Reset failed attempts on success
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.utcnow()
        user.last_login_ip = ip_address

        # Create token
        token = create_access_token(
            user_id=str(user.id),
            tenant_id=str(user.tenant_id),
            role=user.role.value,
        )

        # Track session
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        session = UserSession(
            user_id=user.id,
            tenant_id=user.tenant_id,
            token_hash=token_hash,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        self.db.add(session)

        await log_security_event(
            self.db, "login_success", user_id=user.id,
            tenant_id=user.tenant_id, user_email=email,
            ip_address=ip_address, user_agent=user_agent,
        )

        await self.db.flush()

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role.value,
                "tenant_id": str(user.tenant_id),
                "mfa_enabled": user.mfa_enabled,
            },
        }

    async def register_user(
        self,
        tenant_id: uuid.UUID,
        email: str,
        full_name: str,
        password: str,
        role: UserRole = UserRole.VIEWER,
        assigned_building_ids: Optional[list] = None,
    ) -> User:
        """Register a new user within a tenant."""
        # Check tenant limits
        result = await self.db.execute(select(Tenant).where(Tenant.id == tenant_id))
        tenant = result.scalar_one_or_none()
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")

        user_count_result = await self.db.execute(
            select(User).where(User.tenant_id == tenant_id)
        )
        current_users = len(user_count_result.scalars().all())
        if current_users >= tenant.max_users:
            raise HTTPException(status_code=409, detail="Tenant user limit reached")

        # Check email uniqueness
        existing = await self.db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Email already registered")

        user = User(
            tenant_id=tenant_id,
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
            assigned_building_ids=assigned_building_ids or [],
            password_changed_at=datetime.utcnow(),
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def create_tenant(
        self,
        name: str,
        slug: str,
        plan: str = "standard",
        contact_email: Optional[str] = None,
        soc2_required: bool = False,
    ) -> Tenant:
        """Create a new tenant organization."""
        tenant = Tenant(
            name=name,
            slug=slug,
            plan=plan,
            contact_email=contact_email,
            soc2_required=soc2_required,
            require_mfa=soc2_required,  # MFA required for SOC 2
        )
        self.db.add(tenant)
        await self.db.flush()
        return tenant
