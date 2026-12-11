import html
import json

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command
from aiogram.types import Message

from bot import db
from bot.config import config
from bot.questions import load_bank

router = Router()

broadcast_admins: set[int] = set()
addq_admins: set[int] = set()


class AdminState(StatesGroup):
    broadcast = State()
    add_question = State()


def is_admin(user_id: int) -> bool:
    return str(user_id) in config.admin_ids


@router.message(Command("report"))
async def cmd_report(message: Message):
    if not is_admin(message.from_user.id):
        return
    rows = await db.fetch_all(
        "SELECT school_code, COUNT(*), SUM(commission) FROM referrals GROUP BY school_code"
    )
    if not rows:
        await message.answer("No referral commissions yet.")
        return
    lines = ["<b>📊 Referral commissions owed</b>", ""]
    total = 0
    for code, cnt, owed in rows:
        total += owed or 0
        lines.append(f"🏫 <b>{html.escape(code)}</b> - {cnt} student(s) - <b>{owed or 0} birr</b>")
    lines.append("")
    lines.append(f"💰 Total owed: <b>{total} birr</b>")
    await message.answer("\n".join(lines))


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if not is_admin(message.from_user.id):
        return
    users = (await db.fetch_one("SELECT COUNT(*) FROM users"))[0]
    paid = (await db.fetch_one("SELECT COUNT(*) FROM users WHERE paid_until != ''"))[0]
    active_today = (await db.fetch_one(
        "SELECT COUNT(DISTINCT user_id) FROM answers WHERE date(answered_at)=date('now')"
    ))[0]
    revenue = paid * config.price_birr
    pending = (await db.fetch_one("SELECT COUNT(*) FROM payments WHERE status='pending'"))[0]
    await message.answer(
        "<b>📈 Stats</b>\n\n"
        f"👥 Users: {users}\n"
        f"⭐ Paid users: {paid}\n"
        f"🟢 Active today: {active_today}\n"
        f"⏳ Pending payments: {pending}\n"
        f"💰 Revenue: {revenue} birr"
    )


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Send the message to broadcast now (text or photo with caption). Send /cancel to abort.")
    await state.set_state(AdminState.broadcast)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer("Cancelled.")


@router.message(AdminState.broadcast)
async def on_broadcast(message: Message, state: FSMContext):
    await state.clear()
    rows = await db.fetch_all("SELECT user_id FROM users")
    sent = 0
    for (uid,) in rows:
        try:
            await message.send_copy(uid)
            sent += 1
        except Exception:
            pass
    await message.answer(f"📨 Broadcast sent to {sent} users.")


@router.message(Command("addquestion"))
async def cmd_addquestion(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        "Send a new question as JSON (single object), e.g.:\n\n"
        '{"id": "Q021", "category": "road_signs", "image": "",\n'
        ' "am": {"question": "...", "options": ["a","b","c","d"], "answer": 0, "explanation": "..."},\n'
        ' "en": {"question": "...", "options": ["a","b","c","d"], "answer": 0, "explanation": "..."}}\n\n'
        "Send /cancel to abort."
    )
    await state.set_state(AdminState.add_question)


@router.message(AdminState.add_question)
async def on_question_json(message: Message, state: FSMContext):
    try:
        data = json.loads(message.text)
        assert "id" in data and "am" in data and "en" in data, "expected id, am and en fields"
        assert isinstance(data["am"]["options"], list) and len(data["am"]["options"]) == 4
        with open(config.questions_file, encoding="utf-8") as f:
            bank = json.load(f)
        bank["questions"] = [q for q in bank["questions"] if q["id"] != data["id"]]
        bank["questions"].append(data)
        with open(config.questions_file, "w", encoding="utf-8") as f:
            json.dump(bank, f, ensure_ascii=False, indent=2)
        load_bank.cache_clear()
        await message.answer(f"✅ Question {data['id']} saved. Total: {len(bank['questions'])}")
        await state.clear()
    except Exception as e:
        await message.answer(f"❌ Invalid: {e}")
