#!/usr/bin/env python3
"""Optimal-stopping example for the papers (ACG imagined review i7: game_search, or, statistics).

    python3 -I tools_live/theory/th_stop_example.py

For a game at a trip end with over-plan o, under the continuation limits L (the attempt ends at a later trip end
over its limit, at a death, or at the finish): n, records (final < 226, score 350, alive), rho = records/n and the
mean remaining turns. Seeds 0-2,399 (budget file) and fresh seeds 2,400-4,799 (data/heldout). Writes
tools_live/theory/data/stop_example.json.
"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
F = {"in": ROOT / "tools_live/fkt/FKT25fromFKT18t17DragonBeforeVase_budget_226.json",
     "fresh": ROOT / "data/heldout/FKT25_budget_226_heldout2400.json"}
out = {}
for tag, f in F.items():
    d = json.loads(f.read_text()); base = d["base_at_leg_end"]; rows = d["seed_rows"]
    for L in [(1, 1, 2, 3), (0, 0, 2, 3)]:
        for k in (0, 1):
            for o in (0, 1):
                rem = []; beat = 0
                for _s, ends, death, final, sc in rows:
                    if ends[k] is None or ends[k] - base[k] != o: continue
                    stop = None
                    for j in range(k + 1, len(ends)):
                        if ends[j] is None: break
                        if ends[j] - base[j] > L[j]: stop = ends[j]; break
                    if stop is None:
                        stop = death if death is not None else final
                        beat += int(death is None and sc == 350 and final < 226)
                    rem.append(stop - ends[k])
                key = f"{tag} L={'/'.join(map(str, L))} trip{k + 1} over{o}"
                out[key] = {"n": len(rem), "records": beat, "rho": round(beat / len(rem), 4), "mean_remaining": round(sum(rem) / len(rem), 1)}
                print(key, out[key])
(ROOT / "tools_live/theory/data").mkdir(exist_ok=True)
(ROOT / "tools_live/theory/data/stop_example.json").write_text(json.dumps(out, indent=1) + "\n")
