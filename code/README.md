# The tools

The simulator, restart, calibration and exact-search tools behind *Colossal Cave in the fewest turns*
(https://levitation29.github.io/colossal_project/), by Kevin Normoyle and Trevor Deosaran. The files keep the paths
they have in our project, because the tools find each other by those paths. Python 3.11 or newer, no other packages.

`source/python-adventure/` is Brandon Rhodes's python-adventure (Apache License 2.0, `LICENSE.ASF-2`;
https://github.com/brandon-rhodes/python-adventure, the copy we used, commit 12f7ce9). Everything else is ours (MIT,
`LICENSE`).

Run from this folder (`code/`):

    python3 -I tools_live/theory/th_stop_example.py                       # the stopping example (both papers)
    python3 -I tools_live/theory/th_early_restart.py FKT25fromFKT18t17DragonBeforeVase --record 226
    python3 -I tools_live/theory/th_calibrate_policy.py --live-policy --exclude 73      # whole-attempt calibration
    python3 -I tools_live/theory/th_limit_opt.py tools_live/fkt/FKT25fromFKT18t17DragonBeforeVase_budget_226.json \
        data/heldout/FKT25_budget_226_heldout2400.json --record 226 --boot 100   # limits chosen for turns per record
    python3 -I tools_live/theory/th_graph_search.py search --fix 2 --minutes 10 --no-ledger   # exact search, ~45 s
    python3 -I tools_live/theory/th_early_restart.py FKT25fromFKT18t17DragonBeforeVase --record 226 --limits 0,0,2,3   # other limits
    python3 -I tools_live/theory/th_graph_search.py search --fix 2 --no-ledger --no-dominance   # ablations: also
        --no-walk-bound, --far-first; --root-bound prints the bound at the start (--fix 0: the whole game)

The first run of a simulation tool plays the route on 2,400 seeds and caches the traces in `tools_live/theory/data/`
(about a minute). Seeds 2,400-4,799 are the fresh seeds. The route's command list is
`FKT25fromFKT18t17DragonBeforeVase_replay.txt`; how to play it by hand is on the site's rule card
(https://levitation29.github.io/colossal_project/rule-card.html). The live-play tools (the chat interface) are not
published.


One window of a plan as a PDDL planning task, built from the game's own room data (`shorter_run_plan` S10):

    python3 -I tools_live/theory/s10_pddl_trip.py FKT30noRodDoorOnEggsReturn 147 187 out --objs lamp,emerald,vase,pillow,silver,pyramid --clock
    python3 -I tools_live/theory/s10_pddl_trip.py --check FKT30noRodDoorOnEggsReturn 147 tools_live/theory/data/s10/trip34clock/sas_plan --objs lamp,emerald,vase,pillow,silver,pyramid

Solving the task needs a planner; we used Scorpion (https://github.com/jendrikseipp/scorpion, commit 1fe247a, `--alias
scorpion`). Its plans for FKT30's trip 4 and trips 3+4 are in `tools_live/theory/data/s10/`: with `--clock` (the
closing clock's cost) the optimum for trips 3+4 is 12, the same as FKT30's own commands.