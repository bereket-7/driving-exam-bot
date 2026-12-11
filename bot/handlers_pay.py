import html

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot import access, db
from bot.config import config
from bot.texts import t

router = Router()


@router.message(F.photo)
async def on_photo(message: Message):
    uid = message.from_user.id
    lang = await access.get_lang(uid)
    if await access.has_access(uid):
        await message.answer(t(lang, "already_paid"))
        return
    await db.execute(
        "INSERT INTO payments(user_id, method, status) VALUES(?, 'screenshot', 'pending')",
        (uid,),
    )
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Approve", callback_data=f"cb:pay_approve:{uid}")
    kb.button(text="❌ Reject", callback_data=f"cb:pay_reject:{uid}")
    kb.adjust(2)
    caption = (
        "💳 <b>Payment screenshot</b>\n"
        f"From: <a href='tg://user?id={uid}'>{html.escape(message.from_user.full_name)}</a> "
        f"(<code>{uid}</code>)"
    )
    for admin_id in config.admin_ids:
        try:
            await message.bot.send_photo(
                chat_id=int(admin_id),
                photo=message.photo[-1].file_id,
                caption=caption,
                reply_markup=kb.as_markup(),
            )
        except Exception:
            pass
    await message.answer(t(lang, "pay_pending"))


async def maybe_record_commission(student_id: int) -> None:
    row = await db.fetch_one("SELECT referred_by FROM users WHERE user_id=?", (student_id,))
    if not row or not row[0]:
        return
    code = row[0]
    existing = await db.fetch_one(
        "SELECT 1 FROM referrals WHERE school_code=? AND student_id=?",
        (code, student_id),
    )
    if existing:
        return
    await db.execute(
        "INSERT INTO referrals(school_code, student_id, commission) VALUES(?,?,?)",
        (code, student_id, config.referral_commission),
    )


@router.callback_query(lambda c: c.data and c.data.startswith("cb:pay_approve:"))
async def cb_pay_approve(cb: CallbackQuery):
    uid = int(cb.data.split(":")[-1])
    await access.grant_access(uid)
    await db.execute(
        "UPDATE payments SET status='approved' WHERE user_id=? AND status='pending'",
        (uid,),
    )
    await maybe_record_commission(uid)
    lang = await access.get_lang(uid)
    try:
        await cb.bot.send_message(uid, t(lang, "pay_approved"))
    except Exception:
        pass
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer("Approved")


@router.callback_query(lambda c: c.data and c.data.startswith("cb:pay_reject:"))
async def cb_pay_reject(cb: CallbackQuery):
    uid = int(cb.data.split(":")[-1])
    await db.execute(
        "UPDATE payments SET status='rejected' WHERE user_id=? AND status='pending'",
        (uid,),
    )
    lang = await access.get_lang(uid)
    try:
        await cb.bot.send_message(uid, t(lang, "pay_rejected"))
    except Exception:
        pass
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer("Rejected")
