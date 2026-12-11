import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot import access, db, quiz
from bot.config import config
from bot.keyboards import (
    CB,
    back_menu,
    categories,
    flashcard_kb,
    lang_kb,
    main_menu,
    skip_referral_kb,
)
from bot.questions import by_category, ids_by_category, shuffle_ids
from bot.texts import t

router = Router()


class Form(StatesGroup):
    referral = State()


MOCK_COUNT = 30
MOCK_MINUTES = 40


@router.callback_query(F.data == "cb:quit")
async def cb_quit(cb: CallbackQuery, state: FSMContext):
    await quiz.clear_session(cb.from_user.id)
    await state.clear()
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "menu"))
async def cb_menu(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await quiz.clear_session(cb.from_user.id)
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    existing = await db.fetch_one("SELECT language FROM users WHERE user_id=?", (message.from_user.id,))
    await access.get_user(
        message.from_user.id,
        message.from_user.full_name or "",
        message.from_user.username or "",
    )
    lang = (existing[0] if existing and existing[0] else "am")
    parts = (message.text or "").split(maxsplit=1)
    deep_link = parts[1].strip() if len(parts) > 1 else ""
    if deep_link.startswith("school_"):
        code = deep_link.replace("school_", "", 1).strip().upper()
        school = await db.fetch_one("SELECT code FROM schools WHERE code=?", (code,))
        if school:
            await db.execute("UPDATE users SET referred_by=? WHERE user_id=?", (code, message.from_user.id))
            await message.answer(t(lang, "referral_set", code=code))
        else:
            await message.answer(t(lang, "referral_bad"))
    if existing and existing[0]:
        await message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    else:
        await message.answer(t("am", "welcome"), reply_markup=lang_kb())


@router.callback_query(CB.filter(F.action == "set_lang"))
async def cb_set_lang(cb: CallbackQuery, callback_data: CB):
    lang = callback_data.value if callback_data.value in ("am", "en") else "am"
    await access.set_lang(cb.from_user.id, lang)
    await cb.message.answer(t(lang, "lang_set"))
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "language"))
async def cb_language(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "welcome"), reply_markup=lang_kb())
    await cb.answer()


@router.callback_query(CB.filter(F.action == "practice_menu"))
async def cb_practice_menu(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "choose_category"), reply_markup=categories(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "practice_cat"))
async def cb_practice_cat(cb: CallbackQuery, callback_data: CB):
    uid = cb.from_user.id
    lang = await access.get_lang(uid)
    ids = shuffle_ids(ids_by_category(callback_data.value))
    if not ids:
        await cb.message.answer(t(lang, "no_questions"))
        await cb.answer()
        return
    if not await access.can_answer_free(uid):
        await cb.message.answer(t(lang, "free_over", n=config.daily_free_limit, price=config.price_birr))
        await cb.answer()
        return
    session = quiz.QuizSession(ids=ids, mode="practice", lang=lang)
    await quiz.save_session(uid, session)
    await quiz.send_question(cb.message, session)
    await cb.answer()


@router.callback_query(CB.filter(F.action == "mock_start"))
async def cb_mock(cb: CallbackQuery):
    uid = cb.from_user.id
    lang = await access.get_lang(uid)
    ids = shuffle_ids(ids_by_category(None))[:MOCK_COUNT]
    if not ids:
        await cb.message.answer(t(lang, "no_questions"))
        await cb.answer()
        return
    if not await access.can_answer_free(uid):
        await cb.message.answer(t(lang, "free_over", n=config.daily_free_limit, price=config.price_birr))
        await cb.answer()
        return
    session = quiz.QuizSession(
        ids=ids,
        mode="mock",
        lang=lang,
        deadline=time.time() + MOCK_MINUTES * 60,
    )
    await quiz.save_session(uid, session)
    await quiz.send_question(cb.message, session)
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
    qv = q.for_lang(lang)
    text = f"🚏 <b>{qv.question}</b>\n\n<blockquote>{qv.explanation}</blockquote>"
    kb = flashcard_kb(lang, pos % len(sign_qs), len(sign_qs))
    if q.image:
        try:
            photo = FSInputFile(q.image)
            await message.answer_photo(photo, caption=text, reply_markup=kb)
            return
        except FileNotFoundError:
            pass
    await message.answer(text, reply_markup=kb)


@router.callback_query(CB.filter(F.action == "flash"))
async def cb_flash(cb: CallbackQuery, callback_data: CB):
    lang = await access.get_lang(cb.from_user.id)
    await show_flashcard(cb.message, lang, callback_data.pos)
    await cb.answer()


@router.callback_query(CB.filter(F.action == "review"))
async def cb_review(cb: CallbackQuery):
    uid = cb.from_user.id
    lang = await access.get_lang(uid)
    rows = await db.fetch_all(
        "SELECT DISTINCT question_id FROM answers WHERE user_id=? AND correct=0 ORDER BY answered_at DESC LIMIT 50",
        (uid,),
    )
    ids = [r[0] for r in rows]
    if not ids:
        await cb.message.answer(t(lang, "review_empty"))
        await cb.answer()
        return
    session = quiz.QuizSession(ids=ids, mode="review", lang=lang)
    await quiz.save_session(uid, session)
    await quiz.send_question(cb.message, session)
    await cb.answer()


@router.callback_query(CB.filter(F.action == "answer"))
async def cb_answer(cb: CallbackQuery, callback_data: CB):
    await quiz.handle_answer(cb, int(callback_data.value), callback_data.pos)


@router.callback_query(CB.filter(F.action == "next"))
async def cb_next(cb: CallbackQuery, callback_data: CB):
    await quiz.advance(cb, callback_data.pos)


@router.callback_query(CB.filter(F.action == "progress"))
async def cb_progress(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    data = await access.progress_summary(cb.from_user.id, lang)
    if not data["answers"]:
        await cb.message.answer(t(lang, "no_progress"))
        await cb.answer()
        return
    await cb.message.answer(
        t(
            lang,
            "progress_text",
            ready=data["ready"],
            answers=data["answers"],
            acc=data["acc"],
            weak=data["weak"] or t(lang, "weak_none"),
        )
    )
    await cb.answer()


@router.callback_query(CB.filter(F.action == "upgrade"))
async def cb_upgrade(cb: CallbackQuery):
    lang = await access.get_lang(cb.from_user.id)
    if await access.has_access(cb.from_user.id):
        await cb.message.answer(t(lang, "already_paid"))
    else:
        phone_line = t(lang, "pay_account_line", phone=config.payment_phone) if config.payment_phone else ""
        await cb.message.answer(
            t(lang, "pay_intro", price=config.price_birr, phone_line=phone_line),
            reply_markup=back_menu(lang),
        )
    await cb.answer()


@router.callback_query(CB.filter(F.action == "referral"))
async def cb_referral(cb: CallbackQuery, state: FSMContext):
    lang = await access.get_lang(cb.from_user.id)
    await state.set_state(Form.referral)
    await cb.message.answer(t(lang, "referral_code"), reply_markup=skip_referral_kb(lang))
    await cb.answer()


@router.callback_query(CB.filter(F.action == "skip_referral"))
async def cb_skip_referral(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    lang = await access.get_lang(cb.from_user.id)
    await cb.message.answer(t(lang, "referral_skipped"))
    await cb.message.answer(t(lang, "menu"), reply_markup=main_menu(lang))
    await cb.answer()


@router.message(Form.referral)
async def on_referral_code(message: Message, state: FSMContext):
    lang = await access.get_lang(message.from_user.id)
    code = (message.text or "").strip().upper()
    if not code:
        await message.answer(t(lang, "referral_bad"), reply_markup=skip_referral_kb(lang))
        return
    school = await db.fetch_one("SELECT code FROM schools WHERE code=?", (code,))
    if not school:
        await message.answer(t(lang, "referral_bad"), reply_markup=skip_referral_kb(lang))
        return
    await db.execute("UPDATE users SET referred_by=? WHERE user_id=?", (code, message.from_user.id))
    await state.clear()
    await message.answer(t(lang, "referral_set", code=code))
    await message.answer(t(lang, "menu"), reply_markup=main_menu(lang))


@router.callback_query(CB.filter(F.action == "noop"))
async def cb_noop(cb: CallbackQuery):
    await cb.answer()
