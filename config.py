"""Настройки бота. Значения берутся из файла .env (см. .env.example)."""
import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
# Telegram-id администраторов через запятую (свой id можно узнать у бота @userinfobot)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.isdigit()}
DB_PATH = os.getenv("DB_PATH", "bot.db")
TEST_SIZE = int(os.getenv("TEST_SIZE", "10"))   # число вопросов в тесте
