from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


class CB(CallbackData, prefix="cb"):
    action: str
    value: str = ""
    pos: int = 0


def main_menu(lang: str) -> InlineKeyboardMarkup:
    from bot.texts import t

    kb = InlineKeyboardBuilder()
    kb.button(text=t(lang, "practice"), callback_data=CB(action="practice_menu"))
    kb.button(text=t(lang, "mock"), callback_data=CB(action="mock_start"))
    kb.button(text=t(lang, "flashcards"), callback_data=CB(action="flashcards"))
    kb.button(text=t(lang, "review"), callback_data=CB(action="review"))
    kb.button(text=t(lang, "progress"), callback_data=CB(action="progress"))
    kb.button(text=t(lang, "upgrade"), callback_data=CB(action="upgrade"))
    kb.button(text=t(lang, "referral_btn"), callback_data=CB(action="referral"))
    kb.button(text=t(lang, "language"), callback_data=CB(action="language"))
    kb.adjust(1)
    return kb.as_markup()


def categories(lang: str) -> InlineKeyboardMarkup:
    from bot.questions import category_names

    kb = InlineKeyboardBuilder()
    for code, name in category_names(lang).items():
        kb.button(text=name, callback_data=CB(action="practice_cat", value=code))
    kb.adjust(1)
    return kb.as_markup()


def question_kb(
    options: list[str],
    pos: int,
    total: int,
    lang: str,
    show_answer: bool = False,
    chosen: int | None = None,
    correct_idx: int | None = None,
) -> InlineKeyboardMarkup:
    from bot.texts import t

    kb = InlineKeyboardBuilder()
    for i, opt in enumerate(options):
        label = f"{chr(0x1F1E6 + i)} {opt}"
        if show_answer:
            if correct_idx is not None and i == correct_idx:
                label = f"✅ {opt}"
            elif chosen is not None and i == chosen and i != correct_idx:
                label = f"❌ {opt}"
            cb_data = CB(action="noop")
        else:
            cb_data = CB(action="answer", value=str(i), pos=pos)
        kb.button(text=label, callback_data=cb_data)
    if show_answer:
        last = pos + 1 >= total
        kb.button(
            text=t(lang, "quit") if last else t(lang, "next"),
            callback_data="cb:quit" if last else CB(action="next", pos=pos + 1),
        )
    kb.adjust(1)
    return kb.as_markup()


def flashcard_kb(lang: str, pos: int, total: int) -> InlineKeyboardMarkup:
    from bot.texts import t

    kb = InlineKeyboardBuilder()
    kb.button(text=t(lang, "flash_back"), callback_data=CB(action="flash", pos=max(pos - 1, 0)))
    kb.button(text=f"{pos + 1}/{total}", callback_data=CB(action="noop"))
    kb.button(text=t(lang, "flash_next"), callback_data=CB(action="flash", pos=min(pos + 1, total - 1)))
    kb.button(text=t(lang, "quit"), callback_data="cb:quit")
    kb.adjust(3, 1)
    return kb.as_markup()


def lang_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🇪🇹 አማርኛ", callback_data=CB(action="set_lang", value="am"))
    kb.button(text="🇬🇧 English", callback_data=CB(action="set_lang", value="en"))
    kb.adjust(2)
    return kb.as_markup()


def back_menu(lang: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🏠", callback_data=CB(action="menu"))
    kb.adjust(1)
    return kb.as_markup()


def skip_referral_kb(lang: str) -> InlineKeyboardMarkup:
    from bot.texts import t

    kb = InlineKeyboardBuilder()
    kb.button(text=t(lang, "skip_btn"), callback_data=CB(action="skip_referral"))
    kb.adjust(1)
    return kb.as_markup()
