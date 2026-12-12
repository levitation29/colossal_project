"""Shared code for the theory research tools (fkt_theory_research_workflow.md).

  engine()            the real game engine functions of colossal_replay.py (run, TURNS, DEATH_I, ...), loaded once
  traces(chain, n)    per-seed play of <chain>_replay.txt on seeds 0..n-1, cached in tools_live/theory/data/
  ledger helpers      load_ledger / save_ledger / record_result (tools_live/theory/theory_ledger.json)

A trace row is {"seed", "turns": [game turns after each plan command], "death_i": 1-based plan index of the first
death or None, "score", "final_turns"}. "base" is the same list for the dwarf-free game (no dwarves, no pirate).
Over-plan after command i = turns[i] - base[i].
"""
import datetime, hashlib, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
TH = ROOT / "tools_live" / "theory"
DATA = TH / "data"
LEDGER = TH / "theory_ledger.json"
_ENG = {}
TRACE_V = 2          # bump when the trace row format changes (old caches are rebuilt)


def engine():
    """colossal_replay.py's functions without its command line (the file parses argv at import)."""
    if not _ENG:
        src = (ROOT / "colossal_replay.py").read_text()
        cut = src.index("ap = argparse.ArgumentParser()")
        g = {"__file__": str(ROOT / "colossal_replay.py"), "__name__": "colossal_replay_lib"}
        exec(compile(src[:cut], str(ROOT / "colossal_replay.py"), "exec"), g)
        _ENG.update(g)
    return _ENG


def plan(chain):
    """Commands of a chain (<chain>_replay.txt) or of a candidate file (a path ending in .txt)."""
    p = pathlib.Path(chain) if str(chain).endswith(".txt") else ROOT / f"{chain}_replay.txt"
    if not p.is_absolute(): p = ROOT / p
    if not p.exists(): sys.exit(f"no {p.name}: build the chain first (colossal_fkt.py)")
    return [l.strip() for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")]


def plan_hash(cmds):
    return hashlib.md5("\n".join(cmds).encode()).hexdigest()[:10]


def engine_hash():
    """Hash of the code a simulated game depends on: a cache made by other code is rebuilt, not trusted."""
    h = hashlib.md5()
    for f in ("colossal_replay.py", "colossal_branch.py", "source/python-adventure/adventure/game.py",
              "source/python-adventure/adventure/model.py", "source/python-adventure/adventure/advent.dat"):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:10]


def traces(chain, seeds, refresh=False):
    """Play the chain on seeds 0..seeds-1 (policy 'smart', as the budget files do). Cached; the cache is tied to
    the plan's hash and the engine's hash, so a changed chain file or changed game code is re-simulated."""
    cmds = plan(chain)
    DATA.mkdir(exist_ok=True)
    f = DATA / f"trace_{name_of(chain)}_{seeds}.json"
    if f.exists() and not refresh:
        d = json.loads(f.read_text())
        if d.get("plan_hash") == plan_hash(cmds) and d.get("v") == TRACE_V and d.get("engine_hash") == engine_hash(): return d
    E = engine()
    E["run"](cmds, 0, quiet=True)
    base = list(E["TURNS"])
    rows = []
    for s in range(seeds):
        g, _n, out, _st = E["run"](cmds, s)
        died = any("GOTTEN YOURSELF KILLED" in c.upper() for c in out)
        rows.append({"seed": s, "turns": list(E["TURNS"]), "death_i": (E["DEATH_I"][0] if E["DEATH_I"] else len(cmds)) if died else None,
                     "score": g.compute_score()[0], "final_turns": g.turns, "ev": events(out[2:])})
    d = {"v": TRACE_V, "engine_hash": engine_hash(), "chain": chain, "plan_hash": plan_hash(cmds), "seeds": seeds, "policy": E["POLICY"], "commands": cmds,
         "base": base, "made": now(), "rows": rows}
    f.write_text(json.dumps(d) + "\n")
    return d


def events(replies):
    """Event positions in a list of replies (one per command SENT, resends and reactions included; 1-based).
    The same function reads simulated output and live transcripts, so the two are counted the same way."""
    ev = {"first_dwarf": None, "knives": [], "hits": [], "blocks": [], "robbed": None, "death": None, "sent": len(replies)}
    for k, r in enumerate(replies, 1):
        u = r.upper()
        if ev["first_dwarf"] is None and "DWARF" in u: ev["first_dwarf"] = k
        m = re.search(r"(\d+) OF THEM THROW KNIVES", u)
        n = len(re.findall("KNIFE IS THROWN", u)) + (int(m.group(1)) if m else 0)
        ev["knives"] += [k] * n
        if re.search(r"GETS YOU|GET YOU", u): ev["hits"].append(k)
        if "DWARF WITH A BIG KNIFE BLOCKS" in u: ev["blocks"].append(k)
        if ev["robbed"] is None and "BOOTY" in u: ev["robbed"] = k
        if "GOTTEN YOURSELF KILLED" in u or "YOU ARE DEAD" in u or "REINCARNAT" in u:
            ev["death"] = ev["death"] or k
    return ev


def name_of(chain):
    """Short name for file names: the chain, or a candidate file's stem."""
    return pathlib.Path(chain).stem if str(chain).endswith(".txt") else chain


def usage(doc, a):
    if "-h" in a or "--help" in a: sys.exit(doc)


def now():
    """Workspace clock in Kevin's zone (MST = UTC-7, no daylight saving in December)."""
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=7)).strftime("%Y-%m-%d %H:%M MST")


def load_ledger():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"experiments": []}


def save_ledger(L):
    LEDGER.write_text(json.dumps(L, indent=1) + "\n")


def record_result(exp_id, tool, params, result, verdict, files=()):
    """Append one run of an experiment to the ledger (never overwrites earlier runs)."""
    L = load_ledger()
    e = next((x for x in L["experiments"] if x["id"] == exp_id), None)
    if e is None: sys.exit(f"experiment {exp_id} is not in the ledger: add it first (th_ledger.py add)")
    e.setdefault("runs", []).append({"when": now(), "tool": tool, "params": params, "result": result,
                                     "verdict": verdict, "files": list(files)})
    save_ledger(L)
