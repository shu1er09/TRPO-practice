"""Состояния диалога (конечные автоматы aiogram)."""
from aiogram.fsm.state import State, StatesGroup


class Calc(StatesGroup):
    src_other = State()   # ввод основания исходной системы
    dst_other = State()   # ввод основания целевой системы
    number = State()      # ввод числа


class Trainer(StatesGroup):
    answer = State()      # ожидание ответа на задание


class Test(StatesGroup):
    answer = State()      # ожидание ответа на вопрос теста


class Report(StatesGroup):
    text = State()        # сообщение об ошибке


class Admin(StatesGroup):
    edit = State()        # новое значение поля
    th_name = State()
    th_text = State()
    tt_q = State()
    tt_a = State()
    tt_p = State()
    tp_type = State()
    tp_hint = State()
    tp_expl = State()
    reply = State()       # ответ администратора на сообщение об ошибке
