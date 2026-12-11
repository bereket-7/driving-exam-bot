import importlib

from bot import questions
from bot.texts import EN
from bot.texts_am import AM


def test_all_modules_import_cleanly():
    modules = [
        "bot",
        "bot.config",
        "bot.db",
        "bot.questions",
        "bot.texts_am",
        "bot.texts",
        "bot.keyboards",
        "bot.access",
        "bot.quiz",
        "bot.storage",
        "bot.handlers_user",
        "bot.handlers_pay",
        "bot.handlers_admin",
        "bot.handlers",
        "bot.main",
    ]
    for mod in modules:
        importlib.import_module(mod)


def test_translation_keys_match():
    assert set(AM.keys()) == set(EN.keys())


def test_question_bank_schema_and_bilingual_variants():
    questions.load_bank.cache_clear()
    qs, cats_am, cats_en = questions.load_bank()
    assert len(qs) >= 20
    assert set(cats_am.keys()) == set(cats_en.keys())
    for q in qs:
        assert q.id
        assert q.category in cats_am
        for variant in (q.am, q.en):
            assert variant.question.strip()
            assert len(variant.options) == 4
            assert 0 <= variant.answer < 4
        assert q.for_lang("am").question == q.am.question
        assert q.for_lang("en").question == q.en.question
        assert q.for_lang("am").question != q.for_lang("en").question
