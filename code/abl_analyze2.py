#!/usr/bin/env python3
"""Merge phase1+phase2, equal-eval-budget success, censored ERT (sweeps/evals),
evals/sec (phase2 solver seconds, parallel-contended), paired vs full."""
import csv, json, math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'
rows = []
for fn in ['abl_results.csv', 'abl_results2.csv']:
    for r in csv.DictReader(open(RESULTS / fn)):
        r.setdefault('hit_s', ''); r.setdefault('end_s', '')
        for k in ['seed', 'goal', 'best', 'hit', 'evals']:
            r[k] = int(r[k])
        r['hit_sweep'] = int(r['hit_sweep']) if r['hit_sweep'] else None
        r['hit_evals'] = int(r['hit_evals']) if r['hit_evals'] else None
        r['hit_s'] = float(r['hit_s']) if r['hit_s'] else None
        r['end_s'] = float(r['end_s']) if r['end_s'] else None
        rows.append(r)

def wilson(h, n, z=1.959964):
    p = h / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - w), 3), round(min(1, c + w), 3)]

def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n)

by = defaultdict(list)
for r in rows:
    by[(r['variant'], r['matrix'])].append(r)

out = {'n_runs': len(rows), 'cells': {}, 'pooled16': {}, 'paired_vs_full16': {},
       'equal_eval_budget': {}}
EVAL_BUDGETS = [50_000_000, 150_000_000, 300_000_000]
for (v, m), rs in sorted(by.items()):
    h = sum(r['hit'] for r in rs)
    spent_sw = sum(r['hit_sweep'] or 20000 for r in rs)
    spent_ev = sum(r['hit_evals'] or r['evals'] for r in rs)
    cell = dict(hits=h, n=len(rs), rate=round(h / len(rs), 3), wilson95=wilson(h, len(rs)),
                mean_best=round(mean(r['best'] for r in rs), 2),
                ert_sweeps_censored=round(spent_sw / h) if h else None,
                ert_evals_censored=round(spent_ev / h) if h else None,
                median_hit_sweep=median([r['hit_sweep'] for r in rs if r['hit']]) if h else None)
    es = [r['evals'] / r['end_s'] for r in rs if r['end_s']]
    if es:
        cell['median_evals_per_sec_contended'] = round(median(es))
    out['cells'][f'{v}:{m}'] = cell
    out['equal_eval_budget'][f'{v}:{m}'] = {
        str(B): sum(1 for r in rs if r['hit_evals'] and r['hit_evals'] <= B)
        for B in EVAL_BUDGETS}

mats16 = ['SKOP15_16_Hadamard', 'JOLTIK', 'SmallAES', 'LiuSim16_16_Circulant']
variants = sorted(set(v for v, m in by if m in mats16))
full = {(r['matrix'], r['seed']): r for r in rows
        if r['variant'] == 'full' and r['matrix'] in mats16}
for v in variants:
    rs = [r for r in rows if r['variant'] == v and r['matrix'] in mats16]
    h = sum(r['hit'] for r in rs)
    out['pooled16'][v] = dict(hits=h, n=len(rs), rate=round(h / len(rs), 3),
                              wilson95=wilson(h, len(rs)),
                              mean_excess=round(mean(r['best'] - r['goal'] for r in rs), 2))
    if v != 'full':
        pairs = [(full[(r['matrix'], r['seed'])], r) for r in rs]
        b = sum(1 for f, r in pairs if f['hit'] and not r['hit'])
        c = sum(1 for f, r in pairs if r['hit'] and not f['hit'])
        out['paired_vs_full16'][v] = dict(full_only=b, variant_only=c,
                                          mcnemar_p=round(mcnemar(b, c), 5))

(RESULTS / 'abl_summary2.json').write_text(json.dumps(out, indent=1))
for v in variants:
    print(v, out['pooled16'][v], out['paired_vs_full16'].get(v, ''))
print('--- AES')
for key, cell in sorted(out['cells'].items()):
    v, m = key.rsplit(':',1)
    if m == 'AES':
        print(v, cell)
