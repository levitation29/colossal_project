#!/usr/bin/env python3
"""I30 (a): rank collected plans by their simulated LIVE finish, not their dwarf-free length (222 plan §8, I30).

    python3 -I tools_live/theory/i30_rank.py COLLECT.json SEEDS OUT.json [--top K] [--seed-start S]

COLLECT.json is a `th_search2.py cabs --collect N` result. Every plan is played in the engine on seeds
S..S+SEEDS-1 with dwarves and the pirate, straight through (no restart rules), exactly as `rank.py` does, and scored
on what the live record needs:
  p216 / p217 / p218   share of seeds finishing 350 in at most 216 / 217 / 218 turns
  blocks               mean dwarf blocks per finished game ("dwarf with a big knife blocks"; not the troll)
  rev                  certain-block reversals in the plan (a move straight back to the room just left, with no
                       stirring command between: the autoplayer's __erCertain rule), counted on the dwarf-free replay
  jstraight            turns played per finish at <= 218 with no restarts (a crude J: every game played to the end
                       or to death); comparable across plans, larger than the real J with restart limits
Sorted by p218, then p217. --top K prints the first K.
"""
import collections, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import th_common as C

REV = {'n': 's', 's': 'n', 'e': 'w', 'w': 'e', 'u': 'd', 'd': 'u', 'ne': 'sw', 'sw': 'ne', 'nw': 'se', 'se': 'nw'}
STIR = re.compile(r'^(pour|water|look|throw)', re.I)


def reversals(E, cmds):
    """Certain-block reversals on the dwarf-free replay (quiet=True): (k, cmd) for each move straight back to the
    room the player was in before the last move, with no stirring command (pour, water, look, throw) between."""
    E['run'](["axe-nothrow"] + cmds, 0, quiet=True)
    L = list(E['LOCS'])                            # LOCS[i] = location before command i+2, i.e. after command i+1
    locs = L[1:] + [None]                          # location after each plan command (index 0 = after cmds[0])
    out, hist, last_move_k, prev = [], [], None, L[0] if L else None
    for k, c in enumerate(cmds):
        loc = locs[k] if k < len(locs) else None
        if loc is not None and prev is not None and loc != prev:
            between = cmds[last_move_k + 1:k] if last_move_k is not None else []
            if c.lower() in REV and len(hist) >= 2 and loc == hist[-2] and not any(STIR.match(x) for x in between):
                out.append((k + 1, c))
            hist.append(loc); last_move_k = k
        if loc is not None: prev = loc
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[0] in ('-h', '--help'): print(__doc__); sys.exit(0)
    src, n, out = a[0], int(a[1]), a[2]
    top = int(a[a.index('--top') + 1]) if '--top' in a else 12
    s0 = int(a[a.index('--seed-start') + 1]) if '--seed-start' in a else 0
    d = json.loads(pathlib.Path(src).read_text())
    E = C.engine()
    rows = []
    for h, p in d['plans'].items():
        cmds = p['cmds'] + d['endgame']
        try: rev = len([x for x in reversals(E, cmds) if x[0] <= len(p['cmds'])])   # the endgame is the same for all
        except Exception: rev = None
        c, fin, blocks, played, mn = collections.Counter(), 0, 0, 0, 999
        for seed in range(s0, s0 + n):
            g, _n, outp, _s = E['run'](["axe-nothrow"] + cmds, seed)
            played += g.turns
            if g.compute_score()[0] == 350:
                fin += 1; mn = min(mn, g.turns)
                blocks += sum(1 for x in outp if 'dwarf with a big knife blocks' in x.lower())   # not the troll (fixed 2026-12-16)
                for r in (216, 217, 218): c[r] += g.turns <= r
        row = {'hash': h, 'dwarf_free': p['dwarf_free'], 'D': p.get('D'), 'rev': rev, 'finish': fin, 'min': mn,
               'p216': c[216] / n, 'p217': c[217] / n, 'p218': c[218] / n,
               'blocks': round(blocks / fin, 2) if fin else None,
               'jstraight': round(played / c[218]) if c[218] else None, 'trips': p.get('trips')}
        rows.append(row)
        print(f"{h} df {p['dwarf_free']} rev {rev} fin {fin} min {mn} <=216 {c[216]} <=217 {c[217]} <=218 {c[218]} "
              f"blocks {row['blocks']} J* {row['jstraight']}", flush=True)
    rows.sort(key=lambda r: (-r['p218'], -r['p217'], r['dwarf_free']))
    pathlib.Path(out).write_text(json.dumps({'made': C.now(), 'source': src, 'seeds': [s0, s0 + n - 1], 'rows': rows},
                                            indent=1) + "\n")
    print('TOP')
    for r in rows[:top]:
        print(r['hash'], r['dwarf_free'], 'rev', r['rev'], 'p218', round(r['p218'], 4), 'p217', round(r['p217'], 4),
              'p216', round(r['p216'], 4), 'min', r['min'], 'J*', r['jstraight'])


if __name__ == '__main__':
    main()
