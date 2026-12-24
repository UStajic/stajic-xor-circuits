#!/usr/bin/env python3
"""Package-layout paths adapted (code/ + results/ + abl_work/);
variant definitions, seeds and budgets unchanged from the recorded runs.
Phase 2 ablation: restart/elite factorial, combined ablations, noshare,
AES-32 benchmark (16 seeds). Same seeds/sweeps/goal as phase 1 for 16x16.
Records hit_s (solver-internal seconds at hit) and end_s for evals/sec.
Checkpointed, resumable. Uses abl_solver2 (defaults trajectory-identical)."""
import csv, subprocess, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = ROOT / 'results'
WORK = ROOT / 'abl_work'  # generated options/selections (see REPRODUCE.md)
TARGETS = {'SKOP15_16_Hadamard': 46, 'JOLTIK': 46, 'SmallAES': 45,
           'LiuSim16_16_Circulant': 43, 'AES': 97}
VARIANTS_16 = {
    'noshare': ['noshare=1'],
    'norestart': ['restartmode=3'],
    'elitealways': ['restartmode=2'],
    'noelite_greedy': ['elite=0', 'beta0=1000', 'beta1=1000'],
    'constbeta_noelite': ['elite=0', 'beta0=6.5', 'beta1=6.5'],
}
VARIANTS_AES = {
    'full': [], 'noelite': ['elite=0'],
    'greedy': ['beta0=1000', 'beta1=1000'],
    'constbeta': ['beta0=6.5', 'beta1=6.5'],
    'uniform': ['beta0=0', 'beta1=0', 'elite=0'],
    'cfonly': ['cfonly=1'], 'memtie': ['memtie=1'],
    'norestart': ['restartmode=3'], 'noshare': ['noshare=1'],
}
OUT = RESULTS / 'abl_results2.csv'
FIELDS = ['variant', 'matrix', 'seed', 'goal', 'best', 'hit', 'hit_sweep',
          'hit_evals', 'hit_s', 'evals', 'end_s', 'wall_s']

def job(args):
    var, mat, seed, extra = args
    sel = WORK / 'sel' / f'{mat}-{seed}-{var}.sel'
    cmd = [str(HERE / 'abl_solver2'), str(WORK / 'opts' / mat), str(seed),
           '20000', str(TARGETS[mat]), str(sel)] + extra
    t0 = time.time()
    out = subprocess.check_output(cmd, text=True)
    best = 10**9; hit_sweep = ''; hit_evals = ''; hit_s = ''; evals = None; end_s = ''
    for line in out.splitlines():
        p = line.split()
        if p[0] == 'end':
            evals, best, end_s = int(p[1]), int(p[2]), float(p[4])
        elif p[0].isdigit():
            sweep, ev, cost = int(p[0]), int(p[1]), int(p[2])
            if cost <= TARGETS[mat] and hit_sweep == '':
                hit_sweep, hit_evals, hit_s = sweep, ev, float(p[5])
    return dict(variant=var, matrix=mat, seed=seed, goal=TARGETS[mat], best=best,
                hit=int(best <= TARGETS[mat]), hit_sweep=hit_sweep,
                hit_evals=hit_evals, hit_s=hit_s, evals=evals, end_s=end_s,
                wall_s=round(time.time() - t0, 3))

def main():
    (WORK / 'sel').mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        for r in csv.DictReader(open(OUT)):
            done.add((r['variant'], r['matrix'], int(r['seed'])))
    jobs = []
    for v, extra in VARIANTS_16.items():
        for m in list(TARGETS)[:4]:
            for s in range(9101, 9133):
                if (v, m, s) not in done:
                    jobs.append((v, m, s, extra))
    for v, extra in VARIANTS_AES.items():
        for s in range(9101, 9117):  # 16 seeds for 32x32
            if (v, 'AES', s) not in done:
                jobs.append((v, 'AES', s, extra))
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
