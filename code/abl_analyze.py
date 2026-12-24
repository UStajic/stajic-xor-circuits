#!/usr/bin/env python3
"""Summarize abl_results.csv: Wilson CIs, paired vs full (McNemar exact),
mean best, ERT in sweeps/evals. Writes abl_summary.json."""
import csv, json, math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'
rows = list(csv.DictReader(open(RESULTS / 'abl_results.csv')))
for r in rows:
    for k in ['seed', 'goal', 'best', 'hit', 'evals']:
        r[k] = int(r[k])
    r['hit_sweep'] = int(r['hit_sweep']) if r['hit_sweep'] else None
    r['hit_evals'] = int(r['hit_evals']) if r['hit_evals'] else None

def wilson(h, n, z=1.959964):
    if n == 0: return [None, None]
    p = h / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - w), 3), round(min(1, c + w), 3)]

def mcnemar_exact(b, c):
    """Two-sided exact McNemar p for discordant pairs b,c."""
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * p)

variants = ['full', 'noelite', 'greedy', 'constbeta', 'uniform', 'cfonly', 'memtie']
mats = ['SKOP15_16_Hadamard', 'JOLTIK', 'SmallAES', 'LiuSim16_16_Circulant']
summary = {'n_runs': len(rows), 'per_variant_matrix': {}, 'per_variant_pooled': {},
           'paired_vs_full': {}}
by = defaultdict(list)
for r in rows:
    by[(r['variant'], r['matrix'])].append(r)

for v in variants:
    pooled = []
    for m in mats:
        rs = by[(v, m)]; pooled += rs
        h = sum(r['hit'] for r in rs)
        # ERT sweeps: total sweeps spent (hit_sweep or 20000) / hits
        spent = sum(r['hit_sweep'] or 20000 for r in rs)
        summary['per_variant_matrix'][f'{v}:{m}'] = dict(
            hits=h, n=len(rs), rate=round(h / len(rs), 3), wilson95=wilson(h, len(rs)),
            mean_best=round(mean(r['best'] for r in rs), 2),
            median_hit_sweep=median([r['hit_sweep'] for r in rs if r['hit']]) if h else None,
            ert_sweeps=round(spent / h) if h else None,
            mean_evals=round(mean(r['evals'] for r in rs)))
    h = sum(r['hit'] for r in pooled)
    summary['per_variant_pooled'][v] = dict(
        hits=h, n=len(pooled), rate=round(h / len(pooled), 3),
        wilson95=wilson(h, len(pooled)),
        mean_best=round(mean(r['best'] for r in pooled), 2),
        mean_excess_over_goal=round(mean(r['best'] - r['goal'] for r in pooled), 2))

full = {(r['matrix'], r['seed']): r for r in rows if r['variant'] == 'full'}
for v in variants[1:]:
    pairs = [(full[(r['matrix'], r['seed'])], r) for r in rows if r['variant'] == v]
    b = sum(1 for f, r in pairs if f['hit'] and not r['hit'])   # full only
    c = sum(1 for f, r in pairs if r['hit'] and not f['hit'])   # variant only
    summary['paired_vs_full'][v] = dict(
        full_only=b, variant_only=c, both=sum(1 for f, r in pairs if f['hit'] and r['hit']),
        neither=sum(1 for f, r in pairs if not f['hit'] and not r['hit']),
        mcnemar_p=round(mcnemar_exact(b, c), 4),
        mean_best_diff_variant_minus_full=round(mean(r['best'] - f['best'] for f, r in pairs), 2))
    for m in mats:
        pm = [(f, r) for f, r in pairs if r['matrix'] == m]
        bm = sum(1 for f, r in pm if f['hit'] and not r['hit'])
        cm = sum(1 for f, r in pm if r['hit'] and not f['hit'])
        summary['paired_vs_full'][f'{v}:{m}'] = dict(
            full_only=bm, variant_only=cm, mcnemar_p=round(mcnemar_exact(bm, cm), 4))

(RESULTS / 'abl_summary.json').write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
