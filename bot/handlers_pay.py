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
    payment_id = await db.execute_insert(
        "INSERT INTO payments(user_id, method, status) VALUES(?, 'screenshot', 'pending')",
        (uid,),
    )
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Approve", callback_data=f"cb:pay_approve:{payment_id}:{uid}")
    kb.button(text="❌ Reject", callback_data=f"cb:pay_reject:{payment_id}:{uid}")
    kb.adjust(2)
    caption = (
        "💳 <b>Payment screenshot</b>\n"
        f"Payment #{payment_id}\n"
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


def _parse_pay_cb(data: str) -> tuple[int, int]:
    parts = data.split(":")
    if len(parts) == 4:
        return int(parts[2]), int(parts[3])
    # Backwards compatibility for legacy cb:pay_approve:<uid>
    return 0, int(parts[-1])


@router.callback_query(lambda c: c.data and c.data.startswith("cb:pay_approve:"))
async def cb_pay_approve(cb: CallbackQuery):
    if not config.is_admin(cb.from_user.id):
        await cb.answer(t("en", "unauthorized"), show_alert=True)
        return

    payment_id, uid = _parse_pay_cb(cb.data)
    if payment_id:
        updated = await db.execute(
            "UPDATE payments SET status='approved' WHERE id=? AND status='pending'",
            (payment_id,),
        )
    else:
        updated = await db.execute(
            "UPDATE payments SET status='approved' WHERE user_id=? AND status='pending'",
            (uid,),
        )
    if updated == 0:
        await cb.answer(t("en", "pay_already_handled"), show_alert=True)
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        return

    await access.grant_access(uid)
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
    if not config.is_admin(cb.from_user.id):
        await cb.answer(t("en", "unauthorized"), show_alert=True)
        return

    payment_id, uid = _parse_pay_cb(cb.data)
    if payment_id:
        updated = await db.execute(
            "UPDATE payments SET status='rejected' WHERE id=? AND status='pending'",
            (payment_id,),
        )
    else:
        updated = await db.execute(
            "UPDATE payments SET status='rejected' WHERE user_id=? AND status='pending'",
            (uid,),
        )
    if updated == 0:
        await cb.answer(t("en", "pay_already_handled"), show_alert=True)
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        return

    lang = await access.get_lang(uid)
    try:
        await cb.bot.send_message(uid, t(lang, "pay_rejected"))
    except Exception:
        pass
    await cb.message.edit_reply_markup(reply_markup=None)
    await cb.answer("Rejected")
