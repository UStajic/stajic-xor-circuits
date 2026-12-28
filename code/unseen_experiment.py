#!/usr/bin/env python3
"""Unseen-matrix generalization experiment: generation, Stajic runs with
witnesses/logs, and greedy-CSE + Boyar-Peralta baselines.
Run from package root after building ./stajic. Deterministic (seed 424242)."""
import json
import os
import random
import subprocess
import sys
sys.path.insert(0, 'code')
from prepare import read_matrix

def rand_mat(rng, n=16):
    while True:
        rows = []
        for _ in range(n):
            w = rng.randint(4, 8)
            rows.append(sum(1 << b for b in rng.sample(range(n), w)))
        m, rank = rows[:], 0
        for c in range(n - 1, -1, -1):
            p = next((i for i in range(rank, n) if m[i] >> c & 1), None)
            if p is None:
                continue
            m[rank], m[p] = m[p], m[rank]
            for i in range(n):
                if i != rank and (m[i] >> c & 1):
                    m[i] ^= m[rank]
            rank += 1
        if rank == n:
            return rows

def greedy_cse(ys):
    """Greedy common-subexpression elimination (depth-unbounded)."""
    targets = list(ys)
    gates = 0
    while any(bin(t).count('1') > 1 for t in targets):
        from collections import Counter
        pairs = Counter()
        for t in targets:
            bits = [i for i in range(32) if t >> i & 1]
            for a in range(len(bits)):
                for b in range(a + 1, len(bits)):
                    pairs[(bits[a], bits[b])] += 1
        (a, b), cnt = pairs.most_common(1)[0]
        if cnt < 2:
            break
        gates += 1
        newbit = 1 << (16 + gates)
        targets = [t ^ (1 << a) ^ (1 << b) ^ newbit
                   if (t >> a & 1) and (t >> b & 1) else t for t in targets]
    return gates + sum(bin(t).count('1') - 1 for t in targets if t)

def boyar_peralta(ys, n=16):
    """Randomized Boyar-Peralta-inspired greedy heuristic (depth-unbounded), best of 200
    randomized tie-breaks. Returns gate count."""
    best = None
    for trial in range(200):
        rng = random.Random(trial)
        have = {1 << i for i in range(n)}
        targets = set(ys)
        gates = 0
        while not targets <= have:
            cand = {}
            for t in targets - have:
                for h in have:
                    need = t ^ h
                    if need in have:
                        cand[(h, need)] = cand.get((h, need), 0) + 100
                    else:
                        d = min(bin(need ^ x).count('1') for x in have)
                        cand[(h, need)] = cand.get((h, need), 0) + 1.0 / (d + 1)
            top = max(cand.values())
            opts = [k for k, v in cand.items() if v >= top - 1e-9]
            h, need = rng.choice(opts)
            if need not in have:
                # create the closest existing signal toward need
                x = min(have, key=lambda x: bin(need ^ x).count('1'))
                new = x ^ min((y for y in have if y != x),
                              key=lambda y: bin(need ^ x ^ y).count('1'),
                              default=x)
                have.add(new)
            else:
                have.add(h ^ need)
            gates += 1
            if gates > 200:
                break
        best = gates if best is None else min(best, gates)
    return best

def main():
    rng = random.Random(424242)
    os.makedirs('matrices/unseen', exist_ok=True)
    os.makedirs('circuits/unseen', exist_ok=True)
    logs = []
    out = {}
    for k in range(8):
        rows = rand_mat(rng)
        path = f'matrices/unseen/random16_{k}.mat.txt'
        with open(path, 'w') as f:
            f.write('1\n16 16\n')
            for r in rows:
                f.write(' '.join(str(r >> c & 1) for c in range(16)) + '\n')
        n, ys = read_matrix(path)
        subprocess.run(['python3', 'code/prepare.py', path, f'/tmp/unseen{k}'],
                       capture_output=True, check=True)
        best = None
        for s in range(5001, 5009):
            sel = f'circuits/unseen/random16_{k}-{s}.sel'
            p = subprocess.run(['./stajic', f'/tmp/unseen{k}', str(s), '20000',
                                '0', sel], capture_output=True, text=True)
            end = p.stdout.strip().splitlines()[-1].split()
            logs.append({'matrix': k, 'seed': s, 'best': int(end[2]),
                         'seconds': float(end[4])})
            if best is None or int(end[2]) < best[0]:
                best = (int(end[2]), s, sel)
        v = json.loads(subprocess.run(
            ['python3', 'code/verify.py', path, best[2], '500'],
            capture_output=True, text=True).stdout)
        out[f'random16_{k}'] = {
            'best_selection_cost': best[0], 'best_seed': best[1],
            'witness': best[2], 'verified': v,
            'naive_rowwise_gates': sum(r.bit_count() - 1 for r in rows),
            'greedy_cse_gates': greedy_cse(ys),
            'boyar_peralta_gates': boyar_peralta(ys)}
        print(k, out[f'random16_{k}'], flush=True)
    json.dump(out, open('results/unseen.json', 'w'), indent=1)
    json.dump(logs, open('results/unseen_logs.json', 'w'), indent=1)

if __name__ == '__main__':
    main()
