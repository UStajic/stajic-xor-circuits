# Archived comparison run records (24 December 2026)

Run records for the controlled same-machine Kaggle comparison
(paper Appendix A), included so the speed counts are reproducible
from this repository:

```bash
python3 code/timing_audit.py . --no-plot
```

- `runs1.jsonl` — Experiment 1, 708 records (4 matrices, seeds 1–32).
  `prep.json` supplies preparation CPU time for the Stajic runs
  (arm label `ags` in the records).
- `runs2.jsonl` — Experiment 2, 694 records (13 matrices including
  six holdouts; 60 CPU-second cap, 10 paired seeds 101–110, plus
  10-second extra-seed and 600-second sensitivity arms). Each event
  stores discovery time, gate count and additional export cost.

Headline audit output: at the 60 CPU-second cap, on the seven
matrices with a published gate-count target (70 runs per arm),
Stajic reached the target in 50/70 runs, the competitor quick
preset in 1/70 and the standard preset in 0/70; at a 10-second
budget the counts are 49, 0 and 0. Charging the full job including
all exports, Stajic still attains the target within 60 seconds in
49/70 runs. Competitor quick/standard pipelines were
budget-truncated under the caps and the full paper preset was not
tested; no headline speedup ratio is claimed.

The 7,217 archived circuit witnesses themselves are not in this
repository; they passed the author's symbolic verification
(GF(2), depth ≤ 3, zero failures) and are inspectable via the
public Kaggle notebook outputs (Experiment 1
https://www.kaggle.com/code/ugljesastajic/notebooka8e10c3487 and
Experiment 2 https://www.kaggle.com/code/ugljesastajic/notebook0c8bae5b84;
digests in results/kaggle_comparison.json). Historical execution
times are recorded observations on Kaggle hardware, distinct from
runtime on a reader's system.
