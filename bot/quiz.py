import html
import json
import time
from dataclasses import asdict, dataclass, field

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot import access, db
from bot.config import config
from bot.keyboards import main_menu, question_kb
from bot.questions import by_ids
from bot.texts import t

PASS_MARK = 60


@dataclass
class QuizSession:
    ids: list[str]
    mode: str  # practice | mock | review
    lang: str
    pos: int = 0
    score: int = 0
    started_at: float = field(default_factory=time.time)
    deadline: float = 0.0
    wrong_ids: list[str] = field(default_factory=list)
    answered: bool = False

    def total(self) -> int:
        return len(self.ids)

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, raw: str) -> "QuizSession":
        data = json.loads(raw)
        return cls(**data)


# user_id -> QuizSession (write-through cache backed by SQLite quiz_sessions)
SESSIONS: dict[int, QuizSession] = {}


async def save_session(user_id: int, session: QuizSession) -> None:
    SESSIONS[user_id] = session
    await db.execute(
        """
        INSERT INTO quiz_sessions(user_id, data, updated_at)
        VALUES(?, ?, datetime('now'))
        ON CONFLICT(user_id) DO UPDATE SET data=excluded.data, updated_at=datetime('now')
        """,
        (user_id, session.to_json()),
    )


async def get_session(user_id: int) -> QuizSession | None:
    if user_id in SESSIONS:
        return SESSIONS[user_id]
    row = await db.fetch_one("SELECT data FROM quiz_sessions WHERE user_id=?", (user_id,))
    if not row:
        return None
    session = QuizSession.from_json(row[0])
    SESSIONS[user_id] = session
    return session


async def clear_session(user_id: int) -> None:
    SESSIONS.pop(user_id, None)
    await db.execute("DELETE FROM quiz_sessions WHERE user_id=?", (user_id,))


def clear(chat_id: int) -> None:
    SESSIONS.pop(chat_id, None)


def _format_question_text(s: QuizSession, question_text: str) -> str:
    header = t(s.lang, "question_of", pos=s.pos + 1, total=s.total())
    text = f"<b>{html.escape(header)}</b>\n\n{html.escape(question_text)}"
    if s.mode == "mock":
        left = max(0, int(s.deadline - time.time()))
        text += f"\n\n⏱ {left // 60}:{left % 60:02d}"
    return text


async def send_question(msg: Message, s: QuizSession) -> None:
    qs = by_ids([s.ids[s.pos]])
    if not qs:
        await msg.answer(t(s.lang, "no_questions"), reply_markup=main_menu(s.lang))
        return
    q = qs[0]
    qv = q.for_lang(s.lang)
    text = _format_question_text(s, qv.question)
    kb = question_kb(qv.options, s.pos, s.total(), s.lang)
    if q.image:
        try:
            photo = FSInputFile(q.image)
            await msg.answer_photo(photo, caption=text, reply_markup=kb)
            return
        except FileNotFoundError:
            pass
    await msg.answer(text, reply_markup=kb)


async def _is_expired_mock(s: QuizSession) -> bool:
    return s.mode == "mock" and s.deadline > 0 and time.time() > s.deadline


async def handle_answer(cb: CallbackQuery, chosen: int, pos: int) -> None:
    uid = cb.from_user.id
    s = await get_session(uid)
    if not s:
        lang = await access.get_lang(uid)
        await cb.answer(t(lang, "session_expired"), show_alert=True)
        return

    if await _is_expired_mock(s):
        await cb.answer(t(s.lang, "time_up"), show_alert=True)
        await cb.message.answer(t(s.lang, "time_up"))
        await finish(cb, s)
        return

    if pos != s.pos or s.answered:
        await cb.answer(t(s.lang, "already_answered"))
        return

    if s.mode != "review" and not await access.can_answer_free(uid):
        await clear_session(uid)
        await cb.answer()
        await cb.message.answer(
            t(s.lang, "free_over", n=config.daily_free_limit, price=config.price_birr),
            reply_markup=main_menu(s.lang),
        )
        return

    qs = by_ids([s.ids[s.pos]])
    if not qs:
        await clear_session(uid)
        await cb.answer(t(s.lang, "no_questions"))
        return

    q = qs[0]
    qv = q.for_lang(s.lang)
    correct = chosen == qv.answer
    s.answered = True
    if correct:
        s.score += 1
    else:
        s.wrong_ids.append(q.id)

    if s.mode != "review":
        await db.execute(
            "INSERT INTO answers(user_id, question_id, category, correct) VALUES(?,?,?,?)",
            (uid, q.id, q.category, int(correct)),
        )
    await save_session(uid, s)

    kb = question_kb(
        qv.options,
        s.pos,
        s.total(),
        s.lang,
        show_answer=True,
        chosen=chosen,
        correct_idx=qv.answer,
    )

    if s.mode != "mock" and qv.explanation:
        base_text = _format_question_text(s, qv.question)
        exp_line = html.escape(t(s.lang, "explanation", text=qv.explanation))
        new_text = f"{base_text}\n\n<blockquote>{exp_line}</blockquote>"
        try:
            if cb.message.photo:
                await cb.message.edit_caption(caption=new_text, reply_markup=kb)
            else:
                await cb.message.edit_text(new_text, reply_markup=kb)
        except TelegramBadRequest:
            await cb.message.edit_reply_markup(reply_markup=kb)
    else:
        await cb.message.edit_reply_markup(reply_markup=kb)

    await cb.answer(
        t(s.lang, "correct") if correct else t(s.lang, "wrong", ans=qv.options[qv.answer]),
        show_alert=False,
    )


async def advance(cb: CallbackQuery, next_pos: int | None = None) -> None:
    uid = cb.from_user.id
    s = await get_session(uid)
    if not s:
        lang = await access.get_lang(uid)
        await cb.answer(t(lang, "session_expired"), show_alert=True)
        return

    if next_pos is not None and next_pos != s.pos + 1:
        await cb.answer()
        return

    if await _is_expired_mock(s):
        await cb.answer(t(s.lang, "time_up"), show_alert=True)
        await cb.message.answer(t(s.lang, "time_up"))
        await finish(cb, s)
        return

    s.pos += 1
    s.answered = False
    if s.pos >= s.total():
        await finish(cb, s)
        await cb.answer()
        return

    if s.mode != "review" and not await access.can_answer_free(uid):
        await clear_session(uid)
        await cb.answer()
        await cb.message.answer(
            t(s.lang, "free_over", n=config.daily_free_limit, price=config.price_birr),
            reply_markup=main_menu(s.lang),
        )
        return

    await save_session(uid, s)
    await send_question(cb.message, s)
    await cb.answer()


async def finish(cb: CallbackQuery, s: QuizSession) -> None:
    total = s.total()
    pct = round(s.score * 100 / total) if total else 0
    if s.mode == "mock":
        passed = pct >= PASS_MARK
        await db.execute(
            "INSERT INTO mock_exams(user_id, score, total, passed) VALUES(?,?,?,?)",
            (cb.from_user.id, s.score, total, int(passed)),
        )
        result = t(s.lang, "exam_passed") if passed else t(s.lang, "exam_failed")
    else:
        result = ""
    await clear_session(cb.from_user.id)
    summary = t(s.lang, "done", score=s.score, total=total, pct=pct) + ("\n" + result if result else "")
    await cb.message.answer(summary, reply_markup=main_menu(s.lang))
