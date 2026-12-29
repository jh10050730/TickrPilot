"""SQLite 연결과 테이블 만들기."""

import sqlite3
from pathlib import Path

from . import config

SCHEMA = """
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
    code     TEXT PRIMARY KEY,
    added_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS holdings (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    code       TEXT NOT NULL UNIQUE,
    buy_price  INTEGER NOT NULL CHECK (buy_price > 0),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    Path(config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    # FastAPI는 한 요청 안에서도 다른 스레드로 옮겨 실행할 수 있다.
    # 연결은 요청마다 따로 만들고 동시에 공유하지 않으므로 스레드 검사를 끈다.
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def get_db():
    """API 요청마다 DB 연결을 하나 열고 끝나면 닫는다."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
