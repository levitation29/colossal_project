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
  loc 84 (the den's doorstep); the plan's next command is `nw`. If the
  lamp falls to 60 turns (the rest of the run needs <= 55), it turns the
  lamp off and stands still (`look`) until robbed, then `on`: a slow
  pirate otherwise drains the lamp and the player falls into a pit.
  Switches `axe-leave-kill` / `axe-leave-all` / `axe-keep` (no game turn;
  user 2026-12-07): from that point the smart policy leaves the axe where it
  fell after a KILLING throw (leave-kill) or after any throw (leave-all), and
  never picks a left axe up again; with no axe it simply cannot throw.
  `axe-nothrow` (user, 2026-12-07, after runs 27-28 died on missed-throw
  turns): from that point never throw and never pick an axe up -- keep
  to the plan and let a follower trail (a dwarf cannot stab on a turn
  you change rooms); magic words still shed him.
  Special command: `wait-closing` plays `inventory` until ONE clock1 tick is
  left (the plan's next command, `n`, is the last tick: colossal_clock.py).
  `wait-closing N` leaves N ticks instead: the plan's next N commands are
  deep moves/commands that tick (RAtweaked's dead-end wait, 2026-12-07).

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
SRC = pathlib.Path(__file__).resolve().parent / "source" / "python-adventure"
sys.path.insert(0, str(SRC))
from adventure import load_advent_dat
from adventure.game import Game
import importlib.util as _ilu0
_cbs = _ilu0.spec_from_file_location("colossal_branch", pathlib.Path(__file__).resolve().parent / "colossal_branch.py")
CB = _ilu0.module_from_spec(_cbs); _cbs.loader.exec_module(CB)     # the one parser of `branch-delays` lines


# Live words (user, 2026-12-07): Facebook refused to deliver `get diamonds` twice
# (run 29, "Couldn't send"); the game reads only five letters, so `diamo` is the
# same word to the engine. Every command we generate uses the live word.
LIVE_WORDS = {"diamonds": "diamo"}


def live_word(w):
    return LIVE_WORDS.get(w, w)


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
    if c in ("axe-leave-kill", "axe-leave-all", "axe-keep", "axe-nothrow"):   # user 2026-12-07
        return ["AXEMODE " + c[4:]]
    if c == "wait-closing":  # `inventory` (SAFE_WAIT) until ONE clock1 tick is left (see run())
        return ["WAITCLOSING"]
    if c.startswith("wait-closing "):  # leave N clock1 ticks for the plan's next deep commands
        return [f"WAITCLOSING {int(c.split()[1])}"]
    if c == "get all":
        return [f"get {live_word(o.names[0])}" for o in g.objects_here
                if not o.is_fixed and o.names and o.names[0] not in LIQUIDS
                and not o.is_treasure or (o.is_treasure and not o.is_fixed
                and o.names[0] not in LIQUIDS)] or ["look"]
    if c == "drop all":
        return [f"drop {live_word(o.names[0])}" for o in g.inventory] or ["look"]
    if c == "wait":
        return ["WAIT"]
    if c.startswith("branch-delays "):  # T1 (task_todo.md): `branch-delays N | route A | route B`
        return ["BRANCH " + c[len("branch-delays "):]]
    if c == "loot":     # divergence: take every treasure lying here (a robbed den)
        return [f"get {live_word(o.names[0])}" for o in g.objects_here
                if o.is_treasure and not o.is_fixed] or ["look"]
    if c == "bank":     # divergence: drop every treasure carried (at the building)
        return [f"drop {live_word(o.names[0])}" for o in g.inventory if o.is_treasure] or ["look"]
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
        # knife spots = stationary MOTION turns only (the engine runs move_dwarves()
        # only inside move_to). `wait-closing` and `wait` play `inventory` (SAFE_WAIT),
        # which never moves the dwarves: not exposures (knife model fix, 2026-12-07).
        # `bait` paces real moves back and forth, so it stays counted.
        if w[0] in ("water", "pour", "look", "bait"):
            n += 1
        elif w[0] in REVERSE:
            if last and REVERSE[w[0]] == last:
                n += 1
            last = w[0]
        elif w[0] not in ("get", "drop", "take", "fill", "on", "off",
                          "inventory", "wait-closing", "wait", "feed", "unlock", "open", "fee",
                          "fie", "foe", "foo", "throw", "wave", "free"):
            last = None
    return n


LOCS = []     # loc number after each PLANNED command of the last run()
TNF = []      # treasures_not_found after each PLANNED command (closing clock)
TURNS = []    # game turns after each PLANNED command (restart budget, 2026-12-07)
DEATH_I = []  # [1-based plan index of the first death] for the last run(), or []
# POLICY "escape" (colossal_escape.py, colossal_strategy.md §3): when a planned
# command's reply shows >= ESC_MIN dwarves and the escape row for that step
# has >= ESC_EXPO knife spots ahead, walk the row's no-backtrack route to a
# magic word home, wait ESC_WAIT `look` turns there, walk back, then resume.
# Otherwise behave exactly like "smart".
ESC = {}
ESC_MIN, ESC_EXPO, ESC_WAIT = 2, 1, 4
# ESC_FROM / DET_FROM: 0-based plan index from which the escape / detour policies act (e.g. leg 4 only).
# POLICY "detour" (tools_live/theory/th_dwarf_doctrine.py, Kevin 2026-12-09 10:01): when the previous reply showed
# >= DET_MIN dwarves and the planned command is an exact backtrack (a follower would block it and every dwarf in
# the room would throw), walk DETOUR[i]["path"] instead: a verified route to the same room that never steps back
# into the room just left. Otherwise behave exactly like "smart".
ESC_FROM = 0
DETOUR = {}
DET_MIN, DET_FROM = 2, 0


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
        # `kill dragon` -> "with your bare hands?": the bot auto-answers yes, as in the main loop (FKT15:
        # a branch route that kills the dragon); every other question (hints) is declined
        g.do_command(["yes" if words[:2] == ["kill", "dragon"] else "no"])
    out.append(f"> {' '.join(words)}\n{g.output}")
    if show:
        print(f"   (escape) > {' '.join(words)}\n{g.output.strip()}\n")


def _fee_due(g, out, show):
    """The live fee rule (colossal_feeskip.py, colossal_workflow.md §0c3): `foo` is the 3rd command sent after
    `fee`, whatever happened in between. When a dwarf block between them makes the planned `foo` late, say it now;
    the planned `foo` is then skipped (2026-12-08, task TH3)."""
    f = getattr(g, "_fee_at", None)
    if f is not None and not getattr(g, "_foo_done", False) and g.turns - f == 2:
        g._fee_at = None
        g.output = ""
        g.do_command(["foo"])
        out.append(f"> foo\n{g.output}")
        if show:
            print(f"   (fee rule: foo on time) > foo\n{g.output.strip()}\n")
        g._foo_done = True


_BASE_AFTER = {}   # tuple(cmds) -> dwarf-free turns after each planned command (1-based), for BRANCH


def _base_after(cmds):
    key = tuple(cmds)
    if key not in _BASE_AFTER:
        g0, n0, _o, _s = run(cmds, 1, quiet=True)
        _BASE_AFTER[key] = [0] + list(TURNS) + [g0.turns]
    return _BASE_AFTER[key]


def run(cmds, seed, show=False, quiet=False):
    """quiet=True: no dwarves, no pirate, the chest already at the den -- the
    dwarf-free BASELINE that the restart budget measures over-plan against.
    `branch-delays N | A | B` (T1, task_todo.md): play route A if the run has had at most N extra turns
    (over the dwarf-free plan) since the last treasure was first seen, else route B. The dwarf-free
    baseline always takes A."""
    base = None
    if not quiet and any(c.startswith("branch-delays ") for c in cmds):
        base = _base_after(cmds)
    over_seen = None
    g = Game(seed); load_advent_dat(g); g.start()
    out = [g.output]; g.output = ""
    g.do_command(["no"]); out.append(g.output)          # decline instructions
    if quiet:
        g.move_dwarves = g.describe_location
        g.chest.drop(g.rooms[114])
    g._axe_mode = "keep"     # keep | leave-kill | leave-all (plan switches `axe-...`)
    g._axe_left = False      # True once an axe was deliberately left behind
    LOCS.clear()
    TNF.clear()
    TURNS.clear()
    DEATH_I.clear()
    _seen = 0
    for i, c in enumerate(cmds, 1):
        if i > 1:
            LOCS.append(g.loc.n)
            TNF.append(g.treasures_not_found)
            TURNS.append(g.turns)
            if not DEATH_I and any("GOTTEN YOURSELF KILLED" in x.upper() for x in out[_seen:]):
                DEATH_I.append(i - 1)
            _seen = len(out)
        if g.is_done:
            return g, i - 1, out, "ENDED EARLY"
        if base is not None and over_seen is None and g.treasures_not_found == 0 and i > 1:
            over_seen = g.turns - base[i - 1]
        for cc in expand(g, c):
            if cc.startswith("BRANCH "):
                bp = CB.parse("branch-delays " + cc[len("BRANCH "):])
                n_ok, route_a, route_b = bp["n"], bp["A"], bp["B"]
                if quiet or base is None:
                    route, tag = route_a, "A"
                else:
                    delays = (g.turns - base[i - 1]) - (over_seen if over_seen is not None else 0)
                    route, tag = (route_a, "A") if delays <= n_ok else (route_b, "B")
                g._branch = getattr(g, "_branch", []) + [tag]
                for w in route:
                    if g.is_done:
                        break
                    _send(g, w.strip().split(), out, show)
                continue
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
                LAMP_RESERVE = 60   # lamp turns the rest of the run needs (max 55 measured)
                dark = False
                while (not g.chest.rooms and tries < 200 and not g.is_done
                       and g.loc.n in NEXT):
                    g.output = ""
                    if not dark and g.lamp.prop == 1 and g.lamp_turns <= LAMP_RESERVE:
                        g.do_command(["off"]); dark = True       # save the lamp: stand still
                        out.append(f"> off\n{g.output}"); g.output = ""
                    g.do_command(["look"] if dark else [NEXT[g.loc.n]]); tries += 1
                    out.append(f"> bait-loop\n{g.output}")
                    if g.yesno_callback:
                        g.do_command(["no"])
                if dark and not g.is_done:
                    g.output = ""; g.do_command(["on"]); out.append(f"> on\n{g.output}")
                if g.loc.n in (57, 83) and not g.is_done:
                    g.output = ""; g.do_command(["e"]); out.append(f"> e\n{g.output}")
                g._lamp_after_bait = g.lamp_turns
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
                    if POLICY != "flee" and g._axe_mode != "nothrow" and "THREATENING LITTLE DWAR" in o and any(
                            x.names[0] == "axe" for x in g.inventory):
                        g.do_command(["throw", "axe"]); g.do_command(["get", "axe"])
                    if (POLICY != "flee" and g._axe_mode != "nothrow" and "AXE" in o and g.axe.is_at(g.loc)
                            and not g.axe.is_toting and len(g.inventory) < 7):
                        g.do_command(["get", "axe"])
                if g.loc.n == 55 and not g.is_done:
                    g.output = ""; g.do_command(["e"])
                if show:
                    print(f"#{i} > bait  (paced {tries}, robbed={bool(g.chest.rooms)})")
                continue
            if cc == "WAITCLOSING" or cc.startswith("WAITCLOSING "):
                left = int(cc.split()[1]) if " " in cc else 1
                n = 0
                # Stop with ONE tick left (run-23 delta, colossal_clock.py):
                # the plan's next command (`n`, a deep move) is that tick, so
                # closing starts on it and you arrive at Y2 already closing.
                while (not g.is_closing and not g.is_done and n < 200
                       and not (g.treasures_not_found == 0 and g.clock1 <= left)):
                    g.output = ""; g.do_command(["inventory"]); n += 1
                    if g.yesno_callback:
                        g.do_command(["no"])
                out.append(f"> wait-closing x{n}\n{g.output}")
                if show:
                    print(f"#{i} > wait-closing x{n} (closing={g.is_closing})")
                continue
            if cc.startswith("AXEMODE "):         # no game turn: a policy switch
                g._axe_mode = cc.split()[1]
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
            if g._axe_mode != "keep" and (
                    (cc == "drop axe" and not g.axe.is_toting)
                    or (cc == "get axe" and (g.axe.is_toting or not g.axe.is_at(g.loc)))):
                continue                          # IF-AXE step with no axe: skipped, no turn
            if cc == "foo" and getattr(g, "_foo_done", False):
                g._foo_done = False
                continue                          # the fee rule already said `foo` on time (no turn here)
            if cc != "foo":
                _fee_due(g, out, show)
            drow = DETOUR.get(i - 1) if POLICY == "detour" else None
            if (drow and i - 1 >= DET_FROM and not g.is_closing and cc == drow["cmd"]
                    and max(getattr(g, "_last_dw", 0), getattr(g, "_arr_dw", 0)) >= DET_MIN):
                # _arr_dw (I30d, 2026-12-16): the dwarves shown since arriving in this room. Dwarves move only when
                # the player moves, so after `get eggs` / `get oil` / `loot` (reply "OK") the dwarf seen on arrival is
                # still there; the old trigger read only the last reply and never fired after such a command.
                for w in drow["path"]:
                    if g.is_done:
                        break
                    _send(g, w.split(), out, show)
                g._detours = getattr(g, "_detours", 0) + 1
                g._last_dw = _dwarves_in(g.output.upper())
                g._arr_loc, g._arr_dw = g.loc.n, g._last_dw
                continue
            g.output = ""
            g.do_command(cc.split()[:2])
            if cc == "foo":
                g._fee_at = None
            if cc == "fee":
                g._fee_at, g._foo_done = g.turns, False
            if POLICY in ("flee", "fight-resend", "smart", "escape", "detour"):   # escape/detour resend like smart (bug fixed 2026-12-09: they let a blocked move drop)
                for _again in range(3):
                    if g.is_done or DWARF_BLOCK not in g.output.upper():
                        break
                    out.append(f"> {cc}\n{g.output}")
                    if show:
                        print(f"   (blocked, resend) > {cc}\n{g.output.strip()}\n")
                    _fee_due(g, out, show)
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
            if (POLICY != "flee" and g._axe_mode != "nothrow" and "AXE" in o and not cc.startswith("drop")
                    and g.axe.is_at(g.loc) and not g.axe.is_toting
                    and len(g.inventory) < 7 and not g.is_closed
                    and not g._axe_left):
                react.append("get axe")
            nxt = cmds[i].strip().lower() if i < len(cmds) else ""
            g._last_dw = _dwarves_in(o)
            if g.loc.n != getattr(g, "_arr_loc", None): g._arr_loc, g._arr_dw = g.loc.n, g._last_dw
            else: g._arr_dw = max(getattr(g, "_arr_dw", 0), g._last_dw)
            # (plan index, dwarves in the reply, game turns) per command: th_dwarf_doctrine / conditional P(beat) studies
            g._dwtrace = getattr(g, "_dwtrace", []) + [(i - 1, g._last_dw, g.turns)]
            row = ESC.get(i - 1) if POLICY == "escape" and i - 1 >= ESC_FROM else None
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
            if (POLICY != "flee" and g._axe_mode != "nothrow" and "THREATENING LITTLE DWAR" in o
                    and not (POLICY in ("smart", "ev", "escape", "detour") and nxt in SHED_WORDS
                             and g.loc.n >= 15)
                    and not (POLICY == "ev" and g.dwarf_stage >= 3
                             and exposures_ahead(cmds, i) < 2)
                    and any(x.names[0] == "axe" for x in g.inventory)):
                react += ["throw axe", "get axe"]
            last_throw = ""
            for rc in react:
                if g.is_done:
                    break
                if rc == "get axe" and last_throw and (
                        g._axe_mode == "leave-all"
                        or (g._axe_mode == "leave-kill" and "KILLED" in last_throw)):
                    g._axe_left = True               # leave it: no pickup turn
                    continue
                g.output = ""; g.do_command(rc.split())
                if rc == "throw axe":
                    last_throw = g.output.upper()
                out.append(f"> {rc}\n{g.output}")
                if show:
                    print(f"   (react) > {rc}\n{g.output.strip()}\n")
            if show:
                print(f"#{i} > {cc}" + (f"   [{c}]" if cc != c.lower() else "")
                      + f"\n{g.output.strip()}\n")
    TURNS.append(g.turns)
    return g, len(cmds), out, "ok"

ap = argparse.ArgumentParser(); ap.add_argument("file")
ap.add_argument("--seeds", type=int, default=200); ap.add_argument("--show", type=int)
ap.add_argument("--seed-start", type=int, default=0,
                help="first seed (held-out tests: e.g. 2400 with --seeds 2400 plays seeds 2400-4799)")
ap.add_argument("--fight", action="store_true",
                help="old dwarf policy: pick up the axe and throw it at every dwarf")
ap.add_argument("--policy", choices=("flee", "fight", "fight-resend", "smart", "ev", "escape"))
ap.add_argument("--escapes", help="<chain>_escapes.json for --policy escape")
ap.add_argument("--esc-min", type=int, default=2)
ap.add_argument("--esc-expo", type=int, default=1)
ap.add_argument("--esc-wait", type=int, default=4)
ap.add_argument("--restart-budget", default=None, metavar="FILE",
                help="write JSON: per leg, the largest running over-plan (game turns "
                     "past the dwarf-free baseline at the leg's last command) that still "
                     "beat --record, with the beat/seeds table behind it")
ap.add_argument("--record", type=int, default=None,
                help="--restart-budget: the turn count to beat (350 in fewer turns)")
ap.add_argument("--min-p", type=float, default=0.0,
                help="--restart-budget: also require P(beat | over-plan) >= this "
                     "(0 = any value that ever beat the record)")
ap.add_argument("--death-by-cmd", default=None, metavar="FILE",
                help="write JSON: seeds, deaths, and for each death the "
                     "number of plan commands completed when it happened "
                     "(colossal_run_summary.py maps it onto legs)")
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


res = collections.Counter(); scores = []; deaths = 0
BUDGET_ROWS = []         # --restart-budget: (over per leg end or None, beat)
if a.restart_budget:
    if a.record is None:
        sys.exit("--restart-budget needs --record N (the turn count to beat)")
    import importlib.util as _ilu
    _sp = _ilu.spec_from_file_location("wc", SRC.parent.parent / "colossal_walkthrough_chain.py")
    _wc = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_wc)
    # a `branch-delays N | A | B` line is ONE plan command; the leg tracer reads route A in its place
    _tc, _map = [], []          # traced command index -> plan command index
    for _i, _c in enumerate(cmds):
        for _w in CB.expand([_c], "A"):
            _tc.append(_w); _map.append(_i)
    _legs, _rest = _wc.split_legs(_wc.trace(_tc))
    LEG_END = []
    _t = -1
    for _L in _legs:
        _t += len(_L)
        LEG_END.append(_map[_t])
    run(cmds, 0, quiet=True)
    BASE = list(TURNS)
    # NX2 (2026-12-09): the over-plan, and so every restart limit, assumes the dwarf-free baseline is the same on
    # every seed. A route that leaves Witt's End by trying exits (a 5% draw), or takes another random move, breaks
    # that (Wheeler's walkthrough: 355-426 dwarf-free over 30 seeds; best simulated game 359 < seed-0 baseline 362).
    _bt = sorted({run(cmds, _s, quiet=True)[0].turns for _s in range(10)})
    BASE_RANDOM = _bt if len(_bt) > 1 else None
    if BASE_RANDOM:
        print(f"WARNING: the dwarf-free baseline differs between seeds ({_bt[0]}-{_bt[-1]} over 10 seeds): the route "
              "takes a random move (Witt's End exits?); over-plan and restart limits are NOT reliable for it")
death_at = []            # --death-by-cmd: plan commands completed at each death
SEED_ROWS = []           # --restart-budget: per-seed leg-end turns (T8)
fails = collections.Counter()
for s in range(a.seed_start, a.seed_start + a.seeds):
    g, n, out, st = run(cmds, s)
    sc = g.compute_score()[0]
    ff, k, seen = first_fail(out)
    if any("GOTTEN YOURSELF KILLED" in c.upper() for c in out):
        deaths += 1
        death_at.append(n)
    tag = ("after " + "+".join(x for x in seen if x in ("death", "robbed"))
           if any(x in ("death", "robbed") for x in seen) else "clean")
    fails[(ff, tag)] += 1
    scores.append((sc, g.turns, s, n, st, any("GOTTEN YOURSELF KILLED" in c.upper() for c in out)))
    if a.restart_budget:
        _died = any("GOTTEN YOURSELF KILLED" in c.upper() for c in out)
        _dead_at = DEATH_I[0] if DEATH_I else None          # 1-based plan index
        _ov = []
        for _e in LEG_END:
            # a leg end counts only if reached ALIVE: under Rule 53 a death is a
            # restart, so a later leg of a dead seed is never played
            _alive = _died is False or (_dead_at is not None and _e + 1 < _dead_at)
            _ov.append(TURNS[_e] - BASE[_e] if _e < len(TURNS) and _alive else None)
        BUDGET_ROWS.append((_ov, sc == 350 and g.turns < a.record and not _died))
        # per seed, for attempt costs without a second simulation (colossal_fkt.py cost, T8):
        # game turns at each leg end reached alive, the turn of death, the final turns and score
        _ends = [TURNS[_e] if _e < len(TURNS) and (_died is False or (_dead_at is not None and _e + 1 < _dead_at))
                 else None for _e in LEG_END]
        _death_t = (TURNS[_dead_at - 1] if _dead_at and _dead_at - 1 < len(TURNS) else g.turns) if _died else None
        SEED_ROWS.append([s, _ends, _death_t, g.turns, sc])
scores.sort(reverse=True)
full = [x for x in scores if x[0] == 350]
print(f"seeds {a.seeds}: 350/350 in {len(full)}; best {scores[0][:3]}; worst {scores[-1][:5]}")
dist = collections.Counter(x[0] for x in scores)
print("score distribution:", sorted(dist.items(), reverse=True)[:12])
print("turns at 350:", sorted(set(x[1] for x in full))[:10])
_t350 = sorted(x[1] for x in full)
print(f"deaths: {deaths}/{a.seeds}; median turns at 350: "
      f"{_t350[len(_t350) // 2] if _t350 else '-'}")
print("first failing command (seeds) — 'clean' = no death or robbery before it:")
for (ff, tag), n in fails.most_common(15):
    print(f"  {n:4}  {ff!s:32} {tag}")
if a.restart_budget:
    import json as _jb
    legs_out = []
    for k in range(len(LEG_END)):
        tab = collections.defaultdict(lambda: [0, 0])
        for ov, win in BUDGET_ROWS:
            if ov[k] is not None:
                tab[ov[k]][0] += 1; tab[ov[k]][1] += win
        ok = [v for v, (nn, w) in tab.items() if w and w / nn >= a.min_p]
        legs_out.append({"leg": k + 1, "last_cmd_index": LEG_END[k],
                         "base_turns": BASE[LEG_END[k]],
                         "budget": max(ok) if ok else None,
                         "table": {str(v): {"seeds": nn, "beat": w} for v, (nn, w) in sorted(tab.items())}})
    _beat = sum(w for _o, w in BUDGET_ROWS)
    pathlib.Path(a.restart_budget).write_text(_jb.dumps(
        {"file": a.file, "seeds": a.seeds, "policy": POLICY, "record": a.record,
         "min_p": a.min_p, "beat": _beat, "legs": legs_out,
         "base_at_leg_end": [BASE[e] for e in LEG_END],
         "baseline_random": BASE_RANDOM,
         "seed_rows": SEED_ROWS}, indent=1) + "\n")
    print(f"restart budget ({_beat} of {a.seeds} seeds beat {a.record}): "
          + ", ".join(f"leg {L['leg']} <= {L['budget']}" for L in legs_out)
          + f"  -> {a.restart_budget}")
if a.death_by_cmd:
    import json as _jd
    pathlib.Path(a.death_by_cmd).write_text(_jd.dumps(
        {"file": a.file, "seeds": a.seeds, "policy": POLICY, "deaths": deaths,
         "death_at": death_at, "reached_350": len(full),
         "median_turns_350": _t350[len(_t350) // 2] if _t350 else None,
         "min_turns_350": _t350[0] if _t350 else None,
         "turns_350": _t350,
         # per seed (same-seed comparison, fkt_tweak_workflow.md X5/T7): [seed, score, turns, died]
         "per_seed": sorted([[x[2], x[0], x[1], bool(x[5])] for x in scores])}) + "\n")
