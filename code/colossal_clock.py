"""Closing-clock calculator (user, 2026-12-06, after run 23).

The source (game.py:465-475) runs a 30-command countdown (clock1) that
starts when the last unseen treasure is first described. It ticks at the
START of every command sent from a deep room (loc >= 15, not 33 = Y2),
whatever the command. At zero, "cave closing soon" prints and the command
still runs. Run 23 proved the live bot matches the source exactly
(dwarf-free replay of the live commands: closing at command #250, cave
closed at #267, both as live).

    python3 -I colossal_clock.py TRANSCRIPT [--from-line N]
    python3 -I colossal_clock.py COMPACT.txt    # one line from window.__clockInputCompact() (R81-6a)

With a `#PRE a|b` line (window.__clockInput() writes one: the endgame's steps before the waits)
it also replays those and prints the page line `PAGE: window.__loadEndgame(W)`, W = closing waits.

TRANSCRIPT is a 'You :: cmd' / 'TnT Stories :: reply' log (/tmp/run.txt);
--from-line is the 0-based line of the run's first command (after `new
adventure`). It replays the commands in the source engine with dwarves
and the pirate switched off (the chest is put at the pirate's den, as the
bait leg makes it) and prints clock1 now and the endgame delta:

    send `inventory` K-1 times, then `n`  (K = clock1 left)

`n` from R20 is a deep command, so it is the K-th tick: closing starts on
it and you arrive at Y2 already closing; `plugh` then panics (clock2 = 15).
That is 1 turn less than waiting for the message at R20 and then walking.
Off-plan commands (axe throws, resends) are in the transcript, so they are
counted; a move a dwarf blocked live is flagged, because the dwarf-free
replay makes it succeed.

ENFORCES: Rule E-clock (the endgame wait count comes from this tool, never
from waiting for the message)
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "source" / "python-adventure"))
from adventure import load_advent_dat  # noqa: E402
from adventure.game import Game  # noqa: E402


BOT_NOTES = ("new adventure", "check stats")    # bot commands: never reach the game


def commands(path, start=0):
    """Commands from a 'You ::' / 'TnT Stories ::' log, plus the 1-based indexes of moves a dwarf
    blocked live, plus the endgame's pre-steps from a `#PRE a|b` line (window.__clockInput())."""
    text = pathlib.Path(path).read_text()
    cmds, blocked, pre = [], [], []
    if not text.startswith("You :: ") and "~" in text:
        # R81-6a compact form from window.__clockInputCompact(): cmd~cmd~!B~...~#PRE a|b (one line)
        for tok in text.strip().split("~"):
            if tok.startswith("#PRE "):
                pre = [c.strip() for c in tok[5:].split("|") if c.strip()]
            elif tok == "!B":
                blocked.append(len(cmds))
            elif tok.strip() and tok.strip().lower() not in BOT_NOTES:
                cmds.append(tok.strip())
        return cmds, blocked, pre
    lines = text.splitlines()[start:]
    for ln in lines:
        if ln.startswith("#PRE "):
            pre = [c.strip() for c in ln[5:].split("|") if c.strip()]
        elif ln.startswith("You :: "):
            c = ln[7:].strip()
            if c.lower() not in BOT_NOTES:
                cmds.append(c)
        elif ln.startswith("TnT Stories :: ") and "dwarf with a big knife blocks your way" in ln.lower():
            # (only a DWARF block: "The troll steps out ... and blocks your way" is a real refusal the
            # dwarf-free replay reproduces itself; run 36 command 94)
            blocked.append(len(cmds))
    return cmds, blocked, pre


def replay(cmds, blocked=()):
    """Dwarf-free source replay. Returns per-command rows and the game."""
    g = Game(1)
    load_advent_dat(g)
    g.start()
    g.do_command(["no"])
    g.move_dwarves = g.describe_location           # no dwarves, no pirate
    g.chest.drop(g.rooms[114])                    # the den, as the bait leg leaves it
    rows, seen_at = [], None
    for i, c in enumerate(cmds, 1):
        c1, loc = g.clock1, g.loc.n
        g.output = ""
        # A move a dwarf blocked live left you in place but still took a turn (and a clock tick if
        # deep): replay it as `inventory`, which does exactly that, instead of letting it through.
        g.do_command(["inventory"] if i in blocked else c.split())
        if g.yesno_callback:
            g.do_command(["no"])
        if seen_at is None and g.treasures_not_found == 0:
            seen_at = i
        rows.append({"i": i, "cmd": c, "from": loc, "to": g.loc.n,
                     "tick": c1 > 0 and g.clock1 < c1, "clock1": g.clock1,
                     "closing": c1 > 0 and g.clock1 < 0})
        if g.is_closed:
            break
    return rows, seen_at, g


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    start = int(argv[argv.index("--from-line") + 1]) if "--from-line" in argv else 0
    cmds, blocked, pre = commands(argv[0], start)
    rows, seen_at, g = replay(cmds, set(blocked))
    if blocked:
        print(f"moves blocked by a dwarf live at commands {blocked}: replayed as a turn in place")
    if seen_at is None:
        print(f"{len(rows)} commands; the last treasure is not seen yet (clock1 = 30, not started)")
        return 0
    ticks = sum(r["tick"] for r in rows)
    print(f"last treasure first seen at command #{seen_at} ({rows[seen_at - 1]['cmd']!r}); "
          f"{ticks} deep tick(s) since")
    close = [r for r in rows if r["closing"]]
    if close:
        print(f"closing started at command #{close[0]['i']} ({close[0]['cmd']!r})")
        if pre:
            print("WARNING: the closing began BEFORE the endgame: if any treasure is not yet in the building, "
                  "350 is lost (`plugh` home is refused while closing): Rule 53, restart. If all are banked: "
                  "PAGE: window.__loadEndgame(0)")
        if not g.is_closed and not g.panic:
            if g.loc.n == 33:
                print("NEXT: `plugh` here at Y2 = the panic (clock2 -> 15)")
            else:
                print(f"NEXT: not at Y2 (loc {g.loc.n}); the panic fires ONLY at Y2: walk to Y2 "
                      "(from R20: `n`), then `plugh`. `plugh` anywhere else = \"Nothing happens\" (run 36)")
        if g.is_closed:
            print(f"cave closed at command #{rows[-1]['i']}")
        return 0
    k = g.clock1
    here = g.loc.n
    print(f"clock1 left: {k} (now at loc {here})")
    if pre:
        w = endgame_waits(g, pre)
        if w is None:
            print(f"the endgame's pre-steps {pre} start the closing themselves: PAGE: window.__loadEndgame(0)")
        else:
            print(f"PAGE: window.__loadEndgame({w})   ({w} closing wait(s) after {' '.join(pre)}; then `n` closes, "
                  "`plugh` at Y2 panics)")
    elif here >= 15 and here != 33:
        print(f"DELTA: send `inventory` x{k - 1}, then `n` (tick {k}: closing starts on it), then `plugh` (panic)")
    else:
        print("not standing deep: waits here do not tick; give the endgame's pre-steps "
              "(window.__clockInput() adds a #PRE line) to get the page's wait count")
    return 0


def endgame_waits(g, pre):
    """Closing waits W for the page's endgame driver: replay the endgame's pre-steps (e.g. `plugh`,
    `s`) in this dwarf-free game, then W = clock1 left - 1, so `n` is the closing tick. None if the
    pre-steps start the closing themselves."""
    for c in pre:
        g.output = ""
        g.do_command(c.split())
        if g.yesno_callback:
            g.do_command(["no"])
        if g.clock1 < 0:
            return None
    return max(g.clock1 - 1, 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
