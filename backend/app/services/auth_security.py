from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

from app.core.config import settings

TOKEN_TTL_SECONDS = settings.access_token_ttl_seconds
SECRET_KEY = settings.secret_key

def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

def hash_password(password: str) -> str:
    if len(password) < 10 or len(password) > 128:
        raise ValueError("Password must be 10–128 characters long.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"pbkdf2_sha256$310000${_b64(salt)}${_b64(digest)}"

def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, rounds, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), _unb64(salt), int(rounds))
        return hmac.compare_digest(actual, _unb64(expected))
    except (ValueError, TypeError):
        return False

def create_access_token(user_id: int, role: str) -> str:
    if len(SECRET_KEY) < 32 or "replace-with-a-random-secret" in SECRET_KEY:
        raise RuntimeError("SECRET_KEY must be set to a random value of at least 32 characters.")
    payload = {"sub": str(user_id), "role": role, "exp": int(time.time()) + TOKEN_TTL_SECONDS}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    signature = _b64(hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{signature}"

def decode_access_token(token: str) -> dict | None:
    try:
        body, signature = token.split(".", 1)
        expected = _b64(hmac.new(SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(_unb64(body))
        if int(payload.get("exp", 0)) <= int(time.time()):
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError):
        return None

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database.connection import get_db


def identity_user_id(identity: object) -> int | None:
    if not isinstance(identity, dict):
        return None
    subject = identity.get("sub")
    if isinstance(subject, bool) or not isinstance(subject, (int, str)):
        return None
    if isinstance(subject, str) and not subject.isdecimal():
        return None
    try:
        user_id = int(subject)
    except (TypeError, ValueError):
        return None
    return user_id if user_id > 0 else None


def require_roles(*allowed_roles: str):
    def dependency(request: Request, db: Session = Depends(get_db)):
        if getattr(request.app.state, "auth_disabled", False):
            return getattr(
                request.app.state,
                "test_identity",
                {"sub": "test", "role": "admin"},
            )
        identity = getattr(request.state, "identity", None)
        user_id = identity_user_id(identity)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Authentication required.")
        from app.database.models import User
        user = db.get(User, user_id)
        if user is None or not user.is_active:
            raise HTTPException(status_code=401, detail="Account is unavailable.")
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Your role is not permitted to perform this action.")
        return {"sub": str(user.id), "role": user.role}
    return dependency
