# Stajic: An Annealed Gibbs Search Algorithm for Low-Depth XOR Circuit Synthesis

By [Uglješa Stajić](mailto:ugljesa@faturify.com) — Independent researcher

Stajic is a stochastic local-search algorithm that discovers depth-3 XOR
circuits (linear straight-line programs) for the linear layers of block
ciphers. Each output row is decomposed into intermediate forms of weight
2–4; a circuit is a choice of one decomposition per row, and its cost is
the number of output gates plus the size of the union of chosen forms.
The search performs annealed Gibbs sampling (Boltzmann/softmax
coordinate sampling) over rows, with cyclic temperature annealing
and elite-archive restarts — established Gibbs sampling, simulated
annealing and iterated-local-search principles integrated with a
row-decomposition representation; one C++ file, no pipeline stages.

> ## Speed (measured)
>
> Record-class circuits in seconds, on Kaggle hardware:
>
> - **Hadamard-16, 46 gates (new record): 1.61 s** selected-seed search
>   time (seed 8301, excluding preparation and checking). Across seeds
>   8301–8332 at the current default configuration: 10/32 successes,
>   median successful time 3.81 s.
> - **AES MixColumns-32, 97 gates (matches record): 1.74 s**
>   selected-seed search time (seed 8001). Across seeds 9001–9016:
>   15/16 successes, median successful time 5.09 s.
> - **Equal-budget comparison:** under a 60 CPU-second cap per run
>   (10 paired seeds, 13 matrices including six holdouts), Stajic's
>   best gate count was lower than the tested competitor presets on
>   7 matrices, tied on 1, and it was the only solver to return a
>   verified circuit within the cap on 5. The competitor's
>   quick/standard pipelines were budget-truncated under the cap and
>   its full paper preset was not tested.
> - **Target hits within budget:** on the seven matrices with a
>   published gate-count target (70 runs per arm at the 60
>   CPU-second cap), Stajic reached the target in **50 of 70 runs**,
>   vs **1 of 70** for the competitor quick preset and **0 of 70**
>   for the standard preset; at a 10-second budget the counts are
>   49, 0 and 0. Charging the full job including all exports,
>   Stajic still attains the target within 60 seconds in 49/70
>   runs. Reproduce from the archived run records:
>   `python3 code/timing_audit.py . --no-plot` (see `evidence/`).
> - **Expected time to target:** in the controlled same-machine
>   comparison (paper Appendix A), Stajic's expected running time
>   (total charged CPU, failures included, divided by successes)
>   ranged from 0.52 s to 27.5 s across the tested targets.
>
> No headline speedup ratio is claimed; these are the measured
> numbers, with full protocol and caveats in the paper, Appendix A.

## Main results

- **16×16 (SFX23 benchmark):** matches every published depth-3 XOR2
  record and improves one — SKOP15 Hadamard at **46 gates** (published 47).
- **32×32 non-block-decomposable:** matches the gate records for AES
  MixColumns (97), BeiKraLea circulant (104), LiWang-32 (98),
  LiWang-involutory-32 (87), Toeplitz-32 (101) and LiuSim circulant
  (107). The one exception is LiuSim-SFX 106, a record inherited from a
  prior published circuit; Stajic reaches 107.
- **32×32 decomposable** (two identical 16×16 blocks, reported
  separately; derived by doubling, not independent search):
  Hadamard-32 **92 gates** (listed 94, from the new 16×16 circuit)
  and SKOP-involutory-32 **92 gates** (listed 94, from a previously
  known 16×16 circuit); KLSW merged area **218.72 GE** (listed 219.40; doubling the published
SarSye-involutory-16 area implies 218.10 GE, so this is not claimed
as the best known construction — see paper Section 5).
- **Merged area:** matches the best published values on two of eleven
  16×16 entries (the circulants) and one of seven non-block-decomposable
  32×32 matrices (LiWang-involutory-32); trails the rest.
- **Ablations:** controlled paired-seed ablations (paper Section 7)
  evaluate the contribution of the integration of the cancellation-allowing
  grammar and shared-form objective (removing either: 0/128
  search-target hits), elite-archive reuse (pooled 79.7% → 47.7%
  without it; AES-32 15/16 → 1/16) and annealed sampling (greedy
  50.0%, constant-temperature 63.3%); incremental scoring matches
  full rescoring on the checked paired seeds (selection hash prefixes
  and evaluation counts), at about 13× lower CPU per candidate
  evaluation. Effects are matrix-dependent (see paper).
- **Compute:** controlled same-machine Kaggle comparisons by the author
  against the released Taha–Reyhani-Masoleh code (ePrint 2026/2980)
  are reported in the paper, Appendix A. Under equal 60 CPU-second
  caps (10 paired seeds, 13 matrices including six holdouts),
  Stajic's best gate count was lower than the tested quick/standard
  competitor presets on seven matrices, tied on one, and it was the
  only solver to produce a verified circuit within the cap on five;
  competitor pipelines were budget-truncated and the full paper
  preset was not tested. All 7,217 archived witnesses passed the
  author's symbolic verification at depth ≤ 3 (the run records are
  in `evidence/` and the speed counts reproduce with
  `code/timing_audit.py`; the witness archive itself is external
  but inspectable via the public Kaggle
  notebook outputs: Experiment 1 https://www.kaggle.com/code/ugljesastajic/notebooka8e10c3487 and
  Experiment 2 https://www.kaggle.com/code/ugljesastajic/notebook0c8bae5b84; digests in
  results/kaggle_comparison.json).
  Selected-seed reproduction runs on Kaggle reached
  Hadamard-46 in 1.61 s (seed 8301) and AES-97 in 1.74 s (seed 8001)
  in the public notebook run (selected-seed search times, excluding
  preparation and checking);
  across seeds in the historical tuning dataset Hadamard-46 succeeds
  in 10/32 runs (seeds 8301–8332, tuned configuration = current
  default, cycle 64, β: 4.0 → 9.0; median successful wall time
  3.81 s; the later Kaggle Experiment 1, seeds 1–32, calls cycle 128,
  β: 5.0 → 11.0 "tuned" and recorded 9/32 there, 8/32 at the default
  — Appendix A). Separately, AES-97 succeeds in 15/16 runs (seeds
  9001–9016; median successful time 5.09 s).

All circuits are included and independently verifiable. A reproduction
by the author on separate hardware (Kaggle) is public at
https://www.kaggle.com/code/ugljesastajic/notebookc7d116c829
That saved run shows the older 24-check suite (checksums,
Hadamard/AES/LiuSim searches, table regeneration — ALL CHECKS
PASSED); the current package performs 37 publication assertions plus
full-corpus traversal, which the shipped notebook code invokes.

## Verify it yourself (about a minute on a typical desktop)

Measured here at ~22 s (Python 3.12, shared VM); slower or
virtualized environments can take several minutes. The suite
performs 37 publication assertions, then traverses all 101
selection files and 24 gate-level exports.

```bash
python3 code/verify_all.py        # expect: ALL CIRCUITS VERIFIED
python3 code/timing_audit.py . --no-plot   # speed counts, incl. Target 60 [50, 1, 0]
```

Re-run the search for the Hadamard record:

```bash
g++ -O3 -march=native -std=c++17 code/stajic.cpp -o stajic
python3 code/prepare.py matrices/SKOP15_16_Hadamard.mat.txt opts_had
./stajic opts_had 8301 20000 46 had.sel
python3 code/verify.py matrices/SKOP15_16_Hadamard.mat.txt had.sel 500
# expect: "gates": 46, "depth": 3
```

Full guide with expected outcomes: [REPRODUCE.md](REPRODUCE.md).
The notebook `Stajic-Kaggle-verify.ipynb` runs every check with
PASS/FAIL output.

## Repository layout

| Path | Contents |
|---|---|
| `paper/` | Manuscript (`paper.md`, `paper.tex`, `paper.typ`, `paper.pdf`, Figure 1) |
| `code/` | Search (`stajic.cpp`), area polish, preparation, verifier, timing audit (`timing_audit.py`), table scripts, ablation solvers/drivers/analyzers (`abl_*`) |
| `circuits/` | 24 claimed circuits (168_130_82.sel: selection cost 84, realized 82 gates), gate-level exports (`gate_level/`), area witnesses (`area/`), unseen-matrix witnesses |
| `matrices/` | Benchmark matrices verbatim, plus unseen test matrices |
| `evidence/` | Archived Kaggle comparison run records (`runs1.jsonl`, `runs2.jsonl`) for the speed audit |
| `results/` | Machine-readable tables, hit-rate statistics, ablation runs/summaries (`abl_*`), controlled Kaggle comparison summaries (`kaggle_*`) |
| `competitor/` | Head-to-head protocol, commands, per-run digest, 44 historical verification records (two metrics × two presets × 11 labels; raw circuits not included) |
| `REPRODUCE.md` | Step-by-step reproduction guide |
| `THIRD_PARTY_NOTICES.md` | Provenance of externally sourced material |
| `RESULTS.md` | Results summary |

## Limitations

Benchmark gate counts are realized verifier counts, never selection
costs (selection cost is an upper bound; reconstruction can realize
fewer gates). Ablation hits count runs reaching a selection-cost
target (paper Section 7). The search does not credit output reuse. Decomposable and
non-block-decomposable 32×32 results are always reported separately.
Merged-area numbers use forest matching for XOR3 merges (chain merges
are not realizable). The Kaggle comparison was run by the author, competitor
quick/standard pipelines were budget-truncated under the CPU caps,
and the full paper preset was not tested; no headline speedup ratio
is claimed. Details in the paper, Sections 2, 4–5 and 7 and
Appendix A.

## License

Code, circuits and data: Apache-2.0 (see [LICENSE](LICENSE)).
Manuscript text: CC BY 4.0. Competitor artifacts remain under their
original terms; matrices originate from the cited publications.

## Version

Package version 1.1 (2026-12-28). Source repository:
https://github.com/UStajic/stajic-xor-circuits.
SHA256SUMS checks the other 231 files in this package byte-for-byte.
The bundled notebook has no saved outputs; run it to generate them.
The original 168_130 block selection is not included; the doubled
168_130 circuit is included and verifies.
Core verification/search needs only Python 3.10+ standard library
and a C++17 compiler; see requirements.txt for the optional
ortools dependency of the exact tools.
