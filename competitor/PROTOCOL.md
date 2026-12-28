# Head-to-head protocol: Stajic vs Taha & Reyhani-Masoleh code (same machine)

Historical protocol (2026-12-21), retained as protocol history. Raw
outputs of this older development-machine comparison are not included
in this package; summaries are in competitor/comparison.json,
competitor/runs_digest.txt and competitor/verification.json. The
controlled comparison is Appendix A of the paper.

Date: 2026-12-21 (started 23:06 CET). Machine: this VM (4 vCPU visible,
~1.5 shared cores, 7 GB RAM, g++ 13.3, Python 3.12). Both solvers run
single-threaded per run; parallelism only across independent runs, and
all comparisons are in core-seconds so parallelism cancels.

## Solvers

- Stajic (author's implementation), generalized build from the 16x16 benchmark
  modes baseline/memory/restart, 20,000 sweeps/run unless stated
  (that build is not included in this package).
- Taha code: github.com/Carleton-SCI/low-latency-linear-layers
  (commit recorded at clone time), `slpd.py run` driving `src/dbs.cpp`
  (C++17, single-threaded, deterministic per seed). Presets:
  - quick: stage 1 = 8 runs width 500; stages 2-4 = 2 seeds, small budgets
  - standard: stage 1 = 14 runs width 2000; stages 2-4 = 4 seeds
  - paper: 56 stage-1 runs (widths 2000/8000), 8 seeds stages 2-4;
    ~8.5 core-hours per 16x16 matrix on the authors' server — run only
    if time permits, on a subset, and reported separately.

## Matrices

The 11 16x16 SFX23 matrices. Use Taha repo `bench/` files; verified
2026-12-21: all 11 match the Stajic benchmark matrices entry-by-entry
(content-matched in `run_taha.py`). Note: repo `JOLTIK.txt` and
`FSE_SKOP15_16_Involutory.txt` are byte-identical — the same matrix
listed twice, as in the SFX23 benchmark. Taha's pipeline is
deterministic per seed, so it is run once and reported for both.

Anytime in core-seconds: Taha stages run sequentially, runs within a
stage in parallel; each dbs run is single-threaded and its log records
its seconds. Cumulative core-time to a gate count = sum of run seconds
for all runs in earlier stages plus runs up to the one that first
achieved it. Stajic anytime: ERT and best-after-k-runs from
calibration run walls on this machine (raw file not included).

## Metrics (per matrix)

1. Best XOR2 gate count at depth 3 found, and core-seconds to first
   reach (a) the SFX23 record, (b) the Taha record, (c) Stajic's best
   (incl. Hadamard 46).
2. Best gates at fixed core-time budgets: 10 s, 60 s, 600 s
   (anytime curve from run logs where available).
3. Best XOR3-merged UMC area found within the same budgets
   (Taha tool reports UMC/STM areas natively; Stajic areas computed with
   the same maximum-matching merge, validated earlier).
4. Success rate to record over repeated runs where the solver is
   randomized (Stajic: 32 seeds; Taha: per-seed stage runs as logged).

## Fairness notes

- Both solvers start from the matrix only. Taha and Reyhani-Masoleh
  obtained 45 gates for SmallScale AES and 94 for Hadamard-32 in
  additional stage-4 runs seeded with published SFX23 circuits; the
  matrix-only presets start without those circuits, so a from-scratch
  miss there is a property of the preset, to be reported as such, not
  hidden. (Their Hadamard-16 result was 47 gates; the 46-gate circuit
  is the present work's.)
- Taha's pipeline also optimizes merged area in stage 4; Stajic as
  shipped optimizes XOR2 count only (my merge-aware post-process is
  reported separately and not credited to Stajic search time).
- Stajic numbers from the earlier benchmark were measured on this same
  machine; calibration run walls (1.1-1.9 s/run) convert evaluations
  to core-seconds. Where possible, rerun Stajic timing calibration in
  the same session as the Taha runs to control for machine load.
- Every circuit either solver reports as a best is re-verified with
  the verifier (symbolic mask match + depth).

## Deliverable

a report with a clear statement of which budgets were actually run
(raw logs not included in this package).
