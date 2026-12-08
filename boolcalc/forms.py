"""Таблица истинности, СДНФ/СКНФ и минимальные формы (Куайн–Мак-Класки)."""
from itertools import combinations, product

from .expr import evaluate, variables_of

# Порог для точного перебора покрытия; выше — жадный алгоритм.
EXACT_COVER_LIMIT = 15


def truth_table(node, variables):
    rows = []
    for bits in product((0, 1), repeat=len(variables)):
        env = {v: bool(b) for v, b in zip(variables, bits)}
        rows.append({"values": list(bits), "result": int(evaluate(node, env))})
    return rows


def _bits(i, n):
    return format(i, f"0{n}b") if n else ""


# ---------------- Куайн–Мак-Класки (без протокола) ----------------
def _combine(a, b):
    """Склейка двух импликант, различающихся ровно в одном бите."""
    diff = None
    for i, (x, y) in enumerate(zip(a, b)):
        if x == y:
            continue
        if x == "-" or y == "-" or diff is not None:
            return None
        diff = i
    return None if diff is None else a[:diff] + "-" + a[diff + 1:]


def _covers(imp, minterm):
    return all(c == "-" or c == m for c, m in zip(imp, minterm))


def prime_implicants(terms):
    """Все простые импликанты заданного набора минтермов."""
    current = set(terms)
    primes = set()
    while current:
        nxt, used = set(), set()
        for a, b in combinations(sorted(current), 2):
            c = _combine(a, b)
            if c is not None:
                nxt.add(c)
                used.update((a, b))
        primes |= current - used
        current = nxt
    return sorted(primes)


def min_cover(primes, minterms):
    """Покрытие минимальным набором импликант: сначала существенные."""
    cov = {p: frozenset(m for m in minterms if _covers(p, m)) for p in primes}
    uncovered = set(minterms)
    chosen = []

    # 1) существенные импликанты
    while uncovered:
        found = None
        for m in sorted(uncovered):
            cands = [p for p in primes if m in cov[p]]
            if len(cands) == 1:
                found = cands[0]
                break
        if found is None:
            break
        chosen.append(found)
        uncovered -= cov[found]

    # 2) оставшиеся минтермы
    if uncovered:
        rest = [p for p in primes if p not in chosen and cov[p] & uncovered]
        if len(rest) <= EXACT_COVER_LIMIT:
            for k in range(1, len(rest) + 1):
                combo = next(
                    (c for c in combinations(rest, k)
                     if set().union(*(cov[p] for p in c)) >= uncovered),
                    None,
                )
                if combo:
                    chosen.extend(combo)
                    break
        else:
            while uncovered:
                best = max(rest, key=lambda p: len(cov[p] & uncovered))
                chosen.append(best)
                uncovered -= cov[best]
                rest.remove(best)
    return chosen


# ---------------- Строки форм ----------------
def _full_conj(bits, vs):      # минтерм СДНФ
    return " \u2227 ".join(v if b == "1" else "\u00ac" + v for v, b in zip(vs, bits)) or "1"


def _full_disj(bits, vs):      # макстерм СКНФ
    return " \u2228 ".join(v if b == "0" else "\u00ac" + v for v, b in zip(vs, bits)) or "0"


def _imp_conj(p, vs):          # импликанта ДНФ
    return " \u2227 ".join(v if c == "1" else "\u00ac" + v
                           for v, c in zip(vs, p) if c != "-") or "1"


def _imp_disj(p, vs):          # импликанта «нуля» → дизъюнкт КНФ
    return " \u2228 ".join(("\u00ac" + v) if c == "1" else v
                           for v, c in zip(vs, p) if c != "-") or "0"


def build_normal_forms(node):
    vs = sorted(variables_of(node))
    n = len(vs)
    rows = truth_table(node, vs)
    ones = [_bits(i, n) for i, r in enumerate(rows) if r["result"]]
    zeros = [_bits(i, n) for i, r in enumerate(rows) if not r["result"]]

    sdnf = " \u2228 ".join(_full_conj(b, vs) for b in ones) or "0"
    sknf = " \u2227 ".join(f"({_full_disj(b, vs)})" for b in zeros) or "1"

    if not ones:
        mdnf = mcnf = "0"
    elif not zeros:
        mdnf = mcnf = "1"
    else:
        c1 = min_cover(prime_implicants(ones), ones)
        mdnf = " \u2228 ".join(_imp_conj(p, vs) for p in c1)

        c0 = min_cover(prime_implicants(zeros), zeros)
        mcnf = " \u2227 ".join(f"({_imp_disj(p, vs)})" for p in c0)

    return {
        "variables": vs,
        "table": rows,
        "sdnf": sdnf,
        "sknf": sknf,
        "mdnf": mdnf,
        "mcnf": mcnf,
    }