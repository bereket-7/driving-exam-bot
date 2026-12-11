import pytest

from bot import access, db, handlers_pay
from bot.config import config
from tests.conftest import make_callback


@pytest.mark.asyncio
async def test_non_admin_cannot_approve_or_reject_payment(temp_db, monkeypatch):
    monkeypatch.setattr(config, "admin_ids", ["9999"])
    await access.get_user(2001, "Student")
    pid = await db.execute_insert(
        "INSERT INTO payments(user_id, method, status) VALUES(?, 'screenshot', 'pending')",
        (2001,),
    )

    cb_attacker = make_callback(f"cb:pay_approve:{pid}:2001", user_id=2001)
    await handlers_pay.cb_pay_approve(cb_attacker)

    row = await db.fetch_one("SELECT status FROM payments WHERE id=?", (pid,))
    assert row[0] == "pending"
    assert await access.has_access(2001) is False
    cb_attacker.answer.assert_awaited_once()
    assert cb_attacker.answer.call_args.kwargs.get("show_alert") is True


@pytest.mark.asyncio
async def test_admin_approve_grants_access_and_commission_once(temp_db, monkeypatch):
    monkeypatch.setattr(config, "admin_ids", ["9999"])
    monkeypatch.setattr(config, "referral_commission", 50)
    await db.execute("INSERT INTO schools(code, name) VALUES('SCH1', 'School One')")
    await access.get_user(2002, "Referred Student")
    await db.execute("UPDATE users SET referred_by='SCH1' WHERE user_id=2002")

    pid = await db.execute_insert(
        "INSERT INTO payments(user_id, method, status) VALUES(?, 'screenshot', 'pending')",
        (2002,),
    )

    cb_admin = make_callback(f"cb:pay_approve:{pid}:2002", user_id=9999)
    await handlers_pay.cb_pay_approve(cb_admin)

    row = await db.fetch_one("SELECT status FROM payments WHERE id=?", (pid,))
    assert row[0] == "approved"
    assert await access.has_access(2002) is True

    ref_rows = await db.fetch_all("SELECT school_code, commission FROM referrals WHERE student_id=2002")
    assert ref_rows == [("SCH1", 50)]

    # Second approval attempt on same payment is blocked cleanly
    cb_admin2 = make_callback(f"cb:pay_approve:{pid}:2002", user_id=9999)
    await handlers_pay.cb_pay_approve(cb_admin2)
    assert "already" in cb_admin2.answer.call_args.args[0].lower()


@pytest.mark.asyncio
async def test_admin_reject_marks_rejected_without_access(temp_db, monkeypatch):
    monkeypatch.setattr(config, "admin_ids", ["9999"])
    await access.get_user(2003, "Rejected Student")
    pid = await db.execute_insert(
        "INSERT INTO payments(user_id, method, status) VALUES(?, 'screenshot', 'pending')",
        (2003,),
    )

    cb_admin = make_callback(f"cb:pay_reject:{pid}:2003", user_id=9999)
    await handlers_pay.cb_pay_reject(cb_admin)

    row = await db.fetch_one("SELECT status FROM payments WHERE id=?", (pid,))
    assert row[0] == "rejected"
    assert await access.has_access(2003) is False
