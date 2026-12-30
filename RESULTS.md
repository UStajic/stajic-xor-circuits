# Results summary (updated 2026-12-28)

Records: Taha & Reyhani-Masoleh summary.json best XOR2 / UMC area.
All circuits verified with the included checker (symbolic, depth 3, forest-matching merges); verify_all.py also traverses all 101 selections + 24 gate-level exports.

## Decomposable matrices (2 identical 16×16 blocks) — doubled results
| Matrix | Block | Doubled | Listed record |
|---|---|---:|---:|
| SKOP Hadamard 32 | Hadamard-16 (46) | **92** | 94 |
| SKOP involutory 32 | SKOP-inv-16/Joltik (46) | **92** | 94 |
| KLSW | SarSye-inv-16 (40) | 80, area **218.72** | 80, 219.40 |
| JeaPeySim subfield 32 | JeaPeySim-16 (43) | 86 | 86 |
| 168_130 | unnamed 16 (41 realized) | 82 | 82 |

## Real 32×32 gate benchmark (16 seeds, 20k sweeps, goal=record)
AES 97: 15/16. BeiKraLea 104: 16/16. LiWang-32 98: 2/16.
LiWang-inv 87: 16/16. Toeplitz-32 101: 3/16.
LiuSim circulant 107: 0/16 (best 108); SFX variant 106: 0/16 (best 107).
With cycle=128, beta 5->11, 60k sweeps: LiuSim 107 4/4 (results/liusim_hard_runs.json), LiuSim-SFX 107 3/4, one seed 108 (results/liusim_sfx_hard_runs.json).
The SFX 106 record was seeded from SFX23's circuit (stage4fromsfx);
LNS from 107 (subset 10 and 14, exact CP-SAT repair) did not find 106.

Record-1 push (8 seeds, 60k sweeps): AES 96 0/8, BeiKraLea 103 0/8,
LiWang-32 97 0/8, LiWang-inv 86 0/8, Toeplitz-32 100 0/8.
AES 96 also 0/4 at 100k sweeps c128cold (unarchived). CP-SAT cap-96 UNKNOWN (unarchived).

## Area (exact GE, corrected counting; best supplied witness per matrix)
Note: paper Table 2 prints both the GE of the gate-record witness
(e.g. AES 267.06, LiuSim-SFX 277.11) and the best verified area
below, with the witness for each.
LiWang-inv **243.06 ties record**. LiuSim-SFX 276.12 (+1.33, polished
witness), LiuSim 277.11 (+2.32, gate-count circuit), AES 262.42
(+3.65, polished witness), BeiKraLea 268.11 (+3.99, gate-count
circuit), LiWang-32 251.44 (+3.99, gate-count circuit), Toeplitz
265.76 (+6.31, gate-count circuit). Earlier direct-objective sweep
values (LiuSim 279.12, Toeplitz 266.44, LiWang-32 254.78, BeiKraLea
274.11) were superseded by these better witnesses.

## 16×16 merged area (best verified witness per matrix; see results/area16_summary.json)
Ties: both circulants 116.04. JeaPeySim-inv 122.38 vs 121.05,
Toeplitz 112.70 vs 111.37, Hadamard 122.72 vs 122.38, SS-inv 109.36
vs 109.05, Joltik family 125.38 vs 122.72, JPST17 117.03 vs 111.71,
SmallAES 123.71 vs 118.39. Every value asserted by verify_all.py.
## Controlled ablations (paper Section 7; paired seeds 9101-9132/9116; eight AES seeds overlap an earlier AES-96 experiment, 20k sweeps)
Pooled 16×16 search-target hits (selection cost) /128: full 102 (79.7%), noelite 61 (47.7%),
greedy 64 (50.0%), constbeta 81 (63.3%), norestart 96 (75.0%,
Hadamard 14/32 vs full 7/32 but JOLTIK 20/32 vs 32/32), memtie 77
(60.2%), elitealways 93 (72.7%), noelite+greedy 66,
constbeta+noelite 70; uniform / cancellation-free-only /
sharing-ignored 0. AES-32 /16: full 15, noelite 1, greedy 11,
constbeta 12, norestart 14, memtie 15, uniform/cfonly/noshare 0.
Incremental scoring matches full-rescoring final selections on checked paired seeds, ~13x
lower CPU per candidate evaluation. Raw: results/abl_results.csv,
results/abl_results2.csv; summaries results/abl_summary*.json.
Historical configuration labels: paper Table 5. Pooled historical
beta40 vs base: 509/608 vs 481/608 (descriptive; datasets differ in
composition).

## Controlled Kaggle comparison (2026-12-24; paper Appendix A)
Experiment 1: 708 records, 4 matrices, seeds 1-32. Stajic default/tuned
target hits and ERTs are in results/kaggle_exp1_summary.csv; competitor
forward beam search (widths 500/2000, stage 1 only) reached none of
the seven targets. Default ERT beat tuned on 6/7 targets.
Experiment 2: 694/694 planned records, 13 matrices (7 published + 6
holdouts). At 60 CPU-s, 10 paired seeds, Stajic best gates were lower
than tested quick/standard presets on 7 matrices, tied on 1
(LiWang circulant 16, 43), and Stajic was the only solver with a
verified witness within cap on 5. Negatives: LiWang-32 98 reached by
no arm (Stajic best 99); Hadamard-46 Stajic 2/10 at 60 CPU-s, 0/2 at
600 CPU-s. Competitor pipelines were budget-truncated (stage jobs
1058/86/8/7); full paper preset untested. Target hits at the 60 CPU-s cap on the seven
matrices with a published gate-count target (70 runs/arm): Stajic
50/70, quick 1/70, standard 0/70; at 10 s: 49, 0, 0; full job
including all exports still 49/70 within 60 s. Reproduce with
`python3 code/timing_audit.py . --no-plot` from the archived run
records in evidence/. All 7,217 archived
witnesses author-verified (GF(2), depth <= 3, 0 failures; witness
archive external but inspectable via public Kaggle outputs
https://www.kaggle.com/code/ugljesastajic/notebooka8e10c3487 and https://www.kaggle.com/code/ugljesastajic/notebook0c8bae5b84;
digests in kaggle_comparison.json).
Compact data: results/kaggle_comparison.json,
results/kaggle_exp1_summary.csv, results/kaggle_exp2_summary.csv,
results/kaggle_comparison_README.md.
