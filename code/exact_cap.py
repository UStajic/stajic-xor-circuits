#!/usr/bin/env python3
"""Exact CP-SAT feasibility: depth-3 circuit with cost <= CAP for a matrix,
over the complete option grammar. INFEASIBLE = proof no such circuit exists
(within the grammar, assessed complete for depth<=3 up to cost-equivalent
replacements). UNKNOWN = inconclusive, not evidence either way.

Usage: exact_cap.py OPTIONS CAP TIME_LIMIT_S [HINT_SELECTION]
"""
import sys
from ortools.sat.python import cp_model

def load_options(path):
    it = iter(open(path).read().splitlines())
    n = int(next(it)); rows = []
    for _ in range(n):
        y, k = map(int, next(it).split())
        rows.append((y, [tuple(map(int, next(it).split()[1:])) for _ in range(k)]))
    return n, rows

def main():
    opts_path, cap, tl = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    hint_sel = sys.argv[4] if len(sys.argv) > 4 else None
    n, rows = load_options(opts_path)
    forms = sorted(set(f for _, opts in rows for o in opts for f in o))
    fid = {f: i for i, f in enumerate(forms)}
    print(f'n={n} options={sum(len(o) for _, o in rows)} forms={len(forms)} cap={cap} union<={cap-n}', flush=True)
    m = cp_model.CpModel()
    z = [m.NewBoolVar(f'z{i}') for i in range(len(forms))]
    m.Add(sum(z) <= cap - n)
    hint = {}
    if hint_sel:
        lines = [l for l in open(hint_sel).read().splitlines() if l.strip()][1:]
        for l in lines:
            p = list(map(int, l.split()))
            hint[p[0]] = tuple(sorted(p[2:]))
    for y, opts in rows:
        xs = []
        for o in opts:
            x = m.NewBoolVar('')
            xs.append(x)
            for f in o:
                m.AddImplication(x, z[fid[f]])
            if hint.get(y) == tuple(sorted(o)):
                m.AddHint(x, 1)
        m.AddExactlyOne(xs)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = tl
    solver.parameters.num_search_workers = 2
    solver.parameters.log_search_progress = True
    status = solver.Solve(m)
    print('STATUS', solver.StatusName(status), flush=True)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print('union size', sum(solver.Value(v) for v in z))

if __name__ == '__main__':
    main()
