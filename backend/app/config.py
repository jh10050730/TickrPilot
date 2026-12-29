"""설정값. 비밀값은 backend/.env에서 읽는다."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

APP_PASSWORD_HASH = os.getenv("APP_PASSWORD_HASH", "")
SECRET_KEY = os.getenv("SECRET_KEY", "")
DB_PATH = os.getenv("DB_PATH", str(BACKEND_DIR / "data" / "ticker.db"))
# 배포해서 https로 쓸 때만 true로 바꾼다
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

SESSION_COOKIE = "session"
SESSION_MAX_AGE = 30 * 24 * 60 * 60  # 로그인 유지 30일
MAX_FAILED_LOGINS = 5  # 이만큼 틀리면
LOCKOUT_SECONDS = 10 * 60  # 10분 잠금
