"""Z3 consolidation pass for fol/rules.fol. Needs z3-solver (optional extra `check`).

Same verdicts as wetwareorg/research first-principles/check.py, scoped to this
ruleset: a rule the definitions alone prove is a tautology; a rule the
definitions plus the rules still standing prove is redundant; the rules that
stand must be satisfiable together. Each solver call times out at 2 s and an
unknown verdict keeps the rule.
"""
import sys

import z3

from .grammar import load, parse

TIMEOUT_MS = 2000
U = z3.DeclareSort("U")
SIG = {}


def sym(name, role, arity):
    if SIG.setdefault(name, (role, arity)) != (role, arity):
        raise ValueError(f"{name} used as {role}/{arity} and as {SIG[name]}")
    if role == "pred":
        return z3.Function(name, *([U] * arity), z3.BoolSort()) if arity else z3.Bool(name)
    return z3.Function(name, *([U] * arity), U) if arity else z3.Const(name, U)


def lt(op):
    return z3.Function("rel_" + {"<": "lt", "<=": "le", ">": "gt", ">=": "ge"}[op], U, U, z3.BoolSort())


def term(t, env):
    if t[0] == "app":
        return sym(t[1], "fn", len(t[2]))(*[term(a, env) for a in t[2]])
    if t[0] == "name":
        return env[t[1]] if t[1] in env else sym(t[1], "fn", 0)
    return sym("lit_" + t[1].strip('"'), "fn", 0)


def to_z3(f, env):
    k = f[0]
    if k in ("forall", "exists"):
        env2 = dict(env)
        bs = []
        for v in f[1]:
            env2[v] = z3.Const(f"{v}!{len(env2)}", U)
            bs.append(env2[v])
        body = to_z3(f[2], env2)
        return z3.ForAll(bs, body) if k == "forall" else z3.Exists(bs, body)
    if k == "<->":
        return to_z3(f[1], env) == to_z3(f[2], env)
    if k == "->":
        return z3.Implies(to_z3(f[1], env), to_z3(f[2], env))
    if k == "|":
        return z3.Or(to_z3(f[1], env), to_z3(f[2], env))
    if k == "&":
        return z3.And(to_z3(f[1], env), to_z3(f[2], env))
    if k == "~":
        return z3.Not(to_z3(f[1], env))
    if k in ("true", "false"):
        return k == "true"
    if k == "pred":
        fn = sym(f[1], "pred", len(f[2]))
        return fn(*[term(a, env) for a in f[2]]) if f[2] else fn
    op, a, b = f[1], term(f[2], env), term(f[3], env)
    if op == "=":
        return a == b
    if op == "!=":
        return a != b
    return lt(op)(a, b)


def solve(assumptions):
    s = z3.Solver()
    s.set("timeout", TIMEOUT_MS)
    s.add(*assumptions)
    return s.check()


def main():
    rows = [(i, t, to_z3(parse(t), {})) for i, t in load()]
    defs = [z for i, _, z in rows if i.startswith("D.")]
    rules = [(i, z) for i, _, z in rows if not i.startswith("D.")]

    fails = []
    for ident, z in rules:
        v = solve(defs + [z3.Not(z)])
        ok = v != z3.unsat
        print(("ok   " if ok else "FAIL ") + f"{ident}: {'tautology' if not ok else 'not a tautology'} ({v})")
        fails += [ident] * (not ok)

    standing = list(rules)
    for ident, z in reversed(rules):
        rest = [rz for ri, rz in standing if ri != ident]
        v = solve(defs + rest + [z3.Not(z)])
        redundant = v == z3.unsat
        print(("FAIL " if redundant else "ok   ") + f"{ident}: {'redundant' if redundant else 'stands'} ({v})")
        if redundant:
            fails.append(ident)
            standing = [(ri, rz) for ri, rz in standing if ri != ident]

    v = solve(defs + [z for _, z in standing])
    print(("ok   " if v == z3.sat else "FAIL ") + f"standing set: {v}")
    fails += ["sat"] * (v != z3.sat)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
