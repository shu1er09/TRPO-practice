"""Вспомогательные функции для обработчиков."""
import html

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

import config
import db

LIMIT = 4000   # лимит Telegram — 4096 символов в сообщении


def esc(value):
    return html.escape(str(value), quote=False)


def register(u):
    """Пользователь из БД по объекту Telegram-пользователя (при первом обращении регистрируется)."""
    return db.upsert_user(u.id, u.full_name or u.username or str(u.id), u.id in config.ADMIN_IDS)


def get_user(event):
    return register(event.from_user)


def is_admin(user):
    return user["role"] == db.ROLE_ADMIN


def fit(text, limit=LIMIT):
    if len(text) <= limit:
        return text
    return text[:limit].rsplit("\n", 1)[0] + "\n…\n(сообщение сокращено)"


async def show(event, text, markup=None):
    """Для кнопки — редактирует текущее сообщение, для текста — отправляет новое."""
    text = fit(text)
    if isinstance(event, CallbackQuery):
        try:
            await event.message.edit_text(text, reply_markup=markup)
            return
        except TelegramBadRequest:
            pass
        await event.message.answer(text, reply_markup=markup)
    else:
        await event.answer(text, reply_markup=markup)


async def send_chunks(message, text, markup=None, size=3800):
    """Отправляет длинный текст несколькими сообщениями (кнопки — под последним)."""
    parts, cur = [], ""
    for line in text.split("\n"):
        if len(cur) + len(line) + 1 > size:
            parts.append(cur)
            cur = ""
        cur += line + "\n"
    parts.append(cur)
    for i, part in enumerate(parts):
        await message.answer(part.rstrip(), reply_markup=markup if i == len(parts) - 1 else None)
