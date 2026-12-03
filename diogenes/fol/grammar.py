"""Grammar and closure check for fol/rules.fol, with no solver dependency.

The Z3 pass (tautology, redundancy, satisfiability) lives in check.py and needs
z3-solver. This module is what CI runs unconditionally: every formula parses in
janeway's FOL grammar, is closed, and every name keeps one role and one arity.
"""
import re
from pathlib import Path

TOK = re.compile(r'\s*(<->|->|!=|<=|>=|[()~&|,.=<>]|"[^"]*"|[A-Za-z_][A-Za-z0-9_]*|[0-9]+)')
HERE = Path(__file__).resolve().parent


def lex(s):
    out, i = [], 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m or m.end() == i:
            if s[i:].strip() == "":
                break
            raise ValueError(f"bad token at {s[i:i + 10]!r}")
        out.append(m.group(1))
        i = m.end()
    return out


class Parser:
    """quantifier < <-> < -> (right) < | < & < ~ < atom."""

    def __init__(self, s):
        self.t, self.i = lex(s), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def eat(self, x=None):
        tok = self.peek()
        if x is not None and tok != x:
            raise ValueError(f"expected {x!r}, got {tok!r}")
        self.i += 1
        return tok

    def formula(self):
        if self.peek() in ("forall", "exists"):
            q = self.eat()
            vs = [self.eat()]
            while self.peek() == ",":
                self.eat()
                vs.append(self.eat())
            self.eat(".")
            return (q, vs, self.formula())
        return self._iff()

    def _iff(self):
        a = self._imp()
        while self.peek() == "<->":
            self.eat()
            a = ("<->", a, self._imp())
        return a

    def _imp(self):
        a = self._disj()
        if self.peek() == "->":
            self.eat()
            return ("->", a, self._imp())
        return a

    def _disj(self):
        a = self._conj()
        while self.peek() == "|":
            self.eat()
            a = ("|", a, self._conj())
        return a

    def _conj(self):
        a = self._unary()
        while self.peek() == "&":
            self.eat()
            a = ("&", a, self._unary())
        return a

    def _unary(self):
        tok = self.peek()
        if tok == "~":
            self.eat()
            return ("~", self._unary())
        if tok in ("forall", "exists"):
            return self.formula()
        if tok == "(":
            self.eat()
            f = self.formula()
            self.eat(")")
            return f
        if tok in ("true", "false"):
            self.eat()
            return (tok,)
        t = self._term()
        if t[0] == "app" and self.peek() not in ("=", "!=", "<", "<=", ">", ">="):
            return ("pred", t[1], t[2])
        op = self.eat()
        if op not in ("=", "!=", "<", "<=", ">", ">="):
            raise ValueError(f"expected a relation, got {op!r}")
        return ("rel", op, t, self._term())

    def _term(self):
        tok = self.eat()
        if tok is None or tok in ("forall", "exists", "true", "false"):
            raise ValueError(f"expected a term, got {tok!r}")
        if tok == "(":
            t = self._term()
            self.eat(")")
            return t
        if tok.startswith('"') or tok.isdigit():
            return ("lit", tok)
        if self.peek() == "(":
            self.eat()
            args = [self._term()]
            while self.peek() == ",":
                self.eat()
                args.append(self._term())
            self.eat(")")
            return ("app", tok, args)
        return ("name", tok)


def parse(s):
    p = Parser(s)
    f = p.formula()
    if p.peek() is not None:
        raise ValueError(f"trailing {p.peek()!r}")
    return f


def load(path=None):
    """Return [(id, formula_text)] for every non-comment line."""
    text = (Path(path) if path else HERE / "rules.fol").read_text()
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        ident, formula = line.split(" : ", 1)
        rows.append((ident.split()[0], formula))
    return rows


def check(path=None):
    """Parse every line and enforce closure plus one role/arity per name.

    Returns the signature. Raises ValueError on the first violation.
    """
    sig = {}

    def term(t, bound):
        if t[0] == "app":
            if sig.setdefault(t[1], ("fn", len(t[2]))) != ("fn", len(t[2])):
                raise ValueError(f"{t[1]} changes role or arity")
            for a in t[2]:
                term(a, bound)
        elif t[0] == "name" and t[1] not in bound:
            if sig.setdefault(t[1], ("fn", 0)) != ("fn", 0):
                raise ValueError(f"{t[1]} is free but not a constant")

    def walk(f, bound):
        k = f[0]
        if k in ("forall", "exists"):
            walk(f[2], bound | set(f[1]))
        elif k in ("<->", "->", "|", "&"):
            walk(f[1], bound)
            walk(f[2], bound)
        elif k == "~":
            walk(f[1], bound)
        elif k == "pred":
            if sig.setdefault(f[1], ("pred", len(f[2]))) != ("pred", len(f[2])):
                raise ValueError(f"{f[1]} changes role or arity")
            for a in f[2]:
                term(a, bound)
        elif k == "rel":
            term(f[2], bound)
            term(f[3], bound)

    rows = load(path)
    for ident, formula in rows:
        walk(parse(formula), set())
    return rows, sig


def main():
    rows, sig = check()
    print(f"ok   {len(rows)} closed formulas, {len(sig)} typed symbols")


if __name__ == "__main__":
    main()
