"""가족 공용 비밀번호를 정한다. 비밀번호는 해시로 바꿔 backend/.env에 저장한다.

실행: backend 폴더에서  .venv\\Scripts\\python scripts\\set_password.py
"""

import getpass
import secrets
from pathlib import Path

import bcrypt

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def read_env() -> dict[str, str]:
    values = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip()
    return values


def main():
    pw = getpass.getpass("새 비밀번호: ")
    if len(pw) < 4:
        print("비밀번호는 4글자 이상으로 해 주세요.")
        return
    if pw != getpass.getpass("한 번 더: "):
        print("두 번 입력한 비밀번호가 달라요.")
        return

    values = read_env()
    values["APP_PASSWORD_HASH"] = "'" + bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode() + "'"
    if not values.get("SECRET_KEY"):
        values["SECRET_KEY"] = secrets.token_urlsafe(32)

    ENV_PATH.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    print(f"저장했어요: {ENV_PATH}")
    print("서버를 다시 켜면 새 비밀번호가 적용돼요.")


if __name__ == "__main__":
    main()
