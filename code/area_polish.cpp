// Exact-area coordinate-descent polish of a selection (generic n <= 32).
// For each row, tries every option; scores the resulting form set by exact
// XOR3-merged UMC area (best over R reconstructions; merges = maximum
// matching on the forest of fan-out-1 non-output gates). Accepts strict
// improvements; repeats passes until none.
// Usage: area_polish OPTIONS SELECTION_IN SELECTION_OUT [R] [SEED] [MAXPASSES]
#include <bits/stdc++.h>
using namespace std;
struct Option { int n = 0; uint32_t m[6]{}; };
int N;
vector<uint32_t> Y;
vector<vector<Option>> ops;
mt19937 rng;
struct Scored { double ge; int gates; int merges; };

Scored score_sel(const vector<int>& pick, int R) {
  unordered_set<uint32_t> formset;
  for (int i = 0; i < N; i++) {
    auto& o = ops[i][pick[i]];
    for (int j = 0; j < o.n; j++) formset.insert(o.m[j]);
  }
  vector<uint32_t> pool;
  for (int i = 0; i < N; i++) pool.push_back(1u << i);
  for (auto f : formset) pool.push_back(f);
  Scored best{1e18, 0, 0};
  for (int r = 0; r < R; r++) {
    bool randomized = r > 0;
    vector<pair<int,int>> gates;
    unordered_map<uint32_t,int> idx;
    function<int(uint32_t)> emit = [&](uint32_t v) -> int {
      if (__builtin_popcount(v) == 1) return __builtin_ctz(v);
      auto it = idx.find(v);
      if (it != idx.end()) return it->second;
      bool isform = formset.count(v);
      int lim = isform ? 2 : 4;
      vector<pair<uint32_t,uint32_t>> cands;
      for (uint32_t a : pool) {
        uint32_t b = v ^ a;
        if (a >= b) continue;
        if (!(formset.count(b) || __builtin_popcount(b) == 1)) continue;
        if (max(__builtin_popcount(a), __builtin_popcount(b)) > lim) continue;
        cands.emplace_back(a, b);
      }
      assert(!cands.empty());
      auto [a, b] = randomized ? cands[rng() % cands.size()] : cands[0];
      int u = emit(a), w = emit(b);
      int id = (int)gates.size() + N;
      idx[v] = id;
      gates.emplace_back(u, w);
      return id;
    };
    vector<int> outputs;
    for (int i = 0; i < N; i++) outputs.push_back(emit(Y[i]));
    int G = gates.size();
    vector<int> fan(N + G, 0), cons(N + G, -1);
    for (int gi = 0; gi < G; gi++)
      for (int v : {gates[gi].first, gates[gi].second}) { fan[v]++; cons[v] = gi; }
    vector<char> is_out(N + G, 0);
    for (int o : outputs) is_out[o] = 1;
    vector<vector<int>> children(G);
    vector<char> has_parent(G, 0);
    for (int k = 0; k < G; k++) {
      int node = N + k;
      if (!is_out[node] && fan[node] == 1) { children[cons[node]].push_back(k); has_parent[k] = 1; }
    }
    vector<int> order, stack;
    for (int v = 0; v < G; v++) if (!has_parent[v]) stack.push_back(v);
    while (!stack.empty()) { int v = stack.back(); stack.pop_back(); order.push_back(v);
      for (int c : children[v]) stack.push_back(c); }
    vector<int> f0(G, 0), f1(G, -1);
    for (int i = (int)order.size() - 1; i >= 0; i--) {
      int v = order[i]; int base = 0;
      for (int c : children[v]) base += max(f0[c], f1[c]);
      f0[v] = base;
      for (int c : children[v]) f1[v] = max(f1[v], base - max(f0[c], f1[c]) + f0[c] + 1);
    }
    int merges = 0;
    for (int v = 0; v < G; v++) if (!has_parent[v]) merges += max(f0[v], f1[v]);
    double ge = 3.00 * G - 1.33 * merges;
    if (ge < best.ge) best = {ge, G, merges};
  }
  return best;
}

int main(int argc, char** argv) {
  if (argc < 4) { cerr << "usage: area_polish OPTIONS SEL_IN SEL_OUT [R] [SEED] [MAXPASSES]\n"; return 2; }
  int R = argc > 4 ? stoi(argv[4]) : 8;
  rng.seed(argc > 5 ? stoul(argv[5]) : 7);
  int maxpasses = argc > 6 ? stoi(argv[6]) : 20;
  ifstream in(argv[1]); in >> N;
  Y.resize(N); ops.resize(N);
  for (int i = 0; i < N; i++) {
    int k; in >> Y[i] >> k; ops[i].resize(k);
    for (auto& o : ops[i]) { in >> o.n; for (int j = 0; j < o.n; j++) in >> o.m[j]; }
  }
  // selection in: match each row's form set to an option index
  ifstream sel(argv[2]); int cost, sweep; sel >> cost >> sweep;
  vector<int> pick(N, -1);
  for (int i = 0; i < N; i++) {
    uint32_t y; int k; sel >> y >> k;
    vector<uint32_t> forms(k);
    for (auto& f : forms) sel >> f;
    sort(forms.begin(), forms.end());
    int row = find(Y.begin(), Y.end(), y) - Y.begin();
    for (int j = 0; j < (int)ops[row].size(); j++) {
      auto& o = ops[row][j];
      if (o.n == k && equal(forms.begin(), forms.end(), o.m)) { pick[row] = j; break; }
    }
    assert(pick[row] >= 0);
  }
  auto cur = score_sel(pick, R);
  cout << "start GE " << cur.ge << " gates " << cur.gates << " merges " << cur.merges << endl;
  for (int pass = 0; pass < maxpasses; pass++) {
    bool improved = false;
    for (int i = 0; i < N; i++) {
      int orig = pick[i];
      for (int j = 0; j < (int)ops[i].size(); j++) {
        if (j == orig) continue;
        pick[i] = j;
        auto s = score_sel(pick, R);
        if (s.ge < cur.ge - 1e-9) {
          cur = s; orig = j; improved = true;
          cout << "pass " << pass << " row " << i << ": GE " << cur.ge
               << " gates " << cur.gates << " merges " << cur.merges << endl;
        }
      }
      pick[i] = orig;
    }
    if (!improved) break;
  }
  unordered_set<uint32_t> formset;
  for (int i = 0; i < N; i++) { auto& o = ops[i][pick[i]];
    for (int j = 0; j < o.n; j++) formset.insert(o.m[j]); }
  ofstream out(argv[3]);
  out << N + (int)formset.size() << " 0\n";
  for (int i = 0; i < N; i++) {
    auto& o = ops[i][pick[i]];
    out << Y[i] << " " << o.n;
    for (int j = 0; j < o.n; j++) out << " " << o.m[j];
    out << "\n";
  }
  cout << "final GE " << cur.ge << " gates " << cur.gates << " merges " << cur.merges << endl;
}
