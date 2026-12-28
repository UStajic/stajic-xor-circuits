#!/usr/bin/env python3
"""Verify a solver selection: correctness by symbolic GF(2) mask
propagation (exact for linear circuits; no input enumeration), gate
count, depth, and exact merged area. Also verifies explicit gate-level
circuits deterministically with --gate-level (no reconstruction).

Merged area uses maximum matching on the forest of fan-out-1 non-output
gates (an absorbed gate absorbs none; chain merges are not realizable).
GE = 3.00*gates - 1.33*merges (UMC 180nm XOR2=3.00, XOR3=4.67).
Best GE is over randomized reconstructions of the form sets.

Usage: verify.py MATRIX.mat.txt SELECTION [RECONSTRUCTIONS] [--export OUT]
       verify.py MATRIX.mat.txt CIRCUIT.circ.txt --gate-level
"""
import json
import random
import sys
from pathlib import Path
from prepare import read_matrix, weight

def load_selection(path, n, ys):
    lines = [l for l in Path(path).read_text().splitlines() if l.strip()]
    cost = int(lines[0].split()[0])
    forms = []
    for l in lines[1:]:
        p = list(map(int, l.split()))
        assert p[0] in ys and len(p) == p[1] + 2
        forms.append(p[2:])
    assert len(forms) == n
    union = set(f for row in forms for f in row)
    assert cost == n + len(union), (cost, n, len(union))
    return cost, forms

def reconstruct(n, forms, ys, rng=None):
    """Build an XOR2 circuit (gates as input-index pairs; inputs 0..n-1)
    realizing the selected form sets. Returns (gates, outputs)."""
    gates, node = [], {}
    union_set = set(f for row in forms for f in row)
    def emit(mask):
        if weight(mask) == 1:
            return mask.bit_length() - 1
        if mask in node:
            return node[mask]
        # split into two parts, each an input or a form in the union
        splits = []
        a = mask
        while a:
            b = a ^ mask
            if b and a < b and weight(a) <= 2 and weight(b) <= 2 and \
               (weight(a) == 1 or a in union_set) and \
               (weight(b) == 1 or b in union_set):
                splits.append((a, b))
            a = (a - 1) & mask
        assert splits, hex(mask)
        pa, pb = splits[rng.randrange(len(splits))] if rng else splits[0]
        x, yv = emit(pa), emit(pb)
        node[mask] = n + len(gates)
        gates.append((x, yv))
        return node[mask]
    outputs = []
    for y in ys:
        pool = list(union_set)
        if rng:
            rng.shuffle(pool)
        done = False
        for a in pool:
            b = a ^ y
            if b == 0:
                outputs.append(emit(a)); done = True; break
            if b in union_set or weight(b) == 1:
                x = emit(a)
                yv = emit(b) if b in union_set else b.bit_length() - 1
                gates.append((x, yv)); outputs.append(n + len(gates) - 1)
                done = True; break
        assert done, hex(y)
    return gates, outputs

def merges_and_ge(gates, outputs, n_inputs):
    G = len(gates)
    fan, cons = {}, {}
    for gi, (a, b) in enumerate(gates):
        for v in (a, b):
            fan[v] = fan.get(v, 0) + 1
            cons[v] = gi
    is_out = set(outputs)
    children = [[] for _ in range(G)]
    has_parent = [False] * G
    for k in range(G):
        node = n_inputs + k
        if node not in is_out and fan.get(node, 0) == 1:
            children[cons[node]].append(k)
            has_parent[k] = True
    order, stack = [], [v for v in range(G) if not has_parent[v]]
    while stack:
        v = stack.pop(); order.append(v); stack.extend(children[v])
    f0, f1 = [0] * G, [-1] * G
    for v in reversed(order):
        base = sum(max(f0[c], f1[c]) for c in children[v])
        f0[v] = base
        for c in children[v]:
            f1[v] = max(f1[v], base - max(f0[c], f1[c]) + f0[c] + 1)
    merges = sum(max(f0[v], f1[v]) for v in range(G) if not has_parent[v])
    return merges, round(3.00 * G - 1.33 * merges, 2)

def check_circuit(n, gates, outputs, ys):
    masks = [1 << i for i in range(n)]
    depth = [0] * n
    for a, b in gates:
        masks.append(masks[a] ^ masks[b])
        depth.append(max(depth[a], depth[b]) + 1)
    assert [masks[o] for o in outputs] == ys
    return max(depth[o] for o in outputs)

def evaluate(matrix_path, sel_path, reconstructions=200):
    n, ys = read_matrix(matrix_path)
    cost, forms = load_selection(sel_path, n, ys)
    best_ge = best_gates = None
    for r in range(reconstructions):
        rng = random.Random(100000 + r) if r else None
        gates, outputs = reconstruct(n, forms, ys, rng)
        d = check_circuit(n, gates, outputs, ys)
        merges, ge = merges_and_ge(gates, outputs, n)
        cand = dict(gates=len(gates), merges=merges, ge=ge, depth=d)
        if best_ge is None or ge < best_ge['ge']:
            best_ge = cand
        if best_gates is None or len(gates) < best_gates['gates']:
            best_gates = cand
    # Gate-count and area optima are reported separately: the reconstruction
    # minimizing GE need not minimize XOR2 gates.
    return dict(n=n, union_cost=cost, **best_ge,
                min_gates=best_gates['gates'], min_gates_ge=best_gates['ge'],
                min_ge_gates=best_ge['gates'])

def export_circuit(matrix_path, sel_path, out_path, reconstructions=500):
    """Write an explicit gate-level circuit (best-GE reconstruction):
    line1: n_inputs n_gates; then one 'a b' per gate (node ids, inputs
    0..n-1, gate k is node n+k); last line: output node ids."""
    n, ys = read_matrix(matrix_path)
    cost, forms = load_selection(sel_path, n, ys)
    best = None
    for r in range(reconstructions):
        rng = random.Random(100000 + r) if r else None
        gates, outputs = reconstruct(n, forms, ys, rng)
        check_circuit(n, gates, outputs, ys)
        merges, ge = merges_and_ge(gates, outputs, n)
        if best is None or ge < best[0]:
            best = (ge, gates, outputs)
    ge, gates, outputs = best
    with open(out_path, 'w') as f:
        f.write(f'{n} {len(gates)}\n')
        for a, b in gates:
            f.write(f'{a} {b}\n')
        f.write(' '.join(map(str, outputs)) + '\n')
    return ge, len(gates)

def evaluate_gate_level(matrix_path, circ_path):
    """Deterministically verify an explicit gate-level circuit file:
    line 1 'n_inputs n_gates', one 'a b' gate per line (inputs 0..n-1,
    gate k is node n+k), last line output node ids. Symbolic GF(2)
    mask propagation; asserts topological order and exact outputs."""
    n, ys = read_matrix(matrix_path)
    lines = [l for l in Path(circ_path).read_text().splitlines() if l.strip()]
    n_in, n_gates = map(int, lines[0].split())
    assert n_in == n, (n_in, n)
    gates = [tuple(map(int, l.split())) for l in lines[1:1 + n_gates]]
    assert len(gates) == n_gates
    outputs = list(map(int, lines[1 + n_gates].split()))
    for k, (a, b) in enumerate(gates):
        assert 0 <= a < n + k and 0 <= b < n + k, (k, a, b)
    d = check_circuit(n, gates, outputs, ys)
    merges, ge = merges_and_ge(gates, outputs, n)
    return dict(n=n, gates=len(gates), merges=merges, ge=ge, depth=d)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--gate-level' in sys.argv:
        print(json.dumps(evaluate_gate_level(args[0], args[1])))
        sys.exit(0)
    rec = int(args[2]) if len(args) > 2 else 200
    print(json.dumps(evaluate(args[0], args[1], rec)))
    if '--export' in sys.argv:
        out = sys.argv[sys.argv.index('--export') + 1]
        print('exported', export_circuit(args[0], args[1], out), 'to', out)
