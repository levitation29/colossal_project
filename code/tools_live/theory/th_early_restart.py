#!/usr/bin/env python3
"""Certain-block early restart (Kevin 2026-12-09 11:42, after game 72): measure a restart rule that looks ahead.

    python3 -I tools_live/theory/th_early_restart.py FKT25fromFKT18t17DragonBeforeVase --record 226 [--seeds 2400]

Game 72 (run 71's second game) went over leg 3's limit on a block that was CERTAIN several commands earlier: two
dwarves were following when it entered the pirate's den, a dead end, so leaving it (`se`, an exact backtrack) had to
be blocked. A dwarf that has seen you moves with you each motion turn, and move_to() refuses a move into the room
a following dwarf just came from (game.py move_to: `dwarf.old_room is newloc`); a non-motion turn (`get`, `drop`)
does not move dwarves, so the block still waits after them. Every exact backtrack ahead, before the next trip home
(a room with loc < 15 drops every follower), therefore costs +1 turn for sure while a dwarf follows.

Rule ER ("early restart"): after a planned command whose reply shows a dwarf that was ALSO shown after the previous
motion command (so it is a follower, not a first sighting), count
    certain = exact backtracks ahead in this leg, before the next magic word home or the leg's end
and restart if  over-plan now + certain + (leg 3: the robbery's re-pickup still to come) > the leg's limit.
The current page rule (PL2, Rule 53b) only looks one move ahead, and stops at a loot row (see the review note).

This tool replays every seed once with the CURRENT doctrine (no axe, resend blocks), and for each seed finds
  - where the current lookahead restarts (over + pending robbery > limit, checked after each command), a death, or
    the end of the game;
  - where rule ER would restart.
It reports how many record games ER would have thrown away (must be 0 for a "certain" rule), how many commands it
saves per attempt, and the attempts and commands per record. Restarting never changes a game's turns: only the
time (commands sent) per record.

ENFORCES: none -- offline simulation. Writes data/early_restart_<chain>.json.
"""
import argparse
import collections
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SHED = ("plugh", "xyzzy")
REVERSE = {"n": "s", "s": "n", "e": "w", "w": "e", "u": "d", "d": "u",
           "ne": "sw", "sw": "ne", "nw": "se", "se": "nw"}


def _load(path, name):
    sp = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chain")
    ap.add_argument("--record", type=int, required=True)
    ap.add_argument("--seeds", type=int, default=2400)
    ap.add_argument("--seed-start", type=int, default=0, help="held-out test: limits stay those of the budget file")
    ap.add_argument("--only", default="", help="comma list of seeds to replay and print (debug)")
    ap.add_argument("--limits", default="", help="override the budget file's limits, e.g. 0,0,2,3 (imagined review i8: 0/0/2/3 under the full policy); writes *_lim<L>.json and does not touch the attempt-ends file")
    a = ap.parse_args()
    ESCM = _load(ROOT / "colossal_escape.py", "colossal_escape")
    DD = _load(HERE / "th_dwarf_doctrine.py", "th_dwarf_doctrine")
    cmds = [l.strip() for l in (ROOT / f"{a.chain}_replay.txt").read_text().splitlines()
            if l.strip() and not l.startswith("#")]
    bud = json.loads(sorted((ROOT / "tools_live/fkt").glob(f"{a.chain}_budget_{a.record}.json"))[-1].read_text())
    ends = [L["last_cmd_index"] for L in bud["legs"]]              # 0-based plan index of each leg's LAST command
    lims = [int(x) for x in a.limits.split(",")] if a.limits else [L["budget"] for L in bud["legs"]]
    loot = next(i for i, c in enumerate(cmds) if c == "loot")      # 0-based
    # rooms after each planned command (engine, a seed that reaches 350) -> exact backtracks
    cr, merged, r2loc, nodwarf, mapgraph = ESCM.world()
    rooms, _seed = ESCM.engine_rooms(cmds, r2loc)
    back = set()
    for i in range(1, len(cmds)):
        if rooms[i] == rooms[i - 1]:
            continue
        k = i - 1
        while k > 0 and rooms[k - 1] == rooms[i - 1]:
            k -= 1
        prev = rooms[k - 1] if k > 0 else None
        # certain only if nothing between the move INTO this room and the backtrack moved the dwarves: a stationary
        # MOTION turn (`pour water`, `water plant`, `look`, `throw axe`, the bait loop) runs move_dwarves(), which
        # sets a follower's old_room to this room, so the backtrack is then NOT blocked (seeds 206 and 287 of the
        # first run: `u` out of the West Pit after `pour water` went through with dwarves following)
        between = [c.lower() for c in cmds[k:i]]
        stirred = any(c.startswith(("pour", "water", "look", "throw", "bait")) for c in between)
        if prev and rooms[i] == prev and cmds[i].lower() in REVERSE and not stirred:
            back.add(i)
    shed_at = [i for i, c in enumerate(cmds) if c.lower() in SHED]

    def leg_of(i):                                                  # i 0-based plan index
        for L, e in enumerate(ends):
            if i <= e:
                return L
        return None

    def certain_ahead(i):
        L = leg_of(i)
        if L is None:
            return 0
        stop = min([s for s in shed_at if s > i] + [ends[L] + 1])
        return sum(1 for j in back if i + 1 <= j < stop)

    R = DD.lib()
    R["POLICY"] = "smart"
    R["run"](cmds, 0, quiet=True)
    base = list(R["TURNS"])                                         # base[i] = dwarf-free turns after plan cmd i+1
    rows = []
    for s in ([int(x) for x in a.only.split(",")] if a.only else range(a.seed_start, a.seed_start + a.seeds)):
        g, n, out, st = R["run"](cmds, s)
        died = any("GOTTEN YOURSELF KILLED" in c.upper() for c in out)
        beat = (not died) and g.compute_score()[0] == 350 and g.turns < a.record
        tr = getattr(g, "_dwtrace", [])                             # (plan index, dwarves in reply, turns)
        cur_at = er_at = pour_at = l1_at = None
        prev_dw = 0
        for (i, nd, t) in tr:
            L = leg_of(i)
            if L is None or i >= len(base):
                break
            over = t - base[i]
            extra = 1 if (L == 2 and i < loot) else 0
            if cur_at is None and over + extra > lims[L]:
                cur_at = (i, t)
            follower = nd >= 1 and prev_dw >= 1
            if er_at is None and follower and over + extra + certain_ahead(i) > lims[L]:
                er_at = (i, t)
            if l1_at is None and L == 0 and nd >= 2:                 # leg-1 rule (§4b): 2+ dwarves in leg 1
                l1_at = (i, t)
            if pour_at is None and nd >= 1 and i + 1 < len(cmds) and cmds[i + 1].lower() == "pour water":
                pour_at = (i, t)                                     # pour rule (R81-8, §4d): a dwarf before a pour
            if cmds[i].lower() in REVERSE or cmds[i].lower() in SHED or cmds[i].lower() in (
                    "plover", "slab", "bedquilt", "pit", "debris", "reservoir", "barren", "fork", "shell",
                    "oriental", "climb", "cross", "crawl"):
                prev_dw = nd                                        # remember the last MOTION reply only
            if cur_at and er_at and pour_at:
                break
        rows.append({"trace": tr, "seed": s, "beat": beat, "died": died, "turns": g.turns,
                     "cur": cur_at, "er": er_at, "pour": pour_at, "l1": l1_at, "dead_t": (getattr(g, "_death_turn", None) if died else None)})

    if a.only:
        for r in rows:
            print("seed", r["seed"], "beat", r["beat"], "turns", r["turns"], "cur", r["cur"], "er", r["er"])
            i0 = r["er"][0] if r["er"] else 0
            for (i, nd, t) in r["trace"]:
                if i0 - 3 <= i <= i0 + 25:
                    print(f"   {i:3d} {cmds[i]:12} dw={nd} t={t} over={t - base[i] if i < len(base) else None}"
                          f" ahead={certain_ahead(i)}{' BACK' if i in back else ''}")
        return

    def end_turn(r, rule, extra=()):
        """Game turns played before this attempt ends under a policy: the restart point, a death, or the finish.
        extra: more rules by name ("l1" leg-1 rule, "pour" pour rule)."""
        pts = [x[1] for x in ([r["cur"]] + ([r["er"]] if rule else []) + [r[k] for k in extra]) if x]
        if r["died"] and r["dead_t"]:
            pts.append(r["dead_t"])
        return min(pts) if pts else r["turns"]

    # T3c (2026-12-10): where each simulated attempt ends under the full live policy (limits + rule ER + leg-1 rule,
    # + the pour rule against 225 or less), for th_calibrate_policy.py --live-policy
    _ex = ("l1",) + (("pour",) if a.record <= 225 else ())
    (HERE / "data").mkdir(exist_ok=True)
    if not a.limits: (HERE / "data" / f"attempt_ends_{a.chain}_vs{a.record}_s{a.seed_start}.json").write_text(json.dumps(
        {str(r["seed"]): end_turn(r, True, _ex) for r in rows}) + "\n")
    beats = [r for r in rows if r["beat"]]
    lost = [r["seed"] for r in beats if r["er"] and (not r["cur"] or r["er"][1] < r["turns"])]
    fired = [r for r in rows if r["er"] and (not r["cur"] or r["er"][1] < r["cur"][1])
             and not (r["died"] and r["dead_t"] and r["dead_t"] <= r["er"][1])]
    t_cur = sum(end_turn(r, False) for r in rows)
    t_er = sum(end_turn(r, True) for r in rows)
    nb = len(beats) or 1
    t_live = sum(end_turn(r, True, ("l1",)) for r in rows)              # the page's rules before R81-8
    t_all = sum(end_turn(r, True, ("l1", "pour")) for r in rows)        # ... plus the pour rule
    lost_all = [r["seed"] for r in beats if any(r[k] and r[k][1] < r["turns"] for k in ("er", "l1", "pour"))]
    res = {"chain": a.chain, "record": a.record, "seeds": a.seeds, "beat": len(beats),
           "turns_per_record_limits_er_leg1": round(t_live / nb), "turns_per_record_with_pour_rule": round(t_all / nb),
           "records_lost_by_er_leg1_pour": lost_all,
           "pour_rule_set": sum(1 for r in rows if r["pour"]), "pour_rule_first": sum(1 for r in rows if r["pour"] and end_turn(r, True, ("l1", "pour")) < end_turn(r, True, ("l1",))),
           "exact_backtracks": sorted(back), "loot_index": loot,
           "seed_start": a.seed_start,
           "er_fires_earlier": len(fired), "records_lost": lost,
           "records_lost_by_limits": [r["seed"] for r in beats if r["cur"]],
           "turns_per_attempt_current": round(t_cur / len(rows), 1), "turns_per_attempt_er": round(t_er / len(rows), 1),
           "turns_per_record_current": round(t_cur / nb), "turns_per_record_er": round(t_er / nb),
           "saved_when_fired_mean": round(sum((end_turn(r, False) - end_turn(r, True)) for r in fired) / (len(fired) or 1), 1),
           "fired_by_leg": dict(collections.Counter(leg_of(r["er"][0]) + 1 for r in fired))}
    # records KEPT under each policy (a record is kept if no rule ends the attempt before it finishes) and turns per kept record
    def _pol(rule, extra=()):
        kept = sum(1 for r in beats if end_turn(r, rule, extra) >= r["turns"])
        tt = sum(end_turn(r, rule, extra) for r in rows)
        return {"records_kept": kept, "turns_per_record": round(tt / (kept or 1)), "turns_per_attempt": round(tt / len(rows), 1)}
    res["limits"] = lims
    res["policies"] = {"limits_only (stop at first turn over)": _pol(False), "limits+ER": _pol(True), "limits+ER+leg1": _pol(True, ("l1",))}
    for k, v in res.items():
        if k != "exact_backtracks":
            print(f"{k:28} {v}")
    print("exact backtracks (0-based plan index):", ", ".join(f"{i}:{cmds[i]}" for i in sorted(back)))
    _vs = "" if a.record == 226 else f"_vs{a.record}"     # R81-1: the 226 files keep their names; other records get a suffix
    _lt = f"_lim{''.join(map(str, lims))}" if a.limits else ""
    dest = ROOT / "data" / (f"early_restart_{a.chain}{_vs}{_lt}.json" if not a.seed_start
                            else f"early_restart_{a.chain}{_vs}{_lt}_heldout{a.seed_start}.json")
    dest.write_text(json.dumps(res, indent=1) + "\n")
    print("wrote", dest.relative_to(ROOT))


if __name__ == "__main__":
    sys.exit(main())
