#!/usr/bin/env python3
"""Room-specific DWARF ESCAPE PLANS for a chain (colossal_strategy.md §3).

    python3 -I colossal_escape.py <chain>_replay.txt            # writes <chain>_escapes.json
    python3 -I colossal_escape.py <chain>_replay.txt --markdown # table for the plan pages

Source rules (game.py, colossal_strategy.md §2): a follower throws only on a stationary motion
turn (a block, `throw axe`, `look`, `water plant`) and blocks only an EXACT
backtrack; a room with loc < 15 (the building) drops every follower. So a
follower costs nothing until the plan reaches a backtrack or a water/look
turn, and an escape that walks FORWARD (never into the room just left) to a
magic word home, waits there for the dwarves to wander off, and walks back,
removes it at no knife risk except an arrival in an occupied room.

For every replay command whose room is in dwarf territory this computes:
  exposures  knife spots ahead before the plan's own next trip home
  out        no-backtrack route from here to `plugh` (Y2) or `xyzzy` (debris
             room), ending in the magic word
  back       the magic word back plus the route to this room
  cost       len(out) + len(back) turns, plus the wait (set by the engine
             sweep, ESCAPE_WAIT in colossal_replay.py)

The engine policy "escape" (colossal_replay.py --policy escape) plays these
rows; its sweep sets the trigger (followers, exposures) and the wait.
Measured 2026-12-06: every escape policy is worse than the one-throw rule
(colossal_strategy.md §3), so plans do not print these rows.

ENFORCES: none — offline analysis; never touches the bot
"""
import collections
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SHED_WORDS = ("plugh", "xyzzy")
# Stationary MOTION turns only: the engine moves dwarves only inside move_to.
# `wait-closing`/`wait` play `inventory` in colossal_replay.py (no dwarf turn),
# so they are not knife spots (knife model fix, 2026-12-07).
STATIONARY = ("water", "pour", "look", "bait")


def _load(name):
    sp = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def world():
    """The map graph, overlaid on the source's UNCONDITIONAL travel table.

    The map only holds edges we walked; an escape needs every exit (R32 `e`
    to R31 was never walked). Source rows with a condition (M > 0: a
    probability, an object, a prop) are left out. The map wins where both
    have the edge. Every route is then checked by playing it in the engine.
    """
    cr = _load("colossal_route")
    graph, *_ = cr.load_world()
    cs = cr._load_source()
    D = cs.load()
    loc2r = cs.loc_to_r(D)
    r2loc = {r: loc for loc, r in loc2r.items()}
    name = lambda l: loc2r.get(l, f"L{l}")
    words = {}
    for n, ws in D["vocab"].items():
        if n < 1000:                       # motion verbs only
            full = [D["longw"].get(w, w) for w in ws]
            words[n] = min(full, key=len)
    merged = collections.defaultdict(dict)
    for x, y, verbs in D["edges"]:
        if y >= 1000 or y > 140 or x > 140:   # conditional / special / message
            continue
        for v in verbs:
            if v in words:
                merged[name(x)].setdefault(words[v], name(y))
    mapgraph = {r: dict(ex) for r, ex in graph.items()}
    for r, ex in graph.items():
        # a source word whose destination the map already reaches is dropped,
        # so a route reads `u` (walked) rather than `climb` (same exit)
        mapped = set(ex.values())
        merged[r] = {w: d for w, d in merged[r].items() if d not in mapped}
        merged[r].update(ex)
    return cr, merged, r2loc, D["nodwarf"], mapgraph


def area_fn(r2loc, nodwarf):
    def area(r):
        loc = r2loc.get(r)
        if loc is None:
            return "dwarf"
        if loc < 15:
            return "shed"
        return "none" if loc in nodwarf else "dwarf"
    return area


def rooms_along(cmds, graph, start="R02"):
    """Room after each command, walking the map graph; non-moves stay put."""
    room, out = start, []
    for c in cmds:
        nxt = graph.get(room, {}).get(c.strip().lower())
        if nxt:
            room = nxt
        out.append(room)
    return out


def exposures_ahead(i, cmds, rooms, area):
    """Knife spots from command i+1 until the plan next reaches a shed room:
    water/look turns, and moves back into the previous DISTINCT room."""
    n = 0
    hist = [rooms[i]]
    k = i - 1
    while k >= 0 and rooms[k] == rooms[i]:
        k -= 1
    if k >= 0:
        hist.insert(0, rooms[k])
    for j in range(i + 1, len(cmds)):
        if area(rooms[j]) == "shed":
            break
        w = cmds[j].strip().lower().split()[:1]
        if rooms[j] == hist[-1]:
            if w and w[0] in STATIONARY and area(rooms[j]) == "dwarf":
                n += 1
            continue
        if len(hist) >= 2 and rooms[j] == hist[-2] and area(rooms[j]) == "dwarf":
            n += 1
        hist.append(rooms[j])
    return n


def escape_route(graph, area, here, prev):
    """BFS over (room, came_from): never step into the room just left; end
    with a magic word that lands in a shed room."""
    start = (here, prev)
    q = collections.deque([start])
    seen = {start: None}
    while q:
        room, came = q.popleft()
        for cmd, nxt in sorted(graph.get(room, {}).items()):
            if cmd in SHED_WORDS and area(nxt) == "shed":
                path, node = [cmd], (room, came)
                while seen[node] is not None:
                    pnode, pcmd = seen[node]
                    path.append(pcmd)
                    node = pnode
                return list(reversed(path)), cmd
            if nxt == came or nxt == room or area(nxt) != "dwarf":
                continue
            st = (nxt, room)
            if st not in seen:
                seen[st] = ((room, came), cmd)
                q.append(st)
    return None, None


def route(graph, src, dst):
    q = collections.deque([src])
    seen = {src: None}
    while q:
        r = q.popleft()
        if r == dst:
            path = []
            while seen[r] is not None:
                r, c = seen[r]
                path.append(c)
            return list(reversed(path))
        for cmd, nxt in sorted(graph.get(r, {}).items()):
            if nxt not in seen:
                seen[nxt] = (r, cmd)
                q.append(nxt)
    return None


def replay_lib():
    """colossal_replay.py's functions without running its CLI."""
    src = (HERE / "colossal_replay.py").read_text()
    cut = src.index("\nap = argparse.ArgumentParser()")
    ns = {"__file__": str(HERE / "colossal_replay.py"), "__name__": "replaylib"}
    exec(compile(src[:cut], str(HERE / "colossal_replay.py"), "exec"), ns)
    return ns


def engine_rooms(cmds, r2loc, seeds=range(0, 60)):
    """Room after each planned command, from the first engine seed that plays
    the whole chain to 350 (dwarf blocks are resent, so the path is the plan's
    own). Locs our map does not name (maze) keep their loc number as id."""
    R = replay_lib()
    R["POLICY"] = "smart"
    loc2r = {v: k for k, v in r2loc.items()}
    for s in seeds:
        g, n, out, st = R["run"](cmds, s)
        if g.compute_score()[0] == 350:
            locs = list(R["LOCS"]) + [g.loc.n]
            return [loc2r.get(l, f"L{l}") for l in locs[:len(cmds)]], s
    raise SystemExit("no engine seed reached 350; cannot fix the rooms")


def verify(R, cmds, seed, i, out, back):
    """Play the plan to step i in the engine, then the escape: it must land
    in a shed room (loc < 15) and the way back must end where it started."""
    g, *_ = R["run"](cmds[:i + 1], seed)
    start = g.loc.n
    for w in out:
        g.output = ""
        g.do_command(w.split())
        if g.yesno_callback:
            g.do_command(["no"])
    if g.loc.n >= 15 or g.is_done:
        return False
    for w in back:
        g.output = ""
        g.do_command(w.split())
        if g.yesno_callback:
            g.do_command(["no"])
    return g.loc.n == start and not g.is_done


def build(replay):
    cr, merged, r2loc, nodwarf, mapgraph = world()
    area = area_fn(r2loc, nodwarf)
    cmds = [l.strip() for l in replay.read_text().splitlines()
            if l.strip() and not l.startswith("#")]
    rooms, seed = engine_rooms(cmds, r2loc)
    R = replay_lib()
    R["POLICY"] = "smart"
    rows = []
    endgame = next((k for k, c in enumerate(cmds)
                    if c.lower().startswith("wait-closing")), len(cmds))
    for i, (c, room) in enumerate(zip(cmds, rooms)):
        if i >= endgame - 3:        # leg E: `plugh` is refused once closing
            break
        if area(room) != "dwarf":
            continue
        prev = rooms[i - 1] if i else "R02"
        if prev == room:          # an action: the room you came from is earlier
            k = i - 1
            while k > 0 and rooms[k - 1] == room:
                k -= 1
            prev = rooms[k - 1] if k > 0 else "R02"
        ex = exposures_ahead(i, cmds, rooms, area)
        if ex == 0:
            continue                 # nothing ahead for a follower to exploit
        found = None
        for graph in (mapgraph, merged):        # walked edges first
            out, word = escape_route(graph, area, room, prev)
            if not out:
                continue
            back_word_from = {"plugh": "R21", "xyzzy": "R08"}[word]
            back_path = route(graph, back_word_from, room)
            if back_path is None:
                continue
            back = [word] + back_path
            if verify(R, cmds, seed, i, out, back):
                found = (out, back)
                break
        if not found:
            continue
        out, back = found
        rows.append({"i": i, "cmd": c, "room": room, "exposures": ex,
                     "out": out, "back": back, "verified_seed": seed,
                     "cost": len(out) + len(back)})
    return rows


def _last_room(graph, room, path):
    for c in path:
        room = graph[room][c]
    return room


def markdown(rows):
    L = ["| Replay # | After `cmd` | Room | Knife spots ahead | Escape (no backtrack) | Back | Turns + wait |",
         "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["exposures"] == 0:
            continue
        L.append(f"| {r['i'] + 1} | `{r['cmd']}` | {r['room']} | {r['exposures']} | "
                 f"`{' '.join(r['out'])}` | `{' '.join(r['back'])}` | {r['cost']} |")
    return "\n".join(L)


def main():
    rp = pathlib.Path(sys.argv[1])
    rows = build(rp)
    out = rp.with_name(rp.name.replace("_replay.txt", "_escapes.json"))
    out.write_text(json.dumps(rows, indent=1))
    if "--markdown" in sys.argv:
        print(markdown(rows))
    print(f"wrote {out.name}: {len(rows)} rows, "
          f"{sum(1 for r in rows if r['exposures'])} with knife spots ahead",
          file=sys.stderr)


if __name__ == "__main__":
    main()
