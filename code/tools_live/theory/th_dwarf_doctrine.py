#!/usr/bin/env python3
"""Dwarf doctrine comparison on one chain (Kevin 2026-12-09 10:01, after run 71's leg-4 death).

    python3 -I tools_live/theory/th_dwarf_doctrine.py FKT25fromFKT18t17DragonBeforeVase --record 226 [--seeds 2400]

Plays every policy on the same fixed seeds and reports, per policy:
  beat     games that reach 350 alive in fewer than --record turns (the record rate; restarts do not change it)
  350      games that reach 350 alive at any turn count
  deaths   games with a death, split by the knife that killed:
             arrival   we moved into a room where a dwarf was already standing (no policy can see it coming)
             standing  we did not move that turn (a follower's block, `look`, a stationary motion turn)
             other     not a knife (a pit in the dark, a fall)
  paired   seeds this policy beats the record on that `smart` does not, and the reverse (a paired test: the
           same seeds, so the difference is not seed luck)

Policies:
  smart        current doctrine (no axe in FKT25: `axe-nothrow`; resend a blocked move)
  escape2      at >= 2 dwarves with knife spots ahead: walk a verified no-backtrack route home, wait, come back
               (colossal_escape.py rows; colossal_strategy.md §4)
  escape2-L4   the same, leg 4 only
  detour2      at >= 2 dwarves, replace a planned EXACT BACKTRACK (which a follower blocks, so every dwarf in the
               room throws) by the shortest verified route to the same room that never steps straight back
  detour2-L4   the same, leg 4 only
  detour1-L4   the same at >= 1 dwarf, leg 4 only

ENFORCES: none -- offline simulation; never touches the bot. Writes data/dwarf_doctrine_<chain>.json.
"""
import argparse
import collections
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def _load(path, name):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


ESCM = _load(ROOT / "colossal_escape.py", "colossal_escape")
REVERSE = {"n": "s", "s": "n", "e": "w", "w": "e", "u": "d", "d": "u",
           "ne": "sw", "sw": "ne", "nw": "se", "se": "nw"}


def lib():
    R = ESCM.replay_lib()
    G = R["Game"]
    if not getattr(G, "_doctrine_patched", False):     # patch the shared Game class once
        mv0, die0 = G.move_to, G.die

        def move_to(self, newloc=None):           # the knives are rolled INSIDE move_to, after self.loc changes
            self._mv_before = self.loc
            mv0(self, newloc)

        def die(self):
            if not getattr(self, "_death_kind", None):
                b = getattr(self, "_mv_before", None)
                o = (self.output or "").upper()
                if not ("GETS YOU" in o or "GET YOU" in o):
                    self._death_kind = "other"          # not a knife: a pit in the dark, a fall (review 2026-12-09)
                else:
                    self._death_kind = "arrival" if (b is not None and b is not self.loc) else "standing"
                self._death_loc = self.loc.n
                self._death_turn = self.turns
            die0(self)
        G.move_to, G.die, G._doctrine_patched = move_to, die, True
    return R


def detours(cmds, maxlen=4):
    """Exact backtracks in the plan, each with the shortest route to the same room that never steps straight back
    into the room just left (so no follower can block any step), verified in the engine on the seed that fixed the
    rooms."""
    cr, merged, r2loc, nodwarf, mapgraph = ESCM.world()
    rooms, seed = ESCM.engine_rooms(cmds, r2loc)
    R = ESCM.replay_lib()
    R["POLICY"] = "smart"
    endgame = next((k for k, c in enumerate(cmds) if c.lower().startswith("wait-closing")), len(cmds))
    rows = {}
    for i in range(1, min(endgame, len(cmds))):
        c = cmds[i].strip().lower()
        here, dst = rooms[i - 1], rooms[i]
        if c not in REVERSE or here == dst:
            continue
        k = i - 1                                   # the room we came into `here` from
        while k > 0 and rooms[k - 1] == here:
            k -= 1
        prev = rooms[k - 1] if k > 0 else "R02"
        if dst != prev:
            continue                                # not an exact backtrack: a follower cannot block it
        found = None
        for graph in (mapgraph, merged):
            q = collections.deque([((here, prev), [])])
            seen = {(here, prev)}
            while q and not found:
                (room, came), path = q.popleft()
                if len(path) >= maxlen:
                    continue
                for w, nxt in sorted(graph.get(room, {}).items()):
                    if nxt == came or nxt == room or w in ESCM.SHED_WORDS:
                        continue
                    p2 = path + [w]
                    if nxt == dst:
                        g, *_ = R["run"](cmds[:i], seed)
                        want = R["run"](cmds[:i + 1], seed)[0].loc.n
                        g0 = g.loc.n
                        for x in p2:
                            g.output = ""
                            g.do_command(x.split())
                            if g.yesno_callback:
                                g.do_command(["no"])
                        if g.loc.n == want and not g.is_done and g0 != want:
                            found = p2
                            break
                        continue
                    st = (nxt, room)
                    if st not in seen:
                        seen.add(st)
                        q.append((st, p2))
            if found:
                break
        if found:
            rows[i] = {"i": i, "cmd": c, "from": here, "to": dst, "path": found, "extra": len(found) - 1}
    return rows


def play(R, cmds, seeds, record):
    res = {"beat": 0, "350": 0, "deaths": 0, "arrival": 0, "standing": 0, "other": 0, "beat_seeds": [], "turns350": [],
           "detours": 0, "death_rooms": collections.Counter()}
    for s in range(seeds):
        g, n, out, st = R["run"](cmds, s)
        died = any("GOTTEN YOURSELF KILLED" in c.upper() for c in out)
        sc = g.compute_score()[0]
        res["detours"] += getattr(g, "_detours", 0)
        if died:
            res["deaths"] += 1
            res[getattr(g, "_death_kind", None) or "other"] += 1
            res["death_rooms"][getattr(g, "_death_loc", None)] += 1
        elif sc == 350:
            res["350"] += 1
            res["turns350"].append(g.turns)
            if g.turns < record:
                res["beat"] += 1
                res["beat_seeds"].append(s)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chain")
    ap.add_argument("--record", type=int, required=True)
    ap.add_argument("--seeds", type=int, default=2400)
    ap.add_argument("--leg4-from", type=int, default=None,
                    help="0-based plan index where leg 4 starts (default: from the chain's budget file)")
    a = ap.parse_args()
    replay = ROOT / f"{a.chain}_replay.txt"
    cmds = [l.strip() for l in replay.read_text().splitlines() if l.strip() and not l.startswith("#")]
    l4 = a.leg4_from
    if l4 is None:
        bf = sorted((ROOT / "tools_live/fkt").glob(f"{a.chain}_budget_*.json"))
        legs = json.load(open(bf[-1]))["legs"]
        l4 = legs[2]["last_cmd_index"] + 1
    esc = {r["i"]: r for r in json.load(open(ROOT / f"{a.chain}_escapes.json"))}
    det = detours(cmds)
    print(f"{a.chain}: {len(cmds)} plan commands, leg 4 from index {l4}; {len(esc)} escape rows; "
          f"{len(det)} exact backtracks with a verified detour:")
    for i, r in sorted(det.items()):
        print(f"  #{i} `{r['cmd']}` {r['from']}->{r['to']}  detour {' '.join(r['path'])} (+{r['extra']})"
              + ("  [leg 4]" if i >= l4 else ""))
    policies = [("smart", {}), ("escape2", dict(POLICY="escape", ESC=esc, ESC_MIN=2, ESC_FROM=0)),
                ("escape2-L4", dict(POLICY="escape", ESC=esc, ESC_MIN=2, ESC_FROM=l4)),
                ("detour2", dict(POLICY="detour", DETOUR=det, DET_MIN=2, DET_FROM=0)),
                ("detour2-L4", dict(POLICY="detour", DETOUR=det, DET_MIN=2, DET_FROM=l4)),
                ("detour1-L4", dict(POLICY="detour", DETOUR=det, DET_MIN=1, DET_FROM=l4))]
    out = {"chain": a.chain, "record": a.record, "seeds": a.seeds, "leg4_from": l4,
           "detours": {str(k): v for k, v in det.items()}, "policies": {}}
    base = None
    print(f"\n{'policy':12} {'beat':>5} {'350':>5} {'deaths':>6} {'arrival':>7} {'standing':>8} {'other':>5} "
          f"{'median350':>9} {'+seeds':>6} {'-seeds':>6} {'detours':>7}")
    for name, kw in policies:
        R = lib()
        R["POLICY"] = "smart"
        for k, v in kw.items():
            R[k] = v
        r = play(R, cmds, a.seeds, a.record)
        bs = set(r["beat_seeds"])
        if base is None:
            base = bs
        plus, minus = len(bs - base), len(base - bs)
        t = sorted(r["turns350"])
        med = t[len(t) // 2] if t else None
        print(f"{name:12} {r['beat']:5} {r['350']:5} {r['deaths']:6} {r['arrival']:7} {r['standing']:8} {r['other']:5} "
              f"{str(med):>9} {plus:6} {minus:6} {r['detours']:7}")
        out["policies"][name] = {k: v for k, v in r.items() if k not in ("beat_seeds", "turns350", "death_rooms")}
        out["policies"][name].update(median350=med, plus=plus, minus=minus,
                                     death_rooms=dict(r["death_rooms"].most_common(8)))
    dest = ROOT / "data" / f"dwarf_doctrine_{a.chain}.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=1) + "\n")
    print(f"\nwrote {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
