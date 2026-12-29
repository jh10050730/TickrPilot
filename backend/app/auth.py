"""개인 계정: 가입 신청, 관리자 승인, 로그인 유지."""

import re
import sqlite3
import time

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from itsdangerous import BadSignature, SignatureExpired, TimestampSigner
from pydantic import BaseModel

from . import config
from .db import get_db, now_text

router = APIRouter(prefix="/api", tags=["auth"])

# 틀린 횟수 기록 (서버를 다시 켜면 초기화된다): ip -> (틀린 횟수, 잠금 끝나는 시각)
_failed: dict[str, tuple[int, float]] = {}

USERNAME_RE = re.compile(r"^[0-9A-Za-z가-힣_]{2,20}$")
MIN_PASSWORD = 6
# 없는 아이디로 로그인할 때도 같은 시간이 걸리게 하려고 쓰는 가짜 해시
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _signer() -> TimestampSigner:
    if not config.SECRET_KEY:
        raise HTTPException(500, "서버 설정이 끝나지 않았어요 (SECRET_KEY 없음)")
    return TimestampSigner(config.SECRET_KEY)


def _session_user_id(request: Request) -> int | None:
    token = request.cookies.get(config.SESSION_COOKIE)
    if not token:
        return None
    try:
        return int(_signer().unsign(token, max_age=config.SESSION_MAX_AGE).decode())
    except (BadSignature, SignatureExpired, ValueError):
        return None


def current_user(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """데이터 API 앞에 붙이는 문지기. 승인된 사용자가 아니면 401."""
    user_id = _session_user_id(request)
    row = None
    if user_id is not None:
        row = conn.execute(
            "SELECT id, username, role, status FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    if row is None or row["status"] != "approved":
        raise HTTPException(401, "로그인이 필요해요")
    return dict(row)


# 라우터 전체에 붙일 때 쓰는 이름
require_login = current_user


def require_admin(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "관리자만 할 수 있어요")
    return user


class Credentials(BaseModel):
    username: str
    password: str


@router.post("/signup", status_code=201)
def signup(body: Credentials, conn: sqlite3.Connection = Depends(get_db)):
    username = body.username.strip()
    if not USERNAME_RE.match(username):
        raise HTTPException(400, "아이디는 2~20글자 한글, 영어, 숫자로 해 주세요")
    if len(body.password) < MIN_PASSWORD:
        raise HTTPException(400, f"비밀번호는 {MIN_PASSWORD}글자 이상으로 해 주세요")
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, status, created_at)"
            " VALUES (?, ?, 'user', 'pending', ?)",
            (username, hash_password(body.password), now_text()),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "이미 있는 아이디예요")
    return {"ok": True}


@router.post("/login")
def login(body: Credentials, request: Request, response: Response,
          conn: sqlite3.Connection = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    count, locked_until = _failed.get(ip, (0, 0.0))

    if locked_until > now:
        minutes = int((locked_until - now) // 60) + 1
        raise HTTPException(429, f"비밀번호를 여러 번 틀렸어요. {minutes}분 뒤에 다시 해 주세요")

    row = conn.execute(
        "SELECT id, password_hash, status FROM users WHERE username = ?", (body.username.strip(),)
    ).fetchone()
    stored = row["password_hash"] if row else _DUMMY_HASH
    ok = bcrypt.checkpw(body.password.encode(), stored.encode())

    if not (row and ok):
        count += 1
        if count >= config.MAX_FAILED_LOGINS:
            _failed[ip] = (0, now + config.LOCKOUT_SECONDS)
            raise HTTPException(429, "비밀번호를 여러 번 틀렸어요. 10분 뒤에 다시 해 주세요")
        _failed[ip] = (count, 0.0)
        raise HTTPException(401, "아이디나 비밀번호가 맞지 않아요")

    _failed.pop(ip, None)
    if row["status"] == "pending":
        raise HTTPException(403, "관리자 승인을 기다리고 있어요")
    if row["status"] != "approved":
        raise HTTPException(403, "가입이 승인되지 않았어요")

    token = _signer().sign(str(row["id"]).encode()).decode()
    response.set_cookie(
        config.SESSION_COOKIE,
        token,
        max_age=config.SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=config.COOKIE_SECURE,
    )
    return {"ok": True}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(config.SESSION_COOKIE)
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(current_user)):
    return {"id": user["id"], "username": user["username"], "role": user["role"]}


# ---- 관리자: 가입 신청 승인 ----

@router.get("/admin/users")
def list_users(_: dict = Depends(require_admin), conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute(
        """SELECT id, username, role, status, created_at FROM users
           ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, id"""
    ).fetchall()
    return {"items": [dict(r) for r in rows]}


def _set_status(conn: sqlite3.Connection, admin: dict, user_id: int, status: str) -> dict:
    if user_id == admin["id"]:
        raise HTTPException(400, "내 계정은 바꿀 수 없어요")
    cur = conn.execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
    if cur.rowcount == 0:
        raise HTTPException(404, "없는 사용자예요")
    return {"ok": True}


@router.post("/admin/users/{user_id}/approve")
def approve(user_id: int, admin: dict = Depends(require_admin),
            conn: sqlite3.Connection = Depends(get_db)):
    return _set_status(conn, admin, user_id, "approved")


@router.post("/admin/users/{user_id}/reject")
def reject(user_id: int, admin: dict = Depends(require_admin),
           conn: sqlite3.Connection = Depends(get_db)):
    return _set_status(conn, admin, user_id, "rejected")
