import bcrypt

from app import db


def add_user(username: str, password: str = "secret1", role: str = "user", status: str = "approved",
             name: str = "") -> int:
    """테스트용 사용자를 DB에 바로 넣는다 (빠르게: bcrypt 비용 4)."""
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode()
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, name, password_hash, role, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (username, name or username, pw_hash, role, status, db.now_text()),
        )
        return cur.lastrowid


def login(client, username: str, password: str = "secret1"):
    return client.post("/api/login", json={"username": username, "password": password})
