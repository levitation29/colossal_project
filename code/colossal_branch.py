#!/usr/bin/env python3
"""Branch lines in replay files: one shared reader for every tool (task_todo.md T1, 2026-12-07).

A replay line `branch-delays N | a,b,c | x,y,z` means: at this point play route A (`a b c`) if the run
is at most N turns over the dwarf-free plan since the last treasure was first seen, else route B
(`x y z`). Both routes must be equally long. A branch placed BEFORE the last first sighting compares the
run's whole over-plan with N (nothing is seen yet to count from; the simulator does the same).
`branch-delays N | a,b | x,y,z | unequal` (FKT15, 2026-12-08) explicitly allows routes of different
lengths: route B may then trade commands for closing waits (FKT15's vase branch: B is one command longer
and has 2 fewer waits). Dwarf-free tools still read route A; the page splices route B's rows in and keeps
measuring over-plan against route A (colossal_make_install.py), as the simulator does. The simulator (`colossal_replay.py`) decides per seed;
the live page decides in the reader (`colossal_make_install.py`, automatic). Every DWARF-FREE tool
(exact turns, leg tables, words, knife spots, the CDT search) reads ROUTE A in its place: with no
dwarves there is never a delay, so A is what the plan plays.

    import colossal_branch as CB
    CB.parse(line)                -> {"n": int, "A": [...], "B": [...]} or None
    CB.expand(lines, route="A")   -> the command list with the branch replaced by that route
    CB.find(lines)                -> [(index_in_expanded_A, parsed)] for every branch line
    CB.all_words(lines)           -> every command of BOTH routes (for the live-words check)

ENFORCES: equal-length routes unless the line ends with `| unequal` (refuses otherwise).
"""
PREFIX = "branch-delays "


def parse(line):
    s = line.strip()
    if not s.startswith(PREFIX):
        return None
    parts = [p.strip() for p in s[len(PREFIX):].split("|")]
    unequal = len(parts) == 4 and parts[3] == "unequal"
    if len(parts) != 3 and not unequal:
        raise ValueError(f"branch line needs `N | route A | route B` [`| unequal`]: {line!r}")
    a = [w.strip() for w in parts[1].split(",") if w.strip()]
    b = [w.strip() for w in parts[2].split(",") if w.strip()]
    if not a or not b or (len(a) != len(b) and not unequal):
        raise ValueError(f"branch routes must be non-empty and equally long ({len(a)} vs {len(b)}; "
                         f"end the line with `| unequal` to allow it): {line!r}")
    out = {"n": int(parts[0]), "A": a, "B": b}
    if unequal:
        out["unequal"] = True
    return out


def expand(lines, route="A"):
    out = []
    for ln in lines:
        p = parse(ln)
        out.extend(p[route] if p else [ln])
    return out


def find(lines):
    out, k = [], 0
    for ln in lines:
        p = parse(ln)
        if p:
            out.append((k, p))
            k += len(p["A"])
        else:
            k += 1
    return out


def all_words(lines):
    out = []
    for ln in lines:
        p = parse(ln)
        out.extend(p["A"] + p["B"] if p else [ln])
    return out
