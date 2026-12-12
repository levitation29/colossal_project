"""colossal_replay.py — replay a command list in the REAL game engine.

WHAT IT IS FOR
  Validating a route that does not come from our planner (an outside
  walkthrough, a hand-written idea, a planner plan to stress-test) against
  the game the bot actually runs: Brandon Rhodes' python-adventure port in
  source/python-adventure. colossal_route.py --score can only judge edges on
  OUR map; this runs the real rules (carry limit with liquids, draws,
  dwarves, pirate, closing, scoring) over many random seeds.
  First used cycle 7 on David A. Wheeler's 350-point walkthrough
  (reference/wheeler_350_walkthrough.txt): as written, 0/100 seeds;
  port-adapted (reference/wheeler_350_port_adapted.txt), about 20% reach
  350, in 364+ turns.

USAGE
  python3 -I colossal_replay.py FILE --seeds 300   # statistics over seeds 0..299
  python3 -I colossal_replay.py FILE --show 19     # one full transcript

  FILE: one command per line; lines starting with # are comments.
  Special command: `wait` plays a no-op until the cave closes (moving off
  Y2 first, because the closing clock does not tick at Y2 in this port).
  Special command: `bait` paces R92 `w` / loc 55 `e` until the pirate has
  robbed (the chest is placed), max 200 turns, and ends at R92; with the
  lamp OFF it stands still with `look` instead (no fall risk, no lamp burn)
  (pirate_bait_leg_workflow.md). The planner writes `look` at R92 for it.
  Special command: `bait-loop` paces the maze 3-cycle R92 `n` -> loc 83
  `e` -> loc 84 `n` -> R92 until robbed, never standing still and never
  backtracking (a follower can neither block nor stab a player who moved
  to a new room: game.py `dwarf.room is dwarf.old_room`), then walks to
  loc 84 (the den's doorstep); the plan's next command is `nw`.
  Special command: `wait-closing` plays `inventory` until ONE clock1 tick is
  left (the plan's next command, `n`, is the last tick: colossal_clock.py).

OUTPUT (statistics mode)
  - how many seeds reach 350/350, the best and worst (score, turns, seed);
  - the score distribution and the turn counts of the 350 runs;
  - the FIRST failing command per seed ("WHAT?", "I SEE NO", "CAN'T
    CARRY", "NO WAY TO GO" ...), tagged `clean`, or `after death` /
    `after robbed` when a dwarf kill or the pirate came first. A `clean`
    failure is a ROUTE bug to fix; the others are randomness.

DIALECT LAYER (expand())
  The port reads only two words and has no `get all`. Translations:
  - REWRITE: phrase -> port verb (pour water -> water plant, give eggs ->
    throw eggs, open clam with trident -> open clam, nugget -> gold, ...);
  - LOC_REWRITE: (port loc, cmd) -> certain command where the walkthrough's
    direction is a DRAW here (HMK sw 35% -> `secret`; Swiss Cheese nw 50% ->
    `oriental`);
  - Witt's End (loc 108): `w` never works; it becomes a draw loop of `e`
    until the Anteroom (each way is 5%);
  - get all / drop all expand to one get/drop per object (liquids skipped).

REACTIONS (after each command), as the walkthrough author instructs
  - a yes/no question that is not the dragon's is answered `no` (hints
    cost points); the dragon's is answered `yes`, as the Messenger bot does
    by itself (run 10, T0826), so a planner list with a bare `kill dragon`
    replays as played live;
  - POLICY "smart" (the default since 2026-12-06, colossal_strategy.md §2):
    pick up a thrown axe; after a planned command whose reply shows a
    threatening dwarf, ONE `throw axe`, `get axe`, then on with the plan —
    except when the next planned command is `plugh`/`xyzzy` from loc >= 15,
    which drops every follower for free; a move answered "A LITTLE DWARF
    WITH A BIG KNIFE BLOCKS YOUR WAY" is sent again (up to 3 times).
    Measured on chain 165943Z, 200 seeds: smart 101 at 350, fight-resend
    100, fight 95, flee 63 (never throwing lets followers pile up and every
    stationary motion turn — water plant, look, a block — draws a knife
    from each).
  - `--policy flee|fight|fight-resend|smart`; `--fight` = the old policy.

ENFORCES: none — offline validation in the engine; never touches the bot

Deterministic per seed: Game(seed) fixes every random draw, so a seed that
reaches 350 does so on every run (the test suite relies on seed 4).
"""
import sys, pathlib, argparse, collections
SRC = pathlib.Path(__file__).resolve().parents[2] / "source" / "python-adventure"   # repo-relative (publishable)
sys.path.insert(0, str(SRC))
from adventure import load_advent_dat
from adventure.game import Game

REWRITE = {"unlock grate with keys": "unlock grate", "light lamp": "on",
           "pour water on plant": "water plant",
           "pour water on beanstalk": "water plant",
           "give eggs": "throw eggs", "give food to bear": "feed bear",
           "unlock chain with keys": "unlock chain",
           "open clam with trident": "open clam", "get nugget": "get gold",
           "drop nugget": "drop gold", "climb beanstalk": "climb"}
# Location-dependent rewrites: (port loc, command) -> port command.
LOC_REWRITE = {(19, "sw"): "secret", (66, "nw"): "oriental"}   # sw is a 35% draw here; secret is certain
LIQUIDS = {"water", "oil"}
SAFE_WAIT = "inventory"   # ticks the clocks, never re-describes the room (no dark-pit roll)


def expand(g, c):
    """Translate one walkthrough command into the port's dialect."""
    c = c.lower().strip()
    if c == "bait":          # planner's pirate-bait step (pirate_bait_leg_workflow.md)
        return ["BAIT"]
    if c == "bait-loop":     # RAtweaked: pace the no-backtrack maze cycle (2026-12-07)
        return ["BAITLOOP"]
    if c == "wait-closing":  # look until the closing message (clock1 hits 0)
        return ["WAITCLOSING"]
    if c == "get all":
        return [f"get {o.names[0]}" for o in g.objects_here
                if not o.is_fixed and o.names and o.names[0] not in LIQUIDS
                and not o.is_treasure or (o.is_treasure and not o.is_fixed
                and o.names[0] not in LIQUIDS)] or ["look"]
    if c == "drop all":
        return [f"drop {o.names[0]}" for o in g.inventory] or ["look"]
    if c == "wait":
        return ["WAIT"]
    if c == "loot":     # divergence: take every treasure lying here (a robbed den)
        return [f"get {o.names[0]}" for o in g.objects_here
                if o.is_treasure and not o.is_fixed] or ["look"]
    if c == "bank":     # divergence: drop every treasure carried (at the building)
        return [f"drop {o.names[0]}" for o in g.inventory if o.is_treasure] or ["look"]
    if g.loc.n == 108 and c == "w":      # Witt's End: west never works here;
        return ["DRAW e 106"]             # any other way is a 5% draw to 106
    if g.loc.n == 108 and c in ("n", "e", "s", "ne", "se", "sw", "nw", "u", "d"):
        return [f"DRAW {c} 106"]          # a walkthrough's "repeat n until you get out"
    c = LOC_REWRITE.get((g.loc.n, c), c)
    return [REWRITE.get(c, c)]


POLICY = "smart"
# a magic word to the building drops every follower (loc < 15), so a dwarf
# met just before one costs nothing and is not worth a throw
SHED_WORDS = ("plugh", "xyzzy")
DWARF_BLOCK = "A LITTLE DWARF WITH A BIG KNIFE BLOCKS YOUR WAY"


REVERSE = {"n": "s", "s": "n", "e": "w", "w": "e", "u": "d", "d": "u",
           "ne": "sw", "sw": "ne", "nw": "se", "se": "nw"}


def exposures_ahead(cmds, i):
    """Knife exposures a follower would get from planned command i on, until
    the next magic word home: water/pour/look turns and exact compass
    backtracks (source rules, colossal_strategy.md §2). Approximate: a
    named-room move is never counted as a backtrack."""
    n, last = 0, None
    for c in cmds[i:]:
        w = c.strip().lower().split()
        if not w:
            continue
        if w[0] in SHED_WORDS:
            break
        if w[0] in ("water", "pour", "look", "wait-closing", "wait", "bait"):
            n += 1
        elif w[0] in REVERSE:
            if last and REVERSE[w[0]] == last:
                n += 1
            last = w[0]
        elif w[0] not in ("get", "drop", "take", "fill", "on", "off",
                          "inventory", "feed", "unlock", "open", "fee",
                          "fie", "foe", "foo", "throw", "wave", "free"):
            last = None
    return n


LOCS = []     # loc number after each PLANNED command of the last run()
TNF = []      # treasures_not_found after each PLANNED command (closing clock)
# POLICY "escape" (colossal_escape.py, colossal_strategy.md §3): when a planned
# command's reply shows >= ESC_MIN dwarves and the escape row for that step
# has >= ESC_EXPO knife spots ahead, walk the row's no-backtrack route to a
# magic word home, wait ESC_WAIT `look` turns there, walk back, then resume.
# Otherwise behave exactly like "smart".
ESC = {}
ESC_MIN, ESC_EXPO, ESC_WAIT = 2, 1, 4


def _dwarves_in(o):
    import re as _re
    m = _re.search(r"THERE ARE (\d+) THREATENING LITTLE DWARVES", o)
    return int(m.group(1)) if m else (1 if "THREATENING LITTLE DWARF" in o else 0)


def _send(g, words, out, show):
    """One command, resending a dwarf-blocked move up to 3 times."""
    g.output = ""
    g.do_command(words)
    for _ in range(3):
        if g.is_done or DWARF_BLOCK not in g.output.upper():
            break
        g.output = ""
        g.do_command(words)
    if g.yesno_callback:
        g.do_command(["no"])
    out.append(f"> {' '.join(words)}\n{g.output}")
    if show:
        print(f"   (escape) > {' '.join(words)}\n{g.output.strip()}\n")


def run(cmds, seed, show=False):
    g = Game(seed); load_advent_dat(g); g.start()
    out = [g.output]; g.output = ""
    g.do_command(["no"]); out.append(g.output)          # decline instructions
    turns_at = []
    LOCS.clear()
    TNF.clear()
    for i, c in enumerate(cmds, 1):
        if i > 1:
            LOCS.append(g.loc.n)
            TNF.append(g.treasures_not_found)
        if g.is_done:
            return g, i - 1, out, "ENDED EARLY"
        for cc in expand(g, c):
            if g.is_done:
                break
            if cc.startswith("DRAW "):
                _, d, want = cc.split()
                tries = 0
                while g.loc.n != int(want) and tries < 300 and not g.is_done:
                    g.output = ""; g.do_command([d]); tries += 1
                    if g.yesno_callback:
                        g.do_command(["no"])
                out.append(f"> {c} (draw {d} x{tries})\n{g.output}")
                if show:
                    print(f"#{i} > {d} x{tries} until loc {want}   [{c}]")
                continue
            if cc == "BAITLOOP":                  # 3-cycle R92 -> 83 -> 84 -> R92
                tries = 0
                NEXT = {57: "n", 83: "e", 84: "n"}
                while (not g.chest.rooms and tries < 200 and not g.is_done
                       and g.loc.n in NEXT):
                    g.output = ""; g.do_command([NEXT[g.loc.n]]); tries += 1
                    out.append(f"> bait-loop\n{g.output}")
                    if g.yesno_callback:
                        g.do_command(["no"])
                if g.loc.n in (57, 83) and not g.is_done:
                    g.output = ""; g.do_command(["e"]); out.append(f"> e\n{g.output}")
                if show:
                    print(f"#{i} > bait-loop  (paced {tries}, robbed={bool(g.chest.rooms)}, at {g.loc.n})")
                continue
            if cc == "BAIT":                      # pace R92<->loc 55 until robbed
                tries = 0
                dark = not (g.lamp.is_toting and g.lamp.prop == 1)
                following = False   # a dwarf in the room follows and blocks exact backtracks
                while (not g.chest.rooms and tries < 200 and not g.is_done
                       and g.loc.n in (57, 55)):
                    # lamp off: stand still (moving in the dark can kill);
                    # lamp on: pace R92 <-> loc 55
                    g.output = ""
                    g.do_command(["look"] if (dark or following) else
                                 ["w" if g.loc.n == 57 else "e"])
                    tries += 1
                    out.append(f"> bait-pace\n{g.output}")
                    if g.yesno_callback:
                        g.do_command(["no"])
                    o = g.output.upper()
                    following = "THREATENING LITTLE DWAR" in o or "BLOCKS YOUR WAY" in o
                    if POLICY != "flee" and "THREATENING LITTLE DWAR" in o and any(
                            x.names[0] == "axe" for x in g.inventory):
                        g.do_command(["throw", "axe"]); g.do_command(["get", "axe"])
                    if (POLICY != "flee" and "AXE" in o and g.axe.is_at(g.loc)
                            and not g.axe.is_toting and len(g.inventory) < 7):
                        g.do_command(["get", "axe"])
                if g.loc.n == 55 and not g.is_done:
                    g.output = ""; g.do_command(["e"])
                if show:
                    print(f"#{i} > bait  (paced {tries}, robbed={bool(g.chest.rooms)})")
                continue
            if cc == "WAITCLOSING":
                n = 0
                # Stop with ONE tick left (run-23 delta, colossal_clock.py):
                # the plan's next command (`n`, a deep move) is that tick, so
                # closing starts on it and you arrive at Y2 already closing.
                while (not g.is_closing and not g.is_done and n < 200
                       and not (g.treasures_not_found == 0 and g.clock1 == 1)):
                    g.output = ""; g.do_command(["inventory"]); n += 1
                    if g.yesno_callback:
                        g.do_command(["no"])
                out.append(f"> wait-closing x{n}\n{g.output}")
                if show:
                    print(f"#{i} > wait-closing x{n} (closing={g.is_closing})")
                continue
            if cc == "WAIT":                      # until the cave closes
                if g.loc.n == 33:                 # clock1 never ticks at Y2
                    g.output = ""; g.do_command(["s"])
                for _ in range(200):
                    if g.is_closed or g.is_done:
                        break
                    g.output = ""; g.do_command(SAFE_WAIT.split())
                    if g.yesno_callback:
                        g.do_command(["no"])
                if show:
                    print(f"#{i} > wait  (closed={g.is_closed}, turns={g.turns})")
                continue
            g.output = ""
            g.do_command(cc.split()[:2])
            if POLICY in ("flee", "fight-resend", "smart"):
                for _again in range(3):
                    if g.is_done or DWARF_BLOCK not in g.output.upper():
                        break
                    out.append(f"> {cc}\n{g.output}")
                    if show:
                        print(f"   (blocked, resend) > {cc}\n{g.output.strip()}\n")
                    g.output = ""
                    g.do_command(cc.split()[:2])
            if "?" in g.output.strip().splitlines()[-1:][0] if g.output.strip() else False:
                pass
            out.append(f"> {cc}\n{g.output}")
            react = []
            if g.yesno_callback and cc == "kill dragon":
                react.append("yes")       # the bot auto-answers it (run 10, T0826)
            elif g.yesno_callback:
                react.append("no")        # decline hints (they cost points)
            o = g.output.upper()
            if (POLICY != "flee" and "AXE" in o and not cc.startswith("drop")
                    and g.axe.is_at(g.loc) and not g.axe.is_toting
                    and len(g.inventory) < 7 and not g.is_closed):
                react.append("get axe")
            nxt = cmds[i].strip().lower() if i < len(cmds) else ""
            row = ESC.get(i - 1) if POLICY == "escape" else None
            if (row and not g.is_closing and _dwarves_in(o) >= ESC_MIN
                    and row["exposures"] >= ESC_EXPO):
                for w in row["out"]:
                    if g.is_done:
                        break
                    _send(g, w.split(), out, show)
                for _ in range(ESC_WAIT):
                    if g.is_done:
                        break
                    _send(g, ["look"], out, show)
                for w in row["back"]:
                    if g.is_done:
                        break
                    _send(g, w.split(), out, show)
                o = ""                       # no throw: the escape replaced it
            if (POLICY != "flee" and "THREATENING LITTLE DWAR" in o
                    and not (POLICY in ("smart", "ev") and nxt in SHED_WORDS
                             and g.loc.n >= 15)
                    and not (POLICY == "ev" and g.dwarf_stage >= 3
                             and exposures_ahead(cmds, i) < 2)
                    and any(x.names[0] == "axe" for x in g.inventory)):
                react += ["throw axe", "get axe"]
            for rc in react:
                if g.is_done:
                    break
                g.output = ""; g.do_command(rc.split())
                out.append(f"> {rc}\n{g.output}")
                if show:
                    print(f"   (react) > {rc}\n{g.output.strip()}\n")
            if show:
                print(f"#{i} > {cc}" + (f"   [{c}]" if cc != c.lower() else "")
                      + f"\n{g.output.strip()}\n")
    return g, len(cmds), out, "ok"

ap = argparse.ArgumentParser(); ap.add_argument("file")
ap.add_argument("--seeds", type=int, default=200); ap.add_argument("--show", type=int)
ap.add_argument("--fight", action="store_true",
                help="old dwarf policy: pick up the axe and throw it at every dwarf")
ap.add_argument("--policy", choices=("flee", "fight", "fight-resend", "smart", "ev", "escape"))
ap.add_argument("--escapes", help="<chain>_escapes.json for --policy escape")
ap.add_argument("--esc-min", type=int, default=2)
ap.add_argument("--esc-expo", type=int, default=1)
ap.add_argument("--esc-wait", type=int, default=4)
a = ap.parse_args()
if a.fight:
    POLICY = "fight"
if a.policy:
    POLICY = a.policy
if a.escapes:
    import json as _json
    ESC = {r["i"]: r for r in _json.load(open(a.escapes))}
ESC_MIN, ESC_EXPO, ESC_WAIT = a.esc_min, a.esc_expo, a.esc_wait
cmds = [l.strip() for l in open(a.file) if l.strip() and not l.startswith("#")]
if a.show is not None:
    g, n, out, st = run(cmds, a.show, show=True)
    print("score", g.compute_score(), "turns", g.turns, st); sys.exit()
BAD = ("WHAT?", "DON'T KNOW THAT WORD", "CAN'T CARRY", "NO WAY TO GO",
       "I SEE NO", "AREN'T CARRYING")
EVENTS = {"death": "GOTTEN YOURSELF KILLED", "robbed": "I'LL JUST TAKE ALL THIS BOOTY",
          "rustle": "FAINT RUSTLING", "closed": "THE CAVE IS NOW CLOSED"}


def first_fail(out):
    seen = []
    for k, chunk in enumerate(out):
        for ev, txt in EVENTS.items():
            if txt in chunk and ev not in seen:
                seen.append(ev)
        if chunk.startswith("> ") and any(b in chunk.replace("WITH WHAT?  YOUR BARE HANDS?", "") for b in BAD):
            return chunk.splitlines()[0][2:], k, list(seen)
    return None, None, seen


import collections as _c
kind=_c.Counter(); phase=_c.Counter(); n_d=0
TRE=None
for s_ in range(a.seeds):
    g, n, out, st = run(cmds, s_)
    lastcmd=None
    for chunk in out:
        if chunk.startswith("> "):
            lastcmd=chunk.splitlines()[0][2:]
    if not any("GOTTEN YOURSELF KILLED" in c.upper() for c in out): continue
    lastcmd=None
    for chunk in out:
        if chunk.startswith("> "): lastcmd=chunk.splitlines()[0][2:]
        if "GOTTEN YOURSELF KILLED" in chunk.upper(): break
    n_d+=1
    k=lastcmd.split()[0] if lastcmd else None
    kind['throw' if k=='throw' else ('bait' if k and k.startswith('bait') else 'other:'+str(lastcmd))]+=1
    banked=sum(1 for o in g.objects.values() if getattr(o,'is_treasure',False) and o.is_at(g.rooms[3]))
    phase[banked]+=1
print("deaths",n_d,"/",a.seeds)
print("by kind", kind.most_common(12))
print("by treasures already banked at death", sorted(phase.items()))
