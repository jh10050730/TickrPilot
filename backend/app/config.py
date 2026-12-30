"""설정값. 비밀값은 backend/.env에서 읽는다."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY", "")
DB_PATH = os.getenv("DB_PATH", str(BACKEND_DIR / "data" / "ticker.db"))
# 배포해서 https로 쓸 때만 true로 바꾼다
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

SESSION_COOKIE = "session"
SESSION_MAX_AGE = 30 * 24 * 60 * 60  # 로그인 유지 30일
MAX_FAILED_LOGINS = 5  # 한 IP에서 이만큼 틀리면
MAX_FAILED_LOGINS_PER_USER = 10  # 한 아이디가 (여러 IP에서 합쳐) 이만큼 틀리면
LOCKOUT_SECONDS = 10 * 60  # 10분 잠금

# 배포용: 서버가 켜질 때 이 관리자가 없으면 만든다 (서버 창을 열 수 없는 곳에서 쓰기 위함).
# 비밀번호는 배포 서비스의 비밀 환경 변수로만 넣는다. 이미 있는 계정은 건드리지 않는다.
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_NAME = os.getenv("ADMIN_NAME", "관리자")

# 만든 화면 파일(npm run build 결과). 있으면 서버가 화면도 함께 보낸다.
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", str(BACKEND_DIR.parent / "frontend" / "dist")))
