from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import User
from app.db.session import get_session
from app.dependencies import CurrentUser
from app.schemas import LoginRequest, RegisterRequest, UserResponse

router = APIRouter()
password_hash = PasswordHash.recommended()


def create_access_token(user_id: str) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub": user_id, "exp": expires_at}, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(settings.auth_cookie_name, token, httponly=True, secure=settings.cookie_secure, samesite="lax", max_age=settings.access_token_minutes * 60, path="/")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, response: Response, session: AsyncSession = Depends(get_session)) -> UserResponse:
    email = payload.email.strip().lower()
    existing = await session.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(email=email, name=payload.name.strip(), password_hash=password_hash.hash(payload.password))
    session.add(user)
    await session.commit()
    set_session_cookie(response, create_access_token(user.id))
    return UserResponse(id=user.id, email=user.email, name=user.name)


@router.post("/login", response_model=UserResponse)
async def login(payload: LoginRequest, response: Response, session: AsyncSession = Depends(get_session)) -> UserResponse:
    user = await session.scalar(select(User).where(User.email == payload.email.strip().lower()))
    if not user or not password_hash.verify(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    set_session_cookie(response, create_access_token(user.id))
    return UserResponse(id=user.id, email=user.email, name=user.name)


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(settings.auth_cookie_name, path="/")
    return {"status": "logged_out"}


@router.get("/me", response_model=UserResponse)
async def me(current_user: CurrentUser) -> UserResponse:
    return UserResponse(id=current_user.id, email=current_user.email, name=current_user.name)
