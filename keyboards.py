"""Инлайн-клавиатуры (кнопки под сообщениями)."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

MENU_BTN = ("🏠 Меню", "menu")


def button(text, data):
    """Кнопка-ссылка, если data начинается с http(s)://, иначе обычная кнопка."""
    if data.startswith(("http://", "https://")):
        return InlineKeyboardButton(text=text, url=data)
    return InlineKeyboardButton(text=text, callback_data=data)


def kb(*rows):
    return InlineKeyboardMarkup(inline_keyboard=[[button(t, d) for t, d in row] for row in rows])


def main_menu(admin=False):
    rows = [[("📖 Теория", "theory"), ("🧮 Калькулятор", "calc")],
            [("🎯 Тренажёр", "trn"), ("📝 Тест с оценкой", "test")],
            [("📊 Статистика", "stats"), ("❓ Справка", "help")]]
    if admin:
        rows.append([("⚙️ Админ-панель", "adm")])
    return kb(*rows)


def only_menu():
    return kb([MENU_BTN])


def bases(prefix, with_other=True):
    row = [(str(b), f"{prefix}:{b}") for b in (2, 8, 10, 16)]
    if with_other:
        row.append(("Другая", f"{prefix}:other"))
    return kb(row, [MENU_BTN])
