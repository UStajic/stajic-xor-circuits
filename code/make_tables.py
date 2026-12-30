#!/usr/bin/env python3
"""Regenerate publication tables from circuits/ + results/ CSVs.
Run from package root: python3 code/make_tables.py
Writes results/table16.json, results/table32.json, results/stats.json,
results/area16_summary.json
and prints markdown tables. Previous records: Taha & Reyhani-Masoleh,
ePrint 2026/2980, summary.json (commit 2237261)."""
import csv
import json
import math
import statistics
import subprocess
from collections import defaultdict

PREV16 = {  # previous published XOR2 record / UMC area record
    'JOLTIK': (46, 122.72), 'SmallAES': (45, 118.39),
    'SKOP15_16_Hadamard': (47, 122.38), 'SKOP15_16_Involutory': (46, 122.72),
    'LiWang16_16_Involutory': (46, 122.72), 'LiuSim16_16_Circulant': (43, 116.04),
    'LiWang16_16_Circulant': (43, 116.04), 'SarSye16_16_Toeplitz': (42, 111.37),
    'SarSye16_16_Involutory': (40, 109.05), 'JeaPeySim_16': (43, 111.71),
    'JeaPeySim_16_Involutory': (46, 121.05)}
PREV32_REAL = {
    'AES': (97, 258.77), 'C_BeiKraLea16_32_Circulant': (104, 264.12),
    'FSE_LiWang16_32': (98, 247.45), 'FSE_LiWang16_32_Involutory': (87, 243.06),
    'ToSC_SarSye16_32_Toeplitz': (101, 259.45),
    'FSE_LiuSim16_32_Circulant': (107, 274.79),
    'FSE_LiuSim16_32_Circulant_SFX': (106, 274.79)}
PREV32_DECOMP = {  # circuit -> (matrix, prev gates, prev area)
    'Hadamard32_92': ('FSE_SKOP15_32_Hadamard', 94, 244.76),
    'SKOPinv32_92': ('FSE_SKOP15_32_Involutory', 94, 250.42),
    'KLSW_80': ('KLSW', 80, 219.40),
    'JPSTsub_86': ('ePrint_JeaPeySim_32_Subfield', 86, 223.42),
    '168_130_82': ('168_130', 82, 221.07)}

def verify(mat, circ):
    return json.loads(subprocess.run(
        ['python3', 'code/verify.py', f'matrices/{mat}.mat.txt', circ, '500'],
        capture_output=True, text=True).stdout)

def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - h), 3), round(min(1, c + h), 3))

def main():
    t16 = {}
    for name, (prev, aprev) in PREV16.items():
        v = verify(name, f'circuits/{name}.sel')
        t16[name] = {'prev_record': prev, 'prev_area_record': aprev, **v}
    json.dump(t16, open('results/table16.json', 'w'), indent=1)
    area = {}
    for name, (prev, aprev) in PREV16.items():
        v = json.loads(subprocess.run(
            ['python3', 'code/verify.py', f'matrices/{name}.mat.txt',
             f'circuits/area/{name}.sel', '2000'],
            capture_output=True, text=True).stdout)
        # best area over BOTH the area witness and the gate-count circuit
        vg = json.loads(subprocess.run(
            ['python3', 'code/verify.py', f'matrices/{name}.mat.txt',
             f'circuits/{name}.sel', '2000'],
            capture_output=True, text=True).stdout)
        best = v if v['ge'] <= vg['ge'] else vg
        area[name] = {'ge': best['ge'], 'gates': best['min_ge_gates'],
                      'merges': best['merges'], 'record': aprev,
                      'diff': round(best['ge'] - aprev, 2),
                      'witness': 'area' if best is v else 'gate-count'}
    json.dump(area, open('results/area16_summary.json', 'w'), indent=1)
    print('area16_summary regenerated')
    print('| Matrix | Prev | Stajic | Prev area |')
    print('|---|---:|---:|---:|')
    for n, r in t16.items():
        print(f"| {n} | {r['prev_record']} | {r['gates']} | {r['prev_area_record']} |")

    # area-optimized witnesses that can beat the gate-count circuit's GE
    AREA32 = {'AES': 'circuits/area/AES32.sel',
              'FSE_LiuSim16_32_Circulant_SFX': 'circuits/area/LiuSimSFX32.sel',
              'FSE_LiWang16_32_Involutory':
                  'circuits/FSE_LiWang16_32_Involutory_area.sel'}
    t32 = {'real': {}, 'decomposable': {}}
    for name, (prev, aprev) in PREV32_REAL.items():
        v = verify(name, f'circuits/{name}.sel')
        rec = {'prev_record': prev, 'prev_area_record': aprev, **v}
        best_ge, best_gates, witness = v['ge'], v['min_ge_gates'], 'gate-count circuit'
        if name in AREA32:
            va = json.loads(subprocess.run(
                ['python3', 'code/verify.py', f'matrices/{name}.mat.txt',
                 AREA32[name], '2000'],
                capture_output=True, text=True).stdout)
            if va['ge'] < best_ge:
                best_ge, best_gates, witness = va['ge'], va['min_ge_gates'], AREA32[name]
        rec['best_area_ge'] = best_ge
        rec['best_area_gates'] = best_gates
        rec['best_area_witness'] = witness
        rec['best_area_gap'] = round(best_ge - aprev, 2)
        t32['real'][name] = rec
    for circ, (mat, prev, aprev) in PREV32_DECOMP.items():
        v = verify(mat, f'circuits/{circ}.sel')
        t32['decomposable'][circ] = {'matrix': mat, 'prev_record': prev,
                                     'prev_area_record': aprev, **v}
    json.dump(t32, open('results/table32.json', 'w'), indent=1)
    for group in ('real', 'decomposable'):
        print(f'\n32x32 {group}:')
        for n, r in t32[group].items():
            print(f"  {n}: prev {r['prev_record']} -> {r['gates']} gates, "
                  f"GE {r['ge']} (prev area {r['prev_area_record']})")

    # hit-rate statistics with Wilson 95% CIs from benchmark CSVs
    stats = {}
    for fn in ('results/bench_main.csv', 'results/bench_final.csv',
               'results/bench32_off0.csv'):
        try:
            rows = list(csv.DictReader(open(fn)))
        except FileNotFoundError:
            continue
        agg = defaultdict(lambda: [0, 0, []])
        for r in rows:
            key = (r.get('config', 'bench32'), r['matrix'])
            agg[key][1] += 1
            hit = r.get('hit') in ('1', 'True', 'true') or (
                'best' in r and 'goal' in r and int(r['best']) <= int(r['goal']))
            if hit:
                agg[key][0] += 1
                if r.get('hit_sweep'):
                    agg[key][2].append(int(float(r['hit_sweep'])))
        for (cfg, mat), (k, n, sweeps) in sorted(agg.items()):
            sweeps.sort()
            stats[f'{fn}:{cfg}:{mat}'] = {
                'hits': k, 'runs': n, 'rate': round(k / n, 3) if n else None,
                'wilson95': wilson(k, n),
                'median_hit_sweep': statistics.median(sweeps) if sweeps else None}
    json.dump(stats, open('results/stats.json', 'w'), indent=1)
    print(f'\nstats entries: {len(stats)} -> results/stats.json')

if __name__ == '__main__':
    main()
