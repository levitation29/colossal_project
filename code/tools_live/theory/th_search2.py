#!/usr/bin/env python3
"""Errand model v2 and complete anytime beam search (CABS) for the dwarf-free plan (Kevin 2026-12-13 18:32).

    python3 -I tools_live/theory/th_search2.py realise  --start FILE [--write REPLAY]
    python3 -I tools_live/theory/th_search2.py dfs      --start FILE [th_graph_search.py search flags: --fix K --minutes M ...]
    python3 -I tools_live/theory/th_search2.py cabs     --start FILE [--fix K] [--minutes M] [--width0 W] [--wmax W] [--kcount] [--order lb|nok] [--collect N] [--out FILE]
    python3 -I tools_live/theory/th_search2.py lns      --start FILE [--minutes M] [--seed S] [--kcount] [--out FILE]
    python3 -I tools_live/theory/th_search2.py convert  --start FILE --out FILE     (a v1 plan -> the v2 errand ids)

WHY   th_graph_search.py (v1) searches orders of a FIXED errand list. Three things in that list are choices, not
      rules of the game, and v1 could not change them:
        1. the rod (get rod, wave rod, drop rod): the diamonds are also reached on foot through the crossover and the
           west end of the Hall of Mists, so the rod is not needed at all;
        2. where and whether the dead tools are dropped (cage, bottle, keys): they only have to leave the hands before
           the plover squeeze or when the hands are full;
        3. where the lamp is switched on (v1: only in the debris room).
MODEL v2 = v1 (same engine, same walking, same closing-clock formula) with these rules in the Run:
        - `on lamp` is said on arriving in the first dark room with the lamp off (1 turn); a dark room without the
          lamp ends the plan (v1 allowed dark walking: it had no rule);
        - at the Alcove, before the squeeze, every dead tool carried is dropped (1 turn each); a tool still needed,
          the pillow or a treasure in the hands refuses the errand;
        - a `get` with full hands (7) first drops one dead tool (1 turn);
        - dead = cage after the snake is gone, bottle after the door is oiled, keys after the chain is unlocked, rod.
      The errands `on_lamp@11`, `drop_bottle@72`, `drop_keys@72`, `drop_rod@3`, `get_rod@11`, `wave_rod@17` are not
      in a v2 plan; `free_bird+@19` (free bird, drop cage) becomes `free_bird@19` (free bird).
      Every finished plan is replayed in colossal_clock_eval (the engine's verdict), as in v1.
SEARCH cabs: complete anytime beam search (Zhang 1998) as configured by Kuroiwa and Beck (ICAPS 2023) after
      Libralesso et al.: beam search layer by layer (one errand or BANK per layer) with the v1 lower
      bound and dominance, the beam width doubled after every pass. A pass that never cuts a layer by width has
      searched everything: the best plan is then optimal for the model.
      dfs: the v1 depth-first search run on the v2 model.
OUT   prints; --out writes JSON; an improving plan is written as tools_live/theory/candidates/v2_<total>_<hash>.txt
"""
import collections, hashlib, heapq, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C, th_fast as F, th_graph_search as G

V2DIR = C.DATA / "errands_v2"
DROPPED = {"on_lamp@11", "drop_bottle@72", "drop_keys@72", "drop_rod@3", "get_rod@11", "wave_rod@17"}
RENAME = {"free_bird+@19": "free_bird@19"}


def make_catalog():
    """The v2 catalog: the v1 file plus `free_bird@19`; written next to the data so th_graph_search can load it."""
    cat = json.loads((G.Z / "z_cdt_errands.json").read_text())
    E = cat["errands"]
    fb = json.loads(json.dumps(E["free_bird+@19"])); fb["id"] = "free_bird@19"; fb["steps"] = [[19, ["free bird"]]]
    E["free_bird@19"] = fb
    for e in E.values():
        e["needs"] = [RENAME.get(n, n) for n in e["needs"] if n not in DROPPED]
    V2DIR.mkdir(parents=True, exist_ok=True)
    (V2DIR / "z_cdt_errands.json").write_text(json.dumps(cat))
    G.Z = V2DIR


def convert(trips):
    return [t2 for t2 in ([RENAME.get(e, e) for e in t if e not in DROPPED] for t in trips) if t2]


BASE = G.Run          # th_graph_search.Run itself (G.Run is pointed at Run2 by setup())


class Run2(BASE):
    bad = False

    def back(self, s):
        super().back(s); self.bad = False

    def dead_tools(self):
        g = self.g; out = []
        for o in g.inventory:
            n = o.names[0]
            if n == "cage" and not g.bird.is_toting and not g.snake.rooms: out.append("cage")
            elif n == "bottle" and g.door.prop == 1: out.append("bottle")
            elif n == "keys" and g.chain.prop == 0: out.append("keys")
            elif n == "rod": out.append("rod")
        return out

    def move(self, path):
        g = self.g
        for step in path:
            if self.bad: return
            super().move([step])
            if g.is_dark:
                if g.lamp.is_toting and not g.lamp.prop: BASE.do(self, "on lamp")
                if g.is_dark: self.bad = True

    def walk(self, target, fee=False):
        r = super().walk(target, fee=fee)
        return False if self.bad else r

    def do(self, c):
        g = self.g
        if c.startswith("get ") and c not in ("get water", "get oil") and len(g.inventory) >= 7:
            d = self.dead_tools()
            if d and not BASE.do(self, "drop " + d[0]): return False
        return BASE.do(self, c)

    def errand(self, i):
        M = self.M; g = self.g
        if M.ids[i] == "emerald@99":
            if not self.walk(99): return False
            dead = set(self.dead_tools())
            for o in list(g.inventory):
                n = o.names[0]
                if n == "lamp" or o is g.water or o is g.oil: continue
                if n not in dead: return False            # a treasure, the pillow or a tool still needed: no squeeze
            for n in sorted(dead):
                if not BASE.do(self, "drop " + n): return False
        ok = super().errand(i)
        return ok and not self.bad


def setup():
    make_catalog(); G.Run = Run2


def lower_bound(M, R, done, nall):
    """The v1 bound (th_graph_search.cmd_search.lower_bound, corrected walking term of 2026-12-12), outside the closure."""
    cur = R.g.loc.n
    rem = [i for i in range(nall) if not done >> i & 1]
    X = sum(M.cmdturns[i] + M.intra[i] for i in rem)
    sites = {M.rooms_of[i][0] for i in rem} - {cur}
    drops = M.ntre - R.banked
    if drops: sites.add(G.HOME)
    cand = sites | {cur, G.HOME}
    for i in rem: cand |= M.comp[i]
    W = sum(min((M.dist[u][s] for u in cand if u != s), default=0) for s in sites)
    if rem:
        nodes = list(rem); extra = [cur] + ([G.HOME] if drops else []); k = len(nodes) + len(extra); nn = len(nodes)

        def dd(x, y):
            if x < nn and y < nn: return min(M.cdist[nodes[x]][nodes[y]], M.cdist[nodes[y]][nodes[x]])
            if x >= nn and y >= nn:
                p, q = extra[x - nn], extra[y - nn]; return min(M.dist[p][q], M.dist[q][p])
            if x >= nn: x, y = y, x
            r = extra[y - nn]; return min(min(M.dist[r][b], M.dist[b][r]) for b in M.comp[nodes[x]])
        INF = 10 ** 6; bd = [INF] * k; used = [False] * k; bd[nn] = 0; tree = 0
        for _ in range(k):
            v = min((j for j in range(k) if not used[j]), key=lambda j: bd[j]); used[v] = True; tree += bd[v]
            for j in range(k):
                if not used[j]:
                    w = dd(v, j)
                    if w < bd[j]: bd[j] = w
        W = max(W, tree)
    X += W + drops
    T = R.g.turns; kmin = R.k if R.k is not None else 0
    if R.L is None: ln = max(T + X - G.MAXD, T + drops)
    else:
        if R.D + sum(M.deepcmds[i] for i in rem) > G.MAXD: return 10 ** 9
        ln = R.L + R.N + drops
    return ln + G.ENDGAME_K + kmin


def seq_trips(s):
    out, cur = [], []
    for x in s:
        if x == "|BANK|": out.append(cur); cur = []
        else: cur.append(x)
    return out


def cmd_cabs(a):
    setup()
    start = convert(json.loads(pathlib.Path(a[a.index("--start") + 1]).read_text()))
    fix = int(a[a.index("--fix") + 1]) if "--fix" in a else 0
    minutes = float(a[a.index("--minutes") + 1]) if "--minutes" in a else 30
    width = int(a[a.index("--width0") + 1]) if "--width0" in a else 64
    wmax = int(a[a.index("--wmax") + 1]) if "--wmax" in a else 10 ** 9
    G.KCOUNT[0] = "--kcount" in a
    # --order nok (I30, 2026-12-16): rank a layer by the bound WITHOUT the robbery turns already paid. With --kcount
    # the bound charges a robbed node its k at once, an unrobbed one nothing, so FKT30 (robbed at the end of trip 1)
    # ranked 11,945 of 16,423 at the den layer (i30_probe.py). The bound cut is unchanged; only the ranking moves.
    NOK = "--order" in a and a[a.index("--order") + 1] == "nok"
    M = G.Model(start); nall = len(M.ids); FULL = (1 << nall) - 1
    R0, why = G.realise(M, start)
    best = 10 ** 9; best_trips = None; best_cmds = None
    if R0 is not None and R0.total() is not None and R0.banked == M.ntre and G.check(M, R0)[0]:
        best = R0.total() + R0.k; best_trips = start; best_cmds = list(R0.cmds)
    if "--bar" in a: best = int(a[a.index("--bar") + 1]) + 1      # look for plans at or under this total
    collect = int(a[a.index("--collect") + 1]) if "--collect" in a else None   # keep EVERY plan found at or under this total
    collected = {}
    if collect is not None: best = collect + 1
    print(f"cabs v2: {nall} errands, fix {fix}, start {'fails: ' + why if R0 is None else R0.total()} "
          f"best case {best} (k {R0.k if R0 else None}, kcount {G.KCOUNT[0]})", flush=True)
    R = Run2(M); seq0 = []
    for t in start[:fix]:
        for e in t:
            assert R.errand(M.idx[e]); seq0.append(e)
        assert R.bank(); seq0.append("|BANK|")
    done0 = sum(1 << M.idx[e] for e in seq0 if e != "|BANK|")
    root = (R.state(), list(R.cmds), list(seq0), done0, bool(seq0))
    deadline = time.time() + minutes * 60; t0 = time.time(); stats = collections.Counter(); complete = False

    def load(node):
        s, cmds, _seq, _done, _lb = node
        F.restore(R.g, s[0]); R.L, R.N, R.D, R.k, _n, R.banked = s[1:]; R.cmds = list(cmds); R.bad = False

    def key(done):
        g = R.g
        return (g.loc.n, done, tuple(sorted(o.n for o in g.inventory)), R.banked, tuple(t.prop < 0 for t in g.treasures), R.k)

    def apply(act):
        return R.bank() if act == -1 else R.errand(act)

    while time.time() < deadline and width <= wmax:
        memo = {}; layer = [root]; cut = False; depth = 0; tpass = time.time()
        while layer and time.time() < deadline:
            kids = []
            for pi, node in enumerate(layer):
                _s, _cmds, seq, done, last_bank = node
                load(node); cur = R.g.loc.n
                acts = [i for i in range(nall) if not done >> i & 1 and not (M.needs[i] & ~done)]
                acts.sort(key=lambda i: M.dist[cur][M.rooms_of[i][0]])
                if R.carried_treasures() and not last_bank: acts.append(-1)
                first = True
                for act in acts:
                    if not first: load(node)
                    first = False
                    stats["tried"] += 1
                    if not apply(act): continue
                    nd = done if act == -1 else done | 1 << act
                    lb = lower_bound(M, R, nd, nall)
                    if lb >= best: stats["bound"] += 1; continue
                    k = key(nd); g = R.g
                    if R.L is None:
                        v = memo.get(k)
                        if v is not None and v <= g.turns: stats["dominated"] += 1; continue
                        memo[k] = g.turns
                    else:
                        lst = memo.setdefault(("L",) + k, []); LN = R.L + R.N
                        if any(a2 <= LN and b2 <= R.D for a2, b2 in lst): stats["dominated"] += 1; continue
                        lst[:] = [(x, y) for x, y in lst if not (LN <= x and R.D <= y)] + [(LN, R.D)]
                    if nd == FULL and not R.carried_treasures():
                        tot = R.total()
                        if collect is not None:
                            if tot is not None and R.banked == M.ntre and tot + R.k <= collect:
                                h = hashlib.md5("\n".join(R.cmds).encode()).hexdigest()[:10]
                                if h not in collected:
                                    ok, ev, _c = G.check(M, R)
                                    if ok and ev["turns"] == tot:
                                        collected[h] = {"dwarf_free": tot, "k": R.k, "D": R.D, "cmds": list(R.cmds),
                                                        "trips": seq_trips(seq + ["|BANK|"] if act == -1 else seq)}
                            continue
                        if tot is not None and R.banked == M.ntre and tot + R.k < best:
                            ok, ev, _c = G.check(M, R)
                            if ok and ev["turns"] == tot:
                                best = tot + R.k; best_cmds = list(R.cmds); best_trips = seq_trips(seq + ["|BANK|"] if act == -1 else seq)
                                print(f"  better: {tot} dwarf-free, best case {best} (k {R.k}) width {width} depth {depth} "
                                      f"after {time.time() - t0:.0f} s", flush=True)
                            else: stats["leaf_mismatch"] += 1
                        continue
                    kids.append((lb - (R.k or 0) if NOK else lb, g.turns, pi, act))
            if len(kids) > width:
                kids = heapq.nsmallest(width, kids); cut = True
            nxt = []
            for lb, _t, pi, act in kids:
                node = layer[pi]; load(node)
                if not apply(act): continue
                nxt.append((R.state(), list(R.cmds), node[2] + ["|BANK|" if act == -1 else M.ids[act]],
                            node[3] if act == -1 else node[3] | 1 << act, act == -1))
            layer = nxt; depth += 1
            if len(M.bfs_cache) > 6000: M.bfs_cache.clear()      # the path tables are the memory (2.8 GB at width 2048 before this cap)
        timed = time.time() >= deadline
        print(f"  pass width {width}: {time.time() - tpass:.0f} s, depth {depth}, best case {best}, "
              f"{'cut by width' if cut else 'NOT cut: complete'}{' (time limit)' if timed else ''}", flush=True)
        if not cut and not timed: complete = True; break
        width *= 2
    if collect is not None:
        of = pathlib.Path(a[a.index("--out") + 1]) if "--out" in a else C.DATA / f"v2_collect_fix{fix}_{collect}.json"
        of.write_text(json.dumps({"made": C.now(), "fix": fix, "collect": collect, "complete": complete, "endgame": list(M.endgame),
                                  "plans": collected}) + "\n")
        print(f"cabs v2 collect: {len(collected)} plans at or under {collect} (best case); {of.name}; {dict(stats)}", flush=True)
        return
    res = {"made": C.now(), "model": "v2", "fix": fix, "errands": nall, "kcount": G.KCOUNT[0], "minutes": minutes,
           "seconds": round(time.time() - t0, 1), "complete": complete, "best_case_total": best, "best_trips": best_trips,
           "last_width": width, "stats": dict(stats)}
    if best_cmds is not None and (R0 is None or best_cmds != list(R0.cmds)):
        h = hashlib.md5("\n".join(best_cmds).encode()).hexdigest()[:6]
        cf = C.TH / "candidates" / f"v2_{best}_{h}.txt"; cf.parent.mkdir(exist_ok=True)
        cf.write_text(f"# th_search2.py cabs fix {fix}: best case {best}; trips {json.dumps(best_trips)}\n"
                      + "\n".join(["axe-nothrow"] + best_cmds + list(M.endgame)) + "\n")
        res["candidate"] = cf.name
    if "--out" in a: pathlib.Path(a[a.index("--out") + 1]).write_text(json.dumps(res, indent=1) + "\n")
    print(f"cabs v2: fix {fix}: {'COMPLETE: optimal for the v2 model' if complete else 'stopped'}; best case {best}; "
          f"trips {json.dumps(best_trips)}; {dict(stats)}", flush=True)


def cmd_realise(a):
    setup()
    start = convert(json.loads(pathlib.Path(a[a.index("--start") + 1]).read_text()))
    G.KCOUNT[0] = "--kcount" in a
    M = G.Model(start); R, why = G.realise(M, start)
    if R is None: sys.exit("fails in the v2 model: " + why)
    ok, ev, cmds = G.check(M, R)
    print(json.dumps({"model_total": R.total(), "k": R.k, "D": R.D, "turns_at_last_drop": R.g.turns, "engine_turns": ev["turns"],
                      "engine_ok": ok, "errors": ev["errors"][:2], "trips": start}))
    print(" ".join(R.cmds))
    if "--write" in a:
        pathlib.Path(a[a.index("--write") + 1]).write_text("# th_search2.py realise: " + json.dumps(start) + "\n"
                                                           + "\n".join(["axe-nothrow"] + R.cmds + list(M.endgame)) + "\n")


def cmd_dfs(a):
    setup()
    sf = pathlib.Path(a[a.index("--start") + 1]); tmp = V2DIR / ("start_" + sf.name)
    tmp.write_text(json.dumps(convert(json.loads(sf.read_text()))))
    a = list(a); a[a.index("--start") + 1] = str(tmp)
    if "--no-ledger" not in a: a.append("--no-ledger")
    G.cmd_search(a)


def cmd_lns(a):
    """Local search over whole plans: move one errand, a run of 2-3 errands or a BANK anywhere (other trips included),
    first improvement, equal-total moves allowed onto plans not yet visited, random double moves when stuck."""
    import random
    setup()
    start = convert(json.loads(pathlib.Path(a[a.index("--start") + 1]).read_text()))
    minutes = float(a[a.index("--minutes") + 1]) if "--minutes" in a else 20
    rng = random.Random(int(a[a.index("--seed") + 1]) if "--seed" in a else 1)
    G.KCOUNT[0] = "--kcount" in a
    M = G.Model(start); B = "|BANK|"
    need = {e: [n for n in M.E[e]["needs"] if n in M.idx] for e in M.ids}
    cache = {}; stats = collections.Counter()

    def trips_of(p):
        return seq_trips(p)

    def score(p):
        t = tuple(p); v = cache.get(t)
        if v is not None: return v
        pos = {e: i for i, e in enumerate(p) if e != B}; v = None
        if p[-1] == B and p[0] != B and all(x != B or y != B for x, y in zip(p, p[1:])) \
                and all(pos[n] < pos[e] for e in pos for n in need[e]):
            stats["realised"] += 1
            R, _why = G.realise(M, trips_of(p))
            if R is not None and R.total() is not None and R.banked == M.ntre:
                v = (R.total() + R.k, R.total(), R.k, R.D)
        if len(cache) > 400000: cache.clear()
        cache[t] = v if v is not None else False
        return cache[t]

    def neighbours(p):
        n = len(p); out = []
        for L in (1, 2, 3):
            for i in range(n - L + 1):
                seg = p[i:i + L]; rest = p[:i] + p[i + L:]
                for j in range(len(rest) + 1):
                    if j == i: continue
                    out.append(rest[:j] + seg + rest[j:])
        for i in range(1, n):                 # a new BANK
            if p[i] != B and p[i - 1] != B: out.append(p[:i] + [B] + p[i:])
        for i in range(n - 1):                # drop a BANK
            if p[i] == B: out.append(p[:i] + p[i + 1:])
        for i in range(n):                    # swap two errands
            for j in range(i + 1, n):
                if p[i] != B and p[j] != B: q = list(p); q[i], q[j] = q[j], q[i]; out.append(q)
        rng.shuffle(out)
        return out

    cur = []
    for t in start: cur += t + [B]
    cs = score(cur)
    if not cs: sys.exit("the start plan fails in the v2 model")
    best, bs = list(cur), cs; visited = {tuple(cur)}; ties = {tuple(cur): cs}
    print(f"lns v2: {len(M.ids)} errands, start best case {cs[0]} (dwarf-free {cs[1]}, k {cs[2]}, D {cs[3]}), kcount {G.KCOUNT[0]}", flush=True)
    deadline = time.time() + minutes * 60; t0 = time.time()
    while time.time() < deadline:
        moved = False
        for q in neighbours(cur):
            if time.time() > deadline: break
            tq = tuple(q)
            if tq in visited: continue
            s = score(q)
            if not s: continue
            if s[0] < cs[0] or (s[0] == cs[0] and rng.random() < 0.5):
                visited.add(tq); cur, cs = q, s; moved = True
                if s[0] < bs[0]:
                    R, _w = G.realise(M, trips_of(q)); ok, ev, _c = G.check(M, R)
                    if ok and ev["turns"] == s[1]:
                        best, bs = list(q), s; ties = {}
                        print(f"  better: best case {s[0]} (dwarf-free {s[1]}, k {s[2]}, D {s[3]}) after {time.time() - t0:.0f} s: "
                              f"{json.dumps(trips_of(q))}", flush=True)
                    else:
                        stats["engine_refused"] += 1; cache[tq] = False; cur, cs = list(best), bs; continue
                if s[0] == bs[0] and len(ties) < 3000: ties[tq] = s
                break
        if not moved:                          # stuck: restart from the best with a random double move
            stats["kicks"] += 1
            cur, cs = list(best), bs
            for _ in range(2):
                nb = neighbours(cur)
                for q in nb[:200]:
                    s = score(q)
                    if s and s[0] <= bs[0] + 6: cur, cs = q, s; break
            visited.add(tuple(cur))
    R, _w = G.realise(M, trips_of(best))
    h = hashlib.md5("\n".join(R.cmds).encode()).hexdigest()[:6]
    cf = C.TH / "candidates" / f"v2_{bs[0]}_{h}.txt"; cf.parent.mkdir(exist_ok=True)
    cf.write_text(f"# th_search2.py lns: best case {bs[0]} (dwarf-free {bs[1]}, k {bs[2]}); trips {json.dumps(trips_of(best))}\n"
                  + "\n".join(["axe-nothrow"] + R.cmds + list(M.endgame)) + "\n")
    res = {"made": C.now(), "model": "v2", "kcount": G.KCOUNT[0], "minutes": minutes, "best_case_total": bs[0], "dwarf_free": bs[1],
           "k": bs[2], "D": bs[3], "best_trips": trips_of(best), "candidate": cf.name, "stats": dict(stats),
           "ties": [{"trips": trips_of(list(t)), "D": v[3], "k": v[2]} for t, v in list(ties.items())[:300]]}
    if "--out" in a: pathlib.Path(a[a.index("--out") + 1]).write_text(json.dumps(res) + "\n")
    print(f"lns v2: best case {bs[0]} (dwarf-free {bs[1]}, k {bs[2]}, D {bs[3]}); {len(ties)} plans at that total; {dict(stats)}; {cf.name}", flush=True)
    print(json.dumps(trips_of(best)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): sys.exit(__doc__)
    if a[0] == "convert":
        pathlib.Path(a[a.index("--out") + 1]).write_text(json.dumps(convert(json.loads(pathlib.Path(a[a.index("--start") + 1]).read_text()))))
    else:
        {"cabs": cmd_cabs, "realise": cmd_realise, "dfs": cmd_dfs, "lns": cmd_lns}[a[0]](a[1:])
