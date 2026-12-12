#!/usr/bin/env python3
"""The fee shortcut: `fee`, two other commands, `foo` (no `fie`, no `foe`).

    python3 -I colossal_feeskip.py FILE            # print FILE's commands with the shortcut applied
    python3 -I colossal_feeskip.py FILE --check    # dwarf-free turns and score before and after

THE RULE (found 2026-12-08 by tools_live/theory/th_peephole.py, experiment T1a/T7; game.py `i_fee`):
  `fee` stores the turn number. `foo` works when it is said exactly 3 turns after that `fee`; the code never
  checks that `fie` and `foe` were said in between. `foo` also works in ANY room: the eggs go back to the Giant
  Room wherever you stand. So the two turns between `fee` and `foo` can be two commands the route needs anyway:
      ... X, Y, fee, fie, foe, foo   ->   ... fee, X, Y, foo          (2 turns saved)
  X and Y must each take exactly one game turn in a dwarf-free game (a move, a get, a drop ...); planner tokens
  that expand to several commands (bait-loop, loot, bank, wait ...) cannot be used, so with only one usable
  command before `fee` the rewrite is  Y, fee, fie, foe, foo -> fee, Y, fie, foo  (1 turn saved; `fie` there
  is only a filler turn).
ENFORCES: fkt_tweak_workflow.md §0b (every new plan uses the fee shortcut; one rule in one place).
STATUS  Engine fact (python-adventure 1.7, the port the bot runs). NOT YET TESTED LIVE as of 2026-12-08 12:50.
LIVE RULE  `foo` is the 3rd command SENT after `fee`, whatever happened in between. If a dwarf blocks X or Y the
  resend takes a turn, so send `foo` on time (it works in any room) and finish the walk after it. If `foo`
  answers "Nothing happens", say `fee fie foe foo` in full (4 turns) and apply the restart rule.
  The simulator (colossal_replay.py `_fee_due`) applies the same live rule since 2026-12-08 13:19.
USED BY  colossal_cdt_search.score (every searched candidate is rewritten before it is scored, FEESKIP = True),
  tools_live/theory/ (candidates), and any chain saved from them. Chains saved before 2026-12-08 12:50
  (FKT01-FKT15, RA*, M3*) still say the four words.
"""
import pathlib, sys

MULTI = ("bait", "loot", "bank", "wait", "axe-", "branch-delays", "get all", "drop all", "fee", "fie", "foe", "foo")


def usable(c):
    return not c.lower().startswith(MULTI)


def apply(cmds):
    """Rewrite every `fee, fie, foe, foo` in a command list. Returns a new list."""
    out = list(cmds); i = 0
    while i + 3 < len(out):
        if [c.lower() for c in out[i:i + 4]] == ["fee", "fie", "foe", "foo"]:
            pre = []
            j = i - 1
            while j >= 0 and len(pre) < 2 and usable(out[j]):
                pre.insert(0, out[j]); j -= 1
            if len(pre) == 2: new = ["fee"] + pre + ["foo"]
            elif len(pre) == 1: new = ["fee"] + pre + ["fie", "foo"]
            else: new = out[i:i + 4]
            out[i - len(pre):i + 4] = new
            i = i - len(pre) + len(new)
        else:
            i += 1
    return out


def main(a):
    if not a or a[0].startswith("-"): sys.exit(__doc__)
    L = pathlib.Path(a[0]).read_text().splitlines()
    cmds = [l.strip() for l in L if l.strip() and not l.startswith("#")]
    new = apply(cmds)
    if "--check" in a:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "tools_live" / "theory"))
        import th_common as C
        E = C.engine()
        for name, p in (("before", cmds), ("after", new)):
            g = E["run"](p, 1, quiet=True)[0]
            print(f"{name}: {len(p)} commands, dwarf-free {g.turns} turns, score {g.compute_score()[0]}")
    else:
        print("\n".join([l for l in L if l.startswith("#")] + new))


if __name__ == "__main__":
    main(sys.argv[1:])
