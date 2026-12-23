"""Перевод чисел между системами счисления (основания 2–16) с пошаговым решением.

Числа хранятся как точные дроби (fractions.Fraction), поэтому результаты
вычисляются без ошибок округления.
"""
from dataclasses import dataclass
from fractions import Fraction

DIGITS = "0123456789ABCDEF"
_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

MAX_INT_DIGITS = 32     # максимум цифр в целой части вводимого числа
MAX_FRAC_DIGITS = 16    # максимум цифр в дробной части вводимого числа
FRAC_LIMIT = 8          # сколько знаков оставляем, если дробь получается бесконечной
HARD_FRAC_LIMIT = 64    # защита от слишком длинного вычисления

# склонение названий систем для текста заданий
_ADJ = {2: ("двоичной", "двоичную"), 8: ("восьмеричной", "восьмеричную"),
        10: ("десятичной", "десятичную"), 16: ("шестнадцатеричной", "шестнадцатеричную")}
# группировка цифр: 2 <-> 8 (триады), 2 <-> 16 (тетрады)
GROUP = {(2, 8): 3, (2, 16): 4, (8, 2): 3, (16, 2): 4}


class ConvError(ValueError):
    """Ошибка ввода: текст понятен пользователю."""


def sup(n):
    return str(n).translate(_SUP)


def sub(n):
    return str(n).translate(_SUB)


def from_phrase(base):
    return f"{_ADJ[base][0]} системы счисления" if base in _ADJ else f"системы счисления с основанием {base}"


def to_phrase(base):
    return f"{_ADJ[base][1]} систему счисления" if base in _ADJ else f"систему счисления с основанием {base}"


@dataclass
class Parsed:
    base: int
    sign: int
    ints: list
    fracs: list


def check_base(base):
    if not isinstance(base, int) or not 2 <= base <= 16:
        raise ConvError("основание системы счисления должно быть целым числом от 2 до 16")


def parse_number(text, base):
    """Разбор записи числа. При ошибке бросает ConvError с понятным сообщением."""
    check_base(base)
    s = (text or "").strip().replace(",", ".").replace(" ", "")
    if not s:
        raise ConvError("пустое сообщение, введите число")
    sign = 1
    if s[0] in "+-":
        sign = -1 if s[0] == "-" else 1
        s = s[1:]
    if s.count(".") > 1:
        raise ConvError("в числе может быть только один разделитель дробной части")
    int_s, _, frac_s = s.partition(".")
    if not int_s and not frac_s:
        raise ConvError("в записи нет ни одной цифры")
    values = []
    for ch in (int_s + frac_s).upper():
        v = DIGITS.find(ch)
        if v == -1:
            raise ConvError(f"символ «{ch}» не является цифрой")
        if v >= base:
            raise ConvError(f"цифра «{ch}» недопустима в системе с основанием {base} "
                            f"(допустимы цифры от {DIGITS[0]} до {DIGITS[base - 1]})")
        values.append(v)
    if len(int_s) > MAX_INT_DIGITS or len(frac_s) > MAX_FRAC_DIGITS:
        raise ConvError(f"число слишком длинное (до {MAX_INT_DIGITS} цифр в целой "
                        f"и до {MAX_FRAC_DIGITS} в дробной части)")
    ints = values[:len(int_s)] or [0]
    fracs = values[len(int_s):]
    return Parsed(base, sign, ints, fracs)


def digs(seq):
    return "".join(DIGITS[d] for d in seq)


def normalize(p):
    """Убирает незначащие нули."""
    ints = list(p.ints)
    while len(ints) > 1 and ints[0] == 0:
        ints.pop(0)
    fracs = list(p.fracs)
    while fracs and fracs[-1] == 0:
        fracs.pop()
    sign = p.sign if (any(ints) or fracs) else 1
    return Parsed(p.base, sign, ints, fracs)


def canonical(p):
    p = normalize(p)
    return ("-" if p.sign < 0 else "") + digs(p.ints) + ("." + digs(p.fracs) if p.fracs else "")


def value(p):
    v = Fraction(0)
    for d in p.ints:
        v = v * p.base + d
    f, w = Fraction(0), Fraction(1, p.base)
    for d in p.fracs:
        f += d * w
        w /= p.base
    return p.sign * (v + f)


def int_digits(n, base):
    if n == 0:
        return [0]
    out = []
    while n:
        n, r = divmod(n, base)
        out.append(r)
    return out[::-1]


def frac_digits(fp, base):
    """Цифры дробной части; возвращает (цифры, точно_ли)."""
    out = []
    while fp and len(out) < HARD_FRAC_LIMIT:
        fp *= base
        d = fp.numerator // fp.denominator
        out.append(d)
        fp -= d
    if fp:  # бесконечная дробь — оставляем FRAC_LIMIT знаков
        return out[:FRAC_LIMIT], False
    return out, True


def to_base(v, base):
    """Число (Fraction) -> строка в системе base. Возвращает (строка, точно_ли)."""
    neg = v < 0
    a = abs(v)
    ip = a.numerator // a.denominator
    fd, exact = frac_digits(a - ip, base)
    s = digs(int_digits(ip, base)) + ("." + digs(fd) if fd else "")
    return ("-" if neg and (ip or fd) else "") + s, exact


def dec(v):
    s, exact = to_base(v, 10)
    return s if exact else s + "…"


# ---------------- пошаговое решение ----------------

def _expand_block(p):
    b = p.base
    lines = [f"Переводим {canonical(p)}{sub(b)} в десятичную систему: каждую цифру умножаем на {b} "
             f"в степени её разряда и складываем результаты."]
    n = len(p.ints)
    terms = [(d, n - 1 - i) for i, d in enumerate(p.ints)]
    vals = [Fraction(d) * Fraction(b) ** pw for d, pw in terms]
    lines.append("Целая часть: " + " + ".join(f"{d}·{b}{sup(pw)}" for d, pw in terms)
                 + " = " + " + ".join(dec(x) for x in vals) + " = " + dec(sum(vals)))
    if p.fracs:
        terms = [(d, -(i + 1)) for i, d in enumerate(p.fracs)]
        vals = [Fraction(d) * Fraction(b) ** pw for d, pw in terms]
        lines.append("Дробная часть: " + " + ".join(f"{d}·{b}{sup(pw)}" for d, pw in terms)
                     + " = " + " + ".join(dec(x) for x in vals) + " = " + dec(sum(vals)))
    if any(d >= 10 for d in p.ints + p.fracs):
        lines.append("Буквы-цифры: A = 10, B = 11, C = 12, D = 13, E = 14, F = 15.")
    v = value(p)
    lines.append(f"Итого: {dec(v)}{sub(10)}")
    return "\n".join(lines)


def _from_decimal_blocks(v, dst):
    a = abs(v)
    ip = a.numerator // a.denominator
    fp = a - ip
    blocks = []
    if ip == 0:
        blocks.append("Целая часть равна 0, в результате записываем 0.")
    else:
        lines = [f"Переводим целую часть {ip} в систему с основанием {dst}: делим на {dst} "
                 f"до нуля, остатки читаем снизу вверх."]
        n, rems = ip, []
        while n:
            q, r = divmod(n, dst)
            note = f" ({DIGITS[r]})" if r >= 10 else ""
            lines.append(f"{n} : {dst} = {q}, остаток {r}{note}")
            rems.append(r)
            n = q
        lines.append("Остатки снизу вверх: " + digs(rems[::-1]))
        blocks.append("\n".join(lines))
    if fp:
        fd, exact = frac_digits(fp, dst)
        lines = [f"Переводим дробную часть {dec(fp)}: умножаем на {dst}, целую часть произведения "
                 f"записываем в результат, дробную часть умножаем дальше."]
        cur = fp
        for d in fd[:16]:
            prod = cur * dst
            lines.append(f"{dec(cur)} · {dst} = {dec(prod)} → {DIGITS[d]}")
            cur = prod - d
        if len(fd) > 16:
            lines.append("…")
        lines.append("Дробная часть: 0." + digs(fd))
        if not exact:
            lines.append(f"Дробь не заканчивается, поэтому оставлено {FRAC_LIMIT} знаков (результат приближённый).")
        blocks.append("\n".join(lines))
    return blocks


def _group_blocks(p, src, dst):
    k = GROUP[(src, dst)]
    if src == 2:
        bi = "".join(map(str, p.ints))
        bf = "".join(map(str, p.fracs))
        bi = bi.zfill(-(-len(bi) // k) * k)
        if bf:
            bf = bf.ljust(-(-len(bf) // k) * k, "0")
        gi = [bi[i:i + k] for i in range(0, len(bi), k)]
        gf = [bf[i:i + k] for i in range(0, len(bf), k)]
        kind = "триады" if k == 3 else "тетрады"
        b1 = (f"Разбиваем двоичное число на группы по {k} цифры ({kind}) от запятой; недостающие нули "
              f"добавляем слева у целой части и справа у дробной:\n" + " ".join(gi) + (" , " + " ".join(gf) if gf else ""))
        b2 = f"Каждую группу заменяем одной цифрой системы {dst}:\n" + ", ".join(f"{g} = {DIGITS[int(g, 2)]}" for g in gi + gf)
        return [b1, b2]
    groups = [(DIGITS[d], format(d, f"0{k}b")) for d in p.ints + p.fracs]
    b1 = f"Каждую цифру заменяем группой из {k} двоичных цифр:\n" + ", ".join(f"{c} = {g}" for c, g in groups)
    b2 = "Записываем группы подряд и убираем незначащие нули (слева у целой части, справа у дробной)."
    return [b1, b2]


@dataclass
class Solution:
    src: int
    dst: int
    source: str       # исходное число в каноническом виде
    result: str
    exact: bool
    value: Fraction
    blocks: list

    @property
    def text(self):
        return "\n\n".join(f"{i}) {b}" for i, b in enumerate(self.blocks, 1))

    @property
    def line(self):
        eq = "=" if self.exact else "≈"
        return f"{self.source}{sub(self.src)} {eq} {self.result}{sub(self.dst)}"


def solve(text, src, dst):
    """Перевод числа text из системы src в систему dst."""
    check_base(dst)
    p = normalize(parse_number(text, src))
    v = value(p)
    result, exact = to_base(v, dst)
    if src == dst:
        blocks = ["Основания систем совпадают, поэтому число не меняется."]
    elif (src, dst) in GROUP:
        blocks = _group_blocks(p, src, dst)
    else:
        blocks = []
        if src != 10:
            blocks.append(_expand_block(p))
        if dst != 10:
            blocks += _from_decimal_blocks(v, dst)
    if p.sign < 0 and v != 0:
        blocks.append("Число отрицательное: знак «−» переносим в результат без изменений.")
    return Solution(src, dst, canonical(p), result, exact, v, blocks)


def same_value(a, b, base):
    """Равны ли две записи числа в системе base (с учётом незначащих нулей)."""
    return value(parse_number(a, base)) == value(parse_number(b, base))
