#!/usr/bin/env python3
"""Point-of-use lookups in the GAME'S OWN DATA (source/advent.dat).

WHY THIS EXISTS. Run 9's dwarf model (a 40%-per-turn shed rate, "walk ~3.1%
vs fight ~3.4%") was fitted to our log, and antigravity refuted it from the
source in three lines. The data file holds every room, exit, word and object
the game has. It is evidence of what the game CAN do. colossal_map.md is
evidence of what we SAW. Keep them apart: a source exit is a LEAD, not a
mapped edge, until a move with a turn id confirms it. Nothing here writes to
the map.

  python3 colossal_source.py exits R34     # a room's exits (or a loc: exits 68)
  python3 colossal_source.py unseen        # real rooms our map has never recorded
  python3 colossal_source.py word nugget   # does the parser accept it? near words
  python3 colossal_source.py where rug     # where an object starts
  python3 colossal_source.py score         # how the 350 points are made
  python3 colossal_source.py rooms         # the loc <-> our R-id table

Provenance: source/README.md. The bot behaves like this data: every game word
that ever worked for us is in its vocabulary (run 9 check), and its
`get nugget` failure is exactly this parser's exact-match rule.

ENFORCES: none — source lookups; the vocabulary gate lives in colossal_premove.py
"""
import collections
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DAT = HERE / "source" / "advent.dat"
LONG = HERE / "source" / "long_words.txt"
MAP = HERE / "colossal_map.md"

norm = lambda s: re.sub(r"\s+", " ", (s or "").lower()).strip()   # noqa: E731


def load():
    """Parse the data file once. Returns a dict of the sections we use."""
    long_d, short_d = collections.defaultdict(str), {}
    rows, vocab, inv, start = [], collections.defaultdict(list), {}, {}
    # Section 9 bit 3 = is_forbidden_to_pirate (data.py). game.py runs
    # move_dwarves only where `not (loc.is_forced or is_forbidden_to_pirate)`,
    # so in these rooms no dwarf moves, follows, blocks or throws.
    nodwarf = set()
    # Section 9 bit 2 = a liquid room, bit 1 = that liquid is OIL (data.py:
    # bit 1 -> oil, bit 2 -> water; the oil row wins for a room in both).
    liquid, oil = set(), set()
    sec = None
    for ln in DAT.read_text(encoding="ascii", errors="replace").splitlines():
        f = ln.split("\t")
        if sec is None:
            sec = int(f[0])
            continue
        if f[0].strip() == "-1":
            sec = None
            continue
        if not f[0].strip().lstrip("-").isdigit():
            continue
        n = int(f[0])
        if sec == 1 and len(f) > 1 and not f[1].startswith(">$<"):
            long_d[n] += " " + f[1]
        elif sec == 2 and len(f) > 1:
            short_d[n] = f[1].strip()
        elif sec == 3:
            rows.append([int(x) for x in f if x.strip().lstrip("-").isdigit()])
        elif sec == 4 and len(f) > 1:
            vocab[n].append(f[1].strip().lower())
        elif sec == 5 and 1 <= n <= 99 and len(f) > 1:
            inv[n] = f[1].strip()
        elif sec == 9:
            locs = [int(x) for x in f[1:] if x.strip().isdigit()]
            if n == 3:
                nodwarf.update(locs)
            elif n == 2:
                liquid.update(locs)
            elif n == 1:
                oil.update(locs)
        elif sec == 7:
            vals = [int(x) for x in f[1:] if x.strip().lstrip("-").isdigit()]
            start[n] = vals[0] if vals else 0
    # travel rows: a row whose first verb repeats the previous row's first
    # verb at the same loc reuses that row's WHOLE verb list (data.py rule).
    edges, last = [], None
    for r in rows:
        x, y, verbs = r[0], r[1], r[2:]
        if last and last[0] == x and verbs and last[1] and verbs[0] == last[1][0]:
            verbs = last[1]
        else:
            last = (x, verbs)
        edges.append((x, y, verbs))
    longw = {w[:5]: w for w in LONG.read_text().split()} if LONG.exists() else {}
    return {"long": long_d, "short": short_d, "edges": edges, "vocab": vocab,
            "inv": inv, "start": start, "longw": longw, "nodwarf": nodwarf,
            "water": liquid - oil, "oil": oil}


def accepted(D):
    """{word: kind} the parser accepts: 5-letter data words + full expansions."""
    kind = {0: "motion", 1: "object", 2: "verb", 3: "special"}
    out = {}
    for n, ws in D["vocab"].items():
        for w in ws:
            out.setdefault(w, kind[n // 1000])
            out.setdefault(D["longw"].get(w, w), kind[n // 1000])
    return out


def name(D, loc):
    return D["short"].get(loc) or norm(D["long"].get(loc, ""))[:60]


def forced(D, loc):
    """A pseudo-location: every exit is the automatic verb 1 (a message or a
    death, then you are moved on). Not a room you can stand in."""
    vs = [v for x, _y, v in D["edges"] if x == loc]
    return bool(vs) and all(v == [1] for v in vs)


def map_sections():
    """[(our_id, heading, normalised QUOTED room text)] from colossal_map.md.

    Only the `>` lines: a section's prose talks about OTHER rooms (R28's
    section discusses R70 at length), so matching the whole body mapped loc
    69 to Bedquilt. The quoted text is the room's own words."""
    t = MAP.read_text()
    hs = list(re.finditer(r"^#{2,4} (R\d+[a-z]?|[MA][A-Z]\d*)\b[^\n]*", t, re.M))
    out = []
    for i, h in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(t)
        quoted = " ".join(re.findall(r"^\s*>\s?(.*)$", t[h.start():end], re.M))
        out.append((h.group(1), norm(h.group(0)), norm(quoted)))
    return out


def _probes(d):
    return [d[i:i + 34] for i in range(0, min(len(d), 150), 30)
            if len(d[i:i + 34]) >= 24]


def _core(D, loc):
    return re.sub(r"^(you'?re|you are) (at|in|on) (the |a )?", "",
                  norm(D["short"].get(loc, "")).rstrip("."))


def explicit_locs():
    """{loc: our id} from the map's SOURCE LOC IDENTITIES table. Maze rooms
    print identical text, so text matching cannot place them; a walk that
    followed the source's travel table step by step can, and the table
    records it. Explicit rows win over text matching."""
    t = MAP.read_text()
    i = t.find("### SOURCE LOC IDENTITIES")
    if i < 0:
        return {}
    j = t.find("\n### ", i + 5)
    return {int(n): rid for rid, n in re.findall(
        r"^\|\s*([A-Z][A-Za-z0-9]*)\s*\|\s*loc (\d+)\s*\|", t[i:j], re.M)}


def loc_to_r(D):
    """{loc: our R id} by matching the game's text against our map sections.
    Generic texts (maze rooms, 'dead end') are left unmapped: they cannot be
    told apart by text, which is the whole point of the maze."""
    secs = map_sections()
    out = explicit_locs()
    for loc, ld in D["long"].items():
        if loc in out:
            continue
        d = norm(ld)
        if len(d) < 24 or "maze of twisty little passages" in d or forced(D, loc):
            continue
        probes, core = _probes(d), _core(D, loc)
        for rid, head, quoted in secs:
            # Two windows must agree; a description too short for two must
            # match IN FULL (loc 69 "...canyon above a large room" shares a
            # prefix with R70 "...canyon above a sizable passage").
            ok = (sum(p in quoted for p in probes) >= 2) if len(probes) >= 2 \
                else (d.rstrip(".") in quoted)
            if ok or (len(core) >= 8 and f"· {core}" in head):
                out[loc] = rid
                break
    return out


def seen_in_log(D, loc):
    """Has a logged REPLY ever shown this room? (A room can be visited without
    ever getting a map heading of its own: the soft room, the alcove.)"""
    global _LOGTEXT
    try:
        _LOGTEXT
    except NameError:
        mv = HERE / "colossal_moves.md"
        _LOGTEXT = norm(mv.read_text()) if mv.exists() else ""
    d, sd = norm(D["long"].get(loc, "")), norm(D["short"].get(loc, ""))
    pr = _probes(d)
    return (len(pr) >= 2 and sum(p in _LOGTEXT for p in pr) >= 2) or \
           (len(sd) >= 12 and sd in _LOGTEXT)


def cond(D, m):
    if m == 0:
        return ""
    if m < 100:
        return f"[{m}% chance, else next row]"
    if m == 100:
        return "[forbidden to dwarves]"
    if m <= 200:
        return f"[only carrying {D['inv'].get(m - 100, m - 100)}]"
    if m <= 300:
        return f"[only with {D['inv'].get(m - 200, m - 200)} carried or here]"
    return f"[only if object {m % 100}'s state != {m // 100 - 3}]"


def resolve(D, arg, l2r):
    if arg.isdigit():
        return int(arg)
    r2l = {}
    for loc, rid in l2r.items():
        r2l.setdefault(rid.upper(), loc)
    return r2l.get(arg.upper())


DIRS = {"n": "north", "s": "south", "e": "east", "w": "west", "ne": "ne",
        "nw": "nw", "se": "se", "sw": "sw", "u": "upward", "d": "d"}


def probe_verdicts(D=None):
    """{(R-id, dir): (verdict, [new locs])} for the planner's blind probes.

    verdict  'new'   the source says this direction can reach a location no
                     map section or logged reply has ever shown (a draw counts
                     if ANY of its outcomes is new)
             'known' every location it can reach is already mapped/seen
             'none'  no travel row for it, or only messages/specials: the
                     game will refuse or say something and leave you there
    Only rooms the source can identify are listed; anything else (maze ids)
    is absent, and the caller must treat absence as 'no information'.
    """
    D = D or load()
    l2r = loc_to_r(D)
    vnum = {}
    for n, ws in D["vocab"].items():
        if n >= 1000:
            continue
        for w in ws:
            vnum.setdefault(D["longw"].get(w, w), set()).add(n)
            vnum.setdefault(w, set()).add(n)
    out = {}
    for loc, rid in l2r.items():
        rows = [(y, verbs) for x, y, verbs in D["edges"] if x == loc]
        for d, longd in DIRS.items():
            want = vnum.get(longd, set()) | vnum.get(d, set())
            chain, started = [], False
            for y, verbs in rows:
                hit = bool(want & set(verbs))
                if hit:
                    chain.append(y)
                    started = True
                elif started:
                    break
            locs = [y % 1000 for y in chain if 0 < y % 1000 <= 300]
            if not locs:
                out.setdefault((rid, d), ("none", []))
                continue
            new = [n for n in locs if n not in l2r and not seen_in_log(D, n)
                   and not forced(D, n)]
            out.setdefault((rid, d), ("new" if new else "known", new))
    return out


def cmd_exits(D, args):
    if not args:
        print("usage: colossal_source.py exits <R-id | loc number>")
        return 2
    l2r = loc_to_r(D)
    loc = resolve(D, args[0], l2r)
    if loc is None:
        print(f"{args[0]}: no game location matches that id's map text. Try a "
              f"loc number (colossal_source.py rooms).")
        return 1
    print(f"loc {loc} = {l2r.get(loc, 'NOT IN OUR MAP')} · {name(D, loc)}")
    print("  (SOURCE exits: what the game CAN do. Not a mapped edge until a "
          "move with a turn id confirms it.)")
    word = lambda n: (D["vocab"].get(n) or [f"#{n}"])[0]          # noqa: E731
    for x, y, verbs in D["edges"]:
        if x != loc:
            continue
        m, n = divmod(y, 1000)
        if n <= 300:
            dest = f"loc {n:3} {l2r.get(n, '----'):5} {name(D, n)[:46]}"
        elif n <= 500:
            dest = f"special #{n - 300} (computed in code)"
        else:
            dest = f"message {n - 500} (you stay put)"
        vs = "/".join(D["longw"].get(word(v), word(v)) for v in verbs)
        print(f"  {vs:28} -> {dest} {cond(D, m)}")
    return 0


def cmd_unseen(D, _args):
    l2r = loc_to_r(D)
    allt = norm(MAP.read_text() + " " + ((HERE / "colossal_moves.md").read_text()
                                         if (HERE / "colossal_moves.md").exists() else ""))
    real, mentioned, generic = [], [], []
    for loc in sorted(D["long"]):
        if loc in l2r or forced(D, loc) or seen_in_log(D, loc):
            continue
        d = norm(D["long"][loc])
        if len(d) < 24 or "maze of twisty" in d:
            generic.append(loc)
        elif len(d) >= 40 and d[:40] in allt:
            # Its own description is in our map or log (run 13: the cave-in
            # and the cul-de-sac were walked in runs 4-5 under R39/R43 but
            # were still listed as "no trace").
            continue
        elif len(_core(D, loc)) >= 6 and _core(D, loc) in allt:
            mentioned.append(loc)
        else:
            real.append(loc)
    print(f"NO TRACE anywhere in our map or log ({len(real)}) -- new territory:")
    for loc in real:
        print(f"  loc {loc:3}  {name(D, loc)[:70]}")
    print(f"NAMED in our files but never transcribed ({len(mentioned)}) -- probably "
          f"visited in the unlogged runs 5-6, or only discussed:")
    for loc in mentioned:
        print(f"  loc {loc:3}  {name(D, loc)[:70]}")
    print(f"generic text, cannot be told apart by reading ({len(generic)}): "
          + ", ".join(map(str, generic)))
    print("Route to one: colossal_source.py exits <a neighbouring loc>.")
    return 0


def cmd_word(D, args):
    acc = accepted(D)
    for w in args or []:
        w = w.lower()
        if w in acc:
            print(f"  {w}: ACCEPTED ({acc[w]})")
        else:
            near = sorted(x for x in acc if x[:4] == w[:4])[:6]
            print(f"  {w}: NOT a word — the parser matches EXACTLY and would "
                  f"burn a turn." + (f" Near: {', '.join(near)}" if near else ""))
    return 0


def cmd_where(D, args):
    l2r = loc_to_r(D)
    objs = collections.defaultdict(list)
    for n, ws in D["vocab"].items():
        if 1000 <= n < 2000:
            objs[n % 1000].extend(ws)
    for q in args or []:
        hits = [o for o, ws in objs.items()
                if any(w == q.lower()[:5] or D["longw"].get(w) == q.lower() for w in ws)]
        for o in hits:
            s = D["start"].get(o, 0)
            where = ("not placed at start (appears through an action)" if not s
                     else f"loc {s} {l2r.get(s, 'NOT IN OUR MAP')} · {name(D, s)}")
            tr = " · TREASURE" if o >= 50 else ""
            print(f"  {q}: object {o} ({D['inv'].get(o, '?')}){tr} -> {where}")
        if not hits:
            print(f"  {q}: no object by that word")
    return 0


SCORE = """How the 350 points are made (port's compute_score, read run 9):
  treasures (15)  +2 each when FOUND, the rest when BANKED in the building:
                  gold/diamonds/silver/jewelry/coins 12 each, chest 14,
                  eggs/trident/vase/emerald/pyramid/pearl/rug/spices/chain 16
                  = 218
  deaths          30 (3 x 10), minus 10 per death
  Hall of Mists   25 once dwarves are active (you got below it)
  cave CLOSING    25 -- starts once every treasure has been found
  endgame BLAST   up to 45: 45 = rod left at the NE end, `blast` from the SW end
  not quitting    4   (why `score`/`quit` are forbidden: they end the game)
  magazine        1   left at Witt's End
  base            2
  hints used      minus their penalty"""


def cmd_score(_D, _args):
    print(SCORE)
    return 0


def cmd_rooms(D, _args):
    l2r = loc_to_r(D)
    for loc in sorted(l2r):
        print(f"  loc {loc:3} = {l2r[loc]:5} {name(D, loc)[:56]}")
    print(f"{len(l2r)} of {len(D['long'])} locations matched to our map by text.")
    return 0


CMDS = {"exits": cmd_exits, "unseen": cmd_unseen, "word": cmd_word,
        "where": cmd_where, "score": cmd_score, "rooms": cmd_rooms}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in CMDS:
        print(__doc__.split("Provenance")[0].rstrip())
        return 0 if not argv else 2
    if not DAT.exists():
        print(f"missing {DAT} — see source/README.md for where it comes from")
        return 2
    return CMDS[argv[0]](load(), argv[1:])


if __name__ == "__main__":
    sys.exit(main())
