import pytest

from boolcalc.equiv import check_equivalence
from boolcalc.expr import ParseError, Var, parse, to_str
from boolcalc.forms import build_normal_forms
from boolcalc.simplify import simplify_steps


def test_precedence_and_printing():
    assert to_str(parse("A | B & C")) == "A \u2228 B \u2227 C"
    assert to_str(parse("(A | B) & C")) == "(A \u2228 B) \u2227 C"
    assert to_str(parse("!A & B")) == "\u00acA \u2227 B"


def test_implication_right_assoc():
    assert parse("A -> B -> C") == parse("A -> (B -> C)")


def test_syntax_error():
    with pytest.raises(ParseError):
        parse("A & (B")


def test_demorgan_equivalent():
    assert check_equivalence(parse("!(A & B)"), parse("!A | !B"))["equivalent"]


def test_not_equivalent_has_counterexample():
    r = check_equivalence(parse("A & B"), parse("A | B"))
    assert not r["equivalent"]
    assert r["counterexample"] is not None


def test_absorption_and_glue():
    assert simplify_steps(parse("A | (A & B)"))[0] == Var("A")
    assert to_str(simplify_steps(parse("(A & B) | (A & !B)"))[0]) == "A"


@pytest.mark.parametrize("expr", [
    "A ^ B",
    "A -> B",
    "(A <-> B) & C",
    "!(A | B) | (C & !C)",
    "A & B | !A & C",
])
def test_normal_forms_are_equivalent(expr):
    node = parse(expr)
    f = build_normal_forms(node)
    for key in ("sdnf", "sknf", "mdnf", "mcnf"):
        assert check_equivalence(node, parse(f[key]))["equivalent"], key