#!/usr/bin/env python3
"""Large-neighborhood search seeded from a selection: repeatedly destroy a
subset of rows and re-optimize them exactly with CP-SAT (frozen rows' forms
are free). Accepts equal-cost moves for diversification.
Usage: lns.py OPTIONS SELECTION_IN SELECTION_OUT SECONDS SEED [SUBSET] [ITER_TL]
"""
import random
import sys
import time
from ortools.sat.python import cp_model

def load_options(path):
    it = iter(open(path).read().splitlines())
    n = int(next(it)); rows = []
    for _ in range(n):
        y, k = map(int, next(it).split())
        rows.append((y, [tuple(map(int, next(it).split()[1:])) for _ in range(k)]))
    return n, rows

def main():
    opts_path, sel_in, sel_out = sys.argv[1], sys.argv[2], sys.argv[3]
    budget, seed = float(sys.argv[4]), int(sys.argv[5])
    subset_k = int(sys.argv[6]) if len(sys.argv) > 6 else 10
    iter_tl = float(sys.argv[7]) if len(sys.argv) > 7 else 5.0
    rng = random.Random(seed)
    n, rows = load_options(opts_path)
    lines = [l for l in open(sel_in).read().splitlines() if l.strip()][1:]
    pick = {}
    for l in lines:
        p = list(map(int, l.split()))
        y, forms = p[0], tuple(sorted(p[2:]))
        row = next(i for i, (yy, _) in enumerate(rows) if yy == y)
        pick[row] = next(j for j, o in enumerate(rows[row][1]) if tuple(sorted(o)) == forms)
    def union_cost(pick):
        return n + len(set(f for i, j in pick.items() for f in rows[i][1][j]))
    best = dict(pick); best_cost = union_cost(pick)
    print('start cost', best_cost, flush=True)
    start = time.time(); it = 0
    while time.time() - start < budget:
        it += 1
        subset = rng.sample(range(n), subset_k)
        frozen_forms = set(f for i, j in pick.items() if i not in subset
                           for f in rows[i][1][j])
        m = cp_model.CpModel()
        z = {}
        row_xs = {}
        for i in subset:
            xs = []
            for o in rows[i][1]:
                x = m.NewBoolVar('')
                xs.append(x)
                for f in o:
                    if f not in frozen_forms:
                        if f not in z:
                            z[f] = m.NewBoolVar('')
                        m.AddImplication(x, z[f])
            m.AddExactlyOne(xs)
            m.AddHint(xs[pick[i]], 1)
            row_xs[i] = xs
        m.Minimize(sum(z.values()))
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = iter_tl
        solver.parameters.num_search_workers = 2
        status = solver.Solve(m)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            continue
        new_pick = dict(pick)
        for i in subset:
            new_pick[i] = next(j for j, x in enumerate(row_xs[i]) if solver.Value(x))
        new_cost = union_cost(new_pick)
        if new_cost <= union_cost(pick):
            pick = new_pick
            if new_cost < best_cost:
                best_cost = new_cost; best = dict(pick)
                print(f'iter {it} t={time.time()-start:.0f}s NEW BEST {best_cost}', flush=True)
                with open(sel_out, 'w') as fh:
                    fh.write(f"{best_cost} 0\n")
                    for i in range(n):
                        o = rows[i][1][best[i]]
                        fh.write(f"{rows[i][0]} {len(o)} " + " ".join(map(str, o)) + "\n")
    print('final best', best_cost, 'iters', it, flush=True)

if __name__ == '__main__':
    main()
