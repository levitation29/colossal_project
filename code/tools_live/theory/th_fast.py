"""Fast search layer over the REAL dwarf-free engine (T1/T1a, fkt_theory_research_workflow.md).

The engine is python-adventure itself (no reimplementation, so no rule can be got wrong); speed comes from
snapshot/restore of only the mutable state instead of copy.deepcopy (about 8 ms -> tens of microseconds).

  quiet_game(cmds, k)   the dwarf-free game after the first k plan commands (colossal_replay.run, quiet=True)
  snap(g) / restore(g, s) / restore_light(g, s)   restore_light when the fingerprint did not change
  fp(g)                 fingerprint of everything that decides the future except clocks, lamp life and dice
  step(g, command)      one command (answers the dragon question yes, any other question no); returns turns used
  actions(g, verbs)     commands worth trying here: every exit in the room's travel table, the action verbs of all
                        chains, get/drop of things present

self-test:  python3 -I tools_live/theory/th_fast.py     (after a restore the same commands give the same
            fingerprints and turn counts; reply TEXT may differ: long or short room description)
"""
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C

STATIC = {"rooms", "vocabulary", "objects", "messages", "class_messages", "hints", "magic_messages", "object_list",
          "move_dwarves", "random_generator", "dwarves", "pirate", "chest_room"}
DIRS = ["n", "s", "e", "w", "ne", "nw", "se", "sw", "u", "d"]
SPECIAL = ("axe-", "bait", "wait", "loot", "bank", "branch-delays", "get all", "drop all")


def quiet_game(cmds, k):
    g, _n, _out, _st = C.engine()["run"](cmds[:k], 1, quiet=True)
    _NSTATIC[0] = sum(1 for x in vars(g) if x in STATIC)
    return g


def snap(g):
    """Everything a command can change that matters to the search. Rooms are left out on purpose: their only
    mutable field is times_described, which picks the long or short room text and nothing else (game.py 345).
    Dwarves and the pirate do not move in the dwarf-free game, but are saved so the layer stays exact if a
    caller turns them on."""
    return ({k: v for k, v in vars(g).items() if k not in STATIC},
            [(o, o.prop, tuple(o.rooms), o.is_toting, o.contents, o.is_fixed) for o in g.object_list],   # is_fixed: the game
            # sets it when the vase breaks (bug until 23:45 2026-12-08: not saved, so one branch's broken vase stayed fixed)
            [(h, h.turn_counter, h.used) for h in g.hints.values()],
            g.random_generator.getstate(), list(g.dwarves),
            [(d, d.room, d.old_room, d.has_seen_adventurer) for d in g.dwarves + [g.pirate]])


def restore_light(g, s):
    """Undo a command that left the fingerprint unchanged (most tried commands do nothing): only the counters,
    the dice and the hint counters can differ, so the objects are not touched."""
    scal = s[0]; d = vars(g)
    if len(d) - _NSTATIC[0] != len(scal):
        for k in [k for k in d if k not in STATIC and k not in scal]: del d[k]
    d.update(scal)
    for h, tc, used in s[2]: h.turn_counter = tc; h.used = used
    g.random_generator.setstate(s[3])


def restore(g, s):
    restore_light(g, s)
    for o, prop, rm, tot, cont, fixed in s[1]:
        if o.is_fixed != fixed: o.is_fixed = fixed
        if o.prop != prop: o.prop = prop
        if o.is_toting != tot: o.is_toting = tot
        if o.contents is not cont: o.contents = cont
        if tuple(o.rooms) != rm: o.rooms[:] = rm
    if g.dwarves != s[4]: g.dwarves[:] = s[4]
    for x, room, old, seen in s[5]: x.room, x.old_room, x.has_seen_adventurer = room, old, seen


_NSTATIC = [0]


def fp(g):
    return (g.loc.n, g.is_closing, g.is_closed, g.panic, g.treasures_not_found, getattr(g, "is_dead", False),
            _fee(g), g.is_done,
            tuple((o.prop, tuple(r.n for r in o.rooms), o.is_toting, o.contents.n if o.contents is not None else 0)
                  for o in g.object_list))


def _fee(g):
    """Progress of fee/fie/foe/foo: the words must come on consecutive turns (game.py i_fee: foobar = turn of `fee`)."""
    f = getattr(g, "foobar", None)
    if f is None or f < 0: return 9
    d = g.turns - f
    return d if 0 <= d <= 3 else 9


def step(g, c):
    t = g.turns; g.output = ""
    g.do_command(c.split())
    if g.yesno_callback: g.do_command(["yes" if c == "kill dragon" else "no"])
    return g.turns - t


SHORT = {"north": "n", "south": "s", "east": "e", "west": "w", "up": "u", "down": "d",
         "upwar": "u", "downw": "d", "above": "u", "ascen": "u", "desce": "d"}


def exits(g):
    """One word per entry of this room's travel table (every way the game itself knows out of here), draws
    excluded. Replaces a fixed list of ten directions: nothing is missed (magic words, named passages) and
    nothing is wasted on walls."""
    out = []
    for m in g.loc.travel_table:
        if m.is_forced or not m.verbs or (m.condition and m.condition[0] == "%"): continue
        w = m.verbs[0].text.lower(); w = SHORT.get(w, w)
        if w not in out: out.append(w)
    return out


def actions(g, verbs):
    out = exits(g) + [v for v in verbs]
    for o in g.object_list:
        if not o.names or o.is_fixed: continue
        w = C.engine()["live_word"](o.names[0])
        if o.is_toting: out.append("drop " + w)
        elif g.loc in o.rooms: out.append("get " + w)
    return out


_MOVES = None


def verbs_of(cmds=None):
    """Action verbs (not moves, not plain get/drop) used by ANY chain in the project: the search may borrow a
    trick from another plan. Moves come from the room's own travel table (exits)."""
    global _MOVES
    E = C.engine()
    if _MOVES is None:
        g = quiet_game(["e"], 0)
        _MOVES = {SHORT.get(v.text.lower(), v.text.lower()) for r in g.rooms.values() for m in r.travel_table for v in m.verbs}
        _MOVES |= {v.text.lower() for r in g.rooms.values() for m in r.travel_table for v in m.verbs} | set(DIRS)
    out = []
    files = sorted(C.ROOT.glob("*_replay.txt"))
    lists = [cmds or []] + [[l.strip() for l in f.read_text().splitlines() if l.strip() and not l.startswith("#")] for f in files]
    for L in lists:
        for c in L:
            c = c.lower()
            if c.startswith(SPECIAL): continue
            w = E["REWRITE"].get(c, c)
            if w in _MOVES or w.startswith(("get ", "drop ", "take ")) or w in out or " | " in w: continue
            out.append(w)
    return out


if __name__ == "__main__":
    cmds = C.plan(sys.argv[1] if len(sys.argv) > 1 else "FKT12emeraldLast"); rng = random.Random(3); bad = 0; n = 0
    V = verbs_of(cmds)
    for k in range(5, len(cmds) - 12, 9):
        g = quiet_game(cmds, k); s = snap(g); f0 = fp(g)
        seq = [rng.choice(actions(g, V)) for _ in range(6)]
        r1 = []
        for c in seq: step(g, c); r1.append((fp(g), g.turns))
        restore(g, s)
        if fp(g) != f0: bad += 1
        for c in actions(g, V):                       # the light path: every command that leaves the fingerprint alone
            t0 = g.turns; step(g, c)
            if fp(g) == f0:
                restore_light(g, s)
                if g.turns != t0 or fp(g) != f0: bad += 1
            else: restore(g, s)
        r2 = []
        for c in seq: step(g, c); r2.append((fp(g), g.turns))
        restore(g, s); n += 1
        if r1 != r2: bad += 1
    print(f"th_fast self-test: {n} states x 6 random commands, {bad} mismatches; {len(V)} verbs: {V}")
    sys.exit(1 if bad else 0)
