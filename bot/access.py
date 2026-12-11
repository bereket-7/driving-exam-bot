from datetime import datetime, timedelta

from bot import db
from bot.config import config
from bot.questions import all_questions


async def get_user(user_id: int, full_name: str = "", username: str = "") -> tuple:
    row = await db.fetch_one("SELECT user_id, language, paid_until FROM users WHERE user_id=?", (user_id,))
    if not row:
        await db.execute(
            "INSERT INTO users(user_id, full_name, username) VALUES(?,?,?)",
            (user_id, full_name or "", username or ""),
        )
        return await db.fetch_one("SELECT user_id, language, paid_until FROM users WHERE user_id=?", (user_id,))
    if full_name or username:
        await db.execute(
            "UPDATE users SET full_name=COALESCE(NULLIF(?,''), full_name), username=COALESCE(NULLIF(?,''), username) WHERE user_id=?",
            (full_name, username, user_id),
        )
    return row


async def get_lang(user_id: int) -> str:
    row = await db.fetch_one("SELECT language FROM users WHERE user_id=?", (user_id,))
    return (row[0] if row else "am") or "am"


async def set_lang(user_id: int, lang: str) -> None:
    await db.execute("UPDATE users SET language=? WHERE user_id=?", (lang, user_id))


async def has_access(user_id: int) -> bool:
    row = await db.fetch_one("SELECT paid_until FROM users WHERE user_id=?", (user_id,))
    if not row or not row[0]:
        return False
    try:
        return datetime.fromisoformat(row[0]) > datetime.utcnow()
    except ValueError:
        return False


async def grant_access(user_id: int) -> None:
    until = (datetime.utcnow() + timedelta(days=config.access_days)).isoformat()
    await db.execute("UPDATE users SET paid_until=? WHERE user_id=?", (until, user_id))


async def today_usage(user_id: int) -> int:
    row = await db.fetch_one(
        "SELECT COUNT(*) FROM answers WHERE user_id=? AND date(answered_at)=date('now')",
        (user_id,),
    )
    return row[0] if row else 0


async def progress_summary(user_id: int) -> dict:
    rows = await db.fetch_all(
        "SELECT category, COUNT(*), SUM(correct) FROM answers WHERE user_id=? GROUP BY category",
        (user_id,),
    )
    total_answers = sum(r[1] for r in rows)
    total_correct = sum(r[2] or 0 for r in rows)
    from bot.questions import load_bank

    names = load_bank()[1]
    weak = []
    per_cat = {}
    for cat, cnt, ok in rows:
        acc = round((ok or 0) * 100 / cnt)
        per_cat[cat] = acc
        if acc < 60:
            weak.append(f"• {names.get(cat, cat)} - {acc}%")
    readiness = 0
    n_cats = len(set(names))
    if rows:
        avg_acc = round(total_correct * 100 / total_answers) if total_answers else 0
        coverage = round(len(rows) * 100 / max(n_cats, 1))
        readiness = min(100, round(avg_acc * 0.7 + coverage * 0.3))
    return {
        "answers": total_answers,
        "acc": round(total_correct * 100 / total_answers) if total_answers else 0,
        "ready": readiness,
        "weak": "\n".join(weak) if weak else "",
    }
