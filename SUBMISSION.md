# Submission mechanics

## Decisions (made 2026-12-22)
- Author: Uglješa Stajić, Independent researcher, ugljesa@faturify.com.
  Applied consistently in paper.md, paper.tex (LaTeX escapes), and the
  metadata below. Algorithm name stays "Stajic" (ASCII) for searchability.
- Venue order: ePrint first (priority, no review delay; does not block
  later conference submission), then workshop/TCHES/FSE version.

## ePrint submission steps
1. eprint.iacr.org -> Submit a paper (account with ugljesa@faturify.com).
2. Upload paper/paper.pdf (included in this package, 7 pages).
3. Paste title/abstract/keywords from the metadata below; author
   Uglješa Stajić, affiliation Independent researcher.
4. Category: closest to secret-key / implementation in the form.
5. License: CC BY 4.0 recommended.
6. Comments: link to code archive (GitHub/Zenodo) once uploaded.
7. Submit; keep the ePrint number for later versions/citations.

## Paper files (done 2026-12-22)
- paper/paper.pdf: compiled 7-page PDF, ready to upload to ePrint.
  Title/author diacritics, abstract, sections 1-8, references,
  Appendices A-D and Tables 1-3 checked in the PDF text.
- paper/paper.tex: complete LaTeX source of the same paper
  (pdfLaTeX on Overleaf if you want to recompile/edit it).
- paper/paper.md: Markdown source the other two were generated from.

## ePrint metadata (prepared, paste-ready)
Title: The Stajic Algorithm: Boltzmann Coordinate Descent for
Low-Depth XOR Circuits
Author: Uglješa Stajić, Independent researcher, ugljesa@faturify.com
Abstract:
We present Stajic, a stochastic local-search algorithm for discovering low-depth XOR circuits (linear straight-line programs) for the linear layers of block ciphers. Each output row is decomposed into intermediate forms of weight 2–4; a circuit is a choice of one decomposition per row, and its cost is the number of output gates plus the size of the union of chosen forms. Stajic performs Boltzmann (softmax) coordinate descent over rows with an elite-archive restart mechanism and cyclic temperature annealing. On the full 16×16 SFX23 benchmark it matches every published depth-3 XOR2 record and improves one (SKOP15 Hadamard, 46 vs 47 gates). At 32×32 it matches every published gate record on the genuinely 32-dimensional matrices except one record inherited from a prior circuit, and improves the listed records on three matrices that decompose into two identical 16×16 blocks (Hadamard-32 and SKOP-involutory-32: 92 vs 94; KLSW merged area 218.72 vs 219.40 GE). In a same-machine comparison, the proposed method achieved competitive circuit quality with substantially lower estimated computational effort. Median ratios of 363× under estimated core-time normalization and 964× under cumulative wall-time normalization were observed, subject to the timing limitations described in Appendix A. All circuits are provided and independently verifiable with the included checker.
Keywords: linear layers; XOR circuits; straight-line programs;
low-latency implementation; Boltzmann sampling; coordinate descent;
AES MixColumns; MDS matrices
Category: Secret-key cryptography / Implementation (choose closest in
the ePrint form)
License: choose CC BY 4.0 if you want maximum reuse/citation, or
ePrint default otherwise.
Comments field: "Code, circuits and verification scripts in the
accompanying archive. Independent reproduction notebook: https://www.kaggle.com/code/ugljesastajic/notebookc7d116c829"
+ archive link once published (GitHub/Zenodo).

## Before pressing submit
- [x] Name diacritics decided and consistent everywhere
- [x] Affiliation + contact email filled in
- [x] PDF compiled (paper/paper.pdf, 7 pages), tables/appendices checked
- [x] Final prior-art skim done 2026-12-22 (Appendix D): Zhao et al.
      ePrint 2026/3077 (low-area MILP, STM/XOR4, not depth-3 UMC) and
      Volokitin ePrint 2026/3315 (larger NIST matrices, depth 4-6)
      found and distinguished; neither changes the records claimed
- [ ] Zip uploaded somewhere stable (GitHub release or Zenodo DOI)
      and linked in the paper/comments
- [x] Kaggle notebook saved as reproduction record: https://www.kaggle.com/code/ugljesastajic/notebookc7d116c829
