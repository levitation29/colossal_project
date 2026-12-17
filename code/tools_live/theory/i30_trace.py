#!/usr/bin/env python3
"""I30 (b): per-command room trace of simulated games, and where the dwarf blocks fall (222 plan §8, I30).

    python3 -I tools_live/theory/i30_trace.py CHAIN SEEDS OUT.json [--seed-start S]

Every game command the simulator sends (planned, resent after a block, bait-loop pacing, fee rule, waits) is
recorded by a hook on Game.do_command with the PLAN STEP it belongs to (len(LOCS)+1 inside colossal_replay.run),
the room before and after, and whether the reply says a dwarf blocks the way. So a block is attributed to the plan
step that was being played, with no matching of replies to steps after the fact (the (b) attempt of 2026-12-16).

Per plan step it reports: blocks (total, games with >= 1), whether the step is a certain-block reversal on the
dwarf-free replay (i30_rank.reversals: a move straight back to the room just left, no stirring command between),
whether the step is a move at all, and the step's room pair. Only games that finish 350 are counted in the
"finished" columns, every game in the "all" columns.
"""
import collections, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C, i30_rank as RK

BLOCK = "DWARF WITH A BIG KNIFE BLOCKS"     # not the troll ("the troll steps out ... and blocks your way")


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ("-h", "--help"): print(__doc__); sys.exit(0)
    chain, n, out = a[0], int(a[1]), a[2]
    s0 = int(a[a.index("--seed-start") + 1]) if "--seed-start" in a else 0
    E = C.engine(); cmds = C.plan(chain)
    rev = {k: c for k, c in RK.reversals(E, cmds)}            # 1-based plan step -> command
    E["run"](cmds, 0, quiet=True); base_locs = list(E["LOCS"])
    Game = E["Game"]; orig = Game.do_command; LOG = []

    def hooked(self, words):
        lc = getattr(self, "loc", None); before = lc.n if lc else None; o0 = len(self.output or "")
        r = orig(self, words)
        reply = (self.output or "")[o0:]; lc = getattr(self, "loc", None)
        LOG.append((len(E["LOCS"]) + 1, " ".join(words), before, lc.n if lc else None, BLOCK in reply.upper()))
        return r

    Game.do_command = hooked
    per = collections.defaultdict(lambda: collections.Counter())
    games = {"all": 0, "finished": 0}; blocks_tot = collections.Counter(); sample = []
    for seed in range(s0, s0 + n):
        LOG.clear()
        g, _n, _o, _s = E["run"](cmds, seed)
        fin = g.compute_score()[0] == 350
        games["all"] += 1; games["finished"] += fin
        seen = set()
        for step, w, b, aft, blk in LOG:
            if not blk: continue
            c = per[step]; c["all"] += 1; c["fin"] += fin
            if step not in seen: c["games_all"] += 1; c["games_fin"] += fin; seen.add(step)
            blocks_tot["fin" if fin else "unfin"] += 1
            if len(sample) < 40: sample.append({"seed": seed, "step": step, "sent": w, "room": b})
    Game.do_command = orig
    rows = []
    for step in sorted(per):
        c = per[step]; k = step - 1
        planned = cmds[k] if 0 <= k < len(cmds) else None
        prev = base_locs[k - 1] if 1 <= k <= len(base_locs) else None
        rows.append({"step": step, "cmd": planned, "from": prev, "to": base_locs[k] if k < len(base_locs) else None,
                     "certain_rev": step in rev, "blocks_all": c["all"], "games_all": c["games_all"],
                     "blocks_fin": c["fin"], "games_fin": c["games_fin"]})
    tot_all = sum(r["blocks_all"] for r in rows); tot_fin = sum(r["blocks_fin"] for r in rows)
    on_rev_all = sum(r["blocks_all"] for r in rows if r["certain_rev"])
    on_rev_fin = sum(r["blocks_fin"] for r in rows if r["certain_rev"])
    res = {"made": C.now(), "chain": chain, "seeds": [s0, s0 + n - 1], "games": games, "plan_steps": len(cmds),
           "certain_reversals": sorted(rev), "blocks_all": tot_all, "blocks_fin": tot_fin,
           "share_on_reversals_all": round(on_rev_all / tot_all, 4) if tot_all else None,
           "share_on_reversals_fin": round(on_rev_fin / tot_fin, 4) if tot_fin else None,
           "rows": sorted(rows, key=lambda r: -r["blocks_all"]), "sample": sample}
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + "\n")
    print(f"{chain}: {games['all']} games, {games['finished']} finished; blocks {tot_all} (finished games {tot_fin}); "
          f"on the {len(rev)} certain reversals: {res['share_on_reversals_all']} (finished {res['share_on_reversals_fin']})")
    for r in res["rows"][:15]:
        print(f"  step {r['step']:3d} {str(r['cmd']):22s} {r['from']}->{r['to']} rev={r['certain_rev']!s:5s} "
              f"blocks {r['blocks_all']:4d} in {r['games_all']:4d} games (finished: {r['blocks_fin']} in {r['games_fin']})")


if __name__ == "__main__":
    main()
