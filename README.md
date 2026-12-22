# The Stajic Algorithm

**Boltzmann coordinate descent for low-depth XOR circuits**

By [Uglješa Stajić](mailto:ugljesa@faturify.com) — Independent researcher

Stajic is a stochastic local-search algorithm that discovers depth-3 XOR
circuits (linear straight-line programs) for the linear layers of block
ciphers. Each output row is decomposed into intermediate forms of weight
2–4; a circuit is a choice of one decomposition per row, and its cost is
the number of output gates plus the size of the union of chosen forms.
The search performs Boltzmann (softmax) coordinate descent over rows,
with cyclic temperature annealing and elite-archive restarts — one C++
file, no pipeline stages.

## Headline results

- **16×16 (SFX23 benchmark):** matches every published depth-3 XOR2
  record and improves one — SKOP15 Hadamard at **46 gates** (published 47).
- **32×32 genuinely 32-dimensional:** matches the gate records for AES
  MixColumns (97), BeiKraLea circulant (104), LiWang-32 (98),
  LiWang-involutory-32 (87), Toeplitz-32 (101) and LiuSim circulant
  (107). The one exception is LiuSim-SFX 106, a record inherited from a
  prior published circuit; Stajic reaches 107.
- **32×32 decomposable** (two identical 16×16 blocks, reported
  separately): Hadamard-32 and SKOP-involutory-32 at **92 gates**
  (listed 94); KLSW merged area **218.72 GE** (listed 219.40; doubling the published
SarSye-involutory-16 area implies 218.10 GE, so this is not claimed
as the best known construction — see paper Section 5).
- **Compute:** in a same-machine head-to-head against the released
  Taha–Reyhani-Masoleh code (ePrint 2026/2980) indicates substantially
  lower observed computational effort; timing-methodology differences
  limit direct quantitative comparison (paper, Appendix A).
  Typical reproduction runs find Hadamard-46 and AES-97 in about one
  second each on ordinary hosted CPUs.

All circuits are included and independently verifiable. An author-led
reproduction on separate hardware (Kaggle) (checksums, all 24 circuits, Hadamard/AES/LiuSim
searches, table regeneration — ALL CHECKS PASSED) is public at
https://www.kaggle.com/code/ugljesastajic/notebookc7d116c829

## Verify it yourself (1 minute)

```bash
python3 code/verify_all.py        # expect: ALL CIRCUITS VERIFIED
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
| `paper/` | Manuscript (`paper.md`, `paper.tex`, `paper.pdf`, Figure 1) |
| `code/` | Search (`stajic.cpp`), area polish, preparation, verifier, table/timing scripts |
| `circuits/` | 24 claimed circuits, gate-level exports (`gate_level/`), area witnesses (`area/`), unseen-matrix witnesses |
| `matrices/` | Benchmark matrices verbatim, plus unseen test matrices |
| `results/` | Machine-readable tables, hit-rate statistics, timing data |
| `competitor/` | Head-to-head protocol, commands, per-run digest, verification of all 44 competitor circuits |
| `REPRODUCE.md` | Step-by-step reproduction guide |
| `RESULTS.md` | Results summary |

## Honest caveats

Gate counts are realized verifier counts, never selection costs
(selection cost is an upper bound; reconstruction can realize fewer
gates). The search does not credit output reuse. Decomposable and
genuinely 32-dimensional results are always reported separately.
Merged-area numbers use forest matching for XOR3 merges (chain merges
are not realizable). Speedup ratios are provisional estimates pending
independent reproduction of the timing ratios. Details in the paper, Sections 2 and 4–5 and
Appendix A.

## License

Code, circuits and data: Apache-2.0 (see [LICENSE](LICENSE)).
Manuscript text: CC BY 4.0. Competitor artifacts remain under their
original terms; matrices originate from the cited publications.
