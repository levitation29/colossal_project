"""Fast shortest motion paths from the game's own travel tables.

    python3 -I colossal_paths.py REPLAY.txt          # shorter walking segments in a chain
    python3 -I colossal_paths.py --from 25 --to 113  # one path, from a fresh game state

WHY (user, 2026-12-07). The first path search copied the whole running game
(`copy.deepcopy`) for every room x travel word it tried: ~20,000 full game
copies per search, minutes per leg, and a 10-minute timeout on the water
search. The travel tables already say where every word goes and under what
condition, so this module builds the step function once and runs an
ordinary BFS over room numbers (microseconds). The engine stays the judge:
every shortcut found is replayed ONCE in a real game (`verify`) before it is
reported, which also catches anything the table rules below simplify.

Rules mirrored from game.py do_motion (the first matching travel entry whose
condition holds wins):
  - conditions: None / not_dwarf -> yes; carrying X; carrying_or_in_room_with
    X; prop!= -> read from the CURRENT game state (inventory and props do
    not change during a pure walk); '%' p<100 -> a random draw: the word is
    treated as unusable (a plan must not depend on a draw).
  - Message actions: no move (blocked).
  - 301 (plover passage): only with empty hands or just the emerald.
  - 302 (plover word with the emerald): the emerald drops, evaluation
    continues with the next entry (as the game does).
  - 303 (troll bridge): blocked while the troll is back (prop 1), else the
    other side.
  - forced rooms: followed through their first entry; rooms 20/21 (deaths)
    are never entered.
analyze() skips two kinds of segment that look shorter but are not: one
with a move that leaves the player in place (a deliberate blocked `cross`
that recalls the troll), and one after `wait-closing` that uses a magic
word (refused while the cave is closing).

ENFORCES: none — analysis only; every reported path is engine-verified.
"""
import collections
import copy
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "source" / "python-adventure"))
from adventure import load_advent_dat  # noqa: E402
from adventure.game import Game  # noqa: E402
from adventure.model import Message, Room  # noqa: E402


# Live words (user, 2026-12-07): Facebook refused to deliver `get diamonds` twice
# (run 29, "Couldn't send"); the game reads only five letters, so `diamo` is the
# same word to the engine. Every command we generate uses the live word.
LIVE_WORDS = {"diamonds": "diamo"}


def live_word(w):
    return LIVE_WORDS.get(w, w)


DEATH_ROOMS = {20, 21}


def quiet_game():
    """A dwarf- and pirate-free game (as colossal_walkthrough_chain.trace)."""
    g = Game(1)
    load_advent_dat(g)
    g.start()
    g.do_command(["no"])
    g.move_dwarves = g.describe_location
    g.chest.drop(g.rooms[114])
    return g


def _allowed(g, cond, loc):
    c = cond[0]
    if c is None or c == "not_dwarf":
        return True
    if c == "%":
        return None if cond[1] < 100 else True          # None = a random draw
    if c == "carrying":
        return g.objects[cond[1]].is_toting
    if c == "carrying_or_in_room_with":
        o = g.objects[cond[1]]
        return o.is_toting or o.is_at(loc)
    if c == "prop!=":
        return g.objects[cond[1]].prop != cond[2]
    return False


def step(g, loc, word, emerald_carried=None):
    """Where `word` takes the player from `loc` in state g; None = no move or
    unusable (random, blocked, death)."""
    inv = list(g.inventory)
    em = g.emerald.is_toting if emerald_carried is None else emerald_carried
    word = g.vocabulary[word] if isinstance(word, str) else word   # synonyms resolve
    for move in loc.travel_table:
        if not (move.is_forced or word in move.verbs):
            continue
        ok = _allowed(g, move.condition, loc)
        if ok is None:
            return None                                   # depends on a draw
        if not ok:
            continue
        a = move.action
        if isinstance(a, Room):
            dest = a
            while dest.is_forced and dest.n not in DEATH_ROOMS:
                nxt = dest.travel_table[0].action
                if not isinstance(nxt, Room):
                    return None
                dest = nxt
            return None if dest.n in DEATH_ROOMS else dest.n
        if isinstance(a, Message):
            return None
        if a == 301:
            others = [o for o in inv if o is not g.emerald]
            if others or (not em and inv):
                return None
            return 99 if loc.n == 100 else 100
        if a == 302:
            em = False                                    # the emerald drops; go on
            continue
        if a == 303:
            if g.troll.prop == 1:
                return None
            places = [r.n for r in g.troll.starting_rooms if r is not loc]
            return places[0] if places else None
    return None


def words_of(loc):
    return sorted({v.text for m in loc.travel_table for v in m.verbs})


def bfs(g, start, target, maxd=40):
    """Shortest word list from loc number `start` to `target` in state g."""
    prev = {start: None}
    q = collections.deque([start])
    while q:
        n = q.popleft()
        if n == target:
            path = []
            while prev[n] is not None:
                n, w = prev[n]
                path.append(w)
            return path[::-1]
        loc = g.rooms[n]
        for w in words_of(loc):
            d = step(g, loc, w)
            if d is not None and d not in prev:
                prev[d] = (n, w)
                q.append(d)
    return None


def verify(g, path, target):
    """Replay `path` once in a copy of the real game: does it end at target?"""
    h = copy.deepcopy(g)
    for w in path:
        h.do_command([w])
        if h.is_dead:
            return False
    return h.loc.n == target


def _wc():
    spec = importlib.util.spec_from_file_location("wc", HERE / "colossal_walkthrough_chain.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def analyze(path):
    """Report walking segments of a chain replay that a verified shorter
    path could replace. Specials are played as colossal_walkthrough_chain
    traces them."""
    wc = _wc()
    cmds = [ln.strip() for ln in open(path) if ln.strip() and not ln.startswith("#")]
    g = quiet_game()
    travel = {t for t, w in g.vocabulary.items() if getattr(w, "kind", None) == "travel"}
    found, i, closing = [], 0, False
    while i < len(cmds):
        c = cmds[i]
        if c.startswith("wait-closing"):
            closing = True     # from here on the real game is closing
        if c in wc.SPECIAL or c.startswith("wait-closing") or len(c.split()) > 1 or c not in travel:
            # play it like the chain tracer (dwarf-free)
            rows = wc.trace_state(g, c) if hasattr(wc, "trace_state") else None
            if rows is None:
                if c == "bait-loop" and g.loc.n in (57, 83):
                    g.do_command(["e"])
                elif c == "loot":
                    for o in list(g.objects_here):
                        if o.is_treasure and not o.is_fixed:
                            g.do_command(["get", live_word(o.names[0])])
                elif c == "bank":
                    for o in list(g.inventory):
                        if o.is_treasure:
                            g.do_command(["drop", live_word(o.names[0])])
                elif c in wc.SPECIAL or c.startswith("wait-closing"):
                    pass
                else:
                    g.do_command(c.split())
                    if g.yesno_callback:
                        g.do_command(["yes"])
            i += 1
            continue
        j = i
        while j < len(cmds) and cmds[j] in travel and len(cmds[j].split()) == 1 and cmds[j] not in wc.SPECIAL:
            j += 1
        seg, start = cmds[i:j], g.loc.n
        g0 = copy.deepcopy(g) if len(seg) > 1 else None
        stationary = False
        for w in seg:
            before = g.loc.n
            g.do_command([w])
            stationary = stationary or g.loc.n == before   # a deliberate no-move (troll recall)
        end = g.loc.n
        if closing and any(w in ("plugh", "xyzzy", "plover", "y2") for w in seg):
            g0 = None        # magic words are refused while the cave is closing
        if stationary:
            g0 = None        # the walk does something besides moving: not a pure path
        if g0 is not None:
            best = bfs(g0, start, end, maxd=len(seg) - 1)
            if best is not None and len(best) < len(seg) and verify(g0, best, end):
                found.append((i, start, end, seg, best))
                print(f"cmd#{i} loc {start}->{end}: walked {len(seg)} {seg}  "
                      f"SHORTER {len(best)} {best} (engine-verified)")
        i = j
    print(f"segments checked; verified shorter paths: {len(found)}")
    return found


def main(argv):
    if argv[:1] == ["--from"]:
        a, b = int(argv[1]), int(argv[argv.index("--to") + 1])
        g = quiet_game()
        p = bfs(g, a, b)
        print(p, "verified" if p is not None and verify(g, p, b) else "")
        return 0
    analyze(argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
