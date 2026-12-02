import os
import jwt

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.security import hash_token
from app.database import get_db
from app import models


load_dotenv(Path(__file__).resolve().parent / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set. Check your .env file.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(data: dict) -> str:
    to_encode = data.copy()

    user_id = to_encode.get("sub")

    if (
        not isinstance(user_id, str)
        or not user_id.isascii()
        or not user_id.isdecimal()
        or int(user_id) <= 0
    ):
        raise ValueError("A valid user ID is required to create an access token.")

    now = datetime.now(timezone.utc)

    expire = now + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({
        "iat": now,
        "exp": expire
    })

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "exp", "iat"]
            }
        )

        user_id = payload.get("sub")

        if (
            not isinstance(user_id, str)
            or not user_id.isascii()
            or not user_id.isdecimal()
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication credentials"
            )

        try:
            user_id = int(user_id)
        except ValueError:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication credentials"
            )

        if user_id <= 0:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication credentials"
            )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    # Check whether the token has been revoked
    revoked_token = db.query(models.RevokedToken).filter(
        models.RevokedToken.token == hash_token(token)
    ).first()

    if revoked_token:
        raise HTTPException(
            status_code=401,
            detail="Token has been revoked. Please log in again."
        )

    # Find the authenticated user
    user = db.query(models.User).filter(
        models.User.id == user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user