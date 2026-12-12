#!/usr/bin/env python3
"""Restart limits chosen for the stated objective (imagined review i4 S-M1 / OR-M1; Kevin 2026-12-10 15:21).

    python3 -I tools_live/theory/th_limit_opt.py FIT_BUDGET.json TEST_BUDGET.json --record R [--boot 200]

Searches every limit set (each trip 0..5) for the fewest turns per record on the FIT seeds (an attempt ends at the
first trip end over its limit, as colossal_fkt.py cost scores it), then scores that set on the TEST seeds; compares
with the no-loss set of the budget file; bootstraps the FIT seeds to show how stable the chosen set is.
Writes data/i3/limit_opt_vs<R>.json.
"""
import itertools, json, pathlib, random, sys, collections
a = sys.argv[1:]; rec = int(a[a.index("--record") + 1]); B = int(a[a.index("--boot") + 1]) if "--boot" in a else 200
fit, test = (json.loads(pathlib.Path(x).read_text()) for x in a[:2])
base = fit["base_at_leg_end"]; own = tuple(L["budget"] for L in fit["legs"])
def per_seed(rows):   # for each seed: over-plan at each trip end (None = did not get there), its end turn, beat?
    out = []
    for _s, ends, death_t, final, sc in rows:
        overs = [(t - base[k]) if t is not None else None for k, t in enumerate(ends)]
        out.append((overs, ends, death_t, final, int(death_t is None and sc == 350 and final < rec)))
    return out
def score(P, lim, idx=None):
    b = c = 0
    for j in (idx if idx is not None else range(len(P))):
        overs, ends, death_t, final, beat = P[j]; stop = None
        for k, o in enumerate(overs):
            if o is None: break
            if o > lim[k]: stop = ends[k]; break
        if stop is None: stop = death_t if death_t is not None else final; b += beat
        c += stop
    return (c / b if b else float("inf")), b
PF, PT = per_seed(fit["seed_rows"]), per_seed(test["seed_rows"])
SETS = list(itertools.product(range(6), repeat=len(own)))
best = min(SETS, key=lambda L: score(PF, L)[0])
res = {"record": rec, "own_no_loss": own, "best_fit": best,
       "fit": {"own": score(PF, own), "best": score(PF, best)}, "test": {"own": score(PT, own), "best": score(PT, best)}}
rng = random.Random(5); n = len(PF); C = collections.Counter()
for _ in range(B):
    I = [rng.randrange(n) for _ in range(n)]
    C[min(SETS, key=lambda L: score(PF, L, I)[0])] += 1
res["boot_chosen"] = {"/".join(map(str, k)): v for k, v in C.most_common(8)}
print(json.dumps(res, indent=1))
pathlib.Path("data/i3").mkdir(parents=True, exist_ok=True); pathlib.Path(f"data/i3/limit_opt_vs{rec}.json").write_text(json.dumps(res, indent=1) + "\n")
