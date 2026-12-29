"""가족 공용 비밀번호 확인과 로그인 유지."""

import time

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from itsdangerous import BadSignature, SignatureExpired, TimestampSigner
from pydantic import BaseModel

from . import config

router = APIRouter(prefix="/api", tags=["auth"])

# 틀린 횟수 기록 (서버를 다시 켜면 초기화된다): ip -> (틀린 횟수, 잠금 끝나는 시각)
_failed: dict[str, tuple[int, float]] = {}


def _signer() -> TimestampSigner:
    if not config.SECRET_KEY:
        raise HTTPException(500, "서버 설정이 끝나지 않았어요 (SECRET_KEY 없음)")
    return TimestampSigner(config.SECRET_KEY)


def check_password(password: str) -> bool:
    if not config.APP_PASSWORD_HASH:
        raise HTTPException(500, "서버 설정이 끝나지 않았어요 (비밀번호 없음)")
    return bcrypt.checkpw(password.encode(), config.APP_PASSWORD_HASH.encode())


def is_logged_in(request: Request) -> bool:
    token = request.cookies.get(config.SESSION_COOKIE)
    if not token:
        return False
    try:
        _signer().unsign(token, max_age=config.SESSION_MAX_AGE)
        return True
    except (BadSignature, SignatureExpired):
        return False


def require_login(request: Request) -> None:
    """데이터 API 앞에 붙이는 문지기. 로그인 안 했으면 401."""
    if not is_logged_in(request):
        raise HTTPException(401, "로그인이 필요해요")


class LoginBody(BaseModel):
    password: str


@router.post("/login")
def login(body: LoginBody, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    count, locked_until = _failed.get(ip, (0, 0.0))

    if locked_until > now:
        minutes = int((locked_until - now) // 60) + 1
        raise HTTPException(429, f"비밀번호를 여러 번 틀렸어요. {minutes}분 뒤에 다시 해 주세요")

    if not check_password(body.password):
        count += 1
        if count >= config.MAX_FAILED_LOGINS:
            _failed[ip] = (0, now + config.LOCKOUT_SECONDS)
            raise HTTPException(429, "비밀번호를 여러 번 틀렸어요. 10분 뒤에 다시 해 주세요")
        _failed[ip] = (count, 0.0)
        raise HTTPException(401, "비밀번호가 맞지 않아요")

    _failed.pop(ip, None)
    token = _signer().sign(b"family").decode()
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


@router.get("/me", dependencies=[Depends(require_login)])
def me():
    return {"logged_in": True}
