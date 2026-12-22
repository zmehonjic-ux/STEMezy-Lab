"""Exact, domain-aware checks of structured root lists."""
import ast
import re
import sympy as sp

X = sp.Symbol("x")


def equation(coeff):
    """Write ax² + bx + c = 0 without zero terms and coefficients of 1."""
    terms = []
    for n, suffix in zip(coeff, ("x²", "x", "")):
        if not n:
            continue
        sign = (" − " if n < 0 else " + ") if terms else ("−" if n < 0 else "")
        terms.append(sign + ("" if suffix and abs(n) == 1 else str(abs(n))) + suffix)
    return "".join(terms) + " = 0"


def solve(coefficients, domain):
    if domain not in ("real", "complex") or len(coefficients) != 3:
        raise ValueError("Expected three coefficients and real or complex domain")
    if any(type(v) is not int or abs(v) > 10**8 for v in coefficients):
        raise ValueError("Use bounded integer coefficients")
    a, b, c = coefficients
    if not (a or b):
        raise ValueError("Constant equation requires separate review")
    field = sp.S.Reals if domain == "real" else sp.S.Complexes
    return sp.solveset(a*X**2 + b*X + c, X, domain=field)


def parse(text):
    """Restricted arithmetic grammar. Never evaluate arbitrary Python input."""
    if not isinstance(text, str) or not 0 < len(text) <= 96:
        raise ValueError("Invalid expression length")
    src = text.strip().replace("−", "-")
    if "," in src:
        # A comma is permitted only in one unambiguous decimal literal.
        if not re.fullmatch(r"[+-]?[0-9]+,[0-9]+", src) or len(src.split(",")[1]) == 3:
            raise ValueError("Use one root per field and a decimal point")
        src = src.replace(",", ".")
    if not re.fullmatch(r"[0-9 +*/().isqrtI-]+", src):
        raise ValueError("Unsupported notation")
    tree = ast.parse(src, mode="eval")
    if len(list(ast.walk(tree))) > 40:
        raise ValueError("Expression too long")

    def read(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            token = ast.get_source_segment(src, node)
            if len(token) <= 18:
                return sp.Rational(token)
        if isinstance(node, ast.Name) and node.id in ("I", "i"):
            return sp.I
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return (-1 if isinstance(node.op, ast.USub) else 1) * read(node.operand)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "sqrt" and len(node.args) == 1 and not node.keywords):
            val = read(node.args[0])
            if val.is_Rational and max(abs(val.p), val.q) <= 5 * 10**16:
                return sp.sqrt(val)
        if isinstance(node, ast.BinOp):
            left, right = read(node.left), read(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div) and right.is_Rational and right != 0:
                return left / right
        raise ValueError("Unsupported expression")
    return sp.expand(read(tree.body))


def check(coefficients, domain, answer):
    expected = solve(coefficients, domain)
    if isinstance(answer, str):
        answer = answer.strip()
    if isinstance(answer, list) and len(answer) == 1 and isinstance(answer[0], str):
        if not answer[0].strip():
            return "unanswered"
    if answer is None or answer == "":
        return "unanswered"
    if domain == "real" and answer == "no real solutions":
        answer = []
    if answer == "∅":
        answer = []
    if not isinstance(answer, list) or len(answer) > 8:
        return "unsupported"
    try:
        values = [parse(x) for x in answer]
    except (ValueError, ArithmeticError, SyntaxError, TypeError):
        return "unsupported"
    if domain == "real" and any(v.is_real is not True for v in values):
        return "unsupported"
    actual = sp.FiniteSet(*values)
    return "correct" if actual == expected else "incorrect"
