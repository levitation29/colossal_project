#!/usr/bin/env python3
"""Clock-aware, dwarf-free evaluator for a chain replay (fkt_tweak_workflow.md §5 step 1).

    python3 -I colossal_clock_eval.py REPLAY.txt [--trace]

Plays the replay in the quiet game (no dwarves, no pirate, chest pre-placed in
the den, as colossal_walkthrough_chain.trace does) and reports:
  turns            game turns at the end (g.turns), the live count
  score            compute_score() at the end (must be 350)
  last_seen        command index (1-based) and command where treasures_not_found hit 0
  deep_after       deep-cave turns between that point and the closing tick
  wait_inv         `inventory` turns spent by `wait-closing`
  carried_at_close treasures still carried when the cave started closing (must be none)
  unbanked         treasures not at the building at the end
Specials: bait-loop (one `e` if at 57/83), loot (get every treasure here),
bank (drop every treasure carried), wait-closing (`inventory` until the next
deep turn is the closing tick), wait (`inventory` until closed), axe-* (no turn).

ENFORCES: fkt_tweak_workflow.md §5 step 1 (projected totals come from playing the chain
with the closing clock exact, never from leg counts plus a fixed endgame).
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "source" / "python-adventure"))
from adventure import load_advent_dat  # noqa: E402
from adventure.game import Game  # noqa: E402

LIVE = {"diamonds": "diamo"}


def quiet():
    g = Game(1)
    load_advent_dat(g)
    g.start()
    g.do_command(["no"])
    g.move_dwarves = g.describe_location
    g.chest.drop(g.rooms[114])
    return g


def is_deep(g):
    return g.loc.n >= 15 and g.loc.n != 33


def read_cmds(path):
    """Commands of a replay file. Axe lines (`get/drop/throw axe`) are skipped ONLY when the
    file declares `axe-nothrow` (the live no-throw chain never sends them); other chains keep them."""
    lines = [x.strip() for x in pathlib.Path(path).read_text().splitlines()]
    import importlib.util as _u
    _s = _u.spec_from_file_location("colossal_branch", pathlib.Path(__file__).resolve().parent / "colossal_branch.py")
    _cb = _u.module_from_spec(_s); _s.loader.exec_module(_cb)
    lines = _cb.expand(lines, "A")        # a `branch-delays` line: dwarf-free tools read route A
    nothrow = "axe-nothrow" in lines
    out = []
    for s in lines:
        if not s or s.startswith("#") or s.startswith("axe-"):
            continue
        if nothrow and s in ("get axe", "drop axe", "throw axe"):
            continue
        out.append(s)
    return out


def evaluate(cmds, show=False):
    g = quiet()
    r = {"last_seen": None, "deep_after": 0, "wait_inv": 0, "carried_at_close": None,
         "errors": []}
    seen_all = False

    def do(words, label):
        nonlocal seen_all
        t0, deep0 = g.turns, is_deep(g)
        g.do_command(words)
        if g.yesno_callback:   # NX1 (2026-12-09): like the bot and colossal_replay, "yes" only to kill dragon's
            g.do_command(["yes"] if words[:2] == ["kill", "dragon"] else ["no"])   # question; decline hints
        if g.is_dead:
            r["errors"].append(f"died at {label}")
        if not seen_all and g.treasures_not_found == 0:
            seen_all = True
            r["last_seen"] = label
        elif seen_all and not g.is_closing and g.turns > t0 and deep0:
            r["deep_after"] += 1            # a tick: this turn began in the deep cave
        if g.is_closing and r["carried_at_close"] is None:
            r["carried_at_close"] = [o.names[0] for o in g.inventory if o.is_treasure]
        if show:
            print(f"{g.turns:4d} {label:24s} loc {g.loc.n:3d} unseen {g.treasures_not_found:2d} "
                  f"clock1 {g.clock1:3d}")

    for i, c in enumerate(cmds, 1):
        lab = f"{i}:{c}"
        if c == "bait-loop":
            if g.loc.n in (57, 83):
                do(["e"], lab)
        elif c == "loot":
            for o in list(g.objects_here):
                if o.is_treasure and not o.is_fixed:
                    do(["get", LIVE.get(o.names[0], o.names[0])], lab)
        elif c == "bank":
            for o in list(g.inventory):
                if o.is_treasure:
                    do(["drop", LIVE.get(o.names[0], o.names[0])], lab)
        elif c == "wait-closing":
            if g.treasures_not_found:
                r["errors"].append(f"{lab}: wait-closing with {g.treasures_not_found} treasures unseen "
                                   "(the clock never starts)")
                break
            n = 0
            while g.clock1 > 1 and n < 200:
                do(["inventory"], lab)
                n += 1
            r["wait_inv"] += n
        elif c == "bait":                    # the planner's pirate-bait step: the chest is already placed here
            pass
        elif c == "bait":                    # NX1: the planner's pirate-bait step; dwarf-free the chest is already
            pass                             # placed, so (as colossal_replay's BAIT) it is done at once, no turn
        elif c == "wait":
            n = 0
            while not g.is_closed and n < 100:
                do(["inventory"], lab)
                n += 1
        else:
            do(c.split(), lab)
        if g.is_dead:
            break
    score, _mx = g.compute_score()
    r["turns"] = g.turns
    r["score"] = score
    r["unbanked"] = [t.names[0] for t in g.treasures
                     if not (t.rooms and t.rooms[0].n == 3 and t.prop == 0)]
    r["closed"] = g.is_closed
    return r


def main(argv):
    if not argv:
        sys.exit(__doc__)
    r = evaluate(read_cmds(argv[0]), show="--trace" in argv)
    for k in ("turns", "score", "last_seen", "deep_after", "wait_inv", "carried_at_close",
              "unbanked", "closed", "errors"):
        print(f"{k}: {r[k]}")


if __name__ == "__main__":
    main(sys.argv[1:])
