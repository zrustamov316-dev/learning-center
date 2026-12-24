from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from .db import get_db
from .models import RefreshToken, Role, User
from .schemas import LoginRequest, PasswordChangeRequest, RefreshRequest, TokenResponse
from .security import (
    REFRESH_TTL_DAYS,
    JWT_SECRET,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)

router = APIRouter(prefix="/api/v1")

# In-memory fallback; production deployments should use shared Redis.
login_attempts: dict[str, list[datetime]] = {}
LOGIN_LIMIT = 5
LOGIN_WINDOW = timedelta(minutes=15)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def roles_for(user: User) -> list[str]:
    return [role.code for role in user.roles]


def issue_refresh(db: Session, user_id: int) -> tuple[str, RefreshToken]:
    token = create_refresh_token()
    row = RefreshToken(
        user_id=user_id,
        token_hash=hash_refresh_token(token),
        expires_at=utcnow() + timedelta(days=REFRESH_TTL_DAYS),
    )
    db.add(row)
    db.flush()
    return token, row


def check_login_limit(request: Request, email: str):
    key = f"{request.client.host if request.client else 'unknown'}:{email.lower()}"
    now = utcnow()
    attempts = [value for value in login_attempts.get(key, []) if now - value < LOGIN_WINDOW]
    if len(attempts) >= LOGIN_LIMIT:
        raise HTTPException(status_code=429, detail="Too many login attempts")
    attempts.append(now)
    login_attempts[key] = attempts


def clear_login_limit(request: Request, email: str):
    key = f"{request.client.host if request.client else 'unknown'}:{email.lower()}"
    login_attempts.pop(key, None)


def bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    return authorization[7:]


def current_user(token: str = Depends(bearer_token), db: Session = Depends(get_db)) -> User:
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token")
        user = db.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User inactive or unavailable")
    return user


def require_roles(*required: str):
    def dependency(user: User = Depends(current_user)):
        if not set(required).intersection(roles_for(user)):
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user

    return dependency


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_login_limit(request, payload.email)
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User is inactive")
    clear_login_limit(request, payload.email)
    roles = roles_for(user)
    refresh_token, _ = issue_refresh(db, user.id)
    db.commit()
    return TokenResponse(
        access_token=create_access_token(user.id, roles),
        refresh_token=refresh_token,
    )


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    token_hash = hash_refresh_token(payload.refresh_token)
    row = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if not row or row.revoked_at is not None or row.expires_at <= utcnow():
        raise HTTPException(status_code=401, detail="Refresh token is invalid or revoked")
    user = db.get(User, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User unavailable")

    row.revoked_at = utcnow()
    new_refresh, new_row = issue_refresh(db, user.id)
    row.replaced_by_token_id = new_row.id
    db.flush()
    row.replaced_by_token_id = new_row.id
    db.commit()
    return TokenResponse(
        access_token=create_access_token(user.id, roles_for(user)),
        refresh_token=new_refresh,
    )


@router.post("/auth/logout", status_code=204)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    row = db.query(RefreshToken).filter(
        RefreshToken.token_hash == hash_refresh_token(payload.refresh_token)
    ).first()
    if row and row.revoked_at is None:
        row.revoked_at = utcnow()
        db.commit()
    return None


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "roles": roles_for(user),
    }


@router.post("/password/change")
def change_password(payload: PasswordChangeRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id,
        RefreshToken.revoked_at.is_(None),
    ).update({"revoked_at": utcnow()})
    db.commit()
    return {"status": "ok"}


@router.get("/protected")
def protected(user: User = Depends(current_user)):
    return {"status": "ok", "user_id": user.id}


@router.get("/admin-only")
def admin_only(user: User = Depends(require_roles("admin"))):
    return {"status": "ok", "user_id": user.id}
