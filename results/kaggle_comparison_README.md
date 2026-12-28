# Controlled Kaggle comparison — provenance and configurations

These compact summaries document two author-led Kaggle experiments run
on 2026-12-24 and reported in paper Appendix A. They are not an
independent replication. The full raw archives (including 7,217
archived circuit witnesses) are not redistributed in this package,
but the executed notebooks with outputs are public on Kaggle:
Experiment 1 https://www.kaggle.com/code/ugljesastajic/notebooka8e10c3487 and Experiment 2
(final long run, 8 h 46 min, published 2026-12-24)
https://www.kaggle.com/code/ugljesastajic/notebook0c8bae5b84. The witnesses are inspectable via
those public outputs; the SHA-256 digests in
`kaggle_comparison.json` identify the audited executed notebooks
and result archives.

## Files

- `kaggle_comparison.json` — configurations, arm counts, headline
  tables, witness-verification counts, upload digests and caveats.
- `kaggle_exp1_summary.csv` — Experiment 1 target summary
  (successes, Wilson intervals, total CPU and ERT by arm).
- `kaggle_exp2_summary.csv` — Experiment 2 summary at reported
  budgets (1/10/60/600 CPU-s), including hit counts, ERT, best and
  median gate counts. The paper uses the
  `discovery_plus_export` metric, which charges Stajic preparation
  and circuit export.

## Experiment 1 (708 records)

2026-12-24 00:29:01–02:14:09 UTC. Intel Xeon 2.20 GHz, one pinned
logical core, GCC 13.3.0, depth 3, seeds 1–32. Arms:
`stajic-default` (224 records; cycle 64, β 4.0→9.0, 20,000 sweeps),
`stajic-tuned` (224; cycle 128, β 5.0→11.0, 20,000 sweeps),
`taha-w500`/`taha-w2000` (128 each; competitor forward beam search,
stage 1 only, widths 500/2000), and `taha-pipeline` (4; one shipped
quick-preset run per matrix). Competitor beam runs are scored
against two targets where applicable, so target rows share runs.
ERT is total charged CPU time divided by the number of hits;
failures are included. In this experiment each run was charged its
measured CPU time, adding matrix preparation for Stajic;
verification and circuit export followed the timed Stajic run.

## Experiment 2 (694/694 planned records)

2026-12-24 09:31:03–18:17:16 UTC. Same machine class and pinned
core. Thirteen matrices: seven published matrices and six
deterministic holdouts with row weights 5–8. Main comparison:
10 paired seeds (101–110) under a 60 CPU-second cap for Stajic
(default configuration, 20,000 sweeps, preparation and export
charged) and the competitor quick and standard presets run from
the matrix only. Additional Stajic seeds 111–132 ran under a
10 CPU-second cap; a 600 CPU-second sensitivity arm used two
paired seeds on three matrices. Arm counts: Stajic 422, quick 136,
standard 136.

Competitor pipelines were budget-truncated: recorded stage jobs
were stage 1: 1,058, stage 2: 86, stage 3: 8, stage 4: 7. The full
paper preset was not tested. Equal cap does not mean equal consumed
CPU: Stajic's fixed-sweep attempts often finish before the cap, so
their failure cost in ERT is usually below the cap, whereas
competitor failures are charged actual attempt CPU up to the cap.
ERT is total charged CPU time divided by the number of hits. In
this experiment a successful attempt was charged through the first
qualifying result within budget: for Stajic this included
preparation, discovery and export of that snapshot (earlier exports
were excluded), and for the competitor the time of the first
qualifying circuit was used. For either solver, an unsuccessful
attempt was charged its recorded CPU time up to the budget.

## Verification and negatives

All 7,217 archived witnesses were checked by the author for
symbolic GF(2) correctness and depth ≤ 3 with zero failures
(Experiment 1 Stajic 448; Experiment 2 Stajic 4,914; Experiment 2
competitor 1,855). This remains author-led verification; the public
Kaggle outputs above make the raw evidence inspectable. Negative results are retained in the summaries:
the LiWang-32 target of 98 gates was reached by no arm (Stajic best
99), and Hadamard-46 was reached by Stajic in 2/10 attempts at
60 CPU-s and 0/2 at 600 CPU-s.
