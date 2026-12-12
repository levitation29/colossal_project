#!/usr/bin/env python3
r"""THE canonical parser for colossal_map.md. One definition, three consumers.

WHY THIS EXISTS. The map was parsed by three different sets of regexes, in
colossal_route.py, colossal_check.py and colossal_plan_review.py. They drifted,
and the drift caused real bugs:

  * `A[A-Z]\d*` is the ALL ALIKE maze, found T0468. The optional digit
    suffix carries PROVISIONAL ids (e.g. AX2) for rooms seen but not yet
    identified by a marker or landmark. Added T0489 after provisional ids
    with digits silently failed to parse — the MI bug in a new costume,
    caught by counting rooms instead of trusting the table. Added here the moment the
    maze was entered, BEFORE any such room was written to the map, so that
    the MI bug could not repeat with a whole new room class.
  * `M[A-H]` was hardcoded in all three. When the ninth maze room MI was
    discovered, it was invisible to every tool at once and had to be fixed
    three times.
  * the validator read only the forward column and missed every edge written
    in the reverse column, so it reported 86 edges where the planner saw 101
    and invented a "the plan leaves the known map" failure that was not real.
  * the validator choked on bold destinations (`**R17 ...**`) and concluded
    the maze had NO exit at all — a dramatic, false finding.

Every one of those is the same mistake: a pattern encoding "what we have seen
so far" as "what can exist". Centralising them does not make that mistake
impossible, but it makes it fixable in ONE place, and testable.

Stdlib only. No I/O at import. Fail loud: a parse that finds suspiciously
little raises rather than returning a confident empty answer.

ENFORCES: Rule 19, Rule 21, Rule 24
"""
import re

# --- room ids -------------------------------------------------------------
# R-rooms are numbered. Maze rooms run MA..MZ, NOT MA..MH: the maze was
# assumed finished at eight rooms for three runs and the first probe of the
# first real sortie found a ninth. Do not narrow this back.
ROOM = r"(?:R\d+|M[A-Z]|ADEAD\d+|A[A-Z]\d*)"
# The Plover region was first recorded as APLOVER / AALCOVE / ADARK,
# which `A[A-Z]\d*` could not parse (it matches two letters plus
# exactly two letters plus digits -- it cannot parse a seven-letter id.
# Run 8 added the Plover region (two NEW rooms, two NEW treasures) and
# every map-reading tool was blind to it: zero edges parsed, no routing,
# and the Rule 24 one-exit guard could not count R68's single exit.
# Same failure as the old ADEAD5 bug, in a new costume. Alternation is
# ORDERED, so the long names must precede the two-letter pattern.
# ADEAD\d+ is listed BEFORE A[A-Z]\d* because alternation is ordered and
# "AD" would otherwise swallow the prefix of "ADEAD5". It is spelled out
# rather than loosening to A[A-Z]+\d*, which would match prose words like
# "AND" inside a destination cell and invent rooms. ADEAD5 was unparseable
# for its whole life: its nine recorded walls were invisible to mp.walls().
ROOM_RE = re.compile(rf"\b({ROOM})\b")

# --- the connection table -------------------------------------------------
# | <from> | `<cmd>` | <to> | <turn or dash> | <notes> |
#
# THESE PATTERNS CAME FROM colossal_route.py AND ARE DELIBERATELY STRICT.
# An earlier, looser version in this module was the wrong thing to
# standardise on, and the difference is not cosmetic:
#
#   * the origin cell must contain NO BACKTICK ([^|`]*). That is what keeps
#     the hazard table out of the graph — a row like
#     "| R17 `s` exit | CONFIRMED maze entrance |" is documentation, not an
#     edge, and a looser pattern turns it into one.
#   * the command must be plain lowercase words ([a-z ]+), so a cell holding
#     prose or markup cannot become a command.
#
# When two tools disagree, standardise on the one that has been exercised
# against the real file for hundreds of turns, not on the newer one.
ROW_RE = re.compile(
    rf"^\|\s*\*{{0,2}}({ROOM})\b[^|`]*\|\s*`([a-z ]+)`\s*\|([^|]*)\|(.*)$",
    re.M)
TURN_COL_RE = re.compile(r"^\s*(T\d{4})\s*(?:\||$)")

# The "reverse confirmed?" column states reverse edges explicitly, e.g.
# "yes - R18 `n` -> R12". Those are observed traversals and for some edges the
# ONLY record that exists (R33 `u` -> R32 appears nowhere else).
#
# ONLY clauses beginning "yes" are read. Without that guard a row reading
# "**NO - R35 `w` goes to R36 ...**" produces a phantom edge — the pattern
# would happily match the room/dir/room shape inside a sentence that says the
# opposite.
REV_RE = re.compile(
    rf"yes[^|\n]*?\b({ROOM})\s*`([a-z ]+)`\s*->\s*({ROOM})")

# Back-compat aliases for callers that used the looser names.
EDGE_ROW_RE = ROW_RE
REVERSE_RE = REV_RE

# Room headings: "### R27 · Shell Room"
HEAD_RE = re.compile(rf"^### ({ROOM}) · (.+?)\s*(?:←.*)?$", re.M)

TURN_RE = re.compile(r"T\d{4}")

MIN_EXPECTED_ROWS = 50          # the map has had >90 for a long time


class MapParseError(RuntimeError):
    pass


WALL_ROW_RE = re.compile(
    rf"^\|\s*\*{{0,2}}({ROOM})\b[^|`]*\|\s*`([a-z ]+)`\s*\|\s*[—–-]\s*\|", re.M)


def walls(text):
    """[(room, cmd)] for rows whose destination column is an em-dash.

    A refused direction is RECORDED DATA, not an absence of data: the map
    writes it as a row with `—` for a destination. edges() drops those rows
    (no room id to match), which is right for routing and wrong for anything
    that needs to tell "tested, refused" apart from "never tried". The maze
    grids need exactly that distinction -- a blank cell that might be a wall
    is useless for deciding where to probe next.
    """
    return [(m.group(1), m.group(2).strip().lower())
            for m in WALL_ROW_RE.finditer(text)]


def edges(text, include_reverse=True):
    """[(frm, cmd, to, turn_or_None, notes)] from the connection table.

    Raises if it finds implausibly few rows, because a silently empty parse
    is how a validator comes to report that a plan 'leaves the known map'.
    """
    out = []
    for m in ROW_RE.finditer(text):
        frm, cmd, to_cell, rest = m.groups()
        dest = ROOM_RE.search(to_cell or "")
        if not dest:                       # a row whose destination is prose
            continue
        t = TURN_COL_RE.match(rest or "")
        out.append((frm, cmd.strip().lower(), dest.group(1),
                    t.group(1) if t else None, (rest or "").strip()))
    if len(out) < MIN_EXPECTED_ROWS:
        raise MapParseError(
            f"only {len(out)} connection rows parsed, expected at least "
            f"{MIN_EXPECTED_ROWS}. The table's shape has changed and this "
            f"parser is blind — fix it before trusting any result.")
    if include_reverse:
        seen = {(f, c) for f, c, _t, _n, _x in out}
        for frm, cmd, to in REV_RE.findall(text):
            k = (frm, cmd.strip().lower())
            if k not in seen:
                seen.add(k)
                out.append((frm, cmd.strip().lower(), to, None,
                            "from the reverse column"))
    return out


def graph(text, include_reverse=True):
    """{frm: {cmd: to}} — first definition of a (room, cmd) pair wins."""
    g = {}
    for frm, cmd, to, _turn, _notes in edges(text, include_reverse):
        g.setdefault(frm, {}).setdefault(cmd, to)
    return g


def rooms(text):
    """{room_id: name} from the ### headings."""
    return {m.group(1): m.group(2).strip() for m in HEAD_RE.finditer(text)}


def unverified(text):
    """Rows citing no turn id — the ones nothing can machine-check."""
    return [(f, c, t) for f, c, t, turn, _n in edges(text, False) if turn is None]


# ===========================================================================
# GATE-AWARE ROUTING
# ===========================================================================
# Added T0620 after a hand-rolled BFS over the raw edge list routed a run-4
# plan through R19 — the Hall of the Mountain King — where the SNAKE bars
# every exit until `release bird`. Run 4 never released the bird, so the
# route was impossible. The raw graph has no gate state, and nothing stopped
# an ad-hoc script from walking straight through a closed gate.
#
# colossal_route.py has always modelled this (its GATES table and
# variant_edges()). The failure was that a quick BFS written beside it did
# not. That is the same shape as the carry-line bug (§0i Rule 16): the TOOL
# was right and the hand-rolled copy was wrong.
#
# These definitions are kept deliberately identical to colossal_route.py's.
# If that file's GATES change, change these too — or better, call route().

GATES = {
    ("R13", "w"): "bridge",
    ("R14", "e"): "bridge",
    ("R33", "climb"): "beanstalk",
    ("R37", "n"): "door",
    ("R05", "d"): "grate",
    # The troll bridge (run 5). A TOLL, not an unlock: it admits exactly one
    # crossing per treasure thrown, in either direction. The graph cannot
    # express "costs a treasure", so a route that crosses twice needs TWO
    # throwaway treasures in the manifest. See colossal_map.md on R53/R54.
    ("R53", "cross"): "troll",
    # Homeward the troll blocks again (T0999) until `drop bear` scares him
    # off for good (T1000). Snapshot name: `trollgone` (opens both).
    ("R54", "cross"): "trollhome",
}
SURFACE_ROOMS = frozenset(["R01", "R02", "R03", "R04", "R05", "R86", "R87"])  # R86 Hill in Road (T0874), R87 forest (T0875)
def surface_rooms(map_text):
    """SURFACE_ROOMS plus every room whose map heading is tagged `· SURFACE`
    (run 15: a hand-kept list called each NEW surface room "underground"
    twice -- R86/R87 in run 11, R95 in run 15)."""
    tagged = set(re.findall(r"^###\s+(R\d+)\b[^\n]*·\s*SURFACE\b",
                            map_text or "", re.M))
    return SURFACE_ROOMS | tagged


SNAKE_ROOM = "R19"          # the snake bars EVERY exit until `release bird`

# The row is matched whole, then EVERY backtick group on it is collected.
# The old pattern captured only the FIRST group, so a plausible rewrite of the
# row -- `lamp`, `beanstalk` instead of `lamp, beanstalk` -- parsed as just
# {lamp} and silently dropped the rest. A partial parse that looks successful
# is worse than no parse: run 9 wrote the row that way, gates_done returned
# {lamp}, and the beanstalk `climb` was refused as gated-shut right after the
# beanstalk had been grown. Both spellings now give the same set.
GATES_ROW = re.compile(r"^\|\s*Gates done\s*\|([^|]*)\|", re.M)


def gates_done(state_text):
    """Gates the snapshot says are open, as a set of flag names."""
    m = GATES_ROW.search(state_text)
    if not m:
        return set()
    inner = " , ".join(re.findall(r"`([^`]*)`", m.group(1)))
    raw = {w.strip() for w in inner.split(",") if w.strip()}
    # ALIASES. The troll bridge is the gate on ("R53","cross") / ("R54","cross")
    # and GATES names it "troll", but the snapshot has been written as
    # "bridge" since run 8 -- so the toll could be PAID and the router still
    # refused to plan a crossing, because the name it looked for was never
    # there. Nothing caught it because the gate simply read as shut, which is
    # indistinguishable from "not paid yet". Both spellings now mean the gate.
    # The CRYSTAL bridge (R13/R14) is the gate GATES calls "bridge", which the
    # alias above turns into "troll" when it is read off the snapshot. Run 12
    # built the crystal bridge, wrote "bridge", and the gate still refused
    # R13 `w`. Write `crystal` for the crystal bridge; it reads as "bridge".
    aliases = {"bridge": "troll", "trollbridge": "troll",
               "irondoor": "door", "plant": "beanstalk",
               "crystal": "bridge", "crystalbridge": "bridge"}
    if "trollgone" in raw:                  # run 13 T1000: both directions
        raw = (raw - {"trollgone"}) | {"troll", "trollhome"}
    return {aliases.get(g, g) for g in raw} | {g for g in raw
                                               if g in aliases.values()}


# EXITS THAT ARE DRAWN, NOT FIXED (workflow Rule 19). These are recorded in
# the connection table because they were observed once, but they do not
# reproduce: each attempt is a fresh draw that usually returns you.
#
# The rule said "never route through one" and nothing enforced it, so the
# router cheerfully planned run 7's Leg B through `R28 u -> R25`. The batch
# desynced on move two, wandered, and ended back at Witt's End — where the
# real exit `e` is ALSO a draw and took ~11 attempts. A doctrine that only
# the reader can apply is not protection.
# Rule 19, REFINED run 8. The first version was a single flat blocklist of
# 15 pairs, written in a hurry after run 7's Leg B desynced on move one. It
# was blunt in both directions, and an audit found both faults:
#
#  * It OVER-BLOCKED. `R28 u` is recorded in the map as a deterministic
#    "shortcut" to R25 Dusty Rock Room, and it was swept into the set purely
#    because Bedquilt's own text says "to explore at random select north,
#    south, up, or down". That trusts the room's ADVERTISEMENT over the
#    OBSERVATION -- Rule 21b inverted -- and it cost a real edge on the main
#    corridor west.
#  * It UNDER-MODELLED. Three of the pairs are not "random destination" at
#    all: the hole wanders and dumps you back where you started. That is a
#    bounded set of exactly ONE known outcome. A self-loop is perfectly
#    predictable; it simply never makes progress.
#
# So the two are now separate kinds, because they need different handling:

# Observed to return you to the room you left. Predictable, costs a turn,
# never progresses -- so a shortest-path search must not use them, but they
# are NOT unknowns and must never be recorded as walls.
SELF_LOOPS = {
    ("R28", "n"), ("R28", "s"), ("R28", "d"),   # "wound up back in the main passage"
    ("R29", "nw"),                              # same wording, same result
}

# MEASURED RUN 9: ("R28","u") is a DRAW, not the shortcut the map recorded.
# Run 8's audit removed it from the blocklist as "over-blocking", on the
# grounds that a recorded observation beats the room's advertisement. Run 9
# sent it expecting R25 Dusty Rock Room and landed in a room that was not in
# the map at all ("a secret n/s canyon above a sizable passage").
#
# The lesson is about EVIDENCE, not about this edge. A single observation of a
# draw is indistinguishable from an edge -- landing somewhere once is exactly
# what a draw does. So one sample cannot refute a room that states it
# dispatches at random; that statement is a claim about the MECHANIC and
# outranks a single sample. Bedquilt says "to explore at random select north,
# south, up, or down", and all four are now accounted for: n/s/d are
# self-loops and u is a draw.
RANDOM_EXITS_RUN9 = {("R28", "u")}

# Genuinely unpredictable: destination unknown and unrecorded. Witt's End
# needed ~11 attempts to leave by `e` in run 7. A route through one of these
# is a guess wearing a plan's clothing.
RANDOM_EXITS = {
    ("R64", "n"), ("R64", "s"), ("R64", "e"), ("R64", "w"),
    ("R64", "u"), ("R64", "d"), ("R64", "ne"), ("R64", "nw"),
    ("R64", "se"), ("R64", "sw"),
}

# Everything a planner must refuse to route through, for either reason.
UNROUTABLE = SELF_LOOPS | RANDOM_EXITS | RANDOM_EXITS_RUN9


# WHERE A DRAW CAN PUT YOU (Rule 51).
#
# "Random" was modelled as a single bit -- routable or not -- and that is
# enough to stop the ROUTER but useless once a draw has already fired and you
# need to work out where you are. A draw is not unknowable: it dispatches you
# within a SET, and the set is learnable. R64 Witt's End was called "bounded"
# because all TEN DIRECTIONS were tested, but nobody ever enumerated the
# OUTCOMES, so after a draw there was still nothing to compare a reply
# against.
#
# `exhaustive` is the honest part. For a self-loop the set is provably
# complete: the observed behaviour IS the mechanic, one outcome, back where
# you started. For a dispatching draw it is a list of what has been SEEN, and
# seeing N outcomes never proves there is no N+1th -- the whole reason
# ("R28","u") was mis-recorded as an edge is that landing somewhere once is
# exactly what a draw does.
DRAW_OUTCOMES = {
    ("R28", "u"): {"observed": {"R25", "R70"}, "exhaustive": False,
                   "note": "R25 Dusty Rock (once, early run, then recorded as "
                           "a deterministic edge by mistake); R70 Secret N/S "
                           "Canyon (run 9, which is how R70 was found at all)"},
    ("R28", "n"): {"observed": {"R28"}, "exhaustive": True,
                   "note": "self-loop: 'wound up back in the main passage'"},
    ("R28", "s"): {"observed": {"R28"}, "exhaustive": True,
                   "note": "self-loop"},
    ("R28", "d"): {"observed": {"R28"}, "exhaustive": True,
                   "note": "self-loop"},
    ("R29", "nw"): {"observed": {"R29"}, "exhaustive": True,
                    "note": "self-loop, same wording as Bedquilt's"},
    ("R64", "e"): {"observed": {"R64", "R63"}, "exhaustive": False,
                   "note": "the real exit, but a DRAW: ~11 attempts before it "
                           "released in run 7. Mostly returns you to R64"},
}


def draw_outcomes(frm, cmd):
    """Where ("frm", "cmd") has been seen to land you, or None if not a draw.

    Returns the dict from DRAW_OUTCOMES. Callers must respect `exhaustive`:
    a False set is "at least these", never "only these".
    """
    return DRAW_OUTCOMES.get((frm, (cmd or "").strip().lower()))


# RULES THIS FILE ENFORCES (cited for colossal_rules.py):
#   Rule 19  Bedquilt / Swiss Cheese / Witt's End random exits are not edges
#   Rule 21  only an attempt is evidence; walls come from `—` rows
#   Rule 24  gates must match route.py exactly

# ---------------------------------------------------------------- carry rules
#
# A gate asks "do you hold the right thing?"; a CARRY RULE asks "are you
# holding too much, or the wrong kind of thing?" They are different and the
# model had only the first. Run 8 walked into the second at full speed:
# `Plover w` with five lines aboard returned "Something you're carrying won't
# fit through the tunnel with you", and nothing in route.py, mapparse.py,
# ask.py or plan_review.py could have predicted it.
#
#   max_lines : the most inventory LINES this edge will pass
#   only      : if set, the ONLY items allowed through (besides nothing)
#   strips    : items silently LEFT BEHIND when you take this edge
#
# `strips` exists because of the second surprise: the `plover` magic word
# carries you and your whole pack from the Plover Room to Y2 -- except the
# emerald, which stays on the floor. Banking it therefore needs the Alcove
# route, not the teleport, and a plan that assumed otherwise would arrive at
# the well house with nothing to drop. Observed run 8.
CARRY_RULES = {
    ("R67", "w"):  {"max_lines": 1, "only": {"emerald"}},
    ("R69", "e"):  {"max_lines": 1, "only": {"emerald"}},
    ("R67", "plover"): {"strips": {"emerald"}},
}


def carry_ok(frm, cmd, held):
    """(ok, reason). `held` is a set of item names."""
    r = CARRY_RULES.get((frm, cmd))
    if not r:
        return True, ""
    if "max_lines" in r and len(held) > r["max_lines"]:
        return False, (f"{frm} `{cmd}` passes at most {r['max_lines']} line(s); "
                       f"you hold {len(held)} ({', '.join(sorted(held))})")
    only = r.get("only")
    if only is not None and not set(held) <= only:
        bad = sorted(set(held) - only)
        return False, (f"{frm} `{cmd}` passes only {sorted(only)}; "
                       f"drop {bad} first")
    return True, ""


def carry_strips(frm, cmd):
    """Items this edge leaves behind even though you were carrying them."""
    return set(CARRY_RULES.get((frm, cmd), {}).get("strips", set()))


def passable(frm, cmd, to, gates):
    """Is this edge usable with these gates open? Mirrors route.variant_edges."""
    if (frm, cmd) in UNROUTABLE:
        return False          # Rule 19: a draw, or a loop, is not progress
    g = GATES.get((frm, cmd))
    if g and g not in gates:
        return False
    # THE DOME / GOLD TRAP. route.py has modelled this for a while
    # (variant_edges: R12 `u` is refused when the gold flag is set); this
    # module did not, so the two disagreed and mapparse.route() would happily
    # plan a climb that the game refuses with "The dome is unclimbable."
    # Confirmed by test in run 6. Pass "gold" in `gates` to mean
    # "carrying the gold", i.e. the dome is shut.
    if (frm, cmd) == ("R12", "u") and "gold" in gates:
        return False
    if "lamp" not in gates and not (frm in SURFACE_ROOMS and to in SURFACE_ROOMS):
        return False
    if frm == SNAKE_ROOM and "snake" not in gates:
        return False
    return True


def route(text, src, dst, gates):
    """GATE-AWARE shortest path. Use this instead of hand-rolling a BFS.

    Returns a list of (command, room) or None. `gates` is a set of open gate
    names — get it from gates_done(open(STATE).read()).
    """
    import collections
    adj = collections.defaultdict(list)
    for a, d, b, _turn, _raw in edges(text):
        if b and b not in ("\u2014", "-", "") and passable(a, d, b, gates):
            adj[a].append((d, b))
    q = collections.deque([(src, [])])
    seen = {src}
    while q:
        n, path = q.popleft()
        if n == dst:
            return path
        for d, m in adj.get(n, []):
            if m not in seen:
                seen.add(m)
                q.append((m, path + [(d, m)]))
    return None
