// Stajic solver (generic n <= 32): annealed Gibbs (Boltzmann/softmax coordinate
// sampling) search over depth-3 XOR circuit decompositions, with elite-archive restarts.
//
//   score = 300*cost - BONUS*singles + PEN*max(0, cost-CAP)   [hundredths of GE]
//   cost    = n + |union of intermediate forms|  (XOR2 gates at depth <= 3)
//   singles = forms used by exactly one row (mergeable candidates; BONUS=133
//             makes score an optimistic merged-area estimate, BONUS=0 is pure
//             gate count). NOTE: singles >= true merge matching size; exact
//             area must be recomputed with forest matching (verify.py).
//
// Forms (32-bit masks) are compressed to dense ids at load; cnt[] is indexed
// by id, so the inner loop is identical for n=16 and n=32.
//
// Usage: solver OPTIONS SEED SWEEPS GOAL OUTFILE [key=value ...]
//   GOAL: early stop when cost <= GOAL; 0 = full budget.
//   Keys: bonus cap pen beta0 beta1 cycle goal_score full perturb_den memtie
//         subset (0 = evaluate all options per row visit; K>0 = evaluate a
//                 random subset of K options plus the current pick)
// Output selection: "cost sweep" then n lines "target k form_mask...".
// Log on improvement: sweep evals cost singles score seconds
// Final: end evals best_cost best_score seconds
#include <bits/stdc++.h>
using namespace std;
struct Option { int n = 0; uint32_t m[6]{}; };  // dense form ids, 0 = padding

int main(int argc, char** argv) {
  if (argc < 6) { cerr << "usage: solver OPTIONS SEED SWEEPS GOAL OUTFILE [key=value ...]\n"; return 2; }
  ifstream in(argv[1]);
  unsigned seed = stoul(argv[2]);
  int limit = stoi(argv[3]), goal = stoi(argv[4]);
  const char* outfile = argv[5];
  int BONUS = 0, CAP = 1000000, PEN = 0, CYCLE = 64, GOAL_SCORE = 0, FULL = 1,
      PERTURB_DEN = 4, MEMTIE = 0, SUBSET = 0, W3BONUS = 0, ELITE = 1, CFONLY = 0, RESCORE = 0, NOSHARE = 0, RESTARTMODE = 0;
  double BETA0 = 4.0, BETA1 = 9.0;
  for (int i = 6; i < argc; i++) {
    string a = argv[i]; auto eq = a.find('=');
    if (eq == string::npos) { cerr << "bad arg " << a << "\n"; return 2; }
    string k = a.substr(0, eq), v = a.substr(eq + 1);
    if (k == "bonus") BONUS = stoi(v);
    else if (k == "cap") CAP = stoi(v);
    else if (k == "pen") PEN = stoi(v);
    else if (k == "cycle") CYCLE = stoi(v);
    else if (k == "goal_score") GOAL_SCORE = stoi(v);
    else if (k == "full") FULL = stoi(v);
    else if (k == "beta0") BETA0 = stod(v);
    else if (k == "beta1") BETA1 = stod(v);
    else if (k == "perturb_den") PERTURB_DEN = stoi(v);
    else if (k == "memtie") MEMTIE = stoi(v);
    else if (k == "subset") SUBSET = stoi(v);
    else if (k == "w3bonus") W3BONUS = stoi(v);
    else if (k == "elite") ELITE = stoi(v);
    else if (k == "cfonly") CFONLY = stoi(v);
    else if (k == "rescore") RESCORE = stoi(v);
    else if (k == "noshare") NOSHARE = stoi(v);
    else if (k == "restartmode") RESTARTMODE = stoi(v);
    else { cerr << "unknown key " << k << "\n"; return 2; }
  }
  mt19937 rng(seed);
  auto start = chrono::steady_clock::now();
  auto sec = [&]() { return chrono::duration<double>(chrono::steady_clock::now() - start).count(); };
  int N; in >> N; assert(N >= 4 && N <= 32);
  vector<uint32_t> y(N);
  vector<vector<Option>> ops(N);
  vector<uint32_t> id2mask; id2mask.push_back(0);  // id 0 = padding
  unordered_map<uint32_t, uint32_t> mask2id;
  auto get_id = [&](uint32_t mask) -> uint32_t {
    auto it = mask2id.find(mask);
    if (it != mask2id.end()) return it->second;
    uint32_t id = id2mask.size();
    mask2id[mask] = id; id2mask.push_back(mask);
    return id;
  };
  int maxrow = 0;
  for (int i = 0; i < N; i++) {
    int k; uint32_t yy; in >> yy >> k; y[i] = yy; ops[i].resize(k);
    maxrow = max(maxrow, k);
    for (auto& o : ops[i]) {
      in >> o.n; assert(o.n <= 6);
      for (int j = 0; j < o.n; j++) { uint32_t m; in >> m; o.m[j] = get_id(m); }
    }
  }
  assert(in);
  int nforms = id2mask.size();
  vector<int> cnt(nforms, 0), memory(nforms, 0);
  cnt[0] = 100;  // padding never counts
  // Cancellation-free options first (option size == row weight - 2).
  vector<int> cf(N);
  for (int i = 0; i < N; i++)
    cf[i] = stable_partition(ops[i].begin(), ops[i].end(),
            [&](const Option& o) { return o.n == __builtin_popcount(y[i]) - 2; }) - ops[i].begin();
  vector<int> pick(N, 0), order(N);
  iota(order.begin(), order.end(), 0);
  int cost = N, singles = 0, w3count = 0, bestcost = 1000000, bestscore = INT_MAX;
  vector<char> is_w3(nforms, 0);
  for (int i = 1; i < nforms; i++) is_w3[i] = __builtin_popcount(id2mask[i]) == 3;
  vector<pair<int, vector<int>>> elite;
  auto change = [&](int i, int d) {
    auto& o = ops[i][pick[i]];
    for (int j = 0; j < o.n; j++) {
      auto m = o.m[j];
      if (d == 1) { if (cnt[m] == 0) { cost++; singles++; if (is_w3[m]) w3count++; } else if (cnt[m] == 1) singles--; cnt[m]++; }
      else { cnt[m]--; if (cnt[m] == 0) { cost--; singles--; if (is_w3[m]) w3count--; } else if (cnt[m] == 1) singles++; }
    }
  };
  for (int i : order) change(i, 1);
  auto score = [&]() { return 300 * cost - BONUS * singles - W3BONUS * w3count + PEN * max(0, cost - CAP); };
  // Validate configurable parameters and size score buckets from them.
  // delta = 300*dc - BONUS*ds - W3BONUS*dw3 + PEN*dpen, with |dc|,|ds|,|dw3| <= 6
  // and |dpen| <= 6, so |delta| <= 6*(300+|BONUS|+|W3BONUS|+|PEN|).
  if (CYCLE <= 0 || PERTURB_DEN <= 0 || BETA0 < 0 || BETA1 < 0 || BONUS < 0 ||
      W3BONUS < 0 || PEN < 0 || CAP < 0 || SUBSET < 0) {
    fprintf(stderr, "invalid parameter range\n"); return 2;
  }
  const int DMAX = 6 * (300 + BONUS + W3BONUS + PEN) + 1;
  const int OFF = DMAX, BSZ = 2 * DMAX + 1;
  vector<int> bucket((size_t)BSZ * maxrow), sizes(BSZ, 0), occ(BSZ);
  vector<int> subset_idx;
  long long evals = 0;
  vector<int> tmpcnt(nforms, 0), touched; touched.reserve(512);
  auto rescore_delta = [&](int i, const Option& cand, int& dc, int& ds) {
    // Full rescoring from scratch: fanout counts over all OTHER rows' picks,
    // recomputed for every candidate. No incremental cnt[] use.
    touched.clear();
    for (int r = 0; r < N; r++) { if (r == i) continue;
      auto& o = ops[r][pick[r]];
      for (int j = 0; j < o.n; j++) { int m = o.m[j]; if (!tmpcnt[m]) touched.push_back(m); tmpcnt[m]++; } }
    int union_others = (int)touched.size();
    int singles_others = 0; for (int m : touched) if (tmpcnt[m] == 1) singles_others++;
    for (int j = 0; j < cand.n; j++) { int m = cand.m[j]; if (!tmpcnt[m]) touched.push_back(m); tmpcnt[m]++; }
    int singles_with = 0; for (int m : touched) if (tmpcnt[m] == 1) singles_with++;
    dc = (int)touched.size() - union_others;
    ds = singles_with - singles_others;
    for (int m : touched) tmpcnt[m] = 0;
  };
  for (int s = 0; s < limit; s++) {
    int phase = s % CYCLE;
    if (!phase && (s == 0 || RESTARTMODE != 3)) {
      for (int i : order) change(i, -1);
      bool reuse = ELITE && !elite.empty() && (RESTARTMODE == 2 || rng() % 3 != 0);
      if (reuse) pick = elite[rng() % elite.size()].second;
      for (int i : order) { if (!reuse || rng() % PERTURB_DEN == 0) pick[i] = rng() % cf[i]; change(i, 1); }
    }
    shuffle(order.begin(), order.end(), rng);
    double beta = BETA0 + (BETA1 - BETA0) * phase / CYCLE;
    for (int i : order) {
      int curpick = pick[i];
      change(i, -1);
      int k = CFONLY ? cf[i] : ((FULL || phase % 5 == 0 || phase >= CYCLE - 4) ? (int)ops[i].size() : cf[i]);
      // option index list to evaluate
      const int* idxs = nullptr;
      int nk = k;
      vector<int> all_idx;
      if (SUBSET > 0 && k > SUBSET) {
        subset_idx.clear();
        subset_idx.push_back(curpick);
        for (int t = 0; t < SUBSET; t++) subset_idx.push_back(rng() % k);
        idxs = subset_idx.data(); nk = subset_idx.size();
      }
      evals += nk;
      int nocc = 0, dmin = INT_MAX;
      for (int t = 0; t < nk; t++) {
        int j = idxs ? idxs[t] : t;
        auto m = ops[i][j].m; int dc = 0, ds = 0, dw3 = 0;
        if (RESCORE) { rescore_delta(i, ops[i][j], dc, ds);
          for (int u = 0; u < ops[i][j].n; u++) if (is_w3[m[u]]) { /* dw3 unused at bonus/w3bonus=0 in this study */ }
        } else if (NOSHARE) { dc = ops[i][j].n; ds = 0; }
        else for (int u = 0; u < 6; u++) { int c = cnt[m[u]]; if (c == 0) { dc++; ds++; if (is_w3[m[u]]) dw3++; } else if (c == 1) ds--; }
        int d = 300 * dc - BONUS * ds - W3BONUS * dw3 + PEN * (max(0, cost + dc - CAP) - max(0, cost - CAP));
        int b = d + OFF;
        if (b < 0 || b >= BSZ) { fprintf(stderr, "score bucket out of range\n"); return 3; }
        if (!sizes[b]) occ[nocc++] = b;
        bucket[(size_t)b * maxrow + sizes[b]++] = j;
        if (d < dmin) dmin = d;
      }
      double sum = 0;
      for (int t = 0; t < nocc; t++) { int b = occ[t]; sum += sizes[b] * exp(-beta * (b - OFF - dmin) / 300.0); }
      double v = (rng() / 4294967296.0) * sum; int chosen = occ[0];
      for (int t = 0; t < nocc; t++) {
        int b = occ[t]; double w = sizes[b] * exp(-beta * (b - OFF - dmin) / 300.0);
        chosen = b; if (v < w) break; v -= w;
      }
      int* brow = &bucket[(size_t)chosen * maxrow];
      if (MEMTIE && !elite.empty() && rng() % 4 == 0) {
        int bestj = brow[0], bestmem = -1, nt = 0;
        for (int t = 0; t < sizes[chosen]; t++) {
          int j = brow[t]; auto m = ops[i][j].m;
          int mt = memory[m[0]] + memory[m[1]] + memory[m[2]] + memory[m[3]] + memory[m[4]] + memory[m[5]];
          if (mt > bestmem) { bestmem = mt; bestj = j; nt = 1; }
          else if (mt == bestmem && rng() % ++nt == 0) bestj = j;
        }
        pick[i] = bestj;
      } else pick[i] = brow[rng() % sizes[chosen]];
      for (int t = 0; t < nocc; t++) sizes[occ[t]] = 0;
      change(i, 1);
    }
    int sc = score();
    if (sc < bestscore) {
      bestscore = sc; bestcost = cost;
      ofstream out(outfile); out << cost << " " << s + 1 << "\n";
      for (int i = 0; i < N; i++) {
        auto& o = ops[i][pick[i]]; out << y[i] << " " << o.n;
        for (int j = 0; j < o.n; j++) out << " " << id2mask[o.m[j]];
        out << "\n";
      }
      cout << s + 1 << " " << evals << " " << cost << " " << singles << " " << sc << " " << sec() << endl;
      if ((goal > 0 && cost <= goal) || (GOAL_SCORE > 0 && sc <= GOAL_SCORE)) break;
    }
    if (ELITE && sc <= bestscore + 300 && phase % 3 == 0) {
      auto x = make_pair(sc, pick);
      if (find(elite.begin(), elite.end(), x) == elite.end()) {
        elite.push_back(x);
        stable_sort(elite.begin(), elite.end(), [](auto& a, auto& b) { return a.first < b.first; });
        if (elite.size() > 32) elite.pop_back();
        if (MEMTIE) {
          fill(memory.begin(), memory.end(), 0);
          for (auto& e : elite) for (int r = 0; r < N; r++) {
            auto& o = ops[r][e.second[r]];
            for (int j = 0; j < o.n; j++) memory[o.m[j]]++;
          }
        }
      }
    }
  }
  cout << "end " << evals << " " << bestcost << " " << bestscore << " " << sec() << endl;
}
