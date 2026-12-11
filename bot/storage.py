import json
from typing import Any, Mapping

from aiogram.fsm.storage.base import BaseStorage, StateType, StorageKey

from bot import db


def _key_str(key: StorageKey) -> str:
    return f"{key.bot_id}:{key.chat_id}:{key.user_id}:{key.thread_id or ''}:{key.business_connection_id or ''}:{key.destiny}"


class SQLiteStorage(BaseStorage):
    """Persistent SQLite-backed FSM storage for aiogram."""

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        raw_state = state.state if hasattr(state, "state") else state
        k = _key_str(key)
        await db.execute(
            """
            INSERT INTO fsm_states(key, state, data, updated_at)
            VALUES(?, ?, '{}', datetime('now'))
            ON CONFLICT(key) DO UPDATE SET state=excluded.state, updated_at=datetime('now')
            """,
            (k, raw_state),
        )

    async def get_state(self, key: StorageKey) -> str | None:
        row = await db.fetch_one("SELECT state FROM fsm_states WHERE key=?", (_key_str(key),))
        return row[0] if row else None

    async def set_data(self, key: StorageKey, data: Mapping[str, Any]) -> None:
        payload = json.dumps(dict(data))
        k = _key_str(key)
        await db.execute(
            """
            INSERT INTO fsm_states(key, state, data, updated_at)
            VALUES(?, NULL, ?, datetime('now'))
            ON CONFLICT(key) DO UPDATE SET data=excluded.data, updated_at=datetime('now')
            """,
            (k, payload),
        )

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        row = await db.fetch_one("SELECT data FROM fsm_states WHERE key=?", (_key_str(key),))
        if not row or not row[0]:
            return {}
        return json.loads(row[0])

    async def close(self) -> None:
        return None
