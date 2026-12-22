#!/usr/bin/env python3
"""Generate all depth-3 decomposition options for a binary matrix (n=16 or 32).

For each output row y (an n-bit mask), an option is a set of intermediate
forms (masks of weight 2..4) whose union, plus one output gate combining two
depth<=2 forms (root cancellation allowed), computes y at depth <= 3.
Search cost of a selection = n output gates + |union of forms over rows|.
Requires row weights 3..8 (depth-3 grammar).

Matrix file format (NIST/Boyar-Peralta): line1 "1", line2 "n n", then n rows
of n space-separated bits; row j = output y_j, column c = input x_c.
Bare-rows format (n lines of n bits, no header) is also accepted.

Usage: prepare.py MATRIX.mat.txt OPTIONS_OUT
"""
import sys
from functools import lru_cache
from itertools import combinations
from pathlib import Path

def read_matrix(path):
    lines = [l for l in Path(path).read_text().splitlines() if l.strip()]
    if lines[0].strip() == '1' and len(lines) > 1 and len(lines[1].split()) == 2:
        n, m = map(int, lines[1].split())
        assert n == m
        rows = [list(map(int, l.split())) for l in lines[2:]]
    else:
        rows = [list(map(int, l.split())) for l in lines]
        n = len(rows)
    assert len(rows) == n and all(len(r) == n and set(r) <= {0, 1} for r in rows)
    return n, [sum(x << i for i, x in enumerate(r)) for r in rows]

def weight(x):
    return x.bit_count()

def submasks(x):
    a = x
    while a:
        yield a
        a = (a - 1) & x

@lru_cache(None)
def trees(m):
    """Sets of gate forms for exact computation of m at depth <= 2."""
    w = weight(m)
    if w == 1:
        return ((),)
    if w == 2:
        return ((m,),)
    assert w in (3, 4)
    options = set()
    for a in submasks(m):
        b = a ^ m
        if not b or a >= b or max(weight(a), weight(b)) > 2:
            continue
        for ta in trees(a):
            for tb in trees(b):
                options.add(tuple(sorted(set(ta) | set(tb) | {m})))
    return tuple(sorted(options))

def choices(n, y):
    """All options for output y: pairs of weight<=4 forms a,b with a^b=y
    (cancellation allowed), expanded to their depth<=2 gate-form sets.
    Enumerate a = s|t with s subset of y, t disjoint from y."""
    out = set()
    ybits = [i for i in range(n) if y >> i & 1]
    others = [i for i in range(n) if not (y >> i & 1)]
    wy = weight(y)
    for sw in range(0, 5):
        for s in combinations(ybits, sw):
            sm = sum(1 << i for i in s)
            for tw in range(0, 5 - sw):
                bw = wy - sw + tw
                if bw > 4 or bw == 0:
                    continue
                for t in combinations(others, tw):
                    a = sm | sum(1 << i for i in t)
                    b = a ^ y
                    if not a or not b or a >= b:
                        continue
                    for ta in trees(a):
                        for tb in trees(b):
                            out.add(tuple(sorted(set(ta) | set(tb))))
    return sorted(out)

def main():
    n, rows = read_matrix(sys.argv[1])
    assert max(map(weight, rows)) <= 8 and min(map(weight, rows)) >= 3, [weight(r) for r in rows]
    opt = [choices(n, y) for y in rows]
    with open(sys.argv[2], 'w') as f:
        f.write(str(n) + '\n')
        for y, opts in zip(rows, opt):
            f.write(f'{y} {len(opts)}\n')
            for t in opts:
                f.write(str(len(t)) + ' ' + ' '.join(map(str, t)) + '\n')
    print(f"{sys.argv[2]}: n={n} {sum(len(o) for o in opt)} options, max row {max(len(o) for o in opt)}")

if __name__ == '__main__':
    main()
