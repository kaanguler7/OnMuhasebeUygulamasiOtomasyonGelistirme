from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_company_user, get_current_user
from app.core.security import (
    TokenDecodeError,
    TokenExpiredError,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.models.auth import CompanyUser, User
from app.models.reference import Role
from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair, UserOut
from app.services.audit import record_audit_log


router = APIRouter()


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenPair:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-posta veya şifre hatalı")

    company_user = db.scalar(select(CompanyUser).where(CompanyUser.user_id == user.id).limit(1))
    record_audit_log(
        db,
        user_id=user.id,
        company_id=company_user.company_id if company_user else None,
        entity_name="auth",
        entity_id=user.id,
        action_code="login",
        after={"email": user.email, "company_id": company_user.company_id if company_user else None},
    )
    db.commit()
    return TokenPair(
        access_token=create_access_token(user.email),
        refresh_token=create_refresh_token(user.email),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenPair:
    try:
        token_data = decode_token(payload.refresh_token)
    except TokenExpiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yenileme oturumu süresi doldu. Lütfen tekrar giriş yapın.",
        ) from exc
    except TokenDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz yenileme belirteci",
        ) from exc

    if token_data.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Geçersiz yenileme belirteci")

    user = db.scalar(select(User).where(User.email == token_data["sub"]))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı bulunamadı")
    company_user = db.scalar(select(CompanyUser).where(CompanyUser.user_id == user.id).limit(1))

    record_audit_log(
        db,
        user_id=user.id,
        company_id=company_user.company_id if company_user else None,
        entity_name="auth",
        entity_id=user.id,
        action_code="refresh_token",
        after={"email": user.email},
    )
    db.commit()
    return TokenPair(
        access_token=create_access_token(user.email),
        refresh_token=create_refresh_token(user.email),
    )


@router.get("/me", response_model=UserOut)
def me(
    user: User = Depends(get_current_user),
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> UserOut:
    role = db.get(Role, company_user.role_id)
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        company_id=company_user.company_id,
        role_code=role.code if role else "operator",
        role_name=role.name if role else "OperatÃ¶r",
    )
