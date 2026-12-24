#!/usr/bin/env python3
"""Package-layout paths adapted (code/ + results/ + abl_work/);
variant definitions, seeds and budgets unchanged from the recorded runs.
Controlled causal ablation for Stajic paper #1.
7 variants x 4 matrices x 32 fresh seeds (9101-9132, unused in tuning),
20000 sweeps, goal = record (early stop). Checkpointed CSV, resumable.
Primary budget: sweeps (evals recorded; cfonly evaluates fewer options/sweep).
"""
import csv, subprocess, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / 'results'
WORK = ROOT / 'abl_work'  # generated options/selections (see REPRODUCE.md)
TARGETS = {'SKOP15_16_Hadamard': 46, 'JOLTIK': 46, 'SmallAES': 45,
           'LiuSim16_16_Circulant': 43}
VARIANTS = {
    'full': [],                                            # beta40 default
    'noelite': ['elite=0'],
    'greedy': ['beta0=1000', 'beta1=1000'],                # argmin, elite on
    'constbeta': ['beta0=6.5', 'beta1=6.5'],               # no anneal/reheat slope
    'uniform': ['beta0=0', 'beta1=0', 'elite=0'],          # random sampling
    'cfonly': ['cfonly=1'],                                # cancellation-free only
    'memtie': ['memtie=1'],
}
SEEDS = list(range(9101, 9133))
SWEEPS = 20000
OUT = RESULTS / 'abl_results.csv'
FIELDS = ['variant', 'matrix', 'seed', 'goal', 'best', 'hit', 'hit_sweep',
          'hit_evals', 'evals', 'wall_s']

def job(args):
    var, mat, seed = args
    sel = WORK / 'sel' / f'{mat}-{seed}-{var}.sel'
    cmd = [str(HERE / 'abl_solver'), str(WORK / 'opts' / mat), str(seed),
           str(SWEEPS), str(TARGETS[mat]), str(sel)] + VARIANTS[var]
    t0 = time.time()
    out = subprocess.check_output(cmd, text=True)
    best = 10**9; hit_sweep = ''; hit_evals = ''; evals = None
    for line in out.splitlines():
        p = line.split()
        if p[0] == 'end':
            evals, best = int(p[1]), int(p[2])
        elif p[0].isdigit():
            sweep, ev, cost = int(p[0]), int(p[1]), int(p[2])
            if cost <= TARGETS[mat] and hit_sweep == '':
                hit_sweep, hit_evals = sweep, ev
    return dict(variant=var, matrix=mat, seed=seed, goal=TARGETS[mat], best=best,
                hit=int(best <= TARGETS[mat]), hit_sweep=hit_sweep,
                hit_evals=hit_evals, evals=evals,
                wall_s=round(time.time() - t0, 3))

def main():
    (WORK / 'sel').mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        for r in csv.DictReader(open(OUT)):
            done.add((r['variant'], r['matrix'], int(r['seed'])))
    jobs = [(v, m, s) for v in VARIANTS for m in TARGETS for s in SEEDS
            if (v, m, s) not in done]
    print(f'{len(done)} done, {len(jobs)} to run', flush=True)
    mode = 'a' if OUT.exists() else 'w'
    with open(OUT, mode, newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if mode == 'w':
            w.writeheader()
        with ProcessPoolExecutor(4) as pool:
            futs = [pool.submit(job, j) for j in jobs]
            for i, fut in enumerate(as_completed(futs), 1):
                w.writerow(fut.result()); f.flush()
                if i % 100 == 0:
                    print(i, '/', len(jobs), flush=True)
    print('complete')

if __name__ == '__main__':
    main()
