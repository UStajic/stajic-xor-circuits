#!/usr/bin/env python3
"""Time-to-target comparison with explicit timing methodology.

Competitor times come from competitor/comparison.json: per-stage
cumulative times. Two normalizations are reported side by side:
  wall_sum_s  - sum of per-run wall seconds as logged (measured)
  core_s      - wall_sum_s * core_scale, where core_scale (~0.70) is an
                ESTIMATE of effective cores on the shared VM, not a
                measured CPU time. Ratios are given for both so readers
                can see the sensitivity; the headline ratio in the paper
                uses core_s and is labelled as estimated.
Stajic times: expected running time (ERT) to first hit from
results/bench_final.csv measured wall_s per run (wall-clock seconds
per single-threaded run; NOT process CPU time — no CPU-time logging
was done for either solver, and competitor core-seconds are estimates
via core_scale, not measured CPU time),
plus measured preparation time (prepare.py, 0.19 s per 16x16 matrix)
added once to the ERT. Note core_scale varies by preset (quick ~0.70,
standard 0.19-0.38) because it absorbs different parallelism/contention
in the logged runs; wall_sum is cumulative per-run wall time, NOT
elapsed wall-clock. Both ratios are therefore provisional estimates,
not independently established speedups.
"""
import csv
import json
import statistics
from collections import defaultdict

PREP_S = 0.19  # measured prepare.py time per 16x16 matrix (s)

def main():
    comp = json.load(open('competitor/comparison.json'))
    rows = list(csv.DictReader(open('results/bench_final.csv')))
    by = defaultdict(list)
    for r in rows:
        if r['config'] == 'beta40':
            by[r['matrix']].append(r)
    out = {}
    for preset in ('quick', 'standard'):
        if preset not in comp:
            continue
        out[preset] = {}
        ratios_core, ratios_wall = [], []
        for mat, d in comp[preset].items():
            runs = by.get(mat, [])
            hits = [r for r in runs if r['hit'] == '1']
            if runs and hits:
                mean_cpu = statistics.mean(float(r['wall_s']) for r in runs)
                ert = mean_cpu * len(runs) / len(hits) + PREP_S  # preparation, once
                hit_walls = sorted(float(r['wall_s']) for r in hits)
            else:
                ert, hit_walls = None, []
            entry = {
                'competitor_best_gates': d['taha_best_gates'],
                'competitor_wall_sum_s': d['taha_wall_sum_s'],
                'competitor_core_s_estimated': d['taha_total_core_s'],
                'core_scale_estimate': d['core_scale'],
                'stajic_ert_wall_s': round(ert, 2) if ert else None,
                'stajic_hit_wall_s_median': round(statistics.median(hit_walls), 2) if hit_walls else None,
                'stajic_hits': f"{len(hits)}/{len(runs)}",
            }
            if ert and d['taha_core_to_taha_record']:
                entry['ratio_core_estimated'] = round(d['taha_core_to_taha_record'] / ert)
                ratios_core.append(entry['ratio_core_estimated'])
                wall_to = d['taha_core_to_taha_record'] / d['core_scale']
                entry['ratio_wall_measured'] = round(wall_to / ert)
                ratios_wall.append(entry['ratio_wall_measured'])
            out[preset][mat] = entry
        out[preset]['_median_ratio_core_estimated'] = (
            statistics.median(ratios_core) if ratios_core else None)
        out[preset]['_median_ratio_wall_measured'] = (
            statistics.median(ratios_wall) if ratios_wall else None)
    json.dump(out, open('results/time_to_target.json', 'w'), indent=1)
    for preset, d in out.items():
        print(preset, 'median ratio core(est)=', d['_median_ratio_core_estimated'],
              'wall(measured)=', d['_median_ratio_wall_measured'])

if __name__ == '__main__':
    main()
