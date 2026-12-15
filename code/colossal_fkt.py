#!/usr/bin/env python3
"""FKT tweak tool: evaluate, path, save, simulate and summarise tweaked chains
(fkt_tweak_workflow.md). The default live chain is DEFAULT below (FKT11swapLegs from run 43).

    python3 -I colossal_fkt.py eval FILE                      # dwarf-free, closing clock exact
    python3 -I colossal_fkt.py path FILE UPTO TARGET          # state-aware BFS after the first UPTO commands
    python3 -I colossal_fkt.py save NAME FILE --parent P --cycle C --idea "..." [--allow-knife-spots "why"]
                                                              # refuses a chain that feeds a dwarf or adds knife spots
    python3 -I colossal_fkt.py sim NAME [--seeds 800] [--record 243]
    python3 -I colossal_fkt.py note NAME --good "..." --bad "..." [--lesson "..."]
    python3 -I colossal_fkt.py baseline NAME                  # log an existing chain (e.g. RAtweaked) for comparison
    python3 -I colossal_fkt.py attempt TAG FILE --cycle C --idea "..."  # log a candidate NOT saved as a chain
    python3 -I colossal_fkt.py words NAME                     # words never sent in a live run (check before a live trial)
    python3 -I colossal_fkt.py compare A.json B.json            # same-seed comparison of two --death-by-cmd outputs (T7)
    python3 -I colossal_fkt.py cost BUDGET.json --record R [--limits LIMITS.json] [--pace 8.5]
                                                              # attempts / hours per record, from a sim's per-seed rows (T8)
    python3 -I colossal_fkt.py summary                        # rewrite fkt_tweak_attempts.md from the log

Naming: every tweak is a chain named FKT<nn><slug> (letters and digits only,
e.g. FKT02eggsden), saved with the chain file schema
(colossal_file_formats.md, colossal_walkthrough_chain.py): NAME_replay.txt,
NAME_chain.md, NAME_leg<k>.txt/.js, NAME_endgame.txt. `save` REFUSES a name
whose files already exist: no chain, leg or speed-run file is ever overwritten.

Log: tools_live/fkt/attempts.jsonl (append-only, one JSON object per event).
A rename (Kevin's request only) is an event too: the old chain's files move to
_archive/<OLD>/ and the summary lists the attempt under its new name.
`summary` rebuilds fkt_tweak_attempts.md from it: every attempt, its numbers,
good/bad notes, lessons, and the CURRENT BEST (most seeds beating the record
in order: fewest turns any simulated seed reached 350 in, then the median at 350,
then deaths; Kevin, 2026-12-07).

ENFORCES: fkt_tweak_workflow.md §6 (unique names, no overwrite, every attempt
logged, current best recorded).
"""
import argparse
import datetime
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
LOG = HERE / "tools_live" / "fkt" / "attempts.jsonl"
SUMMARY = HERE / "fkt_tweak_attempts.md"
DEFAULT = "FKT30noRodDoorOnEggsReturn"   # live default after run 164's record 220 (judgement call under Kevin's 2026-12-15 "use your best judgement", 2026-12-15 02:43 UTC-07 / 09:43Z: vs 220 FKT30 259/2400, limits 7/7/8/8; FKT29 21/2400; FKT31 117/2400); before: FKT29noRodDenTrip1, live default from run 127's record (Kevin 2026-12-14 15:47 UTC-07 / 22:47Z: vs 222 222/2400, limits 6/6/7; FKT25 can no longer beat 222: 223 dwarf-free, 0/2400); before: FKT25fromFKT18t17DragonBeforeVase live default from run 71 (record 225 by run 81, ties 111/114); before it: live default from run 52 (Kevin 10:28 2026-12-08: vs 227 191/2400, 3.4 h/record; FKT15 53/2400, 9.9 h); before: FKT15vaseBranch live default from run 47 leg 3 (Kevin 01:31 2026-12-08: vs 228 130/800, 1.8 h/record); before: FKT13denL3margin2 live default from run 46 (Kevin 00:15 2026-12-08: vs 228 it beats in 98/800, FKT14 15/800); FKT14silverLastM2 run 45 (record 228)
NAME_RE = re.compile(r"^FKT\d{2}[A-Za-z0-9]*$")


def _load(name):
    s = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


CE = _load("colossal_clock_eval")


def now():
    return datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")


def log(ev):
    if __import__("os").environ.get("FKT_NO_LOG"):      # tests: never write the real log
        return
    LOG.parent.mkdir(parents=True, exist_ok=True)
    ev["at"] = now()
    with LOG.open("a") as f:
        f.write(json.dumps(ev) + "\n")


def events():
    if not LOG.exists():
        return []
    return [json.loads(x) for x in LOG.read_text().splitlines() if x.strip()]


def evaluate(path):
    cmds = CE.read_cmds(path)
    r = CE.evaluate(cmds)
    spots, extra = knife_spots(cmds)
    r["knife_spots"] = [f"{t}:{c}@{loc}" for t, c, loc in spots]
    r["extra_knife_spots"] = [f"{t}:{c}@{loc}" for t, c, loc in extra]
    r["feeds_dwarf"] = [c for c in cmds if FEED_DWARF.search(c)]
    r["backtracks"] = [f"{t}:{c}@{a}->{b}" for t, c, a, b in backtracks(cmds)]
    r["ok"] = (r["score"] == 350 and not r["unbanked"] and not r["errors"]
               and not r["carried_at_close"])
    return r


def state_after(cmds):
    """Quiet game after cmds, specials played as colossal_clock_eval plays them."""
    g = CE.quiet()
    for c in cmds:
        if c == "bait-loop":
            if g.loc.n in (57, 83):
                g.do_command(["e"])
        elif c in ("loot", "bank"):
            objs = g.objects_here if c == "loot" else g.inventory
            for o in list(objs):
                if o.is_treasure and not (c == "loot" and o.is_fixed):
                    g.do_command([("get" if c == "loot" else "drop"), CE.LIVE.get(o.names[0], o.names[0])])
        elif c in ("wait-closing", "wait"):
            raise SystemExit("path: stop before the endgame specials")
        else:
            g.do_command(c.split())
            if g.yesno_callback:
                g.do_command(["yes"])
    return g


# KNIFE SPOTS (Kevin, 2026-12-07 14:59, after run 37; CDT_aware_planner_update.md §14-§15). A dwarf throws
# only on a turn it does not move: one already in the room the player ends the turn in. For a follower that
# is a stationary motion turn (game.py move_to back into the same room) in the deep cave. Every 350 chain has
# exactly these three, all required: `pour water` x2 in the west pit (loc 25: the beanstalk needs 2 waterings
# and only grows there) and the troll-blocked return `cross` (loc 122: after the toll he always comes back).
# A chain may not add more, and may not feed a dwarf (raises every knife's hit chance, 9.5% at dwarf_stage 3).
REQUIRED_SPOTS = {("pour water", 25): 2, ("cross", 122): 1}
FEED_DWARF = re.compile(r"^(feed|throw|toss|give)\b.*\b(dwarf|food)\b|^(feed|give) dwarf", re.I)


def backtracks(cmds):
    """Immediate backtracks in the deep cave over legs 1-4, played dwarf-free: a move straight back into
    the room you just came from (loc >= 15, not Y2). With a dwarf following, the game ALWAYS blocks such
    a move (game.py move_to: a dwarf whose old room is the destination) and the block is a throw: the
    knife hot spots of tools_live/rng/dwarf_heatmap.py (CDT_aware_planner_update.md §16).
    Returns [(turn, cmd, from_loc, to_loc)]."""
    g = CE.quiet()
    out, prev = [], None
    for c in cmds:
        if c in ("wait-closing", "wait") or c.startswith("wait-closing "):
            break
        if c in ("axe-nothrow", "axe-keep", "axe-leave-kill", "axe-leave-all", "loot", "bank"):
            continue
        if c == "bait-loop":
            c = "e" if g.loc.n in (57, 83) else None
            if c is None:
                continue
        l0 = g.loc
        g.do_command(c.split())
        if g.yesno_callback:   # NX1 (2026-12-09): "yes" only to kill dragon, like the bot
            g.do_command(["yes"] if c.startswith("kill dragon") else ["no"])
        if g.loc is not l0:
            if prev is not None and g.loc is prev and g.loc.n >= 15 and g.loc.n != 33:
                out.append((g.turns, c, l0.n, g.loc.n))
            prev = l0
    return out


def sighting_turn(cmds):
    """Turn (dwarf-free) on which the last treasure is first seen: the closing clock starts there."""
    g = CE.quiet()
    for c in cmds:
        if c in ("wait-closing", "wait") or c.startswith("wait-closing "):
            break
        if c in ("axe-nothrow", "axe-keep", "axe-leave-kill", "axe-leave-all", "loot", "bank"):
            continue
        if c == "bait-loop":
            if g.loc.n not in (57, 83):
                continue
            c = "e"
        g.do_command(c.split())
        if g.yesno_callback:
            g.do_command(["yes"] if c.startswith("kill dragon") else ["no"])
        if g.treasures_not_found == 0:
            return g.turns
    return None


def exposed_backtracks(cmds, waits):
    """Planner score term (2026-12-09, after the FKT25 delay map, theory_research_plan.md §4.y): a forced straight-
    back move costs a turn when a follower blocks it, but only a turn that matters: before the last first sighting
    every block is a lost turn; after it the closing waits absorb blocks until they run out. So: backtracks before
    the sighting + backtracks after it beyond the plan's closing waits, each weighted 0.5-1.0 by how late it falls.
    Returns (weighted exposed, before, after)."""
    bt = backtracks(cmds)
    s = sighting_turn(cmds)
    pre = [t for t, *_ in bt if s is None or t <= s]
    post = [t for t, *_ in bt if not (s is None or t <= s)]
    exposed = pre + post[(waits or 0):]          # the first `waits` late blocks are absorbed by the closing waits
    # later spots weigh more (Kevin 08:35): the delay map loses most records late, where the games still on record
    # pace are (FKT25: loot, den exit, Soft Room). Weight 0.5 at turn 0 rising to 1.0 at the last banked turn.
    T = max([t for t, *_ in bt] + [s or 1])
    weighted = round(sum(0.5 + 0.5 * t / T for t in exposed), 2)
    return weighted, len(pre), len(post)


def knife_spots(cmds):
    """Stationary motion turns in the deep cave (loc >= 15, not Y2) over legs 1-4, played dwarf-free.
    Returns (spots, extra): spots = [(turn, cmd, loc)], extra = the ones beyond REQUIRED_SPOTS."""
    g = CE.quiet()
    spots, cur = [], {}
    mt = g.move_to

    def move_to(newloc=None):
        r = mt(newloc)
        if g.loc is cur.get("loc0") and g.loc.n >= 15 and g.loc.n != 33:
            spots.append((g.turns, cur.get("cmd"), g.loc.n))
        return r
    g.move_to = move_to

    def send(words):
        cur["loc0"], cur["cmd"] = g.loc, " ".join(words)
        g.do_command(words)
        if g.yesno_callback:
            g.do_command(["yes"])
    for c in cmds:
        if c in ("wait-closing", "wait") or c.startswith("wait-closing "):
            break                       # endgame waits are `inventory`: never a dwarf turn
        if c in ("axe-nothrow", "axe-keep", "axe-leave-kill", "axe-leave-all"):
            continue
        if c == "bait-loop":
            if g.loc.n in (57, 83):
                send(["e"])
        elif c in ("loot", "bank"):
            objs = g.objects_here if c == "loot" else g.inventory
            for o in list(objs):
                if o.is_treasure and not (c == "loot" and o.is_fixed):
                    send([("get" if c == "loot" else "drop"), CE.LIVE.get(o.names[0], o.names[0])])
        else:
            send(c.split())
    left = dict(REQUIRED_SPOTS)
    extra = []
    for t, c, loc in spots:
        k = (c, loc)
        if left.get(k, 0) > 0:
            left[k] -= 1
        else:
            extra.append((t, c, loc))
    return spots, extra


# Live convention: the walkthrough and every live run use the short direction words.
SHORT = {"north": "n", "south": "s", "east": "e", "west": "w", "up": "u", "down": "d",
         "northeast": "ne", "northwest": "nw", "southeast": "se", "southwest": "sw"}


def path(cmds, target):
    cp = _load("colossal_paths")
    g = state_after(cmds)
    p = cp.bfs(g, g.loc.n, target)
    if p is None:
        return None
    p = [SHORT.get(w, w) for w in p]
    if not cp.verify(g, p, target):
        raise SystemExit(f"path {p} failed engine verification")
    return p


def files_of(name):
    return sorted(HERE.glob(f"{name}_*"))


def cmd_save(a):
    if not NAME_RE.match(a.name):
        raise SystemExit(f"name {a.name!r}: use FKT<nn><slug>, letters/digits only (e.g. FKT02eggsden)")
    num = a.name[3:5]
    used = {re.match(r"FKT(\d{2})", x.name).group(1) for x in list(HERE.glob("FKT[0-9][0-9]*_replay.txt"))
            + list((HERE / "_archive").glob("FKT[0-9][0-9]*"))}
    used |= {e["name"][3:5] for e in events() if e.get("name", "").startswith("FKT")}
    if num in used:
        raise SystemExit(f"{a.name}: number FKT{num} is already used (numbers are never reused); "
                         f"next free: FKT{max(int(x) for x in used) + 1:02d}")
    if files_of(a.name):
        raise SystemExit(f"{a.name}: files exist ({', '.join(p.name for p in files_of(a.name))}); "
                         "never overwrite a chain: pick a new name")
    src = pathlib.Path(a.file)
    r = evaluate(src)
    if r["feeds_dwarf"]:
        raise SystemExit(f"{a.name}: feeds a dwarf ({r['feeds_dwarf']}): never (CDT_aware_planner_update.md §14)")
    if r["extra_knife_spots"] and not a.allow_knife_spots:
        raise SystemExit(f"{a.name}: adds knife spots beyond the 3 required ({r['extra_knife_spots']}): a turn in "
                         "place in the deep cave where any dwarf in the room throws (9.5% each). Use a moving "
                         "alternative, or pass --allow-knife-spots \"why\" (CDT_aware_planner_update.md §14)")
    body = src.read_text()
    head = (f"# {a.name}: FKT tweak (fkt_tweak_workflow.md), parent {a.parent}, cycle {a.cycle}\n"
            f"# idea: {a.idea}\n# saved {now()} by colossal_fkt.py save; dwarf-free {r['turns']} turns\n")
    if "axe-nothrow" not in body:
        head += "axe-nothrow\n"
    tmp = HERE / "tools_live" / "fkt" / f"{a.name}_src.txt"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(head + body)
    out = subprocess.run([sys.executable, "-I", str(HERE / "colossal_walkthrough_chain.py"), str(tmp), a.name],
                         capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(out.stderr[-2000:])
    log({"ev": "save", "name": a.name, "parent": a.parent, "cycle": a.cycle, "idea": a.idea,
         "eval": {k: r[k] for k in ("turns", "score", "ok", "last_seen", "deep_after", "wait_inv",
                                    "carried_at_close", "unbanked")}})
    print(json.dumps({"saved": a.name, "files": [p.name for p in files_of(a.name)], "turns": r["turns"],
                      "ok": r["ok"], "wait_inv": r["wait_inv"]}))


def cmd_sim(a):
    rp = HERE / f"{a.name}_replay.txt"
    if not rp.exists():
        raise SystemExit(f"{rp.name} missing: save it first")
    d = HERE / "tools_live" / "fkt"
    bj, dj = d / f"{a.name}_budget_{a.record}.json", d / f"{a.name}_death.json"
    runs = [["--death-by-cmd", str(dj)]]
    if not (a.death_only and bj.exists()):
        runs.insert(0, ["--restart-budget", str(bj), "--record", str(a.record)])
    for extra in runs:
        out = subprocess.run([sys.executable, "-I", str(HERE / "colossal_replay.py"), str(rp),
                              "--seeds", str(a.seeds)] + extra, capture_output=True, text=True, timeout=1800)
        if out.returncode:
            raise SystemExit(out.stderr[-2000:])
    b, dd = json.loads(bj.read_text()), json.loads(dj.read_text())
    legs = [L["last_cmd_index"] for L in b["legs"]]
    alive, per = a.seeds, []
    prev = 0
    for k, end in enumerate(legs + [10 ** 9], 1):
        n = sum(1 for x in dd["death_at"] if prev < x <= end) if k > 1 else sum(1 for x in dd["death_at"] if x <= end)
        per.append(round(100 * n / alive, 1) if alive else None)
        alive -= n
        prev = end
    res = {"seeds": a.seeds, "record": a.record, "beat": b["beat"], "deaths": dd["deaths"],
           "reached_350": dd["reached_350"], "median_350": dd["median_turns_350"],
           "min_350": dd.get("min_turns_350"),
           "n_at_min": dd.get("turns_350", []).count(dd.get("min_turns_350")),
           "budgets": [L["budget"] for L in b["legs"]], "death_pct_per_leg": per}
    log({"ev": "sim", "name": a.name, "sim": res})
    print(json.dumps({"name": a.name, **res}))


def _evlog(kind, name, file, extra):
    r = evaluate(file)
    log({"ev": kind, "name": name, **extra,
         "eval": {k: r[k] for k in ("turns", "score", "ok", "last_seen", "deep_after", "wait_inv",
                                    "carried_at_close", "unbanked")}})
    print(json.dumps({"logged": name, "turns": r["turns"], "ok": r["ok"], "wait_inv": r["wait_inv"]}))


def cmd_baseline(a):
    _evlog("baseline", a.name, HERE / f"{a.name}_replay.txt",
           {"parent": "", "cycle": 0, "idea": "existing chain, logged for comparison"})


def cmd_attempt(a):
    _evlog("attempt", a.tag, a.file, {"parent": a.parent, "cycle": a.cycle, "idea": a.idea, "file": a.file})


def live_words():
    """Every command word ever sent live: colossal_moves.md and tools_live/run*_commands.txt."""
    seen = set()
    mv = HERE / "colossal_moves.md"
    snap = HERE / "tools_live" / "live_words.json"   # the word list alone, for the published tools (no play log)
    if not mv.exists() and snap.exists():
        return set(json.loads(snap.read_text()))
    if mv.exists():
        for c in re.findall(r"\*\*Command:\*\* `([^`]*)`", mv.read_text()):
            seen.update(c.lower().split())
    for f in (HERE / "tools_live").glob("run*_commands.txt"):
        for line in f.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                seen.update(line.split("(")[0].lower().split())
    return seen


def cmd_words(a):
    seen = live_words()
    seen5 = {w[:5] for w in seen}
    special = {"bait-loop", "loot", "bank", "wait-closing", "wait", "axe-nothrow"}
    new = {}
    CB = _load("colossal_branch")
    raw = [x.strip() for x in (HERE / f"{a.name}_replay.txt").read_text().splitlines()
           if x.strip() and not x.startswith("#")]
    for i, c in enumerate(CB.all_words(raw), 1):     # both routes of a branch line are live words
        if c in special or c.startswith("axe-"):
            continue
        for w in c.lower().split():
            if w not in seen and w[:5] not in seen5:
                new.setdefault(w, []).append(i)
    log({"ev": "words", "name": a.name, "new_words": sorted(new)})
    print(json.dumps({"name": a.name, "live_words_known": len(seen),
                      "never_sent_live": {w: v[:5] for w, v in sorted(new.items())}}))


def cmd_compare(a):
    """Same seeds, two chains: per-seed outcome table (T7 / X5)."""
    A = {x[0]: x for x in json.loads(pathlib.Path(a.a).read_text())["per_seed"]}
    B = {x[0]: x for x in json.loads(pathlib.Path(a.b).read_text())["per_seed"]}
    both = sorted(set(A) & set(B))
    ok = lambda x: x[1] == 350
    t = {"both_350": 0, "only_A": 0, "only_B": 0, "neither": 0, "A_fewer": 0, "B_fewer": 0, "same_turns": 0}
    diffs = []
    for s_ in both:
        x, y = A[s_], B[s_]
        if ok(x) and ok(y):
            t["both_350"] += 1
            d = x[2] - y[2]; diffs.append(d)
            t["A_fewer" if d < 0 else "B_fewer" if d > 0 else "same_turns"] += 1
        elif ok(x): t["only_A"] += 1
        elif ok(y): t["only_B"] += 1
        else: t["neither"] += 1
    t["mean_turn_diff_A_minus_B"] = round(sum(diffs) / len(diffs), 2) if diffs else None
    t["seeds"] = len(both)
    log({"ev": "compare", "name": f"{pathlib.Path(a.a).stem} vs {pathlib.Path(a.b).stem}", "result": t})
    print(json.dumps(t))


def cmd_cost(a):
    """Attempts and hours per record (T8), from the per-seed rows a `sim` already wrote: no second
    simulation. An attempt ends at the first leg end over its limit (live it ends a little earlier,
    mid-leg), at a death, or at the finish; it beats the record if it scores 350 in fewer turns
    than --record. --limits: restart limits from another budget file (default: this file's own)."""
    d = json.loads(pathlib.Path(a.budget).read_text())
    if "seed_rows" not in d:
        raise SystemExit(f"{a.budget} has no seed_rows: re-run `colossal_fkt.py sim` (simulator updated 2026-12-07)")
    lim_src = json.loads(pathlib.Path(a.limits).read_text()) if a.limits else d
    limits = [L["budget"] for L in lim_src["legs"]]
    base = d["base_at_leg_end"]
    if len(limits) != len(base):
        raise SystemExit(f"limits for {len(limits)} legs, chain has {len(base)}")
    cost = beat = 0
    for _s, ends, death_t, final, score in d["seed_rows"]:
        stop = None
        for k, t in enumerate(ends):
            if t is None:
                break
            if limits[k] is not None and t - base[k] > limits[k]:
                stop = t
                break
        if stop is None:
            stop = death_t if death_t is not None else final
            beat += death_t is None and score == 350 and final < a.record
        cost += stop
    n = len(d["seed_rows"])
    per = cost / n
    attempts = n / beat if beat else float("inf")
    res = {"seeds": n, "record": a.record, "limits": limits, "beat": beat,
           "commands_per_attempt": round(per), "attempts_per_record": round(attempts, 1),
           "commands_per_record": round(per * attempts) if beat else None,
           "hours_per_record": round(per * attempts / a.pace / 60, 1) if beat else None, "pace": a.pace}
    # Rule ER (certain-block early restart, colossal_strategy.md §4c): if th_early_restart.py measured this chain
    # against the same record, report its saving next to the leg-end figure (it ends attempts mid-leg, earlier)
    chain = pathlib.Path(a.budget).stem.split("_budget_")[0]
    erf = HERE / "data" / f"early_restart_{chain}.json"
    if erf.exists():
        er = json.loads(erf.read_text())
        if er.get("record") == a.record and er.get("turns_per_record_current"):
            f = er["turns_per_record_er"] / er["turns_per_record_current"]
            res["rule_er"] = {"turns_per_record_live_lookahead": er["turns_per_record_current"],
                              "turns_per_record_with_er": er["turns_per_record_er"], "records_lost": len(er["records_lost"]),
                              "hours_per_record_est": round(res["hours_per_record"] * f, 1) if res["hours_per_record"] else None}
    log({"ev": "cost", "name": pathlib.Path(a.budget).stem, "result": res})
    print(json.dumps(res))


def cmd_note(a):
    log({"ev": "note", "name": a.name, "good": a.good, "bad": a.bad, "lesson": a.lesson, "idea": a.idea})
    print("noted")


def cmd_summary(_a):
    ev = events()
    rows, order = {}, []
    lessons = []
    renamed = {e["name"]: e["new"] for e in ev if e["ev"] == "rename"}
    for e in ev:
        if e["ev"] == "rename":
            continue
        if e["ev"] in ("compare", "cost"):
            lessons.append((e["at"], e["name"], e["ev"] + ": " + json.dumps(e["result"])))
            continue
        n = renamed.get(e["name"], e["name"])
        if n not in rows:
            rows[n] = {"name": n}
            order.append(n)
        r = rows[n]
        if e["ev"] in ("save", "baseline", "attempt"):
            r.update(parent=e["parent"], cycle=e["cycle"], idea=e["idea"], turns=e["eval"]["turns"],
                     ok=e["eval"]["ok"], wait=e["eval"]["wait_inv"], saved=e["at"],
                     kind={"save": "chain", "baseline": "baseline", "attempt": "not saved"}[e["ev"]])
        elif e["ev"] == "sim":
            r["sim"] = e["sim"]
        elif e["ev"] == "words":
            r["new_words"] = e["new_words"]
        elif e["ev"] == "note":
            r["good"], r["bad"] = e.get("good") or r.get("good"), e.get("bad") or r.get("bad")
            if e.get("idea"):
                r["idea_override"] = e["idea"]
            if e.get("lesson"):
                lessons.append((e["at"], n, e["lesson"]))
    for old, new in renamed.items():
        if new in rows:
            rows[new]["idea"] = f"(renamed from {old}) " + rows[new].get("idea", "")
    for r in rows.values():
        if r.get("idea_override"):
            r["idea"] = r["idea_override"]
    simmed = [rows[n] for n in order if "sim" in rows[n] and rows[n].get("ok")]
    # Best (Kevin, 2026-12-07 11:16): the FEWEST turns any simulated seed reached 350 in;
    # then the median at 350; then deaths. Ties beyond that: more seeds at the minimum, then
    # fewer words never sent live (`words NAME`; unchecked counts as one).
    # Judging rule since 2026-12-07 22:35 (Z pass, CDT_aware_planner_update.md §20): among sims against the
    # current (lowest) record, the highest SHARE of seeds that beat it (seed counts differ: 800 vs 2,400); then fewer deaths (share); then median; then the old
    # fewest-turns key. (The 11:16 rule ranked FKT12, 224 but 121 beat, above FKT14, 246 beat.)
    rec = min((r["sim"].get("record") or 999 for r in simmed), default=None)
    pool = [r for r in simmed if (r["sim"].get("record") or 999) == rec] or simmed
    best = min(pool, key=lambda r: (-(r["sim"].get("beat") or 0) / (r["sim"].get("seeds") or 1),
                                    r["sim"]["deaths"] / (r["sim"].get("seeds") or 1),
                                    r["sim"]["median_350"] or 999, r["sim"].get("min_350") or 999,
                                    len(r.get("new_words", ["?"]))), default=None)
    out = ["# FKT tweak attempts (generated by `colossal_fkt.py summary`; do not edit by hand)", "",
           f"_Updated {now()}. Default live chain: **{DEFAULT}** (`colossal_fkt.py DEFAULT`; history in "
           f"`colossal_workflow.md` LIVE DEFAULT)._", "",
           "Rules: fkt_tweak_workflow.md. Log: `tools_live/fkt/attempts.jsonl` (append-only).", ""]
    if best:
        s = best["sim"]
        out += [f"## Current best tweak: **{best['name']}**", "",
                f"{best.get('idea', '')}. Dwarf-free {best.get('turns')} turns; simulator "
                f"fewest turns at 350: {s.get('min_350')} ({s.get('n_at_min')} seeds); median {s['median_350']}; "
                f"{s['beat']}/{s['seeds']} seeds beat {s['record']}; "
                f"{s['deaths']} deaths. Files: `{best['name']}_chain.md`, `{best['name']}_leg*.txt`, "
                f"`{best['name']}_replay.txt`.", ""]
    order.sort(key=lambda n: (rows[n].get("cycle", 99) if rows[n].get("cycle") is not None else 99))
    out += ["## All attempts (by cycle)", "",
            "Ranking (Kevin): fewest turns any seed reached 350 in, then median at 350, then deaths.", "",
            "| Name | Kind | Cycle | Parent | Idea | Dwarf-free turns | Waits | 350 ok | Fewest at 350 (seeds) | Beat record | Median at 350 | Deaths | Death % per leg | Good | Bad |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in order:
        r = rows[n]
        s = r.get("sim", {})
        out.append(f"| {n} | {r.get('kind', '')} | {r.get('cycle', '')} | {r.get('parent', '')} | {r.get('idea', '')} | "
                   f"{r.get('turns', '')} | {r.get('wait', '')} | {'yes' if r.get('ok') else 'NO'} | "
                   f"{(str(s.get('min_350')) + ' (' + str(s.get('n_at_min')) + ')') if s.get('min_350') else ''} | "
                   f"{(str(s.get('beat')) + '/' + str(s.get('seeds')) + ' vs ' + str(s.get('record'))) if s else 'not simmed'} | "
                   f"{s.get('median_350', '')} | {s.get('deaths', '')} | "
                   f"{' / '.join(str(x) for x in s.get('death_pct_per_leg', []))} | {r.get('good', '') or ''} | {r.get('bad', '') or ''} |")
    out += ["", "## Lessons learned", ""]
    out += [f"- {at} ({n}): {t}" for at, n, t in lessons] or ["- none yet"]
    SUMMARY.write_text("\n".join(out) + "\n")
    print("\n".join(out))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("eval"); p.add_argument("file")
    p = sp.add_parser("path"); p.add_argument("file"); p.add_argument("upto", type=int); p.add_argument("target", type=int)
    p = sp.add_parser("save"); p.add_argument("name"); p.add_argument("file")
    p.add_argument("--parent", default=DEFAULT); p.add_argument("--cycle", type=int, default=0); p.add_argument("--idea", required=True)
    p.add_argument("--allow-knife-spots", default="", help="save even with knife spots beyond the 3 required: give the reason")
    p = sp.add_parser("sim"); p.add_argument("name"); p.add_argument("--seeds", type=int, default=800); p.add_argument("--record", type=int, default=243)
    p.add_argument("--death-only", action="store_true", help="reuse an existing budget file; rerun only --death-by-cmd")
    p = sp.add_parser("note"); p.add_argument("name"); p.add_argument("--good", default=""); p.add_argument("--bad", default=""); p.add_argument("--lesson", default="")
    p.add_argument("--idea", default="", help="replace the attempt's one-line description (e.g. after a rename)")
    p = sp.add_parser("baseline"); p.add_argument("name")
    p = sp.add_parser("attempt"); p.add_argument("tag"); p.add_argument("file")
    p.add_argument("--parent", default=DEFAULT); p.add_argument("--cycle", type=int, default=0); p.add_argument("--idea", required=True)
    p = sp.add_parser("words"); p.add_argument("name")
    p = sp.add_parser("compare"); p.add_argument("a"); p.add_argument("b")
    p = sp.add_parser("cost"); p.add_argument("budget"); p.add_argument("--record", type=int, required=True)
    p.add_argument("--limits", default=None); p.add_argument("--pace", type=float, default=8.5)  # commands a minute at the 5 s Rule 54 wait (Kevin 17:03)
    sp.add_parser("summary")
    a = ap.parse_args(argv)
    if a.cmd == "eval":
        r = evaluate(a.file)
        print(json.dumps({k: r[k] for k in ("turns", "score", "ok", "last_seen", "deep_after", "wait_inv",
                                            "carried_at_close", "unbanked", "errors", "knife_spots",
                                            "extra_knife_spots", "feeds_dwarf", "backtracks")}))
    elif a.cmd == "path":
        print(path(CE.read_cmds(a.file)[:a.upto], a.target))
    else:
        {"save": cmd_save, "sim": cmd_sim, "note": cmd_note, "summary": cmd_summary,
         "baseline": cmd_baseline, "attempt": cmd_attempt, "words": cmd_words, "compare": cmd_compare, "cost": cmd_cost}[a.cmd](a)


if __name__ == "__main__":
    main(sys.argv[1:])
