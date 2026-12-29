"""관리자 계정을 만든다 (처음 한 번). 서명용 비밀값(SECRET_KEY)도 없으면 backend/.env에 만든다.

실행: backend 폴더에서  .venv\\Scripts\\python scripts\\create_admin.py
비밀번호는 bcrypt 해시로만 DB에 저장된다.
"""

import getpass
import secrets
import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
ENV_PATH = BACKEND_DIR / ".env"


def ensure_secret_key() -> None:
    values: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip()
    if values.get("SECRET_KEY"):
        return
    values["SECRET_KEY"] = secrets.token_urlsafe(32)
    ENV_PATH.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    print(f"SECRET_KEY를 만들었어요: {ENV_PATH}")


def main() -> None:
    ensure_secret_key()
    from app import auth, db  # .env를 만든 뒤에 불러온다

    db.init_db()
    username = input("관리자 아이디: ").strip()
    if not auth.USERNAME_RE.match(username):
        print("아이디는 2~20글자 한글, 영어, 숫자로 해 주세요.")
        return
    pw = getpass.getpass("비밀번호: ")
    if len(pw) < auth.MIN_PASSWORD:
        print(f"비밀번호는 {auth.MIN_PASSWORD}글자 이상으로 해 주세요.")
        return
    if pw != getpass.getpass("한 번 더: "):
        print("두 번 입력한 비밀번호가 달라요.")
        return

    with db.connect() as conn:
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash, role, status, created_at)"
                " VALUES (?, ?, 'admin', 'approved', ?)",
                (username, auth.hash_password(pw), db.now_text()),
            )
        except sqlite3.IntegrityError:
            print("이미 있는 아이디예요.")
            return
    print(f"관리자 '{username}'을 만들었어요. 이제 이 아이디로 로그인하세요.")


if __name__ == "__main__":
    main()
