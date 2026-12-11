import time

import pytest

from bot import access, db, quiz
from bot.config import config
from bot.questions import by_ids
from tests.conftest import make_callback, make_message


@pytest.mark.asyncio
async def test_session_persists_across_memory_clear(temp_db):
    session = quiz.QuizSession(ids=["Q001", "Q002"], mode="practice", lang="en")
    await quiz.save_session(101, session)
    quiz.SESSIONS.clear()

    loaded = await quiz.get_session(101)
    assert loaded is not None
    assert loaded.ids == ["Q001", "Q002"]
    assert loaded.lang == "en"


@pytest.mark.asyncio
async def test_double_tap_and_stale_pos_blocked(temp_db, monkeypatch):
    monkeypatch.setattr(config, "daily_free_limit", 10)
    await access.get_user(102)
    q = by_ids(["Q001"])[0]
    session = quiz.QuizSession(ids=["Q001", "Q002"], mode="practice", lang="en")
    await quiz.save_session(102, session)

    cb1 = make_callback("cb:answer:1:0", user_id=102)
    await quiz.handle_answer(cb1, chosen=q.en.answer, pos=0)
    assert session.score == 1
    assert session.answered is True

    # Second click on same question must not increment score or insert duplicate answer
    cb2 = make_callback("cb:answer:1:0", user_id=102)
    await quiz.handle_answer(cb2, chosen=q.en.answer, pos=0)
    assert session.score == 1

    rows = await db.fetch_all("SELECT * FROM answers WHERE user_id=?", (102,))
    assert len(rows) == 1


@pytest.mark.asyncio
async def test_free_limit_enforced_mid_session(temp_db, monkeypatch):
    monkeypatch.setattr(config, "daily_free_limit", 1)
    await access.get_user(103)
    q = by_ids(["Q001"])[0]
    session = quiz.QuizSession(ids=["Q001", "Q002"], mode="practice", lang="en")
    await quiz.save_session(103, session)

    cb1 = make_callback("cb:answer:0:0", user_id=103)
    await quiz.handle_answer(cb1, chosen=q.en.answer, pos=0)

    cb_next = make_callback("cb:next::1", user_id=103)
    await quiz.advance(cb_next, next_pos=1)

    assert await quiz.get_session(103) is None
    assert any("used up" in call.args[0] for call in cb_next.message.answer.call_args_list)


@pytest.mark.asyncio
async def test_mock_exam_deadline_enforced(temp_db):
    await access.get_user(104)
    await access.grant_access(104)
    session = quiz.QuizSession(
        ids=["Q001", "Q002"],
        mode="mock",
        lang="en",
        deadline=time.time() - 5,
    )
    await quiz.save_session(104, session)

    cb = make_callback("cb:answer:0:0", user_id=104)
    await quiz.handle_answer(cb, chosen=0, pos=0)

    assert await quiz.get_session(104) is None
    mock_rows = await db.fetch_all("SELECT score, total, passed FROM mock_exams WHERE user_id=?", (104,))
    assert len(mock_rows) == 1


@pytest.mark.asyncio
async def test_send_question_uses_selected_language(temp_db):
    q = by_ids(["Q001"])[0]
    msg = make_message(user_id=105)
    session_en = quiz.QuizSession(ids=["Q001"], mode="practice", lang="en")
    await quiz.send_question(msg, session_en)
    sent_text = msg.answer.call_args.args[0]
    assert q.en.question in sent_text
    assert q.am.question not in sent_text
