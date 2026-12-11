import aiosqlite

from bot.config import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id      INTEGER PRIMARY KEY,
    full_name    TEXT DEFAULT '',
    username     TEXT DEFAULT '',
    language     TEXT DEFAULT 'am',
    referred_by  TEXT DEFAULT '',
    joined_at    TEXT DEFAULT (datetime('now')),
    paid_until   TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS answers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    question_id TEXT NOT NULL,
    category    TEXT NOT NULL,
    correct     INTEGER NOT NULL,
    answered_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_answers_user ON answers(user_id, answered_at);
CREATE INDEX IF NOT EXISTS idx_answers_user_cat ON answers(user_id, category);

CREATE TABLE IF NOT EXISTS mock_exams (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    score       INTEGER NOT NULL,
    total       INTEGER NOT NULL,
    passed      INTEGER NOT NULL,
    taken_at    TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_mock_user ON mock_exams(user_id);

CREATE TABLE IF NOT EXISTS payments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    method      TEXT DEFAULT '',
    status      TEXT DEFAULT 'pending',
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS referrals (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    school_code    TEXT NOT NULL,
    student_id     INTEGER NOT NULL,
    commission     INTEGER NOT NULL,
    created_at     TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_ref_code ON referrals(school_code);

CREATE TABLE IF NOT EXISTS schools (
    code     TEXT PRIMARY KEY,
    name     TEXT NOT NULL,
    paid_out REAL DEFAULT 0
);
"""


async def init_db() -> None:
    async with aiosqlite.connect(config.db_path) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def fetch_all(query: str, params: tuple = ()) -> list[tuple]:
    async with aiosqlite.connect(config.db_path) as db:
        rows = await db.execute_fetchall(query, params)
    return rows


async def fetch_one(query: str, params: tuple = ()) -> tuple | None:
    async with aiosqlite.connect(config.db_path) as db:
        rows = await db.execute_fetchall(query, params)
    return rows[0] if rows else None


async def execute(query: str, params: tuple = ()) -> None:
    async with aiosqlite.connect(config.db_path) as db:
        await db.execute(query, params)
        await db.commit()
