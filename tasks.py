"""Генерация тренировочных заданий по шаблонам и проверка ответов."""
import random
import re
from fractions import Fraction

import converter as cv

_TYPE_RE = re.compile(r"(\d{1,2})>(\d{1,2})(f?)")
STD_BASES = (2, 8, 10, 16)


def parse_type(task_type):
    """'10>2' -> (10, 2, False); '10>2f' -> (10, 2, True) — дробные числа."""
    m = _TYPE_RE.fullmatch((task_type or "").strip().lower())
    if not m:
        raise ValueError("Формат типа: А>Б, например 10>2 (или 10>2f для дробных чисел)")
    src, dst, frac = int(m[1]), int(m[2]), bool(m[3])
    if not (2 <= src <= 16 and 2 <= dst <= 16):
        raise ValueError("Основания должны быть от 2 до 16")
    if src == dst:
        raise ValueError("Исходная и целевая системы должны различаться")
    if frac and not (src in STD_BASES and dst in STD_BASES):
        raise ValueError("Дробные задания поддерживаются только для систем 2, 8, 10 и 16")
    return src, dst, frac


def valid_type(task_type):
    try:
        parse_type(task_type)
        return True
    except ValueError:
        return False


def type_title(task_type):
    """Человекочитаемое название типа: '10>2f' -> '10→2 (дробные)'."""
    try:
        src, dst, frac = parse_type(task_type)
    except ValueError:
        return task_type
    return f"{src}→{dst}" + (" (дробные)" if frac else "")


def _random_value(src, dst, frac):
    if frac:  # дробь с двоичным знаменателем — она точно записывается в системах 2, 8, 10, 16
        m = random.randint(1, 3)
        return Fraction(random.randint(1, 31)) + Fraction(random.randrange(1, 2 ** m, 2), 2 ** m)
    if src == 2:
        bits = random.randint(5, 8)
        return Fraction(random.randint(2 ** (bits - 1), 2 ** bits - 1))
    if src == 8:
        return Fraction(random.randint(8, 511))
    if src == 16:
        return Fraction(random.randint(16, 1023))
    return Fraction(random.randint(10, 255) if dst in (2, 8) else random.randint(16, 1000))


def generate(task_type):
    """Создаёт задание: возвращает число, правильный ответ и пошаговое решение."""
    src, dst, frac = parse_type(task_type)
    v = _random_value(src, dst, frac)
    number = cv.to_base(v, src)[0]
    sol = cv.solve(number, src, dst)
    return {"src": src, "dst": dst, "number": number, "answer": sol.result,
            "solution": f"{sol.line}\n\n{sol.text}"}


def task_text(number, src, dst):
    return f"Переведите число {number} из {cv.from_phrase(src)} в {cv.to_phrase(dst)}."


def check_answer(user_text, correct, dst):
    """True/False; при неправильной записи числа бросает ConvError."""
    return cv.same_value(user_text, correct, dst)


def _canon_text(s):
    s = (s or "").strip().upper().replace(",", ".")
    if re.fullmatch(r"[0-9A-F]*\.?[0-9A-F]*", s) and s:
        ip, _, fp = s.partition(".")
        return (ip.lstrip("0") or "0") + ("." + fp.rstrip("0") if fp.rstrip("0") else "")
    return s


def answers_match(user_text, correct):
    """Сравнение ответов теста (регистр, пробелы и незначащие нули не важны)."""
    return _canon_text(user_text) == _canon_text(correct)
