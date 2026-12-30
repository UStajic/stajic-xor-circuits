"""Audit speed and reliability counts from the archived comparison records.

Usage (from the repository root):
    python3 code/timing_audit.py . --no-plot

Reads evidence/runs1.jsonl (708 records, Experiment 1),
evidence/runs2.jsonl (694 records, Experiment 2) and the historical
result CSVs in results/. No new searches are needed. Omit --no-plot to
also write hits.pdf (requires Matplotlib).

The competitor arms are the tested quick/standard presets of
Taha--Reyhani-Masoleh under CPU caps; their pipelines were
budget-truncated and the full paper preset was not tested
(paper Appendix A).
"""
from pathlib import Path
import csv
import json
import statistics
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
root = Path(args[0]) if args else Path(__file__).resolve().parent.parent


def read(name):
    with open(root / "results" / (name + ".csv")) as f:
        return list(csv.DictReader(f))


def runs(i):
    with open(root / "evidence" / f"runs{i}.jsonl") as f:
        return [json.loads(line) for line in f]


r1, r2 = runs(1), runs(2)
assert (len(r1), len(r2)) == (708, 694)

H = "SKOP15_16_Hadamard"
goal = {
    "SmallAES": 45,
    "JOLTIK": 46,
    H: 46,
    "LiWang16_16_Circulant": 43,
    "AES": 97,
    "C_BeiKraLea16_32_Circulant": 104,
    "FSE_LiWang16_32": 98,
}


def cost(r, targets=True):
    """Charged CPU time of the first qualifying event (discovery + export)."""
    return min(
        [t + x for t, n, x in r["events"] if not targets or n <= goal[r["matrix"]]]
        + [float("inf")]
    )


# Arm label "ags" in the archived records is Stajic.
arms = ["ags", "quick", "standard"]


def subset(a, targets):
    return [
        r
        for r in r2
        if r["cap"] == 60 and r["arm"] == a and (not targets or r["matrix"] in goal)
    ]


def count(a, targets, b):
    rows = subset(a, targets)
    assert len(rows) == (70 if targets else 130)
    assert all(
        sorted(r["seed"] for r in rows if r["matrix"] == m) == list(range(101, 111))
        for m in {r["matrix"] for r in rows}
    )
    return sum(cost(r, targets) <= b for r in rows)


for targets in (False, True):
    for b in (10, 60):
        print("Target" if targets else "Any", b, [count(a, targets, b) for a in arms])

for m in goal:
    rows = [r for r in subset("ags", True) if r["matrix"] == m]
    times = [cost(r) for r in rows]
    h = sum(t <= 60 for t in times)
    if h:
        observed = sum(t if t <= 60 else min(r["cpu"], 60) for r, t in zip(rows, times)) / h
        full_failure = sum(min(t, 60) for t in times) / h
        print(m, "hits, observed ERT, full-failure ERT", h, round(observed, 2), round(full_failure, 2))


def total(r):
    assert len(r["events"]) == len(r["exports"])
    return r["cpu"] + sum(x["export"]["cpu"] for x in r["exports"])


assert sum(cost(r) <= 60 and total(r) <= 60 for r in subset("ags", True)) == 49
print("Full job with all exports, 60s, target attained: 49/70")

print("Hadamard-46 series")
for name, variant in [("bench_main", "v3m2"), ("bench_final", "beta40"), ("abl_results", "full")]:
    rows = [r for r in read(name) if r["matrix"] == H and r.get("config", r.get("variant")) == variant]
    print(name, variant, sum(int(r["hit"]) for r in rows), len(rows),
          min(r["seed"] for r in rows), max(r["seed"] for r in rows))

for arm in ["ags-default", "ags-tuned"]:
    rows = [r for r in r1 if r["mat"] == H and r["arm"] == arm and r.get("target") == 46]
    print("Experiment 1", arm, sum(r["verified"] and r["gates"] <= 46 for r in rows), len(rows))

for b in (10, 60, 600):
    rows = [r for r in r2 if r["matrix"] == H and r["arm"] == "ags" and r["cap"] == b]
    print("Experiment 2", b, sum(cost(r) <= b for r in rows), len(rows),
          min(r["seed"] for r in rows), max(r["seed"] for r in rows))

for name in ["full", "norestart", "constbeta", "greedy", "noelite"]:
    data = read("abl_results") + read("abl_results2")
    rows = [r for r in data if r["matrix"] != "AES" and r["variant"] == name]
    assert len(rows) == 128
    print(name, [sum(int(r["hit"]) and int(r["hit_sweep"]) <= b for r in rows)
                 for b in [1000, 5000, 10000, 15000, 20000]])

times = [cost(r) for r in subset("ags", True) if r["matrix"] == "AES"]
print("AES target median", round(statistics.median(times), 2))
print("All exports charged, 10s", sum(total(r) <= 10 and cost(r) <= 10 for r in subset("ags", True)))

if "--no-plot" in sys.argv:
    sys.exit(0)

import matplotlib.pyplot as plt

plt.rcParams.update({"pdf.fonttype": 42, "font.size": 10, "font.family": "DejaVu Serif"})
fig, axes = plt.subplots(1, 2, figsize=(6.95, 2.14))
fig.subplots_adjust(left=.245, right=.99, top=.80, bottom=.03, wspace=.15)
for j, ax in enumerate(axes):
    den = [130, 70][j]
    ax.set(xlim=(0, 1.29), ylim=(-.52, 6.45))
    ax.axis("off")
    ax.set_title(["Any circuit  (130 runs)", "Gate target  (70 runs)"][j],
                 fontsize=10.4, fontweight="bold", pad=7)
    for k, b in enumerate([10, 60]):
        for i, a in enumerate(arms):
            y = 5.8 - k * 3.67 - i
            h = count(a, bool(j), b)
            ax.barh(y, 1, height=.49, color=".92")
            ax.barh(y, h / den, height=.49, color=[".08", ".43", ".6"][i])
            ax.text(1.055, y, str(h), va="center", weight="bold" if i == 0 else "normal")
            if j == 0:
                ax.text(-.06, y, ["Stajic", "Quick", "Standard"][i], va="center",
                        ha="right", weight="bold" if i == 0 else "normal")
        if j == 0:
            ax.text(-.83, 4.8 - k * 3.67, str(b) + " s", weight="bold", va="center")
    ax.axhline(2.94, c=".65", lw=.6)
fig.savefig("hits.pdf")
