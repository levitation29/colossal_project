#!/usr/bin/env python3
"""I30 (a') probe: follow one target plan (default FKT30 = start212) through ONE beam pass of th_search2 cabs and
report, layer by layer, where its prefix ranks among the children and why it is lost (width cut, dominance, bound).

    python3 -I tools_live/theory/i30_probe.py --start FILE --width W [--kcount] [--collect N] [--order lb|nok] [--out F]

--order lb  : the cabs order (lower bound incl. robbery turns so far, then turns)
--order nok : the lower bound WITHOUT the robbery turns so far (lb - k), then turns; the bound cut still uses lb
Only the ranking is changed; the pass is otherwise the cabs pass (same dominance, same bound, same width).
"""
import heapq, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_search2 as S, th_fast as F, th_graph_search as G


def main(a):
    S.setup()
    start = S.convert(json.loads(pathlib.Path(a[a.index("--start") + 1]).read_text()))
    width = int(a[a.index("--width") + 1]); order = a[a.index("--order") + 1] if "--order" in a else "lb"
    G.KCOUNT[0] = "--kcount" in a
    collect = int(a[a.index("--collect") + 1]) if "--collect" in a else 218
    M = G.Model(start); nall = len(M.ids)
    target = []
    for t in start: target += [M.idx[e] for e in t] + [-1]
    R = S.Run2(M); best = collect + 1
    root = (R.state(), list(R.cmds), [], 0, False)

    def load(node):
        s, cmds, _seq, _done, _lb = node
        F.restore(R.g, s[0]); R.L, R.N, R.D, R.k, _n, R.banked = s[1:]; R.cmds = list(cmds); R.bad = False

    def key(done):
        g = R.g
        return (g.loc.n, done, tuple(sorted(o.n for o in g.inventory)), R.banked, tuple(t.prop < 0 for t in g.treasures), R.k)

    apply = lambda act: R.bank() if act == -1 else R.errand(act)
    memo = {}; layer = [root]; rows = []; tpi = 0     # tpi: index of the target prefix in the layer
    for depth in range(len(target)):
        kids = []; tkid = None; tnote = ""
        for pi, node in enumerate(layer):
            _s, _c, seq, done, last_bank = node
            load(node); cur = R.g.loc.n
            acts = [i for i in range(nall) if not done >> i & 1 and not (M.needs[i] & ~done)]
            acts.sort(key=lambda i: M.dist[cur][M.rooms_of[i][0]])
            if R.carried_treasures() and not last_bank: acts.append(-1)
            first = True
            for act in acts:
                if not first: load(node)
                first = False
                is_t = pi == tpi and act == target[depth]
                if not apply(act):
                    if is_t: tnote = "errand refused"
                    continue
                nd = done if act == -1 else done | 1 << act
                lb = S.lower_bound(M, R, nd, nall)
                if lb >= best:
                    if is_t: tnote = f"bound {lb}"
                    continue
                k = key(nd); g = R.g
                if R.L is None:
                    v = memo.get(k)
                    if v is not None and v <= g.turns:
                        if is_t: tnote = "dominated"
                        continue
                    memo[k] = g.turns
                else:
                    lst = memo.setdefault(("L",) + k, []); LN = R.L + R.N
                    if any(a2 <= LN and b2 <= R.D for a2, b2 in lst):
                        if is_t: tnote = "dominated (L)"
                        continue
                    lst[:] = [(x, y) for x, y in lst if not (LN <= x and R.D <= y)] + [(LN, R.D)]
                kk = R.k or 0
                rk = (lb - kk if order == "nok" else lb, g.turns, pi, act)
                kids.append(rk)
                if is_t: tkid = rk; tlb = (lb, kk, g.turns)
        if tkid is None:
            rows.append({"depth": depth, "lost": tnote or "not generated"}); break
        rank = sum(1 for x in kids if x < tkid)
        rows.append({"depth": depth, "errand": "BANK" if target[depth] == -1 else M.ids[target[depth]],
                     "rank": rank, "kids": len(kids), "lb": tlb[0], "k": tlb[1], "turns": tlb[2]})
        print(rows[-1], flush=True)
        if rank >= width:
            rows[-1]["lost"] = "width cut"; print("  LOST: width cut", flush=True); break
        kids = heapq.nsmallest(width, kids)
        nxt = []; new_t = None
        for lb, _t, pi, act in kids:
            node = layer[pi]; load(node)
            if not apply(act): continue
            if (lb, _t, pi, act) == tkid: new_t = len(nxt)
            nxt.append((R.state(), list(R.cmds), node[2] + ["|BANK|" if act == -1 else M.ids[act]],
                        node[3] if act == -1 else node[3] | 1 << act, act == -1))
        layer = nxt; tpi = new_t
    out = {"order": order, "width": width, "kcount": G.KCOUNT[0], "collect": collect,
           "survived": all("lost" not in r for r in rows) and len(rows) == len(target), "rows": rows}
    print("SURVIVED" if out["survived"] else f"LOST at depth {rows[-1]['depth']}: {rows[-1].get('lost')}")
    if "--out" in a: pathlib.Path(a[a.index("--out") + 1]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
