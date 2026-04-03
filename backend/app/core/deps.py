from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import TokenDecodeError, TokenExpiredError, decode_token
from app.models.auth import CompanyUser, User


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
            detail="Oturum suresi doldu. Lutfen tekrar giris yapin.",
        ) from exc
    except TokenDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gecersiz erisim belirteci",
        ) from exc

    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Gecersiz erisim belirteci")

    user = db.scalar(select(User).where(User.email == payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kullanici bulunamadi")
    return user


def get_current_company_user(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompanyUser:
    company_user = db.scalar(
        select(CompanyUser).where(CompanyUser.user_id == user.id, CompanyUser.is_active.is_(True))
    )
    if not company_user:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Sirket uyeligi bulunamadi")
    return company_user
