#!/usr/bin/env python3
"""T3c: calibration against simulated ATTEMPTS under the live restart policy (paper open problem 7; Kevin 2026-12-10 15:21).

    python3 -I tools_live/theory/th_calibrate_policy.py [--runs 71-84] [--limits 1,1,2,3] [--record 226] [--seeds 2400] [--seed-from 0] [--live-policy] [--exclude 73]

WHY   th_calibrate.py matches each live game with simulated games of the same LENGTH; but a live game's length is
      chosen by the restart policy, which reacts to dwarf trouble, so matching on length is biased (restart
      selection). Here each simulated game is cut exactly where the live policy would cut it, and whole attempts are
      compared: no length matching and no censoring.
HOW   Simulated attempt = the chain's replay on one seed (th_common.traces, the live 'axe-nothrow' policy), stopped
      at the first command where over-plan (turns minus the dwarf-free plan's turns) exceeds the current trip's
      limit, or, in trip 3 before the den's loot, where over-plan + 1 (the robbery's pickup still ahead) exceeds it
      (the autoplayer's lookahead), or at a death, or at the end. Live attempts = the saved FKT25 games in --runs
      (tools_live/run<N>_stats.json). For each statistic the live total is placed in the distribution of totals of
      the same number of simulated attempts drawn at random (5,000 draws); two-sided p.
--live-policy uses the full live policy (rule ER, leg-1 rule, pour rule vs 225) from th_early_restart.py.
WITHOUT it, NOT MODELLED: rule ER, the leg-1 two-dwarf rule and (vs 225) the pour rule, which stop some live attempts a few turns
      earlier than this rule; so live attempts should be, if anything, a little shorter, with fewer knives.
OUT   tools_live/theory/data/calibrate_policy.json
"""
import json, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C
ROOT = pathlib.Path(__file__).resolve().parents[2]
a = sys.argv[1:]
def arg(k, d): return a[a.index(k) + 1] if k in a else d
r0, r1 = map(int, arg("--runs", "71-84").split("-"))
lim = [int(x) for x in arg("--limits", "1,1,2,3").split(",")]
rec = int(arg("--record", "226")); seeds = int(arg("--seeds", "2400"))
chain = "FKT25fromFKT18t17DragonBeforeVase"
B = json.loads((ROOT / f"tools_live/fkt/{chain}_budget_{rec}.json").read_text())
ends = [L["last_cmd_index"] for L in B["legs"]]
sfrom = int(arg("--seed-from", "0"))   # fresh seeds: --seed-from 2400 uses seeds 2400..2400+seeds-1 (imagined review i5/i7 S1)
t = C.traces(chain, seeds + sfrom); cmds = t["commands"]; base = t["base"]
if sfrom: t = dict(t, rows=t["rows"][sfrom:])
loot_i = next(i for i, c in enumerate(cmds) if c == "loot")
def leg_of(i):
    for k, e in enumerate(ends):
        if i <= e: return k
    return None
def sim_attempt(r):
    T = r["turns"]; ev = r["ev"]; stop = None; how = "finish"
    for i in range(1, len(T)):
        k = leg_of(i)
        if k is None: break
        over = T[i] - base[i] + (1 if (k == 2 and i < loot_i) else 0)
        if over > lim[k]: stop = T[i]; how = f"restart trip {k + 1}"; break
    end = r["final_turns"] if stop is None else stop
    if ev["death"] is not None and ev["death"] <= end: end, how = ev["death"], "death"
    return {"turns": end, "knives": sum(1 for x in ev["knives"] if x <= end), "blocks": sum(1 for x in ev["blocks"] if x <= end),
            "sighted": int(ev["first_dwarf"] is not None and ev["first_dwarf"] <= end), "died": int(how == "death"),
            "finished": int(how == "finish"), "won": int(how == "finish" and r["score"] == 350 and r["final_turns"] < rec)}
S = [sim_attempt(r) for r in t["rows"]]
# --live-policy: cut each simulated attempt where the FULL live policy ends it (limits + rule ER + leg-1 rule, + pour
# rule vs 225), from th_early_restart.py's attempt_ends file (same seeds, same doctrine)
if "--live-policy" in a:
    E = json.loads((C.DATA / f"attempt_ends_{chain}_vs{rec}_s{sfrom}.json").read_text())
    def cut(r):
        end = E[str(r["seed"])]; ev = r["ev"]
        died = int(ev["death"] is not None and ev["death"] <= end)
        return {"turns": end, "knives": sum(1 for x in ev["knives"] if x <= end), "blocks": sum(1 for x in ev["blocks"] if x <= end),
                "sighted": int(ev["first_dwarf"] is not None and ev["first_dwarf"] <= end), "died": died,
                "finished": int(not died and end >= r["final_turns"]), "won": 0}
    S = [cut(r) for r in t["rows"]]
live = []
for n in range(r0, r1 + 1):
    p = ROOT / f"tools_live/run{n}_stats.json"
    if not p.exists(): continue
    if str(n) in arg("--exclude", "").split(","): continue   # attempts not ended by the policy (e.g. run 73)
    d = json.loads(p.read_text()); ev = d.get("ev") or []
    turns = int(d["turns"]); fd = d.get("firstDwarf")
    msg = d.get("final_message") or ""
    live.append({"run": n, "turns": turns, "knives": int(d.get("knives") or 0), "blocks": int(d.get("blocks") or 0),
                 "sighted": int(fd not in (None, "None") and int(fd) <= turns), "died": int(any("DEATH" in str(e) for e in ev)),
                 "finished": int("You scored" in msg), "won": int("You scored 350" in msg and turns < rec)})
n = len(live); rng = random.Random(7); keys = ["turns", "knives", "blocks", "sighted", "died", "finished"]
out = {"runs": [x["run"] for x in live], "limits": lim, "record": rec, "seeds": seeds, "seed_from": sfrom, "rows": {}}
print(("FULL live policy (limits, ER, leg-1" + (", pour" if rec <= 225 else "") + "): " if "--live-policy" in a else "limits only: ") + f"T3c policy-matched calibration: {n} live attempts (runs {r0}-{r1}, FKT25, limits {lim} vs {rec}) vs {seeds} simulated attempts")
for k in keys:
    L = sum(x[k] for x in live)
    draws = sorted(sum(rng.choice(S)[k] for _ in range(n)) for _ in range(5000))
    mean = sum(draws) / len(draws); lo, hi = draws[124], draws[4874]
    below = sum(1 for d in draws if d <= L) / len(draws); above = sum(1 for d in draws if d >= L) / len(draws)
    p = min(1.0, 2 * min(below, above))
    out["rows"][k] = {"live": L, "sim_mean": round(mean, 1), "sim_95": [lo, hi], "p": round(p, 3)}
    print(f"  {k:9} live {L:5}  simulated mean {mean:7.1f}  95% {lo}-{hi}  p {p:.3f}")
(C.DATA / (("calibrate_policy_full" if "--live-policy" in a else "calibrate_policy") + (f"_from{sfrom}" if sfrom else "") + ".json")).write_text(json.dumps(out, indent=1) + "\n")
