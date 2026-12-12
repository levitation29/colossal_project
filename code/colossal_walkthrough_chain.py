"""Turn a port-adapted walkthrough into a chain: implicit legs + live tables.

    python3 -I colossal_walkthrough_chain.py ADAPTED.txt NAME

A walkthrough has no legs; its banking stops make them. A leg ends at the
last `drop`/`bank` in the Well House (loc 3) before the route moves away
again; the endgame starts at the `drop magazine` trip. For each leg this
writes:

  NAME_chain.md      leg table: treasures banked, commands, source rooms
  NAME_legK.txt      the leg's commands, one per line (what is sent live)
  NAME_legK.js       the in-page room-check table (colossal_stepcheck.js)
  NAME_replay.txt    the whole adapted walkthrough (colossal_replay.py)

If NAME_budget.json exists (colossal_replay.py --restart-budget), each leg
table also carries window.__legmeta = {leg, budget, base_before}: the
restart budget of Rule 53, read live by colossal_stepcheck.js.

and appends a shortest-path review to NAME_chain.md (colossal_paths.py:
travel-table BFS, every hit replayed once in the engine).

Rooms come from a dwarf- and pirate-free source replay; specials
(`bait`, `loot`, `bank`, `wait`, Witt's End draws) are divergence steps
and are left out of the room tables. The axe switches (`axe-leave-kill`,
`axe-leave-all`, `axe-keep`) cost no turn and are never sent: they are
left out of NAME_legK.txt/.js and listed as a live rule under the leg table (the reader treats what is sent for
them as off-plan, except `bait`, which is the flagged R92 row).

ENFORCES: none — generates files; the live check is colossal_stepcheck.js
"""
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "source" / "python-adventure"))
from adventure import load_advent_dat  # noqa: E402
from adventure.game import Game  # noqa: E402


# Live words (user, 2026-12-07): Facebook refused to deliver `get diamonds` twice
# (run 29, "Couldn't send"); the game reads only five letters, so `diamo` is the
# same word to the engine. Every command we generate uses the live word.
LIVE_WORDS = {"diamonds": "diamo"}


def live_word(w):
    return LIVE_WORDS.get(w, w)



def _load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


AXE_RULES = {"axe-leave-kill", "axe-leave-all", "axe-keep", "axe-nothrow"}   # policy switches, no game turn
SPECIAL = {"bait", "bait-loop", "loot", "bank", "wait", "wait-closing"} | AXE_RULES


def trace(cmds):
    """[(cmd, loc_after, treasures_dropped_here)] in a quiet source game."""
    g = Game(1)
    load_advent_dat(g)
    g.start()
    g.do_command(["no"])
    g.move_dwarves = g.describe_location          # no dwarves, no pirate
    g.chest.drop(g.rooms[114])                    # as if the bait worked
    rows = []
    trace.dark = set()                       # row indices that end in the dark
    trace.turns = {}                         # row index -> game turns of a loot/bank special
    trace.seen0 = None                       # row index after which every treasure has been seen (FKT15)
    for c in cmds:
        if trace.seen0 is None and rows and g.treasures_not_found == 0:
            trace.seen0 = len(rows) - 1
        if c in SPECIAL or (g.loc.n == 108 and c != "w" and c.split()[0] in
                            ("n", "e", "s", "ne", "se", "sw", "nw", "u", "d")):
            if c == "bait-loop" and g.loc.n in (57, 83):
                g.do_command(["e"])                # the loop ends at loc 84, the doorstep
            if c == "loot":
                for o in list(g.objects_here):
                    if o.is_treasure and not o.is_fixed:
                        g.do_command(["get", live_word(o.names[0])])
                        trace.turns[len(rows)] = trace.turns.get(len(rows), 0) + 1
            banked = []
            if c == "bank":
                for o in list(g.inventory):
                    if o.is_treasure:
                        g.do_command(["drop", live_word(o.names[0])])
                        banked.append(o.names[0])
                        trace.turns[len(rows)] = trace.turns.get(len(rows), 0) + 1
            if g.loc.n == 108 and c not in SPECIAL:
                g.loc = g.rooms[106]               # the draw eventually succeeds
            rows.append((c, g.loc.n, banked))
            continue
        before = {o.names[0] for o in g.inventory if o.is_treasure}
        g.do_command(c.split())
        if g.yesno_callback:
            g.do_command(["yes"])
        if g.is_dark:
            trace.dark.add(len(rows))        # arrives in the dark: "pitch dark", no room text
        after = {o.names[0] for o in g.inventory if o.is_treasure}
        rows.append((c, g.loc.n, sorted(before - after) if g.loc.n == 3 else []))
    return rows


def split_legs(rows):
    """Leg k = up to and including the last drop at loc 3 before leaving."""
    legs, cur = [], []
    for i, (c, loc, _d) in enumerate(rows):
        cur.append(rows[i])
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        at_home_drop = loc == 3 and (c.startswith("drop") or c == "bank")
        if at_home_drop and nxt and not (nxt[0].startswith("drop") or nxt[0] == "bank"):
            legs.append(cur)
            cur = []
        if c == "drop magazine":
            break
    rest = rows[len(sum(legs, [])):]
    return legs, rest


def main(argv):
    src, name = argv[0], argv[1]
    raw = [ln.strip() for ln in pathlib.Path(src).read_text().splitlines()
           if ln.strip() and not ln.startswith("#")]
    CB = _load("colossal_branch")
    cmds = CB.expand(raw, "A")              # dwarf-free plan = route A (colossal_branch.py)
    branches = CB.find(raw)                 # [(index in cmds, {"n", "A", "B"})]
    rows = trace(cmds)
    seen0 = trace.seen0                     # route A's last first sighting (row index), for pre-sighting branches
    legs, endgame = split_legs(rows)
    rows_b = []
    if branches:                            # route B rows (rooms, sigs) for the page's automatic branch
        rows_b = trace(CB.expand(raw, "B"))
    rc = _load("colossal_room_check")
    cs = _load("colossal_source")
    D = cs.load()
    l2r = cs.loc_to_r(D)
    sigs = rc.room_sigs()
    out = [f"# {name} — chain built from `{pathlib.Path(src).name}`", "",
           "Implicit legs of a walkthrough (a leg ends at a banking stop).",
           f"Generated by `colossal_walkthrough_chain.py`. Replay: `{name}_replay.txt`.", "",
           "| Leg | Banked | Commands (incl. specials) | First → last room | Files |",
           "|---|---|---|---|---|"]
    axe_rules = []                       # (leg, switch): live rules, never sent
    axe_mode = "keep"                   # the switch in force (it carries across legs)
    budget = {}
    bfile = HERE / f"{name}_budget.json"
    if bfile.exists():                  # Rule 53 restart budget (colossal_replay.py)
        budget = {L["leg"]: L for L in json.loads(bfile.read_text())["legs"]}
    start_of = {}
    pos = 0
    for k, leg in enumerate(legs, 1):
        start_of[k] = pos
        pos += len(leg)
    for k, leg in enumerate(legs, 1):
        banked = sorted({t for _c, _l, d in leg for t in d})
        lines, table, prev = [], [], 3 if k > 1 else 1
        n = 0
        for j, (c, loc, _d) in enumerate(leg):
            dark = (start_of[k] + j) in trace.dark
            if c in AXE_RULES:
                axe_rules.append((k, c))
                axe_mode = c[4:]
                continue
            if c in ("loot", "bank"):
                # A special row (fix 2026-12-07, run 29): `loot` = one `get` per
                # treasure lying here, `bank` = one `drop` per treasure carried.
                # Its weight is the base turns it takes in the dwarf-free trace,
                # which the budget's base_turns already include; before this
                # row existed the reader counted those turns as over-plan.
                n += 1
                table.append({"n": n, "cmd": c, "room": l2r.get(loc, f"loc{loc}"),
                              "move": False, "sigs": [], "special": c,
                              "weight": trace.turns.get(start_of[k] + j, 0)})
                lines.append(c)
                prev = loc
                continue
            n += 1
            rid = l2r.get(loc, f"loc{loc}")
            move = loc != prev and c not in ("bait", "bait-loop")
            row = {"n": n, "cmd": "look" if c == "bait" else c, "room": rid,
                   "move": move, "sigs": (["pitch dark"] if dark else sigs.get(rid, []))
                   if move else []}
            if c == "bait":
                row["bait"] = True
            if c == "bait-loop":
                row["bait"] = "loop"   # colossal_stepcheck.js tracks the 3-cycle
            if c in ("drop axe", "get axe") and axe_mode != "keep":
                # Under a leave rule the axe may already be gone: send this
                # only if you hold it (drop) or it lies here (get); the
                # reader steps past it when the next plan command comes.
                row["ifaxe"] = True
            table.append(row)
            lines.append(c)
            prev = loc
        bmeta = ""
        for bi, bp in branches:             # a branch window inside this leg -> window.__branchmeta
            if not start_of[k] <= bi < start_of[k] + len(leg):
                continue
            j0 = bi - start_of[k]
            if j0 == 0:
                raise SystemExit(f"{name}: a branch line may not start a leg (leg {k})")
            row_at = sum(1 for (c, _l, _d) in leg[:j0] if c not in AXE_RULES) + 1

            def _rows(route, locs_from, ofs):
                out, prev_loc = [], locs_from[ofs - 1][1]
                for t, c in enumerate(route):
                    loc = locs_from[ofs + t][1]
                    rid = l2r.get(loc, f"loc{loc}")
                    mv = loc != prev_loc
                    out.append({"n": row_at + t, "cmd": c, "room": rid, "move": mv,
                                "sigs": sigs.get(rid, []) if mv else []})
                    prev_loc = loc
                return out
            loot = next((r["n"] for r in table if r.get("special") == "loot"), None)
            pre = seen0 is not None and seen0 >= bi   # the last first sighting is inside or after the window
            if pre or bp.get("unequal"):
                # FKT15 (2026-12-08): a branch BEFORE the last first sighting decides on the run's whole
                # over-plan (as colossal_replay.py: nothing seen yet to count from), so it needs no loot row;
                # `| unequal` routes are spliced in by the page (colossal_make_install.py BRANCH2_JS)
                if not pre:
                    raise SystemExit(f"{name}: an `unequal` branch must come before the last first sighting")
                bmeta = "window.__branchmeta=" + json.dumps(
                    {"name": f"{name} branch", "n": bp["n"], "at": row_at, "leg": k, "pre": True,
                     "unequal": len(bp["A"]) != len(bp["B"]),
                     "rowsA": _rows(bp["A"], leg, j0), "rowsB": _rows(bp["B"], rows_b, bi), "loot_row": None}) + ";"
            else:
                if loot is None or loot >= row_at:
                    raise SystemExit(f"{name}: the branch must come after the leg's loot row (the chest sighting)")
                bmeta = "window.__branchmeta=" + json.dumps(
                    {"name": f"{name} branch", "n": bp["n"], "at": row_at,
                     "rowsA": _rows(bp["A"], leg, j0), "rowsB": _rows(bp["B"], rows_b, bi), "loot_row": loot}) + ";"
        (HERE / f"{name}_leg{k}.txt").write_text("\n".join(lines) + "\n")
        meta = ""
        if k in budget:
            prev = budget.get(k - 1, {}).get("base_turns", 0)
            meta = ("window.__legmeta=" + json.dumps(
                {"leg": k, "budget": budget[k]["budget"], "base_before": prev}) + ";")
        (HERE / f"{name}_leg{k}.js").write_text(
            "window.__plan=" + json.dumps(table) + ";" + meta + bmeta + "window.__pi=0;'"
            + f"{name} leg {k} loaded: '+window.__plan.length")
        first = next((l for c, l, _d in leg if c not in AXE_RULES), leg[0][1])
        out.append(f"| {k} | {', '.join(banked) or '—'} | {len(lines)} | "
                   f"{l2r.get(first, first)} → {l2r.get(leg[-1][1], leg[-1][1])} | "
                   f"`{name}_leg{k}.txt`, `{name}_leg{k}.js` |")
    eg = [c for c, _l, _d in endgame]
    (HERE / f"{name}_endgame.txt").write_text("\n".join(eg) + "\n")
    out.append(f"| E | magazine, closing, blast | {len(eg)} | — | `{name}_endgame.txt` |")
    what = {"axe-leave-all": "after ANY `throw axe` (hit or miss), do NOT `get axe`; "
                             "never pick a left axe up again",
            "axe-leave-kill": "after a KILLING throw, do NOT `get axe`; after a miss, "
                              "`get axe` as usual; never pick a left axe up again",
            "axe-keep": "always `get axe` after a throw (Rule D1)",
            "axe-nothrow": "never `throw axe` and never `get axe`; keep to the plan and let a "
                           "follower trail (no stab on a turn you change rooms)"}
    if budget:
        out += ["", "**Restart budget (Rule 53, `" + bfile.name + "`):** running over-plan "
                "(game turns past the dwarf-free plan) allowed at the end of each leg: "
                + ", ".join(f"leg {k} <= {L['budget']}" for k, L in sorted(budget.items()))
                + ". Over it, or dead: `new adventure`. The in-page reader stops the batch."]
    for k, c in axe_rules:
        out += ["", f"**Axe rule from leg {k} on (`{c}`, no game turn, not in the leg "
                f"files):** {what[c]}. Source: `colossal_strategy.md` "
                f"{'§1f' if c == 'axe-nothrow' else '§1c'}."]
        if c == "axe-nothrow":
            out += ["", "**Planned `drop axe` / `get axe` are IF-AXE steps:** under `axe-nothrow` "
                    "you never hold the axe, so skip both (no turn). The reader steps past them "
                    "when the next plan command arrives."]
        elif c != "axe-keep":
            out += ["", "**Planned `drop axe` / `get axe` from then on are IF-AXE steps:** "
                    "send `drop axe` only if you hold the axe, `get axe` only if it lies "
                    "in the room; otherwise skip it (no turn). The reader steps past a "
                    "skipped IF-AXE row when the next plan command arrives."]
    (HERE / f"{name}_replay.txt").write_text(pathlib.Path(src).read_text())
    # Shortest-path review, every build (user, 2026-12-07): table BFS,
    # each hit engine-verified once (colossal_paths.py; < 1 s).
    try:
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            hits = _load("colossal_paths").analyze(src)
        out += ["", "## Shorter walking found (`colossal_paths.py`, engine-verified)", ""]
        out += ([f"- cmd #{i}: loc {a} -> {b}: `{' '.join(seg)}` ({len(seg)}) -> "
                 f"`{' '.join(best)}` ({len(best)})" for i, a, b, seg, best in hits]
                or ["- none"])
        out += ["", "Already excluded: walks with a stay-in-place move (the troll-recall "
                "`cross`) and magic words after `wait-closing` (refused while closing)."]
    except Exception as e:  # noqa: BLE001 - the review never blocks a build
        out += ["", f"(path review skipped: {e!r})"]
    # Projected total (user, 2026-12-07: "the 241 plan is one turn optimistic").
    # Counted by playing the chain dwarf-free with the closing clock exact
    # (colossal_clock_eval.py), never by adding leg counts to a fixed endgame:
    # the wait is 30 minus the deep ticks after the last first sighting, and a
    # tick is judged by the room at the START of the turn (`s` from Y2 does not tick).
    try:
        r = _load("colossal_clock_eval").evaluate(_load("colossal_clock_eval").read_cmds(src))
        out += ["", "## Projected total (dwarf-free, closing clock exact; `colossal_clock_eval.py`)", "",
                f"- **{r['turns']} turns**, score {r['score']}; last treasure first seen at cmd "
                f"`{r['last_seen']}`; deep turns after it {r['deep_after']}; `inventory` waits {r['wait_inv']}.",
                "- Live floor: the pirate must rob for the chest to exist, so expect at least this; "
                "a robbery that leaves the bait in the den adds a `get` AFTER the den, which ticks the "
                "clock and is free."]
        if r["score"] != 350 or r["unbanked"] or r["carried_at_close"]:
            out += [f"- **NOT 350**: unbanked {r['unbanked']}, carried at closing {r['carried_at_close']}"]
    except Exception as e:  # noqa: BLE001
        out += ["", f"(projection skipped: {e!r})"]
    (HERE / f"{name}_chain.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
