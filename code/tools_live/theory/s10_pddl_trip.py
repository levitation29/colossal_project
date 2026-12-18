#!/usr/bin/env python3
"""S10 (shorter_run_plan_12_17_26.md): one trip of a plan as a PDDL task, for an off-the-shelf optimal planner.

    python3 -I tools_live/theory/s10_pddl_trip.py CHAIN FROM TO OUTDIR [--objs a,b,c]
    python3 -I tools_live/theory/s10_pddl_trip.py --check CHAIN FROM PLANFILE [--objs a,b,c]

--clock: the closing clock's cost instead of plain turns. Every command costs 1 until every treasure has been seen;
after that a command issued in the deep cave (room 15+, not Y2) costs 0 and uses one of the 29 ticks the clock
allows before the cave closes (the 30th starts the close, after which the building cannot be reached), and any
other command costs 1. The cost is then (dwarf-free finish - 54) for the window, the quantity the whole game's
length depends on (222 plan §3: finish = T_bank + 54 - D).

FROM/TO are 1-based plan steps: the trip is commands FROM+1 .. TO; the start state is the dwarf-free replay
(colossal_replay.run, quiet=True) after FROM commands. Goal = the state after TO on the modelled facts: where the
player is, which modelled objects are carried or where they lie, the vase unbroken.

Built from the game's own data, not from our errand catalog: every room's travel table, read in the engine's order
(first allowed entry wins), for every word of the room's table. Conditions on MODELLED objects (carrying, carrying
or here) become preconditions: each (room, word) is evaluated in the engine's logic under every assignment of the
literals it reads, and one action is emitted per assignment that moves the player. Conditions on other objects
(prop!=, carrying, here) are read from the start state and stay fixed (no other object is touched in the trip).

Left out on purpose, each a restriction (the planner can only be pessimistic against the engine, never optimistic):
- a move whose outcome depends on a '%' entry (random exits) is not offered;
- no move out of a dark room without the lit lamp carried or lying there (the engine's 35% pit fall);
- dropping the vase anywhere but the soft room or a room where the pillow lies (it breaks);
- only the modelled objects can be taken or dropped; the troll bridge (action 303) is not modelled.
Every command costs 1 (the turn counter). --check replays a planner's plan in the real engine from FROM.
"""
import itertools, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C

DEFAULT_OBJS = "lamp,emerald,vase,pillow,silver"
CAP = 7


def start(chain, k):
    E = C.engine(); cmds = C.plan(chain)
    g = E["run"](cmds[:k], 0, quiet=True)[0]
    return E, cmds, g


def oname(g, x):
    """Travel conditions name objects by number (e.g. 59 = emerald): our key for it."""
    return g.objects[x].names[0] if isinstance(x, int) else x


def literals_for(g, room, entries, objs):
    """Modelled literals the evaluation of these entries may read."""
    lits = set()
    for m in entries:
        c = m.condition
        if c[0] in ("carrying", "carrying_or_in_room_with"): c = (c[0], oname(g, c[1])) + tuple(c[2:])
        if c[0] in ("carrying", "carrying_or_in_room_with") and c[1] in objs:
            lits.add(("carried", c[1]))
            if c[0] == "carrying_or_in_room_with":
                lits.add(("at", c[1], room.n))
        if m.action == 301:
            lits |= {("carried", o) for o in objs}
        if m.action == 302:
            lits.add(("carried", "emerald"))
    return lits


def evaluate(g, room, word, A, objs, depth=0):
    """Engine logic of do_motion for `word` in `room` under assignment A (dict literal->bool).
    Returns (dest_room_n, effects) or None (no move) or 'nondet'."""
    def truth(c):
        if c[0] is None or c[0] == "not_dwarf": return True
        if c[0] == "%": return True if c[1] >= 100 else ("nondet" if c[1] > 0 else False)
        o = oname(g, c[1])
        if c[0] == "carrying":
            return A[("carried", o)] if o in objs else g.objects[o].is_toting
        if c[0] == "carrying_or_in_room_with":
            if o in objs: return A[("carried", o)] or A.get(("at", o, room.n), False)
            ob = g.objects[c[1]]; return ob.is_toting or room in ob.rooms
        if c[0] == "prop!=":
            return g.objects[o].prop != c[2]
        raise ValueError(c)
    eff = []
    for m in room.travel_table:
        if not (m.is_forced or word in m.verbs): continue
        t = truth(m.condition)
        if t == "nondet": return "nondet"
        if not t: continue
        a = m.action
        if hasattr(a, "travel_table"):                     # a Room
            if a.is_forced and depth < 5:
                r = evaluate(g, a, None, A, objs, depth + 1)
                if r is None or r == "nondet": return r
                return (r[0], eff + r[1])
            return (a.n, eff)
        if a == 301:
            inv = [o for o in objs if A[("carried", o)]] + [o.names[0] for o in g.inventory
                                                             if o.names[0] not in objs]
            if inv and inv != ["emerald"]: return None
            return (99 if room.n == 100 else 100, eff)
        if a == 302:
            if not A[("carried", "emerald")]: return None      # engine: only reached when carrying it
            A2 = dict(A); A2[("carried", "emerald")] = False; A2[("at", "emerald", room.n)] = True
            r = evaluate(g, room, word, A2, objs, depth + 1)
            if r is None or r == "nondet": return r
            return (r[0], [("drop", "emerald", room.n)] + r[1])
        return None                                        # a Message, the troll (303): no move
    return None


def build(chain, k_from, k_to, outdir, objs, clock=False):
    E, cmds, g = start(chain, k_from)
    _, _, g2 = start(chain, k_to)
    rooms = sorted(g.rooms)
    dark = {n for n in rooms if not g.rooms[n].is_light}
    acts = []; nondet = 0
    for n in rooms:
        room = g.rooms[n]
        byn = {}
        for m in room.travel_table:
            for v in m.verbs: byn.setdefault(v.n, v)
        for w in byn.values():
            entries = [m for m in room.travel_table if m.is_forced or w in m.verbs]
            lits = sorted(literals_for(g, room, entries, objs))
            if n in dark:
                lits = sorted(set(lits) | {("carried", "lamp"), ("at", "lamp", n)})
            def res(A):
                if any(A.get(("carried", o)) and A.get(("at", o, n)) for o in objs): return "impossible"
                if n in dark and not (A[("carried", "lamp")] or A[("at", "lamp", n)]): return "forbidden"
                r = evaluate(g, room, w, A, objs)
                if r is None or (r != "nondet" and r[0] == n): return "nomove"
                return r if r == "nondet" else (r[0], tuple(r[1]))
            def cube_result(cube):
                free = [l for l in lits if l not in cube]; out = set()
                for vals in itertools.product([False, True], repeat=len(free)):
                    A = dict(cube); A.update(zip(free, vals)); r = res(A)
                    if r != "impossible": out.add(r)
                return out
            done = set()
            for vals in itertools.product([False, True], repeat=len(lits)):
                A = dict(zip(lits, vals)); r = res(A)
                if r == "nondet": nondet += 1; break
                if r in ("impossible", "forbidden", "nomove"): continue
                cube = dict(A)
                for l in lits:                       # greedy: drop literals the outcome does not depend on
                    c2 = {k: v for k, v in cube.items() if k != l}
                    if cube_result(c2) == {r}: cube = c2
                key = (tuple(sorted(cube.items())), r)
                if key in done: continue
                done.add(key); acts.append((n, w, cube, r[0], list(r[1])))
    # PDDL: actions as specs (name, params, pre, eff, src), src = a room number or "?r"
    specs = []
    for i, (n, w, A, d, eff) in enumerate(acts):
        pre = [f"(in r{n})"]
        for l, v in sorted(A.items()):
            if l[0] == "carried": pre.append(f"(carried {l[1]})" if v else f"(free {l[1]})")
            elif v: pre.append(f"(at {l[1]} r{l[2]})")
            else: raise SystemExit(f"needs a negated location {l} in room {n}: not encodable without blow-up")
        e = [f"(not (in r{n}))", f"(in r{d})"]
        params = []
        for (_, o, rr) in eff:
            e += [f"(not (carried {o}))", f"(free {o})", f"(at {o} r{rr})"]
        if eff:
            params = ["?c0", "?c1"]; pre += ["(count ?c1)", "(succ ?c0 ?c1)"]
            e += ["(not (count ?c1))", "(count ?c0)"]
        specs.append((f"mv{i}_r{n}_{re.sub('[^a-z0-9]', '_', w.text)}_r{d}", params, pre, e, n, d))
    specs.append(("get", ["?o", "?r", "?a", "?b"], ["(in ?r)", "(at ?o ?r)", "(count ?a)", "(succ ?a ?b)"],
                  ["(not (at ?o ?r))", "(carried ?o)", "(not (free ?o))", "(not (count ?a))", "(count ?b)"], "?r", None))
    specs.append(("drop", ["?o", "?r", "?a", "?b"], ["(in ?r)", "(carried ?o)", "(count ?b)", "(succ ?a ?b)",
                  "(not (= ?o vase))"], ["(not (carried ?o))", "(free ?o)", "(at ?o ?r)", "(not (count ?b))",
                  "(count ?a)"], "?r", None))
    specs.append(("drop-vase-soft", ["?a", "?b"], ["(in r96)", "(carried vase)", "(count ?b)", "(succ ?a ?b)"],
                  ["(not (carried vase))", "(free vase)", "(at vase r96)", "(not (count ?b))", "(count ?a)"], 96, None))
    specs.append(("drop-vase-pillow", ["?r", "?a", "?b"], ["(in ?r)", "(carried vase)", "(at pillow ?r)",
                  "(count ?b)", "(succ ?a ?b)"], ["(not (carried vase))", "(free vase)", "(at vase ?r)",
                  "(not (count ?b))", "(count ?a)"], "?r", None))
    unseen = [o for o in objs if g.objects[o].prop < 0] if clock else []
    deep = [n for n in rooms if n >= 15 and n != 33]
    TYPES = {"?c0": "num", "?c1": "num", "?a": "num", "?b": "num", "?o": "obj", "?r": "room", "?t0": "tnum", "?t1": "tnum"}

    def emit(name, params, pre, eff, cost):
        ps = " ".join(f"{x} - {TYPES[x]}" for x in params)
        c = f" (increase (total-cost) {cost})" if cost else ""
        return (f" (:action {name} :parameters ({ps}) :precondition (and {' '.join(pre)})"
                f" :effect (and {' '.join(eff)}{c}))")
    P = ["(define (domain cave) (:requirements :strips :typing :action-costs :equality)",
         " (:types room obj num tnum)",
         f" (:constants {' '.join('r%d' % n for n in rooms)} - room {' '.join(objs)} - obj"
         f" {' '.join('n%d' % i for i in range(CAP + 1))} - num"
         f" {' '.join('t%d' % i for i in range(30))} - tnum)",
         " (:predicates (in ?r - room) (at ?o - obj ?r - room) (carried ?o - obj) (count ?n - num)"
         " (succ ?a ?b - num) (free ?o - obj) (seen ?o - obj) (notseen ?o - obj) (deep ?r - room)"
         " (shallow ?r - room) (tick ?t - tnum) (tsucc ?a ?b - tnum))",
         " (:functions (total-cost) - number)"]
    for (name, params, pre, eff, src, dest) in specs:
        if not unseen:
            P.append(emit(name, params, pre, eff, 1)); continue
        if name == "get": pre = pre + ["(seen ?o)"]
        # sighting: an unseen treasure lies (from the start) in the destination room
        sight = [o for o in unseen if dest is not None and any(r.n == dest for r in g.objects[o].rooms)]
        variants = [(pre, eff)]
        if sight:
            add = sum(([f"(not (notseen {o}))", f"(seen {o})"] for o in sight), [])
            if dest not in dark: variants = [(pre, eff + add)]
            elif "(carried lamp)" in pre: variants = [(pre, eff + add)]
            else: variants = [(pre + ["(carried lamp)"], eff + add)]   # no dark entry without the lamp in hand
        for k, (pv, ev) in enumerate(variants):
            for o in unseen:                                            # before the last sighting: every turn costs
                P.append(emit(f"{name}-pre-{o}", params, pv + [f"(notseen {o})"], ev, 1))
            post = pv + [f"(seen {o})" for o in unseen]
            if src == "?r":
                P.append(emit(f"{name}-post-deep", params + ["?t0", "?t1"], post + ["(deep ?r)", "(tick ?t0)",
                              "(tsucc ?t0 ?t1)"], ev + ["(not (tick ?t0))", "(tick ?t1)"], 0))
                P.append(emit(f"{name}-post-shallow", params, post + ["(shallow ?r)"], ev, 1))
            elif src in deep:
                P.append(emit(f"{name}-post", params + ["?t0", "?t1"], post + ["(tick ?t0)", "(tsucc ?t0 ?t1)"],
                              ev + ["(not (tick ?t0))", "(tick ?t1)"], 0))
            else:
                P.append(emit(f"{name}-post", params, post, ev, 1))
    P.append(")")
    dom = "\n".join(P)
    # problem
    other = sum(1 for o in g.inventory if o.names[0] not in objs)
    carried0 = [o for o in objs if g.objects[o].is_toting]
    init = [f"(in r{g.loc.n})", f"(count n{other + len(carried0)})", "(= (total-cost) 0)"]
    init += [f"(succ n{i} n{i + 1})" for i in range(CAP)]
    if clock:
        init += ["(tick t0)"] + [f"(tsucc t{i} t{i + 1})" for i in range(29)]
        init += [f"({'deep' if (n >= 15 and n != 33) else 'shallow'} r{n})" for n in rooms]
        init += [f"(seen {o})" if g.objects[o].prop >= 0 else f"(notseen {o})" for o in objs]
    for o in objs:
        ob = g.objects[o]
        if ob.is_toting: init.append(f"(carried {o})")
        else: init += [f"(free {o})"] + [f"(at {o} r{r.n})" for r in ob.rooms]
    goal = [f"(in r{g2.loc.n})"]
    for o in objs:
        ob = g2.objects[o]
        goal.append(f"(carried {o})" if ob.is_toting else " ".join(f"(at {o} r{r.n})" for r in ob.rooms))
    assert g2.objects["vase"].prop == 0, "vase broken at TO"
    prob = (f"(define (problem trip) (:domain cave)\n"
            f" (:init {' '.join(init)})\n (:goal (and {' '.join(goal)}))\n (:metric minimize (total-cost)))\n")
    out = pathlib.Path(outdir); out.mkdir(parents=True, exist_ok=True)
    (out / "domain.pddl").write_text(dom + "\n"); (out / "problem.pddl").write_text(prob)
    print(f"trip: commands {k_from + 1}..{k_to} = {k_to - k_from} in the plan; start room {g.loc.n}, "
          f"end room {g2.loc.n}; move actions {len(acts)}; (room, word) pairs left out as random: {nondet}")
    print(f"wrote {out}/domain.pddl, problem.pddl")


def check(chain, k_from, planfile, objs):
    E, cmds, g = start(chain, k_from)
    steps = []
    for line in pathlib.Path(planfile).read_text().splitlines():
        line = line.strip().strip("()")
        if not line or line.startswith(";"): continue
        p = line.split(); p[0] = re.sub(r"-(pre-.*|post.*)$", "", p[0])
        if p[0].startswith("mv"):
            w = re.match(r"mv\d+_r\d+_(.+)_r\d+$", p[0]).group(1); steps.append(w)
        elif p[0] == "get": steps.append(f"get {p[1]}")
        else: steps.append(f"drop {p[1] if p[0] == 'drop' else 'vase'}")
    t0 = g.turns
    for s in steps:
        g.do_command(s.split());
    print(f"{len(steps)} commands replayed in the engine: room {g.loc.n}, turns used {g.turns - t0}")
    for o in objs:
        ob = g.objects[o]; print(f"  {o}: {'carried' if ob.is_toting else [r.n for r in ob.rooms]} prop {ob.prop}")
    print("  dead" if g.is_dead else "  alive")
    print("commands:", "; ".join(steps))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): print(__doc__); sys.exit(0)
    objs = (a[a.index("--objs") + 1] if "--objs" in a else DEFAULT_OBJS).split(",")
    if a[0] == "--check": check(a[1], int(a[2]), a[3], objs)
    else: build(a[0], int(a[1]), int(a[2]), a[3], objs, clock="--clock" in a)
