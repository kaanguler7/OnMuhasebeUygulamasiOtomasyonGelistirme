from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import TokenDecodeError, TokenExpiredError, decode_token
from app.models.auth import CompanyUser, User
from app.models.reference import Role


bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    try:
        payload = decode_token(credentials.credentials)
    except TokenExpiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Oturum süresi doldu. Lütfen tekrar giriş yapın.",
        ) from exc
    except TokenDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz erişim belirteci",
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Geçersiz erişim belirteci")

    user = db.scalar(select(User).where(User.email == payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanıcı bulunamadı")
    return user


def get_current_company_user(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyUser:
    company_user = db.scalar(
        select(CompanyUser).where(CompanyUser.user_id == user.id, CompanyUser.is_active.is_(True))
    )
    if not company_user:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Şirket üyeliği bulunamadı")
    return company_user


def get_current_admin_company_user(
    company_user: CompanyUser = Depends(get_current_company_user),
    db: Session = Depends(get_db),
) -> CompanyUser:
    role = db.scalar(select(Role).where(Role.id == company_user.role_id))
    if not role or role.code != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu işlem admin yetkisi gerektirir")
    return company_user
