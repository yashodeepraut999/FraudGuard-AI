from datetime import timedelta

import jwt
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.core.config import DEMO, SECRET
from backend.app.database.session import hasher, session
from backend.app.models.tables import Audit, User, now

bearer = HTTPBearer(auto_error=False)


def issue(username, role):
    token = jwt.encode(
        dict(sub=username, role=role, exp=now() + timedelta(hours=4)),
        SECRET,
        algorithm="HS256",
    )
    return dict(token=token, username=username, role=role)


def login(body, s):
    user = s.get(User, body.username)
    try:
        if user and hasher.verify(user.password_hash, body.password):
            s.add(Audit(actor=user.username, action="login", detail={}))
            s.commit()
            return issue(user.username, user.role)
    except VerificationError:
        pass
    raise HTTPException(401, "Invalid credentials")


def current(token: HTTPAuthorizationCredentials = Depends(bearer), s=Depends(session)):
    try:
        if token:
            claims = jwt.decode(
                token.credentials,
                SECRET,
                algorithms=["HS256"],
                options={"require": ["exp", "sub", "role"]},
            )
            if DEMO and claims["role"] == "demo" and claims["sub"] == "guest":
                return claims
            u = s.get(User, claims["sub"])
            if u and u.role == claims["role"]:
                return claims
    except jwt.InvalidTokenError:
        pass
    raise HTTPException(401, "Sign in again")


def admin(user=Depends(current)):
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    return user
