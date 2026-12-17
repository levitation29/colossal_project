#!/usr/bin/env python3
"""I30d: does a dwarf-triggered detour at FKT30's most-blocked reversals raise the odds of beating the record?

    python3 -I tools_live/theory/i30_detour.py CHAIN --record R [--seeds N] [--steps 78,84,39] [--out F]

Uses th_dwarf_doctrine.detours() (the shortest route to the same room that never steps straight back, verified in
the engine) and colossal_replay's `detour` policy: when the previous reply showed >= DET_MIN dwarves and the planned
command is that exact backtrack, walk the detour instead. Policies compared on the same seeds (a paired test):
  smart              the current doctrine (resend a blocked move)
  detour1-steps      detour at >= 1 dwarf, only on --steps (1-based plan steps, i30_trace.py numbering)
  detour2-steps      the same at >= 2 dwarves
  detour1-all        detour at >= 1 dwarf on every exact backtrack with a detour
  detour2-all        the same at >= 2 dwarves
Reports P(finish <= R-1, R-2, R-3), 350s, deaths, detours taken, seeds gained and lost against smart.
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_dwarf_doctrine as D

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): print(__doc__); sys.exit(0)
    chain = a[0]; rec = int(a[a.index("--record") + 1]); n = int(a[a.index("--seeds") + 1]) if "--seeds" in a else 2400
    steps = [int(x) for x in a[a.index("--steps") + 1].split(",")] if "--steps" in a else [78, 84, 39]
    cmds = [l.strip() for l in (ROOT / f"{chain}_replay.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
    det = D.detours(cmds)                 # keys: 0-based plan index i (cmds[i] is the backtrack) = step i+1
    print(f"{chain}: {len(det)} exact backtracks with a verified detour")
    for i, r in sorted(det.items()):
        print(f"  step {i + 1} `{r['cmd']}` {r['from']}->{r['to']}: {' '.join(r['path'])} (+{r['extra']})"
              + ("  <- target" if i + 1 in steps else ""))
    sel = {i: r for i, r in det.items() if i + 1 in steps}
    missing = [s for s in steps if s - 1 not in det]
    if missing: print(f"  no verified detour for steps {missing}")
    pols = [("smart", {}),
            ("detour1-steps", dict(POLICY="detour", DETOUR=sel, DET_MIN=1, DET_FROM=0)),
            ("detour2-steps", dict(POLICY="detour", DETOUR=sel, DET_MIN=2, DET_FROM=0)),
            ("detour1-all", dict(POLICY="detour", DETOUR=det, DET_MIN=1, DET_FROM=0)),
            ("detour2-all", dict(POLICY="detour", DETOUR=det, DET_MIN=2, DET_FROM=0))]
    out = {"chain": chain, "record": rec, "seeds": n, "steps": steps,
           "detours": {str(i + 1): r for i, r in det.items()}, "policies": {}}
    base = None
    print(f"\n{'policy':14} {'<=' + str(rec - 1):>6} {'<=' + str(rec - 2):>6} {'<=' + str(rec - 3):>6} {'350':>5} "
          f"{'deaths':>6} {'detours':>7} {'+seeds':>6} {'-seeds':>6}")
    for name, kw in pols:
        R = D.lib(); R["POLICY"] = "smart"; R["DETOUR"] = {}; R["DET_MIN"] = 2; R["DET_FROM"] = 0
        for k, v in kw.items(): R[k] = v
        r = D.play(R, cmds, n, rec)
        t = r["turns350"]; bs = set(r["beat_seeds"])
        if base is None: base = bs
        row = {"p1": sum(x <= rec - 1 for x in t) / n, "p2": sum(x <= rec - 2 for x in t) / n,
               "p3": sum(x <= rec - 3 for x in t) / n, "n350": r["350"], "deaths": r["deaths"],
               "detours": r["detours"], "plus": len(bs - base), "minus": len(base - bs)}
        out["policies"][name] = row
        print(f"{name:14} {row['p1']:6.2%} {row['p2']:6.2%} {row['p3']:6.2%} {row['n350']:5} {row['deaths']:6} "
              f"{row['detours']:7} {row['plus']:6} {row['minus']:6}", flush=True)
    if "--out" in a: pathlib.Path(a[a.index("--out") + 1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
