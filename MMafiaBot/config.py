
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "Не задано BOT_TOKEN. Створіть файл .env за зразком .env.example "
            "або встановіть змінну оточення BOT_TOKEN."
        )
    return Settings(bot_token=token)
