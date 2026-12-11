from datetime import datetime, timedelta, timezone

import pytest

from bot import access, db
from bot.config import config


@pytest.mark.asyncio
async def test_init_db_creates_parent_dir(temp_db):
    assert temp_db.exists()


@pytest.mark.asyncio
async def test_user_and_language_flow(temp_db):
    await access.get_user(42, "Abebe", "abebe")
    assert await access.get_lang(42) == "am"
    await access.set_lang(42, "en")
    assert await access.get_lang(42) == "en"


@pytest.mark.asyncio
async def test_grant_access_extends_and_checks_expiry(temp_db, monkeypatch):
    monkeypatch.setattr(config, "access_days", 30)
    await access.get_user(7)
    assert await access.has_access(7) is False

    # Naive past timestamp should be treated as expired
    past = (datetime.now(timezone.utc) - timedelta(days=1)).replace(tzinfo=None).isoformat()
    await db.execute("UPDATE users SET paid_until=? WHERE user_id=?", (past, 7))
    assert await access.has_access(7) is False

    first_until = await access.grant_access(7)
    assert await access.has_access(7) is True

    second_until = await access.grant_access(7)
    assert second_until >= first_until + timedelta(days=29)


@pytest.mark.asyncio
async def test_daily_quota_and_progress_summary(temp_db, monkeypatch):
    monkeypatch.setattr(config, "daily_free_limit", 2)
    await access.get_user(9)
    assert await access.can_answer_free(9) is True

    await db.execute(
        "INSERT INTO answers(user_id, question_id, category, correct) VALUES(?,?,?,?)",
        (9, "Q001", "road_signs", 0),
    )
    await db.execute(
        "INSERT INTO answers(user_id, question_id, category, correct) VALUES(?,?,?,?)",
        (9, "Q002", "road_signs", 0),
    )
    assert await access.today_usage(9) == 2
    assert await access.can_answer_free(9) is False

    # Paid access overrides daily limit
    await access.grant_access(9)
    assert await access.can_answer_free(9) is True

    summary_en = await access.progress_summary(9, "en")
    assert summary_en["answers"] == 2
    assert summary_en["acc"] == 0
    assert "Road Signs" in summary_en["weak"]
