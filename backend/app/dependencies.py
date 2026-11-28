from typing import Annotated

import jwt
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import User
from app.db.session import get_session


async def get_current_user(
    session: Annotated[AsyncSession, Depends(get_session)],
    session_cookie: Annotated[str | None, Cookie(alias=settings.auth_cookie_name)] = None,
) -> User:
    credentials_error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    if not session_cookie:
        raise credentials_error
    try:
        claims = jwt.decode(session_cookie, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = claims.get("sub")
        if not isinstance(user_id, str):
            raise credentials_error
    except (jwt.PyJWTError, ValueError) as exc:
        raise credentials_error from exc
    user = await session.get(User, user_id)
    if not user:
        raise credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
