import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _str_list(raw: str) -> list[str]:
    return [p.strip() for p in raw.split(",") if p.strip()]


@dataclass
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_ids: list[str] = field(default_factory=lambda: _str_list(os.getenv("ADMIN_IDS", "")))
    daily_free_limit: int = int(os.getenv("DAILY_FREE_LIMIT", "10"))
    price_birr: int = int(os.getenv("PRICE_BIRR", "300"))
    access_days: int = int(os.getenv("ACCESS_DAYS", "90"))
    referral_commission: int = int(os.getenv("REFERRAL_COMMISSION", "50"))
    db_path: str = os.getenv("DB_PATH", "data/bot.db")
    questions_file: str = os.getenv("QUESTIONS_FILE", "data/questions.json")
    landing_url: str = os.getenv("LANDING_URL", "")
    payment_phone: str = os.getenv("PAYMENT_PHONE", "")

    def is_admin(self, user_id: int) -> bool:
        return str(user_id) in self.admin_ids


config = Config()
