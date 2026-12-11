import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import ErrorEvent

from bot import handlers
from bot.config import config
from bot.db import init_db
from bot.questions import load_bank
from bot.storage import SQLiteStorage

logger = logging.getLogger(__name__)


async def on_error(event: ErrorEvent) -> None:
    logger.exception("Unhandled error while processing update %s", event.update, exc_info=event.exception)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    if not config.bot_token:
        raise SystemExit("BOT_TOKEN is not set. Copy .env.example to .env and fill it in.")
    if not config.admin_ids:
        logger.warning("ADMIN_IDS is empty; admin commands and payment approvals will be unavailable.")

    await init_db()
    questions, _, _ = load_bank()
    logger.info("Loaded %d questions from %s", len(questions), config.questions_file)

    bot = Bot(
        token=config.bot_token,
        default_properties=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=SQLiteStorage())
    dp.errors.register(on_error)
    dp.include_routers(handlers.router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
