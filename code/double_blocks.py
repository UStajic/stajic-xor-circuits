#!/usr/bin/env python3
"""For decomposable 32x32 matrices (two identical 16x16 blocks under an
input permutation), build a 32x32 selection by doubling a 16x16 selection."""
import glob
import sys
from pathlib import Path
from prepare import read_matrix

def block_inputs(ys):
    parent = list(range(32))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for y in ys:
        bits = [i for i in range(32) if y >> i & 1]
        for b in bits[1:]:
            parent[find(b)] = find(bits[0])
    comps = {}
    for i in range(32):
        comps.setdefault(find(i), []).append(i)
    return sorted(comps.values(), key=lambda c: c[0])

def lift(mask16, block):
    return sum(((mask16 >> j) & 1) << block[j] for j in range(16))

def double(matrix32, sel16, out):
    n, ys = read_matrix(matrix32)
    blocks = block_inputs(ys)
    assert [len(b) for b in blocks] == [16, 16]
    lines = [l for l in Path(sel16).read_text().splitlines() if l.strip()]
    cost16 = int(lines[0].split()[0])
    rows16 = {}
    for l in lines[1:]:
        p = list(map(int, l.split()))
        rows16[p[0]] = p[2:]
    # block submatrix rows in order
    def sub(block):
        return [sum(((y >> block[j]) & 1) << j for j in range(16)) for y in ys
                if all(not (y >> i & 1) for i in range(32) if i not in set(block))]
    out_lines = []
    union = set()
    for block in blocks:
        for y16 in sub(block):
            forms = [lift(f, block) for f in rows16[y16]]
            union.update(forms)
            out_lines.append((lift(y16, block), forms))
    # order outputs as in matrix
    by_y = {y: f for y, f in out_lines}
    with open(out, 'w') as fh:
        fh.write(f"{32 + len(union)} 0\n")
        for y in ys:
            forms = by_y[y]
            fh.write(f"{y} {len(forms)} " + " ".join(map(str, forms)) + "\n")
    print(out, "cost", 32 + len(union), "= 2 x", cost16)

if __name__ == '__main__':
    double(sys.argv[1], sys.argv[2], sys.argv[3])
