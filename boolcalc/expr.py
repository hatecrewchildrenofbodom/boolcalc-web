"""AST, токенизатор, парсер, печать и вычисление булевых выражений."""
from dataclasses import dataclass
from typing import Tuple


class ParseError(ValueError):
    """Синтаксическая ошибка в булевом выражении."""


# ============================ AST ============================
class Node:
    """Базовый класс узла AST."""

    def children(self) -> Tuple["Node", ...]:
        return ()

    def with_children(self, ch: Tuple["Node", ...]) -> "Node":
        return self


@dataclass(frozen=True)
class Const(Node):
    value: bool


@dataclass(frozen=True)
class Var(Node):
    name: str


@dataclass(frozen=True)
class Not(Node):
    arg: Node

    def children(self):
        return (self.arg,)

    def with_children(self, ch):
        return Not(ch[0])


@dataclass(frozen=True)
class Bin(Node):
    """Бинарная операция. op ∈ {'and', 'or', 'xor', 'imp', 'eq'}."""
    op: str
    left: Node
    right: Node

    def children(self):
        return (self.left, self.right)

    def with_children(self, ch):
        return Bin(self.op, ch[0], ch[1])


# ========================= Токенизатор =========================
_KEYWORDS = {"AND": "AND", "OR": "OR", "XOR": "XOR", "NOT": "NOT"}
_SYMBOLS = [
    ("<->", "EQ"), ("\u2194", "EQ"), ("==", "EQ"),
    ("->", "IMP"), ("\u2192", "IMP"),
    ("\u2228", "OR"), ("|", "OR"), ("+", "OR"),
    ("\u2227", "AND"), ("&", "AND"), ("*", "AND"),
    ("\u2295", "XOR"), ("^", "XOR"),
    ("\u00ac", "NOT"), ("!", "NOT"), ("~", "NOT"),
    ("(", "LP"), (")", "RP"),
]


def tokenize(s: str):
    toks = []
    i = 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
        elif c.isalpha() or c == "_":
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] == "_"):
                j += 1
            word = s[i:j]
            toks.append((_KEYWORDS.get(word.upper(), "VAR"), word, i))
            i = j
        elif c in "01":
            toks.append(("CONST", c, i))
            i += 1
        else:
            for sym, kind in _SYMBOLS:
                if s.startswith(sym, i):
                    toks.append((kind, sym, i))
                    i += len(sym)
                    break
            else:
                raise ParseError(f"Недопустимый символ «{c}» в позиции {i + 1}")
    toks.append(("END", "", len(s)))
    return toks


# ========================== Парсер ==========================
# Приоритеты (от низшего к высшему):
#   ↔  <  →  (правоассоциативна)  <  ∨  <  ⊕  <  ∧  <  ¬
class _Parser:
    def __init__(self, text: str):
        self.toks = tokenize(text)
        self.i = 0

    @property
    def kind(self):
        return self.toks[self.i][0]

    def advance(self):
        tok = self.toks[self.i]
        self.i += 1
        return tok

    def parse(self):
        if self.kind == "END":
            raise ParseError("Пустое выражение")
        node = self.equiv()
        if self.kind != "END":
            _, text, pos = self.toks[self.i]
            raise ParseError(f"Неожиданный символ «{text}» в позиции {pos + 1}")
        return node

    def equiv(self):
        node = self.imp()
        while self.kind == "EQ":
            self.advance()
            node = Bin("eq", node, self.imp())
        return node

    def imp(self):
        node = self.disj()
        if self.kind == "IMP":
            self.advance()
            return Bin("imp", node, self.imp())
        return node

    def disj(self):
        node = self.xor()
        while self.kind == "OR":
            self.advance()
            node = Bin("or", node, self.xor())
        return node

    def xor(self):
        node = self.conj()
        while self.kind == "XOR":
            self.advance()
            node = Bin("xor", node, self.conj())
        return node

    def conj(self):
        node = self.unary()
        while self.kind == "AND":
            self.advance()
            node = Bin("and", node, self.unary())
        return node

    def unary(self):
        if self.kind == "NOT":
            self.advance()
            return Not(self.unary())
        return self.atom()

    def atom(self):
        kind, text, pos = self.toks[self.i]
        if kind == "VAR":
            self.advance()
            return Var(text)
        if kind == "CONST":
            self.advance()
            return Const(text == "1")
        if kind == "LP":
            self.advance()
            node = self.equiv()
            if self.kind != "RP":
                raise ParseError("Не хватает закрывающей скобки «)»")
            self.advance()
            return node
        if kind == "END":
            raise ParseError("Неожиданный конец выражения")
        raise ParseError(f"Неожиданный символ «{text}» в позиции {pos + 1}")


def parse(text: str) -> Node:
    return _Parser(text).parse()


# ========================== Печать ==========================
_PREC = {"eq": 1, "imp": 2, "or": 3, "xor": 4, "and": 5}
_SYM = {"eq": "\u2194", "imp": "\u2192", "or": "\u2228", "xor": "\u2295", "and": "\u2227"}
_NOT_PREC = 6


def to_str(node: Node) -> str:
    """Печать с минимально необходимыми скобками."""
    def go(n, need):
        if isinstance(n, Var):
            return n.name
        if isinstance(n, Const):
            return "1" if n.value else "0"
        if isinstance(n, Not):
            return "\u00ac" + go(n.arg, _NOT_PREC)
        p = _PREC[n.op]
        lp, rp = (p + 1, p) if n.op == "imp" else (p, p + 1)
        s = f"{go(n.left, lp)} {_SYM[n.op]} {go(n.right, rp)}"
        return f"({s})" if p < need else s
    return go(node, 0)


_NAMES = {"and": "И (\u2227)", "or": "ИЛИ (\u2228)", "xor": "XOR (\u2295)",
          "imp": "Импликация (\u2192)", "eq": "Эквивалентность (\u2194)"}


def tree_text(node: Node) -> str:
    """Текстовое дерево разбора (для режима обучения)."""
    lines = []

    def go(n, depth):
        pad = "    " * depth
        if isinstance(n, Var):
            lines.append(pad + n.name)
        elif isinstance(n, Const):
            lines.append(pad + ("1" if n.value else "0"))
        elif isinstance(n, Not):
            lines.append(pad + "НЕ (\u00ac)")
            go(n.arg, depth + 1)
        else:
            lines.append(pad + _NAMES[n.op])
            go(n.left, depth + 1)
            go(n.right, depth + 1)

    go(node, 0)
    return "\n".join(lines)


# ========================= Вычисление =========================
def variables_of(node: Node) -> set:
    if isinstance(node, Var):
        return {node.name}
    out = set()
    for c in node.children():
        out |= variables_of(c)
    return out


def evaluate(node: Node, env: dict) -> bool:
    if isinstance(node, Const):
        return node.value
    if isinstance(node, Var):
        return env[node.name]
    if isinstance(node, Not):
        return not evaluate(node.arg, env)
    a = evaluate(node.left, env)
    b = evaluate(node.right, env)
    return {
        "and": a and b,
        "or": a or b,
        "xor": a != b,
        "imp": (not a) or b,
        "eq": a == b,
    }[node.op]