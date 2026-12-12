#!/usr/bin/env python3
"""CDT-aware errand search (X1 = T1 + T2; plan: CDT_aware_planner_update.md).

    python3 -I colossal_cdt_search.py extract CHAIN ...     # errand catalog from hand chains -> colossal_cdt_errands.json
    python3 -I colossal_cdt_search.py baseline              # Phase 0: tools_live/fkt/cdt/baseline.json
    python3 -I colossal_cdt_search.py check                 # realise the hand orders: RAtweaked <= 242, FKT07 <= 233
    python3 -I colossal_cdt_search.py pack CHAIN            # T2: what could move after the last first sighting, and the gain
    python3 -I colossal_cdt_search.py leg CHAIN K           # exact best order of trip K (Held-Karp, then the engine)
    python3 -I colossal_cdt_search.py search --from CHAIN --minutes 9 [--seed N] [--resume RUN]
    python3 -I colossal_cdt_search.py show RUN              # best candidates of a run (and their command files)
    python3 -I colossal_cdt_search.py rerank RUN [--files F ...] [--seeds 400] [--record 239]
                                                            # rank kept candidates by the SIMULATOR (seeds beating the record)

WHY (2026-12-07). The closing countdown (CDT, game.py clock1) gives 29 deep turns of work after the
last first sighting; RAtweaked waited 25 of them, FKT07 (233) found by hand that fetching the eggs
after the den fills them. The graph planner (colossal_route.py) cannot find such moves: its routes
are ~48 turns longer than the hand routes and it scores the endgame as a fixed wait. This tool
searches ERRAND orders instead, with state-aware BFS paths between errands (reproducing the hand
routes) and every candidate scored exactly by colossal_clock_eval (the 241 error came from adding
leg counts).

Model. An ERRAND is a maximal run of non-moving commands played in the engine (`get gold`, `free
bird`+`drop cage`, `toss eggs`+`cross`, ...), split per command at home (room 3); two merges keep
what must stay together: the lamp-drop run (`drop lamp` ... `get lamp`, the plover squeeze) and the
den (`bait-loop` then `loot`). A pure move (location changes, nothing else does except a first
sighting) is never part of an errand: the realiser re-walks it by BFS. A TRIP is a list of errands
followed by the banking drops at home; the endgame (plugh, s, wait-closing, ...) is fixed.
`needs` are measured in the engine (extract): an errand needs another when taking away the object
that errand gave (carried-object ablation) or undoing the gate it opened (prop undo) changes what
the errand does or makes its room unreachable.

Rules enforced before scoring (plan §6.3): the robbery rule -- the trip that visits the den must
arrive at the bait room 57 carrying at least one treasure (the dwarf-free game pre-places the chest;
live it exists only after a robbery); and `bait-loop` stays in the den errand. Everything else
(350, carry limit, squeeze, lamp, deaths) is judged by the engine.

Logs: every evaluated candidate -> tools_live/fkt/cdt/run<k>.jsonl (append-only). This tool never
saves a chain and never writes tools_live/fkt/attempts.jsonl: saving is `colossal_fkt.py save`, after review.

ENFORCES: CDT_aware_planner_update.md §6.3 (robbery rule: a den trip must carry a treasure to the
bait room 57) and fkt_tweak_workflow.md §0 rule 6 (totals are played with the clock exact, never added).
"""
import argparse
import collections
import importlib.util
import json
import pathlib
import random
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
CATALOG = HERE / "colossal_cdt_errands.json"
CDT = HERE / "tools_live" / "fkt" / "cdt"
HOME, BAIT, DEN = 3, 57, 114
BASE = {"RAtweaked": 242, "FKT07eggsAfterDenL3direct": 233}


def _load(name):
    s = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


CE = _load("colossal_clock_eval")
CP = _load("colossal_paths")
FKT = _load("colossal_fkt")       # knife-spot rule (CDT_aware_planner_update.md §14-§15), shared with `save`
SHORT = {"north": "n", "south": "s", "east": "e", "west": "w", "up": "u", "down": "d",
         "northeast": "ne", "northwest": "nw", "southeast": "se", "southwest": "sw"}
SPECIAL = {"bait-loop", "loot", "bank"}


class Invalid(Exception):
    pass


# ---------------------------------------------------------------- engine helpers
def run_cmd(g, c):
    """One command, specials played exactly as colossal_clock_eval plays them."""
    if c == "bait-loop":
        if g.loc.n in (57, 83):
            g.do_command(["e"])
    elif c in ("loot", "bank"):
        objs = g.objects_here if c == "loot" else g.inventory
        for o in list(objs):
            if o.is_treasure and not (c == "loot" and o.is_fixed):
                g.do_command([("get" if c == "loot" else "drop"), CE.LIVE.get(o.names[0], o.names[0])])
    else:
        g.do_command(c.split())
        if g.yesno_callback:
            g.do_command(["yes"])


def replay(cmds):
    g = CE.quiet()
    for c in cmds:
        run_cmd(g, c)
    return g


def fp(g):
    return {o.n: (tuple(r.n for r in o.rooms), o.prop, o.is_toting) for o in g.object_list}


def changed(a, b, g, sighted):
    """Object names whose state changed, without the first-sighting prop flips."""
    out = []
    for n in a:
        if a[n] == b[n]:
            continue
        o = g.objects[n]
        if sighted and o.is_treasure and a[n][0] == b[n][0] and a[n][2] == b[n][2]:
            continue
        out.append(o.names[0])
    return sorted(set(out))


def toting(g):
    return sorted(o.names[0] for o in g.inventory)


def treasures_carried(g):
    return [o.names[0] for o in g.inventory if o.is_treasure]


_WORDS = {}
PREF = set()          # words sent live (colossal_fkt.live_words)


def _live():
    if not PREF:
        try:
            PREF.update(_load("colossal_fkt").live_words())
        except Exception:                                 # noqa: BLE001  (a missing log must not stop a search)
            pass
    return PREF


HAND = set()          # words of the source hand chains (the routes the live runs already walk)


def _tier(x):
    if x in SHORT.values():
        return 0
    if x in HAND and (x in _live() or x[:5] in {w[:5] for w in _live()}):
        return 0      # a hand-chain word counts only if it was sent live (FKT02's `cavern`/`hole` never were)
    if x in _live():
        return 1
    return 3


def _words(loc):
    """(word, penalty) per travel word of loc; each word group spoken by its best synonym:
    a short direction, else a hand-chain word, else a live word."""
    w = _WORDS.get(loc.n)
    if w is None:
        out = {}
        for m in loc.travel_table:
            for v in m.verbs:
                syn = sorted({s.text for s in (getattr(v, "synonyms", None) or [v])} | {v.text},
                             key=lambda x: (_tier(x), len(x), x))
                out.setdefault(syn[0], _tier(syn[0]))
        w = sorted(out.items(), key=lambda kv: (kv[1], kv[0]))
        _WORDS[loc.n] = w
    return w


def bfs(g, start, target):
    """Shortest path using ONLY words already sent live (Kevin 2026-12-07 15:11: the search must never
    emit a risky word; `cavern` and `hole` slipped through the old tie-break); a never-live word is used
    only when no live-word path exists at all, and score() then rejects the candidate."""
    p = _bfs(g, start, target, live_only=True)
    return p if p is not None else _bfs(g, start, target, live_only=False)


def _bfs(g, start, target, live_only):
    if start == target:
        return []
    em = g.emerald.is_toting
    best = {start: (0, None)}
    layer = [start]
    depth = 0
    while layer and target not in best:
        depth += 1
        nxt = {}
        for n in layer:
            loc = g.rooms[n]
            pn = best[n][0]
            for w, pen in _words(loc):
                if live_only and pen >= 3:
                    continue
                if em and w == "plover":
                    continue                              # 302: `plover` would drop the emerald
                d = CP.step(g, loc, w)
                if d is None or d in best:
                    continue
                c = pn + pen
                if d not in nxt or c < nxt[d][0]:
                    nxt[d] = (c, (n, w))
        best.update(nxt)
        layer = sorted(nxt)
        if depth > 60:
            break
    if target not in best:
        return None
    path, d = [], target
    while best[d][1] is not None:
        d, w = best[d][1]
        path.append(SHORT.get(w, w))
    return path[::-1]


def walk(g, target, out):
    p = bfs(g, g.loc.n, target)
    if p is None:
        raise Invalid(f"no path {g.loc.n}->{target}")
    inv = toting(g)
    for w in p:
        g.do_command([w])
        out.append(w)
        if g.is_dead:
            raise Invalid(f"died walking to {target}")
    if g.loc.n != target or toting(g) != inv:
        raise Invalid(f"walk to {target} ended at {g.loc.n} carrying {toting(g)} (was {inv})")
    return p


# ---------------------------------------------------------------- extraction
def chain_cmds(name):
    return CE.read_cmds(HERE / f"{name}_replay.txt")


def classify(cmds):
    """Rows (i, cmd, loc0, loc1, kind, changes, sighted, inv_before, lamp_dropped). Stops at the endgame."""
    g = CE.quiet()
    rows = []
    for i, c in enumerate(cmds):
        if c in ("wait-closing", "wait"):
            break
        a, l0, u0, inv0 = fp(g), g.loc.n, g.treasures_not_found, toting(g)
        lamp0 = g.lamp.is_toting
        run_cmd(g, c)
        sighted = g.treasures_not_found < u0
        ch = changed(a, fp(g), g, sighted)
        kind = "MOVE" if (g.loc.n != l0 and not ch and c not in SPECIAL) else "ACT"
        rows.append(dict(i=i, cmd=c, loc0=l0, loc1=g.loc.n, kind=kind, changes=ch, sighted=sighted,
                         unseen=g.treasures_not_found, inv=inv0,
                         lamp_dropped=lamp0 and not g.lamp.is_toting, lamp_back=(not lamp0) and g.lamp.is_toting,
                         bank=(l0 == HOME and c.startswith("drop") and any(
                             g.objects[n].is_treasure or g.objects[n].names[0] == "pillow"
                             for n in a if a[n] != fp(g)[n])) or c == "bank"))
    return rows, i


def segment(rows):
    """Rows -> tokens: ('E', [steps]) errands and ('B', drops) banks. Steps: [room, cmds, changes, end_room]."""
    groups, cur = [], None
    for r in rows:
        if r["kind"] == "MOVE":
            cur = None
            continue
        if r["bank"]:
            if groups and groups[-1][0] == "B" and cur is None and groups[-1][2] == r["i"] - 1:
                groups[-1][1].append(r["cmd"])
                groups[-1][2] = r["i"]
            else:
                groups.append(["B", [r["cmd"]], r["i"]])
            cur = None
            continue
        if cur is not None and r["loc0"] != HOME and cur["loc0"] != HOME:
            cur["rows"].append(r)
        else:
            cur = {"loc0": r["loc0"], "rows": [r]}
            groups.append(["G", cur, r["i"]])
        if r["loc0"] == HOME:
            cur = None                                    # home: one errand per command
    # merges: lamp-drop run; bait-loop + loot
    toks, k = [], 0
    while k < len(groups):
        kind, x, _ = groups[k]
        if kind == "B":
            toks.append(("B", x))
            k += 1
            continue
        steps = [x["rows"]]
        lamp_out = any(r["lamp_dropped"] for r in x["rows"])
        bait = any(r["cmd"] == "bait-loop" for r in x["rows"])
        while (lamp_out or bait) and k + 1 < len(groups) and groups[k + 1][0] == "G":
            k += 1
            nxt = groups[k][1]["rows"]
            steps.append(nxt)
            if any(r["lamp_back"] for r in nxt):
                lamp_out = False
            bait = False
        toks.append(("E", [[rs[0]["loc0"], [r["cmd"] for r in rs],
                            sorted(set(sum((r["changes"] for r in rs), []))), rs[-1]["loc1"]] for rs in steps]))
        k += 1
    return toks


def _slug(steps):
    cmds = [c for s in steps for c in s[1]]
    if "bait-loop" in cmds:
        return "den"
    if "drop lamp" in cmds and "get lamp" in cmds:
        return "emerald" if any("emerald" in c for c in cmds) else "lampdrop"
    if cmds[:4] == ["fee", "fie", "foe", "foo"]:
        return "feefie_" + "_".join(cmds[4].split()) if len(cmds) > 4 else "feefie"
    return "_".join(cmds[0].split()) + ("+" if len(cmds) > 1 else "")


def extract(names, write=True):
    errands, chains, words = {}, {}, set()
    keymap = {}
    dropword = {}
    for name in names:
        cmds = chain_cmds(name)
        for c in cmds:
            if c not in SPECIAL and c not in ("wait-closing", "wait"):
                words.update(c.split())
        rows, end_i = classify(cmds)
        endgame = cmds[end_i - 2:] if cmds[end_i - 2:end_i] == ["plugh", "s"] else cmds[end_i:]
        for r in rows:
            if r["bank"] and r["cmd"] != "bank":
                dropword.setdefault(r["changes"][0] if r["changes"] else r["cmd"], r["cmd"].split()[1])
        toks = segment(rows)
        trips, cur, occ = [], [], collections.Counter()
        for kind, x in toks:
            if kind == "B":
                trips.append(cur)
                cur = []
                continue
            key = json.dumps([[s[0], s[1]] for s in x])
            occ[key] += 1
            kk = (key, occ[key])
            if kk not in keymap:
                base = f"{_slug(x)}@{x[0][0]}"
                eid, n = base, 1
                while eid in errands:
                    n += 1
                    eid = f"{base}#{n}"
                keymap[kk] = eid
                errands[eid] = {"id": eid, "steps": [[s[0], s[1]] for s in x],
                                "effects": [s[2] for s in x], "end_room": x[-1][3],
                                "rooms": sorted({s[0] for s in x}), "den": "bait-loop" in key,
                                "chains": [], "needs": [], "sighted": {}, "carried": {}}
            eid = keymap[kk]
            errands[eid]["chains"].append(name)
            cur.append(eid)
        if cur:
            raise SystemExit(f"{name}: errands after the last bank: {cur}")
        chains[name] = {"trips": trips, "endgame": endgame}
    cat = {"_doc": "generated by colossal_cdt_search.py extract; never hand-edit (CDT_aware_planner_update.md §4.1)",
           "sources": names, "errands": errands, "chains": chains, "dropword": dropword,
           "words": sorted(words)}
    HAND.update(words)
    _WORDS.clear()
    for name in names:
        _annotate(cat, name)
    if write:
        CATALOG.write_text(json.dumps(cat, indent=1) + "\n")
    return cat


def _annotate(cat, name):
    """Per chain: sightings and carried items per errand (from its own realisation), and
    engine-measured needs (carried-object ablation + gate undo)."""
    E = cat["errands"]
    trips = cat["chains"][name]["trips"]
    real = Realiser(cat)
    res = real.realise(trips, trace=True)
    marks = res["marks"]          # per errand: (eid, first command index, end index, carried before)
    flat = [e for t in trips for e in t]
    for (eid, a, b, inv), seen in zip(marks, res["seen_at"]):
        E[eid]["sighted"][name] = seen
        E[eid]["carried"][name] = inv
    cmds = res["cmds"]
    # givers: object -> errand that last picked it up
    needs = {e: set(E[e]["needs"]) for e in flat}
    giver = {}
    pre_state = [replay(cmds[:a]) for (eid, a, b, inv) in marks]
    gates = [_gate_changes(pre_state[k], cmds[marks[k][1]:marks[k][2]]) for k in range(len(marks))]
    for j, (eid, a, b, inv) in enumerate(marks):
        g0 = pre_state[j]
        base = _try_errand(g0, E[eid])
        # carried-object ablation: drop what the errand carries; does it still do the same?
        for o in list(g0.inventory):
            nm = o.names[0]
            if nm == "lamp":
                continue
            h = replay(cmds[:a])
            h.do_command(["drop", nm])
            if h.objects[o.n].is_toting:
                continue
            if _try_errand(h, E[eid]) != base:
                src = giver.get(nm)
                if src and src != eid:
                    needs[eid].add(src)
        # gate undo: put back the prop an earlier errand changed on a fixed object
        for k in range(j):
            for on, oldprop in gates[k]:
                h = replay(cmds[:a])
                if h.objects[on].prop == oldprop:
                    continue
                h.objects[on].prop = oldprop
                if _try_errand(h, E[eid]) != base:
                    needs[eid].add(marks[k][0])
        hb = replay(cmds[:b])
        for o in hb.inventory:
            if not g0.objects[o.n].is_toting:
                giver[o.names[0]] = eid
    for e in flat:
        E[e]["needs"] = sorted(needs[e] - {e})


def _gate_changes(g0, seg):
    """(object n, old prop) for objects never carried whose prop the segment changes (plant, door,
    troll, fissure, dragon, snake, clam ...): gates an errand can open for later ones."""
    import copy
    h = copy.deepcopy(g0)
    for c in seg:
        run_cmd(h, c)
    return [(o.n, g0.objects[o.n].prop) for o in h.object_list
            if g0.objects[o.n].prop != o.prop and not o.is_toting and not g0.objects[o.n].is_toting
            and not o.is_treasure]


def _try_errand(g, e):
    """Outcome signature of errand e from state g (walk + commands), for ablation tests."""
    import copy
    h = copy.deepcopy(g)
    out = []
    sig = []
    try:
        for (room, cmds), eff in zip(e["steps"], e["effects"]):
            walk(h, room, out)
            a = fp(h)
            u0 = h.treasures_not_found
            for c in cmds:
                run_cmd(h, c)
            b = fp(h)
            sig.append(tuple((n, b[n]) for n in sorted(a) if a[n] != b[n] and not (
                h.objects[n].is_treasure and a[n][0] == b[n][0] and a[n][2] == b[n][2] and h.treasures_not_found < u0)))
    except Invalid as x:
        return ("invalid", str(x).split(" ended")[0])
    return tuple(sig)


# ---------------------------------------------------------------- realiser
class Realiser:
    """Chain (list of trips of errand ids) -> commands, with BFS paths and a prefix cache."""

    def __init__(self, cat, cache_size=20000):
        self.cat = cat
        self.E = cat["errands"]
        self.cache = collections.OrderedDict()
        self.cache_size = cache_size
        HAND.update(cat.get("words", []))

    def tokens(self, trips):
        out = []
        for t in trips:
            out += list(t)
            out.append("|BANK|")
        return out

    def _bank(self, g, out, has_den):
        walk(g, HOME, out)
        tr = treasures_carried(g) + (["pillow"] if g.pillow.is_toting else [])
        if has_den and "vase" not in tr and "pillow" not in tr:
            if tr:
                run_cmd(g, "bank")
                out.append("bank")
            return
        order = sorted(tr, key=lambda n: (0 if n == "pillow" else 2 if n == "vase" else 1))
        dw = self.cat["dropword"]
        for n in order:
            c = f"drop {dw.get(n, CE.LIVE.get(n, n))}"
            g.do_command(c.split())
            out.append(c)
            if g.objects[[o.n for o in g.object_list if o.names[0] == n][0]].is_toting:
                raise Invalid(f"bank: {c} failed")

    def realise(self, trips, trace=False, endgame=None):
        trips = [list(t) for t in trips if t]
        toks = self.tokens(trips)
        flat = [e for t in trips for e in t]
        if len(set(flat)) != len(flat):
            raise Invalid("an errand appears twice")
        # longest cached prefix (not in trace mode: trace needs per-errand marks from the start)
        start, cmds, info = 0, [], {"den_ok": None, "trip_turns": [], "has_den": False}
        g = None
        if not trace:
            for i in range(len(toks), 0, -1):
                hit = self.cache.get(tuple(toks[:i]))
                if hit is not None:
                    self.cache.move_to_end(tuple(toks[:i]))
                    start, cmds, info = i, list(hit[0]), dict(hit[1])
                    info["trip_turns"] = list(info["trip_turns"])
                    g = replay(cmds)
                    break
        if g is None:
            g = CE.quiet()
        marks, seen_at = [], []
        trip_den = False
        # has_den for the current trip: does the current trip (containing token `start`) have a den?
        ti = sum(1 for t in toks[:start] if t == "|BANK|")
        cur_trip = trips[ti] if ti < len(trips) else []
        trip_den = any(self.E[e]["den"] for e in cur_trip)
        for i in range(start, len(toks)):
            t = toks[i]
            if t == "|BANK|":
                self._bank(g, cmds, trip_den)
                info["trip_turns"].append(g.turns)
                ti += 1
                cur_trip = trips[ti] if ti < len(trips) else []
                trip_den = any(self.E[e]["den"] for e in cur_trip)
            else:
                e = self.E.get(t)
                if e is None:
                    raise Invalid(f"unknown errand {t}")
                a = len(cmds)
                inv = toting(g)
                u0 = {o.names[0] for o in g.treasures if o.prop < 0}
                for (room, ecmds), eff in zip(e["steps"], e["effects"]):
                    walk(g, room, cmds)
                    if "bait-loop" in ecmds:
                        info["has_den"] = True
                        info["den_ok"] = bool(treasures_carried(g))
                        if not info["den_ok"]:
                            raise Invalid("robbery rule: the den trip reaches the bait room 57 carrying no treasure")
                    before = fp(g)
                    uu = g.treasures_not_found
                    for c in ecmds:
                        run_cmd(g, c)
                        cmds.append(c)
                        if g.is_dead:
                            raise Invalid(f"died at {c} ({t})")
                    if "loot" not in ecmds and "bait-loop" not in ecmds:
                        ch = changed(before, fp(g), g, g.treasures_not_found < uu)
                        if ch != eff:
                            raise Invalid(f"{t}: did {ch}, expected {eff}")
                if trace:
                    marks.append((t, a, len(cmds), inv))
                    seen_at.append(sorted(u0 - {o.names[0] for o in g.treasures if o.prop < 0}))
            if not trace:
                self.cache[tuple(toks[:i + 1])] = (tuple(cmds), {**info, "trip_turns": tuple(info["trip_turns"])})
                if len(self.cache) > self.cache_size:
                    self.cache.popitem(last=False)
        if any(self.E[e]["den"] for e in flat) and not info["den_ok"]:
            raise Invalid("robbery rule: den not reached with a treasure")
        end = list(endgame if endgame is not None else self.cat["chains"][self.cat["sources"][0]]["endgame"])
        cmds = list(cmds)
        if FEESKIP and not trace:
            # The fee shortcut (colossal_feeskip.py, 2026-12-08): `fee`, two route commands, `foo`. Applied to every
            # candidate before it is scored, so the search plans with the eggs errand 2 turns shorter. Not in
            # trace mode: the marks index the unrewritten command list. trip_turns stay those of the four-word
            # form (they only guide move choice); the total is always replayed exactly by the caller.
            cmds = FS.apply(cmds)
        return {"cmds": cmds + end, "legs_end": len(cmds), "trip_turns": info["trip_turns"],
                "marks": marks, "seen_at": seen_at}


FEESKIP = True      # --no-feeskip turns the fee shortcut off (to reproduce results from before 2026-12-08 12:50)
FS = _load("colossal_feeskip")
_LIVE = None
FKT_SPECIAL = {"bait-loop", "loot", "bank", "wait-closing", "wait", "axe-nothrow"}


def score(real, trips):
    """Exact evaluation; returns a dict with turns (inf when invalid), ok, reason."""
    try:
        r = real.realise(trips)
    except Invalid as x:
        return {"turns": None, "ok": False, "reason": str(x)[:160]}
    ev = CE.evaluate(r["cmds"])
    ok = ev["score"] == 350 and not ev["unbanked"] and not ev["errors"] and not ev["carried_at_close"]
    reason = "" if ok else \
        f"score {ev['score']} unbanked {ev['unbanked']} carried {ev['carried_at_close']} {ev['errors'][:1]}"
    # Knife spots (Kevin 2026-12-07 15:11; §14-§15): a dwarf throws only on a turn in place in the deep cave
    # (a stationary motion turn; gets, drops, inventory, fee..foo never). The 3 required ones (pour water x2,
    # troll-blocked cross) are in every 350 chain; a candidate with any more, or one that feeds a dwarf, is
    # INVALID: the same rule `colossal_fkt.py save` enforces, so the search never ranks what save refuses.
    # Live words (§6.3 rule 2): a word never sent in a live run is risky (Facebook refusals, bot parsing);
    # the realiser should already avoid them, so one slipping through makes the candidate invalid.
    global _LIVE
    if _LIVE is None:
        _LIVE = FKT.live_words()
        _LIVE |= {w[:5] for w in _LIVE}
    new_words = sorted({w for c in r["cmds"] if c not in FKT_SPECIAL for w in c.lower().split()
                        if w not in _LIVE and w[:5] not in _LIVE})
    if ok and new_words:
        ok = False
        reason = f"live-words rule: never sent live {new_words[:4]}"
    spots, extra = FKT.knife_spots(r["cmds"])
    feeds = [c for c in r["cmds"] if FKT.FEED_DWARF.search(c)]
    if ok and (extra or feeds):
        ok = False
        reason = f"knife rule: extra spots {[f'{c}@{l}' for _t, c, l in extra][:3]} feeds {feeds[:1]}"
    return {"turns": ev["turns"], "ok": ok, "wait": ev["wait_inv"], "deep_after": ev["deep_after"],
            "last_seen": ev["last_seen"], "still": len(spots), "cmds": r["cmds"],
            # 2026-12-09 (after the FKT25 delay map): backtracks weighted by WHERE they fall: before the last first
            # sighting every follower block is a lost turn; after it the closing waits absorb blocks until they run
            # out (FKT.exposed_backtracks). Checked on the T17 plans: it orders them as the simulator does
            # (309 > 154 at 223; 52 > 4 at 224); the plain count did too there, but cannot see waits.
            "back": FKT.exposed_backtracks(r["cmds"], ev["wait_inv"])[0] if ok else None,
            "back_raw": len(FKT.backtracks(r["cmds"])) if ok else None,
            "trip_turns": r["trip_turns"], "reason": reason}


def key(s):
    if not s.get("ok"):
        return (10 ** 6,)
    return (s["turns"], s["still"], s.get("back") or 0, -s["wait"])   # §6.1: knife spots (§14), EXPOSED backtracks (§16, 2026-12-09), MORE margin


def load_cat():
    if not CATALOG.exists():
        raise SystemExit(f"{CATALOG.name} missing: run `extract RAtweaked FKT07eggsAfterDenL3direct` first")
    return json.loads(CATALOG.read_text())


def write_cmds(path, cmds, head):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"# {h}\n" for h in head) + "axe-nothrow\n" + "\n".join(cmds) + "\n")


# ---------------------------------------------------------------- check / baseline
def cmd_check(_a=None, quiet=False):
    cat = load_cat()
    real = Realiser(cat)
    out = {}
    for name, limit in BASE.items():
        if name not in cat["chains"]:
            continue
        t0 = time.time()
        s = score(real, cat["chains"][name]["trips"])
        dt = time.time() - t0
        out[name] = {"turns": s["turns"], "ok": s["ok"], "limit": limit, "pass": bool(s["ok"] and s["turns"] <= limit),
                     "wait": s.get("wait"), "trip_turns": s.get("trip_turns"), "seconds": round(dt, 2),
                     "reason": s["reason"]}
        if s.get("cmds"):
            write_cmds(CDT / f"check_{name}.txt", s["cmds"],
                       [f"colossal_cdt_search.py check: {name}'s own errand order realised with BFS paths",
                        f"dwarf-free {s['turns']} turns (hand chain {limit})"])
    if not quiet:
        for k, v in out.items():
            print(json.dumps({k: v}))
        print("CHECK", "PASS" if all(v["pass"] for v in out.values()) else "FAIL")
    return out


def cmd_baseline(_a):
    cat = load_cat()
    out = {"_doc": "Phase 0 baseline (CDT_aware_planner_update.md §7): hand chains played with the closing clock exact",
           "chains": {}}
    for name in BASE:
        ev = CE.evaluate(chain_cmds(name))
        trips = cat["chains"].get(name, {}).get("trips", [])
        out["chains"][name] = {
            "turns": ev["turns"], "score": ev["score"], "waits": ev["wait_inv"], "deep_after": ev["deep_after"],
            "last_seen": ev["last_seen"], "carried_at_close": ev["carried_at_close"], "unbanked": ev["unbanked"],
            "trips": [[{"errand": e, "rooms": cat["errands"][e]["rooms"]} for e in t] for t in trips]}
    CDT.mkdir(parents=True, exist_ok=True)
    (CDT / "baseline.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: (v["turns"], v["waits"]) for k, v in out["chains"].items()}))


# ---------------------------------------------------------------- T2 packer
def last_sighting(real, trips):
    """(trip index, position) of the errand at or before which the last first sighting happens."""
    r = real.realise(trips, trace=True)
    k = 0
    for ti, t in enumerate(trips):
        for pi, e in enumerate(t):
            if r["seen_at"][k] and _all_seen_after(real, r, k):
                return ti, pi, r
            k += 1
    return None, None, r


def _all_seen_after(real, r, k):
    g = replay(r["cmds"][:r["marks"][k][2]])
    return g.treasures_not_found == 0


def pack_moves(real, trips, base=None):
    """Every T2 move: errand E (before the last sighting, sighting nothing itself) moved to every
    position after the last sighting. Returns rows sorted by exact total."""
    E = real.E
    ti0, pi0, r = last_sighting(real, trips)
    if ti0 is None:
        return None, []
    base = base or score(real, trips)
    flat_seen = {}
    k = 0
    for ti, t in enumerate(trips):
        for pi, e in enumerate(t):
            flat_seen[(ti, pi)] = r["seen_at"][k]
            k += 1
    rows = []
    for ti, t in enumerate(trips):
        for pi, e in enumerate(t):
            if (ti, pi) >= (ti0, pi0) or flat_seen[(ti, pi)] or E[e]["den"]:
                continue
            removed = [list(x) for x in trips]
            removed[ti].pop(pi)
            old_len = _trip_len(base, ti)
            targets = []
            for tj in range(ti0, len(trips)):
                lo = (pi0 + 1) if tj == ti0 else 0
                lo -= (1 if tj == ti and pi < lo else 0)
                for pj in range(lo, len(removed[tj]) + 1):
                    c = [list(x) for x in removed]
                    c[tj].insert(pj, e)
                    targets.append((f"trip {tj + 1} pos {pj + 1}", c, tj))
            for tj in range(ti0, len(trips)):
                c = [list(x) for x in removed]
                c.insert(tj + 1, [e])
                targets.append((f"new trip after trip {tj + 1}", c, tj + 1))
            best = None
            for label, c, tj in targets:
                s = score(real, c)
                if s["ok"] and (best is None or key(s) < key(best[1])):
                    best = (label, s, c, tj)
            # saving where it was: re-realise the old trip without E (everything else unchanged)
            sv = score(real, [x if i != ti else removed[ti] for i, x in enumerate(trips)])
            saving = None
            if sv.get("trip_turns"):
                saving = old_len - _trip_len(sv, ti)
            row = {"errand": e, "from_trip": ti + 1, "saving_old_trip": saving}
            if best:
                label, s, c, tj = best
                legs_delta = s["trip_turns"][-1] - base["trip_turns"][-1]
                row.update(to=label, exact_total=s["turns"], gain=base["turns"] - s["turns"],
                           cost_there=(legs_delta + saving) if saving is not None else None,
                           waits_saved=base["wait"] - s["wait"], waits_left=s["wait"], chain=c)
            else:
                row.update(to=None, exact_total=None, gain=None, note="no valid position after the last sighting")
            rows.append(row)
    rows.sort(key=lambda x: (x["exact_total"] is None, x["exact_total"] or 0))
    return (ti0, pi0), rows


def _trip_len(s, ti):
    tt = s["trip_turns"]
    return tt[ti] - (tt[ti - 1] if ti else 0)


def cmd_pack(a):
    cat = load_cat()
    real = Realiser(cat)
    trips = cat["chains"][a.chain]["trips"]
    base = score(real, trips)
    at, rows = pack_moves(real, trips, base)
    print(json.dumps({"chain": a.chain, "realised": base["turns"], "waits": base["wait"],
                      "last_sighting_at": {"trip": at[0] + 1, "errand": trips[at[0]][at[1]]} if at else None}))
    fit = [x for x in rows if x.get("exact_total")]
    print(f"{len(rows)} errands sight nothing before the last first sighting; {len(fit)} have a valid place "
          "after it (saving_old_trip: the old trip re-walked without it; cost_there: walking added at the "
          "new place; waits_saved: countdown waits it fills):")
    for x in fit:
        print(json.dumps({k: v for k, v in x.items() if k != "chain"}))
    print(json.dumps({"no_valid_place_after_the_sighting": [x["errand"] for x in rows if not x.get("exact_total")]}))
    # best set: greedy, re-packing after each improving move (a small knapsack by exact play)
    cur, cs, applied = trips, base, []
    while True:
        _at, rr = pack_moves(real, cur, cs)
        good = [x for x in rr if x.get("gain") and x["gain"] > 0]
        if not good:
            break
        cur = good[0]["chain"]
        applied.append((good[0]["errand"], good[0]["to"], good[0]["exact_total"]))
        cs = score(real, cur)
    print(json.dumps({"best_set": applied, "total": cs["turns"], "waits": cs["wait"],
                      "gain": base["turns"] - cs["turns"]}))
    if applied:
        p = CDT / f"pack_{a.chain}_{cs['turns']}.txt"
        write_cmds(p, cs["cmds"], [f"colossal_cdt_search.py pack {a.chain}: {applied}", f"dwarf-free {cs['turns']}"])
        print("commands:", p.relative_to(HERE))
    return base, rows, applied, cs


# ---------------------------------------------------------------- Held-Karp inside one trip
def hk_orders(real, trips, ti, lo, hi, K=20):
    """k-best orders of trips[ti][lo:hi] by the pairwise BFS table in the window's starting state."""
    E = real.E
    t = trips[ti]
    win = t[lo:hi]
    n = len(win)
    g0 = replay(_prefix_cmds(real, trips, ti, lo))
    start = g0.loc.n
    end = E[t[hi]]["steps"][0][0] if hi < len(t) else HOME
    D = {}
    rooms_s = [E[e]["steps"][0][0] for e in win]
    rooms_t = [E[e]["end_room"] for e in win]

    g1 = []                       # the state after the window in its current order: gates it opens

    def dist(a, b):
        if (a, b) not in D:
            p = bfs(g0, a, b)
            if p is None:
                if not g1:
                    try:
                        g1.append(replay(_prefix_cmds(real, trips, ti, hi)))
                    except Invalid:
                        g1.append(None)
                p = bfs(g1[0], a, b) if g1[0] is not None else None
            D[(a, b)] = len(p) if p is not None else 999
        return D[(a, b)]
    needs = [{win.index(x) for x in E[e]["needs"] if x in win} for e in win]
    dp = {}
    for j in range(n):
        if not needs[j]:
            dp[(1 << j, j)] = [(dist(start, rooms_s[j]), (j,))]
    for mask in range(1, 1 << n):
        for j in range(n):
            lst = dp.get((mask, j))
            if not lst:
                continue
            for k in range(n):
                if mask & (1 << k) or (needs[k] - {i for i in range(n) if mask >> i & 1}):
                    continue
                d = dist(rooms_t[j], rooms_s[k])
                key2 = (mask | (1 << k), k)
                cur = dp.setdefault(key2, [])
                cur.extend((c + d, o + (k,)) for c, o in lst)
                if len(cur) > 3 * K:
                    cur.sort()
                    del cur[K:]
    full = (1 << n) - 1
    res = []
    for j in range(n):
        for c, o in dp.get((full, j), []):
            res.append((c + dist(rooms_t[j], end), o))
    res.sort()
    out, seen = [], set()
    for c, o in res:
        if o in seen:
            continue
        seen.add(o)
        out.append((c, [win[i] for i in o]))
        if len(out) >= K:
            break
    return out


def _prefix_cmds(real, trips, ti, lo):
    """Commands up to the start of trips[ti][lo] (banks of earlier trips included)."""
    toks_trips = [list(x) for x in trips[:ti]]
    cmds = []
    if toks_trips:
        r = real.realise(toks_trips)
        cmds = r["cmds"][:r["legs_end"]]
    if lo:
        g = replay(cmds)
        for e in trips[ti][:lo]:
            for (room, ecmds) in real.E[e]["steps"]:
                walk(g, room, cmds)
                for c in ecmds:
                    run_cmd(g, c)
                    cmds.append(c)
    return cmds


def cmd_leg(a):
    cat = load_cat()
    real = Realiser(cat)
    trips = cat["chains"][a.chain]["trips"]
    ti = a.k - 1
    t = trips[ti]
    base = score(real, trips)
    win = min(len(t), a.window)
    print(json.dumps({"chain": a.chain, "trip": a.k, "errands": len(t), "window": win, "base": base["turns"]}))
    best = base
    for lo in range(0, max(1, len(t) - win + 1), max(1, win // 2)):
        hi = min(len(t), lo + win)
        for c, order in hk_orders(real, trips, ti, lo, hi):
            cand = [list(x) for x in trips]
            cand[ti] = t[:lo] + order + t[hi:]
            s = score(real, cand)
            print(json.dumps({"window": [lo + 1, hi], "table_cost": c, "turns": s["turns"], "ok": s["ok"],
                              "order": order if order != t[lo:hi] else "(as hand)"}))
            if key(s) < key(best):
                best, trips = s, cand
                t = trips[ti]
    print(json.dumps({"best": best["turns"], "trip": trips[ti]}))


# ---------------------------------------------------------------- local search
class Search:
    def __init__(self, cat, trips, rng, log):
        self.cat, self.real, self.rng, self.logf = cat, Realiser(cat), rng, log
        self.E = cat["errands"]
        self.n = 0

    def ok_needs(self, trips):
        seen = set()
        flat = [e for t in trips for e in t]
        fs = set(flat)
        for e in flat:
            for x in self.E[e]["needs"]:
                if x in fs and x not in seen:
                    return False
            seen.add(e)
        return True

    def evaluate(self, trips, move):
        trips = [list(t) for t in trips if t]
        self.n += 1
        if not self.ok_needs(trips):
            s = {"turns": None, "ok": False, "reason": "needs order"}
        else:
            s = score(self.real, trips)
        rec = {"i": self.n, "move": move, "turns": s["turns"], "ok": s["ok"], "wait": s.get("wait"),
               "still": s.get("still"), "reason": s.get("reason", ""), "trips": trips}
        self.logf.write(json.dumps(rec) + "\n")
        return trips, s

    def neighbours(self, trips, cs, kind=None):
        r = self.rng
        T = [list(t) for t in trips]
        kind = kind or r.choices(["move", "swap", "split", "merge", "t2", "hk", "pack"], [35, 20, 7, 8, 15, 12, 3])[0]
        if kind == "move":
            ti = r.randrange(len(T))
            if not T[ti]:
                return []
            e = T[ti].pop(r.randrange(len(T[ti])))
            tj = r.randrange(len(T))
            T[tj].insert(r.randrange(len(T[tj]) + 1), e)
            return [(f"move {e} -> trip {tj + 1}", T)]
        if kind == "swap":
            flat = [(i, j) for i, t in enumerate(T) for j in range(len(t))]
            (a1, b1), (a2, b2) = r.sample(flat, 2)
            T[a1][b1], T[a2][b2] = T[a2][b2], T[a1][b1]
            return [(f"swap {T[a2][b2]} <-> {T[a1][b1]}", T)]
        if kind == "split":
            ti = r.randrange(len(T))
            if len(T[ti]) < 2:
                return []
            p = r.randrange(1, len(T[ti]))
            T[ti:ti + 1] = [T[ti][:p], T[ti][p:]]
            return [(f"split trip {ti + 1} at {p}", T)]
        if kind == "merge":
            if len(T) < 2:
                return []
            ti = r.randrange(len(T) - 1)
            T[ti:ti + 2] = [T[ti] + T[ti + 1]]
            return [(f"merge trips {ti + 1}+{ti + 2}", T)]
        if kind in ("t2", "pack"):
            try:
                ti0, pi0, rr = last_sighting(self.real, T)
            except Invalid:
                return []
            if ti0 is None:
                return []
            cands = [(ti, pi) for ti, t in enumerate(T) for pi in range(len(t))
                     if (ti, pi) < (ti0, pi0) and not self.E[T[ti][pi]]["den"]]
            if not cands:
                return []
            if kind == "t2":
                cands = [r.choice(cands)]
            out = []
            for ti, pi in cands:
                e = T[ti][pi]
                rem = [list(x) for x in T]
                rem[ti].pop(pi)
                p0 = pi0 - 1 if ti == ti0 else pi0
                for tj in range(ti0, len(rem)):
                    lo = p0 + 1 if tj == ti0 else 0
                    for pj in range(lo, len(rem[tj]) + 1):
                        X = [list(x) for x in rem]
                        X[tj].insert(pj, e)
                        out.append((f"{kind} {e} -> trip {tj + 1} pos {pj + 1}", X))
                    X = [list(x) for x in rem]
                    X.insert(tj + 1, [e])
                    out.append((f"{kind} {e} -> new trip {tj + 2}", X))
            return out
        if kind == "hk":
            ti = r.randrange(len(T))
            t = T[ti]
            if len(t) < 3:
                return []
            w = min(len(t), 8)
            lo = r.randrange(0, len(t) - w + 1)
            try:
                orders = hk_orders(self.real, T, ti, lo, lo + w, K=8)
            except Invalid:
                return []
            out = []
            for c, o in orders:
                if o == t[lo:lo + w]:
                    continue
                X = [list(x) for x in T]
                X[ti] = t[:lo] + o + t[lo + w:]
                out.append((f"hk trip {ti + 1} [{lo + 1}..{lo + w}] table {c}", X))
            return out
        return []


def _next_run():
    CDT.mkdir(parents=True, exist_ok=True)
    ks = [int(p.stem[3:]) for p in CDT.glob("run*.jsonl") if p.stem[3:].isdigit()]
    return max(ks, default=0) + 1


def cmd_search(a):
    cat = load_cat()
    if a.resume:
        k = int(str(a.resume).replace("run", ""))
        ck = json.loads((CDT / f"run{k}.ckpt.json").read_text())
    else:
        k = _next_run()
        if a.start_file:
            trips = json.loads(pathlib.Path(a.start_file).read_text())
        else:
            trips = cat["chains"][a.start]["trips"]
        ck = {"run": k, "from": a.start, "seed": a.seed, "cur": trips, "cur_s": None, "best": [],
              "n": 0, "since_improve": 0, "elapsed": 0.0, "rng": None, "improvements": [], "local_optima": 0}
    rng = random.Random(ck["seed"])
    if ck["rng"]:
        st = ck["rng"]
        rng.setstate((st[0], tuple(st[1]), st[2]))
    logp = CDT / f"run{k}.jsonl"
    t0 = time.time()
    with logp.open("a") as logf:
        S = Search(cat, ck["cur"], rng, logf)
        S.n = ck["n"]
        cur = ck["cur"]
        if ck["cur_s"] is None:
            cur, cs0 = S.evaluate(cur, "start " + ck["from"])
            cs = {k2: v for k2, v in cs0.items() if k2 != "cmds"}
            ck["cur_s"] = cs
            ck["start"], ck["start_s"] = cur, cs
            if cs0["ok"]:
                _keep(ck, cur, cs, cs0.get("cmds"), k)
        cs = ck["cur_s"]
        best_key = key(ck["best"][0]["s"]) if ck["best"] else key(cs)
        while True:
            if time.time() - t0 > a.minutes * 60:
                stop = "chunk time"
                break
            if ck["since_improve"] >= a.patience:
                stop = f"{a.patience} candidates without improvement (plan §6.5)"
                break
            if ck["elapsed"] + time.time() - t0 > 60 * 60:
                stop = "60 minutes in total (plan §6.5)"
                break
            nb = S.neighbours(cur, cs, "pack" if ck.get("fresh", True) else None)
            ck["fresh"] = False
            bestn = None
            for move, T in nb:
                T, s = S.evaluate(T, move)
                ck["since_improve"] += 1
                ck["stall"] = ck.get("stall", 0) + 1
                s2 = {k2: v for k2, v in s.items() if k2 != "cmds"}
                if s["ok"]:
                    _keep(ck, T, s2, s.get("cmds"), k)
                if s["ok"] and key(s) < best_key:
                    best_key = key(s)
                    ck["since_improve"] = 0
                    ck["improvements"].append({"i": S.n, "turns": s["turns"], "move": move})
                    print(json.dumps({"improved": s["turns"], "wait": s["wait"], "still": s["still"], "i": S.n, "move": move}))
                    sys.stdout.flush()
                if s["ok"] and (bestn is None or key(s) < key(bestn[2])):
                    bestn = (move, T, s2)
            if bestn and (key(bestn[2]) < key(cs) or (bestn[2]["turns"] == cs["turns"] and rng.random() < 0.3)):
                if key(bestn[2]) < key(cs):
                    ck["stall"] = 0
                cur, cs = bestn[1], bestn[2]
            if ck.get("stall", 0) >= a.kick:
                # iterated local search: restart from one of the best 5 with two random valid moves
                ck["local_optima"] += 1
                pool = [(b["trips"], b["s"]) for b in ck["best"]] + [(ck["start"], ck["start_s"])] * 2
                cur, cs = rng.choice(pool)
                for _ in range(20):
                    nb = [x for x in S.neighbours(cur, cs) if not x[0].startswith(("hk", "pack"))]
                    if not nb:
                        continue
                    T, s = S.evaluate(nb[0][1], "kick " + nb[0][0])
                    ck["since_improve"] += 1
                    if s["ok"]:
                        cur, cs = T, {k2: v for k2, v in s.items() if k2 != "cmds"}
                        if rng.random() < 0.5:
                            break
                ck["stall"] = 0
                ck["fresh"] = True
            ck["cur"], ck["cur_s"] = cur, cs
        ck["n"] = S.n
    ck["elapsed"] += time.time() - t0
    st = rng.getstate()
    ck["rng"] = [st[0], list(st[1]), st[2]]
    ck["stopped"] = stop
    (CDT / f"run{k}.ckpt.json").write_text(json.dumps(ck) + "\n")
    _prune(k, ck)
    print(json.dumps({"run": k, "stopped": stop, "candidates": S.n, "since_improve": ck["since_improve"],
                      "elapsed_min": round(ck["elapsed"] / 60, 1),
                      "best": [(b["s"]["turns"], b["s"]["wait"], b["s"]["still"], b.get("file")) for b in ck["best"]],
                      "frontier": {m_: (f["turns"], f["file"]) for m_, f in sorted(ck.get("frontier", {}).items())}}))


def _keep(ck, trips, s, cmds=None, run=None):
    """Best 5 DISTINCT candidates (plan §6.1); each kept one gets a command file."""
    sig = json.dumps(trips)
    m = str(min(s["wait"], 3))                       # countdown margin frontier: best chain per wait level
    fr = ck.setdefault("frontier", {})
    if run and cmds and (m not in fr or s["turns"] < fr[m]["turns"]):
        p = CDT / f"run{run}_margin{m}_{s['turns']}.txt"
        write_cmds(p, cmds, [f"colossal_cdt_search.py search run {run}: best with {m}{'+' if m == '3' else ''} "
                             f"countdown waits: dwarf-free {s['turns']}", "trips: " + json.dumps(trips)])
        fr[m] = {"turns": s["turns"], "wait": s["wait"], "file": str(p.relative_to(HERE)), "trips": trips}
    if any(b["sig"] == sig for b in ck["best"]):
        return
    if len(ck["best"]) >= 5 and key(s) >= key(ck["best"][-1]["s"]):
        return
    entry = {"sig": sig, "trips": trips, "s": s}
    if cmds and run:
        import hashlib
        p = CDT / f"run{run}_{s['turns']}_{hashlib.md5(sig.encode()).hexdigest()[:6]}.txt"
        write_cmds(p, cmds, [f"colossal_cdt_search.py search run {run}: dwarf-free {s['turns']}, waits {s['wait']}",
                             "trips: " + json.dumps(trips)])
        entry["file"] = str(p.relative_to(HERE))
    ck["best"].append(entry)
    ck["best"].sort(key=lambda b: key(b["s"]))
    del ck["best"][5:]


def _prune(k, ck):
    """Keep only the command files the checkpoint still names (best 5 + margin frontier);
    every candidate stays in run<k>.jsonl, so nothing is lost."""
    keep = {b.get("file") for b in ck["best"]} | {f["file"] for f in ck.get("frontier", {}).values()}
    for p in CDT.glob(f"run{k}_*.txt"):
        if str(p.relative_to(HERE)) not in keep:
            p.unlink()


def cmd_show(a):
    k = int(str(a.run).replace("run", ""))
    ck = json.loads((CDT / f"run{k}.ckpt.json").read_text())
    print(json.dumps({"run": k, "from": ck["from"], "candidates": ck["n"], "stopped": ck.get("stopped"),
                      "improvements": ck["improvements"]}))
    for m_, f in sorted(ck.get("frontier", {}).items()):
        print(json.dumps({"margin_waits": m_, "turns": f["turns"], "file": f["file"]}))
    for b in ck["best"]:
        print(json.dumps({"turns": b["s"]["turns"], "wait": b["s"]["wait"], "still": b["s"]["still"],
                          "file": b.get("file"), "trips": b["trips"]}))


def cmd_rerank(a):
    """Rank a run's kept candidates (best + margin frontier) or given command files by the SIMULATOR:
    seeds that beat the record under the restart limits (colossal_replay.py --restart-budget), dwarves
    and pirate on. The exact dwarf-free turn count finds short chains; this finds the ones that survive
    (Kevin 2026-12-07 15:39: knife hot spots are backtracks with a follower, §16; FKT08's 231 is fragile)."""
    import subprocess, re as _re, tempfile
    files = []
    if a.run:
        k = int(str(a.run).replace("run", ""))
        ck = json.loads((CDT / f"run{k}.ckpt.json").read_text())
        files += [f["file"] for f in ck.get("frontier", {}).values() if f.get("file")]
        files += [b["file"] for b in ck["best"] if b.get("file")]
    files += a.files or []
    seen, rows = set(), []
    for f in files:
        f = str(f)
        if f in seen or not pathlib.Path(f).exists():
            continue
        seen.add(f)
        cmds = CE.read_cmds(f)
        ev = CE.evaluate(cmds)
        with tempfile.NamedTemporaryFile(suffix=".json") as t:
            o = subprocess.run([sys.executable, "-I", str(HERE / "colossal_replay.py"), f, "--seeds", str(a.seeds),
                                "--restart-budget", t.name, "--record", str(a.record)], capture_output=True, text=True)
        m = _re.search(r"\((\d+) of (\d+) seeds beat", o.stdout)
        rows.append({"file": f, "turns": ev["turns"], "wait": ev["wait_inv"], "back": len(FKT.backtracks(cmds)),
                     "beat": int(m.group(1)) if m else None, "seeds": a.seeds})
    rows.sort(key=lambda r: (-(r["beat"] or -1), r["turns"]))
    for r in rows:
        print(json.dumps(r))
    return rows


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("extract"); p.add_argument("chains", nargs="+")
    sp.add_parser("baseline")
    sp.add_parser("check")
    p = sp.add_parser("pack"); p.add_argument("chain")
    p = sp.add_parser("leg"); p.add_argument("chain"); p.add_argument("k", type=int); p.add_argument("--window", type=int, default=9)
    p = sp.add_parser("search"); p.add_argument("--from", dest="start", default="RAtweaked")
    p.add_argument("--start-file", default=None, help="JSON list of trips to start from")
    p.add_argument("--minutes", type=float, default=9); p.add_argument("--seed", type=int, default=1)
    p.add_argument("--resume", default=None); p.add_argument("--patience", type=int, default=2000)
    p.add_argument("--kick", type=int, default=400, help="candidates without a better current point before a kick")
    p = sp.add_parser("show"); p.add_argument("run")
    p = sp.add_parser("rerank"); p.add_argument("run", nargs="?"); p.add_argument("--files", nargs="*")
    p.add_argument("--seeds", type=int, default=400); p.add_argument("--record", type=int, default=239)
    ap.add_argument("--no-feeskip", action="store_true", help="plan with fee fie foe foo in full (as before 2026-12-08)")
    a = ap.parse_args(argv)
    global FEESKIP
    if a.no_feeskip:
        FEESKIP = False
    if a.cmd == "extract":
        cat = extract(a.chains)
        print(json.dumps({"errands": len(cat["errands"]),
                          "trips": {n: [len(t) for t in c["trips"]] for n, c in cat["chains"].items()}}))
    else:
        {"baseline": cmd_baseline, "check": cmd_check, "pack": cmd_pack, "leg": cmd_leg,
         "search": cmd_search, "show": cmd_show, "rerank": cmd_rerank}[a.cmd](a)


if __name__ == "__main__":
    main(sys.argv[1:])
