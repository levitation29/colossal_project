#!/usr/bin/env python3
"""T3: is the simulator calibrated against live games? (fkt_theory_research_workflow.md)

    python3 -I tools_live/theory/th_calibrate.py [--seeds 2400] [--draws 5000] [--runs 49,50,51] [--no-ledger]

WHY   Every plan ranking, restart limit and odds figure comes from the simulator. If live dwarves throw or block
      more (or less) often than simulated ones, those numbers are biased.
WHAT  Live games: tools_live/run<N>_transcript.txt (written by tools_live/ingest_saved_run.py from the page's
      auto-saved file), chain per run from tools_live/theory/live_runs.json or the run's stats note.
      For each live game of n commands, the same counts are taken from simulated games of the same chain cut at
      n commands: knives thrown, blocked moves, "a dwarf was seen by command n". Events are counted by the same
      function on both sides (th_common.events). Test: draw one simulated game per live game, sum, repeat
      --draws times; report where the live total falls in that distribution (two-sided p).
      A live game that did not end in a death is matched only with simulated games that lasted as long.
LIMITS  Live games are cut short by the restart rule, which fires on a delay, so a live game often ENDS on a
      block: this pushes the live block rate up a little. Few games = wide ranges; the tool says so.
OUT   tools_live/theory/data/calibrate.json and a ledger run under T3.
"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C

NEED = 20      # live games wanted before a verdict other than "inconclusive"


def opt(a, n, d):
    if n in a:
        i = a.index(n); v = a[i + 1]; del a[i:i + 2]; return type(d)(v)
    return d


def live_games(only=None):
    known = json.loads((C.TH / "live_runs.json").read_text()) if (C.TH / "live_runs.json").exists() else {}
    out = []
    files = [p for p in (C.ROOT / "tools_live").glob("run*_transcript.txt") if re.fullmatch(r"run\d+_transcript\.txt", p.name)]
    for p in sorted(files, key=lambda p: int(p.name[3:].split("_")[0])):
        n = p.name[3:].split("_")[0]
        if only and n not in only: continue
        chain = known.get(n)
        sp = C.ROOT / "tools_live" / f"run{n}_stats.json"
        if not chain and sp.exists():
            m = re.search(r"chain (\w+)\)", json.loads(sp.read_text()).get("note", ""))
            chain = m.group(1) if m and m.group(1) != "None" else None
        if not chain:
            print(f"  run {n}: chain unknown (add it to tools_live/theory/live_runs.json): skipped"); continue
        L = [l for l in p.read_text().splitlines() if l.strip()]
        rep = []
        for k, l in enumerate(L):
            if l.startswith("You :: ") and not l.lower().startswith("you :: new adventure"):
                rep.append(L[k + 1].split(" :: ", 1)[-1] if k + 1 < len(L) and not L[k + 1].startswith("You :: ") else "")
        out.append({"run": int(n), "chain": chain, "ev": C.events(rep)})
    return out


def counts(ev, n):
    return {"knives": sum(1 for k in ev["knives"] if k <= n), "blocks": sum(1 for k in ev["blocks"] if k <= n),
            "dwarf_seen": int(ev["first_dwarf"] is not None and ev["first_dwarf"] <= n)}


def main(a):
    C.usage(__doc__, a)
    seeds = opt(a, "--seeds", 2400); draws = opt(a, "--draws", 5000); only = opt(a, "--runs", "")
    G = live_games(set(only.split(",")) if only else None)
    if not G: sys.exit("no live transcripts with a known chain")
    sim = {}
    for g in G:
        if g["chain"] not in sim: sim[g["chain"]] = C.traces(g["chain"], seeds)["rows"]
    keys = ("knives", "blocks", "dwarf_seen")
    live = {k: 0 for k in keys}; expo = 0
    for g in G:
        n = g["ev"]["sent"]; expo += n; c = counts(g["ev"], n)
        for k in keys: live[k] += c[k]
    # A live game of n commands that did not end in a death is compared only with simulated games that also
    # lasted n commands (a simulated game that died earlier has fewer commands in which to see a knife).
    pool = {}
    for g in G:
        n = g["ev"]["sent"]; rows = sim[g["chain"]]
        ok = rows if g["ev"]["death"] else [r for r in rows if r["ev"]["sent"] >= n and (r["ev"]["death"] is None or r["ev"]["death"] > n)]
        pool[g["run"]] = ok or rows
    rng = random.Random(7); dist = {k: [] for k in keys}
    for _ in range(draws):
        tot = {k: 0 for k in keys}
        for g in G:
            c = counts(rng.choice(pool[(g["run"])])["ev"], g["ev"]["sent"])
            for k in keys: tot[k] += c[k]
        for k in keys: dist[k].append(tot[k])
    res = {}
    for k in keys:
        d = sorted(dist[k]); lo, mid, hi = d[int(draws * .025)], d[draws // 2], d[int(draws * .975)]
        below = sum(1 for x in d if x <= live[k]) / draws; above = sum(1 for x in d if x >= live[k]) / draws
        res[k] = {"live": live[k], "sim_mean": round(sum(d) / draws, 2), "sim_95": [lo, hi], "sim_median": mid,
                  "p_two_sided": round(min(1.0, 2 * min(below, above)), 3)}
    enough = len(G) >= NEED
    off = [k for k in keys if res[k]["p_two_sided"] < 0.05]
    state = ("MISCALIBRATED on " + ", ".join(off)) if off else ("consistent" if enough else "inconclusive (too few live games)")
    out = {"live_games": [{"run": g["run"], "chain": g["chain"], "sent": g["ev"]["sent"], **counts(g["ev"], g["ev"]["sent"])} for g in G],
           "commands": expo, "result": res, "state": state, "needed_games": NEED, "seeds": seeds, "draws": draws, "made": C.now()}
    f = C.DATA / ("calibrate_trial.json" if "--no-ledger" in a else "calibrate.json"); f.write_text(json.dumps(out, indent=1) + "\n")
    print(f"T3 calibration: {len(G)} live games, {expo} commands (runs {', '.join(str(g['run']) for g in G)})")
    for k in keys:
        r = res[k]; print(f'  {k:11} live {r["live"]:3}   simulated mean {r["sim_mean"]:6}  95% range {r["sim_95"]}  p = {r["p_two_sided"]}')
    verdict = f"{state}: {len(G)} live games / {expo} commands; " + "; ".join(
        f'{k} live {res[k]["live"]} vs sim {res[k]["sim_mean"]} {res[k]["sim_95"]}' for k in keys) + f" (wants {NEED} games)"
    print(" ", verdict)
    if "--no-ledger" not in a:
        C.record_result("T3", "th_calibrate.py", {"runs": ",".join(str(g["run"]) for g in G), "seeds": seeds, "draws": draws},
                        {"state": state, "result": res}, verdict, [str(f.relative_to(C.ROOT))])


if __name__ == "__main__":
    main(sys.argv[1:])
