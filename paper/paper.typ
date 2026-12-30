#set document(title: "Stajic: An Annealed Gibbs Search Algorithm for Low-Depth XOR Circuit Synthesis", author: "Uglješa Stajić")
#set page(paper: "a4", margin: 2.4cm, numbering: "1")
#set text(font: "Libertinus Serif", size: 11pt, lang: "en")
#set par(justify: true, leading: 0.65em)
#set heading(numbering: "1.")
#show heading.where(level: 1): it => block(above: 1.2em, below: 0.6em)[#text(size: 13pt, weight: "bold")[#it]]
#align(center)[
  #text(size: 17pt, weight: "bold")[Stajic: An Annealed Gibbs Search Algorithm for Low-Depth XOR Circuit Synthesis]
  #v(0.6em)
  #text(size: 12pt)[Uglješa Stajić]
  #v(0.2em)
  Independent researcher \
  ugljesa\@faturify.com
  #v(0.2em)
  December 2026
]
#v(1em)
#block(inset: (x: 1.2em))[
  #align(center)[*Abstract*]
  #v(0.4em)
Minimizing the gate count of XOR circuits under strict depth constraints remains an important challenge in the efficient hardware implementation of cryptographic linear layers. We introduce Stajic, a stochastic search method for depth-3 XOR circuit synthesis that selects one decomposition per output row from intermediate linear forms of Hamming weight two to four, permitting cancellation and evaluating the cost of shared intermediates exactly. The search combines annealed Gibbs sampling, cyclic reheating, and elite-archive restarts.

On the SKOP15 Hadamard 16×16 matrix, Stajic produces a verified 46-gate circuit, improving the previously published depth-3 record of 47 gates. To the best of our knowledge, this is the only new record obtained directly through search in this work. Across the eleven 16×16 SFX23 benchmark entries, comprising eight equivalence classes, Stajic improves one previously published gate-count record and matches the remaining ten; it also matches six of seven gate-count records on non-block-decomposable 32×32 matrices, the exception being a record inherited from a prior circuit. Additional improvements on three block-decomposable 32×32 matrices follow from doubling 16×16 circuits.

For merged area, Stajic matches the best published values on two of eleven 16×16 entries and one of seven non-block-decomposable 32×32 matrices, while trailing the remaining entries. The KLSW area improvement over the listed reference value is not claimed as best known.

Ablation experiments show that removing the elite archive reduces pooled selection-cost target hits from 102 to 61 of 128 trials, while the effect of restarts depends on the matrix and computational budget. Under a 60 CPU-second limit, Stajic achieves lower gate counts than the tested competitor presets on seven of thirteen matrices, ties on one, and is the only solver to produce a verified circuit on five. These comparisons are limited to budget-truncated quick and standard presets and exclude the full paper configuration.

All reported circuits and a verification checker are provided to support reproducibility.

#strong[Keywords:] linear layers; XOR circuits; straight-line programs; low-latency implementation; Gibbs sampling; simulated annealing; AES MixColumns; MDS matrices.

]
#v(0.8em)
= Introduction
<introduction>
The linear layer of a block cipher is a binary matrix M; implementing it in hardware or masked software requires an XOR circuit computing y = Mx. Two costs matter: gate count (area) and depth (latency). Depth-3 circuits for 16×16 and 32×32 cipher matrices have been studied by Boyar--Peralta style heuristics, by the SFX23 benchmark collection, and most recently by Taha and Reyhani-Masoleh, whose four-stage pipeline (beam search over near-ties of a depth-bounded Boyar--Peralta search, backward splitting, beam search, and large-neighborhood search) produced the current records at a cost of roughly 94 thread-hours in total across the four main stages for eleven 16×16 matrices at their paper preset (single-threaded run times summed over stages; neither elapsed time nor time to each record).

Related work falls into three lines: matrix construction (lightweight MDS matrices \[SKOP15, BKL16, LS16, LW16, SS16, JPST17, LSL19\]; Joltik specification \[JNP15\], SmallScale AES \[CMR05\], AES \[DR02\]), depth-unbounded SLP heuristics in the Boyar--Peralta lineage \[BP10, KLSW17\] (the depth-16 AES S-box circuit of \[BP12\] is in that lineage), and low-latency synthesis frameworks \[SFX23, HILL26, TRM26\], including depth-constrained linear optimization (DCLO) \[BFP19\]. The established elements here are the decomposition grammar's ingredients (forms, cancellation, merged-area accounting) and the stochastic-optimization principles below; the contribution claimed is their integration into a unified search formulation --- a row-decomposition representation with an exact shared-intermediate-form objective, searched by annealed Gibbs sampling over row choices with cyclic reheating and elite-archive restarts, with exact incremental scoring via form reference counts --- and the resulting record-class circuits. Section 7 ablates these components individually.

We refer to the proposed method as the Stajic algorithm. Its coordinate updates are single-site Gibbs sampling (heat-bath updates) \[GG84\] under a simulated-annealing schedule \[KGV83\], and its restart strategy draws on elite-based iterated local search \[LMS03\]; no originality is claimed for these general-purpose principles. Note the benchmark contains duplicate problems: the eleven 16×16 entries comprise ten distinct literal matrices and eight equivalence classes under independent row and column permutations (JOLTIK, SKOP15 involutory and LiWang involutory are equivalent, as are the LiuSim and LiWang circulants).

Appendix A reports a controlled same-machine comparison under equal CPU caps against the tested quick/standard competitor presets; those pipelines were budget-truncated under the caps and the full paper preset was not tested, so the comparison is stated only for the tested configurations.

= Problem formulation
<problem-formulation>
Let M be an n×n binary matrix over GF(2), n ∈ {16, 32}, with pairwise distinct rows of Hamming weight 3--8 (all benchmark matrices satisfy this). This is a depth-3 study: the supplied SarSye involutory-32 matrix (matrices/ToSC\_SarSye16\_32\_Involutory.mat.txt), whose listed record is at depth 4 and whose minimum depth is 4, is excluded from all depth-3 tables and comparisons; it is included in the package only for provenance. A #emph[form] is a subset of inputs of weight 2, 3, or 4, computable at depth ≤ 2 (weight 2 at depth 1; weights 3--4 as an XOR of a weight-2 form and one or two inputs, or of two weight-2 forms). An output row y of weight w is computed at depth ≤ 3 as the XOR of two depth-≤2 quantities, possibly with cancellation. This yields a finite set of #emph[options] per row: sets of dependency sets of root-operand pairs (a, b) with a ⊕ b = y: the forms in the dependency trees of a and b. (XORing the whole dependency set does not in general give y; reconstruction follows the tree structure.) A #emph[selection] picks one option per row; its cost is n + |union of chosen forms|, an upper bound on gate count. It is tight when every chosen form is used and no form coincides with an output row; realized gates can be lower when forms go unused or when a form that is also an output is reused as that output's gate (the verifier reports the realized gate count).

#strong[Completeness under restricted circuit assumptions.] Claim: for every depth-≤3 XOR2 circuit there is a selection whose cost C = n + |union of forms| is at most the circuit's gate count, #emph[provided] the output rows have weight 3--8 (as assumed above), no output signal is reused as an input to another output gate, and every non-output gate has weight ≤ 4. Proof sketch: an output gate computes y = a ⊕ b with depth(a), depth(b) ≤ 2. A depth-1 signal has weight 2; a depth-2 signal is the XOR of two weight-≤2 signals, hence weight ≤ 4, and is a form (or an input, or a weight-2 form). Cancellation is included: a and b may share inputs, so y = a ⊕ b with |a|, |b| ≤ 4 and a △ b = y is enumerated among the options. Formally: delete dead non-output gates (those with no path to an output) first; this does not increase the gate count. Let G be the set of remaining non-output gates, each computing a form f(g) of weight ≤ 4. For row i, the output gate combines two root operands $a_i$, $b_i$ with $a_i$ ⊕ $b_i$ = $y_i$ (cancellation included). Let $F_i$ be the set of forms of all non-output gates in the dependency trees of $a_i$ and $b_i$ --- the root operands themselves when they are gates, plus the weight-2 sub-forms they are built from. Note $F_i$ does #strong[not] reconstruct $y_i$ by XORing all its elements (e.g.~t1 = a⊕b, t2 = t1⊕c, y = t2⊕d: t1⊕t2⊕d = c⊕d ≠ y); reconstruction follows the dependency structure, which is exactly what prepare.py enumerates and verify.py rebuilds. $F_i$ is therefore an enumerated option for row i, except when a root operand is zero, handled below. Cancellation inside an intermediate tree needs one normalization step, which we justify explicitly. Let a non-output depth-2 gate compute t = p ⊕ q, where p and q are each an input or a weight-2 form. If p and q share an input, the symmetric difference t = p △ q has weight ≤ 2, so t is zero, an input, or a weight-2 form --- in each case computable at depth ≤ 1 (or not at all, if zero). Every remaining consumer of t is an output gate: a non-output consumer would have depth 3 and could then feed nothing within the depth bound, so it would be dead and already deleted. Replace t in each such output gate by that shallower signal. If t is an input or a weight-2 form, the output function is unchanged, its depth does not increase (the replacement has depth ≤ 1 \< 2), and the weight-2 case needs no new form, since the mask t itself is already the form of the gate that computed it. The gate computing t can then be deleted, and the gates computing p and q are kept only if used elsewhere, so the total gate count does not increase.

The zero case needs care, because it is where normalization can create apparent output reuse. If t = 0, the output equals the other root operand r. Since output rows have weight 3--8 and r has depth ≤ 2, r has weight 3 or 4 and is computed by a depth-2 gate; after the normalization above (applied bottom-up), that gate computes r = p' ⊕ q' with p', q' nonzero, disjoint inputs or weight-2 forms. We do not take the normalized circuit at face value --- r may also be used in other rows, so reading the output as “reusing” r would violate the assumption the claim started from. Instead we choose the enumerated option for this row directly: root operands p', q' (both nonzero, p' ⊕ q' = r = y), whose dependency forms are those in the trees of p' and q'. Those forms are forms of original non-output gates, and r itself need not be included in $F_i$ at all. The same choice handles an original output gate with a zero root operand. Counting is therefore unaffected by the apparent reuse: C charges the n output gates separately, and the union below ranges over a subset of the original non-output gate forms however often a form coincides with an output row or is shared between rows. Applying the normalization bottom-up to every sharing depth-2 gate yields a circuit of no greater gate count and depth in which every intermediate gate's form has the weight its depth suggests (weight 2 at depth 1, weight 3--4 at depth 2) and is in the grammar, with the zero-operand rows handled by the direct option choice just described rather than by the normalized circuit. This normalization is the only transformation used; no claim is made for circuits violating the two stated assumptions (output reuse in the original circuit, non-output gates of weight \> 4 --- the latter cannot occur at depth ≤ 2 in any case, since a depth-2 signal is the XOR of two weight-≤2 signals). The union over i of $F_i$ is a subset of {f(g) : g ∈ G}, so |union| ≤ |G| and C = n + |union| ≤ n + |G| = total gates. ∎

Two cases fall outside the claim. (i) #emph[Output reuse];: prepare.py does not exclude forms equal to another output row, so such a form can appear in a selection; the limitation is representation and counting, not exclusion. If a circuit reuses an output signal as an input to another output gate, the reused output's gate is already paid for, but our cost C = n + |union| charges the row form again as an intermediate form. The search objective therefore does not credit output reuse, although reconstruction can realize it: when a chosen form equals an output row, that form's gate can serve as the output gate instead of being built twice. This occurs in the included 168\_130 circuit: all 52 selected forms are present, two of them also serve as outputs, and exactly those two reuses explain why selection cost 84 realizes 82 gates. A circuit exploiting output reuse can thus realize fewer gates than its selection cost; we do not prove output reuse cannot help further. (ii) #emph[Selection cost vs realized cost];: C counts every chosen form, but reconstruction may leave some forms unused, and output reuse (above) can save further gates, so realized gates can be strictly less than C. Consequently the search objective is an upper bound on realized cost, and an exact infeasibility result for C (e.g.~CP-SAT at a cap) would #strong[not] by itself prove that no circuit with that realized gate count exists. Gate counts in Tables 1--3 and the benchmark results are realized counts from the verifier, never selection costs. The ablation study (Section 7, Table 4) instead counts runs reaching a selection-cost target, as defined there.

Merged area: merge optimization is exact for each reconstructed circuit (maximum matching, below), while the best area across randomized reconstructions is a sampled result. A fan-out-1 gate feeding another gate can merge with it into an XOR3 gate. Merges form a maximum matching on the forest of fan-out-1 non-output gates --- chain merges are not realizable, a subtlety that invalidates naive bipartite-matching counts. We use UMC 180nm areas (XOR2 = 3.00 GE, XOR3 = 4.67 GE; each merge saves 1.33 GE).

= The Stajic algorithm
<the-stajic-algorithm>
State: one option per row, with form reference counts, current cost, and the number of #emph[single-use] forms. A sweep visits rows in random order. For row i, every option's exact delta cost is computed from reference counts, and the next option is sampled from the softmax distribution P(option) ∝ exp(−β·delta/300), where delta is the score difference in units of 1/300 gate (score = 300·cost − bonus·singles + …), so that area-oriented tie-breaking terms can be added (see below). With all other rows fixed, this resampling is a single-site Gibbs (heat-bath) update \[GG84\]. β anneals cyclically between β0 and β1 over a cycle of sweeps, in the simulated-annealing sense \[KGV83\] with periodic reheating; the best selection seen is kept in an elite archive. At the beginning of each cycle, when the elite archive is nonempty, the search restarts from a randomly selected elite solution, perturbed by re-randomizing each row independently with probability 1/perturb\_den, with probability 2/3, and from a random selection otherwise, as in iterated local search \[LMS03\]. This combination --- soft coordinate moves, cyclic reheating, elite restarts --- is the core of the method. More challenging benchmark matrices benefit from longer cycles and colder annealing (cycle = 128, β: 5 → 11); the default is cycle = 64, β: 4 → 9.

An area variant scores selections by 300·cost − 133·singles + a penalty above a gate cap, trading gates for mergeable single-use forms, followed by an exact-area polish that re-optimizes rows against the true merged area. A seeded large-neighborhood search with exact CP-SAT repair and a CP-SAT gate-cap feasibility checker are included as auxiliary tools.

Pseudocode (one run; parameters below):

```
enumerate options per row (prepare.py); elite = {}
for sweep s = 0 .. budget-1:
    if s mod cycle == 0:            # restart
        with prob. 2/3 (if elite nonempty): start from a random elite,
            re-randomizing each row independently with prob. 1/perturb_den
            to a uniformly random cancellation-free option
        else: uniformly random cancellation-free option per row
    beta = beta0 + (beta1 - beta0) * (s mod cycle) / cycle
    for rows i in random order:
        remove row i's forms from reference counts
        for each option o of row i: delta(o) = exact score change
        sample new option with P(o) proportional to exp(-beta*delta/300)
        add its forms to reference counts
    if score improved: record best; stop if goal reached
    if score <= best + 300 and phase mod 3 == 0: insert into elite (max 32)
        # phase = s mod cycle, matching the implementation
return best selection
```

Parameters. Score = 300·cost − bonus·singles + pen·max(0, cost-cap); pure gate count is bonus = pen = 0, the area variant uses bonus = 133 with a cap penalty.

#figure(
  align(center)[#table(
    columns: (21.43%, 28.57%, 28.57%, 21.43%),
    align: (auto,right,right,auto,),
    table.header([Parameter], [Default], [Hard-matrix], [Meaning],),
    table.hline(),
    [cycle], [64], [128], [sweeps per annealing cycle / restart],
    [beta0 -\> beta1], [4.0 -\> 9.0], [5.0 -\> 11.0], [inverse temperature range],
    [elite size], [32], [32], [archived best selections],
    [perturb\_den], [4], [4], [restart re-randomizes \~1/4 of rows],
    [bonus / pen], [0 / 0], [0 / 0], [area-variant weights (133 / cap)],
  )]
  , kind: table
  )

Complexity: option enumeration is a one-time \~0.19 s per matrix at 16×16 (Section 4, Appendix A); options per row range from \~10^2 to \~10^4 (e.g.~Hadamard-16: 16,560 options total, max 1,035 per row; LiuSim-32: 147,744 total, max 11,313 per row). One sweep evaluates every option of every row once, each evaluation O(1) via reference counts (at most 6 forms per option), so a sweep is linear in the total option count; 20,000 sweeps is the standard budget.

Preliminary observations shaped the final design: restricting options to cancellation-free decompositions substantially reduced search performance in earlier experiments, and preliminary trials suggested that neither option pruning (capping extra forms) nor a weight-3-form bonus helped at 32×32; those isolating trials are not archived in this package. Removing cancellation entirely substantially reduces search performance in the controlled study (Section 7).

= Results at 16×16
<results-at-1616>
Stajic matches all eleven published depth-3 XOR2 records (eleven entries, eight equivalence classes; Section 1) and improves SKOP15 Hadamard to #strong[46 gates] (published 47). The resulting 46-gate circuit was verified for functional correctness and compliance with the depth-3 constraint by the included checker; no claim of global optimality is made. Fresh-seed reliability (64 seeds, 20k sweeps, goal = record): JOLTIK 55/64 (Wilson 95% CI \[0.75, 0.92\]), SmallScale AES 52/64 (\[0.70, 0.89\]), Hadamard-46 8/64 (\[0.06, 0.23\]) under the earlier untuned configuration (v3m2); the tuned beta40 configuration reaches 10/32 ≈ 1 in 3 (Wilson 95% CI \[0.18, 0.49\]; results/stats.json), which is the configuration the reproduction guide's seed uses. (Statistics labels: 'beta40' denotes this tuned schedule --- cycle = 64, β: 4.0 → 9.0, now the implementation default; the label is historical and does not mean β → 40. 'v3m2' denotes the earlier untuned annealing schedule, and 'base' the original baseline; Table 5 in Section 7 summarizes the historical configurations we could reconstruct.)

The tuned schedule's advantage is consistent in direction across the three historical datasets that contain both configurations: pooled descriptively, base succeeded in 481/608 runs and beta40 in 509/608 (bench\_ablation 87/128 vs 96/128; bench\_combo 82/128 vs 90/128; bench\_final 312/352 vs 323/352). The pooled figure is descriptive only, because the datasets differ in composition (bench\_final covers eleven matrices, the other two four hard matrices), and the per-matrix effect is not uniform. Hit rates, CIs, and median time-to-target (in sweeps) aggregated by code/make\_tables.py from results/bench\_main.csv, results/bench\_final.csv and results/bench32\_off0.csv are in results/stats.json; that aggregation pools, for each LiuSim-32 variant, 16 shorter and 8 longer runs, so it should be read stratified by sweep budget in the source CSVs.

In a same-machine head-to-head, Taha--Reyhani-Masoleh's released code reached the previously published record on 7 of 11 entries at both quick and standard presets (missing SmallScale, Joltik/SKOP-involutory and LiWang-involutory, and reaching only the old 47 on Hadamard); against the updated records including Hadamard-46, the count is 6 of 11. The controlled same-machine Kaggle comparison (equal CPU caps; competitor quick/standard presets budget-truncated, full paper preset untested) is reported in Appendix A. Gate count and merged area are reported separately throughout: the competitor remains stronger on several area benchmarks, beating ours on SmallScale, and our area ties/gaps are stated per matrix rather than folded into the gate-count comparison.

On merged area we tie the best published values on both circulants (116.04 GE) and trail by 0.31--5.32 GE elsewhere (Table 1; every value is asserted by verify\_all.py against the best verified witness per matrix; see Table 1 caption).

#block(breakable: false)[
Table 1: 16×16 depth-3 results. Gate counts are realized verifier counts; best area is the minimum verified merged area over the gate-count and area-optimized (circuits/area/) witnesses for each matrix, selected witness identified in results/area16\_summary.json. Bold = improves the previous record. Gate-count and best-area columns generally come from different circuits; for example, the Hadamard-16 gate-count circuit has 46 gates and 127.36 GE merged area, while a separate area-optimized circuit has 48 gates and 122.72 GE. The LiWang involutory previous-gates baseline of 46 is not listed directly for that matrix in the \[TRM26\] repository (which lists 47); it follows from permutation equivalence with JOLTIK and SKOP15 involutory, for which 46-gate depth-3 circuits are listed, since row/column permutations preserve gate count and depth. We verified this equivalence directly on the supplied matrices; \[TRM26\] Table 3 likewise gives 46 by transfer, and its repository already lists the 122.72 GE area baseline directly.

#figure(
  align(center)[#table(
    columns: (36%, 15%, 15%, 17%, 17%),
    align: (auto,right,right,right,right,),
    table.header([Matrix], [Prev. gates], [Stajic gates], [Prev. area (GE)], [Stajic best area (GE)],),
    table.hline(),
    [JOLTIK], [46], [46], [122.72], [125.38],
    [SmallScale AES], [45], [45], [118.39], [123.71],
    [SKOP15 Hadamard], [47], [#strong[46]], [122.38], [122.72],
    [SKOP15 involutory], [46], [46], [122.72], [125.38],
    [LiWang involutory], [46], [46], [122.72], [125.38],
    [LiuSim circulant], [43], [43], [116.04], [116.04],
    [LiWang circulant], [43], [43], [116.04], [116.04],
    [SarSye Toeplitz], [42], [42], [111.37], [112.70],
    [SarSye involutory], [40], [40], [109.05], [109.36],
    [JeaPeySim], [43], [43], [111.71], [117.03],
    [JeaPeySim involutory], [46], [46], [121.05], [122.38],
  )]
  , kind: table
  )
]

Figure 1 (paper/figure1\_convergence.png) shows best-cost traces for two selected-seed reproduction runs from the Kaggle reproduction (Appendix C): Hadamard-16 reaching 46 at sweep 3,299 (1.61 s in the public notebook run, seed 8301) and AES MixColumns reaching 97 at sweep 1,319 (1.74 s in the public notebook run, seed 8001). These are individual selected seeds, not typical runtimes, and the times are selected-seed search times excluding preparation and checking. Across seeds in the historical tuning dataset, Hadamard-46 succeeds in 10/32 runs (seeds 8301--8332, tuned configuration = current default, cycle 64, β: 4.0 → 9.0; median successful wall time 3.81 s on the development machine; results/bench\_final.csv). Separately, AES-97 succeeds in 15/16 runs (seeds 9001--9016; median successful time 5.09 s; results/bench32\_off0.csv). In Kaggle Experiment 1 (Appendix A), "tuned" instead denotes cycle 128, β: 5.0 → 11.0; there Hadamard-46 hit 9/32 in the tuned arm and 8/32 at the default.

#figure(image("figure1_convergence.png"),
  caption: [
    Best cost vs sweep (log scale) for Hadamard-16 and AES MixColumns reproduction runs; dashed line = previous record.
  ]
)

= Results at 32×32
<results-at-3232>
Block-decomposable and non-block-decomposable 32×32 matrices are reported in separate tables (results/table32.json: 'decomposable' vs 'real'); records on decomposable matrices follow from 16×16 results and are not claimed as independent 32×32 search achievements. Five of the twelve benchmark matrices decompose, under an input permutation, into two identical 16×16 blocks (Hadamard-32, SKOP-involutory-32, KLSW, JeaPeySim-subfield-32, 168\_130). Doubling the 16×16 results gives #strong[92 gates for Hadamard-32 and SKOP-involutory-32] (listed record 94; SKOP-involutory's 92 follows from the previously known 46-gate 16×16 circuit, Hadamard's from the new 46), KLSW at 80 gates with merged area #strong[218.72 GE] (listed record 219.40; note doubling the published SarSye-involutory-16 area of 109.05 GE would imply 218.10 GE, so 218.72 GE improves the listed KLSW value but is not claimed as the best known construction), and ties on JeaPeySim-subfield (86) and 168\_130 (82).

On the seven non-block-decomposable 32×32 matrices, Stajic matches the gate records for AES MixColumns (97), BeiKraLea circulant (104), LiWang-32 (98), LiWang-involutory-32 (87), Toeplitz-32 (101), and LiuSim circulant (107, 4/4 seeds with the hard-matrix schedule; raw runs in results/liusim\_hard\_runs.json). The single exception is LiuSim-SFX at 106, a record seeded from SFX23's published circuit rather than found from the matrix; Stajic reached 107 in 3 of 4 hard-schedule seeds (results/liusim\_sfx\_hard\_runs.json) and seeded exact LNS did not close the last gate in unarchived trials (subsets of 10 and 14 rows; no original logs in this package). Additional experiments targeting one fewer gate on all five remaining matrices found nothing; AES at 96 gates was not found in the archived runs (0/8 at 60k sweeps, results/bench32\_off-1.csv), nor in four unarchived 100k-sweep trials, and is not proven impossible (an unarchived CP-SAT run at selection-cost cap 96 in this grammar returned UNKNOWN after 30 minutes, leaving feasibility open). On merged area, LiWang-involutory-32 ties the record exactly (243.06 GE); other matrices trail by 1.33--6.31 GE on best verified witnesses (Table 2, last columns; the gate-count circuits alone trail by up to 8.29 GE, for AES), indicating the singles proxy needs exact-area awareness at this size.

#block(breakable: false)[
Table 2: non-block-decomposable 32×32 matrices. "GE of gate-count circuit" is the merged area of the included gate-record witness; "best verified area" is the minimum over that witness and the supplied area-optimized witness named in the last column (gate count of that witness in parentheses where it differs), so the gaps to the previous area records can be read directly: LiWang involutory-32 ties (243.06 GE), and the other six trail by 1.33--6.31 GE.

#figure(
  align(center)[#table(
    columns: (16%, 9%, 10%, 11%, 13%, 13%, 28%),
    align: (auto,right,right,right,right,right,auto,),
    table.header([Matrix], [Prev. gates], [Stajic gates], [Prev. area (GE)], [GE of gate-count circuit], [Best verified area (GE)], [Best-area witness],),
    table.hline(),
    [AES MixColumns], [97], [97], [258.77], [267.06], [262.42], [circuits/area/AES32.sel (99 gates)],
    [BeiKraLea circulant], [104], [104], [264.12], [268.11], [268.11], [gate-count circuit],
    [LiWang-32], [98], [98], [247.45], [251.44], [251.44], [gate-count circuit],
    [LiWang involutory-32], [87], [87], [243.06], [245.04], [243.06], [circuits/FSE\_LiWang16\_32\_Involutory\_area.sel (89 gates)],
    [Toeplitz-32], [101], [101], [259.45], [265.76], [265.76], [gate-count circuit],
    [LiuSim circulant], [107], [107], [274.79], [277.11], [277.11], [gate-count circuit],
    [LiuSim circulant (SFX)], [106], [107], [274.79], [277.11], [276.12], [circuits/area/LiuSimSFX32.sel (108 gates)],
  )]
  , kind: table
  )
]

#block(breakable: false)[
Table 3: decomposable 32×32 matrices (two identical 16×16 blocks; results follow by doubling and are not claimed as 32-dimensional search achievements). Bold = improves the listed record.

#figure(
  align(center)[#table(
    columns: (36%, 15%, 15%, 17%, 17%),
    align: (auto,right,right,right,right,),
    table.header([Matrix], [Listed gates], [Doubled gates], [Listed area (GE)], [GE of doubled circuit],),
    table.hline(),
    [Hadamard-32], [94], [#strong[92]], [244.76], [260.04],
    [SKOP involutory-32], [94], [#strong[92]], [250.42], [260.04],
    [KLSW], [80], [80], [219.40], [#strong[218.72]],
    [JeaPeySim subfield-32], [86], [86], [223.42], [234.06],
    [168\_130], [82], [82], [221.07], [224.72],
  )]
  , kind: table
  )
]

Machine-readable versions: results/table16.json, results/table32.json, results/area16\_summary.json, regenerated by code/make\_tables.py.

= Generalization to unseen matrices
<generalization-to-unseen-matrices>
To check the method is not tuned to the benchmark, we generated eight random invertible 16×16 matrices (row weights 4--8, seed 424242, included in matrices/unseen/) never used during development. Stajic (8 seeds, 20k sweeps each) found verified depth-3 circuits of 44--50 gates, versus 76--86 for naive row-wise implementation (mean 79.5 vs 46.1). Against stronger baselines (code/unseen\_experiment.py): greedy common- subexpression elimination averages 48.9 gates and depth-unbounded a randomized Boyar--Peralta-inspired greedy heuristic (best of 200 randomized tie-breaks; not a faithful implementation of the Boyar--Peralta distance-vector algorithm) 45.6 --- the latter slightly below Stajic, as expected since it is not depth-constrained; Stajic's circuits are depth 3. Budgets are not matched and are reported for transparency (results/unseen\_budgets.json): greedy CSE \~0.002 s per matrix, BP-inspired heuristic \~36 s (200 Python trials), Stajic \~52 s (8 runs of 20k sweeps, best taken). A matched-budget, depth-constrained comparison against that heuristic remains open. All 64 run witnesses and logs are in circuits/unseen/ and results/unseen\_logs.json, and the generation script regenerates matrices, witnesses, and baselines deterministically. No records exist for these matrices; the point is generalization: the same default configuration, without matrix-specific parameter tuning, produced verified depth-3 circuits on all eight unseen matrices.

= Component ablation study
<component-ablation-study>
To evaluate the contribution of individual components, we ran controlled ablations of the unchanged implementation (ablation flags in copies of the solver, `code/abl_solver.cpp` and `code/abl_solver2.cpp`; the default trajectory is regression-checked against the shipped solver: Hadamard seed 8301 reaches 46 at sweep 3,299 with identical evaluation count 54,631,440). Matrices and record targets: Hadamard-16 (46, hard), JOLTIK (46), SmallScale AES (45), LiuSim circulant (43, easy), and AES MixColumns 32×32 (97). We paired variants by seed and allowed up to 20,000 sweeps per run. A run stopped when the selection cost reached the target, so a hit in this section is a search-target hit, not a verified realized gate count: in 9 of 57 saved best-per-cell checks the selection score exceeded the reconstructed gate count (e.g.~uniform JOLTIK 74 vs 73 gates, uniform AES 164 vs 152; results/abl\_verify\_best.json, results/abl\_verify\_best2.json). We used seeds 9101--9132 for the 16×16 matrices and 9101--9116 for AES. Seeds 9101--9108 also appeared in an earlier AES experiment with a target of 96 and a budget of 60,000 sweeps (results/bench32\_off-1.csv). The full variant reached the present target on seven of those eight seeds and on all eight remaining seeds. Failed runs are included: expected time-to-target (ERT) is censored (total sweeps spent, failures charged the full budget, divided by hits). Paired comparisons against the full algorithm use the exact McNemar test on discordant seed pairs. These are pre-specified ablation comparisons against the full algorithm, reported without multiple-comparison correction and pooled over four matrices. The best circuit of every cell was independently verified (symbolic check, gate recount, depth 3; results/abl\_verify\_best.json, results/abl\_verify\_best2.json). Raw runs: results/abl\_results.csv (896 runs) and results/abl\_results2.csv (784 runs); summaries regenerated by code/abl\_analyze.py and code/abl\_analyze2.py. All variants otherwise use the default (cycle 64, β: 4.0 → 9.0, elite 32, perturb 1/4).

#block(breakable: false)[
Table 4: controlled ablations. Pooled 16×16 success is search-target hits (selection cost at target) out of 128 (4 matrices × 32 seeds); AES is hits out of 16. Discordant pairs are full-only/variant-only successes on paired seeds (pooled 16×16), with exact McNemar p-values against the full algorithm.

#figure(
  align(center)[#table(
    columns: (36%, 15%, 15%, 17%, 17%),
    align: (auto,right,right,right,right,),
    table.header([Variant], [Pooled 16×16], [AES-32], [Discordant], [McNemar p],),
    table.hline(),
    [full (default)], [102/128 (79.7%)], [15/16], [---], [---],
    [noelite (random restarts only)], [61/128 (47.7%)], [1/16], [45/4], [\<0.001],
    [greedy (β=1000, argmin)], [64/128 (50.0%)], [11/16], [44/6], [\<0.001],
    [constbeta (β=6.5, no slope)], [81/128 (63.3%)], [12/16], [27/6], [0.0003],
    [norestart (no cycle reset)], [96/128 (75.0%)], [14/16], [19/13], [0.38],
    [elitealways (reuse prob. 1)], [93/128 (72.7%)], [---], [14/5], [0.064],
    [memtie (memory tie-breaking)], [77/128 (60.2%)], [15/16], [33/8], [0.0001],
    [uniform sampling], [0/128], [0/16], [102/0], [\<0.001],
    [cfonly (cancellation-free only)], [0/128], [0/16], [102/0], [\<0.001],
    [noshare (sharing ignored in sampling)], [0/128], [0/16], [102/0], [\<0.001],
    [noelite + greedy], [66/128 (51.6%)], [---], [---], [---],
    [constbeta + noelite], [70/128 (54.7%)], [---], [---], [---],
  )]
  , kind: table
  )
]

== Representation and scoring
<representation-and-scoring>
Restricting the grammar to cancellation-free decompositions (cfonly) or ignoring sharing in the sampling decision (noshare: delta is the option size ignoring sharing, while the shared-form score is still tracked for the archive and stopping test) gave no search-target hits (0/128 each, and 0/16 on AES). The cfonly result does not appear to be a budget effect within the tested range: run at equal total candidate evaluations (up to 331M evaluations, far beyond the standard budget), it still succeeds 0/16 and plateaus at exactly 48/49 gates on Hadamard/JOLTIK (results/abl\_cfonly\_long.json). Unsuccessful searches alone do not prove that cancellation-free decompositions cannot reach the records; they show only that this search, grammar restriction and budget did not reach them. These variants change the allowed decompositions and scoring while retaining row choices; they do not test a genuinely different representation, which would change the move operator and objective landscape simultaneously. Grammar and objective define which records are reachable in these experiments; they do not explain hit-rate differences among search variants (47.7% to 79.7%).

== Sampling
<sampling>
Annealed sampling matters beyond mere stochasticity: greedy argmin choice reaches 50.0% and constant-temperature sampling 63.3%, against 79.7% for the cyclic schedule (McNemar p \< 0.001 and p = 0.0003). Uniform sampling over the same grammar never reaches the search target (0/128; mean best selection cost 76.61, not mean realized gate count), but it also disables the elite archive, so its zero hits do not isolate sampling alone. This is a pooled statement: on Hadamard-16 alone, greedy (7/32), noelite (6/32), constbeta (6/32) and memtie (8/32) are indistinguishable from full (7/32) at this sample size, and on easy LiuSim every non-degenerate variant hits 32/32 (censored ERT 279--1,566 sweeps). Pooled effects are driven by the medium-difficulty matrices. The depth-unbounded randomized heuristic of Section 6 remains a different comparison class (no depth constraint, unmatched budget).

== Elite archive and restart policy
<elite-archive-and-restart-policy>
Elite-archive reuse is the largest single search factor: removing it drops pooled success from 79.7% to 47.7% (discordant 45/4) and AES-32 from 15/16 to 1/16. Always reusing an elite gave fewer observed hits than reuse with probability 2/3 (72.7% vs 79.7%, p = 0.064); the data do not establish an advantage for occasional random restarts.

Memory tie-breaking is a different mechanism from the elite archive; enabling it hurts pooled success (60.2%, p = 0.0001), replicating the historical negative result, although it does not hurt on AES-32 in this sample (15/16, censored ERT 6,018 vs 7,095 sweeps) --- an interaction at n = 16, reported as observed. Combined ablations show partial substitution --- noelite+greedy (51.6%) and constbeta+noelite (54.7%) each beat noelite alone (47.7%) --- but neither combination approaches the full algorithm (79.7%) at 20,000 sweeps.

Restarts interact with matrix difficulty. Disabling cycle restarts entirely (norestart; β still cycles, elite archive maintained but unused) is statistically indistinguishable from full pooled (75.0% vs 79.7%, p = 0.38) but with opposite per-matrix signs: nominally better on Hadamard (14/32 vs 7/32; censored ERT 33,218 vs 81,835 sweeps) and decisively worse on JOLTIK (20/32 vs 32/32). The current restart policy is therefore a reasonable compromise across matrices, not a proven optimum for the hardest one.

Censored ERT (sweeps) pooled by matrix illustrates the same ordering: on JOLTIK, full 8,200 vs noelite 37,364 and greedy 30,166; on SmallScale AES, full 8,949 vs noelite 52,919 and greedy 48,725; on Hadamard, full 81,835 (7/32 hits), with the other variants that recorded at least one hit in the 64,190--97,290 range except norestart; censored ERT is undefined for the zero-hit variants. The ordering changes with the evaluation budget. Counting a run as successful only if its stored hit evaluation count is within budget (a run that exhausted its sweep limit cannot acquire new hits later), pooled successes at 50M evaluations are elitealways 56, norestart 51, full 50, constbeta 46, memtie 43, greedy 38, noelite 35, cfonly 0 (of 128); at 150M evaluations elitealways 83, norestart 82, full 81, constbeta 69, memtie 64, greedy 56, noelite 51, cfonly 0; and at 20,000 sweeps full 102, norestart 96, elitealways 93. The full variant led at 20,000 sweeps, while always reusing an elite yielded the most hits at the two smaller evaluation budgets and disabling restarts produced one more hit than the full variant at each.

Incremental scoring is purely computational. Replacing reference-count delta scoring with full rescoring of every candidate (identical search logic and random-number consumption) gives matching final-selection hash prefixes and evaluation counts on the three paired Hadamard seeds archived in results/abl\_timing\_seq.json (the archive does not contain complete paired improvement logs, so byte identity of logs is not claimed), while sequential timing on Hadamard gives about 53.0M candidate evaluations per CPU-second for incremental scoring against 4.0M for full rescoring, a factor of about 13 in CPU per evaluation (results/abl\_timing\_seq.json). Under equal evaluation budgets the two are identical by construction; under equal CPU budgets the incremental version simply evaluates about 13 times as many candidates. Parallel-batch wall times in the ablation CSVs are contention-inflated and are not used for speed claims.

Table 5 summarizes the historical configurations we could reconstruct from solver sources and experiment records; the original command lines were not archived, and v2memory, v2restart and the area labels in results/bench\_area.csv and results/bench\_area2.csv are not defined there, so those labels remain provisional. All use elite size 32, elite-reuse probability 2/3, perturbation re-randomizing each row with probability 1/4 to a cancellation-free pick, and bonus = 0 unless stated. Where endpoints are documented in experiment records they are given as such; the 'base' endpoints are inferred from a solver comment and are marked accordingly.

#block(breakable: false)[
Table 5: historical configuration reference. beta40 is the current default; its label is historical and does not mean β → 40.

#figure(
  align(center)[#table(
    columns: (18%, 57%, 25%),
    align: (auto,auto,auto,),
    table.header([Label], [Definition], [Source],),
    table.hline(),
    [v3m1], [mode 1: cycle 32, β: 2.5 → 7.34, cancellation-free options except phase mod 5 = 0 or last 4 phases], [solver source],
    [v3m2], [mode 2: cycle 64, β: 3.2 → 8.12, full options always], [solver source],
    [base], [pre-tuning defaults: cycle 64, β: 3.2 → 8.2, full options, memtie off], [solver comment (endpoints inferred)],
    [beta40], [cycle 64, β: 4.0 → 9.0 (now default)], [paper / experiment records],
    [beta25], [β: 2.5 → 7.5], [experiment records],
    [beta45], [β: 4.5 → 9.5], [experiment records],
    [cycle128], [base with cycle = 128], [config syntax],
    [perturb8], [base with perturb\_den = 8], [config syntax],
    [memtie], [base with memory tie-breaking on], [config syntax],
    [b40c128], [beta40 with cycle = 128], [config syntax],
    [b40p8, b40c128p8], [beta40 with perturb\_den = 8 (and cycle = 128)], [config syntax],
  )]
  , kind: table
  )
]

= Verification
<verification>
Every claimed circuit is included in `circuits/` as a selection file and can be checked independently of the search code: `code/verify.py` reconstructs the circuit, checks it symbolically against the matrix, and reports realized gates, merges (forest matching), GE, and depth. The automated verification suite (`python3 code/verify_all.py`) performs 37 publication assertions --- all 24 benchmark gate-count circuits (500 randomized reconstructions each), all eleven Table 1 merged-area results asserted against the area witnesses over both witness sets, and the two headline 32×32 merged-area claims (KLSW 218.72 GE, LiWang-involutory-32 243.06 GE; 2,000 randomized reconstructions for the 13 area assertions) --- and then traverses the full supplied corpus: every one of the 101 selection files under circuits/ (including the 64 unseen-matrix witnesses and the supplementary AES-32 and LiuSim-SFX-32 area selections) is reconstructed once and checked symbolically at depth at most 3, and every one of the 24 explicit gate-level exports is checked deterministically (also available directly via `code/verify.py MATRIX CIRCUIT.circ.txt --gate-level`). Table 1 area values are the best over both the area witness and the gate-count circuit for each matrix. Explicit gate-level circuits (no reconstruction needed) are in circuits/gate\_level/. The verifier reports the minimum-gate and minimum-area reconstructions separately (min\_gates vs ge), since the two optima need not coincide. Search reproduction commands and expected outcomes are in `REPRODUCE.md`. Code, circuits, matrices and this manuscript are archived at #link("https://github.com/UStajic/stajic-xor-circuits");.

= Conclusion
<conclusion>
A single annealed Gibbs search over a row-decomposition grammar produces competitive depth-3 XOR circuits across the evaluated benchmarks. It improves one listed 16×16 gate-count record and three decomposable 32×32 benchmark results, matches six of seven gate-count records on non-block-decomposable 32×32 matrices (the exception is the seeded LiuSim-SFX 106), and matches two published 16×16 merged-area results and one 32×32 merged-area result; it trails the remaining published merged-area values (nine of eleven 16×16 entries, six of seven non-block-decomposable 32×32 matrices). A controlled same-machine comparison under equal CPU caps is reported in Appendix A, with the competitor-preset and budget-truncation caveats stated there. Controlled ablations (Section 7) evaluate the contribution of the integration of formulation, elite-archive annealed Gibbs search, and incremental scoring, with matrix-dependent exceptions stated there. Open problems: AES 96 (existence unknown) and exact-area-aware search at 32×32.

#heading(numbering: none, level: 1)[References]
<references>
- \[GG84\] S. Geman, D. Geman. Stochastic relaxation, Gibbs distributions, and the Bayesian restoration of images. IEEE Trans. Pattern Anal. Mach. Intell. 6(6):721--741, 1984. #link("https://doi.org/10.1109/TPAMI.1984.4767596")[doi:10.1109/TPAMI.1984.4767596];. (Gibbs sampling / heat-bath updates.)
- \[KGV83\] S. Kirkpatrick, C. D. Gelatt Jr., M. P. Vecchi. Optimization by simulated annealing. Science 220(4598):671--680, 1983. #link("https://doi.org/10.1126/science.220.4598.671")[doi:10.1126/science.220.4598.671];.
- \[LMS03\] H. R. Lourenço, O. C. Martin, T. Stützle. Iterated local search. In Handbook of Metaheuristics, Int. Ser. Oper. Res. Manage. Sci. 57, Kluwer, 2003, pp.~320--353. #link("https://doi.org/10.1007/0-306-48056-5_11")[doi:10.1007/0-306-48056-5\_11];.
- \[BFP19\] J. Boyar, M. G. Find, R. Peralta. Small low-depth circuits for cryptographic applications. Cryptogr. Commun. 11(1):109--127, 2019. #link("https://doi.org/10.1007/s12095-018-0296-3")[doi:10.1007/s12095-018-0296-3];. (Depth-constrained linear optimization, DCLO.)
- \[BP10\] J. Boyar, R. Peralta. A new combinational logic minimization technique with applications to cryptology. SEA 2010, LNCS 6049:178--189. #link("https://doi.org/10.1007/978-3-642-13193-6_16")[doi:10.1007/978-3-642-13193-6\_16];. (Boyar--Peralta heuristic lineage.)
- \[BP12\] J. Boyar, R. Peralta. A small depth-16 circuit for the AES S-box. IFIP SEC 2012, IFIP AICT 376:287--298. #link("https://doi.org/10.1007/978-3-642-30436-1_24")[doi:10.1007/978-3-642-30436-1\_24];.
- \[SFX23\] H. Shi, X. Feng, S. Xu. A framework with improved heuristics to optimize low-latency implementations of linear layers. IACR Trans. Symmetric Cryptol. 2023(4):489--510. #link("https://doi.org/10.46586/tosc.v2023.i4.489-510")[doi:10.46586/tosc.v2023.i4.489-510];.
- \[HILL26\] Y. Li, Y. Wei, L. Li, J. Guo. HILL: efficient low-latency implementations of linear layers via heuristic search. IACR Trans. Symmetric Cryptol. 2026(1):506--526. #link("https://doi.org/10.46586/tosc.v2026.i1.506-526")[doi:10.46586/tosc.v2026.i1.506-526];.
- \[TRM26\] M. Taha, A. Reyhani-Masoleh. Ties, splits and neighborhoods: new area records for low-latency linear layers. Cryptology ePrint Archive Paper #link("https://eprint.iacr.org/2026/2980")[2026/2980] (2026). Code: #link("https://github.com/Carleton-SCI/low-latency-linear-layers") (commit 2237261 used here, dated separately from the paper).
- \[Zhao26\] P. Zhao, Q. Liu, J. Chen, Q. Yu, C. Jia, M. Wang. Beyond stepwise transformation: MILP model for low-area implementations of linear layers. Cryptology ePrint Archive #link("https://eprint.iacr.org/2026/3077")[2026/3077];, 2026-11-27.
- \[Vol26\] E. Volokitin. Breaking low-depth linear layer and ISO/IEC S-box circuit records via layer-wise shared-pair trees, DAG-adjacent value-set search, and 2,040-automorphism tower-field transfer. Cryptology ePrint Archive #link("https://eprint.iacr.org/2026/3315")[2026/3315];, 2026-12-11.
- \[KBSK26\] N. Kim, S. Baek, W. Song, J. Kim. Synthesizing low-depth circuits of linear layers. Cryptology ePrint Archive #link("https://eprint.iacr.org/2026/3296")[2026/3296];, 2026-12-10.
- \[Kwon26\] D. Kwon. Enumeration and classification of primitive shortening patterns in s-XOR circuits. Cryptology ePrint Archive #link("https://eprint.iacr.org/2026/3568")[2026/3568];, 2026-12.
- \[SKOP15\] S. M. Sim, K. Khoo, F. Oggier, T. Peyrin. Lightweight MDS involution matrices. FSE 2015, LNCS 9054:471--493. #link("https://doi.org/10.1007/978-3-662-48116-5_23")[doi:10.1007/978-3-662-48116-5\_23];. (Hadamard and involutory matrices; JOLTIK diffusion layer.)
- \[BKL16\] C. Beierle, T. Kranz, G. Leander. Lightweight multiplication in GF(2^n) with applications to MDS matrices. CRYPTO 2016, LNCS 9814:625--653. #link("https://doi.org/10.1007/978-3-662-53018-4_23")[doi:10.1007/978-3-662-53018-4\_23];. (BeiKraLea circulant.)
- \[LS16\] M. Liu, S. M. Sim. Lightweight MDS generalized circulant matrices. FSE 2016, LNCS 9783:101--120. #link("https://doi.org/10.1007/978-3-662-52993-5_6")[doi:10.1007/978-3-662-52993-5\_6];. (LiuSim circulant.)
- \[LW16\] Y. Li, M. Wang. On the construction of lightweight circulant involutory MDS matrices. FSE 2016, LNCS 9783:121--139. #link("https://doi.org/10.1007/978-3-662-52993-5_7")[doi:10.1007/978-3-662-52993-5\_7];. (LiWang circulant and involutory.)
- \[SS16\] S. Sarkar, H. Syed. Lightweight diffusion layer: importance of Toeplitz matrices. IACR Trans. Symmetric Cryptol. 2016(1):95--113. #link("https://doi.org/10.13154/tosc.v2016.i1.95-113")[doi:10.13154/tosc.v2016.i1.95-113];. (SarSye Toeplitz and involutory.)
- \[JPST17\] J. Jean, T. Peyrin, S. M. Sim, J. Tourteaux. Optimizing implementations of lightweight building blocks. IACR Trans. Symmetric Cryptol. 2017(4):130--168. #link("https://doi.org/10.13154/tosc.v2017.i4.130-168")[doi:10.13154/tosc.v2017.i4.130-168];. (JeaPeySim matrices, incl.~subfield construction.)
- \[KLSW17\] T. Kranz, G. Leander, K. Stoffelen, F. Wiemer. Shorter linear straight-line programs for MDS matrices. IACR Trans. Symmetric Cryptol. 2017(4):188--211. #link("https://doi.org/10.13154/tosc.v2017.i4.188-211")[doi:10.13154/tosc.v2017.i4.188-211];. (KLSW matrix; AES MixColumns 97-gate lineage.)
- \[JNP15\] J. Jean, I. Nikolić, T. Peyrin. Joltik v1.3. CAESAR submission, 2015. #link("https://competitions.cr.yp.to/round2/joltikv13.pdf") (Joltik cipher specification; benchmark matrix identical to the \[SKOP15\] involutory entry.)
- \[LSL19\] S. Li, S. Sun, C. Li, Z. Wei, L. Hu. Constructing low-latency involutory MDS matrices with lightweight circuits. IACR Trans. Symmetric Cryptol. 2019(1):84--117. #link("https://doi.org/10.13154/tosc.v2019.i1.84-117")[doi:10.13154/tosc.v2019.i1.84-117];. (168\_130 construction, HW168 \#130 in \[TRM26\] Table 3.)
- \[CMR05\] C. Cid, S. Murphy, M. J. B. Robshaw. Small scale variants of the AES. FSE 2005, LNCS 3557:145--162. #link("https://doi.org/10.1007/11502760_10")[doi:10.1007/11502760\_10];. (SmallScale AES origin; the 45-gate result is cited to \[TRM26\].)
- \[DR02\] J. Daemen, V. Rijmen. The Design of Rijndael: AES --- The Advanced Encryption Standard. Springer, 2002. #link("https://doi.org/10.1007/978-3-662-04722-4")[doi:10.1007/978-3-662-04722-4];. (AES construction; implementation counts are cited to \[TRM26\] and \[NIST26\].)
- \[NIST26\] National Institute of Standards and Technology. Circuit Complexity: List of Circuits. #link("https://csrc.nist.gov/projects/circuit-complexity/list-of-circuits") (AES MixColumns: 97 XORs at depth 3, 89 at depth 4, 88 at depth 5.)
- \[Xu26\] R. Xu, D. He, C. Peng, J. Huang, M. Luo. New bitsliced speed records for AES and Rijndael-256 on ARM Cortex-M4. Cryptology ePrint Archive, Paper #link("https://eprint.iacr.org/2026/3429")[2026/3429] (2026). (88-XOR bitsliced MixColumns circuit, Table 11; no depth-3 claim.)

#heading(numbering: none, level: 1)[Appendix A: controlled same-machine comparison (Kaggle)]
<appendix-a-controlled-same-machine-comparison-kaggle>
The primary computational comparison is two experiments run by the author on Kaggle on 2026-12-24 (Intel Xeon 2.20 GHz, one pinned logical core, GCC 13.3.0, depth 3), on separate hardware; it is not independent replication. Compact summaries, exact configurations, upload digests and caveats are archived in results/kaggle\_comparison.json, results/kaggle\_exp1\_summary.csv, results/kaggle\_exp2\_summary.csv and results/kaggle\_comparison\_README.md. All 7,217 archived circuit witnesses from the two experiments were checked by the author for symbolic GF(2) correctness and depth at most 3, with zero failures (Experiment 1 Stajic 448; Experiment 2 Stajic 4,914; Experiment 2 competitor 1,855). The raw witness archives are not redistributed in this package, but the executed notebooks with their outputs are public on Kaggle: Experiment 1 at #link("https://www.kaggle.com/code/ugljesastajic/notebooka8e10c3487") and Experiment 2 (final long run, 8 h 46 min, published 2026-12-24) at #link("https://www.kaggle.com/code/ugljesastajic/notebook0c8bae5b84");. The archived witnesses are therefore inspectable via the public Kaggle notebook outputs; SHA-256 digests in results/kaggle\_comparison.json identify the audited executed notebooks and result archives.

#strong[Experiment 2 (primary; 694/694 planned records).] Thirteen matrices --- seven published matrices and six deterministic holdouts with row weights 5--8 --- were run under a 60 CPU-second cap with 10 paired seeds (101--110) per arm: Stajic (default configuration, 20,000 sweeps, preparation and circuit export charged) and the Taha--Reyhani-Masoleh quick and standard presets \[TRM26\] run from the matrix only. Arm counts over the whole experiment (including the 10 CPU-second extra-seed and 600 CPU-second sensitivity arms below) were Stajic 422, quick 136 and standard 136. Best verified gate counts within the 60 CPU-second cap were:

#figure(
  align(center)[#table(
    columns: 4,
    align: (auto,right,right,right,),
    table.header([Matrix], [Stajic], [Quick], [Standard],),
    table.hline(),
    [SmallScale AES], [45], [47], [47],
    [JOLTIK], [46], [48], [48],
    [SKOP15 Hadamard], [46], [48], [48],
    [LiWang circulant 16], [43], [43], [44],
    [AES MixColumns], [97], [---], [---],
    [BeiKraLea circulant 32], [104], [---], [---],
    [LiWang-32], [99], [101], [---],
    [Holdout 16 \#1], [51], [53], [54],
    [Holdout 16 \#2], [49], [51], [50],
    [Holdout 16 \#3], [51], [53], [53],
    [Holdout 32 \#1], [115], [---], [---],
    [Holdout 32 \#2], [123], [---], [---],
    [Holdout 32 \#3], [115], [---], [---],
  )]
  , kind: table
  )

A dash means no verified circuit witness was produced within the cap; it does not mean the competitor cannot solve that matrix given more time. Stajic's best gate count was lower than the available competitor results on seven matrices, tied on LiWang circulant 16, and Stajic was the only solver to produce a verified witness within the cap on five (AES MixColumns, BeiKraLea circulant 32 and the three 32-bit holdouts).

Target hits at 60 CPU-seconds (10 seeds per arm; ERT in CPU-seconds, defined below) were:

#figure(
  align(center)[#table(
    columns: (36%, 15%, 15%, 17%, 17%),
    align: (auto,right,right,right,right,),
    table.header([Matrix / target], [Stajic hits], [Stajic ERT], [Quick hits], [Standard hits],),
    table.hline(),
    [SmallScale AES 46], [10/10], [1.34], [0/10], [0/10],
    [SmallScale AES 45], [9/10], [3.40], [0/10], [0/10],
    [JOLTIK 47], [10/10], [2.34], [0/10], [0/10],
    [JOLTIK 46], [9/10], [4.13], [0/10], [0/10],
    [Hadamard 47], [10/10], [1.70], [0/10], [0/10],
    [Hadamard 46], [2/10], [37.35], [0/10], [0/10],
    [LiWang circulant 43], [10/10], [1.11], [1/10], [0/10],
    [AES MixColumns 97], [10/10], [5.50], [0/10], [0/10],
    [BeiKraLea 104], [10/10], [3.54], [0/10], [0/10],
    [LiWang-32 98], [0/10], [---], [0/10], [0/10],
  )]
  , kind: table
  )

The negatives are part of the result: the LiWang-32 target of 98 was reached by no arm (Stajic best 99), and Hadamard-46 reliability at this cap was low (2/10). With 22 additional Stajic seeds under a 10 CPU-second cap, target hits were SmallScale AES 22/22 at 46 and 21/22 at 45, JOLTIK 22/22 at 47 and 18/22 at 46, Hadamard 22/22 at 47 and 10/22 at 46, LiWang circulant 22/22 at 43, AES MixColumns 14/22 at 97, BeiKraLea 22/22 at 104 and LiWang-32 0/22 at 98. In a 600 CPU-second sensitivity arm (two paired seeds, three matrices), best gate counts were SmallScale AES 45 (Stajic) vs 46 (quick) vs 47 (standard), Hadamard 47 vs 48 vs 48, and AES MixColumns 97 vs 99 vs no witness; Stajic reached AES 97 on both seeds (ERT 3.11 CPU-seconds) and neither competitor preset reached it within the cap. With n = 2 this arm is a sensitivity check, not a reliable speedup estimate. Likewise, the single competitor target success at 60 CPU-seconds (LiWang circulant quick, 1/10) is too fragile to support a headline ERT ratio, and no such ratio is claimed.

#strong[Experiment 1 (708 records).] Four 16×16 matrices, seeds 1--32, 20,000 sweeps: Stajic default (cycle 64, β: 4.0 → 9.0) and tuned (cycle 128, β: 5.0 → 11.0) configurations against competitor forward beam search at widths 500 and 2000 (stage 1 of the shipped tool only; the beam runs are scored against two targets where applicable). Successes and ERT (CPU-seconds, preparation included) were:

#figure(
  align(center)[#table(
    columns: (11.11%, 14.81%, 14.81%, 14.81%, 14.81%, 14.81%, 14.81%),
    align: (auto,right,right,right,right,right,right,),
    table.header([Matrix / target], [Default], [Default ERT], [Tuned], [Tuned ERT], [Beam W500], [Beam W2000],),
    table.hline(),
    [SmallScale AES 46], [32/32], [0.565], [31/32], [1.121], [0/32], [0/32],
    [SmallScale AES 45], [25/32], [3.562], [22/32], [5.682], [0/32], [0/32],
    [JOLTIK 47], [32/32], [1.138], [29/32], [2.789], [0/32], [0/32],
    [JOLTIK 46], [30/32], [2.576], [23/32], [5.795], [0/32], [0/32],
    [Hadamard 47], [30/32], [1.685], [30/32], [2.375], [0/32], [0/32],
    [Hadamard 46], [8/32], [27.537], [9/32], [23.948], [0/32], [0/32],
    [LiWang circulant 43], [32/32], [0.518], [32/32], [0.642], [0/32], [0/32],
  )]
  , kind: table
  )

The default configuration had lower ERT than the tuned configuration on six of the seven targets (exception: Hadamard-46). One shipped quick-preset pipeline run per matrix (n = 1, reported for completeness, not as a statistical comparison) produced SmallScale AES 47 gates in 686.27 CPU-seconds, JOLTIK 47 in 565.15, Hadamard 47 in 484.73 and LiWang circulant 43 in 236.12.

#strong[ERT definition and fairness caveats.] We calculated expected time to target (ERT) by dividing total charged CPU time by the number of hits, with failures included. In Experiment 1 we charged each run its measured CPU time, adding matrix preparation for Stajic; verification and circuit export followed the timed Stajic run. In Experiment 2 a successful attempt was charged through the first qualifying result within budget: for Stajic this included preparation, discovery and export of that snapshot (earlier exports were excluded), and for the competitor we used the time of the first qualifying circuit. For either solver, an unsuccessful attempt was charged its recorded CPU time up to the budget. The 11.45 s median below uses the logged CPU field. Equal cap is not equal consumed CPU: Stajic's fixed-sweep search usually finishes before the cap (median CPU at the 60 CPU-second cap was 11.45 s), so its failure cost in ERT is usually well below the cap, while competitor failures are charged up to the full cap. This asymmetry is a consequence of the restart-ERT accounting and of Stajic's fixed budget; it must be kept in mind when reading ERT values. Competitor quick/standard pipelines were budget-truncated under the caps --- recorded stage jobs were stage 1: 1,058, stage 2: 86, stage 3: 8 and stage 4: 7, and only 2/136 quick and 0/136 standard pipelines completed within cap --- and the full paper preset was not tested. Claims therefore concern the tested quick/standard presets under CPU caps --- presets the competitor authors themselves distinguish from their full research (paper) configuration --- not the competitor method at its full published budget (roughly 94 thread-hours in total across the four main stages for eleven 16×16 matrices at the paper preset). Sample sizes are n = 10 paired seeds at 60 CPU-seconds (a 0/10 hit rate has Wilson 95% upper bound about 0.28) and n = 2 at 600 CPU-seconds. Earlier development-machine head-to-head runs (competitor reaching the previously published record on 7 of 11 entries at quick and standard presets, 6 of 11 against the updated records; protocol and artifacts in competitor/) are retained as protocol history; their exploratory timing ratios are superseded by the controlled comparison above and are no longer reported.

#heading(numbering: none, level: 1)[Appendix B: area witnesses]
<appendix-b-area-witnesses>
Every area number asserted by the verification suite has a circuit file: the selected witness (gate-count circuit or circuits/area/\*.sel, per results/area16\_summary.json) (16×16 best-area selections, incl.~the tied circulants and JeaPeySim-involutory) plus the three 32×32 area witnesses behind Table 2's best-verified-area column where it differs from the gate-count circuit: circuits/area/AES32.sel (99 gates, 262.42 GE), circuits/area/LiuSimSFX32.sel (108 gates, 276.12 GE), and circuits/FSE\_LiWang16\_32\_Involutory\_area.sel (89 gates, 243.06 GE, tying the record); the other Table 2 best areas are the gate-count circuits themselves. Machine-readable best-area fields are in results/table32.json. JeaPeySim-involutory's area witness verifies at 122.38 GE, above the 121.05 GE record; it does not tie. The KLSW area result of 218.72 GE is independently verifiable using circuits/KLSW\_80.sel.

#heading(numbering: none, level: 1)[Appendix C: reproduction and comparison on separate hardware (Kaggle, 2026-12-22 and 2026-12-24)]
<appendix-c-reproduction-and-comparison-on-separate-hardware-kaggle-2026-12-22-and-2026-12-24>
The author reproduced the package on Kaggle's hosted CPU (separate from the development machine; not confirmation by an unrelated researcher): sha256sum -c clean; verify\_all.py reported ALL CIRCUITS VERIFIED (24/24 in the archive revision reproduced there; the current package performs 37 publication assertions including area assertions, plus full-corpus traversal); the search found SKOP15 Hadamard at 46 gates in 1.61 s (seed 8301, identical evaluation count 54,631,440 to the development machine, confirming per-seed determinism across hardware), AES MixColumns at 97 gates in 1.74 s (seed 8001), and LiuSim circulant at 107 gates in 132.35 s with the hard-matrix schedule (seed 9801), as shown in the public notebook run; these are selected-seed search times excluding preparation and checking; make\_tables.py regenerated all tables matching this paper. Kaggle CPUs are shared/virtualized, so these selected-seed timings support the seconds-scale claim only. The controlled comparison experiments of Appendix A were also Kaggle runs by the author (2026-12-24): Experiment 1 (708 records, 00:29:01--02:14:09 UTC) and Experiment 2 (694/694 planned records, 09:31:03--18:17:16 UTC), with compact summaries, configurations and SHA-256 digests of the executed notebooks and result archives in results/kaggle\_comparison.json and results/kaggle\_comparison\_README.md. All 7,217 archived witnesses from those experiments passed the author's symbolic verification at depth at most 3 (raw archives external to this package but inspectable via the public Kaggle notebook outputs; digests in results/kaggle\_comparison.json). The executed comparison notebooks are public: Experiment 1 at #link("https://www.kaggle.com/code/ugljesastajic/notebooka8e10c3487") and Experiment 2 (final long run) at #link("https://www.kaggle.com/code/ugljesastajic/notebook0c8bae5b84");. The saved reproduction notebook with full outputs is public at #link("https://www.kaggle.com/code/ugljesastajic/notebookc7d116c829");.

#heading(numbering: none, level: 1)[Appendix D: literature check]
<appendix-d-literature-check>
Records compared against \[TRM26\] (Cryptology ePrint Archive, Paper 2026/2980) summary.json at commit 2237261 and cross-checked against \[SFX23\] and \[HILL26\]. A search of recent ePrint listings (terms: linear layers, XOR circuits, low-latency), first run 2026-12-22 and updated 2026-12-28, found four later linear-layer papers, none of which changes the depth-3 out-of-place records compared here. \[Zhao26\] (2026/3077, 2026-11-27) is a low-area MILP transformation using two-, three- and four-input XOR gates in the STM 130 nm library (AES MixColumns 236.99 GE there); it is not a depth-3 XOR2/XOR3 result in the UMC 180 nm accounting used in this paper, so its areas are not directly comparable to Tables 1--3. \[KBSK26\] (2026/3296, 2026-12-10) synthesizes in-place XOR circuits (sequential updates x\_i \<- x\_i xor x\_j, equivalently ancilla-free CNOT circuits; AES MixColumns 98 XORs at depth 9); in-place depth and gate counts are a different comparison class from the out-of-place depth-3 circuits here, and out-of-place implementations are outside its comparisons. \[Vol26\] (2026/3315, 2026-12-11) reports low-depth records on larger NIST linear benchmarks, at depths extending beyond the depth-3 cases reviewed here; it reports no competing depth-3 result for the target cases in Tables 1--3, and no Hadamard-16, JOLTIK or AES MixColumns depth-3 result appears in it. \[Kwon26\] (2026/3568, December 2026) studies shortening patterns in sequential (s-XOR) circuits without a depth constraint and reports lower s-XOR counts for 12 matrices, including AES MixColumns at 89 gates; these are not minimum-depth results and do not affect the depth-3 records above. Subject to those distinctions, no later publication improving Hadamard-16 (47), the doubled 32×32 listings (94/94/219.40 GE), or the other cited records was found as of 2026-12-28, for the cited benchmark, depth, gate model and search date. NIST's circuit list \[NIST26\] tabulates AES MixColumns at 97 XORs at depth 3, 89 at depth 4 and 88 at depth 5. The 88-XOR bitsliced MixColumns circuit of \[Xu26\] (Table 11) does not establish an 88-XOR circuit at depth 3.

Two LiuSim circulant variants are included because the upstream collections differ: matrices/FSE\_LiuSim16\_32\_Circulant.mat.txt is the matrix computed by the HILL repository circuits (GF(2) rank 31), while matrices/FSE\_LiuSim16\_32\_Circulant\_SFX.mat.txt is the matrix computed by the SFX23 circuit (rank 32); they differ in two entries in one row. Both files are byte-identical to the corresponding files in the \[TRM26\] repository bench/ directory at commit 2237261 (apart from the two-line header added here), whose bench README documents the same provenance. Results for the two variants are reported separately throughout (107 gates reached on both; the listed SFX-variant record is 106).
