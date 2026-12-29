"""SQLite 연결과 테이블 만들기."""

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
    status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at    TEXT NOT NULL
);

-- 전체 종목 하루 시세 (홈·검색 순위용, 한국거래소 공식 값)
CREATE TABLE IF NOT EXISTS market_quotes (
    code        TEXT PRIMARY KEY,
    close       INTEGER NOT NULL,
    change      INTEGER NOT NULL,
    change_rate REAL NOT NULL,
    volume      INTEGER NOT NULL,
    amount      INTEGER NOT NULL,
    marcap      INTEGER NOT NULL,
    as_of       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stocks (
    code       TEXT PRIMARY KEY,
    name       TEXT NOT NULL,
    market     TEXT,
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_stocks_name ON stocks(name);

CREATE TABLE IF NOT EXISTS daily_prices (
    code   TEXT NOT NULL,
    date   TEXT NOT NULL,
    open   INTEGER,
    high   INTEGER,
    low    INTEGER,
    close  INTEGER,
    volume INTEGER,
    PRIMARY KEY (code, date)
);

CREATE TABLE IF NOT EXISTS fetch_log (
    code            TEXT PRIMARY KEY,
    last_attempt_at TEXT,
    last_success_at TEXT,
    last_error      TEXT
);

CREATE TABLE IF NOT EXISTS watchlist (
    user_id  INTEGER NOT NULL REFERENCES users(id),
    code     TEXT NOT NULL,
    added_at TEXT NOT NULL,
    PRIMARY KEY (user_id, code)
);

CREATE TABLE IF NOT EXISTS holdings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    code       TEXT NOT NULL,
    buy_price  INTEGER NOT NULL CHECK (buy_price > 0),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (user_id, code)
);

-- 모의 투자 (연습용 돈)
CREATE TABLE IF NOT EXISTS mock_accounts (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id),
    cash       INTEGER NOT NULL CHECK (cash >= 0),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mock_positions (
    user_id   INTEGER NOT NULL REFERENCES users(id),
    code      TEXT NOT NULL,
    quantity  INTEGER NOT NULL CHECK (quantity > 0),
    avg_price INTEGER NOT NULL,
    PRIMARY KEY (user_id, code)
);

CREATE TABLE IF NOT EXISTS mock_trades (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id),
    code      TEXT NOT NULL,
    side      TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    price     INTEGER NOT NULL,
    quantity  INTEGER NOT NULL,
    traded_at TEXT NOT NULL,
    reason    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS auto_orders (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    code         TEXT NOT NULL,
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    target_price INTEGER NOT NULL,
    stop_price   INTEGER NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('active', 'done', 'stopped')),
    result       TEXT,
    created_at   TEXT NOT NULL,
    done_at      TEXT,
    done_price   INTEGER
);
"""

KST = timezone(timedelta(hours=9))


def now_text() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    Path(config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    # FastAPI는 한 요청 안에서도 다른 스레드로 옮겨 실행할 수 있다.
    # 연결은 요청마다 따로 만들고 동시에 공유하지 않으므로 스레드 검사를 끈다.
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _drop_old_shared_tables(conn: sqlite3.Connection) -> None:
    """TICKER 시절(가족 공용) 표에는 user_id가 없다. 사람별 표로 새로 만든다."""
    for table in ("watchlist", "holdings"):
        cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
        if cols and "user_id" not in cols:
            conn.execute(f"DROP TABLE {table}")


def _add_missing_columns(conn: sqlite3.Connection) -> None:
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
    if cols and "name" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN name TEXT NOT NULL DEFAULT ''")


def init_db() -> None:
    with connect() as conn:
        _drop_old_shared_tables(conn)
        conn.executescript(SCHEMA)
        _add_missing_columns(conn)


def get_db():
    """API 요청마다 DB 연결을 하나 열고 끝나면 닫는다."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
