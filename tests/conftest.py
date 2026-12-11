from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio

from bot import db, quiz
from bot.config import config


@pytest_asyncio.fixture
async def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "nested" / "test.db"
    monkeypatch.setattr(config, "db_path", str(db_file))
    quiz.SESSIONS.clear()
    await db.init_db()
    yield db_file
    quiz.SESSIONS.clear()


def make_message(user_id: int = 1001, text: str = "", full_name: str = "Test User"):
    msg = AsyncMock()
    msg.from_user = SimpleNamespace(id=user_id, full_name=full_name, username="testuser")
    msg.text = text
    msg.photo = []
    msg.bot = AsyncMock()
    msg.answer = AsyncMock()
    msg.answer_photo = AsyncMock()
    msg.edit_text = AsyncMock()
    msg.edit_caption = AsyncMock()
    msg.edit_reply_markup = AsyncMock()
    return msg


def make_callback(data: str, user_id: int = 1001, full_name: str = "Test User", has_photo: bool = False):
    cb = AsyncMock()
    cb.data = data
    cb.from_user = SimpleNamespace(id=user_id, full_name=full_name, username="testuser")
    cb.bot = AsyncMock()
    cb.answer = AsyncMock()
    cb.message = make_message(user_id=user_id, full_name=full_name)
    if has_photo:
        cb.message.photo = [SimpleNamespace(file_id="file123")]
    return cb
