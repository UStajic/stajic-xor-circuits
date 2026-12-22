# Verify it yourself (laptop guide)

You need: Python 3 (any recent version) and a C++17 compiler (g++ or clang++).
No internet, no packages for the main checks.

## 1. Check every claimed circuit (the proof) — 1 minute
From the unzipped folder:
    python3 code/verify_all.py
Expected: 24 lines starting with OK, ending with "ALL CIRCUITS VERIFIED".
This checks each circuit symbolically against its matrix and confirms the
gate counts in the paper, including Hadamard-16 = 46, Hadamard-32 = 92,
SKOP-inv-32 = 92, KLSW area = 218.72 GE, AES = 97.

## 2. Re-run the search yourself — a few minutes
    g++ -O3 -march=native -std=c++17 code/stajic.cpp -o stajic
    python3 code/prepare.py matrices/SKOP15_16_Hadamard.mat.txt opts_had
    ./stajic opts_had 8301 20000 46 had.sel
    python3 code/verify.py matrices/SKOP15_16_Hadamard.mat.txt had.sel 500
Expected: solver reaches best 46 (seed 8301 verified; hit rate ~1 in 3 for the tuned configuration (10/32; default schedule 8/64)
at 20k sweeps, see results/stats.json); verifier prints gates 46, depth 3.

AES 32x32 (record 97):
    python3 code/prepare.py matrices/AES.mat.txt opts_aes
    ./stajic opts_aes 8001 20000 97 aes.sel
    python3 code/verify.py matrices/AES.mat.txt aes.sel 500
Expected: best 97 within seconds.

LiuSim 32x32 (107; the 106 record is inherited, see paper):
    python3 code/prepare.py matrices/FSE_LiuSim16_32_Circulant.mat.txt opts_ls
    ./stajic opts_ls 9801 60000 107 ls.sel cycle=128 beta0=5.0 beta1=11.0
Expected: best 107 (4/4 seeds in our runs; each run ~1-3 min single core).

## 2b. Regenerate the paper tables and statistics
    python3 code/make_tables.py
Expected: 16x16 table (Hadamard prev 47 -> 46), separate real/decomposable
32x32 tables, and results/stats.json with Wilson 95% CIs.

## 3. Optional: exact tools (needs ortools)
    pip install ortools
    python3 code/exact_cap.py opts_aes 96 1800 aes.sel   # AES 96: UNKNOWN expected
    python3 code/lns.py opts_ls ls.sel ls2.sel 900 9701 10 5

## What to check before submitting anywhere
- Author name spelling/diacritics (Stajic / Stajić) and affiliation line.
- References: fill in full citations (venues, years, DOIs) — marked in paper.
- Prior-art check: confirm Hadamard 46 / doubled 92s / KLSW area are not
  already published (search ePrint + recent FSE/CHES/TCHES proceedings).
- Decide venue/format (ePrint note vs workshop vs journal) and convert
  paper/paper.md to that template; paper.tex is a starting point.
- Keep this zip as the artifact; its checksums are in SHA256SUMS.
