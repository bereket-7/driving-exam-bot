import time
from dataclasses import dataclass, field

from aiogram.types import CallbackQuery, Message

from bot import db
from bot.keyboards import CB, question_kb
from bot.questions import by_ids
from bot.texts import t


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

    def total(self) -> int:
        return len(self.ids)


# user_id -> QuizSession
SESSIONS: dict[int, QuizSession] = {}


async def send_question(msg: Message, s: QuizSession) -> None:
    q = by_ids([s.ids[s.pos]])[0]
    header = t(s.lang, "question_of", pos=s.pos + 1, total=s.total())
    text = f"<b>{header}</b>\n\n{q.question}"
    if s.mode == "mock":
        left = int(s.deadline - time.time())
        text += f"\n\n⏱ {left // 60}:{left % 60:02d}"
    await msg.answer(text, reply_markup=question_kb(q.options, s.pos, s.total(), s.lang))


async def handle_answer(cb: CallbackQuery, chosen: int) -> None:
    s = SESSIONS.get(cb.from_user.id)
    if not s:
        await cb.answer()
        return
    q = by_ids([s.ids[s.pos]])[0]
    correct = chosen == q.answer
    if correct:
        s.score += 1
    else:
        s.wrong_ids.append(q.id)
    if s.mode != "review":
        await db.execute(
            "INSERT INTO answers(user_id, question_id, category, correct) VALUES(?,?,?,?)",
            (cb.from_user.id, q.id, q.category, int(correct)),
        )
    await cb.message.edit_reply_markup(
        reply_markup=question_kb(q.options, s.pos, s.total(), s.lang, show_answer=True, chosen=chosen if correct else q.answer)
    )
    await cb.answer(t(s.lang, "correct") if correct else t(s.lang, "wrong", ans=q.options[q.answer]), show_alert=False)


async def advance(cb: CallbackQuery) -> None:
    s = SESSIONS.get(cb.from_user.id)
    if not s:
        await cb.answer()
        return
    s.pos += 1
    if s.pos >= s.total() or (s.mode == "mock" and time.time() > s.deadline):
        await finish(cb, s)
        return
    await send_question(cb.message, s)
    await cb.answer()


async def finish(cb: CallbackQuery, s: QuizSession) -> None:
    total = s.total()
    pct = round(s.score * 100 / total) if total else 0
    if s.mode == "mock":
        passed = int(s.score * 100 / total) >= 60
        await db.execute(
            "INSERT INTO mock_exams(user_id, score, total, passed) VALUES(?,?,?,?)",
            (cb.from_user.id, s.score, total, int(passed)),
        )
        result = t(s.lang, "exam_passed") if passed else t(s.lang, "exam_failed")
    else:
        result = ""
    SESSIONS.pop(cb.from_user.id, None)
    await cb.message.answer(t(s.lang, "done", score=s.score, total=total, pct=pct) + ("\n" + result if result else ""))


def clear(chat_id: int) -> None:
    SESSIONS.pop(chat_id, None)
