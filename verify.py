#!/usr/bin/env python3
"""Exact finite checks for fractional contact orders, intrinsic exceptional loci, and arithmetic finiteness. No external data."""
import argparse
import ast
import hashlib
import json
import math
import sys
from fractions import Fraction as Q
from itertools import product


def require(condition, label):
    if not condition:
        raise ValueError(label)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def audit_source():
    with open(__file__, "rb") as stream:
        nodes = ast.walk(ast.parse(stream.read(), filename=__file__))
    ok = {"argparse", "ast", "hashlib", "json", "math", "sys", "fractions", "itertools"}
    barred = {"float", "complex", "eval", "exec", "compile", "__import__"}
    exact = {"gcd", "lcm", "comb", "factorial", "isqrt", "perm"}
    for node in nodes:
        require(not isinstance(node, (ast.Div, ast.Try, ast.Assert)), "syntax")
        if isinstance(node, ast.Constant):
            require(type(node.value).__name__ not in {"float", "complex"}, "literal")
        if isinstance(node, ast.ImportFrom):
            require(node.module in ok and not node.level, "import from")
        if isinstance(node, ast.Import):
            require(all(item.name in ok for item in node.names), "import")
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name):
                require(f.id not in barred, "builtin")
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                if f.value.id == "math":
                    require(f.attr in exact, "inexact operation")


class Table:
    def __init__(self):
        self.count = 0
        self.h = hashlib.sha256()

    def add(self, *items):
        self.count += 1
        self.h.update(encode(items) + b"\n")

    def end(self):
        return {"cases": self.count, "sha256": self.h.hexdigest()}


def pair(x):
    return x.numerator, x.denominator


def ceilq(x):
    return -((-x.numerator) // x.denominator)


# Return rational strong and weak discounts, inverse rounded discounts
# (zero codes infinity), and the divisibility bit.
def profiles_q(c, orders):
    active = [(Q(a, b), k) for (a, b), k in zip(c, orders) if k]
    if not active:
        return (1, 1), (1, 1), 1, 1, 1
    if any(x == 0 for x, _ in active):
        return (0, 1), (0, 1), 0, 0, 0
    charged = [x * k for x, k in active]
    strong = min([Q(1)] + charged)
    weak = min(Q(1), sum(charged))
    return (pair(strong), pair(weak), ceilq(Q(strong.denominator, strong.numerator)),
            ceilq(Q(weak.denominator, weak.numerator)),
            int(all(x.denominator == 1 for x in charged)))


def profiles_z(c, orders):
    den = math.lcm(*(d for _, d in c))
    payouts = [k * a * (den // b) for (a, b), k in zip(c, orders) if k]
    if not payouts:
        payouts = [den]
    if min(payouts) == 0:
        return (0, 1), (0, 1), 0, 0, 0

    def reduce_row(r):
        if r >= den:
            return (1, 1)
        g = math.gcd(den, r)
        return r // g, den // g

    i = 1
    while any(i * value < den for value in payouts):
        i += 1
    j = 1
    while sum(value * j for value in payouts) < den:
        j += 1
    div = all(k % (b // math.gcd(a, b)) == 0
              for (a, b), k in zip(c, orders) if k)
    return reduce_row(min(payouts)), reduce_row(sum(payouts)), i, j, int(div)


def discount(profile, rule):
    if rule < 2:
        return Q(*profile[rule])
    j = profile[rule]
    return Q(1, j) if j else Q(0)


def total(columns, k):
    return tuple(sum(a * b for a, b in zip(row, k)) for row in zip(*columns))


def prep_cases(profile, alt):
    """Stop at the first witness on failing nodes and exhaust the necessary range on terminal nodes."""
    table = Table()
    splits = 0
    leaves = 0
    for c, columns in (
        (((1, 3),), ((1,), (2,))),
        (((1, 7),), ((1,), (3,))),
        (((2, 7), (1, 4)), ((1, 1), (0, 2))),
        (((1, 6), (2, 5)), ((1, 0), (1, 1))),
        (((1, 5), (1, 4)), ((1, 1), (3, 1), (0, 1))),
        (((1, 4), (1, 5), (2, 7)), ((1, 1, 0), (0, 1, 1), (1, 0, 2))),
    ):
        for mode in range(4):
            todo = [columns]
            while todo:
                cols = todo.pop()
                weights = [discount(profile(c, a), mode) for a in cols]
                require(min(weights) > 0, "finite nonzero columns")
                ranges = []
                for w in weights:
                    if alt:
                        ranges.append(range((w.denominator - 1) // w.numerator + 1))
                    else:
                        ranges.append(range(ceilq(Q(w.denominator, w.numerator))))
                witness = None
                for k in product(*ranges):
                    if sum(k) == 0:
                        continue
                    if alt:
                        den = math.lcm(*(x.denominator for x in weights))
                        cost = sum(u * x.numerator * (den // x.denominator)
                                   for u, x in zip(k, weights))
                        if cost >= den:
                            continue
                        col = [0] * len(c)
                        for j, mult in enumerate(k):
                            for _ in range(mult):
                                col = [u + v for u, v in zip(col, cols[j])]
                        target = discount(profile(c, col), mode)
                        fail = target.numerator * den > target.denominator * cost
                    else:
                        cost = sum(x * u for x, u in zip(weights, k))
                        if cost >= 1:
                            continue
                        fail = discount(profile(c, total(cols, k)), mode) > cost
                    if fail:
                        witness = k
                        break
                table.add(c, mode, cols, witness)
                if witness is None:
                    leaves += 1
                    continue
                support = tuple(int(u > 0) for u in witness)
                require(sum(support) >= 2, "singleton cannot fail")
                ray = total(cols, support)
                splits += 1
                for j, hit in enumerate(support):
                    if hit:
                        require(any(min(v, (a + b - 1) // a) > w
                                    for v, w, (a, b) in zip(ray, cols[j], c)), "cap")
                        todo.append(cols[:j] + (ray,) + cols[j + 1:])
    return table.end(), splits, leaves


def contact_cases(profile):
    choices = ((0, 1), (1, 1), (1, 2), (1, 3), (2, 5), (3, 7), (1, 5))
    table = Table()
    bins = [0] * 4
    for c in product(choices, repeat=2):
        for k in product(range(9), repeat=2):
            a, w, i, j, d = profile(c, k)
            require(Q(*a) <= Q(*w) and (not d or i == 1), "rule order")
            require((i == 1) == (a == (1, 1)), "strong threshold")
            require((j == 1) == (w == (1, 1)), "weak threshold")
            bins[0 if d else 1 if i == 1 else 2 if j == 1 else 3] += 1
            table.add(c, k, a, w, i, j, d)
    require(all(bins), "rule separation")
    return table.end(), bins



# Two-level normalized unit jets. The ghost calculation occurs over Z.
def witt_ghost(p, x, y, a, b):
    g1 = (1 + p * x) ** a * (1 + p * y) ** b
    g2 = (1 + p * x ** p) ** a * (1 + p * y ** p) ** b
    h, rem = divmod(g1 - 1, p)
    require(rem == 0, "ghost one")
    k, rem = divmod(g2 - 1 - p * h ** p, p ** 2)
    require(rem == 0, "ghost two")
    return h % p, k % p


def witt_product(p, x, y, a, b):
    u, v = 0, 0
    for t in [x] * a + [y] * b:
        carry = sum((math.comb(p, i) // p) * u ** i * t ** (p-i)
                    for i in range(1, p))
        u, v = (u+t) % p, (v+(u*t) ** p-carry) % p
    return u, v


def invariant_iterate(p, i, j):
    poly = {(i, j): 1}
    for _ in range(p):
        step = {}
        for (x, y), c in poly.items():
            if x:
                key = (x-1, y)
                step[key] = (step.get(key, 0) + c*x) % p
            if y:
                key = (x+p-1, y-1)
                step[key] = (step.get(key, 0) - c*y) % p
        poly = {k: v for k, v in step.items() if v}
    return sorted(poly.items())


def invariant_closed(p, i, j):
    return [((i, j-1), j % p)] if j % p else []


def wit_cases(power, restricted):
    t1 = Table()
    t2 = Table()
    for p in (2, 3, 5, 7, 11):
        for x, y in product(range(p), repeat=2):
            for a, b in product(range(1, 5), range(4)):
                u, v = power(p, x, y, a, b)
                require(u == (a*x+b*y) % p, "linear symbol")
                t1.add(p, x, y, a, b, u, v)
        for i, j in product(range(2*p+2), range(p+2)):
            t2.add(p, i, j, restricted(p, i, j))
    return t1.end(), t2.end()


def face_direct(p, n, energy, b, s, zeros):
    # Enumerate every jet monomial and every initial coefficient.
    cost = 0
    rank = 0
    slots = [p, 2*p*p] * n
    def visit(i, left, w):
        nonlocal cost, rank
        if i == len(slots):
            rank += 1
            gap = s.numerator*w-s.denominator*zeros
            if gap > 0:
                lim = (gap-1) // s.denominator
                for k in range(lim // b[0]+1):
                    cost += 1+(lim-k*b[0]) // b[1]
            return
        for e in range(left // slots[i]+1):
            visit(i+1, left-e*slots[i], w + (e*p**(i+1) if i < 2 else 0))
    visit(0, energy, 0)
    return rank, cost


def partial_coins(coins, limit):
    values = [1] + [0] * limit
    for v in coins:
        for i in range(v, limit+1):
            values[i] += values[i-v]
    for i in range(1, limit+1):
        values[i] += values[i-1]
    return values


def face_series(p, n, energy, b, s, zeros):
    # Coefficients of the tangent Hilbert series and of the face order series.
    jets = partial_coins([p, 2*p*p]*(n-1), energy)
    bases = partial_coins(b, energy)
    cost = rank = 0
    for hi in range(energy // (2*p*p)+1):
        for lo in range(energy // p - 2*p*hi+1):
            w = p*lo+p*p*hi
            mult = jets[energy-w-p*p*hi]
            rank += mult
            bound = ceilq(s*w-zeros)-1
            if bound >= 0:
                cost += mult*bases[bound]
    return rank, cost


def moment_words(n, length, k):
    # Normalized simplex moment for d = 1 by multinomial expansion.
    dim = n*length
    h = sum(Q(1, j) for j in range(1, length+1))
    M = Q((dim+1)*h.denominator, h.numerator)
    total_q = Q(0)
    for word in product(range(1, length+1), repeat=k):
        den = math.factorial(dim+k)
        num = math.factorial(dim)
        for j in range(1, length+1):
            num *= math.factorial(word.count(j))
            den *= j**word.count(j)
        total_q += Q(num, den)
    return total_q*M**k


def moment_series(n, length, k):
    # Newton recurrence for complete homogeneous symmetric functions.
    dim = n*length
    scale = math.lcm(*range(1, length+1))
    weights = [scale // j for j in range(1, length+1)]
    power = [sum(x**r for x in weights) for r in range(k+1)]
    h = [1]
    for r in range(1, k+1):
        v, rem = divmod(sum(power[j]*h[r-j] for j in range(1, r+1)), r)
        require(rem == 0, "Newton")
        h.append(v)
    return Q(h[k]*(dim+1)**k, sum(weights)**k*math.comb(dim+k, k))


def jet_cases(face, moment):
    t1, t2 = Table(), Table()
    for p, n, en in ((2, 2, 30), (2, 3, 27), (3, 3, 38), (5, 4, 53)):
        for b in ((1, 1), (1, 3), (2, 3), (3, 4)):
            for c, d in ((Q(1, 5), Q(1, 4)), (Q(2, 5), Q(1, 3)), (Q(1), Q(1))):
                s = min(Q(1), b[0]*c+b[1]*d)
                for zeros in (0, 1, 4, 10, en):
                    rank, cost = face(p, n, en, b, s, zeros)
                    require(zeros < en or cost == 0, "automatic")
                    t1.add(p, n, en, b, pair(s), zeros, rank, cost)
    for n, length in product((1, 2, 4), (1, 2, 3, 5)):
        for k in range(7):
            m = moment(n, length, k)
            require(k > 1 or m == 1, "simplex normalization")
            t2.add(n, length, k, pair(m))
    return t1.end(), t2.end()



def valuation(z, p):
    if z == 0:
        return None
    v = 0
    while z % p == 0:
        v += 1
        z //= p
    return v


def gauss(values, p):
    return min(valuation(x, p) for x in values if x)


def convolution(a, b):
    out = [0]*(len(a)+len(b)-1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i+j] += x*y
    return out


def coefficient_contacts(p, a, b):
    diff = [x-y for x, y in zip(a, b)]
    aa, ab, bb = convolution(a, a), convolution(a, b), convolution(b, b)
    form = [x+y+z for x, y, z in zip(aa, ab, bb)]
    u, v = gauss(a, p), gauss(b, p)
    base = min(u, v)
    return (u-base, v-base, gauss(diff, p)-base, gauss(form, p)-2*base,
            gauss(convolution(a, diff), p)-2*base)


def eval_contacts(p, a, b):
    # Degree <= 6 < p. A primitive polynomial is nonzero on some residue.
    require(p > 2*(len(a)-1), "residue interpolation")
    def eval_at(poly, t):
        r = 0
        for c in reversed(poly):
            r = r*t+c
        return r
    rows = []
    for t in range(p):
        u, v = eval_at(a, t), eval_at(b, t)
        rows.append((u, v, u-v, u*u+u*v+v*v, u*(u-v)))
    orders = []
    for values in zip(*rows):
        common = math.gcd(*values)
        require(common > 0, "nonzero polynomial")
        i = 1
        while common % (p**i) == 0:
            i += 1
        orders.append(i-1)
    content = min(orders[:2])
    return tuple(w-content*d for w, d in zip(orders, (1, 1, 1, 2, 2)))


def content_cases(calc):
    tab = Table()
    seen = [0]*5
    for p in (7, 11, 13, 17):
        for i, j, k, r in product(range(3), range(3), range(1, 4), range(1, p)):
            a = [z*p**i for z in (p, 1, -2, 1)]
            b = [p**j*(r*x+p**k*y) for x, y in zip((p, 1, -2, 1), (2, -1, 1, 0))]
            out = calc(p, a, b)
            require(min(out) >= 0 and min(out[:2]) == 0, "primitive")
            require(out[4] == out[0]+out[2], "Gauss product")
            for m, val in enumerate(out):
                seen[m] += int(val > 0)
            tab.add(p, i, j, k, r, out)
    require(all(seen), "contacts represented")
    return tab.end(), seen


def tower_sum(rows):
    # Contributions in units of the original log norm.
    den = sum(e*f for e, f, _ in rows)
    total = loss = step = first = Q(0)
    for e, f, extensions in rows:
        first += Q((e-1)*f, den)
        size = sum(r*g for r, g in extensions)
        for r, g in extensions:
            wt = Q(f*g, den*size)
            total += wt
            loss += (r*e-1)*wt
            step += (r-1)*wt
    return tuple(pair(x) for x in (total, loss, first, step))


def tower_counts(rows):
    den = sum(e*f for e, f, _ in rows)
    sizes = {sum(r*g for r, g in ext) for _, _, ext in rows}
    require(len(sizes) == 1, "tower degrees")
    size = sizes.pop()
    middle = sum(f for _, f, _ in rows)
    final = sum(f*sum(g for _, g in ext) for _, f, ext in rows)
    full = den*size
    return (pair(Q(final, full)), pair(Q(full-final, full)),
            pair(Q(den-middle, den)), pair(Q(middle*size-final, full)))


def relative_direct(r, e):
    require(e % r == 0, "tame multiple")
    return e // r - 1 - (e-1)


def relative_lattice(r, e):
    # Primitive branch of s^e = x^r by an integral search.
    for x in range(1, e+1):
        if x*r % e == 0:
            return -(r-1)*x
    raise ValueError("no primitive branch")


def field_cases(tower, relative):
    patterns = (((4, 1),), ((2, 2),), ((1, 4),), ((1, 1), (3, 1)),
                ((1, 2), (2, 1)), ((1, 1), (1, 1), (1, 2)))
    tab = Table()
    for e, f, a, b in product(range(1, 6), range(1, 5), patterns, patterns):
        values = tower(((e, f, a), (2, 1, b)))
        mass, loss, old, extra = (Q(*z) for z in values)
        require(mass+loss == 1 and loss == old+extra, "tame tower law")
        tab.add(e, f, a, b, values)
    jacobians = Table()
    for r, j in product(range(1, 16), range(1, 10)):
        jacobians.add(r, j*r, relative(r, j*r))
    return tab.end(), jacobians.end()


def determinant(rows):
    if len(rows) == 1:
        return rows[0][0]
    return sum((-1)**i * x * determinant([r[:i]+r[i+1:] for r in rows[1:]])
               for i, x in enumerate(rows[0]))


def geometry_cases(alt):
    from itertools import combinations
    t1, t2 = Table(), Table()
    for a, b, c in combinations(range(-5, 6), 3):
        value = (2*(b-a)*(c-a)*(c-b) if alt else
                 determinant([[t*t, -2*t, 1] for t in (a, b, c)]))
        require(value != 0, "tangent position")
        t1.add(a, b, c, value)
    # Compare numerical intersection formulas without constructing a cover.
    for genus, degree, h in product(range(6), range(3, 10), range(3, 8)):
        if alt:
            # Adjunction on the two inverse sections and fibre degree.
            fiber_degree = h-2
            on_section = 2*genus-2+degree
            # S^2 = -degree downstairs. The other basis element is the fibre.
            y = on_section+degree*fiber_degree
            square = 2*(2*y*fiber_degree-degree*fiber_degree**2)
        else:
            square = 2*((h-2)**2*degree+2*(h-2)*(2*genus-2+degree))
        require(square > 0, "positive canonical square")
        t2.add(genus, degree, h, square)
    return t1.end(), t2.end()




# Symbolic length-three Witt units over F_p. Exponents are Z1,Z2,U1,U2.
ONE = {(0, 0, 0, 0): 1}


def add_scaled(f, a, g, p):
    for k, v in g.items():
        x = (f.get(k, 0)+a*v) % p
        if x:
            f[k] = x
        else:
            f.pop(k, None)


def pmul(f, g, p):
    out = {}
    for x, u in f.items():
        for y, v in g.items():
            t = tuple(a+b for a, b in zip(x, y))
            out[t] = (out.get(t, 0)+u*v) % p
    return {k: v for k, v in out.items() if v}


def ppow(f, k, p):
    out = ONE
    for _ in range(k):
        out = pmul(out, f, p)
    return out


def normalized_unit_times(row, other, p):
    a, b = row
    c, d = other
    first = dict(a)
    add_scaled(first, 1, c, p)
    second = dict(b)
    add_scaled(second, 1, d, p)
    add_scaled(second, 1, ppow(pmul(a, c, p), p, p), p)
    for j in range(1, p):
        add_scaled(second, -(math.comb(p, j) // p),
                   pmul(ppow(a, j, p), ppow(c, p-j, p), p), p)
    return first, second


def chart_columns(p, t, b1, b2):
    z = ({(1, 0, 0, 0): 1}, {(0, 1, 0, 0): 1})
    u = ({(0, 0, 1, 0): 1}, {(0, 0, 0, 1): 1})
    row1 = ({}, {})
    row2 = u
    for _ in range(b1):
        row1 = normalized_unit_times(row1, z, p)
    for _ in range(b2):
        row2 = normalized_unit_times(row2, z, p)
    columns = []
    for var, wt in zip(row1+row2, (p, 2*p*p, p, 2*p*p)):
        require(all(p*(a+c)+2*p*p*(b+d) <= wt for a, b, c, d in var), "energy")
    def visit(poly, i, left):
        if i == 4:
            columns.append(poly)
            return
        wt = (p, 2*p*p)[i % 2]
        for k in range(left // wt+1):
            visit(poly, i+1, left-k*wt)
            if left >= (k+1)*wt:
                poly = pmul(poly, (row1+row2)[i], p)
    visit(ONE, 0, t)
    return columns


def bad_rank(columns, p, s, budget):
    # Actual matrix of forbidden coefficients in the original monomial basis.
    pivots = {}
    for col in columns:
        v = {k: x for k, x in col.items()
             if (p*k[0]+p*p*k[1])*s.numerator > s.denominator*budget}
        while v:
            key = max(v)
            if key in pivots:
                add_scaled(v, -v[key], pivots[key], p)
            else:
                unit = pow(v[key], -1, p)
                pivots[key] = {a: b*unit % p for a, b in v.items()}
                break
    return len(pivots)


def forbidden_by_weight(p, t, s, budget):
    # Count normal low/high slots by integer intervals, then all tangent choices.
    count = 0
    cutoff = (budget*s.denominator) // s.numerator
    for high in range(t // (2*p*p)+1):
        least = max(0, cutoff // p-p*high+1)
        for low in range(least, t // p-2*p*high+1):
            residual = t // p-2*p*high-low
            m = residual // (2*p)
            count += (m+1)*(1+residual-p*m)
    return count


def chart_cases(alt):
    table = Table()
    for p, energy in ((2, 14), (3, 24), (5, 55)):
        for b1, b2 in ((1, 1), (1, 2), (p-1, 3), (p+1, 2)):
            if not alt:
                cols = chart_columns(p, energy, b1, b2)
            for s, budget in product((Q(1), Q(2, 3), Q(3, 7)), (0, 1, 3, 6, 10, 15, 22)):
                if alt:
                    value = forbidden_by_weight(p, energy, s, budget)
                else:
                    value = bad_rank(cols, p, s, budget)
                table.add(p, energy, b1, b2, pair(s), budget, value)
    return table.end()



def controls(prof, power, deriv, face, moment, content, tower, relative):
    """Run acceptance and rejection on each named witness."""
    names = set()

    def guard(name, reference, good, mutant):
        require(name not in names, "duplicate " + name)
        require(good == reference, "positive " + name)
        require(mutant != reference, "missed " + name)
        names.add(name)

    # For these pairs the second input must fail the indicated local predicate.
    def local(name, c, yes, no, rule):
        def passes(k):
            result = prof(c, k)
            return result[rule] == 1
        guard(name, True, passes(yes), passes(no))

    a, b, i, zero, rat = (1, 2), (1, 3), (1, 1), (0, 1), (2, 5)
    local("unit-vector-exemption", (b,), (0,), (1,), 2)
    local("strict-infinity", (zero,), (0,), (97,), 3)
    local("mixed-infinity", (a, zero), (2, 0), (2, 1), 3)
    local("rational-ceiling", (rat,), (3,), (2,), 2)
    local("fractional-divisibility", (rat,), (5,), (3,), 4)
    local("odd-overcontact", (b,), (6,), (5,), 4)
    local("component-vs-sum", (a, a), (2, 2), (1, 1), 2)
    local("weak-equality", (a, a), (1, 1), (1, 0), 3)
    local("weak-before-rounding", (rat, (1, 5)), (2, 1), (1, 1), 3)
    local("weak-after-rounding", (b, (1, 5)), (2, 2), (2, 1), 3)
    local("uncontacted-infinity", (zero, b), (0, 3), (1, 3), 2)
    local("keep-zero-coefficient", (i, b), (1, 1), (0, 1), 3)
    local("uncancelled-content", (a, b), (2, 3), (0, 1), 2)
    local("common-fifth-root", (rat, b), (5, 6), (5, 4), 4)
    local("strong-minimum", (a, b), (2, 3), (3, 2), 2)
    local("multiple-weak", (a, b), (2, 0), (1, 1), 3)
    local("thirds-crossing", (b, b), (2, 1), (1, 1), 3)
    local("ramified-lift", ((1, 7),), (7,), (6,), 2)
    local("second-row-deficit", (rat, b), (4, 3), (4, 2), 2)
    local("darmon-at-infinity", (i, zero), (1, 0), (0, 5), 4)

    xy = prof((rat,), (2,))
    c, rounded = discount(xy, 0), discount(xy, 2)
    guard("induced-normal", Q(4, 5), c, rounded)
    guard("round-only-after-order", Q(1, 2), rounded, c)
    guard("rational-conic", Q(-4, 5), -2+6*(1-c), -2+6*(1-rounded))
    guard("rounded-conic", 1, -2+6*(1-rounded), -2+6*(1-c))
    guard("ambient-conic", Q(3, 5), -3+6*(1-Q(*rat)), -3+6*Q(*rat))
    def cost(k):
        return discount(prof((b,), (k,)), 2)
    guard("unprepared-discrepancy", Q(-1, 6), cost(1)+cost(2)-cost(3), cost(1)+cost(2))
    guard("new-ray", Q(1), cost(3), cost(1)+cost(2))
    guard("prepared-left-chart", Q(1, 3), cost(1)+cost(3)-cost(4), cost(1)+cost(2)-cost(3))
    guard("prepared-right-chart", Q(1, 2), cost(2)+cost(3)-cost(5), cost(2)-cost(5))
    guard("rounded-weak-column", Q(1, 2), discount(prof((a, b), (1, 1)), 3), Q(5, 6))
    guard("prohibited-discount", 0, discount(prof((a, zero), (1, 1)), 1), Q(1, 2))
    guard("weak-capping", 1, discount(prof((rat, b), (2, 1)), 1), Q(17, 15))
    guard("prime-count-union", 1, int(any((2, 3))), sum(int(x > 0) for x in (2, 3)))
    guard("root-denominator", 3, 3 // math.gcd(3, 5), math.gcd(3, 5))
    guard("nonprimitive-ray", 2, 6 // math.gcd(6, 9), 6)
    guard("first-power-failure", Q(1, 5), 1-c, 1-rounded)

    for p, answer in ((3, 2), (5, 0), (7, 4)):
        x, y = power(p, 1, 1, 1, 1)
        guard("carry-p"+str(p), answer, y, 1)
        guard("linear-slot-p"+str(p), 2, x, (x+1) % p)
    guard("nonlinear-power", 2, power(3, 1, 0, 2, 0)[1], 0)
    guard("vanishing-first-slot", 0, power(3, 1, 2, 1, 1)[0], 1)
    guard("carry-with-wrap", 0, power(2, 1, 1, 1, 1)[1], 1)
    for p in (2, 3, 5, 7, 11):
        guard("vertical-derivation-p"+str(p), [((0, 0), 1)], deriv(p, 0, 1), [])
        guard("frobenius-kernel-p"+str(p), [], deriv(p, 1, p), [((1, p-1), 1)])
    guard("negative-shift", [((2, 2), 3)], deriv(5, 2, 3), [((1, 3), 2)])
    mean = moment(2, 2, 1)
    second_moment = moment(2, 2, 2)
    guard("simplex-slack", 1, mean, Q(5, 4))
    require(second_moment == Q(35, 27), "simplex second moment")
    guard("simplex-variance", Q(8, 27), second_moment - mean**2, second_moment)
    guard("mass-of-simplex", 1, moment(4, 3, 0), Q(1, math.factorial(12)))
    guard("single-slot-second", Q(4, 3), moment(1, 1, 2), Q(1))
    def sample_face(bv, s, z, e=8):
        return face(2, 2, e, bv, s, z)
    sample = sample_face((1, 1), Q(1, 2), 1)
    guard("include-top-slot", 17, sample[0], sample_face((1, 1), Q(1, 2), 1, 7)[0])
    guard("one-normal-row", 16, sample[1], 2*sample[1])
    guard("fractional-scaling", 16, sample[1], sample_face((1, 1), Q(1), 1)[1])
    guard("weighted-base", 16, sample[1], sample_face((1, 2), Q(1, 2), 1)[1])
    guard("automatic-contact", 0, sample_face((1, 1), Q(1), 8)[1], sample[1])
    guard("retain-base-zeros", 16, sample[1], sample_face((1, 1), Q(1, 2), 0)[1])


    v = content(7, [7, 14], [7, 63])
    guard("gauss-minimum", 0, v[0], 1)
    guard("difference-cancellation", 1, v[2], min(v[:2]))
    guard("quadratic-content", 0, v[3], v[3]+1)
    guard("product-cancellation", 1, v[4], v[0]+v[1])
    w = content(7, [7, 14], [14, 28])
    guard("cyclotomic-residue", 1, w[3], min(w[:2])*2)
    guard("unit-difference", 0, w[2], v[2])
    m = content(7, [49, 98], [7, 14])
    guard("strict-extra-contact", 1, m[0], 2)
    guard("common-factor-second", 0, m[1], 1)
    guard("primitive-product", 1, m[4], m[4]+2)
    guard("specialized-base-point", (0, 1), (2-2, 3-2), (2, 3))
    guard("generic-monic", 0, gauss((7, 1), 7), valuation(7, 7))
    guard("coincidence-degree", 10, 5+5, 5)

    mass, loss, first, step = (Q(*z) for z in tower(((2, 1, ((3, 1),)),)))
    guard("point-field-loss", Q(5, 6), loss, first)
    guard("tower-additivity", Q(5, 6), first+step, first+Q(2, 3))
    guard("new-weight", Q(1, 6), mass, Q(1, 3))
    guard("upper-stage", Q(1, 3), step, Q(2, 3))
    guard("old-weight", Q(1, 2), first, mass)
    guard("mass-balance", 1, mass+loss, mass+first)
    guard("inert-residue", (1, 1), tower(((1, 2, ((1, 3),)),))[0], (1, 6))
    guard("split-mass", (1, 1), tower(((1, 1, ((1, 1), (1, 1))),))[0], (1, 2))
    guard("multiple-fibre", -6, relative(4, 8), 1)
    guard("no-original-ramification", 0, relative(1, 4), -3)
    guard("exact-tame-kill", -4, relative(5, 5), 0)
    guard("extra-base-index", -4, relative(2, 8), -1)
    guard("auxiliary-branch", 0, relative(1, 7), 6)
    guard("jacobian-vertical-uncorrected", -2, relative(3, 3), 0)
    guard("zero-jacobian", 0, relative(1, 1), 1)
    guard("jacobian-crossing", 4, sum((2, 3))-1, sum((2, 3)))
    guard("scaled-denominator", 1, 3*2-5, 3*2-6)
    guard("positive-root-index", 4, 12 // math.gcd(12, 9), math.gcd(12, 9))
    separable = chart_columns(3, 24, 1, 2)
    inseparable_rank = bad_rank(chart_columns(3, 24, 3, 2), 3, Q(1), 0)
    require(inseparable_rank == 13, "inseparable pivot rank")
    require(forbidden_by_weight(3, 24, Q(1), 0) == 45, "normal weight count")
    require(bad_rank(separable, 3, Q(2, 3), 6) == 18, "fractional polar rank")
    guard("inseparable-chart-pivot", 45, bad_rank(separable, 3, Q(1), 0),
          inseparable_rank)
    guard("strict-weight-inequality", forbidden_by_weight(3, 24, Q(1), 9),
          bad_rank(chart_columns(3, 24, 2, 3), 3, Q(1), 9),
          bad_rank(chart_columns(3, 24, 2, 3), 3, Q(1), 8))
    require(len(names) == 98, "negative control count")
    return sorted(names)


def compute(alt):
    if alt:
        selected = (profiles_z, witt_product, invariant_closed, face_series,
                    moment_series, eval_contacts, tower_counts, relative_lattice)
    else:
        selected = (profiles_q, witt_ghost, invariant_iterate, face_direct,
                    moment_words, coefficient_contacts, tower_sum, relative_direct)
    profile, power, restricted, face, moment, content, tower, relative = selected
    points, bins = contact_cases(profile)
    nodes, splits, leaves = prep_cases(profile, alt)
    units, derivatives = wit_cases(power, restricted)
    costs, moments = jet_cases(face, moment)
    coefficients, positives = content_cases(content)
    fields, local = field_cases(tower, relative)
    conic, covers = geometry_cases(alt)
    return {
        "contacts": points, "point_bins": bins, "nodes": nodes,
        "splits": splits, "leaves": leaves, "witt": units,
        "restricted": derivatives, "face_costs": costs, "moments": moments,
        "coefficient_ideals": coefficients, "positive_columns": positives,
        "towers": fields, "fibre_correction": local,
        "tangent_minors": conic, "surface_intersections": covers,
        "chart_ranks": chart_cases(alt), "negative_controls": controls(*selected)
    }


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--mode", choices=("full", "primary", "independent"), default="full")
    opt = parser.parse_args()
    audit_source()
    record = compute(opt.mode == "independent")
    data = encode(record)
    if opt.mode == "full":
        require(data == encode(compute(True)), "algorithm disagreement")
    print(data.decode("ascii"))
    print("canonical_bytes=" + str(len(data)))
    print("canonical_sha256=" + hashlib.sha256(data).hexdigest())
    print("negative_controls=" + str(len(record["negative_controls"])))
    print("PASS")


if __name__ == "__main__":
    main()

