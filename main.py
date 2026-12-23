"""Точка входа: запуск Telegram-бота (aiogram 3, режим long polling)."""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

import config
import db
from handlers import admin, common, user


def build_dispatcher():
    dp = Dispatcher()
    # порядок важен: сначала команды, затем админ-панель, разделы пользователя и в конце «непонятное»
    dp.include_routers(common.router, admin.router, user.router, common.fallback)
    return dp


async def main():
    logging.basicConfig(level=logging.INFO)
    if not config.BOT_TOKEN:
        raise SystemExit("Не задан BOT_TOKEN. Скопируйте .env.example в .env и впишите токен от @BotFather.")
    db.init_db()
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await bot.set_my_commands([BotCommand(command="start", description="Запустить бота"),
                               BotCommand(command="menu", description="Главное меню"),
                               BotCommand(command="help", description="Справка"),
                               BotCommand(command="cancel", description="Отменить действие")])
    await build_dispatcher().start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
