from bot.texts_am import AM

EN = {
    "welcome": "👋 Welcome! This bot helps you prepare for the driving license theory exam.\n\nChoose your language:",
    "menu": "Main menu:",
    "practice": "📚 Practice",
    "mock": "📝 Mock Exam",
    "flashcards": "🚏 Road Sign Flashcards",
    "review": "❌ Review My Mistakes",
    "progress": "📊 My Progress",
    "upgrade": "⭐ Upgrade",
    "referral_btn": "🏫 School Code",
    "language": "🌐 Language",
    "choose_category": "Choose a category:",
    "no_questions": "No questions in this category yet.",
    "question_of": "Question {pos}/{total}",
    "correct": "✅ Correct!",
    "wrong": "❌ Wrong. The correct answer is: {ans}",
    "explanation": "💡 {text}",
    "next": "⏭ Next",
    "quit": "⏹ Quit",
    "done": "🏁 Finished! Score: {score}/{total} ({pct}%)",
    "exam_passed": "🎉 You passed!",
    "exam_failed": "😢 Not passed. Keep practicing!",
    "time_up": "⏰ Time is up!",
    "flash_next": "⏭ Next sign",
    "flash_back": "⏮ Previous",
    "review_empty": "You have no mistakes to review. 🎉",
    "free_over": "🚫 Your {n} free questions per day are used up. Pay {price} birr for full access.",
    "pay_intro": "💳 The one-time payment is {price} birr.{phone_line}\nPay via telebirr or CBE Birr and send the payment screenshot here.\n\nOnce approved, your access unlocks instantly.",
    "pay_account_line": "\nAccount / Phone: <code>{phone}</code>",
    "pay_pending": "✅ Screenshot received. We will notify you once it is approved.",
    "pay_approved": "🎉 Payment approved! You now have full access.",
    "pay_rejected": "❌ Payment could not be verified. Please try again or contact support.",
    "already_paid": "✅ Your access is already active.",
    "paid_valid": "✅ Your access is valid until {date}.",
    "progress_text": "📊 <b>Your progress</b>\n\nReadiness: <b>{ready}%</b>\nTotal answers: {answers}\nAccuracy: {acc}%\n\n<b>Weak categories</b>\n{weak}",
    "no_progress": "No answers yet. Start practicing!",
    "weak_none": "Great! No weak category detected.",
    "lang_set": "🌐 Language updated.",
    "referral_code": "🏫 If your driving school gave you a code, type it now (e.g. <code>SCHOOL01</code>), or skip:",
    "referral_set": "✅ School code recorded: {code}",
    "referral_bad": "❌ Unknown code. Please try again or skip.",
    "referral_skipped": "Skipped.",
    "skip_btn": "⏭ Skip",
    "unauthorized": "Unauthorized.",
    "pay_already_handled": "This payment has already been processed.",
    "already_answered": "Already answered. Tap Next.",
    "session_expired": "Session expired. Please start from the main menu.",
    "sent": "📨 Sent",
}

T = {"am": AM, "en": EN}


def t(lang: str, key: str, **kwargs) -> str:
    template = T.get(lang, AM).get(key) or AM.get(key, key)
    return template.format(**kwargs) if kwargs else template
