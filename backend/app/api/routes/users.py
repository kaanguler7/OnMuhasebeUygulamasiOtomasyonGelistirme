from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin_company_user
from app.core.security import get_password_hash
from app.models.all_models import CompanyUser, Role, User
from app.schemas.user_management import CompanyUserCreate, CompanyUserOut, CompanyUserUpdate
from app.services.audit import record_audit_log


router = APIRouter()


def _serialize_company_user(membership: CompanyUser, user: User, role: Role) -> CompanyUserOut:
    return CompanyUserOut(
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        role_code=role.code,
        role_name=role.name,
        is_active=membership.is_active,
        created_at=membership.created_at,
    )


@router.get("", response_model=list[CompanyUserOut])
def list_company_users(
    company_user: CompanyUser = Depends(get_current_admin_company_user),
    db: Session = Depends(get_db),
) -> list[CompanyUserOut]:
    rows = db.execute(
        select(CompanyUser, User, Role)
        .join(User, User.id == CompanyUser.user_id)
        .join(Role, Role.id == CompanyUser.role_id)
        .where(CompanyUser.company_id == company_user.company_id)
        .order_by(User.full_name.asc())
    ).all()
    return [_serialize_company_user(membership, user, role) for membership, user, role in rows]


@router.post("", response_model=CompanyUserOut, status_code=status.HTTP_201_CREATED)
def create_company_user(
    payload: CompanyUserCreate,
    company_user: CompanyUser = Depends(get_current_admin_company_user),
    db: Session = Depends(get_db),
) -> CompanyUserOut:
    role = db.scalar(select(Role).where(Role.code == payload.role_code))
    if not role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz rol")

    user = db.scalar(select(User).where(User.email == str(payload.email)))
    if not user:
        user = User(
            full_name=payload.full_name,
            email=str(payload.email),
            password_hash=get_password_hash(payload.password),
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        existing_membership = db.scalar(
            select(CompanyUser).where(
                CompanyUser.company_id == company_user.company_id,
                CompanyUser.user_id == user.id,
            )
        )
        if existing_membership:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu e-posta adresi zaten şirkete tanımlı",
            )

    membership = CompanyUser(
        company_id=company_user.company_id,
        user_id=user.id,
        role_id=role.id,
        is_active=True,
    )
    db.add(membership)
    db.flush()
    record_audit_log(
        db,
        user_id=company_user.user_id,
        company_id=company_user.company_id,
        entity_name="user",
        entity_id=user.id,
        action_code="create_company_user",
        after={"email": user.email, "role_code": role.code},
    )
    db.commit()
    db.refresh(membership)
    db.refresh(user)
    return _serialize_company_user(membership, user, role)


@router.patch("/{user_id}", response_model=CompanyUserOut)
def update_company_user(
    user_id: int,
    payload: CompanyUserUpdate,
    company_user: CompanyUser = Depends(get_current_admin_company_user),
    db: Session = Depends(get_db),
) -> CompanyUserOut:
    membership = db.scalar(
        select(CompanyUser).where(
            CompanyUser.company_id == company_user.company_id,
            CompanyUser.user_id == user_id,
        )
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı")

    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kullanıcı bulunamadı")

    role = db.scalar(select(Role).where(Role.id == membership.role_id))
    if not role:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Rol bulunamadı")

    if user_id == company_user.user_id:
        if payload.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Kendi kullanÄ±cÄ±nÄ±zÄ± pasife alamazsÄ±nÄ±z.",
            )
        if payload.role_code and payload.role_code != "admin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Kendi admin rolÃ¼nÃ¼zÃ¼ kaldÄ±ramazsÄ±nÄ±z.",
            )

    if payload.role_code:
        next_role = db.scalar(select(Role).where(Role.code == payload.role_code))
        if not next_role:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz rol")
        membership.role_id = next_role.id
        role = next_role
    if payload.full_name:
        user.full_name = payload.full_name
    if payload.password:
        user.password_hash = get_password_hash(payload.password)
    if payload.is_active is not None:
        membership.is_active = payload.is_active
        user.is_active = payload.is_active

    record_audit_log(
        db,
        user_id=company_user.user_id,
        company_id=company_user.company_id,
        entity_name="user",
        entity_id=user.id,
        action_code="update_company_user",
        after=payload.model_dump(exclude_none=True),
    )
    db.commit()
    db.refresh(membership)
    db.refresh(user)
    return _serialize_company_user(membership, user, role)
