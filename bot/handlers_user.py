import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import access, db, quiz
from bot.config import config
from bot.keyboards import CB, categories, flashcard_kb, lang_kb, main_menu
from bot.questions import by_category, ids_by_category, shuffle_ids
from bot.texts import t

router = Router()


class Form(StatesGroup):
    referral = State()


MOCK_COUNT = 30
MOCK_MINUTES = 40
PASS_MARK = 60


@router.callback_query(F.data == "cb:quit")
async def cb_quit(cb: CallbackQuery, state: FSMContext):
    quiz.clear(cb.from_user.id)
    await state.clear()
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "menu"))
async def cb_menu(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    quiz.clear(cb.from_user.id)
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    lang_row = await db.fetch_one("SELECT language FROM users WHERE user_id=?", (message.from_user.id,))
    await access.get_user(message.from_user.id, message.from_user.full_name or "", message.from_user.username or "")
    deep_link = message.text.split()[1] if len(message.text.split()) > 1 else ""
    if deep_link.startswith("school_"):
        code = deep_link.replace("school_", "", 1).upper()
        school = await db.fetch_one("SELECT code FROM schools WHERE code=?", (code,))
        if school:
            await db.execute("UPDATE users SET referred_by=? WHERE user_id=?", (code, message.from_user.id))
            await message.answer(t("am", "referral_set", code=code))
        else:
            await message.answer(t("am", "referral_bad"))
    if lang_row and lang_row[0]:
        lang = lang_row[0]
        await message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    else:
        await message.answer(t("am", "welcome"), reply_markup=lang_kb())


@router.callback_query(CB.filter(F.action == "set_lang"))
async def cb_set_lang(cb: CallbackQuery, state: FSMContext):
    lang = cb.data.split(":")[-1]
    await access.set_lang(cb.from_user.id, lang)
    await cb.message.answer(t(lang, "lang_set"))
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "language"))
async def cb_language(cb: CallbackQuery):
    await cb.message.answer(t("am", "welcome"), reply_markup=lang_kb())
    await cb.answer()


@router.callback_query(CB.filter(F.action == "practice_menu"))
async def cb_practice_menu(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "choose_category"), reply_markup=categories(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "practice_cat"))
async def cb_practice_cat(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    cat = cb.data.split(":")[-1]
    ids = shuffle_ids(ids_by_category(cat))
    if not ids:
        await cb.message.answer(t(lang, "no_questions"))
        await cb.answer()
        return
    used = await db.fetch_one(
        "SELECT COUNT(*) FROM answers WHERE user_id=? AND date(answered_at)=date('now')",
        (cb.from_user.id,),
    )
    if not await access.has_access(cb.from_user.id) and used[0] >= config.daily_free_limit:
        await cb.message.answer(t(lang, "free_over", n=config.daily_free_limit, price=config.price_birr))
        await cb.answer()
        return
    quiz.SESSIONS[cb.from_user.id] = quiz.QuizSession(ids=ids, mode="practice", lang=lang)
    await quiz.send_question(cb.message, quiz.SESSIONS[cb.from_user.id])
    await cb.answer()


@router.callback_query(CB.filter(F.action == "mock_start"))
async def cb_mock(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    ids = shuffle_ids(ids_by_category(None))[:MOCK_COUNT]
    if not ids:
        await cb.message.answer(t(lang, "no_questions"))
        await cb.answer()
        return
    s = quiz.QuizSession(ids=ids, mode="mock", lang=lang)
    s.deadline = time.time() + MOCK_MINUTES * 60
    quiz.SESSIONS[cb.from_user.id] = s
    await quiz.send_question(cb.message, s)
    await cb.answer()


@router.callback_query(CB.filter(F.action == "flashcards"))
async def cb_flashcards(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    sign_qs = by_category("road_signs")
    if not sign_qs:
        await cb.message.answer(t(lang, "no_questions"))
        await cb.answer()
        return
    await show_flashcard(cb.message, lang, 0)
    await cb.answer()


async def show_flashcard(message: Message, lang: str, pos: int) -> None:
    sign_qs = by_category("road_signs")
    q = sign_qs[pos % len(sign_qs)]
    text = f"🚏 <b>{q.question}</b>\n\n<blockquote>{q.explanation}</blockquote>"
    if q.image:
        try:
            from aiogram.types import FSInputFile

            photo = FSInputFile(q.image)
            await message.answer_photo(photo, caption=text, reply_markup=flashcard_kb(lang, pos, len(sign_qs)))
            return
        except FileNotFoundError:
            pass
    await message.answer(text, reply_markup=flashcard_kb(lang, pos, len(sign_qs)))


@router.callback_query(CB.filter(F.action == "flash"))
async def cb_flash(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    pos = int(cb.data.split(":")[-1])
    await show_flashcard(cb.message, lang, pos)
    await cb.answer()


@router.callback_query(CB.filter(F.action == "review"))
async def cb_review(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    rows = await db.fetch_all(
        "SELECT DISTINCT question_id FROM answers WHERE user_id=? AND correct=0 ORDER BY answered_at DESC LIMIT 50",
        (cb.from_user.id,),
    )
    ids = [r[0] for r in rows]
    if not ids:
        await cb.message.answer(t(lang, "review_empty"))
        await cb.answer()
        return
    quiz.SESSIONS[cb.from_user.id] = quiz.QuizSession(ids=ids, mode="review", lang=lang)
    await quiz.send_question(cb.message, quiz.SESSIONS[cb.from_user.id])
    await cb.answer()


@router.callback_query(CB.filter(F.action == "answer"))
async def cb_answer(cb: CallbackQuery):
    parts = cb.data.split(":")
    chosen = int(parts[2])
    await quiz.handle_answer(cb, chosen)


@router.callback_query(CB.filter(F.action == "next"))
async def cb_next(cb: CallbackQuery):
    await quiz.advance(cb)


@router.callback_query(CB.filter(F.action == "progress"))
async def cb_progress(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    data = await access.progress_summary(cb.from_user.id)
    if not data["answers"]:
        await cb.message.answer(t(lang, "no_progress"))
        await cb.answer()
        return
    await cb.message.answer(
        t(lang, "progress_text", ready=data["ready"], answers=data["answers"], acc=data["acc"], weak=data["weak"] or t(lang, "weak_none"))
    )
    await cb.answer()


@router.callback_query(CB.filter(F.action == "upgrade"))
async def cb_upgrade(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    if await access.has_access(cb.from_user.id):
        await cb.message.answer(t(lang, "already_paid"))
    else:
        await cb.message.answer(t(lang, "pay_intro", price=config.price_birr), reply_markup=back_menu(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "noop"))
async def cb_noop(cb: CallbackQuery):
    await cb.answer()
