#!/usr/bin/env python3
"""T1/T1b: best-case search on the extracted graph -- no dwarves, the pirate at his best (fkt_theory_research_workflow.md).

    python3 -I tools_live/theory/th_graph_search.py validate [--n 200]
    python3 -I tools_live/theory/th_graph_search.py search [--fix K] [--minutes 30] [--start FILE] [--no-ledger] [--out FILE] [--smt]

WHY   Kevin 2026-12-08 12:24-13:09: find the fewest-turn 350 assuming no dwarf trouble and the robbery we want,
      on the extracted graph (the travel tables) instead of stepping the game for every move.
MODEL The errands of FKT12/FKT16 (tools_live/fkt/z/z_cdt_errands.json; start trips tools_live/fkt/z/start224.json),
      in ANY order and ANY split into trips (a trip ends with BANK: walk home, drop every treasure).
      - Walking: shortest paths on the travel tables (colossal_paths.step: the game's own conditions, the
        plover squeeze, the troll bridge), cached per room and condition state; the player is then moved there in
        the engine without stepping, and the sightings and clock ticks of every room on the way are applied.
      - Errand commands: run in the real engine (python-adventure), so their effects are exact.
      - The fee shortcut: `fee` is said 2 moves before the Giant Room (colossal_feeskip.py).
      - Closing clock, exact: total = T_bank + 54 - D, where T_bank = turns at the last drop and D = turns after the
        last first sighting that began in the deep cave (loc >= 15, not Y2); needs D <= 29 (endgame: plugh, s,
        29-D waits, n, plugh, 15 until closed, 6).  Validated against colossal_clock_eval (`validate`).
      - The pirate at his best: robbed carrying exactly one treasure (+1 `get` at the den), or, when every other
        treasure has been seen and no treasure is carried at the den, the chest is placed without a theft
        ("shiver me timbers", game.py 251-291): +0. real = dwarf-free total + k.
SEARCH Depth-first branch and bound over the sequence of errands and BANKs, nearest errand first, with
      - a lower bound: turns so far + every remaining errand command + one drop per unbanked treasure + the
        cheapest way into every remaining errand room on the graph with ALL conditions open (never more than the
        real distance), turned into a bound on the total through the closing-clock formula;
      - dominance: the same room, errands done, things carried, treasures banked and treasures seen, reached in
        no fewer turns (or, after the last sighting, no better on both L+N and D), is cut.
      If the search ends before the time limit, the best plan found is optimal FOR THIS MODEL (proof);
      otherwise it reports the best plan and the smallest lower bound among the cut-off nodes (the gap).
      --fix K keeps the first K trips of the start plan and searches the rest exactly (smaller, provable pieces).
OUT   tools_live/theory/data/graph_search_fix<K>.json, an improving plan as tools_live/theory/candidates/graph_<T>_<hash>.txt
      (replayed in the engine before it is written), and a ledger run under T1.
"""
import collections, itertools, hashlib, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C, th_fast as F

ROOT = C.ROOT
Z = ROOT / "tools_live" / "fkt" / "z"
HOME, BAIT, DEN, Y2 = 3, 57, 114, 33
KCOUNT = [False]     # 2026-12-13 --kcount: the robbery costs one `get` per treasure carried at the bait (not a flat 1)
SMT_ONLY = [False]   # R81-7: --smt keeps only plans where the pirate places the chest without a robbery (k = 0)
ENDGAME_K, MAXD = 54, 29


def _load():
    import importlib.util as u
    s = u.spec_from_file_location("cds_g", ROOT / "colossal_cdt_search.py"); m = u.module_from_spec(s); s.loader.exec_module(m)
    m.CATALOG = Z / "z_cdt_errands.json"
    return m


CDS = _load(); CP = CDS.CP; CE = CDS.CE


def deep(n):
    return n >= 15 and n != Y2


class Model:
    def __init__(self, start_trips):
        self.cat = json.loads((Z / "z_cdt_errands.json").read_text())
        self.E = self.cat["errands"]; self.dw = self.cat["dropword"]
        self.endgame = self.cat["chains"][self.cat["sources"][0]]["endgame"]
        self.start = [list(t) for t in start_trips]
        self.ids = [e for t in self.start for e in t]
        self.idx = {e: i for i, e in enumerate(self.ids)}
        self.needs = [sum(1 << self.idx[n] for n in self.E[e]["needs"] if n in self.idx) for e in self.ids]
        g = CE.quiet(); self.g0 = g
        self.rooms = g.rooms
        cond_objs = set()
        for r in g.rooms.values():
            for m in r.travel_table:
                if m.condition and m.condition[0] in ("carrying", "carrying_or_in_room_with", "prop!="):
                    cond_objs.add(m.condition[1])
        # object NUMBERS (each Run has its own game; never read the objects of this model's game g0)
        self.cobj = sorted(cond_objs | {g.troll.n, g.emerald.n, g.bear.n, g.chasm.n})
        self.ntre = len(g.treasures)
        self.bfs_cache = {}
        self._relaxed()
        self.cmdturns, self.rooms_of, self.intra, self.deepcmds = [], [], [], []
        for e in self.ids:
            st = self.E[e]["steps"]
            # the fee shortcut: `fee fie foe foo` costs fee + foo (fie/foe become the last two moves of the walk);
            # counting all four overstated the bound by 2 on every branch before this errand (bug found 23:15
            # 2026-12-08: the T1/T12-T14 "proofs" of 225 pruned FKT18's own 225 plan)
            fs = lambda c: len(c) - (2 if c[:4] == ["fee", "fie", "foe", "foo"] else 0)
            self.cmdturns.append(sum(fs(c) for _r, c in st))
            self.rooms_of.append([r for r, _c in st])
            self.intra.append(sum(self.dist[a][b] for (a, _x), (b, _y) in zip(st, st[1:])))
            self.deepcmds.append(sum(fs(c) for r, c in st if deep(r)))
        # NI-03 (2026-12-12): each errand's rooms as one node. After an errand the player stands in its LAST step room,
        # or beyond it if the last commands move (`cross`): those landing rooms join the node too (more members can only
        # lower a distance, so the bound stays valid). The old walking term charged entries only from FIRST rooms.
        MOVES = {"n", "s", "e", "w", "u", "d", "ne", "nw", "se", "sw", "in", "out", "up", "down", "cross", "climb",
                 "jump", "enter", "plugh", "xyzzy", "plover", "y2", "back"}
        self.comp = []
        for i, e in enumerate(self.ids):
            st = self.E[e]["steps"]; rs = set(self.rooms_of[i])
            if any(c in MOVES for c in st[-1][1]): rs |= set(self.adj[st[-1][0]])
            if any(c.startswith("kill dragon") for c in st[-1][1]): rs |= {120}   # M12 F1: the game moves you from 119 to 120
            self.comp.append(frozenset(rs))
        # M12 F2: the den errand's `bait-loop` already ends with the move onto the doorstep (room 84), so its inside walking
        # is from 84, not from the errand's first room 57
        if "den@57" in self.idx: self.intra[self.idx["den@57"]] = self.dist[84][114]
        n = len(self.ids)
        self.cdist = [[min(self.dist[a][b] for a in self.comp[i] for b in self.comp[j]) for j in range(n)] for i in range(n)]

    # -- the relaxed graph: every travel entry open, so its distances are never more than the real ones
    def _relaxed(self):
        adj = collections.defaultdict(set)

        def land(r):
            seen = 0
            while r.is_forced and seen < 5:
                a = r.travel_table[0].action
                if not hasattr(a, "travel_table"): return None
                r = a; seen += 1
            return r.n
        for r in self.rooms.values():
            for m in r.travel_table:
                a = m.action
                if hasattr(a, "travel_table"):
                    d = land(a)
                    if d is not None and d != r.n: adj[r.n].add(d)
                elif a == 301: adj[r.n].add(99 if r.n == 100 else 100)
                elif a == 303:
                    for t in self.g0.troll.starting_rooms:
                        if t.n != r.n: adj[r.n].add(t.n)
        self.adj = adj
        N = max(self.rooms) + 1; INF = 999
        self.dist = [[INF] * N for _ in range(N)]
        for s in self.rooms:
            self.dist[s][s] = 0; q = collections.deque([s])
            while q:
                u = q.popleft()
                for v in adj[u]:
                    if self.dist[s][v] == INF:
                        self.dist[s][v] = self.dist[s][u] + 1; q.append(v)

    # -- state-aware shortest paths from the current room (all targets), cached per condition state
    def sig(self, g):
        return (g.loc.n, tuple((o.prop, o.is_toting, tuple(r.n for r in o.rooms)) for o in (g.objects[n] for n in self.cobj)),
                tuple(sorted(o.n for o in g.inventory)))   # full inventory (bug until 23:40 2026-12-08: >1 item -> count only, so a path table
                                                         # built for one load was reused for another, e.g. the plover squeeze)

    def paths(self, g):
        k = self.sig(g)
        hit = self.bfs_cache.get(k)
        if hit is not None: return hit
        em = g.emerald.is_toting
        res = {}
        for live_only in (True, False):
            best = {g.loc.n: (0, 0, None, None)}; layer = [g.loc.n]
            while layer:
                nxt = {}
                for n in layer:
                    loc = g.rooms[n]; d0, p0 = best[n][0], best[n][1]
                    for w, pen in CDS._words(loc):
                        if live_only and pen >= 3: continue
                        if em and w == "plover": continue
                        d = CP.step(g, loc, w)
                        if d is None or d in best: continue
                        if d not in nxt or p0 + pen < nxt[d][1]: nxt[d] = (d0 + 1, p0 + pen, n, w)
                best.update(nxt); layer = sorted(nxt)
            for t in best:
                if t not in res: res[t] = best
        out = {}
        for t, B in res.items():
            path, d = [], t
            while B[d][2] is not None:
                path.append((CDS.SHORT.get(B[d][3], B[d][3]), d)); d = B[d][2]
            out[t] = path[::-1]
        if len(self.bfs_cache) > 50000: self.bfs_cache.clear()   # was 200000; lowered with the memo cap (00:55 2026-12-09)
        self.bfs_cache[k] = out
        return out


class Run:
    """One partial plan: the engine game plus the counters of the closing-clock formula."""

    def __init__(self, M):
        self.M = M; self.g = CE.quiet()
        self.L = None; self.N = 0; self.D = 0; self.k = None; self.cmds = []; self.banked = 0

    def state(self):
        g = self.g
        return (F.snap(g), self.L, self.N, self.D, self.k, len(self.cmds), self.banked)

    def back(self, s):
        F.restore(self.g, s[0]); self.L, self.N, self.D, self.k, n, self.banked = s[1:]
        del self.cmds[n:]

    def _turn(self, start_room, dt):
        if self.L is not None and dt > 0:
            if deep(start_room): self.D += dt
            else: self.N += dt

    def _seen(self):
        if self.L is None and self.g.treasures_not_found == 0: self.L = self.g.turns

    def move(self, path):
        g = self.g
        for w, d in path:
            s = g.loc.n
            g.oldloc2, g.oldloc, g.loc = g.oldloc, g.loc, g.rooms[d]
            g.turns += 1; self._turn(s, 1); self.cmds.append(w)
            if not g.is_dark:
                for obj in g.objects_here:
                    if obj is g.steps and g.gold.is_toting: continue
                    if obj.prop < 0:
                        obj.prop = 1 if obj in (g.rug, g.chain) else 0
                        g.treasures_not_found -= 1
            self._seen()

    def walk(self, target, fee=False):
        g = self.g
        if g.loc.n == target:
            p = []
        else:
            p = self.M.paths(g).get(target)
            if p is None: return False
        if fee:
            if len(p) >= 2:
                self.move(p[:-2]); self.do("fee"); self.move(p[-2:]); return "fee2"
            if len(p) == 1:
                self.do("fee"); self.move(p); return "fee1"
        self.move(p)
        return True

    def do(self, c):
        g = self.g; s = g.loc.n; t0 = g.turns
        g.output = ""; g.do_command(c.split())
        if g.yesno_callback: g.do_command(["yes"])
        g.clock1 = max(g.clock1, 2)                  # the engine never closes the cave during the search
        self._turn(s, g.turns - t0); self.cmds.append(c); self._seen()
        return not g.is_dead

    def carried_treasures(self):
        return [o for o in self.g.inventory if o.is_treasure]

    def errand(self, i):
        M = self.M; g = self.g; e = M.E[M.ids[i]]
        for room, cmds in e["steps"]:
            fee = cmds[:4] == ["fee", "fie", "foe", "foo"]
            r = self.walk(room, fee=fee)
            if not r: return False
            if fee:      # fee said 2 moves (or 1) before arrival: say foo on the 3rd turn after it
                cmds = (["foo"] + cmds[4:]) if r == "fee2" else (["fie", "foo"] + cmds[4:]) if r == "fee1" else cmds
            for c in cmds:
                if c == "bait-loop":
                    tr = self.carried_treasures()
                    if tr and SMT_ONLY[0]: return False      # R81-7 --smt: only "shiver me timbers" plans (k = 0)
                    if tr: self.k = len(tr) if KCOUNT[0] else 1
                    elif g.treasures_not_found == 1 and g.chest.prop < 0: self.k = 0      # shiver me timbers
                    else: return False
                    self.cmds.append("bait-loop")
                    if g.loc.n in (57, 83):
                        n0 = len(self.cmds); ok = self.do("e"); del self.cmds[n0:]
                        if not ok: return False
                elif c == "loot":
                    self.cmds.append("loot"); n0 = len(self.cmds)
                    for o in list(g.objects_here):
                        if o.is_treasure and not o.is_fixed: self.do("get " + CE.LIVE.get(o.names[0], o.names[0]))
                    del self.cmds[n0:]
                else:
                    if not self.do(c): return False
                    if c.startswith("get ") and not any(c[4:9] == n[:5] for o in g.inventory for n in o.names): return False
        return True

    def bank(self):
        g = self.g
        if not self.walk(HOME): return False
        tr = [o.names[0] for o in self.carried_treasures()] + (["pillow"] if g.pillow.is_toting else [])   # the vase needs the pillow
        for n in sorted(tr, key=lambda n: (0 if n == "pillow" else 2 if n == "vase" else 1)):
            if not self.do("drop " + self.M.dw.get(n, CE.LIVE.get(n, n))): return False
        if self.carried_treasures(): return False
        self.banked = sum(1 for t in g.treasures if t.rooms and t.rooms[0].n == HOME and t.prop == 0)
        return True

    def total(self):
        if self.L is None or self.D > MAXD: return None
        return self.g.turns + ENDGAME_K - self.D


def realise(M, trips):
    """A trips list -> (Run or None, reason)."""
    R = Run(M)
    for t in trips:
        for e in t:
            if not R.errand(M.idx[e]): return None, f"errand {e} failed"
        if not R.bank(): return None, "bank failed"
    return R, ""


def check(M, R):
    """Replay the realised commands in colossal_clock_eval: the engine's verdict."""
    cmds = R.cmds + list(M.endgame)
    ev = CE.evaluate(cmds)
    ok = ev["score"] == 350 and not ev["unbanked"] and not ev["errors"] and not ev["carried_at_close"]
    return ok, ev, cmds


def cmd_validate(a):
    M = Model(json.loads((Z / "start224.json").read_text()))
    n = int(a[a.index("--n") + 1]) if "--n" in a else 200
    logs = sorted((Z / "cdt").glob("run1[01].jsonl")) or sorted((Z / "cdt").glob("run*.jsonl"))[-2:]
    cand = [M.start]
    for f in logs:
        for l in open(f):
            x = json.loads(l)
            if x.get("ok") and set(e for t in x["trips"] for e in t) == set(M.ids): cand.append(x["trips"])
            if len(cand) > n: break
    agree = differ = model_fail = 0; ex = []; t0 = time.time(); reasons = collections.Counter()
    for trips in cand[:n]:
        R, why = realise(M, trips)
        if R is None:
            model_fail += 1; reasons[why.split(" (")[0]] += 1; continue
        ok, ev, _c = check(M, R)
        mine = R.total()
        if ok and mine == ev["turns"]: agree += 1
        else:
            differ += 1
            if len(ex) < 3: ex.append({"mine": mine, "engine": ev["turns"], "ok": ok, "errors": ev["errors"][:1], "D": R.D, "wait": ev["wait_inv"]})
    secs = time.time() - t0
    print(f"validate: {len(cand[:n])} plans: model total = engine total in {agree}, differ in {differ}, model refused {model_fail}; "
          f"{1000 * secs / max(1, len(cand[:n])):.1f} ms per plan (incl. the engine check)")
    for x in ex: print("  example:", x)
    if reasons: print("  model refusals:", dict(reasons.most_common(5)))
    R, _w = realise(M, M.start); print(f"  start plan: model {R.total()} (k {R.k}), engine {check(M, R)[1]['turns']}")
    return agree, differ, model_fail


def cmd_search(a):
    C.usage(__doc__, a)
    fix = int(a[a.index("--fix") + 1]) if "--fix" in a else 0
    minutes = float(a[a.index("--minutes") + 1]) if "--minutes" in a else 30
    sf = pathlib.Path(a[a.index("--start") + 1]) if "--start" in a else Z / "start224.json"
    start = json.loads(sf.read_text())
    M = Model(start)
    R0, why = realise(M, start)
    if R0 is None: sys.exit("start plan fails in the model: " + why)
    t0s = R0.total()           # None: the start plan breaks the closing clock (D > 29); the search may still fix it
    if t0s is not None and not (R0.banked == M.ntre and check(M, R0)[0]):
        t0s = None             # the start plan does not really score 350 (T13 bug 17:35: the eggs left at the troll)
    best = (t0s + R0.k) if t0s is not None else 10 ** 9; best_cmds = list(R0.cmds); best_trips = start
    collect = int(a[a.index("--collect") + 1]) if "--collect" in a else None   # T17: keep EVERY plan with best case <= this
    collected = {}; missing_at_max = []
    NODOM = "--no-dominance" in a
    NOWALK = "--no-walk-bound" in a      # ablation (imagined review i8 G1): bound without the walking term
    OLDB = "--old-bound" in a            # NI-03: the bound before 2026-12-12 (first rooms only, no tree term)
    NOTREE = "--no-tree-bound" in a      # NI-03: the corrected nearest-entry term only
    FARFIRST = "--far-first" in a        # ablation: try errands farthest first instead of nearest first
    FORCE = None; DEBUG = "--debug" in a
    if "--force" in a:
        FORCE = []
        for t in start:
            FORCE += t + ["|BANK|"]
    if collect is not None: best = collect + 1
    print(f"search: {len(M.ids)} errands, fix first {fix} trips, start plan {t0s} dwarf-free, best case {best} (k {R0.k})", flush=True)
    if "--kcount" in a:
        KCOUNT[0] = True; R0, _w = realise(M, start); best = (R0.total() + R0.k) if t0s is not None else best
        print(f"  --kcount: one get per treasure carried at the bait; start best case {best} (k {R0.k})", flush=True)
    SMT_ONLY[0] = "--smt" in a          # set AFTER the start plan is realised (the start plan itself has k = 1)
    if "--maxd" in a:                   # NI-14 (2026-12-12): plans that leave closing slack (D <= N: 29-N waits), set after the start plan
        globals()["MAXD"] = int(a[a.index("--maxd") + 1]); print(f"  --maxd {MAXD}", flush=True)
    if SMT_ONLY[0]:
        print(f"  --smt: only plans that meet the pirate empty-handed after every other treasure is seen (k = 0); "
              f"the start plan's best case {best} is the bar to beat", flush=True)
    R = Run(M); seq = []
    for t in start[:fix]:
        for e in t:
            R.errand(M.idx[e]); seq.append(e)
        R.bank(); seq.append("|BANK|")
    nall = len(M.ids); done0 = sum(1 << M.idx[e] for e in seq if e != "|BANK|")
    ntre = M.ntre
    memo = {}; stats = collections.Counter(); deadline = time.time() + minutes * 60
    MEMO_MAX = int(a[a.index("--memo-max") + 1]) if "--memo-max" in a else 2_000_000
    cut_lb = [10 ** 9]           # smallest lower bound among nodes cut by the TIME limit (not by the bound)
    timed_out = [False]

    def lower_bound(done, cur):
        rem = [i for i in range(nall) if not done >> i & 1]
        X = sum(M.cmdturns[i] + M.intra[i] for i in rem)
        sites = {M.rooms_of[i][0] for i in rem} - {cur}
        drops = ntre - R.banked
        if drops: sites.add(HOME)
        cand = sites | {cur, HOME}
        if not OLDB:
            for i in rem: cand |= M.comp[i]          # NI-03: a walk can start from any room an errand leaves you in
        W = sum(min((M.dist[u][s] for u in cand if u != s), default=0) for s in sites) if not NOWALK else 0
        if not NOWALK and not OLDB and not NOTREE and rem:
            # NI-03 tree term: contract each remaining errand's rooms (free inside: its walking is in `intra`), add the
            # current room and, with treasures to bank, the building; every plan's between-errand walking connects
            # these nodes, so it is at least their minimum spanning tree (Prim, O(n^2)).
            nodes = list(rem); extra = [cur] + ([HOME] if drops else [])
            k = len(nodes) + len(extra)
            def dd(x, y):
                # M12 F3: a tree edge may be walked either way, so weigh it by the shorter direction
                if x < len(nodes) and y < len(nodes): return min(M.cdist[nodes[x]][nodes[y]], M.cdist[nodes[y]][nodes[x]])
                if x >= len(nodes) and y >= len(nodes):
                    p, q = extra[x - len(nodes)], extra[y - len(nodes)]; return min(M.dist[p][q], M.dist[q][p])
                if x >= len(nodes): x, y = y, x
                r = extra[y - len(nodes)]; return min(min(M.dist[r][b], M.dist[b][r]) for b in M.comp[nodes[x]])
            INF = 10 ** 6; best_d = [INF] * k; used = [False] * k; best_d[k - 1 if not drops else k - 2] = 0; tree = 0
            for _ in range(k):
                v = min((j for j in range(k) if not used[j]), key=lambda j: best_d[j]); used[v] = True; tree += best_d[v]
                for j in range(k):
                    if not used[j]:
                        w = dd(v, j)
                        if w < best_d[j]: best_d[j] = w
            W = max(W, tree)
        X += W
        X += drops      # M12 F2: no +1 for the loot `get`: `loot` is already in the den errand's commands
        T = R.g.turns
        kmin = R.k if R.k is not None else 0
        if R.L is None:
            ln = max(T + X - MAXD, T + drops)
        else:
            if R.D + sum(M.deepcmds[i] for i in rem) > MAXD: return 10 ** 9
            ln = R.L + R.N + drops
        return ln + ENDGAME_K + kmin

    def key(done):
        g = R.g
        return (g.loc.n, done, tuple(sorted(o.n for o in g.inventory)), R.banked,
                tuple(t.prop < 0 for t in g.treasures))

    def dominated(done):
        k = key(done); g = R.g
        if R.L is None:
            v = memo.get(k)
            if v is not None and (v[0] < g.turns if collect is not None else v[0] <= g.turns): return True
            memo[k] = (g.turns,)
            return False
        lst = memo.setdefault(("L",) + k, [])
        LN = R.L + R.N
        for a2, b2 in lst:
            if a2 <= LN and b2 <= R.D and (collect is None or (a2, b2) != (LN, R.D)): return True
        lst[:] = [(x, y) for x, y in lst if not (LN <= x and R.D <= y)] + [(LN, R.D)]
        return False

    def dfs(done, last_bank):
        nonlocal best, best_cmds, best_trips
        stats["nodes"] += 1
        if collect is not None and DEBUG and (bin(done).count("1") >= 36 or (seq and seq[-1] in ("emerald@99","get_vase@97") and bin(done).count("1") <= 35)):
            print("  node", bin(done).count("1"), seq[-4:], "lb", lower_bound(done, R.g.loc.n), "T", R.g.turns, "L", R.L, "D", R.D, flush=True)
        if collect is not None:
            pc = bin(done).count("1")
            if pc > stats["maxdone"]: stats["maxdone"] = pc; stats["missing_at_max"] = 0; missing_at_max[:] = [M.ids[i] for i in range(nall) if not done >> i & 1]
        if stats["nodes"] % 2000 == 0:
            if time.time() > deadline: timed_out[0] = True
            if len(memo) > MEMO_MAX:      # memory cap (OOM kill at ~4.7 GB, 00:22 2026-12-09): forget the oldest half of the
                for k_ in list(itertools.islice(memo, len(memo) // 2)): del memo[k_]   # visited states; only re-work, never a wrong answer
                stats["memo_trims"] += 1
        lb = lower_bound(done, R.g.loc.n)
        if timed_out[0]:
            cut_lb[0] = min(cut_lb[0], lb); return
        if lb >= best:
            stats["bound"] += 1
            if collect is not None and done == (1 << nall) - 1: stats[f"bound_at_full_lb{lb}_L{R.L}_N{R.N}_D{R.D}_T{R.g.turns}_k{R.k}"] += 1
            return
        if not NODOM and dominated(done): stats["dominated"] += 1; return
        if done == (1 << nall) - 1 and R.carried_treasures():
            # every errand done but treasures still carried: the last BANK (bug until 23:20 2026-12-08: the search
            # returned here, so it never completed a plan; every earlier result was the start plan's)
            if last_bank: stats["allcarried_lastbank"] += 1; return
            s0 = R.state(); seq.append("|BANK|")
            stats["final_bank_try"] += 1
            if R.bank(): stats["final_bank_ok"] += 1; dfs(done, True)
            seq.pop(); R.back(s0)
            return
        if done == (1 << nall) - 1:
            if not R.carried_treasures():
                tot = R.total()
                if collect is not None: stats["leaf"] += 1; stats[f"leaf_tot{tot}_k{R.k}_banked{R.banked}"] += 1
                if collect is not None and tot is not None and R.banked == ntre and tot + R.k <= collect:
                    h = hashlib.md5("\n".join(R.cmds).encode()).hexdigest()[:10]
                    if h not in collected and len(collected) < 5000:
                        ok, ev, cmds = check(M, R)
                        stats["check_ok" if ok else "check_fail"] += 1
                        if not ok: stats["fail:" + str(ev.get("errors") or ev.get("unbanked") or ev.get("carried_at_close"))[:60]] += 1
                        if ok and ev["turns"] != tot: stats[f"turns_mismatch_{ev['turns']}_vs_{tot}"] += 1
                        if ok and ev["turns"] == tot:
                            collected[h] = {"best_case": tot + R.k, "trips": seq_trips(seq), "cmds": list(R.cmds)}
                    return
                if tot is not None and R.banked == ntre and tot + R.k < best:
                    ok, ev, cmds = check(M, R)
                    stats["leaf_checked"] += 1
                    if ok and ev["turns"] == tot:
                        best, best_cmds, best_trips = tot + R.k, list(R.cmds), seq_trips(seq)
                        print(f"  better: {tot} dwarf-free, best case {best} (k {R.k}) after {stats['nodes']} nodes", flush=True)
                    else: stats["leaf_mismatch"] += 1
                return
        g = R.g; cur = g.loc.n
        if FORCE is not None:
            pos = len(seq)
            if pos < len(FORCE):
                nxt = FORCE[pos]
                print(f"  force pos {pos} next {nxt} lb {lb} T {R.g.turns} L {R.L} N {R.N} D {R.D} loc {cur}", flush=True)
                if nxt == "|BANK|":
                    s1 = R.state(); seq.append(nxt); ok = R.bank(); print("   bank", ok)
                    if ok: dfs(done, True)
                    seq.pop(); R.back(s1)
                else:
                    i = M.idx[nxt]; s1 = R.state(); seq.append(nxt); ok = R.errand(i); print("   errand", ok)
                    if ok: dfs(done | 1 << i, False)
                    seq.pop(); R.back(s1)
            return
        opts = []
        for i in range(nall):
            if done >> i & 1 or (M.needs[i] & ~done): continue
            opts.append((M.dist[cur][M.rooms_of[i][0]], i))
        opts.sort(reverse=FARFIRST)
        if R.carried_treasures() and not last_bank: opts.append((M.dist[cur][HOME], -1))
        for _d, i in opts:
            s = R.state()
            if i == -1:
                seq.append("|BANK|")
                if R.bank(): dfs(done, True)
            else:
                seq.append(M.ids[i])
                okE = R.errand(i)
                if DEBUG and seq[-2:] == ["emerald@99", "get_vase@97"]: print("  TRY vase after emerald ->", okE, "loc", R.g.loc.n, "inv", sorted(o.names[0] for o in R.g.inventory), "out", repr(R.g.output[:160]), "vase", R.g.vase.prop, [r.n for r in R.g.vase.rooms], R.g.vase.is_toting, flush=True)
                if okE: dfs(done | 1 << i, False)
            seq.pop(); R.back(s)

    def seq_trips(s):
        out, cur = [], []
        for x in s:
            if x == "|BANK|": out.append(cur); cur = []
            else: cur.append(x)
        return out

    if "--root-bound" in a:                  # imagined review i8 O4: the bound at the root, and its walking term
        lb0 = lower_bound(done0, R.g.loc.n)
        print(json.dumps({"fix_trips": fix, "root_bound": lb0, "no_walk_bound": NOWALK, "old_bound": OLDB, "no_tree_bound": NOTREE, "turns_so_far": R.g.turns, "maxd": MAXD,
                          "endgame_k": ENDGAME_K}), flush=True)
        return
    t0 = time.time()
    dfs(done0, bool(seq))
    secs = time.time() - t0
    complete = not timed_out[0]
    gap_lb = None if complete else min(cut_lb[0], best)
    if collect is not None:
        cf = (pathlib.Path(a[a.index("--out") + 1]).with_suffix(".collect.json") if "--out" in a   # 2026-12-12: --out no longer overwrites the shared file
              else C.DATA / f"graph_collect_fix{fix}_{collect}{'_maxd' + str(MAXD) if MAXD != 29 else ''}.json")
        cf.write_text(json.dumps({"made": C.now(), "fix": fix, "collect": collect, "complete": not timed_out[0],
                                  "plans": collected, "endgame": list(M.endgame)}) + "\n")
        print("stats", dict(stats), "missing at max", missing_at_max, "nall", nall, flush=True)
        print(f"T17 collect: {len(collected)} plans with best case <= {collect} ({'complete' if not timed_out[0] else 'stopped by the time limit'}); {cf.name}", flush=True)
        return
    res = {"ablation": {"no_dominance": NODOM, "no_walk_bound": NOWALK, "far_first": FARFIRST, "old_bound": OLDB, "no_tree_bound": NOTREE}, "fix_trips": fix, "errands": len(M.ids), "minutes": minutes, "seconds": round(secs, 1), "complete": complete,
           "best_case_total": best, "start_best_case": (t0s + R0.k) if t0s is not None else None, "lower_bound_if_incomplete": gap_lb,
           "stats": dict(stats), "best_trips": best_trips, "made": C.now()}
    tag = f"graph_search_fix{fix}"
    out = (pathlib.Path(a[a.index("--out") + 1]) if "--out" in a else C.DATA / f"{tag}{'_trial' if '--no-ledger' in a else ''}.json"); out.write_text(json.dumps(res, indent=1) + "\n")
    files = [str(out.relative_to(ROOT)) if out.is_relative_to(ROOT) else str(out)]
    if t0s is None or best < t0s + R0.k:
        h = hashlib.md5("\n".join(best_cmds).encode()).hexdigest()[:6]
        cf = C.TH / "candidates" / f"graph_{best}_{h}.txt"; cf.parent.mkdir(exist_ok=True)
        cf.write_text(f"# th_graph_search.py {tag}: best case {best} (dwarf-free + robbery cost); trips {json.dumps(best_trips)}\n"
                      + "\n".join(["axe-nothrow"] + best_cmds + list(M.endgame)) + "\n")
        files.append(str(cf.relative_to(ROOT)))
    verdict = (f"fix {fix} trips: " + (f"COMPLETE in {secs:.0f} s: best case {best} is optimal for this model" if complete else
               f"stopped after {secs:.0f} s: best case {best}, lower bound {gap_lb} (gap {best - gap_lb})")
               + f"; start plan {(t0s + R0.k) if t0s is not None else 'breaks the clock or fails the engine check'}; nodes {stats['nodes']}, cut by bound {stats['bound']}, dominated {stats['dominated']}")
    print("T1 graph search:", verdict, flush=True)
    if "--no-ledger" not in a:
        C.record_result("T1", "th_graph_search.py", {"fix": fix, "minutes": minutes, "start": sf.name},
                        {k: res[k] for k in ("complete", "best_case_total", "lower_bound_if_incomplete", "seconds")}, verdict, files)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): sys.exit(__doc__)
    {"validate": cmd_validate, "search": cmd_search}[a[0]](a[1:])
