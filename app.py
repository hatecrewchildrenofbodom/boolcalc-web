from flask import Flask, jsonify, render_template, request

from boolcalc.equiv import check_equivalence
from boolcalc.expr import ParseError, parse, to_str, tree_text, variables_of
from boolcalc.forms import build_normal_forms
from boolcalc.simplify import simplify_steps

MAX_VARS = 10
app = Flask(__name__)


def _error(msg):
    return jsonify(error=msg), 400


def _check_vars(*nodes):
    n = len(set().union(*(variables_of(x) for x in nodes)))
    if n > MAX_VARS:
        raise ParseError(f"Слишком много переменных ({n}), максимум {MAX_VARS}")


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def api_analyze():
    data = request.get_json(silent=True) or {}
    learning = bool(data.get("learning"))
    try:
        node = parse(str(data.get("expr") or ""))
        _check_vars(node)
    except ParseError as e:
        return _error(str(e))

    forms = build_normal_forms(node)
    simplified, steps = simplify_steps(node)

    result = {
        "input": to_str(node),
        "variables": forms["variables"],
        "table": forms["table"],
        "sdnf": forms["sdnf"],
        "sknf": forms["sknf"],
        "mdnf": forms["mdnf"],
        "mcnf": forms["mcnf"],
        "simplified": to_str(simplified),
        "verified": check_equivalence(node, simplified)["equivalent"],
    }
    if learning:
        result["tree"] = tree_text(node)
        result["simplify_steps"] = steps
    return jsonify(result)


@app.post("/api/equivalence")
def api_equivalence():
    data = request.get_json(silent=True) or {}
    try:
        a = parse(str(data.get("expr1") or ""))
        b = parse(str(data.get("expr2") or ""))
        _check_vars(a, b)
    except ParseError as e:
        return _error(str(e))

    res = check_equivalence(a, b)
    res["expr1"] = to_str(a)
    res["expr2"] = to_str(b)
    return jsonify(res)


if __name__ == "__main__":
    app.run(debug=True)