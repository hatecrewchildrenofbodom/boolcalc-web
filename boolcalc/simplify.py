"""Упрощение по законам булевой алгебры с журналом шагов."""
from .expr import Bin, Const, Not, to_str


def _is_bin(n, *ops):
    return isinstance(n, Bin) and (not ops or n.op in ops)


def _is_const(n, v):
    return isinstance(n, Const) and n.value == v


def _dual(op):
    return "or" if op == "and" else "and"


def _complementary(a, b):
    return a == Not(b) or b == Not(a)


# ----------------- Правила: узел -> новый узел | None -----------------
# 1. Раскрытие «лишних» операций
def r_expand_imp(n):
    return Bin("or", Not(n.left), n.right) if _is_bin(n, "imp") else None


def r_expand_eq(n):
    if not _is_bin(n, "eq"):
        return None
    a, b = n.left, n.right
    return Bin("or", Bin("and", a, b), Bin("and", Not(a), Not(b)))


def r_expand_xor(n):
    if not _is_bin(n, "xor"):
        return None
    a, b = n.left, n.right
    return Bin("or", Bin("and", a, Not(b)), Bin("and", Not(a), b))


# 2. Отрицания
def r_dneg(n):
    if isinstance(n, Not) and isinstance(n.arg, Not):
        return n.arg.arg
    return None


def r_demorgan_and(n):
    if isinstance(n, Not) and _is_bin(n.arg, "and"):
        return Bin("or", Not(n.arg.left), Not(n.arg.right))
    return None


def r_demorgan_or(n):
    if isinstance(n, Not) and _is_bin(n.arg, "or"):
        return Bin("and", Not(n.arg.left), Not(n.arg.right))
    return None


def r_not_const(n):
    if isinstance(n, Not) and isinstance(n.arg, Const):
        return Const(not n.arg.value)
    return None


# 3. Константы
def r_identity(n):
    if _is_bin(n, "and"):
        if _is_const(n.right, True):
            return n.left
        if _is_const(n.left, True):
            return n.right
    if _is_bin(n, "or"):
        if _is_const(n.right, False):
            return n.left
        if _is_const(n.left, False):
            return n.right
    return None


def r_domination(n):
    if _is_bin(n, "and") and (_is_const(n.left, False) or _is_const(n.right, False)):
        return Const(False)
    if _is_bin(n, "or") and (_is_const(n.left, True) or _is_const(n.right, True)):
        return Const(True)
    return None


# 4. Идемпотентность, противоречие, поглощение, склеивание
def r_idempotent(n):
    if _is_bin(n, "and", "or") and n.left == n.right:
        return n.left
    return None


def r_complement(n):
    if _is_bin(n, "and") and _complementary(n.left, n.right):
        return Const(False)
    if _is_bin(n, "or") and _complementary(n.left, n.right):
        return Const(True)
    return None


def r_absorption(n):
    """a ∨ (a ∧ b) = a;  a ∧ (a ∨ b) = a."""
    if not _is_bin(n, "and", "or"):
        return None
    dual = _dual(n.op)
    for a, b in ((n.left, n.right), (n.right, n.left)):
        if _is_bin(b, dual) and a in (b.left, b.right):
            return a
    return None


def r_absorption_neg(n):
    """a ∨ (¬a ∧ b) = a ∨ b;  a ∧ (¬a ∨ b) = a ∧ b."""
    if not _is_bin(n, "and", "or"):
        return None
    dual = _dual(n.op)
    for a, b in ((n.left, n.right), (n.right, n.left)):
        if _is_bin(b, dual):
            for lit, other in ((b.left, b.right), (b.right, b.left)):
                if lit == Not(a):
                    return Bin(n.op, a, other)
    return None


def r_glue(n):
    """(x ∧ y) ∨ (x ∧ ¬y) = x;  (x ∨ y) ∧ (x ∨ ¬y) = x."""
    if not _is_bin(n, "and", "or"):
        return None
    inner = _dual(n.op)
    L, R = n.left, n.right
    if not (_is_bin(L, inner) and _is_bin(R, inner)):
        return None
    for c1 in (L.left, L.right):
        for c2 in (R.left, R.right):
            o1 = L.right if c1 == L.left else L.left
            o2 = R.right if c2 == R.left else R.left
            if c1 == c2 and _complementary(o1, o2):
                return c1
    return None


RULES = [
    ("expand_imp", "Импликация: a \u2192 b = \u00aca \u2228 b", r_expand_imp),
    ("expand_eq", "Эквивалентность: a \u2194 b = (a \u2227 b) \u2228 (\u00aca \u2227 \u00acb)", r_expand_eq),
    ("expand_xor", "XOR: a \u2295 b = (a \u2227 \u00acb) \u2228 (\u00aca \u2227 b)", r_expand_xor),
    ("dneg", "Двойное отрицание: \u00ac\u00aca = a", r_dneg),
    ("demorgan_and", "Де Морган: \u00ac(a \u2227 b) = \u00aca \u2228 \u00acb", r_demorgan_and),
    ("demorgan_or", "Де Морган: \u00ac(a \u2228 b) = \u00aca \u2227 \u00acb", r_demorgan_or),
    ("not_const", "Отрицание констант: \u00ac0 = 1, \u00ac1 = 0", r_not_const),
    ("identity", "Нейтральный элемент: a \u2227 1 = a, a \u2228 0 = a", r_identity),
    ("domination", "Доминирование: a \u2227 0 = 0, a \u2228 1 = 1", r_domination),
    ("idempotent", "Идемпотентность: a \u2227 a = a, a \u2228 a = a", r_idempotent),
    ("complement", "Противоречие и исключённое третье: a \u2227 \u00aca = 0, a \u2228 \u00aca = 1", r_complement),
    ("absorption", "Поглощение: a \u2228 (a \u2227 b) = a, a \u2227 (a \u2228 b) = a", r_absorption),
    ("absorption_neg", "Поглощение с отрицанием: a \u2228 (\u00aca \u2227 b) = a \u2228 b", r_absorption_neg),
    ("glue", "Склеивание: (a \u2227 b) \u2228 (a \u2227 \u00acb) = a", r_glue),
]
TITLES = {key: title for key, title, _ in RULES}


def _rewrite_once(node):
    """Находит первое применимое правило (сверху вниз). Возвращает (key, новый_узел)."""
    for key, _, fn in RULES:
        res = fn(node)
        if res is not None:
            return key, res
    ch = node.children()
    for i, c in enumerate(ch):
        r = _rewrite_once(c)
        if r is not None:
            new_ch = list(ch)
            new_ch[i] = r[1]
            return r[0], node.with_children(tuple(new_ch))
    return None


def simplify_steps(node, max_steps=200):
    """Возвращает (упрощённый_узел, список шагов)."""
    cur = node
    steps = [{"expr": to_str(cur), "rule": None, "title": "Исходное выражение"}]
    for _ in range(max_steps):
        r = _rewrite_once(cur)
        if r is None:
            break
        key, cur = r
        steps.append({"expr": to_str(cur), "rule": key, "title": TITLES[key]})
    return cur, steps