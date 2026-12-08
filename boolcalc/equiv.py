"""Проверка эквивалентности полным перебором наборов переменных."""
from itertools import product

from .expr import evaluate, variables_of


def check_equivalence(a, b):
    vs = sorted(variables_of(a) | variables_of(b))
    table = []
    counter = None
    for bits in product((0, 1), repeat=len(vs)):
        env = {v: bool(x) for v, x in zip(vs, bits)}
        va = int(evaluate(a, env))
        vb = int(evaluate(b, env))
        table.append({"values": list(bits), "a": va, "b": vb})
        if va != vb and counter is None:
            counter = {"env": dict(zip(vs, bits)), "a": va, "b": vb}
    return {
        "equivalent": counter is None,
        "variables": vs,
        "table": table,
        "counterexample": counter,
    }