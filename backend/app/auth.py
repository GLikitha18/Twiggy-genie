import hashlib
import hmac
import os
import secrets
from uuid import uuid4
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app import config
from backend.app.database import get_db
from backend.app.models import RevokedToken, User


TOKEN_SECRET = os.getenv("TOKEN_SECRET", "local-dev-secret-change-before-deploy")
TOKEN_ALGORITHM = "HS256"
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = stored_hash.split("$", 2)
        if algorithm != "scrypt":
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + timedelta(hours=12), "jti": str(uuid4())},
        TOKEN_SECRET,
        algorithm=TOKEN_ALGORITHM,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="A valid bearer token is required.")
    try:
        payload = jwt.decode(credentials.credentials, TOKEN_SECRET, algorithms=[TOKEN_ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="The bearer token is invalid or expired.")
    if db.get(RevokedToken, payload.get("jti")) is not None:
        raise HTTPException(status_code=401, detail="This bearer token has been logged out.")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="The token user no longer exists.")
    return user
