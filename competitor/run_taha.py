#!/usr/bin/env python3
"""Run Taha slpd presets on the 11 16x16 matrices; record wall + CPU (core) time.
Usage: run_taha.py PRESET [MATRIX ...]   (default: all 11)
Outputs: runs/<preset>/<matrix>/ (slpd -o dir), runs/<preset>/timings.jsonl
Core-seconds = user+sys CPU of the whole process tree (resource.getrusage RUSAGE_CHILDREN delta).
"""
import json, resource, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE / "repo"
MATS = ["SmallAES", "JOLTIK", "SKOP15_16_Hadamard", "LiuSim16_16_Circulant",
        "LiWang16_16_Circulant", "SarSye16_16_Toeplitz", "JeaPeySim_16",
        "SKOP15_16_Involutory", "LiWang16_16_Involutory",
        "SarSye16_16_Involutory", "JeaPeySim_16_Involutory"]
# bench file names are resolved at runtime by matching matrix content to Stajic bench matrices.

def cpu_children():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime

def read_rows(path):
    lines = [l.strip() for l in Path(path).read_text().splitlines()
             if l.strip() and not l.strip().startswith("#")]
    toks = [l.split() for l in lines]
    if len(toks) >= 2 and len(toks[0]) == 1 and len(toks[1]) == 2:
        m = int(toks[1][0]); return tuple(tuple(int(x) for x in t) for t in toks[2:2 + m])
    return tuple(tuple(int(x) for x in t) for t in toks)

def resolve_bench_files():
    stajic_dir = Path(__file__).parent.parent / "matrices"
    want = {}
    for name in MATS:
        want.setdefault(read_rows(stajic_dir / f"{name}.mat.txt"), []).append(name)
    found = {}
    for f in sorted((REPO / "bench").glob("*")):
        if f.is_file():
            try:
                rows = read_rows(f)
            except Exception:
                continue
            for name in want.get(rows, []):
                found.setdefault(name, f)
    missing = [n for n in MATS if n not in found]
    if missing:
        print("MISSING bench matches:", missing); sys.exit(1)
    return found

def main():
    preset = sys.argv[1]
    only = sys.argv[2:] or MATS
    files = resolve_bench_files()
    outroot = HERE / "runs" / preset
    outroot.mkdir(parents=True, exist_ok=True)
    log = open(outroot / "timings.jsonl", "a")
    for name in only:
        outdir = outroot / name
        if (outdir / f"{files[name].stem}.summary.json").exists() or list(outdir.glob("*.summary.json")):
            print(f"skip {name} (done)"); continue
        outdir.mkdir(parents=True, exist_ok=True)
        c0, t0 = cpu_children(), time.time()
        cmd = [sys.executable, str(REPO / "slpd.py"), "run", str(files[name]),
               "--preset", preset, "-j", "4", "-o", str(outdir)]
        print("RUN", name, preset, flush=True)
        with open(outdir / "stdout.log", "w") as lf:
            rc = subprocess.run(cmd, cwd=REPO, stdout=lf, stderr=subprocess.STDOUT).returncode
        wall = time.time() - t0; core = cpu_children() - c0
        rec = {"matrix": name, "preset": preset, "rc": rc,
               "wall_s": round(wall, 2), "core_s": round(core, 2),
               "bench_file": files[name].name}
        summ = list(outdir.glob("*.summary.json"))
        if summ:
            rec["summary"] = json.loads(summ[0].read_text())
        log.write(json.dumps(rec) + "\n"); log.flush()
        print("DONE", name, f"wall={wall:.1f}s core={core:.1f}s rc={rc}", flush=True)

if __name__ == "__main__":
    main()
