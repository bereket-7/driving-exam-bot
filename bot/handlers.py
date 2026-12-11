from aiogram import Router

from bot.handlers_admin import router as admin_router
from bot.handlers_pay import router as pay_router
from bot.handlers_user import router as user_router

router = Router()
router.include_router(admin_router)
router.include_router(pay_router)
router.include_router(user_router)
