"""Authentication & User Management API routes."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.auth import User, UserRole, Tenant, SecurityAuditLog
from app.services.auth import (
    AuthService, get_current_user, require_admin, CurrentUser, log_security_event,
)

router = APIRouter()


# ── REQUEST MODELS ───────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterUserRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    role: UserRole = UserRole.VIEWER
    assigned_building_ids: Optional[list[str]] = None


class CreateTenantRequest(BaseModel):
    name: str
    slug: str
    plan: str = "standard"
    contact_email: Optional[str] = None
    soc2_required: bool = False


class UpdateUserRoleRequest(BaseModel):
    role: UserRole
    assigned_building_ids: Optional[list[str]] = None


# ── AUTH ENDPOINTS ───────────────────────────────────────────────────────────

@router.post("/login")
async def login(
    data: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate and receive a JWT token."""
    svc = AuthService(db)
    return await svc.authenticate(
        email=data.email,
        password=data.password,
        ip_address=request.client.host if request.client else "",
        user_agent=request.headers.get("user-agent", ""),
    )


@router.get("/me")
async def get_me(user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get current user profile and permissions."""
    result = await db.execute(select(User).where(User.id == user.user_id))
    db_user = result.scalar_one()
    result = await db.execute(select(Tenant).where(Tenant.id == user.tenant_id))
    tenant = result.scalar_one()

    from app.models.auth import ROLE_PERMISSIONS
    return {
        "id": str(db_user.id),
        "email": db_user.email,
        "full_name": db_user.full_name,
        "role": db_user.role.value,
        "tenant": {
            "id": str(tenant.id),
            "name": tenant.name,
            "plan": tenant.plan,
        },
        "permissions": ROLE_PERMISSIONS.get(db_user.role, {}),
        "mfa_enabled": db_user.mfa_enabled,
        "assigned_buildings": db_user.assigned_building_ids or [],
    }


# ── USER MANAGEMENT (Admin only) ────────────────────────────────────────────

@router.post("/users")
async def create_user(
    data: RegisterUserRequest,
    admin: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new user in the admin's tenant."""
    svc = AuthService(db)
    building_ids = [uuid.UUID(b) for b in (data.assigned_building_ids or [])]
    user = await svc.register_user(
        tenant_id=admin.tenant_id,
        email=data.email,
        full_name=data.full_name,
        password=data.password,
        role=data.role,
        assigned_building_ids=building_ids,
    )
    await log_security_event(
        db, "user_created", user_id=admin.user_id, tenant_id=admin.tenant_id,
        resource_type="user", resource_id=str(user.id),
        details={"email": data.email, "role": data.role.value},
    )
    return {"id": str(user.id), "email": user.email, "role": user.role.value}


@router.get("/users")
async def list_users(
    admin: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users in the tenant."""
    result = await db.execute(
        select(User).where(User.tenant_id == admin.tenant_id).order_by(User.created_at)
    )
    users = result.scalars().all()
    return [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.value,
            "is_active": u.is_active,
            "last_login": u.last_login_at.isoformat() if u.last_login_at else None,
            "mfa_enabled": u.mfa_enabled,
        }
        for u in users
    ]


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: uuid.UUID,
    data: UpdateUserRoleRequest,
    admin: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update a user's role and building assignments."""
    result = await db.execute(
        select(User).where(User.id == user_id, User.tenant_id == admin.tenant_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    old_role = user.role.value
    user.role = data.role
    if data.assigned_building_ids is not None:
        user.assigned_building_ids = data.assigned_building_ids

    await log_security_event(
        db, "user_role_changed", user_id=admin.user_id, tenant_id=admin.tenant_id,
        resource_type="user", resource_id=str(user_id),
        details={"old_role": old_role, "new_role": data.role.value},
    )

    await db.flush()
    return {"status": "updated", "role": data.role.value}


@router.delete("/users/{user_id}")
async def deactivate_user(
    user_id: uuid.UUID,
    admin: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a user (soft delete)."""
    result = await db.execute(
        select(User).where(User.id == user_id, User.tenant_id == admin.tenant_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    await db.flush()
    return {"status": "deactivated"}


# ── TENANT MANAGEMENT ────────────────────────────────────────────────────────

@router.post("/tenants")
async def create_tenant(
    data: CreateTenantRequest,
    admin: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new tenant organization (platform admin only)."""
    svc = AuthService(db)
    tenant = await svc.create_tenant(
        name=data.name,
        slug=data.slug,
        plan=data.plan,
        contact_email=data.contact_email,
        soc2_required=data.soc2_required,
    )
    return {"id": str(tenant.id), "name": tenant.name, "slug": tenant.slug, "plan": tenant.plan}


# ── AUDIT LOG ────────────────────────────────────────────────────────────────

@router.get("/audit-log")
async def get_audit_log(
    limit: int = 50,
    event_type: Optional[str] = None,
    admin: CurrentUser = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get security audit log entries for the tenant."""
    query = select(SecurityAuditLog).where(
        SecurityAuditLog.tenant_id == admin.tenant_id
    )
    if event_type:
        query = query.where(SecurityAuditLog.event_type == event_type)
    query = query.order_by(SecurityAuditLog.timestamp.desc()).limit(limit)

    result = await db.execute(query)
    entries = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "event_type": e.event_type,
            "user_email": e.user_email,
            "resource_type": e.resource_type,
            "action": e.action,
            "result": e.result,
            "ip_address": e.ip_address,
            "timestamp": e.timestamp.isoformat(),
            "details": e.details,
        }
        for e in entries
    ]
