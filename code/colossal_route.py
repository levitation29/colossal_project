#!/usr/bin/env python3
"""Deterministic speed-run planner for the Colossal Cave run.

WHY THIS EXISTS
---------------
Every collection route in this project has so far been planned by hand, and
the one planning error of run 2 — `s` from the Hall of the Mountain King does
not reverse `n` from the Hall of Mists — came from a human assuming a reverse
edge the map never claimed. This tool takes the human out of the loop. It
reads `colossal_map.md` as ground truth, builds the DIRECTED graph from the
rows that are actually written down, and re-derives the whole plan from
scratch. As the map grows, re-running it regenerates an updated plan.

THE PLAN IS A HYPOTHESIS, NOT A SCRIPT. Roughly a third of the recorded
connections carry no turn id and so have never been machine-checked against
`colossal_moves.md`. Every step of the generated plan therefore carries an
EXPECTED-STATE line and an edge-confidence mark, so a mismatch is mechanical
to spot and the operator can stop on the step that broke rather than on the
step after it. Re-planning from the real state is the normal case:

    python3 colossal_route.py                 # plan + write colossal_speedrun.md
    python3 colossal_route.py --json          # machine-readable, writes nothing
    python3 colossal_route.py --no-write      # print the plan, write nothing

    # re-plan mid-run, straight from what `check stats` just reported:
    python3 colossal_route.py --from R33 --have cage,axe --bottle empty \\
        --banked diamonds,gold --done wave,release,plant1 --lamp 180

    python3 colossal_route.py --lamp 330      # lamp budget, in turns
    python3 colossal_route.py --treasures diamonds,gold
    python3 colossal_route.py --stamp '2026-12-05 00:00'   # pin the header time

DETERMINISM. No randomness, no network, standard library only. The search is
a lexicographic-cost Dijkstra over a fully enumerated state space, with
explicit tie-breaking on a canonical key, so the same inputs give the same
plan byte for byte. The only byte of `colossal_speedrun.md` that varies run
to run is the generated-at stamp in the header, which the deliverable and
`colossal_stamp.py` both require; `--stamp` pins it, and `--json` omits it so
stdout is byte-identical across runs.

FAIL LOUD. Every regex that is meant to match something asserts that it did.
A map that yields zero edges is a crash, not an empty plan. Table rows that
look like edges and are not get listed by name in the coverage report instead
of being dropped quietly — this file set has been bitten twice by silent
no-op edits, and a planner that routes over half a graph while printing "ok"
would be the third time.

ENFORCES: Rule 19
"""

import argparse
import collections
import datetime
import hashlib
import heapq
import json
import pathlib
import re
import sys
import textwrap


# Live words (user, 2026-12-07): Facebook refused `get diamonds` twice (run 29);
# the game reads five letters, so the plan prints `diamo`. Internal names stay.
LIVE_WORDS = {"diamonds": "diamo"}


def live_cmd(c):
    return " ".join(LIVE_WORDS.get(w, w) for w in str(c).split())


HERE = pathlib.Path(__file__).resolve().parent
MAP_FILE = HERE / "colossal_map.md"
MOVES_FILE = HERE / "colossal_moves.md"
STATE_FILE = HERE / "colossal_state.md"
INDEX_FILE = HERE / "colossal_speedrun.md"
STANDARD_FILE = HERE / "colossal_speedrun_workflow.md"


# Declared before the cost model, because the cost model reads measured rates
# off disk at import time and FAIL LOUD has to be available that early.

class ParseError(RuntimeError):
    pass


class Infeasible(RuntimeError):
    pass


# ===========================================================================
# COST MODEL — every constant is a decision, so every one is named here.
# ===========================================================================

# THE SHAPE OF THE COST, AND WHY IT CHANGED (2026-12-05)
# -----------------------------------------------------------------------
# Until now the objective was a LEXICOGRAPHIC TRIPLE — (commands, lamp-on
# turns, unverified edges), compared in an order chosen by `--objective` and
# never summed. That had two defects, both recorded in
# `colossal_speedrun_workflow.md` under "What run 3 says about the COST MODEL
# itself", and both are shape defects rather than tuning defects:
#
#   1. A LEXICOGRAPHIC ORDER CANNOT EXPRESS SLACK. One command saved always
#      beat any amount of lamp, so the planner optimised lamp on a run that
#      finished with 203 of 330 turns spare (slack 2.7x — lamp was free) with
#      exactly the same urgency as on the 39-turn save where 14 spendable
#      turns were the only thing that mattered. The same fixed ordering
#      cannot be right in both regimes.
#   2. RISK WAS PRICED AT ONE WHOLE COMMAND PER UNVERIFIED STEP, against a
#      measured error rate of 0 in 53. The planner paid real commands to
#      avoid edges that were all correct.
#
# So the comparison is now a WEIGHTED SUM over integer counts, with the old
# lexicographic triple kept underneath it as the tie-break (which is what
# keeps the output deterministic and keeps `--objective` meaningful). The
# weights are derived from resource SLACK where there is a measurement, and
# where there is not they are labelled and reported rather than invented.
#
# THREE CATEGORIES, AND THE BOUNDARY MATTERS MORE THAN ANY WEIGHT
# (`colossal_speedrun_workflow.md`, "CONSTRAINTS vs COSTS vs EXECUTION
# RULES"). Nothing in this block is a constraint. Darkness, the gates, the
# 7-line carry limit, the lamp reserve and `drop axe` stay where they were —
# in the graph and the transition generator — because a large-but-finite
# penalty is always outweighable by a large enough prize, and that is a
# category error, not a tuning error. NO HARD CONSTRAINT WAS CONVERTED INTO
# A WEIGHT BY THIS REWORK, and the weights below are deliberately small and
# finite: if a weight ever has to be enormous to stop the planner doing
# something, that something belongs in the graph instead.
#
# PROVENANCE IS MANDATORY. Every weight below carries one of three labels,
# and the same label is printed in every generated plan:
#
#   MEASURED  — a number with a sample size, and the n is always stated.
#   ASSUMED   — not measured, but with a stated reason and a direction.
#   ARBITRARY — a knob somebody turned. Said plainly, not dressed up.
#
# A model with ten tunable weights and no data behind them is WORSE than the
# three-term model it replaces, because it hides the guesswork behind
# apparent rigour. So where there is no number, the term is REPORTED AND NOT
# WEIGHTED — see REPORTED_TERMS below, and the standing example: death risk.

# All weights are integers in MILLI-COMMANDS. The unit of account is one
# command, so a weight of 1000 means "one of these is worth one command".
# Integers only: no float ever reaches a cost comparison, so two runs of the
# search cannot order two plans differently through rounding.
COST_SCALE = 1000

# Raw unit counters for the canonical triple. These are NOT the weights —
# they are how many units one event contributes, and they are 1 by
# definition. The weights live in WEIGHT_* below and are applied in okey().
W_COMMANDS = 1
W_LAMP = 1
W_RISK = 1

# The weighted terms, in canonical triple order. STABLE NAMES: a backtest
# tabulates by these strings, so they do not change without changing the
# schema.
TERMS = ("commands", "lamp", "risk")

# ---- commands: the unit of account ---------------------------------------
# PROVENANCE: UNIT BY CONSTRUCTION. Not a measurement and not a guess — it
# is the denominator every other weight is quoted in. Commands are the
# rate-limited resource (§5), which is why they are the natural unit.
WEIGHT_COMMANDS = COST_SCALE

# ---- risk: one step over an edge nobody has machine-checked --------------
# PROVENANCE: MEASURED, n=53. Run 3 leg 1 walked 53 unverified edges out of
# 114 steps and every single one held: 0 errors. The one logged "divergence"
# was a dwarf block, which the log records explicitly as NOT a map error.
#
# 0/53 is not 0%, and pricing it at zero would be as much a claim as pricing
# it at one. By the RULE OF THREE the 95% upper bound on an unobserved event
# in n trials is 3/n, so 3/53 = 5.66%, about 1 error in 18 steps at worst.
# The weight is that bound, in milli-commands, rounded UP so the error is on
# the cautious side: ceil(3 * 1000 / 53) = 57, i.e. an unverified step costs
# about a twentieth of a command.
#
# The cost of being wrong is not one command either — a mismatch costs a
# stop, a `check stats` and a re-plan — but nobody has ever paid that cost,
# so there is no number for it and none is invented. The bound is the
# frequency; the consequence is UNPRICED and said so.
RISK_UNVERIFIED_SAMPLE = (0, 53)      # (errors observed, steps walked)
RULE_OF_THREE_NUMERATOR = 3           # standard 95% bound for 0 events in n
WEIGHT_RISK = -(-(RULE_OF_THREE_NUMERATOR * COST_SCALE)
                // RISK_UNVERIFIED_SAMPLE[1])        # = 57
# What `--objective safe` sets instead: the old weight of one whole command
# per unverified step. PROVENANCE: ARBITRARY, and deliberately so — it is
# the most pessimistic reading anybody has defended, kept as an explicit
# operator override rather than as the default it used to be.
WEIGHT_RISK_PARANOID = COST_SCALE

# ---- lamp: the slack-scaled term -----------------------------------------
# PROVENANCE OF THE SHAPE: MEASURED, n=2 REGIMES. Two states have been
# planned and one of them was played out:
#
#   leg 1   330 turns available, 127 projected / 111 actually burned.
#           slack ~2.6-3.0x. Lamp finished with 203 spare. The postmortem's
#           own words: "Lamp was free. Optimising it at all was wasted
#           effort."
#   the old save  39 turns, 14 spendable above the reserve, and the maze was
#           unreachable BY 3 TURNS. Slack below 1. Lamp was the only term
#           that mattered.
#
# Two regimes is enough to establish the DIRECTION and the two ends. It is
# nowhere near enough for a curve, so there is no curve: a three-band step
# function, with the bands and the band weight for the middle and tight
# cases labelled ARBITRARY below, because that is what they are.
#
# THE THRESHOLDS ARE ARBITRARY. 2.0 and 1.2 are round numbers that put the
# two observed regimes in the outer bands and leave a middle. Nothing
# measures them. They are exact integer fractions so the comparison stays in
# integer arithmetic.
LAMP_SLACK_FREE = (2, 1)        # slack >= 2.0  -> the resource drops out
LAMP_SLACK_TIGHT = (6, 5)       # slack <  1.2  -> the resource dominates
# The three band weights.
#
#   FREE   0. PROVENANCE: MEASURED CONSEQUENCE, n=1 run. With 203 of 330
#          turns spare, every lamp turn the planner traded a command for was
#          wasted work. Zero is not an estimate of the value of light; it is
#          the statement that light with that much slack does not discriminate
#          between plans, which is exactly what the postmortem observed.
#   NORMAL 1 command per lamp turn. PROVENANCE: ARBITRARY. It is the old
#          implicit exchange rate — the lexicographic model behaved as if a
#          lamp turn and a command were interchangeable once commands tied —
#          kept for the middle band because nothing has measured anything
#          better. Parity is a choice, not a finding.
#   TIGHT  4 commands per lamp turn. PROVENANCE: ARBITRARY. Deliberately
#          small and finite. The 25-turn reserve is a CONSTRAINT, not a
#          weight: a plan that would break it is REFUSED, so the tight band
#          never has to be large enough to forbid anything. All it has to do
#          is make the planner prefer a longer route that uses less light,
#          and 4 does that. Any value from 2 to 10 would behave the same way
#          on every plan generated so far; 4 was picked and that is the whole
#          justification.
WEIGHT_LAMP_FREE = 0
WEIGHT_LAMP_NORMAL = COST_SCALE
WEIGHT_LAMP_TIGHT = 4 * COST_SCALE

# ---------------------------------------------------------------------------
# REPORTED AND NOT WEIGHTED — the discipline that matters more than the terms
# ---------------------------------------------------------------------------
# Each of these was asked for as a cost variable. Each is COMPUTED, PRINTED
# and given NO WEIGHT, with the reason stated in one line that is reproduced
# in every generated plan. Reporting a term is not a failure to implement it:
# a weight with nothing behind it is a number that looks like evidence.
#
# This is the honest answer to "take in more variables": six variables are
# taken in, three of them are priced, and the other three are measured and
# handed to the operator because pricing them would require a number nobody
# has.
REPORTED_TERMS = {
    # The standing example. 7 knife volleys, 0 hits (n=7, measured from the
    # log by colossal_dwarf_sim.py). Lethality is UNMEASURED: nobody has been
    # hit, so nothing says whether a knife can kill. Pricing it at zero by
    # omission is a claim; inventing a weight is worse. Reported.
    "death_risk":
        "UNWEIGHTED — knife lethality is unmeasured (0 hits in 7 volleys). "
        "A weight here would be invented, and a zero weight is also a claim. "
        "Reported per plan so two plans equal on cost can be split by hand.",
    # Commands spent where a pursuer could be present. The TURN cost of a
    # block is already priced on the edge (the dwarf block allowance), so
    # what is left unpriced here is the exposure itself — the knives — which
    # is the death risk above. Counted and reported.
    "hostile_exposure":
        "COUNTED, not weighted — the turn cost of a block is already charged "
        "on the edge by the dwarf block allowance (MEASURED 6/8 entries). "
        "What the count adds is the knives, and those are the unmeasured "
        "death risk above. Weighting it twice would double-count the turns.",
    # Carry pressure. Asked for as a cost; it is not one, and this is the
    # clearest case in the table.
    "carry_pressure":
        "NOT A WEIGHT — the 7-line limit is a HARD CONSTRAINT in the "
        "transition generator, so the extra bank trip a full pack forces is "
        "already paid in real commands by the plan that contains it. A "
        "weight on top would charge for the same journey twice. Reported as "
        "pressure (lines held, steps at the limit, bank trips forced) "
        "because it explains WHY a plan has the shape it has.",
    # Position: distance to the nearest banking room and to the nearest
    # magic-word room.
    "position":
        "REPORTED — distance to the nearest banking room and to the nearest "
        "magic-word room both change what a situation costs, but only "
        "CONDITIONALLY: the magic-word distance is the price of shedding "
        "pursuers, and it only matters multiplied by the probability that a "
        "dwarf is following. That probability has NO DENOMINATOR (nobody "
        "counted the dwarves that stayed put), so the multiplier does not "
        "exist and the distance is printed instead of weighted. The "
        "distances are measured under the world flags AS OF EACH STEP — the "
        "gates the plan has opened by then — not under the starting state's, "
        "because measuring them at the start reported 'no route' for every "
        "underground step of a fresh-game plan.",
}

# ---------------------------------------------------------------------------
# THE DWARF COST MODEL — a SHAPE, not a flat tax
# ---------------------------------------------------------------------------
# This block has been wrong twice and the wrongness is instructive, so it is
# written down rather than tidied away.
#
#   v1  "3 turns per ENTRY into a hostile room, being `get axe` plus two
#       throws." Wrong number, and the wrong shape: it charged for commands
#       that were never emitted, and it could not tell two different events
#       apart.
#   v2  "A kill costs 2 commands, so holding the axe makes a hostile room
#       cheap." Wrong: generalised from a single success. `throw axe` MISSES.
#   v3  "Fight where you will linger, flee in transit." Wrong, because
#       dwarves ACCUMULATE: the decision is not about the room you are
#       standing in, it is about the moves you have left.
#
# WHAT IS ACTUALLY OBSERVED (§0e rules 1b and 1c; sample sizes are given
# because they are small and every one of them matters):
#
#   A DWARF BLOCKS A MOVE. "A little dwarf with a big knife blocks your way"
#   and you do not move, so the command has to be sent again. 6 wasted turns
#   over 8 hostile-room entries in leg 1, and every retry worked on the first
#   repeat. A block happens on a MOVE ATTEMPT, so the allowance is charged on
#   every attempt touching a hostile room — in or out. Being blocked leaving
#   a cul-de-sac is the same event (§0e rule 6); v1 charged entries only and
#   so made leaving one free.
#
#   A FOLLOWER IS NOT AN EVENT, IT IS A RECURRING TAX. Some dwarves follow
#   and some do not; a follower persists until it is removed. One tracked us
#   seven rooms, R14 to R21. A second joined at R24 — "2 threatening little
#   dwarves", both throwing in the same turn — and leg 2 met two at once at
#   R45. THE POPULATION ONLY GROWS. So the cost of a pursuer is proportional
#   to the moves REMAINING in the leg, and fleeing does not reduce it; it
#   defers it and lets it compound.
#
#   KNIVES ARE NOT PRICED. Every exchange gives each dwarf a free throw: 15+
#   in leg 1, all missed, nobody died, which was luck. A knife costs no turn,
#   so it is not in the cost triple at all. The model is SILENT about the risk
#   of death and says so, rather than pricing it at zero by omission.
#
# THE THREE WAYS OUT, PRICED:
#
#   WALK ON       0 commands now, and the follower taxes every remaining move.
#   KILL IT       `throw axe` is the only kill in the game and it misses: 1
#                 kill in 3 throws so far. One attempt is 2 commands (the axe
#                 lands on the floor and must be re-taken) plus a free knife,
#                 so an expected kill is ~6 commands and ~3 knives, AND IT
#                 CLEARS ONLY ONE DWARF.
#   MAGIC WORD    `plugh` or `xyzzy`: ONE command, clears EVERY pursuer, 3
#                 times out of 3. It dominates fighting whenever a magic-word
#                 room is within a few moves, which is why the plan reports
#                 the distance to the nearest one at every hostile step.
#
# WHAT IS NOT KNOWN AND IS NOT INVENTED HERE: the probability that a given
# dwarf follows, the block probability per move, whether either depends on the
# room, and how fast a second dwarf arrives. Two legs and three throws cannot
# support any of them. They are named constants below with their sample size
# written beside them, `None` where there is no usable sample at all, and
# `--learn` derives them from closed runs once DWARF_MIN_SAMPLE observations
# exist — the same discipline the block allowance already follows.
#
# WHERE EACH TERM IS CHARGED, AND WHY NOT IN ONE PLACE:
#
#   The block allowance is an EDGE cost, because it is a property of one move
#   attempt. The follower tax is NOT: it depends on how far through the leg
#   you are and on how many dwarves have stacked up, neither of which a
#   per-edge Dijkstra can represent. Folding a path-dependent, stateful cost
#   into an edge weight would not be a model, it would be a number that
#   looked like one. So the follower tax is computed as a POST-PASS over the
#   emitted plan and reported as a REMAINING-EXPOSURE table: per hostile
#   step, the moves still to come, what a follower picked up there would
#   cost over them, and whether a teleport, a fight or walking on is cheaper.
#
#   Nothing in this block is ever emitted as a command, with one exception.
#   Whether a dwarf is actually there is not knowable in advance, so `throw
#   axe` is never planned — budgeting for a fight that may not happen is
#   fine, sending a throw into an empty room is not. `get axe` IS emitted,
#   because the axe lies in a room the snapshot names and picking it up is
#   deterministic.
HOSTILE_ROOMS = ("R19", "R23", "R28")

# ---------------------------------------------------------------------------
# MEASURED RATES COME FROM colossal_dwarf_sim.py, NOT FROM HERE
# ---------------------------------------------------------------------------
# That module already owns every regex that reads `colossal_moves.md`, and it
# is the thing the doctrine's backtest table is generated from. Deriving the
# same rates a second time in this file is how two tools come to disagree
# about what was observed, so this file ASKS IT instead:
#
#   block rate    blocked moves / moves made with a dwarf present   (6/49)
#   axe hit rate  kills / throws                                    (3/5)
#   knives        volleys taken / hits                              (7/0)
#
# Loaded by explicit path rather than `import`, because this planner is
# always run with `python3 -I`, which keeps the script's own directory OFF
# sys.path — a sibling `import` would fail, and worse, a silent fallback
# would then quietly re-derive the numbers.
DWARF_SIM_FILE = HERE / "colossal_dwarf_sim.py"


def measured_rates(path=DWARF_SIM_FILE):
    """What colossal_dwarf_sim.py measures from the move log, or None.

    None means the sibling module is not on disk — then the hand-entered
    observations below stand and every generated plan says so. A module that
    IS on disk and fails to measure is a CRASH, not a fallback: a planner
    that silently swaps a measurement for a guess is the exact failure this
    file set keeps hitting.
    """
    if not path.exists():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("colossal_dwarf_sim", path)
    if spec is None or spec.loader is None:
        raise ParseError(f"{path.name}: cannot be loaded as a module")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        m = mod.measure()
    except Exception as exc:                        # fail loud, never silent
        raise ParseError(f"{path.name}: measurement failed ({exc}). Refusing "
                         f"to fall back to a hand-entered number while a "
                         f"measuring tool is sitting right next to me.")
    for k in ("moves_with", "blocked", "throws", "kills", "volleys", "hits"):
        if k not in m:
            raise ParseError(f"{path.name}: measure() returned no {k!r}")
    if m["moves_with"] <= 0 or m["throws"] <= 0:
        raise ParseError(f"{path.name}: measure() reports "
                         f"{m['moves_with']} dwarf-present moves and "
                         f"{m['throws']} throws; zero is a parse failure")
    return m


MEASURED = measured_rates()

# ---- the block allowance (the one term with a real, if crude, sample) ----
# Retries per block, observed in leg 1: every single retry worked first time.
# Six blocks is not a sample that has shown the tail, so this is used only
# alongside a measured block rate, never as a standalone optimism.
DWARF_BLOCK_RETRIES_OBSERVED = 1
# The NO-DATA prior for retries per block. Deliberately the old flat
# allowance, so `--no-learn` and a fresh-game plan cost what they did before
# this model existed: with the no-data block rate of 1/1, a hostile move
# attempt still costs 3 turns.
DWARF_PENALTY_TURNS = 3
# How often a move attempt in a hostile room is blocked, as an exact integer
# FRACTION so the arithmetic stays deterministic and no float ever reaches a
# cost comparison.
#
# THE HONEST LIMIT OF THIS NUMBER. The log records that a move was blocked.
# It does not record "a dwarf was there and let me past", so presence and
# blocking cannot be separated: this is NOT a probability of a dwarf, it is
# the crude ratio of observed block events to observed hostile-room entries
# with the two folded together. It is measured on ENTRIES and then applied to
# every hostile move attempt, which is an extension of the data rather than a
# reading of it. With no closed-run data the prior is 1/1 — assume a block
# every time, the right direction to be wrong in.
DWARF_NO_DATA_RATE = (1, 1)

# ---- the PER-MOVE block rate, for the follower tax ----------------------
# MEASURED by colossal_dwarf_sim.py, n=49: 6 blocks in 49 moves made with a
# dwarf actually present — 12.2%.
#
# THIS IS A DIFFERENT NUMBER FROM THE BLOCK ALLOWANCE ABOVE, AND THE
# DIFFERENCE IS THE POINT. The allowance (6/8 = 0.75 turns, n=8) is per
# hostile-room MOVE ATTEMPT and is charged on the edge, where the question is
# "what does one attempt into R19/R23/R28 cost?". The follower tax asks a
# different question — "what does a dwarf that is ALREADY following cost per
# remaining move?" — and the answer to that is the per-move rate with the
# dwarf known to be present, which is 12.2% and not 75%.
#
# Using 6/8 for both was overpricing the follower tax about sixfold, and it
# showed: every row of the exposure table said "magic word" because walking
# on was being charged three quarters of a turn per step. At the measured
# rate the table agrees with colossal_dwarf_sim.py's own backtest, which
# found fleeing cheaper than fighting out to ~30 remaining moves.
DWARF_FOLLOW_TAX_RATE = ((MEASURED["blocked"], MEASURED["moves_with"])
                         if MEASURED else (6, 49))
DWARF_FOLLOW_TAX_PROVENANCE = (
    f"MEASURED from colossal_moves.md by colossal_dwarf_sim.py: "
    f"{DWARF_FOLLOW_TAX_RATE[0]} blocks in {DWARF_FOLLOW_TAX_RATE[1]} moves "
    f"made with a dwarf present"
    + ("" if MEASURED else " (hand-entered: colossal_dwarf_sim.py is not on "
                           "disk, so nothing re-measured it)"))

# ---- the axe ------------------------------------------------------------
# One throw attempt: `throw axe`, then `get axe` off the floor. Observed
# exactly; the only number in this block that is not an estimate.
AXE_THROW_COMMANDS = 2
# The hit rate, as the raw observed fraction and NOTHING MORE.
#
# MEASURED by colossal_dwarf_sim.py, n=5: 3 kills in 5 throws, 60%. This file
# used to hardcode "1 kill in 3 throws", which was the count at the time
# somebody wrote it down and has been wrong since the fourth throw — exactly
# the drift that reading the log instead of the memory of the log prevents.
# FIVE SAMPLES STILL CANNOT SUPPORT A PROBABILITY and this code does not
# claim one; it uses the ratio to turn one kill into an expected command
# count, and every generated file prints the n beside it.
AXE_KILLS_OBSERVED = MEASURED["kills"] if MEASURED else 3
AXE_THROWS_OBSERVED = MEASURED["throws"] if MEASURED else 5
# Knife volleys taken and hits landed. MEASURED, n=7 volleys, 0 hits. The
# standing example of a term that is REPORTED AND NOT WEIGHTED: zero hits in
# seven volleys says nothing about whether a knife can kill, so lethality is
# unmeasured, and both pricing it at zero and inventing a weight would be
# claims the record does not support.
KNIFE_VOLLEYS_OBSERVED = MEASURED["volleys"] if MEASURED else 7
KNIFE_HITS_OBSERVED = MEASURED["hits"] if MEASURED else 0
# Knives taken per expected kill — recorded, deliberately NOT priced. There
# is no death-risk term in the cost triple, and inventing an exchange rate
# between a knife and a turn is the false precision this file exists to
# avoid.
AXE_KNIVES_PER_KILL = AXE_THROWS_OBSERVED

# ---- the magic words (observed: 3 of 3) ----------------------------------
# `plugh` and `xyzzy`. One command, and it broke pursuit every time it was
# tried, two dwarves at once included. The ROOMS they work from are derived
# from the graph, never listed here: a hardcoded teleport site is the same
# class of invention as a hardcoded reverse edge.
MAGIC_WORDS = ("xyzzy", "plugh")
MAGIC_WORD_COMMANDS = 1

# ---- the KNIFE rules, read from the source (2026-12-06, after runs 19/20) --
# Both deaths came from axe fights the old turn-only model recommended. The
# source (game.py move_dwarves / t_throw) says:
#   * dwarves move ONLY on a motion turn (a move, a magic word, a blocked
#     move, `look`, `throw axe` which ends in do_motion(null)). get, drop,
#     water, fee/fie/foe/foo, feed, unlock never move a dwarf: no knife.
#   * a dwarf throws only if it stood in your room on the previous motion
#     turn (`dwarf.room is dwarf.old_room`). A follower that trails you into
#     a NEW room never throws. Knives come from (a) staying put on a motion
#     turn — a block, `throw axe`, `look` — or (b) walking into a room a dwarf
#     already occupied.
#   * each knife hits with p = .095 * (dwarf_stage - 2) = .095 at stage 3,
#     and stage only rises past 3 if you feed a dwarf.
#   * a follower blocks a move only when the destination is its old_room,
#     i.e. an exact BACKTRACK into the room you just came from.
#   * a room with loc < 15 (the building, the surface) drops every follower
#     (has_seen_adventurer = False); rooms flagged section 9 bit 3 run no
#     dwarf code at all.
#   * the axe kills with p = 1/3 per throw; a miss leaves the dwarf in your
#     room, so it throws. Clearing one dwarf therefore dies with
#     p = 1 - (1/3) / (1 - (2/3)(1 - .095)) ~ 16%, versus a magic word or a
#     forward move at 0%.
KNIFE_HIT_P = 0.095
AXE_KILL_P = 1 / 3
SHED_LOC_BELOW = 15


def fight_death_p(pursuers=1, hit=KNIFE_HIT_P, kill=AXE_KILL_P):
    """P(death) clearing `pursuers` dwarves with the axe, every one attacking
    on every miss (the throw is a null motion, so they all stay put)."""
    surv = 1.0
    for k in range(pursuers, 0, -1):
        miss_surv = (1 - hit) ** k
        surv *= kill / (1 - (1 - kill) * miss_surv)
    return 1 - surv
MAGIC_CLEARS_OBSERVED = (3, 3)

# ---- accumulation: known to happen, rate unknown -------------------------
# The most pursuers seen at once. Two, twice (leg 1 R24, leg 2 R45). Used to
# show what the tax looks like when they stack; NOT used as an expected
# count, because nothing observed says how often a second arrives.
DWARF_PURSUERS_SEEN_MAX = 2
# The probability that a dwarf FOLLOWS rather than staying put. Genuinely
# unknown: one follower was tracked over seven rooms and nobody counted the
# dwarves that did not follow, so there is no denominator. None means "the
# model will not pretend"; --learn fills it in from closed runs that record
# both numbers, once there are DWARF_MIN_SAMPLE of them.
DWARF_FOLLOW_RATE = None


class DwarfModel:
    """What dwarves cost, in expected turns. Deterministic, integer.

    THREE DIFFERENT PRICES FOR THREE DIFFERENT THINGS, which is the point of
    the rewrite — v1 had one number for all of it:

      attempt_turns()        ONE move attempt touching a hostile room:
                             ceil(rate * retries). Charged on the EDGE,
                             because it is a property of a single move.

      follower_tax(moves)    what one pursuer costs over `moves` further
                             moves: ceil(rate * retries * moves). NOT an
                             edge cost — it is path-dependent, so it is
                             computed over the finished plan.

      kill_turns()           one expected kill with the axe in hand:
                             ceil(throws_per_kill * AXE_THROW_COMMANDS).
                             Clears ONE dwarf.

      MAGIC_WORD_COMMANDS    one command, clears ALL of them, 3 of 3.

    Every division is a ceiling over integers: costs stay integral for the
    lexicographic Dijkstra, and the error is always upward, so a plan never
    projects fewer turns than the model believes it will spend.

    `forced` reproduces the pre-rewrite behaviour exactly — a flat tax of N
    turns per hostile move attempt — and is what `--dwarf N` sets.
    """

    def __init__(self, rate=DWARF_NO_DATA_RATE,
                 retries=DWARF_PENALTY_TURNS, forced=None, derived=False,
                 provenance="the no-data prior", sample=None,
                 follow_rate=DWARF_FOLLOW_RATE, follow_sample=None,
                 throws=AXE_THROWS_OBSERVED, kills=AXE_KILLS_OBSERVED,
                 throws_derived=False,
                 follow_tax_rate=DWARF_FOLLOW_TAX_RATE):
        num, den = rate
        if den <= 0 or num < 0:
            raise ValueError(f"nonsensical dwarf block rate {rate!r}")
        if kills <= 0 or throws < kills:
            raise ValueError(f"nonsensical axe record {kills}/{throws}")
        self.rate = (num, den)
        self.retries = retries
        self.forced = forced
        self.derived = derived
        self.provenance = provenance
        self.sample = sample                # (block turns, entries) or None
        self.follow_rate = follow_rate      # (num, den) or None = unknown
        self.follow_sample = follow_sample
        self.throws = throws
        self.kills = kills
        self.throws_derived = throws_derived
        ftn, ftd = follow_tax_rate
        if ftd <= 0 or ftn < 0:
            raise ValueError(f"nonsensical follower tax rate "
                             f"{follow_tax_rate!r}")
        self.follow_tax_rate = (ftn, ftd)

    # -- the per-move price, charged on the edge ---------------------------
    def attempt_turns(self):
        """Expected wasted turns for ONE hostile move attempt."""
        if self.forced is not None:
            return self.forced
        num, den = self.rate
        return -(-(num * self.retries) // den)          # ceiling, integer

    def block_turns(self, frm, to):
        """The allowance for traversing `frm` -> `to`, charged at most once.

        Origin OR destination: a dwarf blocks the move you are making,
        whether you are walking into its room or out of it.
        """
        if frm in HOSTILE_ROOMS or to in HOSTILE_ROOMS:
            return self.attempt_turns()
        return 0

    # -- the accumulating price, computed over the whole plan -------------
    def follower_tax(self, moves, pursuers=1):
        """Expected wasted turns if `pursuers` follow for `moves` more moves.

        This is the term that makes the decision a question of REMAINING
        EXPOSURE rather than of the current room: it grows with the journey
        left to run, and it multiplies by the number of dwarves on you.

        IT USES THE PER-MOVE BLOCK RATE, NOT THE PER-ENTRY ALLOWANCE. A
        follower is known to be present, so the right rate is "how often is a
        move blocked when a dwarf is there" — MEASURED 6/49 — and not the
        per-hostile-attempt allowance 6/8, which folds the chance a dwarf is
        there at all into the chance of a block. Charging 6/8 per remaining
        move overpriced the tax about sixfold and made every row of the
        exposure table read "magic word".
        """
        if moves <= 0 or pursuers <= 0:
            return 0
        if self.forced is not None:
            return self.forced * moves * pursuers
        num, den = self.follow_tax_rate
        return -(-(num * self.retries * moves * pursuers) // den)

    # -- the two ways to clear it -----------------------------------------
    def throws_per_kill(self):
        """(numerator, denominator) throws per kill, as an exact fraction."""
        return (self.throws, self.kills)

    def kill_turns(self, pursuers=1):
        """Expected turns to kill `pursuers` dwarves with the axe in hand."""
        num, den = self.throws_per_kill()
        return -(-(num * AXE_THROW_COMMANDS * pursuers) // den)

    def knives_taken(self, pursuers=1):
        """Knives thrown at you per expected kill. Recorded, never priced."""
        num, den = self.throws_per_kill()
        return -(-(num * pursuers) // den)

    @staticmethod
    def teleport_turns(distance):
        """Commands to reach a magic-word room `distance` moves away and use it.

        One command clears EVERY pursuer, so this does not scale with the
        number of dwarves — which is exactly why it beats a fight as soon as
        a second one arrives.
        """
        return distance + MAGIC_WORD_COMMANDS

    def advise(self, moves_left, teleport_distance=None, pursuers=1,
               axe_held=False):
        """What §0e rule 1c says to do here, with the arithmetic that says it.

        Returns (verdict, detail). Deterministic: a comparison of integers,
        with ties resolved toward the cheaper-to-be-wrong option in the
        order teleport, fight, walk on.
        """
        walk = self.follower_tax(moves_left, pursuers)
        fight = self.kill_turns(pursuers) if axe_held else None
        tele = (self.teleport_turns(teleport_distance)
                if teleport_distance is not None else None)
        options = [("walk on", walk)]
        if tele is not None:
            options.append(("magic word", tele))
        if fight is not None:
            options.append(("fight", fight))
        # "fight" means ONE throw per planned move, then on (colossal_workflow
        # colossal_strategy.md §2). Standing and throwing until the dwarf dies is ~16% death
        # (fight_death_p) and is never what this verdict means.
        order = {"magic word": 0, "fight": 1, "walk on": 2}
        verdict, cost = min(options, key=lambda o: (o[1], order[o[0]]))
        bits = [f"walk on {walk}"]
        if tele is not None:
            bits.append(f"magic word {tele}")
        bits.append(f"fight {fight} turns, {fight_death_p(pursuers):.0%} "
                    f"death if fought to the end" if fight is not None
                    else "fight n/a (no axe)")
        return verdict, f"{', '.join(bits)} -> {verdict} ({cost})"

    # -- provenance -------------------------------------------------------
    def describe(self):
        if self.forced is not None:
            return (f"a flat {self.forced} turns per hostile move attempt, "
                    f"forced on the command line; neither the axe nor a "
                    f"magic word changes anything")
        num, den = self.rate
        tnum, tden = self.throws_per_kill()
        return (
            f"block allowance: ceil({num}/{den} x {self.retries} retries) = "
            f"{self.attempt_turns()} turn(s) per move attempt touching "
            f"{', '.join(HOSTILE_ROOMS)} — rate from {self.provenance}. "
            f"Follower tax: ceil({self.follow_tax_rate[0]}/"
            f"{self.follow_tax_rate[1]} x {self.retries}) per REMAINING "
            f"move, per dwarf, for the rest of the leg — "
            f"{DWARF_FOLLOW_TAX_PROVENANCE}, a DIFFERENT and much lower rate "
            f"than the per-attempt allowance, because a follower is already "
            f"known to be there. Clearing one dwarf "
            f"with the axe: ceil({tnum}/{tden} throws x {AXE_THROW_COMMANDS} "
            f"commands) = {self.kill_turns()} turns plus "
            f"~{self.knives_taken()} knives taken (NOT priced — there is no "
            f"death-risk term). Clearing ALL of them with a magic word: "
            f"{MAGIC_WORD_COMMANDS} command plus the walk to a magic-word "
            f"room. SAMPLES: blocks "
            + (f"{self.sample[0]}/{self.sample[1]}" if self.sample
               else "none, prior in use")
            + f"; axe {self.kills} kills in {self.throws} throws"
            + ("" if self.throws_derived
               else (" (MEASURED from the move log by colossal_dwarf_sim.py)"
                     if MEASURED else " (hand-entered observation)"))
            + f"; knives {KNIFE_VOLLEYS_OBSERVED} volleys taken, "
              f"{KNIFE_HITS_OBSERVED} hits — lethality UNMEASURED and "
              f"therefore UNWEIGHTED"
            + f"; magic word {MAGIC_CLEARS_OBSERVED[0]} of "
              f"{MAGIC_CLEARS_OBSERVED[1]}; follow rate "
            + (f"{self.follow_rate[0]}/{self.follow_rate[1]}"
               if self.follow_rate else "UNKNOWN — no denominator was ever "
                                        "recorded, so the model will not "
                                        "guess one")
            + f"; most pursuers seen at once {DWARF_PURSUERS_SEEN_MAX}.")


# Lamp. Burns 1 per turn while ON, 0 while OFF, and must be ON anywhere that
# is not the surface. A command is charged a lamp turn when EITHER the room
# it is issued from or the room it arrives in is underground: the lamp has to
# be lit BEFORE the transition, teleports included (map hazard table, T0028).
SURFACE_ROOMS = frozenset(["R01", "R02", "R03", "R04", "R05", "R86", "R87"])  # R86 Hill in Road (T0874), R87 forest (T0875)
DEFAULT_LAMP_BUDGET = 330       # classic full lamp; `check stats` read 315 (V3)
LAMP_RESERVE = 25               # §12, set by the user 2026-12-04
# Full-game chains keep the lamp ON from the first `on` to the end (user,
# 2026-12-06): a speedrun aims at far fewer turns than the lamp's 330, and a
# run that does reach the limit is not an optimal run, so `off`/`on` pairs only
# ever cost turns. With KEEP_LAMP_ON the post-pass emits no `off`, later legs
# start lit (--lamp-lit), and the lamp reserve is a CAP the simulator reports,
# not a constraint the plan is shaped around (LAMP_RESERVE -> 0).
KEEP_LAMP_ON = False
# `off` and `on` cost one command each and each burns a turn, so switching the
# lamp off during a surface stop only pays when the stop is this long.
LAMP_OFF_WORTH_IT = 3

CARRY_LIMIT = 7                 # 7 inventory LINES, contents included (F2)

HOME = "R02"                    # start, end, and the only banking room
# Where a BRAND NEW game begins: outside the building, not in it.
START_ROOM = "R01"
# The Well House bottle starts full of water -- but on a fresh game it starts
# ON THE FLOOR, so a fresh state carries no bottle at all and this value only
# applies once `get bottle` has been done.
DEFAULT_BOTTLE = "water"

# The grate at R05 was unlocked at T0017 and is recorded OPEN in the map. If
# it is ever observed closed, flip this: the plan then takes the keys and
# inserts `unlock grate`, at the cost of a carry line and two commands.
# RETIRED 2026-12-05. The grate used to be gated on this module constant,
# which meant a fresh game's locked grate was invisible to both the planner
# and its simulator. The grate is now an ordinary gate driven by the state's
# `grate` flag, read from the snapshot. Kept only so nothing imports a name
# that vanished; nothing should read it.
GRATE_LOCKED = False  # DEAD - do not use

# R41 Steep Incline is a ONE-WAY drop ("you could climb down here, but you
# would not be able to climb up"). It USED to be excluded from routing ("a
# commitment the map cannot cost"). Since run 5 the map records the drop
# (R41 `d` -> R49 Large Low Room) and R41 `n` -> R40, so it is an ordinary
# directed edge, and routing through it is costed like any other. User
# 2026-12-07: colossal_paths.py found R40 -> R27 (trident -> shell room) in 5
# via R40 `w`, R41 `d`, R49 `bedquilt`, R28 `e`, R26 `n` instead of 8; the
# exclusion was the only reason the planner missed it. R41 stays out of
# exploration PROBES (it holds nothing; a probe there is a wasted drop).
EXCLUDED_ROOMS = frozenset()
NO_PROBE_ROOMS = frozenset(["R41"])

# Zero-progress edges: they cost a turn and move nowhere. Listed so that a
# future map edit which writes them into the connection table cannot smuggle
# them into a route. (to == from is also dropped automatically; this makes the
# intent explicit and is asserted against the graph at build time.)
ZERO_PROGRESS = (
    ("R28", "n"), ("R28", "s"), ("R28", "u"), ("R28", "d"),   # Bedquilt holes
    ("R29", "nw"),                                            # Swiss Cheese
)

# Magic words, one turn each like any move. `xyzzy` is in the connection
# table in both directions. `plugh` is in the table only as R21 -> R02, with
# the reverse recorded in R21's room entry in prose ("`plugh` teleports
# R21 <-> R02 Well House, both ways"). It is declared here rather than mined
# out of prose by regex, so the one hand-entered edge in the graph is visible.
# It is marked unverified like any row without a turn id.
MAGIC_EDGES = (
    ("R02", "plugh", "R21"),
)

# Exits the SOURCE says are random draws (colossal_source.py exits R28). A map
# row naming one observed landing must not become a deterministic edge.
DRAW_EXITS = frozenset([("R28", "n"), ("R28", "s"), ("R28", "u"), ("R28", "d")])

# DRAWS THE PLANNER MAY ROUTE OVER (cycle 7). Each is a source draw whose
# useful landing has been OBSERVED with a turn id, priced at its expected
# number of tries: ceil(100 / percent). The step is emitted once, marked
# DRAW, and the operator repeats it (each gated with `--draw`) until the
# landing room's text appears. A failed try leaves you where you were.
#   (room, cmd): (landing, percent, observed turn)
DRAW_EDGES = {
    ("R28", "u"): ("R70", 10, "T0866"),   # Bedquilt up: 80 stay / 10 R70 / 10 R25
    ("R28", "d"): ("R90", 20, "T0904"),   # Bedquilt down: 80 stay / 20 Anteroom
    ("R87", "n"): ("R95", 50, "T1077"),   # forest north: 50 stay / 50 loc 6
    ("R91", "e"): ("R90", 5, "T0909"),    # Witt's End: 95 stay / 5 Anteroom
}


def draw_tries(frm, cmd):
    d = DRAW_EDGES.get((frm, cmd))
    return -(-100 // d[1]) if d else 1

# ---------------------------------------------------------------------------
# TREASURES — three categories, and they must never be confused
# ---------------------------------------------------------------------------
# LOCATED   observed in a room, so routable. That is the table below.
# BANKED    already dropped in R02. Read from colossal_state.md at run time
#           and never hard-coded: a planner that emits `get gold` while the
#           gold sits in the Well House is worse than no planner, and its own
#           self-simulation cannot catch it, because the simulation validates
#           against the planner's idea of the starting state.
# UNFOUND   known to exist from the SCORE GAP and nothing else. At 169/350,
#           roughly 181 points are unclaimed and carried by treasures nobody
#           has seen. None is in this table and none is routable: inventing a
#           location for an unobserved treasure is the same error as
#           inventing a reverse edge. Finding them is what --explore is for.
KNOWN_UNLOCATED = ()      # nothing observed-but-unlocated; only the score gap

# Noun -> room, for treasures actually seen in a room. The nouns are the ones
# the parser accepts (§11 vocabulary ledger) — `gold`, never `nugget`.
TREASURE_ROOMS = {
    "diamonds": "R14",
    "gold": "R18",
    "silver": "R20",
    "jewelry": "R22",
    "coins": "R23",
    "eggs": "R36",
    "trident": "R40",
    "pearl": "R43",
    # Added after runs 10-14 banked them (each with its turn ids in the map):
    "vase": "R50",       # needs the pillow; banked ONTO the pillow (T0917)
    "rug": "R73",        # after `kill dragon` at R72, which moves you to R73 (T0826)
    "spices": "R59",     # across the troll bridge (T0985)
    "chain": "R62",      # freed by the bear sequence (T0992-T0994)
    "chest": "R94",      # only after the pirate has struck (T1061); --done pirate
    "emerald": "R67",    # Plover Room (lit). Out ONLY by the tight passage (T0750; source action 301)
    "pyramid": "R68",    # Dark-Room, needs the lamp; out by `plover` (T0753, T0755)
}
TREASURE_ORDER = ("diamonds", "gold", "silver", "jewelry",
                  "coins", "eggs", "trident", "pearl",
                  "vase", "rug", "spices", "chain", "chest",
                  "emerald", "pyramid")
# Treasures the planner can route to only when the snapshot (or --done) says
# a world event outside the player's control has happened.
CONDITIONAL_TREASURES = {"chest": "pirate"}

SCORE_TOTAL = 350               # the game's own denominator

# Per-treasure score, DERIVED FROM OBSERVED DELTAS IN THE MOVE LOG, with the
# provenance of each value beside it. Values the log cannot separate are not
# guessed: two treasures banked in one reply share a delta and are recorded
# as a pair, and anything without a clean delta is None and reported as not
# derivable. A projected score therefore comes with an explicit "plus an
# unknown amount for X and Y" rather than a false total.
TREASURE_POINTS = {
    "gold": (12, "source compute_score (2 found + 10 banked)"),
    "coins": (12, "source compute_score (2 found + 10 banked)"),
    "eggs": (16, "source compute_score (2 found + 14 banked)"),
    "trident": (16, "source compute_score (2 found + 14 banked)"),
    "pearl": (16, "source compute_score (2 found + 14 banked)"),
    "jewelry": (12, "source compute_score (2 found + 10 banked)"),
    "silver": (12, "source compute_score (2 found + 10 banked)"),
    "diamonds": (12, "source compute_score (2 found + 10 banked)"),
    # From the game's own scoring (colossal_source.py score): +2 found, the
    # rest banked. Source-derived, not log-derived, and labelled as such.
    "vase": (16, "source compute_score (2 found + 14 banked)"),
    "rug": (16, "source compute_score (2 found + 14 banked)"),
    "spices": (16, "source compute_score (2 found + 14 banked)"),
    "chain": (16, "source compute_score (2 found + 14 banked)"),
    "chest": (14, "source compute_score (2 found + 12 banked)"),
    "emerald": (16, "source compute_score (2 found + 14 banked)"),
    "pyramid": (16, "source compute_score (2 found + 14 banked)"),
}
TREASURE_PAIRS = {}   # every treasure now has its own source value (cycle 7)

# Wall clock. The send cadence is a NAMED CONSTANT here, not a number living
# only in prose in §14: the planner sets it, every generated file reports it,
# and changing it here changes both. Currently 2 seconds between commands.
# The bot answers in ~0.7s worst case, which fits inside the gap, so the wall
# clock of a plan is commands x this.
PER_TURN_DELAY_SECONDS = 7.0  # see colossal_workflow.md §14 - instantaneous burst rate, not 1-min average

# Exploration. A probe is a direction a known room records no exit for. Its
# outcome cannot be known in advance, which is exactly why it is worth
# sending and exactly why the planner must not pretend to optimise against
# its payoff.
PROBE_DIRS = ("n", "s", "e", "w", "ne", "nw", "se", "sw", "u", "d")
# A direction the map explicitly calls unexplored is worth more than a blind
# compass probe: a human has recorded seeing a passage there.
DECLARED_PROBE_BONUS = 2
# `on` costs a command AND burns a lamp turn (the lamp is lit when the turn
# is counted); `off` costs a command and burns nothing. An --explore sortie
# that needs light therefore spends one turn of it on the switch, and the
# affordability test must say so. Leaving it out made a sortie look like it
# ended on exactly the 25-turn reserve when it actually ended one below:
# the simulator and the planner disagreed by one, which is the kind of drift
# that eventually emits an unsafe plan.
LAMP_ON_COST = 1
EXPLORE_BUDGET_COMMANDS = 30    # default ceiling on one sortie; see --budget

def _load_source():
    """colossal_source.py loaded BY PATH: under `python3 -I` the script's own
    directory is not on sys.path, so a plain import fails (it silently hid
    R66 from WATER_ROOMS on 2026-12-06)."""
    import importlib.util as _ilu
    _sp = _ilu.spec_from_file_location(
        "colossal_source",
        pathlib.Path(__file__).resolve().parent / "colossal_source.py")
    mod = _ilu.module_from_spec(_sp)
    _sp.loader.exec_module(mod)
    return mod


def _source_water_rooms():
    """Water rooms DERIVED FROM THE SOURCE (advent.dat section 9 bit 2, minus
    the oil rooms), mapped to our ids. Hardcoded as ("R02", "R40") until
    2026-12-06, which hid R66 (stream pit, 2 moves off leg 2 at R24 and
    `bedquilt` back): the engine shows the R66 refill saves ~4 turns at equal
    risk (800 seeds). Falls back to the old pair if the source is missing."""
    try:
        cs = _load_source()
        D = cs.load()
        m = cs.loc_to_r(D)
        rooms = tuple(sorted(m[l] for l in D["water"] if l in m))
        return rooms or ("R02", "R40")
    except Exception as exc:             # never let this break a plan
        sys.stderr.write(f"WATER_ROOMS fallback: {exc!r}\n")
        return ("R02", "R40")


WATER_ROOMS = _source_water_rooms()
OIL_ROOM = "R38"                # East Pit; `fill bottle` here yields oil

# Items the planner models by name. Anything else passed to --have is still
# counted as an inventory line (it has to be), but the planner will not try
# to use it or put it down.
#
# THE AXE IS NOW ONE OF THEM. It used to fall into `extra` — an anonymous
# inventory line the planner knew nothing about — which meant the one dwarf
# counter the game offers was invisible to the cost model. It is modelled
# exactly like the rod: a location that is "carried", a room id, or "gone".
MODELLED_ITEMS = ("cage", "bird", "rod", "axe")  # plus keys, which is a flag

# The axe's whereabouts are read from `colossal_state.md` and from nowhere
# else. There is deliberately no DEFAULT_AXE_ROOM: a hardcoded location is
# exactly the class of invention this planner exists to refuse, and the axe
# moves every time it is thrown. The snapshot says either
#
#   * `axe` appears in the bold Inventory line                -> carried, or
#   * a line of prose names a room, e.g. "A LITTLE AXE IS ON
#     THE FLOOR AT R14"                                       -> that room,
#
# and if it says neither, the planner has no axe to route to and says so.
AXE_FLOOR_RE = re.compile(
    r"\baxe\b[^.\n]*?\b(?:on the floor|lying|left|is)\b[^.\n]*?\b(R\d+)\b"
    r"|\b(R\d+)\b[^.\n]*?\baxe\b[^.\n]*?\bon the floor\b",
    re.I)
# The axe is NEVER voluntarily put down (§0e rule 1). There is no `drop axe`
# transition in the search and that is on purpose: see the note on the
# fetch-the-axe transition in moves().
AXE_IS_NEVER_DROPPED = True


# ===========================================================================
# PARSE — colossal_map.md is ground truth. Nothing is invented.
# ===========================================================================

def _require(matches, what):
    """A pattern that matches nothing is either a parser bug or a change in
    the map's shape. Either way it stops the run; it never routes on a
    smaller graph."""
    if not matches:
        raise ParseError(
            f"PARSE FAILED: the pattern for {what} matched NOTHING in "
            f"{MAP_FILE.name}. The map's format has changed, or the file is "
            f"wrong. Refusing to plan on a partial graph.")
    return matches


# Connection rows. BOTH shapes occur and both are parsed:
#   | R12 Hall of Mists | `s` | R18 Nugget Room | T0164 | note |   (5 columns)
#   | R19 Hall of Mt King | `w` | R23 West Side Chamber | note |   (4 columns)
# Everything after the destination cell is captured as one trailing blob, so
# ---------------------------------------------------------------------------
# MAP PATTERNS — NOT DEFINED HERE. They live in colossal_mapparse.py, which
# colossal_check.py and colossal_plan_review.py also use.
#
# They used to be defined in all three files independently, and the copies
# drifted. That caused three real bugs: `M[A-H]` was hardcoded everywhere, so
# the ninth maze room MI was invisible to every tool at once; the validator
# read only the forward column and saw 86 edges where this file saw 101; and
# bold destinations made it conclude the maze had no exit at all.
#
# The shared module carries THIS file's patterns, because they were the
# strict ones — origin cell with no backtick, command restricted to lowercase
# words, reverse edges gated on "yes". Standardising on the looser version
# would have pulled the hazard table into the graph.
#
# Loaded by explicit path: this planner runs under `-I`, so a plain sibling
# import does not resolve. Missing module is a CRASH, not a fallback — a
# planner that silently swaps a shared definition for a private copy is how
# the drift started.
MAPPARSE_FILE = HERE / "colossal_mapparse.py"


def _load_mapparse(path=MAPPARSE_FILE):
    if not path.exists():
        raise ParseError(
            f"{path.name} is missing. It owns the map patterns for every tool "
            f"here; running without it would mean parsing the map a second, "
            f"private way, which is exactly the drift it was created to end.")
    import importlib.util
    spec = importlib.util.spec_from_file_location("colossal_mapparse", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_MP = _load_mapparse()
ROW_RE = _MP.ROW_RE
TURN_COL_RE = _MP.TURN_COL_RE
REV_RE = _MP.REV_RE
HEAD_RE = _MP.HEAD_RE
ROOM_ID_RE = _MP.ROOM_RE

PROSE_RE = re.compile(r"`([a-z]+)`\s*→\s*(R\d+)(?:[^;]*?\((T\d{4})\))?")
TABLE_ROOM_RE = re.compile(r"^\|\s*\*\*(R\d+) ([^*|]+?)\*\*", re.M)
LOG_TURN_RE = re.compile(r"^### (T\d{4})", re.M)

Edge = collections.namedtuple("Edge", "frm cmd to source turn")


def log_turns():
    """Turn ids that exist as entries in colossal_moves.md.

    An edge is treated as VERIFIED only if its map row cites a turn id that
    is actually in the move log — the same standard `colossal_check.py edges`
    applies. A row citing no turn cannot be checked by anything, and this
    tool says so on every step that uses it instead of pretending otherwise.
    """
    try:
        text = MOVES_FILE.read_text(encoding="utf-8")
    except OSError:
        return None                        # no log: everything is unverified
    return frozenset(_require(LOG_TURN_RE.findall(text), "move-log entries"))


def source_edges(known, have):
    """Exits from the SOURCE travel table that the map has not walked.

    Only a (room, word) whose FIRST travel row is unconditional (M = 0) and
    leads to a real, mapped room is taken: the game uses the first row that
    matches, so an unconditional row placed after a conditional one (the
    snake, a prop, a probability) does not always apply. The word is the
    shortest the parser accepts for that motion verb. Edges carry no turn id,
    so the planner prices them as unverified (WEIGHT_RISK), and every chain
    is played in the engine (--validate-chain) before anyone walks it.
    (User request 2026-12-06, after R24 `bedquilt` was found this way.)
    """
    cs = _load_source()
    D = cs.load()
    loc2r = cs.loc_to_r(D)
    words = {}
    for n, ws in D["vocab"].items():
        if n < 1000:
            words[n] = min((D["longw"].get(w, w) for w in ws), key=len)
    first = {}
    for x, y, verbs in D["edges"]:
        for v in verbs:
            first.setdefault((x, v), y)
    out = []
    for (x, v), y in sorted(first.items()):
        if y >= 1000 or y > 140 or x > 140 or v not in words:
            continue
        frm, to = loc2r.get(x), loc2r.get(y)
        if not frm or not to or frm == to or frm not in known or to not in known:
            continue
        cmd = words[v]
        if (frm, cmd) in have:
            continue
        have = have | {(frm, cmd)}          # two verbs, one word: first wins
        out.append(Edge(frm, cmd, to, "source travel table (unwalked)", None))
    return out


def parse_map(text):
    """Return (rooms, edges, ignored_rows). Directed edges only, as written."""
    rooms = {}
    for rid, name in _require(HEAD_RE.findall(text), "room headings"):
        rooms[rid] = name.strip()
    for rid, name in _require(TABLE_ROOM_RE.findall(text), "room table rows"):
        rooms.setdefault(rid, name.strip())

    edges, ignored = [], []
    for frm, cmd, to_cell, rest in _require(ROW_RE.findall(text),
                                            "connection rows"):
        cmd = cmd.strip()
        m = ROOM_ID_RE.search(to_cell)
        if not m:
            # Not an edge row. The maze identification table has this shape:
            # | MA | `A MAZE OF TWISTY LITTLE PASSAGES...` | T0056 |
            # Reported in COVERAGE, never dropped in silence.
            ignored.append(f"{frm} `{cmd}` -> {to_cell.strip()[:52]!r}")
            continue
        t = TURN_COL_RE.match(rest)
        edges.append(Edge(frm, cmd, m.group(1), "connection table",
                          t.group(1) if t else None))

    for frm, cmd, to in _require(REV_RE.findall(text), "reverse-column edges"):
        # The reverse column records a traversal but never says on which turn,
        # so these can never be machine-checked.
        edges.append(Edge(frm, cmd.strip(), to, "reverse column", None))

    cur, prose = None, []
    for line in text.splitlines():
        h = HEAD_RE.match(line)
        if h:
            cur = h.group(1)
        if cur and line.lstrip().startswith("- Confirmed exits:"):
            for cmd, to, turn in PROSE_RE.findall(line):
                prose.append(Edge(cur, cmd, to, "room prose", turn or None))
    edges.extend(_require(prose, "per-room 'Confirmed exits' lines"))

    for frm, cmd, to in MAGIC_EDGES:
        edges.append(Edge(frm, cmd, to, "declared magic edge", None))

    return rooms, edges, ignored


def build_graph(edges, verified_turns):
    """Return (graph, provenance, dropped).

    graph      room -> {command: room}
    provenance (frm, cmd) -> {"to", "verified", "turn", "sources"}
    """
    graph, prov, dropped = collections.defaultdict(dict), {}, []
    # None-safe order: two rows can differ only in having a turn id or not
    # (run 12-14 map rows), and None < str raises.
    for e in sorted(set(edges), key=lambda x: tuple("" if v is None else str(v) for v in x)):
        if e.frm in EXCLUDED_ROOMS or e.to in EXCLUDED_ROOMS:
            dropped.append(f"{e.frm} `{e.cmd}` -> {e.to}  "
                           f"(R41 is a one-way drop)")
            continue
        if e.frm == e.to:
            dropped.append(f"{e.frm} `{e.cmd}` -> {e.to}  "
                           f"(zero-progress self loop)")
            continue
        was = graph[e.frm].get(e.cmd)
        if was is not None and was != e.to:
            raise ParseError(
                f"CONFLICTING EDGE: {e.frm} `{e.cmd}` goes to both {was} and "
                f"{e.to}. The map contradicts itself; fix it before planning.")
        graph[e.frm][e.cmd] = e.to
        p = prov.setdefault((e.frm, e.cmd), {"to": e.to, "verified": False,
                                             "turn": None, "sources": []})
        p["sources"].append(e.source)
        ok = e.turn is not None and (verified_turns is None
                                     or e.turn in verified_turns)
        if ok and not p["verified"]:
            p["verified"], p["turn"] = True, e.turn
    assert graph, "graph is empty after building — refusing to continue"
    for room, cmd in ZERO_PROGRESS:
        there = graph.get(room, {}).get(cmd)
        # Bedquilt's holes are DRAWS (source, run 10): a row recording one
        # observed landing (R28 `u` -> R25, run 8) is history, not an edge.
        # Drop it from routing rather than refuse to plan at all.
        if there not in (None, room) and (room, cmd) not in DRAW_EXITS:
            raise ParseError(
                f"{room} `{cmd}` is recorded as a zero-progress loop but the "
                f"map now routes it to {there}. Re-check the map.")
        graph.get(room, {}).pop(cmd, None)
        prov.pop((room, cmd), None)
    for (frm, cmd), (to, pct, turn) in DRAW_EDGES.items():
        if frm in graph or any(frm == k for k in graph):
            graph[frm][cmd] = to
            prov[(frm, cmd)] = {"to": to, "verified": True, "turn": turn,
                                "sources": [f"DRAW {pct}% (source), landing observed {turn}"]}
    return dict(graph), prov, dropped


# ===========================================================================
# CONDITIONAL EDGES — state-gated passages, and the one refusal
# ===========================================================================
# A graph "variant" is the directed graph as it stands under a given set of
# world flags. Five booleans, so at most 32 variants; each variant's shortest
# paths are computed on demand and cached.
#
#   bridge    `wave rod` at R13 conjured the crystal bridge. R13 `w` R14 and
#             R14 `e` R13 cross the fissure and exist only while it stands.
#             NEVER wave twice — it removes the bridge — so the planner emits
#             exactly one `wave rod` and strands nothing west of the fissure.
#   snake     the snake in R19 bars the way until `release bird`. Entering
#             R19 is fine; LEAVING it by any exit needs the snake gone.
#   beanstalk R33 `climb` works only after two waterings.
#   door      R37 `n` R40 needs `oil door` first.
#   gold      carrying the gold, R12 `u` (the dome) is REFUSED. The note in
#             R18 is literal and was confirmed by test, so the exit has to be
#             R12 `n`/`d` toward R19, or `s`/`w`.
GATES = {
    ("R13", "w"): "bridge",
    ("R14", "e"): "bridge",
    ("R33", "climb"): "beanstalk",
    ("R37", "n"): "door",
    ("R05", "d"): "grate",
    # The troll bridge (run 5). UNLIKE every other gate this is a TOLL, not a
    # one-time unlock: it admits ONE crossing per treasure thrown, in either
    # direction, and the treasure is gone for good. The flag therefore means
    # "a throwaway treasure is in hand", not "the bridge is open" -- and a
    # route that crosses TWICE needs TWO of them. Run 5 paid the silver going
    # out and the rare spices coming home, and recovered nothing from the far
    # side. See colossal_map.md on R53/R54.
    ("R53", "cross"): "troll",
    # Homeward the troll blocks again (T0999). Only `drop bear` with the troll
    # present removes it for good (T1000); after that both directions are free.
    ("R54", "cross"): "trollhome",
}
# "lamp" and "grate" are gates like any other. Before they were added, the
# planner could walk underground without a lamp and through a locked grate,
# because possession and the grate were not part of the graph at all.
# "lamp" and "grate" are gates like any other.
#
# THE AXE IS DELIBERATELY NOT A FLAG HERE. It was, for one draft, on the
# theory that holding it made an edge into a hostile room cheaper. The
# observed hit rate killed that idea (see DWARF COST MODEL): fighting in
# transit costs ~6 commands against the 1 a retried block costs, so the axe
# never changes what a traversal costs and has no business in the edge cost
# or the variant key. Its value is per-SORTIE, not per-edge, and that is
# where it is priced.
FLAG_NAMES = ("bridge", "snake", "beanstalk", "door", "gold", "lamp",
              "grate", "troll", "trollhome", "emerald")
BIG = (1 << 30,) * 3

# ---------------------------------------------------------------------------
# THE OBJECTIVE — a weighted sum with a lexicographic tie-break
# ---------------------------------------------------------------------------
# Costs are always ACCUMULATED as the canonical triple
# (commands, lamp turns, unverified edges) — that has not changed, and it is
# what every report, every archived file and the backtest API read.
#
# What changed is how two triples are COMPARED. It used to be a permutation
# of the triple chosen by `--objective`, so one command always beat any
# amount of lamp. Now it is
#
#     primary   w_commands*commands + w_lamp*lamp + w_risk*risk   (integers)
#     tie-break the old lexicographic permutation, unchanged
#
# The weights come from RESOURCE SLACK, so a resource with room to spare
# drops out of the objective and a resource near its reserve dominates it.
#
# WHY THIS IS STILL A CORRECT DIJKSTRA. Each weighted sum is a non-negative
# integer linear function of three non-negative additive counts, so it is
# itself additive and monotone along a path; the lexicographic tie-break is
# likewise additive and monotone. A lexicographic composition of monotone
# additive functions is monotone and additive, which is all Dijkstra needs.
# All arithmetic is integer, so the comparison is exact and the output is
# byte-identical run to run.
#
# `--objective` NOW MEANS "DECLARE A RESOURCE SCARCE BY FIAT", overriding
# what the slack measurement says. That is a real and useful thing to want —
# the operator may know something the snapshot does not — and it keeps all
# three documented objectives working.
OBJECTIVES = {
    "commands": (0, 1, 2),      # default: send as few messages as possible
    "lamp": (1, 0, 2),          # spend as little light as possible
    "safe": (2, 0, 1),          # lean on as few unverified edges as possible
}
OBJECTIVE_NOTE = {
    "commands": "slack-weighted cost, commands first in the tie-break; "
                "lamp is weighted by its measured slack",
    "lamp": "light declared scarce BY FIAT — the lamp weight is forced to "
            "the tight band whatever the slack says, then fewest commands",
    "safe": "map risk declared expensive BY FIAT — one whole command per "
            "unverified step, the old pre-measurement weight",
}
# Set ONCE in main(), before any search runs, and never mutated after.
ORDER = OBJECTIVES["commands"]


class CostModel:
    """The weights, where each came from, and the slack that set it.

    One object so that the weights used by the search, the weights printed in
    the plan and the weights used by the backtest API cannot drift apart.

    SLACK is `available / needed` per resource, held as an exact integer
    fraction and compared by cross-multiplication, so no float ever reaches a
    band decision. `needed` comes from a PILOT PLAN: the planner solves once
    with slack-neutral weights, reads what that plan actually needs, and
    re-solves with the weights that implies. Two passes, deterministic, and
    the pilot's numbers are printed so the derivation is auditable.

    There is no weight here for anything in the HARD CONSTRAINT category
    (darkness, gates, the carry limit, the lamp reserve, `drop axe`). Those
    live in the graph and the transition generator, and this rework moved
    none of them.
    """

    #: Band names, in increasing scarcity. Stable strings: reports key on them.
    BANDS = ("free", "normal", "tight")

    def __init__(self, lamp_available=None, lamp_needed=None,
                 objective="commands", pilot=None, legacy=False):
        self.objective = objective
        self.legacy = legacy
        self.lamp_available = lamp_available
        self.lamp_needed = lamp_needed
        self.pilot = pilot              # the pilot plan's totals, or None
        self.lamp_band, self.lamp_slack = self._band(lamp_available,
                                                     lamp_needed)
        self.weights = {
            "commands": WEIGHT_COMMANDS,
            "lamp": {"free": WEIGHT_LAMP_FREE,
                     "normal": WEIGHT_LAMP_NORMAL,
                     "tight": WEIGHT_LAMP_TIGHT}[self.lamp_band],
            "risk": WEIGHT_RISK,
        }
        self.forced = []
        if objective == "lamp":
            self.weights["lamp"] = WEIGHT_LAMP_TIGHT
            self.forced.append(
                f"--objective lamp: the lamp weight is FORCED to the tight "
                f"band ({WEIGHT_LAMP_TIGHT / COST_SCALE:g} commands per lamp "
                f"turn) regardless of the measured slack")
        if objective == "safe":
            self.weights["risk"] = WEIGHT_RISK_PARANOID
            self.forced.append(
                f"--objective safe: the risk weight is FORCED to "
                f"{WEIGHT_RISK_PARANOID / COST_SCALE:g} commands per "
                f"unverified step — the pre-measurement weight, ~18x the "
                f"rule-of-three bound the measurement supports")

    # -- slack -------------------------------------------------------------
    @staticmethod
    def _band(available, needed):
        """(band name, slack as an exact fraction or None).

        Unknown slack is `normal`, not `free`: with no idea how much light a
        plan needs, assuming light is free is the optimistic direction, and
        this file set has been bitten by optimistic defaults three times.
        """
        if available is None or needed is None or needed <= 0:
            return "normal", None
        slack = (available, needed)
        if available * LAMP_SLACK_FREE[1] >= needed * LAMP_SLACK_FREE[0]:
            return "free", slack
        if available * LAMP_SLACK_TIGHT[1] < needed * LAMP_SLACK_TIGHT[0]:
            return "tight", slack
        return "normal", slack

    def slack_text(self):
        if self.lamp_slack is None:
            return ("lamp slack UNKNOWN (no pilot plan to size the need "
                    "against) — the normal band stands, because assuming "
                    "light is free is the optimistic direction")
        a, n = self.lamp_slack
        return (f"lamp slack = {a} available / {n} needed = {a / n:.2f}x "
                f"-> band {self.lamp_band.upper()}, weight "
                f"{self.weights['lamp'] / COST_SCALE:g} commands per lamp "
                f"turn")

    # -- the cost ----------------------------------------------------------
    def total(self, triple):
        """The weighted scalar cost of a canonical triple, in milli-commands.

        In LEGACY mode this is identically zero, which makes `key()` the pure
        lexicographic permutation the model used before 2026-12-05. That is
        an exact reproduction, not an approximation: a strict priority order
        is not expressible as any finite weighted sum, so the only honest way
        to offer the old model for comparison is to switch the sum off.
        """
        if self.legacy:
            return 0
        return (self.weights["commands"] * triple[0]
                + self.weights["lamp"] * triple[1]
                + self.weights["risk"] * triple[2])

    def key(self, triple):
        """The full comparison key: weighted total, then the old ordering."""
        return (self.total(triple),
                triple[ORDER[0]], triple[ORDER[1]], triple[ORDER[2]])

    # -- provenance --------------------------------------------------------
    def rows(self):
        """One row per WEIGHTED term: (term, weight, label, provenance).

        `label` is MEASURED, ASSUMED or ARBITRARY, and the same three words
        appear in the generated plan. Anything that cannot carry one of them
        is not in this table — it is in REPORTED_TERMS.
        """
        if self.legacy:
            return [
                ("commands", None, "LEGACY",
                 "the pre-2026-12-05 model: a strict lexicographic "
                 "(commands, lamp, risk) ordering with NO weights, so one "
                 "command always beat any amount of lamp. Reproduced exactly "
                 "by --legacy-cost, for before/after comparison only."),
                ("lamp", None, "LEGACY", "second in the strict ordering."),
                ("risk", None, "LEGACY",
                 "third in the strict ordering: a pure tie-break, which is "
                 "why it cost a whole command per step and still almost "
                 "never changed a route."),
            ]
        return [
            ("commands", self.weights["commands"], "UNIT",
             "one command is the unit of account; §5 makes it the "
             "rate-limited resource. Not a measurement and not a guess — it "
             "is the denominator the other weights are quoted in."),
            ("lamp", self.weights["lamp"],
             "MEASURED (shape, n=2 regimes) + ARBITRARY (band edges)",
             f"the DIRECTION is measured: leg 1 finished 203 of 330 turns "
             f"spare and its postmortem recorded that optimising lamp was "
             f"wasted effort, while the 39-turn save missed the maze by 3 "
             f"turns with 14 spendable. Two regimes fix the two ends and "
             f"nothing else, so this is a 3-band step function, not a curve. "
             f"THE BAND EDGES ({LAMP_SLACK_FREE[0]}/{LAMP_SLACK_FREE[1]} and "
             f"{LAMP_SLACK_TIGHT[0]}/{LAMP_SLACK_TIGHT[1]}) AND THE TIGHT "
             f"WEIGHT ({WEIGHT_LAMP_TIGHT // COST_SCALE}) ARE ARBITRARY. "
             f"{self.slack_text()}"),
            ("risk", self.weights["risk"],
             ("ARBITRARY (forced by --objective safe)"
              if self.objective == "safe" else "MEASURED, n=53"),
             f"0 errors in {RISK_UNVERIFIED_SAMPLE[1]} unverified edges "
             f"walked in run 3 leg 1. 0/53 is not 0%: the rule-of-three 95% "
             f"upper bound is {RULE_OF_THREE_NUMERATOR}/"
             f"{RISK_UNVERIFIED_SAMPLE[1]} = "
             f"{100 * RULE_OF_THREE_NUMERATOR / RISK_UNVERIFIED_SAMPLE[1]:.1f}"
             f"%, so the weight is that bound in milli-commands, rounded up: "
             f"{WEIGHT_RISK}. The old weight was {COST_SCALE} — ~18x too "
             f"heavy, which is what made the planner pay real commands to "
             f"avoid 53 edges that all held. THE CONSEQUENCE of a wrong edge "
             f"(stop, `check stats`, re-plan) is UNPRICED: nobody has ever "
             f"paid it, so there is no number for it."
             + ("" if self.objective != "safe" else
                " OVERRIDDEN to the old weight by --objective safe.")),
        ]

    def describe(self):
        if self.legacy:
            return (f"LEGACY COST MODEL (--legacy-cost): a strict "
                    f"lexicographic ordering of "
                    f"({', '.join(TERMS[i] for i in ORDER)}) with no weights "
                    f"and no slack awareness, exactly as the planner scored "
                    f"before 2026-12-05. Kept so the new model's effect on a "
                    f"plan can be measured rather than asserted.")
        bits = [f"weighted sum over {', '.join(TERMS)}, in milli-commands "
                f"(scale {COST_SCALE}), with the old lexicographic "
                f"{'/'.join(TERMS[i] for i in ORDER)} ordering as the "
                f"tie-break"]
        bits.append(self.slack_text())
        bits.extend(self.forced)
        bits.append(f"{len(REPORTED_TERMS)} further variables are REPORTED "
                    f"AND NOT WEIGHTED: {', '.join(sorted(REPORTED_TERMS))}")
        return ". ".join(bits) + "."


# Set ONCE in main(), alongside ORDER, before any search runs. The neutral
# default — unknown slack, so the normal band — is what an importer gets, and
# it reproduces the old behaviour closely enough that nothing that merely
# imports this module changes meaning.
MODEL = CostModel()


def okey(triple):
    """The comparison key for a canonical cost triple, under MODEL and ORDER."""
    return MODEL.key(triple)


try:                       # one fact, one source (tool_build_workflow §2.4)
    # PUT THIS FILE'S OWN DIRECTORY ON sys.path FIRST. `colossal_brief.py`
    # runs this tool with `python3 -I`, which strips the script's directory,
    # so the import below failed EVERY TIME the brief ran -- and the fallback
    # is `RANDOM_EXITS = set()`, i.e. Rule 19's exclusions silently OFF in
    # exactly the tool that plans routes. The warning was printed and the
    # brief carried on. Same fix as colossal_log._sibling and
    # colossal_premove's header.
    import pathlib as _pl, sys as _sp
    _here = str(_pl.Path(__file__).resolve().parent)
    if _here not in _sp.path:
        _sp.path.insert(0, _here)
    from colossal_mapparse import UNROUTABLE as RANDOM_EXITS
except Exception:          # §4.3: degrade loudly, never die
    RANDOM_EXITS = set()
    import sys as _s
    print("colossal_route.py: WARNING — could not import UNROUTABLE from "
          "colossal_mapparse; random exits will NOT be excluded and a route "
          "may desync. Fix the import before trusting a plan.", file=_s.stderr)


def variant_edges(graph, flags):
    for frm in sorted(graph):
        for cmd in sorted(graph[frm]):
            to = graph[frm][cmd]
            # Rule 19: a RANDOM exit is a DRAW, not an edge. Bedquilt's
            # n/s/u/d, R29 `nw` and all ten of R64 land somewhere the planner
            # cannot predict, so routing over them produces a path that
            # desyncs on the first move -- which is exactly what happened to
            # run 7's Leg B. `colossal_mapparse` has refused them since; this
            # module did NOT, and a run-8 audit found the divergence. One
            # fact, one source: import it rather than restate it.
            if (frm, cmd) in RANDOM_EXITS and (frm, cmd) not in DRAW_EDGES:
                continue
            gate = GATES.get((frm, cmd))
            if gate and not flags.get(gate):
                continue
            # Darkness kills. Without the lamp in hand, no edge that touches
            # a non-surface room exists at all.
            if not flags.get("lamp") and not (frm in SURFACE_ROOMS
                                              and to in SURFACE_ROOMS):
                continue
            # `secret` is the one R19 exit the source does NOT condition on the
            # snake (travel table loc 19; walked T0824 with the snake there).
            if frm == "R19" and not flags["snake"] and cmd != "secret":
                continue                    # the snake bars every exit
            if (frm, cmd) == ("R12", "u") and flags["gold"]:
                continue                    # "the dome is unclimbable"
            if cmd == "plover" and flags.get("emerald"):
                continue                    # the emerald would be left behind
            yield frm, cmd, to


class Distances:
    """Lexicographic (commands, lamp, risk) shortest paths, per variant.

    Dijkstra per source rather than Floyd-Warshall: on ~50 rooms either is
    free, but Dijkstra keeps the predecessor chain the command list is
    reconstructed from, and it is run at most once per (variant, source).
    """

    def __init__(self, graph, prov, dwarf=None):
        self.graph = graph
        self.prov = prov
        # `dwarf` is a DwarfModel. An int is still accepted and means the old
        # flat tax, so nothing that passed a number silently changes meaning.
        if dwarf is None:
            self.dwarf = DwarfModel()
        elif isinstance(dwarf, int):
            self.dwarf = DwarfModel(forced=dwarf,
                                    provenance="a flat integer allowance")
        else:
            self.dwarf = dwarf
        self._variants = {}

    def edge_cost(self, frm, cmd, to):
        """(commands, lamp turns, unverified edges) for one traversal."""
        turns = W_COMMANDS * draw_tries(frm, cmd) + self.dwarf.block_turns(frm, to)
        lit = frm not in SURFACE_ROOMS or to not in SURFACE_ROOMS
        risk = 0 if self.prov[(frm, cmd)]["verified"] else W_RISK
        return (turns, W_LAMP * turns if lit else 0, risk)

    def _adj(self, key):
        if key not in self._variants:
            flags = dict(zip(FLAG_NAMES, key))
            adj = collections.defaultdict(list)
            for frm, cmd, to in variant_edges(self.graph, flags):
                adj[frm].append((cmd, to))
            self._variants[key] = (dict(adj), {})
        return self._variants[key]

    def _run(self, key, src):
        adj, memo = self._adj(key)
        if src not in memo:
            dist, prev = {src: (0, 0, 0)}, {}
            pq = [(okey((0, 0, 0)), (0, 0, 0), src)]
            while pq:
                _k, d, node = heapq.heappop(pq)
                if okey(d) > okey(dist.get(node, BIG)):
                    continue
                for cmd, to in adj.get(node, ()):
                    c = self.edge_cost(node, cmd, to)
                    nd = (d[0] + c[0], d[1] + c[1], d[2] + c[2])
                    if okey(nd) < okey(dist.get(to, BIG)):
                        dist[to], prev[to] = nd, (node, cmd)
                        heapq.heappush(pq, (okey(nd), nd, to))
            memo[src] = (dist, prev)
        return memo[src]

    @staticmethod
    def key(flags):
        return tuple(bool(flags.get(n)) for n in FLAG_NAMES)   # a trace built before `troll` was a flag has no key for it

    def cost(self, flags, src, dst):
        if src == dst:
            return (0, 0, 0)
        return self._run(self.key(flags), src)[0].get(dst)

    def path(self, flags, src, dst):
        """The list of commands from src to dst, or None if unreachable."""
        if src == dst:
            return []
        dist, prev = self._run(self.key(flags), src)
        if dst not in dist:
            return None
        out, node = [], dst
        while node != src:
            node, cmd = prev[node]
            out.append(cmd)
        return out[::-1]

    def reaches(self, flags, src):
        return set(self._run(self.key(flags), src)[0])


def action_cost(room):
    """(commands, lamp turns, risk) for one command issued in `room`."""
    return (W_COMMANDS, W_LAMP if room not in SURFACE_ROOMS else 0, 0)


def add3(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


# ===========================================================================
# ERRANDS — the precedence DAG, every entry an observed fact
# ===========================================================================
# An errand is one world-changing command that happens at most once. `fill
# bottle` is deliberately NOT an errand: it is repeatable, so it lives in the
# transition set and the bottle's contents live in the state.

Errand = collections.namedtuple("Errand", "name room command needs gives note")

BASE_ERRANDS = [
    Errand("cage", "R07", "get cage", (), (),
           "the cage is the bird's container; nothing else holds the bird"),
    Errand("bird", "R10", "catch bird", ("cage",), (),
           "needs the cage in hand and the ROD NOT in hand — the rod scares "
           "the bird (the §11 help text says so, and T0032 avoided it)"),
    Errand("release", "R19", "release bird", ("bird",), ("snake",),
           "removes the snake, which bars every exit from the Hall of the "
           "Mountain King. The bird is not consumed but does leave the pack, "
           "freeing a line"),
    Errand("rod", "R08", "get rod", (), (),
           "the black rod, for the fissure"),
    Errand("wave", "R13", "wave rod", ("rod",), ("bridge",),
           "conjures the crystal bridge. Exactly ONE wave is ever emitted; a "
           "second would take the bridge away and strand R14"),
    Errand("plant1", "R33", "water plant", (), (),
           "first watering — a 12-foot beanstalk. Needs WATER in the bottle"),
    Errand("plant2", "R33", "water beanstalk", ("plant1",), ("beanstalk",),
           "second watering, and the NOUN HAS CHANGED: the grown plant "
           "answers to `beanstalk`, not `plant` (§11 worked example)"),
    Errand("oildoor", "R37", "oil door", (), ("door",),
           "needs OIL in the bottle; opens the way north to the waterfall"),
    Errand("clam", "R27", "open clam", (), (),
           "needs the trident IN HAND. The pearl then rolls TWO rooms down"),
]
# The starting kit. On a FRESH game all four items are back on the Well House
# floor and the grate is re-locked, so these are real errands. When the
# snapshot says we already hold an item, build_start marks that errand done
# and it never enters a plan. Before this existed the planner ASSUMED the lamp
# and bottle, and emitted a run-3 plan whose step 4 was `on` with an empty
# inventory - and whose self-simulation passed, because it shared the premise.
BASE_ERRANDS.extend([
    Errand("lamp", "R02", "get lamp", (), ("lamp",),
           "the brass lamp. Nothing below R05 is survivable without it"),
    Errand("bottle", "R02", "get bottle", (), ("bottle",),
           "the bottle; both waterings and the iron door run through it"),
    Errand("keys", "R02", "get keys", (), ("keys",),
           "the keys, needed only to unlock the grate"),
    Errand("grate", "R05", "unlock grate", ("keys",), ("grate",),
           "a fresh game re-locks the grate - run 3 read 'The grate is "
           "locked.' at T0290"),
])

# ERRANDS THAT SERVE ONE OF THE TREASURES ADDED IN CYCLE 7. They enter the
# search only when a requested treasure needs them (TREASURE_ERRANDS), so a
# plan that does not want the vase never considers the pillow. Each is an
# observed fact with its turn id. A multi-command errand separates its
# commands with "; " and is emitted as consecutive steps.
EXTRA_ERRANDS = [
    Errand("pillow", "R30", "get pillow", (), (),
           "the velvet pillow: the vase shatters if dropped anywhere else "
           "(T0889; banked onto it at T0917)"),
    Errand("dragon", "R72", "kill dragon", (), (),
           "bare-handed; the bot auto-answers the question, the kill and the "
           "move to R73 happen in ONE reply (T0826). You end in R73, by the rug"),
    Errand("bait", "R20", "get silver", (), (),
           "the silver, carried as the troll's toll, NOT as a goal treasure"),
    Errand("toll", "R53", "throw silver", ("bait",), (),
           "\"The troll catches your treasure and scurries away\" (T0979): one "
           "crossing outbound. Homeward he blocks again (T0999)"),
    Errand("food", "R02", "get food", (), (),
           "for the bear"),
    Errand("feedbear", "R62", "feed bear", ("food",), (),
           "\"...becomes rather friendly\" (T0992); the food is gone"),
    Errand("chainfree", "R62", "unlock chain", ("feedbear", "keys"), (),
           "\"The chain is now unlocked.\" (T0993); frees chain and bear"),
    Errand("getbear", "R62", "get bear", ("chainfree",), (),
           "the tame bear follows (T0995). NEVER cross the bridge holding it "
           "unless the troll blocks first: the bridge collapses"),
    Errand("emerald", "R89", "EMERALD", (), (),
           "the emerald leaves the Plover Room ONLY by the tight passage, "
           "and only in an EMPTY hand or with the emerald alone (source "
           "action 301). In the dark Alcove: drop everything, the lit lamp "
           "last (it lights the Alcove), squeeze `e`, take the emerald, "
           "squeeze `w`, pick everything up again"),
    Errand("feefie", "R54", "fee; fie; foe; foo", ("toll",), (),
           "EGGS TOLL ONLY (--toll eggs): the four words, on four consecutive "
           "turns, put the eggs back in the Giant Room R36 (source i_fee). "
           "Said AFTER crossing, so the troll's return (troll.prop = 1) "
           "cannot cost the paid crossing; the bear scares him on the way back"),
    Errand("scaretroll", "R54", "cross; drop bear", ("getbear", "toll"), (),
           "`cross` is BLOCKED by the troll (T0999, you do not move); "
           "`drop bear` then scares him off for good (T1000). Cross after"),
]
TREASURE_NEEDS = {"diamonds": ("wave",), "pearl": ("clam",),
                  "vase": ("pillow",), "rug": ("dragon",),
                  "chain": ("chainfree",), "chest": ("pirate",)}
_TROLL_SIDE = ("bait", "toll", "food", "feedbear", "chainfree", "getbear",
               "scaretroll")
# The toll: the silver by default (turn-cheapest), or the EGGS with
# --toll eggs, which keeps the silver for the bank (+12) at the price of the
# four magic words and a second trip up the beanstalk for the eggs.
TOLL_WITH = "silver"
# PIRATE BAIT (--bait gold; pirate_bait_leg_workflow.md). Leg 0 carries the
# bait to the Brink of Pit R92 and waits there (`look`, repeated) until the
# pirate robs it; the bait and the chest then wait in the den R94, which the
# FINAL leg visits ("loot"). START_DONE is the leg's starting `done` set.
BAIT = None
EGGS_LATER = False        # --eggs-later: the toll leg pays with the eggs and says fee fie foe foo,
                          # but leaves them in the Giant Room for a later leg (run 18 evaluation)
EGGS_TOLL_ONLY = False    # set per plan: this leg takes the eggs only to pay the troll
BAIT_ROOM = "R92"
BAIT_EXPECTED_TURNS = 11        # engine median, pacing lit (pirate_bait_leg_workflow.md)
START_DONE = frozenset()
_TROLL_SIDE_EGGS = ("toll", "feefie", "food", "feedbear", "chainfree",
                    "getbear", "scaretroll")
TOLL_EGGS = Errand("toll", "R53", "throw eggs", ("eggs",), (),
                   "the EGGS as the toll (--toll eggs): \"the troll catches "
                   "your treasure\" (any treasure pays, source t_throw); "
                   "`fee fie foe foo` brings them back to R36 afterwards")
TREASURE_ERRANDS = {"vase": ("pillow",), "rug": ("dragon",),
                    "emerald": ("emerald",),
                    "spices": _TROLL_SIDE, "chain": _TROLL_SIDE}
# Lines: these errands pick something up (+1) or put it down/consume it (-1).
LINE_GAIN = {"pillow": 1, "bait": 1, "food": 1, "getbear": 1,
             "toll": -1, "feedbear": -1, "scaretroll": -1}
# Rooms lit without the lamp (source section 9, bit 0): the Plover Room.
LIT_ROOMS = frozenset(["R67"])
# Errands that move you, as (room you act in) -> (room you end in).
ERRAND_MOVES = {"R72": "R73"}
# World events the player does not cause, accepted by --done.
PSEUDO_DONE = ("pirate",)

ERRAND_NAMES = (tuple(e.name for e in BASE_ERRANDS + EXTRA_ERRANDS) + PSEUDO_DONE
                + ("pirbait",))

TREASURE_NOTES = {
    "diamonds": "reachable only across the crystal bridge",
    "gold": ("the noun is `gold`; `nugget` is not in the vocabulary. "
             "Carrying it, the R12 dome is refused, so the way out is "
             "north or down toward R19"),
    "pearl": "it rolls two rooms below the Shell Room, to the cul-de-sac",
    "eggs": "up the beanstalk — and leave the Giant Room by `s`, not `e`",
    "trident": "behind the oiled iron door",
    "vase": "needs the pillow first; bank it with `drop pillow` BEFORE `drop vase`",
    "rug": "after `kill dragon` at R72 (you land in R73 with it)",
    "spices": "across the troll bridge; home via the bear (scaretroll)",
    "chain": "freed by feed bear + unlock chain (keys)",
    "chest": "only after the pirate has struck; it waits at R94 with his loot",
}


def emerald_drops(st):
    """What the emerald errand must put down in the Alcove, then take back."""
    out = (["bottle"] if st.btl else []) + (["keys"] if st.keys else [])
    out += [x for x in ("rod", "cage", "axe") if getattr(st, x) == "carried"]
    return out + sorted(st.held)


def emerald_commands(st):
    d = emerald_drops(st)
    return ([f"drop {x}" for x in d] + ["drop lamp", "e", "get emerald", "w",
                                        "get lamp"] + [f"get {x}" for x in d])


def errand_table(treasures):
    """name -> Errand for this treasure set, in a fixed deterministic order."""
    table = collections.OrderedDict((e.name, e) for e in BASE_ERRANDS)
    extra = {e.name: e for e in EXTRA_ERRANDS}
    for t in TREASURE_ORDER:
        if t in treasures:
            names = TREASURE_ERRANDS.get(t, ())
            if TOLL_WITH == "eggs" and names == _TROLL_SIDE:
                names = _TROLL_SIDE_EGGS
            for name in names:
                table.setdefault(name, TOLL_EGGS if (name == "toll" and
                                                    TOLL_WITH == "eggs")
                                 else extra[name])
    for t in TREASURE_ORDER:
        if t not in treasures or t == "emerald":
            continue            # the emerald is taken by its own errand
        needs = TREASURE_NEEDS.get(t, ())
        table[t] = Errand(t, TREASURE_ROOMS[t], f"get {t}", needs, (),
                          TREASURE_NOTES.get(t, "pick-up"))
    if BAIT and BAIT in treasures:
        if "pirbait" in START_DONE:
            # The FINAL leg: the bait lies in the den with the chest.
            table[BAIT] = Errand(BAIT, "R94", f"get {BAIT}", ("pirate",), (),
                                 "LOOT: the pirate took it to his den (pirate_bait_leg_workflow.md)")
        else:
            if "chest" in treasures:
                # Bait AND den in one leg (source game.py 256: the pirate is
                # inert once the chest has been SEEN, and the closing clock
                # needs ALL 15 seen, so an early den visit is free).
                table[BAIT + "@den"] = Errand(
                    BAIT, "R94", f"get {BAIT}", ("pirbait",), (),
                    "LOOT: the pirate took it to his den (pirate_bait_leg_workflow.md)")
            table["pirbait"] = Errand(
                "pirbait", BAIT_ROOM, "look", (BAIT,), (),
                "PIRATE BAIT: lamp ON, pace `w`, `e` (or REPEAT `look`) until \"I'll "
                "just take all this booty\". The first dwarf must come first (5% "
                "a turn). The bait and the chest then lie in the den R94: "
                "take them at once: `e`, `nw`, get both, `se`, `n`, `d` "
                "(pirate_bait_leg_workflow.md)")
    return table


# ===========================================================================
# STATE
# ===========================================================================
# The search runs over errand-level states, not over individual moves: travel
# between two errands is always a shortest path, so the only real decisions
# are which errand next, when to go home and bank, and what the bottle holds.
#
#   room    where we are standing
#   done    frozenset of finished errand names
#   bottle  "", "water" or "oil" — ONE container, never both. No verb in the
#           confirmed vocabulary empties it, so a fill needs it already empty
#           and the only way to empty it is to spend it on the plant or the
#           door. This is the tightest constraint in the problem.
#   rod     "R08" (where it lies), "carried", "R10" (put down for the bird),
#           or "gone" (dropped for good once waved)
#   cage    "R07", "carried", "gone"
#   bird    "R10", "carried", "released"
#   held    frozenset of treasure nouns in the pack, not yet banked
#   keys    True when the keys are in the pack; needed to unlock the grate
#   extra   inventory lines taken by items the planner does not model (the
#           axe, the pillow, food). They cost lines and are never put down.
#
# A treasure is banked ONLY by `drop <noun>` in R02. That is what banked
# means in this game, so that is what the goal test requires.

# `axe` is the axe's whereabouts: "carried", a room id, or "" for "the
# snapshot does not say where it is". Appended last so that every existing
# positional construction keeps its meaning.
State = collections.namedtuple("State", "room done bottle rod cage bird "
                                        "held keys extra lamp btl axe")


def lines(st):
    """Inventory LINES in use. Contained items count — finding F2."""
    n = bool(st.lamp) + bool(st.btl)        # only what we ACTUALLY hold
    if st.bottle:
        n += 1                              # water/oil is its own line
    n += (st.rod == "carried") + (st.cage == "carried") + (st.bird == "carried")
    n += (st.axe == "carried")              # the axe is a line like any other
    n += bool(st.keys) + st.extra
    return n + len(st.held)


def flags_of(st):
    return {
        "bridge": "wave" in st.done,
        "snake": "release" in st.done,
        "beanstalk": "plant2" in st.done,
        "door": "oildoor" in st.done,
        "gold": "gold" in st.held,
        "lamp": st.lamp,
        "grate": "grate" in st.done,
        "axe": st.axe == "carried",
        "troll": "toll" in st.done or "scaretroll" in st.done,
        "trollhome": "scaretroll" in st.done,
        # `plover` while holding the emerald DROPS it where you stand (source
        # action 302; run 8 T0759 found it back in the Plover Room).
        "emerald": "emerald" in st.held,
    }


def errand_ok(st, e, treasures):
    """Preconditions for `e`, ignoring where we are standing."""
    if e.name in st.done:
        return False
    for need in e.needs:
        if need == "cage" and st.cage != "carried":
            return False
        if need == "bird" and st.bird != "carried":
            return False
        if need == "rod" and st.rod != "carried":
            return False
        if need == "keys" and not st.keys:
            return False
        if need == "lamp" and not st.lamp:
            return False
        if need == "bottle" and not st.btl:
            return False
        if (need not in ("cage", "bird", "rod", "keys", "lamp", "bottle")
                and need not in st.done):
            return False
    if e.name == "bird" and st.rod == "carried":
        return False                        # the rod scares the bird
    if e.name in ("plant1", "plant2") and (not st.btl or st.bottle != "water"):
        return False
    if e.name == "oildoor" and (not st.btl or st.bottle != "oil"):
        return False
    if e.name == "clam" and "trident" not in st.held:
        return False                        # `open clam` needs it in hand
    if e.name == "rod" and st.rod != "R08":
        return False
    if e.name == "pirbait" and BAIT not in st.held:
        return False                        # nothing to be robbed of
    if BAIT and e.name == BAIT and "pirbait" not in START_DONE:
        # the bait is picked up at its home before the robbery, in the den after
        if ("pirbait" in st.done) != (e.room == "R94"):
            return False
    if e.command == "throw eggs" and "eggs" not in st.held:
        return False                        # the eggs must be in hand
    if (e.name == "eggs" and TOLL_WITH == "eggs" and "toll" in st.done
            and "feefie" not in st.done):
        return False                        # the troll has them until fee fie foe foo
    if e.name == "emerald" and (not st.lamp or st.bird == "carried"
                                or st.extra or lines(st) >= CARRY_LIMIT):
        return False            # lamp needed; a caged bird / pillow / bear cannot squeeze
    if e.name == "cage" and st.cage != "R07":
        return False
    if e.name == "bird" and st.bird != "R10":
        return False
    takes_a_line = (e.name in treasures
                    or e.name in ("cage", "bird", "rod", "lamp", "bottle",
                                  "keys")
                    or LINE_GAIN.get(e.name, 0) > 0)
    if takes_a_line and lines(st) >= CARRY_LIMIT:
        return False
    return True


def apply_errand(st, e, treasures):
    """The state after performing `e`, which must be enabled and in e.room."""
    kw = {"room": e.room, "done": frozenset(st.done | {e.name})}
    if e.name in ("plant1", "plant2", "oildoor"):
        kw["bottle"] = ""                   # spent
    if e.name == "release":
        kw["bird"] = "released"
    elif e.name == "bird":
        kw["bird"] = "carried"
    elif e.name == "cage":
        kw["cage"] = "carried"
    elif e.name == "rod":
        kw["rod"] = "carried"
    elif e.name == "lamp":
        kw["lamp"] = True
    elif e.name == "bottle":
        kw["btl"] = True
        if "bottle" not in st.done and not st.bottle:
            # The Well House bottle STARTS FULL OF WATER (source; run 15
            # T1081 "There is a bottle of water here"). Planning it empty
            # cost a wasted `fill bottle` in the eggs-toll chain.
            kw["bottle"] = DEFAULT_BOTTLE
    elif e.name == "keys":
        kw["keys"] = True
    if e.name in treasures:
        kw["held"] = frozenset(st.held | {e.name})
    if e.name in LINE_GAIN and e.command != "throw eggs":
        kw["extra"] = st.extra + LINE_GAIN[e.name]
    if e.name == "pirbait":
        kw["held"] = frozenset(st.held - {BAIT})
        kw["done"] = frozenset((st.done - {BAIT}) | {"pirbait", "pirate"})
    if e.command == "throw eggs":
        # The eggs leave the pack and stop counting as taken: they must be
        # fetched again from R36 after `fee fie foe foo`.
        kw["held"] = frozenset(st.held - {"eggs"})
        kw["done"] = frozenset((st.done - {"eggs"}) | {"toll"})
    if e.name == "dragon":
        kw["room"] = "R73"                  # the kill moves you (T0826)
    if e.name == "emerald":
        kw["held"] = frozenset(st.held | {"emerald"})
    return st._replace(**kw)


def canon(st):
    """A total order on states, so heap ties break identically every run."""
    return (st.room, tuple(sorted(st.done)), st.bottle, st.rod, st.cage,
            st.bird, tuple(sorted(st.held)), st.keys, st.extra,
            st.lamp, st.btl, st.axe)


# ===========================================================================
# SEARCH
# ===========================================================================
# Lexicographic-cost Dijkstra (uniform-cost search) over the errand-level
# state graph.
#
# WHY NOT HELD-KARP. A Held-Karp table over subsets of the 8 treasures was
# the suggested shape, and it is the right idea, but the state here is not
# (room, subset): the bottle, the rod's whereabouts, what is in the pack and
# which world flags are set all change what is legal and what things cost.
# Written out as a table it is 2^17 errand-subsets x rooms x bottle x rod x
# cage x bird x pack — nearly all of it unreachable, because the precedence
# DAG admits only a thin sliver of the subset lattice. Dijkstra over the same
# space visits exactly the reachable part, in cost order, and the first time
# it pops a goal state that plan is optimal under the cost model — the same
# guarantee Held-Karp gives, without materialising the table. All costs are
# non-negative, which is all Dijkstra needs.
#
# Transitions from a state:
#   1. travel to an enabled errand and perform it
#   2. travel to a water source or the oil pit and fill the bottle
#   3. go home and bank every treasure carried
#   4. put the rod down (at R10 for the bird, or anywhere once it is spent)
#   5. put the cage down once the bird has been released
# Goal: every errand done, nothing unbanked, standing in the start room.

EXPANSION_CAP = 4_000_000       # a guard against a pathological map, not a knob
# MEMORY GUARD (cycle 7). With the 12 routable treasures and the troll-side
# errands, one search over a fresh game was OOM-killed after 5m37s before the
# expansion cap was reached. Refuse cleanly instead, and say how to plan in
# legs (run_cycle_workflow.md §4).
STATE_CAP = 1_200_000


def moves(st, table, treasures, dists, home):
    """Yield (label, next_state, cost_triple) for every legal move."""
    fl = flags_of(st)

    for name, e in table.items():                      # 1. errands
        if not errand_ok(st, e, treasures):
            continue
        d = dists.cost(fl, st.room, e.room)
        if d is None:
            continue
        k = (len(emerald_commands(st)) if e.command == "EMERALD"
             else BAIT_EXPECTED_TURNS if e.name == "pirbait"
             else len(e.command.split("; ")))
        a = action_cost(e.room)
        yield (("errand", name), apply_errand(st, e, treasures),
               add3(d, (a[0] * k, a[1] * k, a[2])))

    if st.btl and not st.bottle:                       # 2. fill the bottle
        for room in WATER_ROOMS + (OIL_ROOM,):
            what = "oil" if room == OIL_ROOM else "water"
            nxt = st._replace(room=room, bottle=what)
            if lines(nxt) > CARRY_LIMIT:
                continue
            d = dists.cost(fl, st.room, room)
            if d is None:
                continue
            yield (("fill", room, what), nxt, add3(d, action_cost(room)))

    if st.held:                                        # 3. bank
        d = dists.cost(fl, st.room, home)
        if d is not None:
            a = action_cost(home)
            k = len(st.held)
            pillow = "vase" in st.held and "pillow" in st.done
            yield (("bank", tuple(sorted(st.held))),
                   st._replace(room=home, held=frozenset(),
                               extra=st.extra - (1 if pillow else 0)),
                   (d[0] + a[0] * (k + pillow), d[1] + a[1] * (k + pillow), d[2]))

    if st.rod == "carried":                            # 4. the rod
        if "wave" in st.done:
            yield (("drop", "rod"), st._replace(rod="gone"),
                   action_cost(st.room))
        elif st.room == "R10":
            yield (("drop", "rod"), st._replace(rod="R10"),
                   action_cost(st.room))
    elif st.rod == "R10" and st.room == "R10" and lines(st) < CARRY_LIMIT:
        yield (("take", "rod"), st._replace(rod="carried"),
               action_cost(st.room))

    if st.cage == "carried" and st.bird == "released":  # 5. the cage
        yield (("drop", "cage"), st._replace(cage="gone"),
               action_cost(st.room))

    # THE AXE IS DELIBERATELY ABSENT FROM THIS FUNCTION, in both directions.
    #
    # No `get axe`: whether fetching it pays depends on the REMAINING
    # exposure of the whole plan (§0e rule 1c), and a per-state transition
    # cost cannot see how many move attempts are still to come. To put it
    # here the axe would have to pay per edge, and the observed hit rate says
    # it does not. It is prepended as a `takeaxe` leg by main(), from the
    # exposure table, and only when that table says one kill beats both
    # walking on and the nearest magic word.
    #
    # No `drop axe`: §0e rule 1 is absolute, and a search that can put the
    # axe down will put it down to save a carry line, which is exactly the
    # mistake that cost leg 1. The line stays spent on purpose.


def search(dists, treasures, st0):
    """Return (chain of labels, cost triple, states popped).

    The GOAL is the treasures banked and back home — not "every errand
    done". Prerequisite errands are enablers, not objectives: the search
    performs `water plant` only because the eggs are otherwise unreachable,
    and will skip any errand that no required treasure needs. That matters
    for `--treasures`, and it matters when a treasure drops out of the plan
    because the map has a gap: the errands that existed only to serve it
    drop out with it, instead of making the whole problem infeasible.
    """
    table = errand_table(treasures)
    goal_done = frozenset(treasures)
    if EGGS_TOLL_ONLY:
        goal_done = (goal_done - {"eggs"}) | {"feefie"}   # paid, words said, not banked
    if BAIT and BAIT in treasures and "pirbait" not in START_DONE:
        if "chest" in treasures:
            goal_done = goal_done | {"pirbait"}          # robbed, then looted
        else:
            goal_done = (goal_done - {BAIT}) | {"pirbait"}   # robbed, not banked
    best = {st0: (0, 0, 0)}
    prev, pops, goal = {}, 0, None
    pq = [(okey((0, 0, 0)), canon(st0), (0, 0, 0), st0)]
    while pq:
        _k, _tie, cost, st = heapq.heappop(pq)
        if okey(cost) > okey(best.get(st, BIG)):
            continue
        pops += 1
        if pops > EXPANSION_CAP:
            raise Infeasible(
                f"search exceeded {EXPANSION_CAP} expansions — refusing to "
                f"print a plan that may not be optimal")
        if st.done >= goal_done and not st.held and st.room == HOME:
            goal = st
            break
        if len(best) > STATE_CAP:
            raise Infeasible(
                f"state space over {STATE_CAP:,} states for {len(treasures)} "
                f"treasures — too big for one search. Plan in LEGS: first "
                f"`--treasures vase,rug,spices,chain` (the troll side, vase and "
                f"rug), then the rest with --from/--have/--banked/--done/--lamp "
                f"set to that plan's end state (run_cycle_workflow.md §4)")
        for label, nxt, add in moves(st, table, treasures, dists, HOME):
            nc = add3(cost, add)
            if okey(nc) < okey(best.get(nxt, BIG)):
                best[nxt] = nc
                prev[nxt] = (st, label)
                heapq.heappush(pq, (okey(nc), canon(nxt), nc, nxt))
    if goal is None:
        raise Infeasible(
            "no plan reaches the goal: every treasure banked in " + HOME
            + ", and standing there at the end")
    chain, node = [], goal
    while node in prev:
        node, label = prev[node]
        chain.append(label)
    return chain[::-1], best[goal], pops


# ===========================================================================
# RENDER — turn the errand chain into the actual command list
# ===========================================================================

def render(chain, graph, dists, treasures, st0):
    """Replay the chain into legs: travel legs and action legs, in order."""
    table = errand_table(treasures)
    st = st0
    legs = []

    def travel(dest, why):
        nonlocal st
        cmds = dists.path(flags_of(st), st.room, dest)
        if cmds is None:
            raise Infeasible(f"render: no route {st.room} -> {dest}")
        if cmds:
            steps, room = [], st.room
            for c in cmds:
                nxt = graph[room][c]
                steps.append((c, room, nxt))
                room = nxt
            assert room == dest
            legs.append({"kind": "travel", "why": why, "steps": steps})
        st = st._replace(room=dest)

    for label in chain:
        kind = label[0]
        if kind == "errand":
            e = table[label[1]]
            travel(e.room, f"to {e.room} for `{e.command}`")
            legs.append({"kind": "action", "room": e.room,
                         "cmds": (emerald_commands(st) if e.command == "EMERALD"
                                  else e.command.split("; ")), "why": e.note})
            st = apply_errand(st, e, treasures)
        elif kind == "fill":
            room, what = label[1], label[2]
            travel(room, f"to {room} to fill the bottle with {what}")
            legs.append({"kind": "action", "room": room,
                         "cmds": ["fill bottle"],
                         "why": f"the bottle takes {what} here. ONE container: "
                                f"it holds water OR oil, never both"})
            st = st._replace(bottle=what)
        elif kind == "bank":
            travel(HOME, "home to bank")
            pillow = "vase" in label[1] and "pillow" in st.done
            order = sorted(label[1], key=lambda n: n == "vase")   # vase last
            legs.append({"kind": "action", "room": HOME,
                         "cmds": (["drop pillow"] if pillow else [])
                                 + [f"drop {n}" for n in order],
                         "why": "a treasure counts as banked only when it is "
                                "dropped in the Well House"
                                + ("; the pillow goes down FIRST or the vase "
                                   "shatters" if pillow else "")})
            st = st._replace(held=frozenset(),
                             extra=st.extra - (1 if pillow else 0))
        elif kind == "drop":
            what = label[1]
            spent = what == "cage" or "wave" in st.done
            legs.append({"kind": "action", "room": st.room,
                         "cmds": [f"drop {what}"],
                         "why": "frees an inventory line" if spent else
                                "the rod scares the bird; it must be out of "
                                "hand before `catch bird`"})
            st = st._replace(**{what: "gone" if spent else "R10"})
        elif kind == "take":
            legs.append({"kind": "action", "room": st.room,
                         "cmds": ["get rod"],
                         "why": "pick the rod back up now the bird is caged"})
            st = st._replace(rod="carried")
        elif kind == "takeaxe":
            # The axe detour. NOT generated by the search — see the note on
            # the dwarf model: whether the axe pays depends on the remaining
            # exposure of the WHOLE plan, which a per-state cost cannot see.
            # It is prepended by main() only when the exposure table says so,
            # and `where` in the simulator re-checks the room independently.
            dest = label[1]
            travel(dest, f"to {dest} for the axe — the exposure table says "
                         f"one kill beats walking on and the nearest magic "
                         f"word")
            legs.append({"kind": "action", "room": dest, "cmds": ["get axe"],
                         "why": "the only dwarf counter in the game, and it "
                                "costs one of the 7 carry lines (§0e rule 1)"})
            st = st._replace(axe="carried")
        else:                                           # pragma: no cover
            raise AssertionError(f"unknown chain label {label!r}")
    return legs


def flatten(legs, start, lamp_already_on=False):
    """Legs -> a flat command list with the lamp switched in deterministically.

    `lamp_already_on` comes from the SNAPSHOT. A plan generated at the start
    of a sortie begins at R02 with the lamp out, which is why False is the
    default — but a MID-RUN re-plan is the normal case under the divergence
    protocol, and there the lamp is usually already lit. Emitting `on` then
    wastes a turn and mis-states the lamp burn by one.

    The lamp goes on before the first transition that needs light and off on
    every surface stop long enough to pay for the two commands
    (LAMP_OFF_WORTH_IT). This is a post-pass, not part of the search: `on`
    and `off` cost commands, which is the PRIMARY objective, so they can
    never improve the primary term — they only ever buy lamp turns, the
    secondary one. Doing it here keeps the search space clean and the rule
    auditable in one place.
    """
    flat = []                       # (command, room_before, room_after)
    for leg in legs:
        if leg["kind"] == "travel":
            flat.extend(leg["steps"])
        else:
            for cmd in leg["cmds"]:
                flat.append((cmd, leg["room"], leg["room"]))

    need = [not (a in SURFACE_ROOMS and b in SURFACE_ROOMS)
            for _c, a, b in flat]

    out, lamp_on, i = [], bool(lamp_already_on), 0
    while i < len(flat):
        cmd, a, b = flat[i]
        if need[i] and not lamp_on:
            out.append(("on", a, a, "light the lamp BEFORE the transition — "
                                    "darkness kills on the next move"))
            lamp_on = True
        elif not need[i] and lamp_on:
            j = i
            while j < len(flat) and not need[j]:
                j += 1
            stop = j - i
            if stop >= LAMP_OFF_WORTH_IT and not KEEP_LAMP_ON:
                out.append(("off", a, a,
                            f"surface stop of {stop} commands — off/on costs "
                            f"2 and saves {stop - 2} lamp turns"))
                lamp_on = False
        out.append((cmd, a, b, ""))
        i += 1
    if lamp_on and not KEEP_LAMP_ON:
        last = out[-1][2]
        out.append(("off", last, last, "home and done — stop the clock"))
    return out


# ===========================================================================
# VALIDATE — simulate the emitted command list against the graph
# ===========================================================================
# This is a SECOND, independent model. It does not consult the search's state
# at all, only the graph and the rules, and it is what produces the
# EXPECTED-STATE column the operator reads. If the planner and the simulator
# disagree, the tool prints the disagreement and refuses to emit a plan.

def simulate(commands, graph, prov, treasures, st0, lamp_budget,
             dwarf=None, probes=(), lamp_on=False):
    # `lamp_on` exists for the SCORING path only. A generated plan always
    # starts with the lamp out and lights it itself, which is why False is
    # the default and why nothing in main() passes this. A mid-run command
    # slice handed to score_commands() may well start with the lamp already
    # lit, and scoring such a slice as if the lamp were out would under-count
    # the light it burned and then fill the output with "standing underground
    # with the lamp OFF".
    problems = []
    # `dwarf` is a DwarfModel; an int still means the old flat allowance, so
    # nothing that passed a number silently changes meaning.
    model = (dwarf if isinstance(dwarf, DwarfModel)
             else DwarfModel(forced=dwarf) if isinstance(dwarf, int)
             else DwarfModel())
    hostile_attempts = 0
    room = st0.room
    # Seeded from the STATE, not hardcoded. The old `carried = {"lamp",
    # "bottle"}` is why this simulator passed a plan that lit a lamp we did
    # not own: it could not represent not owning one.
    carried = set()
    if st0.lamp:
        carried.add("lamp")
    if st0.btl:
        carried.add("bottle")
    for name in MODELLED_ITEMS:
        if getattr(st0, name) == "carried":
            carried.add(name)
    if st0.keys:
        carried.add("keys")
    carried |= set(st0.held)
    extra = st0.extra
    bottle = st0.bottle
    fresh_bottle_taken = bool(st0.btl) or "bottle" in st0.done
    done = set(st0.done)
    banked = set()
    waterings = ("plant1" in done) + ("plant2" in done)
    # Where the loose, re-takeable items are. Tracked independently of the
    # search, so an emitted `get rod` in the wrong room is caught here.
    where = {"rod": st0.rod, "cage": st0.cage, "axe": st0.axe}
    floor_home = set()          # what lies on the Well House floor (pillow)
    floor_alcove = set()        # what the emerald errand put down in R89
    eggs_where = "R36"          # "R36", "carried"/banked via sets, or "troll"
    fee_seq = 0                 # how far into fee fie foe foo
    lamp_floor = None           # a lit lamp lying in this room lights it
    troll_here = False          # the troll has stepped out at R54 (T0999)
    lamp_used = turns = 0
    trace = []

    def nlines():
        return len(carried) + (1 if bottle else 0) + extra

    for n, (cmd, _ra, _rb, _why) in enumerate(commands, 1):
        if cmd not in ("fee", "fie", "foe", "foo"):
            fee_seq = 0                     # the words must be consecutive
        before = room
        delta = ""
        edge = None
        if cmd == "on":
            lamp_on = True
            delta = "lamp lit"
        elif cmd == "off":
            lamp_on = False
            delta = "lamp out"
        elif (room, cmd) in (("R89", "e"), ("R67", "w")):
            # The extremely tight tunnel (source action 301): only an empty
            # hand, or the emerald alone, gets through.
            if carried - {"emerald"}:
                problems.append(f"#{n} {cmd}: something you're carrying won't "
                                f"fit through the tunnel: "
                                f"{', '.join(sorted(carried - {'emerald'}))}")
            room = "R67" if room == "R89" else "R89"
            delta = "squeezed through the tight tunnel"
        elif cmd == "plover" and "emerald" in carried:
            problems.append(f"#{n} {cmd}: `plover` while holding the emerald "
                            f"drops it where you stand (source; T0759)")
        elif (room, cmd) == ("R54", "cross") and "scaretroll" not in done:
            # Homeward over the troll bridge before the bear has scared him
            # off. The troll steps out and blocks (T0999): no move. Holding
            # the bear is the ONLY reason to do this on purpose.
            if "toll" not in done:
                problems.append(f"#{n} {cmd}: no toll was ever paid; you "
                                f"cannot be on the far side")
            troll_here = True
            delta = "the troll steps out and BLOCKS your way (you do not move)"
        elif cmd in graph.get(room, {}):
            edge = prov[(room, cmd)]
            dest = graph[room][cmd]
            gate = GATES.get((room, cmd))
            if gate == "troll" and not ({"toll", "scaretroll"} & done):
                problems.append(f"#{n} {cmd}: the troll wants a treasure first")
            if gate in ("troll", "trollhome") and "bear" in carried:
                problems.append(f"#{n} {cmd}: crossing WITH the bear — the "
                                f"bridge collapses (source)")
            if (room, cmd) in DRAW_EDGES:
                k = draw_tries(room, cmd)
                pct = DRAW_EDGES[(room, cmd)][1]
                turns += k - 1
                if lamp_on:
                    lamp_used += k - 1
                delta = (f"DRAW {pct}%: repeat `{cmd}` (each gated with "
                         f"--draw) until {dest}; ~{k} tries priced")
            if gate == "bridge" and "wave" not in done:
                problems.append(f"#{n} {cmd}: the crystal bridge does not exist")
            if gate == "beanstalk" and waterings < 2:
                problems.append(f"#{n} {cmd}: the beanstalk is not grown")
            if gate == "door" and "oildoor" not in done:
                problems.append(f"#{n} {cmd}: the iron door is not oiled")
            if gate == "grate" and "grate" not in done:
                problems.append(f"#{n} {cmd}: the grate is locked")
            if room == "R19" and "release" not in done and cmd != "secret":
                problems.append(f"#{n} {cmd}: the snake still bars the way")
            if ("lamp" not in carried and dest not in LIT_ROOMS
                    and not (room in SURFACE_ROOMS and dest in SURFACE_ROOMS)):
                problems.append(f"#{n} {cmd}: moving into the dark with no "
                                f"lamp in the pack")
            if (room, cmd) == ("R12", "u") and "gold" in carried:
                problems.append(f"#{n} {cmd}: the dome is unclimbable with "
                                f"the gold")
            if dest in EXCLUDED_ROOMS:
                problems.append(f"#{n} {cmd}: enters excluded room {dest}")
            room = dest
        elif cmd.startswith("get "):
            noun = cmd[4:]
            if noun == "lamp" and lamp_floor == room:
                lamp_floor = None
            if noun in floor_alcove and room == "R89":
                floor_alcove.discard(noun)
            elif noun in treasures and noun == BAIT and "pirbait" in done:
                if room != "R94":
                    problems.append(f"#{n} {cmd}: the {noun} is LOOT in the den "
                                    f"R94 since the robbery, not in {room}")
                done.add(noun)
            elif noun in treasures:
                if TREASURE_ROOMS[noun] != room:
                    problems.append(f"#{n} {cmd}: {noun} is in "
                                    f"{TREASURE_ROOMS[noun]}, not {room}")
                if noun == "diamonds" and "wave" not in done:
                    problems.append(f"#{n} {cmd}: no bridge, so no R14")
                if noun == "pearl" and "clam" not in done:
                    problems.append(f"#{n} {cmd}: the clam is not open")
                if noun == "vase" and "pillow" not in carried:
                    problems.append(f"#{n} {cmd}: no pillow — the vase "
                                    f"cannot be banked safely")
                if noun == "rug" and "dragon" not in done:
                    problems.append(f"#{n} {cmd}: the dragon still sits on it")
                if noun == "chain" and "chainfree" not in done:
                    problems.append(f"#{n} {cmd}: the chain is locked")
                if noun == "chest" and "pirate" not in done:
                    problems.append(f"#{n} {cmd}: no pirate has struck; "
                                    f"there is no chest yet")
                if noun == "eggs" and eggs_where == "troll":
                    problems.append(f"#{n} {cmd}: the troll has the eggs; "
                                    f"say fee fie foe foo first")
                done.add(noun)
            elif noun == "rod":
                if where["rod"] != room:
                    problems.append(f"#{n} {cmd}: the rod is lying in "
                                    f"{where['rod']}, not {room}")
                where["rod"] = "carried"
            elif noun == "cage":
                if where["cage"] != room:
                    problems.append(f"#{n} {cmd}: the cage is in "
                                    f"{where['cage']}, not {room}")
                where["cage"] = "carried"
            elif noun == "bear":
                if room != "R62" or "chainfree" not in done:
                    problems.append(f"#{n} {cmd}: the bear is chained in R62")
            elif noun == "axe":
                # The independent check that a `get axe` is emitted in the
                # room the snapshot actually puts the axe in. "" means the
                # snapshot never said, and then no plan may pick it up.
                if not where["axe"]:
                    problems.append(f"#{n} {cmd}: no snapshot ever said where "
                                    f"the axe is; refusing to assume")
                elif where["axe"] != room:
                    problems.append(f"#{n} {cmd}: the axe is in "
                                    f"{where['axe']}, not {room}")
                where["axe"] = "carried"
            if noun in carried:
                problems.append(f"#{n} {cmd}: already carried")
            carried.add(noun)
            delta = f"+{noun}"
            if noun == "bottle" and not fresh_bottle_taken:
                fresh_bottle_taken = True
                if not bottle:
                    bottle = DEFAULT_BOTTLE      # it starts full of water
                    delta = "+bottle (full of water)"
            if nlines() > CARRY_LIMIT:
                problems.append(f"#{n} {cmd}: {nlines()} lines, limit is "
                                f"{CARRY_LIMIT}")
        elif cmd.startswith("drop "):
            noun = cmd[5:]
            if noun not in carried:
                problems.append(f"#{n} {cmd}: not carried")
            carried.discard(noun)
            if noun in where:
                where[noun] = room          # it is now lying here
            delta = f"-{noun}"
            if noun == "pillow" and room == HOME:
                floor_home.add("pillow")
            if room == "R89":
                floor_alcove.add(noun)          # the emerald squeeze
            if noun == "lamp":
                lamp_floor = room
            if noun == "bear" and room == "R54":
                if not troll_here:
                    problems.append(f"#{n} {cmd}: the troll is not here to "
                                    f"scare; `cross` first so he blocks")
                done.add("scaretroll")
                delta = "the troll shrieks and runs off FOR GOOD (T1000)"
            if noun == "vase" and room == HOME and "pillow" not in floor_home:
                problems.append(f"#{n} {cmd}: the vase SHATTERS — the pillow "
                                f"is not on the floor")
            if noun in treasures and room == "R89":
                delta = f"-{noun} (set down for the squeeze)"
            elif noun in treasures:
                if room != HOME:
                    problems.append(f"#{n} {cmd}: a treasure is banked only "
                                    f"in {HOME}, not {room}")
                else:
                    banked.add(noun)
                    delta = f"-{noun} (BANKED)"
        elif cmd == "catch bird":
            if room != "R10":
                problems.append(f"#{n} {cmd}: the bird is in R10")
            if "cage" not in carried:
                problems.append(f"#{n} {cmd}: no cage")
            if "rod" in carried:
                problems.append(f"#{n} {cmd}: the rod scares the bird")
            carried.add("bird")
            done.add("bird")
            delta = "+bird (in cage)"
            if nlines() > CARRY_LIMIT:
                problems.append(f"#{n} {cmd}: over the carry limit")
        elif cmd == "release bird":
            if "bird" not in carried:
                problems.append(f"#{n} {cmd}: no bird")
            if room != "R19":
                problems.append(f"#{n} {cmd}: the snake is in R19")
            carried.discard("bird")
            done.add("release")
            delta = "-bird; the snake is gone"
        elif cmd == "wave rod":
            if "rod" not in carried:
                problems.append(f"#{n} {cmd}: no rod")
            if room != "R13":
                problems.append(f"#{n} {cmd}: the fissure is at R13")
            if "wave" in done:
                problems.append(f"#{n} {cmd}: SECOND WAVE — that removes the "
                                f"bridge")
            done.add("wave")
            delta = "crystal bridge appears"
        elif cmd == "fill bottle":
            if bottle:
                problems.append(f"#{n} {cmd}: the bottle already holds "
                                f"{bottle}, and nothing empties it")
            if room in WATER_ROOMS:
                bottle = "water"
            elif room == OIL_ROOM:
                bottle = "oil"
            else:
                problems.append(f"#{n} {cmd}: no water or oil in {room}")
            delta = f"bottle: {bottle or 'unchanged'}"
            if nlines() > CARRY_LIMIT:
                problems.append(f"#{n} {cmd}: over the carry limit")
        elif cmd in ("water plant", "water beanstalk"):
            if room != "R33":
                problems.append(f"#{n} {cmd}: the plant is in R33")
            if bottle != "water":
                problems.append(f"#{n} {cmd}: the bottle holds "
                                f"{bottle or 'nothing'}")
            # BOTH NOUNS WORK FOR THE SECOND WATERING -- measured, twice.
            # This used to demand `water beanstalk` once the plant had grown,
            # and would have failed a CORRECT plan. T0373 did use
            # `water beanstalk` successfully, which is where the rule came
            # from; but runs 5 and 6 each sent `water plant` for the second
            # watering and each got "The plant grows explosively". One
            # success with one noun is not evidence the other is refused.
            if cmd not in ("water plant", "water beanstalk"):
                problems.append(f"#{n} {cmd}: expected `water plant` or "
                                f"`water beanstalk`")
            bottle = ""
            waterings += 1
            done.add("plant1" if waterings == 1 else "plant2")
            delta = ("bottle empty; the plant grows"
                     if waterings == 1 else
                     "bottle empty; the beanstalk is climbable")
        elif cmd == "oil door":
            if room != "R37":
                problems.append(f"#{n} {cmd}: the door is in R37")
            if bottle != "oil":
                problems.append(f"#{n} {cmd}: the bottle holds "
                                f"{bottle or 'nothing'}")
            bottle = ""
            done.add("oildoor")
            delta = "bottle empty; the iron door opens"
        elif cmd == "open clam":
            if room != "R27":
                problems.append(f"#{n} {cmd}: the clam is in R27")
            if "trident" not in carried:
                problems.append(f"#{n} {cmd}: the trident is not in hand")
            done.add("clam")
            delta = "the pearl rolls two rooms down, to R43"
        elif cmd == "unlock grate":
            if room != "R05" or "keys" not in carried:
                problems.append(f"#{n} {cmd}: needs the keys, at R05")
            done.add("grate")
            delta = "the grate opens"
        elif cmd == "throw silver":
            if room != "R53":
                problems.append(f"#{n} {cmd}: the troll is at R53")
            if "silver" not in carried:
                problems.append(f"#{n} {cmd}: no silver in hand")
            carried.discard("silver")
            done.add("toll")
            delta = "the troll takes the toll: one crossing outbound"
        elif cmd == "look" and BAIT and room == BAIT_ROOM and BAIT in carried:
            carried.discard(BAIT)
            done.discard(BAIT)
            done |= {"pirbait", "pirate"}
            delta = (f"BAIT: PACE `w` (to AP55) / `e` (back to R92) until robbed — "
                     f"switch to `look` while a dwarf is following (it blocks exact "
                     f"backtracks); if robbed at AP55, `e` back to R92 before the next "
                     f"step. The {BAIT} and the chest go to the den R94 "
                     f"(pirate_bait_leg_workflow.md §5–§7; the replay's `bait` special "
                     f"does the same)")
        elif cmd == "throw eggs":
            if room != "R53":
                problems.append(f"#{n} {cmd}: the troll is at R53")
            if "eggs" not in carried:
                problems.append(f"#{n} {cmd}: no eggs in hand")
            carried.discard("eggs")
            done.add("toll")
            done.discard("eggs")
            eggs_where = "troll"
            delta = "the troll takes the EGGS as the toll: one crossing outbound"
        elif cmd in ("fee", "fie", "foe", "foo"):
            want_next = ("fee", "fie", "foe", "foo")[fee_seq]
            if cmd != want_next:
                problems.append(f"#{n} {cmd}: the words must be fee fie foe "
                                f"foo on consecutive turns; expected {want_next}")
                fee_seq = 0
            else:
                fee_seq += 1
            delta = "nothing happens" if fee_seq < 4 else ""
            if fee_seq == 4:
                fee_seq = 0
                if eggs_where == "troll":
                    if "toll" in done and room == "R53":
                        problems.append(f"#{n} foo: said before crossing, the "
                                        f"troll comes back and the paid "
                                        f"crossing is lost (source i_fee)")
                    eggs_where = "R36"
                    done.add("feefie")
                    delta = "the eggs are back in the Giant Room (R36)"
                else:
                    delta = "nothing happens (the eggs are not with the troll)"
        elif cmd == "feed bear":
            if room != "R62" or "food" not in carried:
                problems.append(f"#{n} {cmd}: needs food, at R62")
            carried.discard("food")
            done.add("feedbear")
            delta = "the bear calms down (the food is gone)"
        elif cmd == "unlock chain":
            if room != "R62" or "keys" not in carried or "feedbear" not in done:
                problems.append(f"#{n} {cmd}: needs the keys, a fed bear, R62")
            done.add("chainfree")
            delta = "the chain is unlocked; bear and chain are free"
        elif cmd == "kill dragon":
            if room != "R72":
                problems.append(f"#{n} {cmd}: the dragon is in R72")
            done.add("dragon")
            room = "R73"
            delta = "the dragon dies; you are moved to R73 with the rug"
        elif (n, cmd) in probes:
            # An exploration probe: a direction this room records no exit for.
            # Its outcome is unknown BY DESIGN — that is the point of sending
            # it — so the model treats it as a refusal that leaves us where we
            # are, and the step's expected-result line says that a new room
            # means STOP and re-plan.
            delta = ("either a refusal and you are still in " + room
                     + ", or a NEW ROOM — if so, STOP, log it, re-plan")
        else:
            problems.append(f"#{n} {cmd!r}: not a known command, and not an "
                            f"exit from {room}")

        turns += 1
        if lamp_on:
            lamp_used += 1
        if room not in SURFACE_ROOMS and not lamp_on and room not in LIT_ROOMS:
            # No dark stand is safe: `look` re-describes the room and rolls
            # the 35% fall like a move (source describe_location; engine
            # replay, cycle 7: 81/200 seeds died waiting in the dark at R92).
            problems.append(f"#{n} {cmd}: standing in {room} with the lamp OFF")
        if (lamp_on and "lamp" not in carried and room not in LIT_ROOMS
                and room not in SURFACE_ROOMS and lamp_floor != room):
            problems.append(f"#{n} {cmd}: in the DARK at {room} — the lamp "
                            f"is lying in {lamp_floor}")
        # The dwarf block allowance, charged on every MOVE ATTEMPT touching a
        # hostile room — an edge traversal or a probe, in or out. A command
        # that is not a move attempt (`get`, `drop`, `on`) cannot be blocked
        # and is charged nothing. The old model charged entries only.
        attempt = edge is not None or (n, cmd) in probes
        blocked = (model.block_turns(before, room) if attempt else 0)
        hostile_attempts += 1 if (attempt and blocked) else 0
        fight = blocked
        turns += fight
        if lamp_on:
            lamp_used += fight
        if lamp_budget - lamp_used < LAMP_RESERVE and room not in SURFACE_ROOMS:
            problems.append(f"#{n} {cmd}: lamp at {lamp_budget - lamp_used} "
                            f"underground — below the {LAMP_RESERVE}-turn "
                            f"reserve (§12)")
        # The world flags AS OF THIS STEP. Recorded so a post-pass can ask
        # reachability questions ("how far is the nearest bank from here?")
        # against the graph as it stood at that moment. Computing them from
        # the START state instead made the position report useless: on a
        # fresh game nothing underground has a route home until the lamp is
        # in hand and the grate is open, so 104 of 125 steps came back "no
        # route" when in fact every one of them had one.
        trace.append({
            "flags": {"bridge": "wave" in done,
                      "snake": "release" in done,
                      "beanstalk": waterings >= 2,
                      "door": "oildoor" in done,
                      "gold": "gold" in carried,
                      "lamp": "lamp" in carried,
                      "grate": "grate" in done,
                      "troll": bool({"toll", "scaretroll"} & done),
                      "trollhome": "scaretroll" in done},
            "n": n, "cmd": cmd, "room_before": before, "room": room,
            "expect_room": room, "expect_delta": delta or "no change",
            "turns": turns, "lamp_left": lamp_budget - lamp_used,
            "lines": nlines(), "bottle": bottle or "empty",
            # `dwarf_room` is kept under its old name — record_markdown and
            # existing archived files read it — but it now means "this step
            # was a move attempt that the block allowance was charged on",
            # which includes leaving a hostile room, not only entering one.
            "dwarf_room": bool(attempt and blocked),
            "dwarf_entry": room in HOSTILE_ROOMS and room != before,
            "move_attempt": bool(attempt),
            "edge_verified": None if edge is None else edge["verified"],
            "edge_turn": None if edge is None else edge["turn"],
        })

    if room != HOME:
        problems.append(f"ends in {room}, not {HOME}")
    missing = sorted(set(treasures) - banked - set(st0.done)
                     - ({BAIT} if BAIT and "pirbait" in done
                        and "pirbait" not in st0.done else set())
                     - ({"eggs"} if EGGS_TOLL_ONLY and "feefie" in done else set()))
    if missing:
        problems.append("never banked: " + ", ".join(missing))
    if nlines() > CARRY_LIMIT:
        problems.append("ends over the carry limit")
    unverified = sum(1 for r in trace if r["edge_verified"] is False)
    totals = {"commands": len(commands), "turns": turns,
              "lamp_used": lamp_used, "lamp_left": lamp_budget - lamp_used,
              "banked": sorted(banked), "unverified_steps": unverified,
              # Move attempts the block allowance was charged on. Named
              # `dwarf_entries` still, because that is what `--close` and
              # every archived file call it, but it counts attempts now.
              "dwarf_entries": hostile_attempts,
              "hostile_attempts": hostile_attempts,
              "hostile_entries": sum(1 for r in trace if r["dwarf_entry"]),
              "move_attempts": sum(1 for r in trace if r["move_attempt"]),
              # THE END STATE, from the simulator (independent of the search):
              # what the next LEG of a --legs plan starts from.
              "end_state": {"room": room, "carried": sorted(carried),
                            "banked": sorted(banked),
                            "done": sorted(done), "bottle": bottle or "empty",
                            "lamp_left": lamp_budget - lamp_used}}
    return (not problems), problems, totals, trace


# ===========================================================================
# DWARF EXPOSURE — the follower tax, computed over the finished plan
# ===========================================================================
# §0e rule 1c: fight-or-flee is NOT a per-room choice, because dwarves
# accumulate and a follower taxes every REMAINING move. That cost cannot live
# in an edge weight — it depends on how far through the plan you are and on
# how many dwarves have stacked up — so it is computed here, after the
# command list exists, and reported rather than optimised.
#
# This table is the actionable part of the dwarf model. It does not change a
# single command; it tells the operator, at each step where a dwarf can first
# appear, what walking on would cost from there, how far the nearest magic
# word is, and whether the axe would be worth using. The decision stays with
# the operator because the input the decision needs — is a dwarf actually
# there, and how many — is only knowable from the reply.

def magic_rooms(graph):
    """Rooms a magic word can be spoken from, DERIVED FROM THE GRAPH.

    Never a hardcoded list. A magic-word site invented in this module is the
    same class of error as an invented reverse edge, and the graph already
    holds every `xyzzy` and `plugh` edge the map records.
    """
    out = {}
    for frm in sorted(graph):
        for cmd in sorted(graph[frm]):
            if cmd in MAGIC_WORDS:
                out.setdefault(frm, []).append(cmd)
    return out


def teleport_distance(dists, flags, graph, room):
    """(moves to the nearest magic-word room, the word) or (None, None)."""
    best = (None, None)
    for site, cmds in sorted(magic_rooms(graph).items()):
        d = dists.cost(flags, room, site)
        if d is None:
            continue
        if best[0] is None or d[0] < best[0]:
            best = (d[0], cmds[0])
    return best


def dwarf_exposure(trace, graph, dists, model, axe_held):
    """One row per step where a dwarf can first appear, with the arithmetic.

    `moves_left` is the number of MOVE ATTEMPTS still to come after this
    step, which is the exposure a follower picked up here would tax. Using
    move attempts rather than commands is the point: `get`, `drop` and the
    lamp switches are not moves and cannot be blocked.
    """
    # Distances to a magic-word room are measured with every gate OPEN, the
    # same convention the coverage report and the frontier table use. On a
    # fresh game with the grate still locked that can UNDERSTATE the walk, so
    # the generated text says so rather than letting the column read as exact.
    flags = {n: True for n in FLAG_NAMES}
    flags["gold"] = False
    flags["emerald"] = False   # a "holding" flag, like the gold
    flags["grate"] = True
    attempts_after = []
    running = 0
    for r in reversed(trace):
        attempts_after.append(running)
        if r["move_attempt"]:
            running += 1
    attempts_after.reverse()

    rows = []
    for r, moves_left in zip(trace, attempts_after):
        if not r["dwarf_room"]:
            continue
        dist, word = teleport_distance(dists, flags, graph, r["room"])
        # `where` names the ATTEMPT, not just the room we ended in: the
        # allowance is charged on a move whose origin OR destination is
        # hostile, so a row can land in a harmless room after being blocked
        # on the way OUT of a hostile one, and reading only the arrival room
        # would make that look like a mistake.
        row = {"n": r["n"], "room": r["room"], "cmd": r["cmd"],
               "from": r["room_before"],
               "where": (r["room"] if r["room_before"] == r["room"]
                         else f"{r['room_before']}->{r['room']}"),
               "moves_left": moves_left, "teleport": dist, "word": word,
               "walk_on": model.follower_tax(moves_left, 1),
               "walk_on_2": model.follower_tax(moves_left,
                                               DWARF_PURSUERS_SEEN_MAX),
               "teleport_cost": (None if dist is None
                                 else model.teleport_turns(dist)),
               "kill_cost": model.kill_turns(1),
               "kill_cost_2": model.kill_turns(DWARF_PURSUERS_SEEN_MAX),
               "knives": model.knives_taken(1)}
        row["verdict"], row["detail"] = model.advise(
            moves_left, dist, 1, axe_held)
        row["verdict_2"], row["detail_2"] = model.advise(
            moves_left, dist, DWARF_PURSUERS_SEEN_MAX, axe_held)
        rows.append(row)
    return rows


def knife_exposure(trace):
    """Steps where a dwarf already on you WILL cost a turn and a knife.

    Source rules (see KNIFE_HIT_P): a follower blocks only an exact backtrack,
    and the blocked turn is a stationary motion turn, so it throws. The other
    certain knife is re-entering dwarf territory at the room you left it from
    — a follower left there was frozen while you were in no-dwarf rooms, so
    it is still "in your room" when you come back. Rows are only emitted
    while a follower is POSSIBLE: since the last room that sheds followers
    (loc < 15) the plan has made a move in dwarf territory.
    """
    try:
        cs = _load_source()
        D = cs.load()
        r2loc = {r: loc for loc, r in cs.loc_to_r(D).items()}
        nodwarf = D["nodwarf"]
    except Exception as exc:            # never let the aid break a plan
        return [{"n": None, "kind": "unavailable", "detail": str(exc)}]

    def area(r):
        loc = r2loc.get(r)
        if loc is None:
            return "dwarf"              # unmapped (maze): assume the worst
        if loc < SHED_LOC_BELOW:
            return "shed"
        return "none" if loc in nodwarf else "dwarf"

    rows, hist, exposed, left_from = [], [], False, None
    for r in trace:
        a, b = r["room_before"], r["room"]
        if not hist:
            hist = [a]
        if b == a:
            if (exposed and area(a) == "dwarf"
                    and str(r["cmd"]).split()[:1] in (["water"], ["pour"],
                                                     ["look"])):
                rows.append({"n": r["n"], "cmd": r["cmd"],
                             "kind": "stationary", "where": a})
            continue
        kind = None
        if area(b) == "shed":
            exposed, left_from = False, None
        elif area(b) == "dwarf":
            if exposed and len(hist) >= 2 and b == hist[-2] \
                    and area(a) == "dwarf":
                kind = "backtrack"
            elif exposed and area(a) == "none" and b == left_from:
                kind = "return"
            exposed = True
        elif area(b) == "none" and area(a) == "dwarf":
            left_from = a
        if kind:
            rows.append({"n": r["n"], "cmd": r["cmd"], "kind": kind,
                         "where": f"{a}->{b}"})
        hist.append(b)
    return rows


def axe_worth_fetching(rows, fetch_cost, axe_held):
    """Would the axe change any verdict in the exposure table?

    The ONLY test that justifies spending commands on a detour: at some step,
    killing must be cheaper than both walking on and the nearest magic word,
    by more than the detour costs. A magic word is one command and clears
    every dwarf, so it usually wins and the answer is usually no — which is
    the honest answer, not a missing feature.
    """
    if axe_held:
        return False, "the axe is already in hand; no detour to price"
    if not rows:
        return False, ("the plan makes no move attempt in "
                       + ", ".join(HOSTILE_ROOMS)
                       + ", so there is no exposure for the axe to reduce")
    best = None
    for r in rows:
        rivals = [r["walk_on"]]
        if r["teleport_cost"] is not None:
            rivals.append(r["teleport_cost"])
        saving = min(rivals) - r["kill_cost"]
        if best is None or saving > best[0]:
            best = (saving, r)
    saving, r = best
    if saving > fetch_cost:
        return True, (f"step {r['n']} in {r['room']}: killing costs "
                      f"{r['kill_cost']} turns against the cheaper rival at "
                      f"{min([r['walk_on']] + ([r['teleport_cost']] if r['teleport_cost'] is not None else []))}, "
                      f"a saving of {saving} against a detour of "
                      f"{fetch_cost} commands")
    return False, (f"the best the axe could save anywhere in this plan is "
                   f"{saving} turns (step {r['n']}, {r['room']}) against a "
                   f"detour of {fetch_cost} commands — it does not pay. A "
                   f"magic word is {MAGIC_WORD_COMMANDS} command and clears "
                   f"EVERY pursuer, which is what usually wins here")


# ===========================================================================
# THE REPORTED TERMS — computed, printed, and deliberately NOT weighted
# ===========================================================================
# Every variable in REPORTED_TERMS is measured here off the finished plan and
# handed to the operator. None of them multiplies anything.
#
# WHY THIS FUNCTION EXISTS AT ALL. The brief for the cost rework asked for
# hostile exposure, carry pressure and position as cost variables. Three of
# them cannot be honestly priced today:
#
#   hostile exposure  the TURNS are already priced on the edge; what is left
#                     is the knives, i.e. the death risk, which is unmeasured
#   carry pressure    the 7-line limit is a CONSTRAINT, and the extra bank
#                     trip it forces is already paid in real commands
#   position          only matters multiplied by the follow probability, and
#                     that probability has no denominator
#
# So they are reported. "Report the term instead of weighting it" is the rule;
# this is the function that keeps it.

def reported_terms(trace, graph, dists, st0, dwarf, exposure=()):
    """The unweighted variables, measured over a finished plan's trace."""
    flags0 = flags_of(st0)
    hostile_steps = [r for r in trace if r["move_attempt"]
                     and (r["room_before"] in HOSTILE_ROOMS
                          or r["room"] in HOSTILE_ROOMS)]
    at_limit = [r for r in trace if r["lines"] >= CARRY_LIMIT]
    banks = [r for r in trace
             if r["cmd"].startswith("drop ") and r["room"] == HOME]
    # Position. Distances are in COMMANDS, from the room the step ends in.
    # Computed per DISTINCT room rather than per step: the graph does not
    # change inside a plan, so this is the same answer for a fraction of the
    # work, and it keeps the function cheap enough to run on a 400-command
    # backtest.
    bank_d, magic_d = {}, {}
    for r in trace:
        fl = r.get("flags") or flags0
        key = (r["room"], Distances.key(fl))
        if key not in bank_d:
            d = dists.cost(fl, r["room"], HOME)
            bank_d[key] = None if d is None else d[0]
            md, word = teleport_distance(dists, fl, graph, r["room"])
            magic_d[key] = (md, word)
    keys = [(r["room"], Distances.key(r.get("flags") or flags0))
            for r in trace]
    reach_bank = [bank_d[k] for k in keys if bank_d[k] is not None]
    reach_magic = [magic_d[k][0] for k in keys if magic_d[k][0] is not None]
    return {
        "death_risk": {
            "knife_volleys_observed": KNIFE_VOLLEYS_OBSERVED,
            "knife_hits_observed": KNIFE_HITS_OBSERVED,
            "lethality": None,          # UNMEASURED. Never a number.
            "exposed_steps": len(hostile_steps),
            "knives_per_expected_kill": dwarf.knives_taken(),
            "note": REPORTED_TERMS["death_risk"],
        },
        "hostile_exposure": {
            "steps_touching_hostile_rooms": len(hostile_steps),
            "hostile_rooms_entered": sum(1 for r in trace
                                         if r["dwarf_entry"]),
            "hostile_rooms": list(HOSTILE_ROOMS),
            "block_turns_charged": sum(1 for r in trace if r["dwarf_room"]),
            "worst_follower_tax": (max((r["walk_on"] for r in exposure),
                                       default=0)),
            "note": REPORTED_TERMS["hostile_exposure"],
        },
        "carry_pressure": {
            "limit": CARRY_LIMIT,
            "max_lines_held": max((r["lines"] for r in trace), default=0),
            "steps_at_the_limit": len(at_limit),
            "bank_drops": len(banks),
            # Bank TRIPS, not drops: a maximal run of consecutive banking
            # steps is one journey home. This is the number the two-sortie
            # split shows up in — leg 1 was split by the carry limit, not by
            # distance, and the trip count is how that becomes visible.
            "bank_trips": sum(1 for i, r in enumerate(banks)
                              if i == 0 or banks[i - 1]["n"] != r["n"] - 1),
            "note": REPORTED_TERMS["carry_pressure"],
        },
        "position": {
            "bank_room": HOME,
            "max_commands_from_a_bank": max(reach_bank, default=None),
            "mean_commands_from_a_bank": (sum(reach_bank) // len(reach_bank)
                                          if reach_bank else None),
            "steps_with_no_route_to_a_bank": sum(
                1 for k in keys if bank_d[k] is None),
            "max_commands_from_a_magic_word": max(reach_magic, default=None),
            "steps_with_no_magic_word_reachable": sum(
                1 for k in keys if magic_d[k][0] is None),
            "note": REPORTED_TERMS["position"],
        },
    }


# ===========================================================================
# SCORING AN ARBITRARY COMMAND LIST — the backtest API
# ===========================================================================
# The cost function is useless as a research object if it can only be reached
# from inside the search. THE QUESTION A BACKTEST ASKS IS NOT "does it run"
# BUT "does it prefer what actually turned out well", and that can only be
# answered by scoring sequences nobody planned — the ~447 commands actually
# sent in run 3, for instance.
#
# So scoring is a public function over (starting state, command list). It
# does not search, it does not write, and it returns:
#
#   vector        the canonical triple, (commands, lamp, risk)
#   terms         per term: raw count, weight, weighted cost, provenance
#   weighted      the scalar total, in milli-commands
#   steps         the per-step state WALKED — room, lamp, lines, pursuer —
#                 so a scorer can see WHERE the cost accrued, not just how
#                 much of it there was
#   reported      the unweighted variables, same shape as a plan's
#   anomalies     every command the simulator could not account for
#
# ANOMALIES ARE RETURNED, NOT RAISED. A real command history contains desk
# chatter, refusals, typos, dwarf blocks and `check stats`. A scorer that
# refused to score any sequence containing one of those could not score the
# history, and a scorer that silently dropped them would be scoring a
# different run from the one that was played. They are counted and listed.

def score_commands(commands, st0, graph, prov, lamp_budget,
                   treasures=frozenset(), dwarf=None, model=None,
                   dists=None, pursuers=(), lamp_on=False):
    """Score a command list under the cost model, without searching.

    `commands` is a list of plain command strings, or of the planner's own
    4-tuples. `pursuers` is the set of step numbers at which a dwarf was
    OBSERVED present; without it, hostile exposure falls back to the
    hostile-room guess, and the result says which was used.
    """
    cmds = [c if isinstance(c, tuple) else (c, None, None, "") for c in
            commands]
    mdl = model if model is not None else MODEL
    dwf = dwarf if dwarf is not None else DwarfModel()
    ok, problems, totals, trace = simulate(cmds, graph, prov, treasures, st0,
                                           lamp_budget, dwf, lamp_on=lamp_on)
    vector = (totals["turns"], totals["lamp_used"],
              totals["unverified_steps"])
    rows = {t: (w, label, why) for t, w, label, why in mdl.rows()}
    counts = dict(zip(TERMS, vector))
    terms = {}
    for t in TERMS:
        w = rows[t][0]
        terms[t] = {"count": counts[t],
                    "weight": w,
                    "weight_in_commands": (None if w is None
                                           else w / COST_SCALE),
                    "weighted": (None if w is None else w * counts[t]),
                    "provenance_label": rows[t][1],
                    "provenance": rows[t][2]}
    observed = set(pursuers)
    steps, prev_lamp = [], lamp_budget
    for r in trace:
        risk = 1 if r["edge_verified"] is False else 0
        lamp_spent = prev_lamp - r["lamp_left"]
        prev_lamp = r["lamp_left"]
        steps.append({
            "n": r["n"], "cmd": r["cmd"],
            "room_before": r["room_before"], "room": r["room"],
            "lamp_left": r["lamp_left"], "lamp_spent": lamp_spent,
            "lines": r["lines"],
            "pursuer_present": (r["n"] in observed if observed
                                else bool(r["room"] in HOSTILE_ROOMS
                                          or r["room_before"]
                                          in HOSTILE_ROOMS)),
            "move_attempt": r["move_attempt"],
            "edge_verified": r["edge_verified"],
            "d_commands": 1 + (1 if r["dwarf_room"] else 0),
            "d_lamp": lamp_spent,
            "d_risk": risk,
            "d_weighted": (None if mdl.legacy else
                           mdl.total((1 + (1 if r["dwarf_room"] else 0),
                                      lamp_spent, risk))),
        })
    dsts = dists if dists is not None else Distances(graph, prov, dwf)
    return {
        "vector": list(vector),
        "terms": terms,
        "weighted": None if mdl.legacy else mdl.total(vector),
        "weighted_unit": "milli-commands (1000 = one command)",
        "model": mdl.describe(),
        "pursuers_source": ("observed step list" if observed
                            else "inferred from " + ",".join(HOSTILE_ROOMS)),
        "commands_emitted": totals["commands"],
        "reported": reported_terms(trace, graph, dsts, st0, dwf),
        "simulation_clean": ok,
        "anomalies": problems,
        "steps": steps,
    }


def load_world():
    """(graph, prov, dropped, rooms, edges, ignored, turns) from the map.

    Factored out so a scorer can get the same graph the planner routes on
    without re-implementing the read. main() keeps its own inline copy, on
    purpose: the scoring path must not be able to change what planning sees.
    """
    turns_seen = log_turns()
    text = MAP_FILE.read_text(encoding="utf-8")
    rooms, edges, ignored = parse_map(text)
    graph, prov, dropped = build_graph(edges, turns_seen)
    return graph, prov, dropped, rooms, edges, ignored, turns_seen


# ===========================================================================
# COVERAGE
# ===========================================================================

def coverage(rooms, edges, graph, prov, dropped, ignored, dists, treasures,
             start, have_log):
    by_source = collections.Counter(e.source for e in edges)
    all_flags = {n: True for n in FLAG_NAMES}
    all_flags["gold"] = False
    all_flags["emerald"] = False   # a "holding" flag, like the gold
    all_flags["grate"] = True
    forward = dists.reaches(all_flags, start)
    # An errand that MOVES you (kill dragon: R72 -> R73) is a way in that no
    # map edge records; without this the rug read as unreachable.
    for a, b in ERRAND_MOVES.items():
        if a in forward:
            forward |= dists.reaches(all_flags, b)

    unreachable, no_return = [], []
    for t in sorted(treasures):
        r = TREASURE_ROOMS[t]
        if r not in forward:
            unreachable.append((t, r))
        elif dists.cost(all_flags, r, start) is None:
            # The treasure room can be walked into and not out of. Say WHERE
            # the way home dies, not just that it does: the first version of
            # this message blamed the treasure's own room, which sent someone
            # looking for a missing R43 exit when R43's exit was fine and the
            # dead end was two rooms further up, at the Shell Room.
            no_return.append((t, r) + pocket_report(graph, dists, all_flags, r))

    endpoints = {e.frm for e in edges} | {e.to for e in edges}
    unnamed = sorted(r for r in endpoints
                     if r not in rooms and r not in EXCLUDED_ROOMS)
    verified = sum(1 for p in prov.values() if p["verified"])
    return {
        "rooms_named": len(rooms),
        "rooms_in_graph": len(set(graph) | {t for v in graph.values()
                                            for t in v.values()}),
        "edges": sum(len(v) for v in graph.values()),
        "edges_verified": verified,
        "edges_unverified": len(prov) - verified,
        "edge_statements": len(edges),
        "by_source": dict(sorted(by_source.items())),
        "move_log_read": bool(have_log),
        "dropped": dropped,
        "ignored_rows": ignored,
        "unnamed_rooms": unnamed,
        "reachable_from_start": len(forward),
        "treasures_unreachable": unreachable,
        "treasures_no_return": no_return,
    }


def pocket_report(graph, dists, flags, room):
    """Describe the one-way pocket that `room` sits in.

    Returns (pocket, entries, exitless). `pocket` is every room reachable
    from `room`; `entries` are the edges that lead INTO the pocket from
    outside, which is where a missing reverse row almost certainly belongs;
    `exitless` is the pocket's rooms in order, with their recorded exits.
    """
    pocket = dists.reaches(flags, room)
    entries = sorted((f, c) for f in graph for c, t in graph[f].items()
                     if t in pocket and f not in pocket)
    exits = {r: dict(sorted(graph.get(r, {}).items())) for r in sorted(pocket)}
    return (sorted(pocket), entries, exits)


def print_coverage(cov):
    print("=== COVERAGE ===")
    print(f"rooms named in the map : {cov['rooms_named']}")
    print(f"rooms in the graph     : {cov['rooms_in_graph']}")
    print(f"directed edges         : {cov['edges']}  "
          f"(from {cov['edge_statements']} parsed statements)")
    for src, n in cov["by_source"].items():
        print(f"    {n:4d} from {src}")
    print(f"edge confidence        : {cov['edges_verified']} verified against "
          f"colossal_moves.md, {cov['edges_unverified']} UNVERIFIED")
    if not cov["move_log_read"]:
        print("    !! colossal_moves.md could not be read — every edge is "
              "treated as unverified")
    print(f"reachable from the start room: {cov['reachable_from_start']} rooms")
    for line in cov["dropped"]:
        print(f"    excluded edge: {line}")
    for line in cov["ignored_rows"]:
        print(f"    table row that is not an edge, ignored: {line}")
    if cov["unnamed_rooms"]:
        print("    rooms that appear in edges but have no name heading: "
              + ", ".join(cov["unnamed_rooms"]))
    for t, r in cov["treasures_unreachable"]:
        print(f"    !! UNREACHABLE TREASURE: {t} in {r} — no path from the "
              f"start room in the current graph")
    for t, r, pocket, entries, exits in cov["treasures_no_return"]:
        print(f"    !! ONE-WAY TREASURE: {t} in {r} — reachable, but no path "
              f"back to the start room, so it can never be banked.")
        print(f"       the pocket it sits in is {', '.join(pocket)}; every "
              f"recorded exit of every one of those rooms leads back inside "
              f"it.")
        print(f"       entered only by: "
              + "; ".join(f"{f} `{c}`" for f, c in entries))
        for room, ex in exits.items():
            print(f"         {room} exits: "
                  + (", ".join(f"`{c}` -> {t2}" for c, t2 in ex.items())
                     or "none recorded"))
        print(f"       THE MISSING ROW is the way OUT of this pocket. The "
              f"planner will not invent it; walk it and add it.")
    print()


# ===========================================================================
# THE REAL STARTING STATE — read, not assumed
# ===========================================================================
# A plan generated against a fresh-game assumption when the game is at turn
# 236 is worse than no plan. So `colossal_state.md` is the DEFAULT source of
# the starting state, `--fresh` is an explicit opt-out, and the individual
# flags override single fields on top of whichever base is used.
#
# Every pattern here asserts it matched. If the snapshot's shape changes this
# stops, rather than silently falling back to a fresh game — the exact
# failure that produced an "optimal" plan whose first `get gold` was
# impossible, and which the self-simulation could not catch because the
# simulation validates against the planner's own idea of the start.

LAMP_ALREADY_ON = False          # set from the snapshot in main()

STATE_PATTERNS = {
    # Accepts a MAZE room too. It only ever matched R\d+, so the first time
    # we actually stood in the maze the whole planner refused to start:
    # "colossal_state.md has no room I can read".
    # the room-id shape comes from the shared module, so the snapshot and
    # the map can never disagree about what a room id looks like
    # DESK is accepted as well as a cave room. The game can be PAUSED out of
    # the cave with the save intact (§0c), and then there is genuinely no
    # cave room to report. Added T0529, when a deliberate pause at ~50 lamp
    # made the planner refuse to read a perfectly correct snapshot. Planning
    # FROM the desk is still refused below — the point is to parse the state,
    # not to pretend the desk is a room you can route out of.
    "room": re.compile(rf"^\|\s*Room\s*\|\s*\**\s*({_MP.ROOM}|DESK)\b", re.M),
    "inventory": re.compile(r"^## Inventory\s*\n+\*\*(.+?)\*\*", re.M | re.S),
    "lamp": re.compile(r"^\|\s*Lamp\s*\|\s*\*{0,2}\s*(ON|OFF)\s*[—-]\s*~?"
                       r"(\d+)\s*turns?", re.M),
    "score": re.compile(r"^\|\s*Score\s*\|\s*\*\*(\d+)\s*/\s*(\d+)\*\*"
                        r"\s*at game turn\s*(\d+)", re.M),
}

# Gates the snapshot says are already open. OPTIONAL on purpose: an older
# snapshot without the row still parses, and then nothing is assumed done.
# Before this existed, gate state lived only in prose, so a re-plan after a
# completed leg tried to re-cross a bridge it had already built and the
# self-simulation refused the plan. The lamp bug in a second costume: state
# the planner cannot read is state the planner assumes.
# Gate parsing is NOT duplicated here. This file used to carry its own copy
# of the pattern, so when colossal_mapparse.py was made tolerant of a second
# backtick spelling, route.py silently kept the brittle one -- the same
# functional divergence that put a random-exit edge in a run-7 plan. Ask
# mapparse. (kept as a name for callers that still import it)


def read_state():
    """The live snapshot, as a dict. Raises rather than guessing."""
    try:
        text = STATE_FILE.read_text(encoding="utf-8")
    except OSError as exc:
        raise ParseError(f"cannot read {STATE_FILE.name}: {exc}. Pass --fresh "
                         f"to plan a new game deliberately; guessing the "
                         f"starting state is not an option.")
    got = {}
    for name, pat in STATE_PATTERNS.items():
        m = pat.search(text)
        if not m:
            raise ParseError(
                f"PARSE FAILED: {STATE_FILE.name} has no {name} I can read. "
                f"The snapshot's shape has changed. Refusing to fall back to "
                f"a fresh-game assumption — that is how an impossible plan "
                f"got written and called optimal.")
        got[name] = m
    inv = got["inventory"].group(1).replace("\n", " ")
    banked = []
    m = re.search(r"Banked:\s*([^.(]+)", inv)
    if m:
        banked = [b.strip() for b in m.group(1).split(",") if b.strip()]
    carried = [c.strip().split(" ")[0].lower()
               for c in inv.split("—")[0].split(",") if c.strip()]
    bottle = "water" if "water" in carried else (
        "oil" if "oil" in carried else "")
    has_lamp = "lamp" in carried
    has_bottle = "bottle" in carried
    carried = [c for c in carried
               if c not in ("lamp", "bottle", "water", "oil")]
    # THE AXE, AND THE SNAPSHOT IS THE ONLY SOURCE. Held if the Inventory
    # line names it; otherwise wherever a line of prose says it is lying;
    # otherwise unknown, and then there is no axe to route to. No default
    # room: the axe moves every time it is thrown, and a hardcoded location
    # is the same class of invention as a hardcoded reverse edge.
    if "axe" in carried:
        axe = "carried"
    else:
        m = AXE_FLOOR_RE.search(text)
        axe = (m.group(1) or m.group(2)) if m else ""
    # `axe` STAYS in `carried` when it is held, so that it shows up in the
    # reported starting state and `--have axe` round-trips. The line it uses
    # is counted from State.axe, not from `extra`.
    return {
        "axe": axe,
        # Possession, read rather than assumed. The planner used to strip
        # lamp and bottle here and hardcode them back in simulate(), which
        # made "we have no lamp" unrepresentable.
        "has_lamp": has_lamp,
        "has_bottle": has_bottle,
        "grate_open": "grate is locked" not in text.lower(),
        "gates_done": sorted(_MP.gates_done(text)),
        "source": STATE_FILE.name,
        "room": got["room"].group(1),
        "carried": carried,
        "bottle": bottle,
        "banked": banked,
        "banked_unknown": [b for b in banked if b not in TREASURE_ROOMS],
        "lamp_on": got["lamp"].group(1) == "ON",
        "lamp": int(got["lamp"].group(2)),
        "score": int(got["score"].group(1)),
        "score_total": int(got["score"].group(2)),
        "game_turn": int(got["score"].group(3)),
    }


# ===========================================================================
# THE FRONTIER — what is left to explore
# ===========================================================================

# "unexplored" appears in the map in two shapes: a backticked direction
# (``ne`` unexplored) and a plain English word ("West and up are UNEXPLORED",
# "n/s/u/d all unexplored"). Both are read, because missing the word form
# threw away most of the signal: it found 3 declared exits where the map
# actually names dozens.
DIR_WORDS = {"north": "n", "south": "s", "east": "e", "west": "w",
             "northeast": "ne", "northwest": "nw", "southeast": "se",
             "southwest": "sw", "up": "u", "down": "d", "upward": "u",
             "downward": "d", "n": "n", "s": "s", "e": "e", "w": "w",
             "ne": "ne", "nw": "nw", "se": "se", "sw": "sw", "u": "u",
             "d": "d"}
DECLARED_TICK_RE = re.compile(r"`([a-z]{1,2})`")
DECLARED_WORD_RE = re.compile(
    r"\b(north|south|east|west|northeast|northwest|southeast|southwest|"
    r"up|down|upward|downward)\b", re.I)


def declared_unexplored(text):
    """(room, dir) pairs the MAP ITSELF calls unexplored.

    Scanned line by line, with the room taken from the nearest `### Rxx`
    heading or `| **Rxx ...` table row above. This is prose, so it is a
    weaker signal than the connection table: it is used only to RANK probes
    and never to create an edge. It must find something — if the map stops
    saying "unexplored" in a shape this can read, that is a parser failure,
    not an explored cave.
    """
    out, cur = [], None
    for line in text.splitlines():
        h = HEAD_RE.match(line)
        if h:
            cur = h.group(1)
        t = TABLE_ROOM_RE.match(line)
        if t:
            cur = t.group(1)
        low = line.lower()
        if not cur or "unexplor" not in low:
            continue
        # Only the clause that actually says "unexplored" counts, not the
        # whole line: a room entry can describe walked exits and unexplored
        # ones in the same sentence.
        for clause in re.split(r"[.;|]", line):
            if "unexplor" not in clause.lower():
                continue
            found = [DIR_WORDS[d] for d in DECLARED_TICK_RE.findall(clause)
                     if d in DIR_WORDS]
            found += [DIR_WORDS[w.lower()]
                      for w in DECLARED_WORD_RE.findall(clause)]
            # "n/s/u/d all unexplored" — slash-separated single letters
            for run in re.findall(r"\b([nsewud](?:/[nsewud]){1,5})\b",
                                  clause):
                found += [DIR_WORDS[x] for x in run.split("/")]
            for d in found:
                if d in PROBE_DIRS and (cur, d) not in out:
                    out.append((cur, d))
    _require(out, "map-declared unexplored exits")
    return out


# The maze is NOT finished. Eight rooms of the all-different maze are mapped;
# the classic 350-point game has more, and the fresh-batteries vending machine
# sits in one we have never seen. Excluding the maze from the frontier by
# default is the right risk posture -- a wrong turn in there is expensive and
# the pirate lives nearby -- but it must be an OPT-OUT, not a wall, or the one
# sortie that could lift the lamp constraint can never even be planned.
INCLUDE_MAZE = False


def frontier(graph, declared):
    """Every untried direction from every known room.

    A probe is a (room, dir) with no recorded edge. Deliberately mechanical
    rather than prose-derived: it cannot miss a direction and cannot invent
    one, and a probe costs exactly one turn whether or not anything is behind
    it. Directions the map flags as unexplored score higher, because a
    recorded "there is a passage here" outranks a blind compass probe.
    """
    decl = set(declared)
    out = []
    for room in sorted(graph):
        if room in EXCLUDED_ROOMS or room in NO_PROBE_ROOMS:
            continue                  # R41 is a one-way drop: never probed
        if re.fullmatch(r"M[A-Z]|A[A-Z]\d*", room) and not INCLUDE_MAZE:
            continue                  # opt in with --maze; see INCLUDE_MAZE
        for d in PROBE_DIRS:
            if d in graph[room]:
                continue
            out.append({"room": room, "dir": d,
                        "declared": (room, d) in decl,
                        "value": 1 + (DECLARED_PROBE_BONUS
                                      if (room, d) in decl else 0)})
    return out


SOURCE_PROBE_BONUS = 3


def source_filter(probes):
    """Run 14 follow-up: blind probes are mostly wasted turns or, worse, real
    moves into known rooms that throw the plan off course (R87 `e` walks to
    R03). The game's own travel table says which directions can reach an
    unmapped location. Keep those (with a bonus), drop the ones it says go
    nowhere or only somewhere known, and leave rooms it cannot identify alone.
    If the source cannot be read, return the probes unchanged and say so."""
    try:
        import importlib.util as _u
        _s = _u.spec_from_file_location("colossal_source",
                                        str(HERE / "colossal_source.py"))
        _m = _u.module_from_spec(_s)
        _s.loader.exec_module(_m)
        verdicts = _m.probe_verdicts()
    except Exception as exc:                                  # noqa: BLE001
        print(f"    source filter OFF: {exc!r} — probing blind")
        return probes
    kept, dropped = [], 0
    for pr in probes:
        v = verdicts.get((pr["room"], pr["dir"]))
        if v is None:
            kept.append(pr)
        elif v[0] == "new":
            kept.append(dict(pr, value=pr["value"] + SOURCE_PROBE_BONUS,
                             source_new=v[1]))
        else:
            dropped += 1
    print(f"    source filter: {dropped} probe(s) dropped (source: nowhere new), "
          f"{sum(1 for p in kept if p.get('source_new'))} promoted "
          f"(source: an unmapped location); --blind to disable")
    return kept


def lamp_cost_needed(room, out_, back):
    """Does a sortie to `room` have to light the lamp at all?"""
    return room not in SURFACE_ROOMS or out_[1] or back[1]


def frontier_report(dists, probes, start, lamp_budget, st0=None):
    """Rank every frontier ROOM, and say which are affordable.

    The ranking is value / (1 + lamp turns for the round trip). Light is the
    binding resource (§12), so it is the denominator; the +1 keeps a
    zero-light surface site finite instead of infinitely attractive, and
    leaves it ranked on its raw value. Ties break on commands then room id.
    This table is the actionable part of an exploration plan: it shows what
    the frontier costs, including the sites the lamp cannot currently reach.
    """
    flags = {n: True for n in FLAG_NAMES}
    flags["gold"] = False
    flags["emerald"] = False   # a "holding" flag, like the gold
    flags["grate"] = True
    if st0 is not None:
        flags = dict(flags, **flags_of(st0))   # affordable means: in THIS game
    by_room = collections.defaultdict(list)
    for p in probes:
        by_room[p["room"]].append(p)
    rows = []
    slack = lamp_budget - LAMP_RESERVE
    for room, ps in by_room.items():
        out_ = dists.cost(flags, start, room)
        back = dists.cost(flags, room, HOME)
        if out_ is None or back is None:
            continue
        room_lamp = 0 if room in SURFACE_ROOMS else 1
        decl = [x["dir"] for x in ps if x["declared"]]
        fixed = out_[1] + back[1] + (
            LAMP_ON_COST if lamp_cost_needed(room, out_, back) else 0)
        # How many probes can this lamp actually pay for once the walk there
        # and back is covered? That, not the full wish list, is what the room
        # is worth today.
        can = len(ps) if not room_lamp else max(0, slack - fixed)
        can = min(can, len(ps))
        take = sorted(ps, key=lambda x: (-x["value"], x["dir"]))[:can]
        value = sum(x["value"] for x in take)
        lamp_cost = fixed + room_lamp * can
        rows.append({
            "room": room, "untried": sorted(x["dir"] for x in ps),
            "declared": sorted(decl), "value": value,
            "probes_affordable": can,
            "commands": out_[0] + back[0] + can,
            "lamp": lamp_cost,
            "affordable": can >= 1 and lamp_cost <= slack,
            "rank": value / (1 + lamp_cost),
        })
    rows.sort(key=lambda r: (-r["rank"], r["commands"], r["room"]))
    return rows


def explore_plan(dists, graph, probes, start, lamp_budget, budget,
                 st0=None):
    """A greedy, lamp-safe probing sortie. Returns (legs, probe_pairs).

    WHY GREEDY, AND WHY THAT IS NOT LAZINESS. The payoff of a probe is
    unknown by definition — if we knew what was behind it we would not need
    to send it. An exact optimiser over unknown payoffs would be false
    precision, so the rule is stated plainly instead of buried in a search:

      1. Rank rooms by probe value per command spent getting there and back,
         with map-declared exits worth DECLARED_PROBE_BONUS extra each.
      2. Take the best room; probe its untried directions, best first.
      3. Extend to the next best room while the command budget and the §12
         lamp reserve both still allow the travel, a probe, and the way home.
      4. Go home.

    Ties break on (value per command desc, command cost asc, room id), so
    the output is deterministic.
    """
    by_room = collections.defaultdict(list)
    for p in probes:
        by_room[p["room"]].append(p)
    flags = {n: True for n in FLAG_NAMES}
    flags["gold"] = False
    flags["emerald"] = False   # a "holding" flag, like the gold
    flags["grate"] = True
    # THE LAMP IS NOT ASSUMED. It used to be, along with every other world
    # flag, and on a FRESH game — where the lamp is still lying on the Well
    # House floor — that routed a sortie through `xyzzy` into the dark, and
    # the self-simulation then refused the entire plan. Same shape as every
    # other bug in this file set: a constant that encoded "what we had seen
    # so far" as "what can exist".
    #
    # Only the lamp is read from the state here. The remaining world flags
    # stay optimistic, which is a SEPARATE and still-open overstatement — a
    # sortie can be routed over the crystal bridge on a game where no bridge
    # exists. Narrowing them changes which frontier sites rank affordable, so
    # it deserves its own pass rather than being folded into a cost rework.
    if st0 is not None:
        # Closed run 14 (cycle 7): the optimistic flags routed a sortie OUT of
        # R19 on a game where the bird was never released, and the
        # self-simulation refused the plan. Every world flag now comes from
        # the starting state; a sortie can only use what this game has done.
        flags = dict(flags, **flags_of(st0))

    # Conservative by one turn for a pure-surface sortie, which is the right
    # direction to be wrong in about light.
    room_now, lamp_left, used = start, lamp_budget - LAMP_ON_COST, 0
    chosen, visited = [], set()

    while True:
        best = None
        for room in sorted(by_room):
            if room in visited:
                continue
            out_ = dists.cost(flags, room_now, room)
            back = dists.cost(flags, room, HOME)
            if out_ is None or back is None:
                continue
            dirs = sorted(by_room[room], key=lambda p: (-p["value"], p["dir"]))
            room_lamp = 0 if room in SURFACE_ROOMS else 1
            afford = budget - used - out_[0] - back[0]
            if room_lamp:
                # and the lamp has to pay for the walk there, each probe, and
                # the walk home, all above the reserve
                afford = min(afford, lamp_left - LAMP_RESERVE - out_[1]
                             - back[1])
            if afford < 1:
                continue
            dirs = dirs[:afford]
            value = sum(p["value"] for p in dirs)
            cmd_cost = out_[0] + len(dirs) + back[0]
            lamp_cost = out_[1] + room_lamp * len(dirs) + back[1]
            if lamp_left - lamp_cost < LAMP_RESERVE:
                continue
            key = (-(value / (1 + lamp_cost)), cmd_cost, room)
            if best is None or key < best[0]:
                best = (key, room, dirs, out_)
        if best is None:
            break
        _k, room, dirs, out_ = best
        chosen.append((room, [p["dir"] for p in dirs]))
        visited.add(room)
        lamp_left -= out_[1] + (0 if room in SURFACE_ROOMS else len(dirs))
        used += out_[0] + len(dirs)
        room_now = room
        back = dists.cost(flags, room_now, HOME)
        if back is None or lamp_left - back[1] < LAMP_RESERVE \
                or used + back[0] >= budget:
            break

    def walk(frm, to, why):
        cmds = dists.path(flags, frm, to)
        steps, r = [], frm
        for c in cmds or []:
            steps.append((c, r, graph[r][c]))
            r = graph[r][c]
        return {"kind": "travel", "why": why, "steps": steps} if steps else None

    legs, pairs, room_now = [], [], start
    for room, dirs in chosen:
        leg = walk(room_now, room, f"to {room} to probe {len(dirs)} untried "
                                   f"exit(s)")
        if leg:
            legs.append(leg)
        room_now = room
        legs.append({"kind": "probe", "room": room, "cmds": list(dirs),
                     "why": f"untried direction(s) from {room}, one turn each. "
                            f"A refusal costs the turn and proves the exit is "
                            f"not there; a room description means a NEW ROOM "
                            f"— stop, log it, re-plan"})
        pairs.extend((room, d) for d in dirs)
    leg = walk(room_now, HOME, "home")
    if leg:
        legs.append(leg)
    return legs, pairs


def flatten_explore(legs, start):
    """Like flatten(), but a probe does not move you in the model."""
    flat = []
    for leg in legs:
        if leg["kind"] == "travel":
            flat.extend(leg["steps"])
        else:
            for cmd in leg["cmds"]:
                flat.append((cmd, leg["room"], leg["room"]))
    need = [not (a in SURFACE_ROOMS and b in SURFACE_ROOMS)
            for _c, a, b in flat]
    # Seeded from the SNAPSHOT, same reason as flatten(): an explore sortie
    # re-planned mid-run usually starts with the lamp already lit, and
    # opening with `on` wastes a turn and over-counts the burn by one.
    out, lamp_on, i = [], bool(LAMP_ALREADY_ON), 0
    while i < len(flat):
        cmd, a, b = flat[i]
        if need[i] and not lamp_on:
            out.append(("on", a, a, "light the lamp BEFORE the transition"))
            lamp_on = True
        elif not need[i] and lamp_on:
            j = i
            while j < len(flat) and not need[j]:
                j += 1
            if j - i >= LAMP_OFF_WORTH_IT and not KEEP_LAMP_ON:
                out.append(("off", a, a,
                            f"surface stop of {j - i} commands — off/on costs "
                            f"2 and saves {j - i - 2} lamp turns"))
                lamp_on = False
        out.append((cmd, a, b, ""))
        i += 1
    if lamp_on and not KEEP_LAMP_ON:
        last = out[-1][2]
        out.append(("off", last, last, "home and done — stop the clock"))
    return out


# ===========================================================================
# EXPECTED RESULTS — turns, score, light, wall clock
# ===========================================================================

def score_projection(treasures):
    """(points, not_derivable, notes) for banking this set of treasures."""
    pts, unknown, notes = 0, [], []
    left = set(treasures)
    for pair, (value, why) in sorted(TREASURE_PAIRS.items()):
        if set(pair) <= left:
            pts += value
            left -= set(pair)
            notes.append(f"{' + '.join(pair)}: +{value} ({why})")
    for t in sorted(left):
        value, why = TREASURE_POINTS.get(t, (None, "not in the point table"))
        if value is None:
            unknown.append(t)
            notes.append(f"{t}: NOT DERIVABLE — {why}")
        else:
            pts += value
            notes.append(f"{t}: +{value} ({why})")
    return pts, unknown, notes


def wall_clock(commands):
    # round() because PER_TURN_DELAY_SECONDS may be fractional (it was changed
    # from 2 to 1.5 on request) and divmod then yields floats, which the "d"
    # format code below rejects. Found when the whole planner crashed at the
    # very last step, after a full solve, on a cosmetic string.
    secs = int(round(commands * PER_TURN_DELAY_SECONDS))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}h{m:02d}m{s:02d}s" if h else f"{m:d}m{s:02d}s"


# ===========================================================================
# THE SPEED-RUN FILE STANDARD — naming, meta block, three halves
# ===========================================================================
# `colossal_speedrun_workflow.md`  the STANDARD. Static, hand-edited, never
#                                  regenerated. The protocol, the cost model
#                                  and how to record an outcome live there
#                                  and nowhere else, so they cannot drift
#                                  between copies.
# `colossal_speedrun_<RUNID>.md`   one INSTANCE per generation, never
#                                  overwritten. Only what is specific to
#                                  that run, plus a pointer to the standard.
# `colossal_speedrun.md`           the INDEX over all instances. Not a plan.
#
# An instance has three halves: an immutable PLAN whose sha256 is stored in
# the meta block and re-checked on every later write, an EXECUTION RECORD
# that is empty when generated, and a POSTMORTEM. The authoritative copy of
# the record is JSON in an HTML comment at the top; the lower halves are
# re-rendered from it, so filling a record in is never a fragile table edit.

RUN_ID_RE = re.compile(r"^colossal_speedrun_(\d{8}T\d{6}Z)\.md$")
META_BEGIN = "<!-- SPEEDRUN-META"
META_END = "SPEEDRUN-META-END -->"
RECORD_BEGIN = "<!-- SPEEDRUN-RECORD-BEGIN -->"
SCHEMA = "colossal-speedrun/2"

# Learning: how a past execution record changes the next plan.
DROP_FAILED_EDGES = True            # a mismatched move is unusable, not cheap
FAILED_EDGE_PENALTY_TURNS = 25      # used only if DROP_FAILED_EDGES is False
# The dwarf allowance is derived from closed runs once there is enough
# evidence and NOT before. That floor is F3's lesson in colossal_variant.md:
# never invent a constant from a sample that has not shown the tail.
DWARF_MIN_SAMPLE = 5


def stamp_now(fixed=None):
    if fixed:
        return fixed
    utc = datetime.datetime.now(datetime.timezone.utc)
    loc = utc + datetime.timedelta(hours=-7)
    return (f"{loc.strftime('%Y-%m-%d %H:%M')} (UTC-07) / "
            f"{utc.strftime('%H:%M')}Z")


def run_id_now(fixed=None):
    if fixed:
        return fixed
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ")


def mark(row):
    if row["edge_verified"] is None:
        return "action"
    if row["edge_verified"]:
        return f"verified {row['edge_turn']}"
    return "**UNVERIFIED**"


def plan_markdown(meta, legs, trace, cov, learned):
    """The PLAN half of an instance file: this run and nothing generic.

    No divergence protocol, no cost-model tutorial, no assumption essay —
    all of that is in `colossal_speedrun_workflow.md` and is referenced, not
    copied. What is here is what differs between generations.
    """
    pr, st = meta["projected"], meta["starting_state"]
    L = []
    w = L.append
    w(f"## PLAN — `{meta['run_id']}`")
    w("")
    w("**Protocol, cost model and divergence procedure: "
      "`colossal_speedrun_workflow.md`.** Read it before sending anything "
      "out of this file. This half is generated and immutable; its sha256 is "
      "in the meta block above and is re-checked on every write to the "
      "record below.")
    w("")
    w("### Generation header")
    w("")
    w("| Field | Value |")
    w("|---|---|")
    w(f"| Run id | `{meta['run_id']}` |")
    if meta.get("leg"):
        w(f"| Sub-run | **leg {meta['leg']}** of a `--legs` plan; it starts "
          f"from the previous leg's end state, and the next leg from this one's"
          + (f". The whole chain (every leg's goal, turns and results): "
             f"`{meta['chain']}`" if meta.get("chain") else "") + " |")
    w(f"| Generated at | {meta['generated_at']} |")
    w(f"| Generated by | `{meta['generated_by']}` |")
    w(f"| Objective / mode | **{meta['mode']}** — {meta['mode_note']} |")
    if meta.get("also_reached_by"):
        w(f"| Same plan also produced by | "
          f"{', '.join(meta['also_reached_by'])} — these objectives do not "
          f"disagree here |")
    w(f"| Starting state from | {st['source']} |")
    w(f"| Start room | {st['room']} |")
    carried = ", ".join(st["carried"]) or "nothing beyond the lamp and bottle"
    w(f"| Carried at start | {carried} · bottle: {st['bottle'] or 'empty'} |")
    w(f"| Treasures already banked | {len(st['banked'])} — "
      f"{', '.join(st['banked']) or 'none'} |")
    w(f"| Lamp at start | {pr['lamp_budget']} turns, "
      f"{pr['lamp_budget'] - LAMP_RESERVE} spendable above the "
      f"{LAMP_RESERVE}-turn reserve |")
    w(f"| Score at start | {st['score']} / {st['score_total']} at game turn "
      f"{st['game_turn']} |")
    w(f"| Map | {cov['edges']} directed edges over {cov['rooms_in_graph']} "
      f"rooms: {cov['edges_verified']} verified, {cov['edges_unverified']} "
      f"unverified |")
    w(f"| Dwarf block allowance | {pr['dwarf_turns_each']} turn(s) per move "
      f"attempt touching {', '.join(HOSTILE_ROOMS)}, in or out"
      + (" (derived from closed runs)" if learned["dwarf_derived"]
         else " (the no-data prior)") + " |")
    w(f"| Axe | {pr.get('axe', 'unknown')} — {pr.get('axe_note', 'n/a')} |")
    w(f"| Send delay | {PER_TURN_DELAY_SECONDS}s per command, from "
      f"`PER_TURN_DELAY_SECONDS` in `colossal_route.py` |")
    w("")

    w("### Expected results")
    w("")
    w("| Expected | Value |")
    w("|---|---|")
    w(f"| Commands to send | **{pr['commands']}** |")
    w(f"| Projected game turns | **{pr['turns']}** — commands plus "
      f"{pr.get('hostile_attempts', pr['dwarf_entries'])} x "
      f"{pr['dwarf_turns_each']} dwarf block allowance, over "
      f"{pr.get('move_attempts', '?')} move attempts |")
    w(f"| Projected score | **{st['score']} -> "
      f"{st['score'] + pr['score_gain']}** of {st['score_total']}"
      + (f", plus an amount not derivable from the log for "
         f"{', '.join(pr['score_unknown'])}" if pr["score_unknown"] else "")
      + " |")
    w(f"| Lamp turns burned | **{pr['lamp_used']}** of {pr['lamp_budget']}, "
      f"leaving {pr['lamp_left']} against a reserve of {LAMP_RESERVE} |")
    margin = pr["lamp_left"] - LAMP_RESERVE
    w(f"| Light margin after the plan | **{margin}** turns above the reserve"
      + ("  — **ZERO MARGIN.** This plan spends every spendable turn of "
         "light. If anything diverges, you are walking home on the reserve "
         "itself." if margin <= 0 else "") + " |")
    w(f"| Expected wall clock | **{pr['wall_clock']}** at "
      f"{PER_TURN_DELAY_SECONDS}s per command |")
    w(f"| Steps over unverified edges | {pr['unverified_steps']} of "
      f"{pr['commands']} |")
    w(f"| Probes, outcome unknown by design | {pr['probes']} |")
    w("")
    if pr["score_notes"]:
        w("Score arithmetic, with the provenance of every value:")
        w("")
        for note in pr["score_notes"]:
            w(f"- {note}")
        w("")
    elif not trace:
        w("**This generation emits no commands, and that is the honest "
          "answer, not a failure.**")
        w("")
        if meta["mode"].startswith("explore"):
            w(f"No affordable probe exists. Every frontier site is either "
              f"out of lamp range — the round trip plus one probe would "
              f"break the {LAMP_RESERVE}-turn reserve — or has no untried "
              f"exit left. The frontier table below shows what each site "
              f"would cost. The constraint is light, not the search: with "
              f"{pr['lamp_budget']} turns in the lamp and "
              f"{pr['lamp_budget'] - LAMP_RESERVE} of them spendable, the "
              f"reachable frontier is empty.")
        else:
            w("Every treasure in the planner's LOCATED table is already "
              "banked according to the starting state above, so there is "
              "nothing for a collection objective to route to. The remaining "
              f"{pr['score_gap_unfound']} points of {st['score_total']} are "
              "carried by treasures that have never been observed in any "
              "room, and a treasure with no observed room is not routable — "
              "inventing a location for one would be the same error as "
              "inventing a reverse edge. Use `--explore` to go and find "
              "them.")
        w("")
    else:
        w("No treasure is banked by this plan, so the projected score gain "
          "is zero. An exploration run can only pay off by finding something "
          "that is not on the map yet; how much it would be worth is not "
          "knowable in advance.")
        w("")
    # ---- THE COST MODEL, with the provenance of every weight ------------
    # Required by the standard: a weight without a label is a guess wearing
    # the clothes of a measurement, so the label travels with the plan.
    w("### The cost model this plan was scored with, and where every weight "
      "came from")
    w("")
    w(f"{pr.get('cost_model', 'n/a')}")
    w("")
    w("Three labels, and every weight carries exactly one: **MEASURED** "
      "(with its n), **ASSUMED** (with the reasoning), **ARBITRARY** (said "
      "plainly). A model with ten tunable weights and no data behind them is "
      "*worse* than the three-term model it replaces, because it hides the "
      "guesswork behind apparent rigour.")
    w("")
    w("| Term | Count | Weight | Weighted | Provenance |")
    w("|---|---|---|---|---|")
    for row in pr.get("cost_provenance", []):
        i = TERMS.index(row["term"]) if row["term"] in TERMS else None
        cnt = (pr.get("cost_vector") or [None, None, None])[i] \
            if i is not None else None
        wv = ("—" if row["weight"] is None
              else f"{row['weight_in_commands']:g} cmd")
        wt = ("—" if row["weight"] is None or cnt is None
              else f"{row['weight'] * cnt / pr.get('cost_scale', 1000):.2f}")
        w(f"| `{row['term']}` | {'—' if cnt is None else cnt} | {wv} | {wt} | "
          f"**{row['label']}** — {row['why']} |")
    if pr.get("cost_weighted") is not None:
        w(f"| **TOTAL** | | | "
          f"**{pr['cost_weighted'] / pr.get('cost_scale', 1000):.2f}** | "
          f"command-equivalents |")
    w("")
    w(f"**Slack.** {pr.get('slack_text', 'n/a')}")
    w("")
    if pr.get("cost_pilot"):
        pl = pr["cost_pilot"]
        w(f"**How the slack was sized.** A plan cannot be built without "
          f"weights and the slack cannot be known without a plan, so the "
          f"planner solves once with slack-neutral weights and sizes the "
          f"need from that PILOT: {pl.get('commands', '?')} commands, "
          f"{pl.get('lamp_used', '?')} lamp turns, band "
          f"**{str(pl.get('band', '?')).upper()}**. "
          + ("The derived weights landed in a different band, so the whole "
             "plan was **re-solved** under them."
             if pr.get("cost_repassed") else
             "The derived weights landed in the same band, so the pilot "
             "plan stands.")
          + " At most one extra pass: iterating to a fixed point would make "
            "the output depend on the order the bands happened to be "
            "visited in, and determinism is worth more than the last few "
            "turns of precision.")
        w("")
    w("**Nothing above is a constraint.** Darkness without the lamp, the "
      "gates, the 7-line carry limit, the 25-turn lamp reserve and "
      "`drop axe` live in the graph and the transition generator, not in "
      "this table, because a large-but-finite penalty is always outweighable "
      "by a large enough prize — and that is a category error, not a tuning "
      "error. The weights here are deliberately small and finite.")
    w("")
    w("### Variables taken in and REPORTED rather than weighted")
    w("")
    w("Six variables were asked for; three are priced above and three are "
      "below. **Where there is no number, the term is reported instead of "
      "weighted.** That is the intended outcome, not a shortfall: an "
      "invented weight would make the model look more rigorous and be less "
      "honest.")
    w("")
    for name in sorted(pr.get("reported_terms", {})):
        d = pr["reported_terms"][name]
        nums = ", ".join(f"`{k}` = {v}" for k, v in sorted(d.items())
                         if k != "note")
        w(f"- **{name}** — {nums}")
        w(f"  - {d['note']}")
    w("")

    # ---- the dwarf model, and the exposure it implies --------------------
    w("### The dwarf model this plan was costed with")
    w("")
    w(f"{pr.get('dwarf_model', 'n/a')}")
    w("")
    w("**Read the sample sizes.** The block rate is a crude ratio of blocked "
      "moves to hostile-room entries and NOT a probability — the log never "
      "records a dwarf that let us past, so presence and blocking are folded "
      "together. The axe hit rate is "
      f"{AXE_KILLS_OBSERVED} kills in {AXE_THROWS_OBSERVED} throws "
      f"({100 * AXE_KILLS_OBSERVED // AXE_THROWS_OBSERVED}%), measured from "
      f"the move log by `colossal_dwarf_sim.py`: five throws still cannot "
      f"support a probability, so read it as an observed fraction and not as "
      f"a measured mechanic. The follow rate is "
      "UNKNOWN and is left that way; nothing here multiplies by it. §0e "
      "rules 1b and 1c hold the evidence.")
    w("")
    w("**What is not priced at all:** knives. Every exchange gives each dwarf "
      f"a free throw — about {pr.get('dwarf_knives_per_kill', '?')} per "
      "expected kill — and a knife costs no turn, so no term in the cost "
      "triple carries it. The model is silent about the risk of death rather "
      "than pricing it at zero by omission.")
    w("")
    if pr.get("dwarf_exposure"):
        w("### Dwarf exposure — the follower tax (§0e rule 1c)")
        w("")
        w("A follower is **not an event, it is a recurring tax**: it persists "
          "until it is removed and it costs a block chance on every move "
          "still to come, so the decision is about REMAINING EXPOSURE and not "
          "about the room you are standing in. New dwarves stack on top of "
          "the one already following, so fleeing does not reduce the count — "
          "it defers the cost and lets it grow.")
        w("")
        w("These rows are a **decision aid, not commands.** Whether a dwarf "
          "is actually there, and how many, is only knowable from the reply, "
          "so nothing below is emitted; the plan budgets for the blocks and "
          "the operator chooses between walking on, a magic word and the axe.")
        w("")
        w("| Step | Move attempt | Moves left | Walk on | Magic word | "
          "One kill | Verdict, 1 dwarf | Verdict, "
          f"{DWARF_PURSUERS_SEEN_MAX} dwarves |")
        w("|---|---|---|---|---|---|---|---|")
        for r in pr["dwarf_exposure"]:
            tele = ("—" if r["teleport_cost"] is None
                    else f"{r['teleport_cost']} (`{r['word']}`, "
                         f"{r['teleport']} moves away)")
            w(f"| {r['n']} | {r.get('where', r['room'])} | "
              f"{r['moves_left']} | "
              f"{r['walk_on']} | {tele} | {r['kill_cost']} | "
              f"**{r['verdict']}** | **{r['verdict_2']}** |")
        w("")
        w(f"`Walk on` is the follower tax over the moves left. `Magic word` "
          f"is the walk to the nearest `xyzzy`/`plugh` room plus one command, "
          f"and it clears EVERY pursuer — 3 times out of 3, which is why it "
          f"dominates a fight as soon as a second dwarf arrives. `One kill` "
          f"is {pr.get('dwarf_kill_turns', '?')} expected turns with the axe "
          f"already in hand and clears ONE dwarf. What to actually do: "
          f"`colossal_strategy.md` §2.")
    kx = pr.get("knife_exposure") or []
    w("")
    w("### Dwarf rule for this leg — from the source, not the log")
    w("")
    w("**One throw per planned move, never two in the same room; none "
      "before a magic word home; resend a blocked move; never escape.** "
      "Doctrine and evidence: `colossal_strategy.md` §2–§3.")
    w("")
    if kx and kx[0].get("kind") == "unavailable":
        w(f"Knife table unavailable: {kx[0]['detail']}")
    elif kx:
        w("Steps where a follower, IF one is on you, costs one extra turn and "
          "one knife per dwarf (nothing is emitted for these; re-send the "
          "move if blocked). **No risk on any of them until the game's first "
          "knife volley has happened** — check the log since `new adventure` "
          "for 'knife is thrown':")
        w("")
        w("| Step | Command | Move | Why |")
        w("|---|---|---|---|")
        for r in kx:
            why = {"backtrack": "backtrack: the follower blocks it",
                   "return": "return from a no-dwarf zone: the follower left "
                             "here is still standing in this room",
                   "stationary": "a motion turn that does not move you: "
                                 "each dwarf present throws"}[r["kind"]]
            w(f"| {r['n']} | `{r['cmd']}` | {r['where']} | {why} |")
    else:
        w("No step in this leg backtracks or stands still inside dwarf "
          "territory: a follower costs nothing but the knife risk of walking "
          "into an occupied room.")
    if pr.get("dwarf_exposure"):
        w("")
        w("The distance to a magic-word room is measured with **every gate "
          "open** — the convention the coverage report and the frontier table "
          "also use — so on a fresh game with the grate still locked it can "
          "understate the walk. The magic-word rooms themselves are derived "
          "from the graph, never listed in the code.")
        w("")
    if meta.get("frontier"):
        w("### Frontier, ranked by value per lamp turn")
        w("")
        w("Value is one point per untried direction, plus "
          f"{DECLARED_PROBE_BONUS} more for any direction the map itself "
          "calls unexplored. The denominator is the lamp cost of the round "
          "trip, because light is the binding resource (§12). `route cmds` "
          "counts travel and probes; the two lamp switches are extra. "
          "`affordable` means the round trip, with at least one probe, fits "
          "inside the lamp slack above the "
          f"{LAMP_RESERVE}-turn reserve. **The rows marked NO are the real "
          "limit on exploration right now: they are known frontier that this "
          "lamp cannot reach.**")
        w("")
        w("| room | untried | map-declared | route cmds | lamp | "
          "affordable |")
        w("|---|---|---|---|---|---|")
        for r in meta["frontier"]:
            w(f"| {r['room']} | {', '.join(r['untried'])} | "
              f"{', '.join(r['declared']) or '—'} | {r['commands']} | "
              f"{r['lamp']} | {'yes' if r['affordable'] else '**NO**'} |")
        w("")
    if pr["not_collected"]:
        w("Treasures NOT collected, and why:")
        w("")
        for line in pr["not_collected"]:
            w(f"- {line}")
        w("")
    if learned["notes"]:
        w("What this generation learned from past runs:")
        w("")
        for note in learned["notes"]:
            w(f"- {note}")
        w("")

    w("### The commands, in order")
    w("")
    w("Compare the real reply against `expect room` and `expect result` "
      "after EVERY command. `edge` is `verified <turn>` when the connection "
      "has been machine-checked against `colossal_moves.md` or proven by a "
      "recorded run, `UNVERIFIED` when it has only ever been written down, "
      "and `probe` when the step is a deliberate experiment whose outcome is "
      "unknown. On any mismatch: STOP, and follow the protocol in "
      "`colossal_speedrun_workflow.md`.")
    w("")
    if not trace:
        w("**This plan is empty: there are no commands to send.** That is the "
          "honest output for this objective and this starting state, not a "
          "failure. The reason is in the header above.")
        w("")
    else:
        w("| # | command | expect room | expect result | edge | turn | lamp | "
          "lines | bottle |")
        w("|---|---|---|---|---|---|---|---|---|")
        for r in trace:
            w(f"| {r['n']} | `{r['cmd']}` | {r['expect_room']} | "
              f"{r['expect_delta']} | {r['edge_mark']} | {r['turns']} | "
              f"{r['lamp_left']} | {r['lines']} | {r['bottle']} |")
        w("")

    # ---- PREREQUISITE CHECK (standard: "state the objective's entry price")
    w("### Prerequisite check")
    w("")
    w("What each objective of this plan costs to ENTER, before any walking: "
      "the errands, items and gates it depends on. A plan that cannot state "
      "this is not finished (`colossal_speedrun_workflow.md`, PREREQUISITE CHECK).")
    w("")
    wanted = meta.get("projected", {}).get("treasures", [])
    if wanted:
        w("| objective | where | entry price | how this plan pays it |")
        w("|---|---|---|---|")
        cmds_in_plan = [r["cmd"] for r in trace]
        for t in wanted:
            needs = list(TREASURE_NEEDS.get(t, ())) + list(TREASURE_ERRANDS.get(t, ()))
            price = ", ".join(dict.fromkeys(needs)) or "none beyond the route"
            pays = []
            for e in EXTRA_ERRANDS + BASE_ERRANDS:
                if e.name in needs:
                    for c in e.command.split("; "):
                        if c in cmds_in_plan:
                            pays.append(f"`{c}` #{cmds_in_plan.index(c) + 1}")
            w(f"| {t} | {TREASURE_ROOMS.get(t, '?')} | {price} | "
              f"{', '.join(pays) or 'already done in the starting state'} |")
        w("")
    else:
        w("No treasure objective (an exploration plan): the entry price is the "
          "lamp, on in the step table where the route goes underground.")
        w("")

    # ---- CARRY-LINE ACCOUNTING (standard: required, peak + a free line)
    w("### Carry-line accounting")
    w("")
    if trace:
        peak = max(trace, key=lambda r: r["lines"])
        pack = set()
        for r in trace[:trace.index(peak) + 1]:
            c = r["cmd"]
            if c.startswith("get "):
                pack.add(c[4:])
            elif c.startswith("drop "):
                pack.discard(c[5:])
            elif c in ("throw silver",):
                pack.discard("silver")
            elif c == "feed bear":
                pack.discard("food")
        free = CARRY_LIMIT - peak["lines"]
        w(f"Peak **{peak['lines']} of {CARRY_LIMIT} lines** at step "
          f"{peak['n']} (`{peak['cmd']}`); {free} line(s) free. Lines picked up "
          f"in this plan and still held at the peak: "
          f"{', '.join(sorted(pack)) or 'none'} (plus whatever the starting "
          f"state carried). Water or oil in the bottle is its own line.")
        if free < 1:
            w("")
            w("**No free line at the peak.** Nothing found on the way can be "
              "picked up there.")
    else:
        w("No steps, so no pack to account for.")
    w("")

    w("### Per-leg explanation")
    w("")
    if not legs:
        w("No legs: nothing to do.")
        w("")
    n = 0
    for leg in legs:
        n += 1
        if leg["kind"] == "travel":
            moves_ = " ".join(f"`{c}`" for c, _a, _b in leg["steps"])
            route = " -> ".join([leg["steps"][0][1]]
                                + [b for _c, _a, b in leg["steps"]])
            w(f"**Leg {n} — travel, {len(leg['steps'])} moves.** {leg['why']}")
            w("")
            w(f"- route: {route}")
            w(f"- commands: {moves_}")
            w("")
        else:
            cmds = " · ".join(f"`{c}`" for c in leg["cmds"])
            kind = "probe from" if leg["kind"] == "probe" else "act in"
            w(f"**Leg {n} — {kind} {leg['room']}.** {cmds}")
            w("")
            w(f"- why: {leg['why']}")
            w("")
    return L


def record_markdown(meta):
    ex, pm, pr = meta["execution"], meta["postmortem"], meta["projected"]
    L = []
    w = L.append
    w(RECORD_BEGIN)
    w("")
    w("## EXECUTION RECORD")
    w("")
    w(f"> Empty when generated. Fill it in with `--record "
      f"colossal_speedrun_{meta['run_id']}.md --step N --actual \"...\"`, and "
      f"close it with `--close`. Both tables below are re-rendered from the "
      f"meta block, so do not hand-edit them. The procedure is in "
      f"`colossal_speedrun_workflow.md`.")
    w("")
    w("| Field | Planned | Actual |")
    w("|---|---|---|")
    w(f"| Executed | — | {ex['status']} |")
    w(f"| Outcome | — | {ex['outcome'] or 'pending'} |")
    w(f"| Steps | {pr['commands']} | {ex['reached_step'] or 0} reached |")
    w(f"| Game turns | {pr['turns']} | "
      f"{ex['actual_turns'] if ex['actual_turns'] is not None else '—'} |")
    w(f"| Lamp turns used | {pr['lamp_used']} | "
      f"{ex['actual_lamp_used'] if ex['actual_lamp_used'] is not None else '—'}"
      f" |")
    w(f"| Score gained | {pr['score_gain']} | "
      f"{ex['score_gained'] if ex['score_gained'] is not None else '—'} |")
    w(f"| Treasures banked | {', '.join(pr['treasures']) or 'none'} | "
      f"{', '.join(ex['banked']) or 'none'} |")
    w(f"| New rooms found | "
      f"{'unknown by design' if pr['probes'] else '0 — not an exploration run'}"
      f" | {ex['new_rooms'] if ex['new_rooms'] is not None else '—'} |")
    w(f"| Move attempts touching a hostile room | {pr['dwarf_entries']} | "
      f"{ex['hostile_entries_seen'] if ex['hostile_entries_seen'] is not None else '—'}"
      f" |")
    w(f"| Turns spent on dwarf blocks | "
      f"{pr['dwarf_entries'] * pr['dwarf_turns_each']} | "
      f"{ex['dwarf_turns_spent'] if ex['dwarf_turns_spent'] is not None else '—'}"
      f" |")
    # The three counts the dwarf model cannot derive from anything already
    # recorded, and which --learn needs before it will derive a rate.
    w(f"| Axe throws / kills | — | "
      f"{ex.get('axe_throws') if ex.get('axe_throws') is not None else '—'}"
      f" / "
      f"{ex.get('axe_kills') if ex.get('axe_kills') is not None else '—'}"
      f" — pass `--axe-throws`/`--axe-kills` to `--close`; "
      f"{DWARF_MIN_SAMPLE} throws are needed before a rate is derived |")
    w(f"| Dwarf appearances / follows | — | "
      f"{ex.get('dwarf_appearances') if ex.get('dwarf_appearances') is not None else '—'}"
      f" / "
      f"{ex.get('dwarf_follows') if ex.get('dwarf_follows') is not None else '—'}"
      f" — the denominator the follow rate has never had |")
    w(f"| Abandoned because | — | {ex['abandoned_why'] or '—'} |")
    w(f"| Closed at | — | {ex['closed_at'] or 'not closed'} |")
    w("")
    done = [s for s in meta["steps"] if s["actual"] is not None]
    oks = sum(1 for s in done if s["match"] == "ok")
    bad = sum(1 for s in done if s["match"] == "mismatch")
    unj = sum(1 for s in done if s["match"] == "unjudged")
    w(f"**{len(done)} of {len(meta['steps'])} steps recorded — {oks} matched, "
      f"{bad} mismatched, {unj} unjudged.**")
    w("")
    if meta["steps"]:
        w("| # | command | expected | actual | match |")
        w("|---|---|---|---|---|")
        for s in meta["steps"]:
            flag = {"ok": "ok", "mismatch": "**MISMATCH**",
                    "unjudged": "unjudged", "not executed": "—"}[s["match"]]
            w(f"| {s['n']} | `{s['cmd']}` | {s['expect_room']} / "
              f"{s['expect_delta']} | {s['actual'] or '—'} | {flag} |")
        w("")
    else:
        w("No steps to record: this generation emitted no commands.")
        w("")
    w("### DISCOVERIES")
    w("")
    disc = meta.get("discoveries") or []
    if disc:
        for d in disc:
            w(f"- {d}")
    else:
        w("- none recorded. Add each with `--record FILE --step N --actual "
          "\"...\" --discovery \"R95 T1077: <verbatim text>\"` or on "
          "`--close`.")
    w("")
    w("## POSTMORTEM")
    w("")
    w("> The half that feeds the next generation. `--close` computes the "
      "derived facts; the three judgement sections are written by whoever "
      "closes the run out.")
    w("")
    w("### Derived facts")
    w("")
    if pm["derived"]:
        for line in pm["derived"]:
            w(f"- {line}")
    else:
        w("- none yet; close the run out to compute them.")
    w("")
    for key, title in (("right", "What the plan got right"),
                       ("wrong", "What the plan got wrong"),
                       ("changes", "What should change — map or cost model")):
        w(f"### {title}")
        w("")
        w(pm[key] or "_pending — fill this in when closing the run out._")
        w("")
    return L


def encode_meta(meta):
    return (f"{META_BEGIN}\n{json.dumps(meta, indent=1, sort_keys=True)}\n"
            f"{META_END}")


def decode_meta(text, path):
    i, j = text.find(META_BEGIN), text.find(META_END)
    if i < 0 or j < 0:
        raise ParseError(f"{pathlib.Path(path).name} has no SPEEDRUN-META "
                         f"block — not a speed-run file of this standard")
    meta = json.loads(text[i + len(META_BEGIN):j])
    if meta.get("schema") != SCHEMA:
        raise ParseError(f"{pathlib.Path(path).name}: schema "
                         f"{meta.get('schema')!r}, expected {SCHEMA!r}")
    return meta


def plan_half(text):
    j, k = text.find(META_END), text.find(RECORD_BEGIN)
    if j < 0 or k < 0:
        raise ParseError("not a speed-run file: no meta end or record marker")
    return text[j + len(META_END):k]


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compose(meta, plan_lines, stamp):
    head = [f"# Speed-run {meta['run_id']} — {meta['mode']} — GENERATED",
            "",
            f"**Last updated:** {stamp}",
            "",
            "> One generation. **The standard, the cost model and the "
            "divergence protocol live in `colossal_speedrun_workflow.md`;** "
            "the index of all generations is `colossal_speedrun.md`. This "
            "file holds the PLAN (immutable), an EXECUTION RECORD to fill in "
            "as it is used, and a POSTMORTEM.",
            "",
            encode_meta(meta),
            ""]
    return "\n".join(head + plan_lines + [""] + record_markdown(meta)) + "\n"


def rewrite_record(path, meta):
    """Rewrite the record and postmortem from the meta; PLAN untouched."""
    text = path.read_text(encoding="utf-8")
    old = decode_meta(text, path)
    body = plan_half(text)
    if sha(body) != old["plan_sha256"]:
        raise ParseError(
            f"{path.name}: the PLAN half no longer matches the sha256 in its "
            f"meta block — it has been hand-edited. Refusing to write a "
            f"record against a plan that changed under it.")
    meta["plan_sha256"] = old["plan_sha256"]
    stamp = stamp_now(None)
    head_end = text.find(META_BEGIN)
    head = re.sub(r"^\*\*Last updated:\*\* .*$", f"**Last updated:** {stamp}",
                  text[:head_end], count=1, flags=re.M)
    path.write_text(head + encode_meta(meta) + body
                    + "\n".join(record_markdown(meta)) + "\n",
                    encoding="utf-8")


# ---------------------------------------------------------------- the index

def load_plans():
    out = []
    for p in sorted(HERE.glob("colossal_speedrun_*.md")):
        if not RUN_ID_RE.match(p.name):
            continue                  # the standard file is not an instance
        try:
            out.append((p, decode_meta(p.read_text(encoding="utf-8"), p)))
        except (ParseError, ValueError) as exc:
            print(f"    skipping {p.name}: {exc}", file=sys.stderr)
    return out


def staleness(meta, live):
    """Is this generation still built on the state the game is in?

    A plan whose starting state no longer matches the snapshot is STALE, and
    the index has to say so. The one invalid plan this project produced was
    confident, self-validated and built on a starting state nobody had
    checked; the index is where that check belongs, because the index is what
    gets read when choosing what to execute.
    """
    if live is None:
        return "unknown"
    st = meta.get("starting_state") or {}
    if st.get("source", "").startswith("--fresh"):
        return "FRESH-GAME — not the current game"
    diffs = []
    if st.get("room") != live["room"]:
        diffs.append(f"room {st.get('room')}≠{live['room']}")
    if sorted(st.get("banked") or []) != sorted(live["banked"]):
        diffs.append("banked list differs")
    if st.get("lamp") != live["lamp"]:
        diffs.append(f"lamp {st.get('lamp')}≠{live['lamp']}")
    if st.get("score") != live["score"]:
        diffs.append(f"score {st.get('score')}≠{live['score']}")
    return "**STALE** — " + "; ".join(diffs) if diffs else "current"


CHAIN_EXEC_BEGIN = "<!-- CHAIN-EXECUTION:BEGIN (generated from the leg records by --index; do not edit) -->"
CHAIN_EXEC_END = "<!-- CHAIN-EXECUTION:END -->"


def refresh_chain_files():
    """Rewrite the EXECUTION block of every chain page from its legs' own
    records: when each leg was played (closed_at), its outcome, actual vs
    projected turns, banked, score gained, and chain totals so far."""
    for cf in sorted(HERE.glob("colossal_speedrun_*_chain.md")):
        text = cf.read_text(encoding="utf-8")
        legs = re.findall(r"^\| \*\*(\d+)\*\* \| [^|]* \| `(colossal_speedrun_\S+?\.md)`",
                          text, re.M)
        rows, tot = [], collections.Counter()
        for i, fn in legs:
            fp = HERE / fn
            ex, proj = {}, {}
            if fp.exists():
                try:
                    m = decode_meta(fp.read_text(encoding="utf-8"), fp)
                    ex, proj = m.get("execution") or {}, m.get("projected") or {}
                except (ParseError, ValueError):
                    pass
            status = ex.get("status") or "not started"
            closed = ex.get("closed_at") or "—"
            at = ex.get("actual_turns")
            pt = proj.get("turns") if isinstance(proj, dict) else None
            dash = lambda v: "—" if v in (None, "") else v
            rows.append(f"| {i} | `{fn}` | {status} | {dash(ex.get('outcome'))} | {closed} | "
                        f"{at if at is not None else '—'} | {pt if pt is not None else '—'} | "
                        f"{', '.join(ex.get('banked') or []) or '—'} | "
                        f"{dash(ex.get('score_gained'))} |")
            if at is not None:
                tot["turns"] += at
                tot["legs"] += 1
            tot["score"] += ex.get("score_gained") or 0
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
        block = "\n".join([
            CHAIN_EXEC_BEGIN, "", "## Execution — what actually happened",
            "", f"Refreshed {stamp} from each leg's own record.", "",
            "| Leg | Plan file | Status | Outcome | Closed at (UTC) | Actual turns | "
            "Projected turns | Banked | Score gained |",
            "|---|---|---|---|---|---|---|---|---|", *rows, "",
            f"Legs with a record: {tot['legs']} of {len(legs)}; actual turns so far "
            f"{tot['turns']}; score gained so far {tot['score']}.", "", CHAIN_EXEC_END])
        text = re.sub(r"^\*\*Last updated:\*\* .*$", f"**Last updated:** {stamp_now(None)}",
                      text, count=1, flags=re.M)
        if CHAIN_EXEC_BEGIN in text:
            text = (text.split(CHAIN_EXEC_BEGIN)[0] + block
                    + text.split(CHAIN_EXEC_END, 1)[1])
        else:
            text = text.rstrip("\n") + "\n\n" + block + "\n"
        cf.write_text(text, encoding="utf-8")


CHAIN_MANIFEST = HERE / "colossal_chain_manifest.md"


def final_score_of(t):
    """Projected FINAL score of a chain page: the fresh-game floor 36 (base 2,
    no deaths 30, not quitting 4) + the first dwarf 25 + the treasures the
    legs bank (source points) + the endgame leg's 71 when the page has one.
    Points not derivable from a page count 0."""
    m = re.search(r"score gained[^*]*\*\*\+(\d+)\*\*", t)
    gain = int(m.group(1)) if m else 0
    return 36 + 25 + gain + (71 if "## Leg E — the endgame" in t else 0)


def validate_chain(name, seeds=200):
    """Replay a chain's replay file in the real engine (colossal_replay.py)
    and write the result into the chain page; refresh the manifest."""
    import subprocess as _sp
    page = HERE / name
    rf = HERE / name.replace("_chain.md", "_replay.txt")
    if not page.exists() or not rf.exists():
        raise SystemExit(f"--validate-chain: need {name} and {rf.name}")
    r = _sp.run([sys.executable, "-I", str(HERE / "colossal_replay.py"),
                 str(rf), "--seeds", str(seeds)], capture_output=True, text=True)
    first = r.stdout.splitlines()[:3]
    m = re.search(r"350/350 in (\d+)", r.stdout)
    turns = re.search(r"turns at 350: \[([^\]]*)\]", r.stdout)
    tl = [int(x) for x in (turns.group(1).split(",") if turns and turns.group(1) else [])]
    dm = re.search(r"deaths: (\d+)/\d+; median turns at 350: (\S+)", r.stdout)
    summary = (f"{m.group(1) if m else '?'}/{seeds} seeds reach 350"
               + (f", in {min(tl)}–{max(tl)} turns (first 10 listed)" if tl else "")
               + (f"; {dm.group(1)}/{seeds} died; median {dm.group(2)} turns at 350"
                  if dm else ""))
    t = page.read_text(encoding="utf-8")
    t = re.sub(r"\n\*\*Engine check \([^\n]*\n(?:    [^\n]*\n)*", "\n", t)
    block = (f"\n**Engine check ({datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%MZ')}, "
             f"{seeds} seeds):** {summary}\n" + "".join(f"    {x}\n" for x in first))
    t = t.replace("## How to play it", block.lstrip("\n") + "\n## How to play it", 1)
    page.write_text(t, encoding="utf-8")
    write_chain_manifest()
    print(summary)
    return 0


def write_chain_manifest():
    """colossal_chain_manifest.md: every chain page on disk, one row each, so
    a run can be picked by its expected results. Regenerated by every index
    write; never edited by hand."""
    rows = []
    for cf in sorted(HERE.glob("colossal_speedrun_*_chain.md")):
        t = cf.read_text(encoding="utf-8")
        g = lambda pat, d="?": (re.search(pat, t, re.M) or [None, d])[1]
        cmd = g(r"^Generated by `colossal_route\.py ([^`]*)`")
        legs = re.findall(r"^\| \*\*(\d+)\*\* \| ([^|]*) \|", t, re.M)
        toll = "eggs" if "--toll eggs" in cmd else "silver"
        biggest = max((len(x[1].split(",")) for x in legs), default=0)
        ex = re.search(r"Legs with a record: (\d+) of (\d+); actual turns so far "
                       r"(\d+); score gained so far (\d+)", t)
        rows.append({
            "file": cf.name, "generated": g(r"^\*\*Generated:\*\* (.*)$"),
            "n": g(r"banks \*\*(\d+) treasures\*\*"),
            "turns": g(r"^- projected turns: \*\*(\d+)\*\*"),
            "cmds": g(r"^- commands: \*\*(\d+)\*\*"),
            "lamp": g(r"^- lamp burned: \*\*\d+\*\*, (\d+) left"),
            "score": g(r"score gained[^*]*\*\*(\+\d+)\*\*")
                     + ((" + not derivable: " + g(r"not-derivable points for ([^;]*);"))
                        if "not-derivable points for" in t else ""),
            "toll": toll, "biggest": biggest, "cmd": cmd,
            "legs": " / ".join(x[1].strip() for x in legs),
            "played": (f"{ex.group(1)} of {ex.group(2)} legs, {ex.group(3)} turns"
                       if ex and ex.group(1) != "0" else "not played"),
            "final": final_score_of(t),
            "engine": g(r"^\*\*Engine check \([^)]*\):\*\* (.*)$", "not run")})
    try:
        adopted = json.loads(LEG_GROUPS_FILE.read_text())
        adopted_legs = " / ".join(", ".join(x) for x in adopted["groups"])
    except (OSError, ValueError, KeyError):
        adopted, adopted_legs = None, None
    L = ["# Chain manifest — every generated full-game chain — GENERATED", "",
         f"**Last updated:** {stamp_now(None)}", "",
         "One row per chain page (`colossal_speedrun_<UTC>_chain.md`), so a run "
         "can be PICKED by its expected results. Regenerated by every index "
         "write (`colossal_route.py --index`, `--record`, `--close`); do not "
         "edit. Format of the pages: `colossal_file_formats.md` §3. Which to "
         "pick for which goal: `run_cycle_workflow.md`, THE FULL-GAME PLAN.", "",
         "Sorted BEST FIRST: highest projected final score, then fewest "
         "projected turns (`full_run_iterate_workflow.md`). The engine check "
         "is `colossal_route.py --validate-chain`: the whole chain replayed "
         "in the real game over random seeds.", "",
         "| Chain page | Generated (UTC) | Projected final score | Engine check | "
         "Treasures | Projected turns | Commands | Lamp left | Score gained | "
         "Toll | Largest leg | Legs | Played |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    def _engine_key(r):
        """Engine evidence beats projection (run 17 evaluation: a split-leg
        chain projected 350 in 309 turns but reached 350 on 0/200 seeds).
        0 = proven (some seed at 350; then the lowest engine turns), 1 = not
        run, 2 = run and never reached 350."""
        m = re.match(r"(\d+)/(\d+) seeds reach 350(?:, in (\d+)–(\d+) turns)?", r["engine"])
        if not m:
            return (1, 10**6)
        if int(m.group(1)) == 0:
            return (2, 10**6)
        return (0, int(m.group(3)))
    for r in sorted(rows, key=lambda r: (-r["final"], _engine_key(r),
                                         int(r["turns"]) if r["turns"].isdigit() else 10**6)):
        mark = (" **(current default)**" if adopted_legs and r["legs"] == adopted_legs
                and r["toll"] == adopted.get("toll", "silver") else "")
        L.append(f"| [`{r['file']}`]({r['file']}){mark} | {r['generated']} | "
                 f"**{r['final']}** | {r['engine']} | {r['n']} | "
                 f"**{r['turns']}** | {r['cmds']} | {r['lamp']} | {r['score']} | "
                 f"{r['toll']} | {r['biggest']} | {r['legs']} | {r['played']} |")
    L += ["", "## How to choose", "",
          "- **Fewest turns:** the top row. A largest leg over "
          f"{MAX_LEG_TREASURES} was planned with an explicit `--legs` (over "
          "the default cap).",
          "- **Most points:** the `eggs` toll banks the silver too (+12) at "
          "the cost of extra turns.",
          "- **Current default:** what `colossal_route.py --fresh` would "
          "generate now (the adopted `--leg-review` grouping).",
          "- **Played default (user, 2026-12-07 05:26Z):** `RAtweaked_chain.md` "
          "(RAplus + 3 shorter leg-2 paths and the loop bait; live run 26 = "
          "247; not a planner page, so not in this table); previous default: "
          "`RAplus_chain.md`; 2nd best: M3tweaked = `…011559Z`. Source of truth: "
          "`colossal_strategy.md` §1.",
          "- A chain generated before a map or planner change may be stale: "
          "regenerate it with the command below before playing it.", "",
          "## Regenerate", ""]
    for r in rows:
        import shlex
        L.append(f"- `{r['file']}`: `python3 -I colossal_route.py "
                 f"{' '.join(shlex.quote(x) for x in shlex.split(r['cmd']))}`")
    CHAIN_MANIFEST.write_text("\n".join(L) + "\n", encoding="utf-8")


def write_index(plans):
    stamp = stamp_now(None)
    try:
        live = read_state()
    except ParseError:
        live = None
    L = ["# Speed-run index — NOT A PLAN",
         "",
         f"**Last updated:** {stamp}",
         "",
         "**This file is an INDEX. Do not send commands out of it.** It lists",
         "every generation on disk with its key stats and what happened when",
         "it was used. The plans themselves are `colossal_speedrun_<UTC>.md`,",
         "one per generation, never overwritten. The standard they follow —",
         "and the divergence protocol to read before executing one — is",
         "`colossal_speedrun_workflow.md`.",
         "",
         "**`built on` is the column to read first.** It compares the state a",
         "generation was computed from against `colossal_state.md` as it is",
         "now. `current` means the plan is still about this game. Anything",
         "else means regenerate instead of executing it — a plan built on a",
         "state the game has left is wrong however confident it looks, and",
         "its own self-simulation will still say PASSED.",
         ""]
    if not plans:
        L += ["No generations on disk. Run `python3 -I colossal_route.py`.",
              ""]
    else:
        newest = plans[-1]
        L += [f"**Newest:** `{newest[0].name}` — {newest[1]['mode']}, "
              f"{newest[1]['projected']['commands']} commands, "
              f"{newest[1]['projected']['turns']} projected turns.",
              "",
              "| Run id | file | mode | built on | cmds | turns | lamp | "
              "score | unverified | probes | status | how it went |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for p, m in reversed(plans):
            pr, ex = m["projected"], m["execution"]
            went = ex["outcome"] or (f"recorded to step {ex['reached_step']}"
                                     if ex["reached_step"] else "not executed")
            if ex["outcome"] and ex["actual_turns"] is not None:
                went += f", {ex['actual_turns']} turns actual"
            gain = f"+{pr['score_gain']}"
            if pr["score_unknown"]:
                gain += " +?"
            mode_cell = m["mode"]
            if m.get("also_reached_by"):
                mode_cell += " (= " + ", ".join(m["also_reached_by"]) + ")"
            L.append(f"| `{m['run_id']}` | [{p.name}]({p.name}) | "
                     f"{mode_cell} | {staleness(m, live)} | "
                     f"{pr['commands']} | {pr['turns']} | "
                     f"{pr['lamp_used']} | {gain} | {pr['unverified_steps']} "
                     f"| {pr['probes']} | {ex['status']} | {went} |")
        L += ["",
              "## Choosing between them",
              "",
              "Two generations of the same `mode` differ only by the map and",
              "the learning available when each was made, so the newest of a",
              "mode is the current one. Different modes are genuinely",
              "different trade-offs — fewest commands, least lamp, fewest",
              "unverified steps, most new ground — and which is right depends",
              "on the scarcest resource at the time. It is usually light.",
              "",
              "If you execute an older generation deliberately, say why in",
              "its postmortem.",
              ""]
    INDEX_FILE.write_text("\n".join(L) + "\n", encoding="utf-8")
    refresh_chain_files()     # every chain page follows its legs' records
    write_chain_manifest()    # and the manifest follows the chain pages


# ---------------------------------------------------------------- learning

def learn(plans):
    proven, failed, notes = {}, {}, []
    dwarf_turns = dwarf_entries = closed = 0
    for _p, m in plans:
        rid = m["run_id"]
        for s in m["steps"]:
            if not s.get("edge"):
                continue
            key = (s["edge"][0], s["edge"][1])
            if s["match"] == "ok":
                proven.setdefault(key, rid)
            elif s["match"] == "mismatch":
                failed[key] = rid
        ex = m["execution"]
        if ex["outcome"]:
            closed += 1
            if (ex["dwarf_turns_spent"] is not None
                    and ex["hostile_entries_seen"] is not None):
                dwarf_turns += ex["dwarf_turns_spent"]
                dwarf_entries += ex["hostile_entries_seen"]

    # THE BLOCK RATE. Derived as observed block turns over observed
    # hostile-room entries, which is a ratio and NOT a probability: the log
    # never records "a dwarf was there and let me past", so presence and
    # blocking stay folded together. It is expressed as the exact fraction
    # (turns, entries) rather than a rounded constant, so the ceiling is taken
    # once, at the point of use, instead of twice.
    model_kw, derived = {}, False
    if dwarf_entries >= DWARF_MIN_SAMPLE:
        derived = True
        model_kw = {"rate": (dwarf_turns, dwarf_entries),
                    "retries": DWARF_BLOCK_RETRIES_OBSERVED,
                    "sample": (dwarf_turns, dwarf_entries),
                    "derived": True,
                    "provenance": (f"{dwarf_turns} block turns over "
                                   f"{dwarf_entries} observed hostile-room "
                                   f"entries across {closed} closed run(s)")}
        dwarf_model = DwarfModel(**model_kw)
        notes.append(f"dwarf BLOCK ALLOWANCE DERIVED as "
                     f"{dwarf_model.attempt_turns()} turn(s) per hostile "
                     f"move attempt, from the ratio {dwarf_turns}/"
                     f"{dwarf_entries} ({dwarf_turns} block turns over "
                     f"{dwarf_entries} observed entries across {closed} "
                     f"closed run(s)) times "
                     f"{DWARF_BLOCK_RETRIES_OBSERVED} observed retry per "
                     f"block. It is a CRUDE RATIO, not a probability: the "
                     f"log cannot separate a dwarf being present from a move "
                     f"being blocked. The no-data prior is "
                     f"{DWARF_PENALTY_TURNS}")
    elif dwarf_entries:
        dwarf_model = DwarfModel()
        notes.append(f"dwarf block allowance left at the no-data prior "
                     f"{DWARF_PENALTY_TURNS}: only {dwarf_entries} observed "
                     f"entries into hostile rooms, under the "
                     f"{DWARF_MIN_SAMPLE} required. Closing a constant on a "
                     f"sample that has never shown the tail is the F3 error")
    else:
        dwarf_model = DwarfModel()

    # THE AXE HIT RATE and THE FOLLOW RATE. Both are derived here the moment
    # a closed run records them, and until then they stay at the hand-entered
    # observation with its sample size attached. There is no field for either
    # in any archived record yet, so the `.get()` is the whole point: an old
    # file must keep loading.
    throws = sum(m["execution"].get("axe_throws") or 0 for _p, m in plans)
    kills = sum(m["execution"].get("axe_kills") or 0 for _p, m in plans)
    if kills > 0 and throws >= DWARF_MIN_SAMPLE:
        dwarf_model = DwarfModel(throws=throws, kills=kills,
                                 throws_derived=True,
                                 **{k: v for k, v in model_kw.items()})
        notes.append(f"axe hit rate DERIVED as {kills} kill(s) in {throws} "
                     f"recorded throws, so one expected kill costs "
                     f"{dwarf_model.kill_turns()} turns. The log-measured "
                     f"observation is {AXE_KILLS_OBSERVED} in "
                     f"{AXE_THROWS_OBSERVED}")
    elif throws:
        notes.append(f"axe hit rate left at the observed "
                     f"{AXE_KILLS_OBSERVED} kills in "
                     f"{AXE_THROWS_OBSERVED} throws measured from the move "
                     f"log by colossal_dwarf_sim.py: only {throws} throw(s) "
                     f"recorded in CLOSED runs, under the "
                     f"{DWARF_MIN_SAMPLE} required. Five samples cannot "
                     f"support a probability and none is claimed")

    follows = sum(m["execution"].get("dwarf_follows") or 0 for _p, m in plans)
    appear = sum(m["execution"].get("dwarf_appearances") or 0
                 for _p, m in plans)
    if appear >= DWARF_MIN_SAMPLE and follows <= appear:
        dwarf_model.follow_rate = (follows, appear)
        dwarf_model.follow_sample = (follows, appear)
        notes.append(f"dwarf FOLLOW RATE derived as {follows}/{appear} from "
                     f"closed runs. It is reported, not routed on: nothing "
                     f"in the cost model multiplies by it yet")
    elif appear:
        notes.append(f"dwarf follow rate still UNKNOWN: {appear} appearance(s)"
                     f" recorded, under the {DWARF_MIN_SAMPLE} required. One "
                     f"follower was tracked over seven rooms and nobody "
                     f"counted the dwarves that stayed put, so there is no "
                     f"denominator and the model will not guess one")
    dwarf = dwarf_model
    if proven:
        notes.append(f"{len(proven)} edge(s) upgraded to verified by a "
                     f"recorded, matched step: "
                     + ", ".join(f"{r} `{c}` (run {v})"
                                 for (r, c), v in sorted(proven.items())))
    if failed:
        notes.append(f"{len(failed)} edge(s) "
                     + ("REMOVED from routing" if DROP_FAILED_EDGES
                        else f"penalised {FAILED_EDGE_PENALTY_TURNS} turns")
                     + " after a recorded step over them mismatched: "
                     + ", ".join(f"{r} `{c}` (run {v})"
                                 for (r, c), v in sorted(failed.items()))
                     + ". The map still claims they exist; that contradiction "
                       "is for a human to settle (§10)")
    return {"proven": proven, "failed": failed, "dwarf": dwarf,
            "dwarf_derived": derived, "notes": notes, "closed_runs": closed}


def apply_learning(graph, prov, learned):
    removed = []
    for (room, cmd), rid in sorted(learned["proven"].items()):
        p = prov.get((room, cmd))
        if p and not p["verified"]:
            p["verified"], p["turn"] = True, f"run {rid}"
    for (room, cmd), rid in sorted(learned["failed"].items()):
        if DROP_FAILED_EDGES and graph.get(room, {}).pop(cmd, None):
            prov.pop((room, cmd), None)
            removed.append(f"{room} `{cmd}`  (MISMATCHED in run {rid})")
    return removed


# ===========================================================================
# RECORDING COMMANDS
# ===========================================================================

def resolve_plan(name):
    p = pathlib.Path(name)
    if not p.is_absolute():
        p = HERE / p.name
    if not p.exists():
        raise SystemExit(f"no such speed-run file: {p}")
    return p


def cmd_record(args):
    path = resolve_plan(args.record)
    meta = decode_meta(path.read_text(encoding="utf-8"), path)
    steps = meta["steps"]
    if not steps:
        raise SystemExit(f"{path.name} has no steps to record against")
    if not 1 <= args.step <= len(steps):
        raise SystemExit(f"--step must be 1..{len(steps)}")
    s = steps[args.step - 1]
    s["actual"] = args.actual.replace("|", "/").replace("\n", " ").strip()
    if args.match:
        s["match"] = args.match
    else:
        # Mechanical, documented first pass: the step matched if the room it
        # should have left us in is named in the reply. Game text is free
        # form, so anything this cannot settle is `unjudged`, never guessed.
        s["match"] = ("ok" if s["expect_room"].lower() in s["actual"].lower()
                      else "unjudged")
    if getattr(args, "discovery", None):
        meta.setdefault("discoveries", []).extend(args.discovery)
    meta["execution"]["status"] = "in progress"
    meta["execution"]["reached_step"] = max(
        meta["execution"]["reached_step"] or 0, args.step)
    rewrite_record(path, meta)
    print(f"{path.name}: step {args.step} (`{s['cmd']}`) recorded as "
          f"{s['match']}")
    if s["match"] == "unjudged":
        print(f"    {s['expect_room']} is not named in that reply, so the "
              f"match could not be settled mechanically. Re-run with "
              f"--match ok or --match mismatch once you have read it.")
    if s["match"] == "mismatch":
        print("    STOP — do not send the next command. Run `check stats` and "
              "re-plan from what it reports.")
    write_index(load_plans())
    return 0


def cmd_close(args):
    path = resolve_plan(args.close)
    meta = decode_meta(path.read_text(encoding="utf-8"), path)
    ex, pr = meta["execution"], meta["projected"]
    ex["status"] = "executed"
    ex["outcome"] = args.outcome
    ex["closed_at"] = run_id_now(None)
    for field, val in (("reached_step", args.reached),
                       ("actual_turns", args.actual_turns),
                       ("actual_lamp_used", args.actual_lamp),
                       ("dwarf_turns_spent", args.dwarf_turns),
                       ("hostile_entries_seen", args.hostile_entries),
                       # The three new counts the dwarf model needs and
                       # cannot derive from anything already recorded. They
                       # are optional: an old record simply has none of them
                       # and the rates stay at their observed fractions.
                       ("axe_throws", args.axe_throws),
                       ("axe_kills", args.axe_kills),
                       ("dwarf_appearances", args.dwarf_appearances),
                       ("dwarf_follows", args.dwarf_follows),
                       ("score_gained", args.score_gained),
                       ("new_rooms", args.new_rooms)):
        if val is not None:
            ex[field] = val
    if getattr(args, "discovery", None):
        meta.setdefault("discoveries", []).extend(args.discovery)
    if args.why:
        ex["abandoned_why"] = args.why
    if args.banked is not None:
        ex["banked"] = sorted({b.strip() for b in args.banked.split(",")
                               if b.strip()})
    elif not ex.get("banked"):
        # Derive it: a recorded, matched `drop <treasure>` in the Well House
        # banks that treasure (run 16: every --close without --banked
        # reported the leg's treasures as "planned but not banked").
        ex["banked"] = sorted({
            s["cmd"].split()[1] for s in meta["steps"]
            if s.get("actual") is not None and s.get("match") == "ok"
            and str(s.get("cmd", "")).startswith("drop ")
            and len(s["cmd"].split()) == 2
            and s["cmd"].split()[1] in TREASURE_ROOMS
            and s.get("expect_room") == HOME})

    derived = []
    done = [s for s in meta["steps"] if s["actual"] is not None]
    oks = [s for s in done if s["match"] == "ok"]
    bad = [s for s in done if s["match"] == "mismatch"]
    derived.append(f"{len(done)} of {len(meta['steps'])} steps recorded; "
                   f"{len(oks)} matched, {len(bad)} mismatched")
    for label, actual, projected in (
            ("turns", ex["actual_turns"], pr["turns"]),
            ("lamp", ex["actual_lamp_used"], pr["lamp_used"]),
            ("score gain", ex["score_gained"], pr["score_gain"])):
        if actual is not None:
            derived.append(f"{label}: {actual} actual against {projected} "
                           f"projected ({actual - projected:+d})")
    if ex["dwarf_turns_spent"] is not None and ex["hostile_entries_seen"]:
        per = ex["dwarf_turns_spent"] / ex["hostile_entries_seen"]
        derived.append(f"dwarves: {ex['dwarf_turns_spent']} turns over "
                       f"{ex['hostile_entries_seen']} entries = {per:.2f} per "
                       f"entry, against an allowance of "
                       f"{pr['dwarf_turns_each']}")
    if ex.get("axe_throws"):
        derived.append(f"axe: {ex.get('axe_kills') or 0} kill(s) in "
                       f"{ex['axe_throws']} throw(s) = "
                       f"{(ex.get('axe_kills') or 0) / ex['axe_throws']:.2f} "
                       f"hit rate. {DWARF_MIN_SAMPLE} throws are needed "
                       f"before --learn will derive from it")
    if ex.get("dwarf_appearances"):
        derived.append(f"dwarves: {ex.get('dwarf_follows') or 0} of "
                       f"{ex['dwarf_appearances']} appearance(s) followed. "
                       f"This is the denominator the follow rate has never "
                       f"had")
    if ex["new_rooms"] is not None and pr["probes"]:
        derived.append(f"exploration: {ex['new_rooms']} new room(s) from "
                       f"{pr['probes']} probe(s)")
    proven = sorted({(s["edge"][0], s["edge"][1]) for s in oks if s["edge"]})
    if proven:
        derived.append("edges proven by this run: "
                       + ", ".join(f"{r} `{c}`" for r, c in proven))
    broke = sorted({(s["edge"][0], s["edge"][1]) for s in bad if s["edge"]})
    if broke:
        derived.append("edges this run contradicts: "
                       + ", ".join(f"{r} `{c}`" for r, c in broke)
                       + " — settle each against the map by hand (§10)")
    missed = sorted(set(pr["treasures"]) - set(ex["banked"]))
    if missed:
        derived.append("planned but not banked: " + ", ".join(missed))
    meta["postmortem"]["derived"] = derived
    for key, text in (("right", args.right), ("wrong", args.wrong),
                      ("changes", args.changes)):
        if text:
            meta["postmortem"][key] = text
    rewrite_record(path, meta)
    print(f"{path.name}: closed as {args.outcome}")
    for line in derived:
        print(f"    {line}")
    blanks = [k for k in ("right", "wrong", "changes")
              if not meta["postmortem"][k]]
    if blanks:
        print(f"    POSTMORTEM still blank: {', '.join(blanks)} — pass "
              f"--right/--wrong/--changes. That half is what feeds the next "
              f"plan.")
    write_index(load_plans())
    return 0


def cmd_learn():
    plans = load_plans()
    learned = learn(plans)
    print(f"=== LEARNED FROM {len(plans)} generation(s), "
          f"{learned['closed_runs']} closed ===")
    if not learned["notes"]:
        print(f"  nothing yet: no recorded step, no closed run. The next plan "
              f"uses the map alone and the no-data dwarf prior of "
              f"{DWARF_PENALTY_TURNS} turns per hostile move attempt.")
    for note in learned["notes"]:
        print(f"  - {note}")
    print()
    print("=== THE COST MODEL AS IT STANDS — every weight with its "
          "provenance ===")
    print(f"  {len(TERMS)} weighted terms, {len(REPORTED_TERMS)} reported "
          f"and deliberately unweighted.")
    print(f"  Weights are integers in milli-commands; one command = "
          f"{COST_SCALE}.")
    print()
    print(f"  {'term':<10} {'weight':>10}  provenance")
    for t, w, lab, _why in CostModel().rows():
        ws = "—" if w is None else f"{w / COST_SCALE:g} cmd"
        print(f"  {t:<10} {ws:>10}  {lab}")
    print()
    for t, w, lab, why in CostModel().rows():
        print(f"  {t} [{lab}]")
        for line in textwrap.wrap(why, 74):
            print(f"      {line}")
    print()
    print("  REPORTED AND NOT WEIGHTED — the discipline, not a shortfall:")
    for name in sorted(REPORTED_TERMS):
        print(f"  {name}")
        for line in textwrap.wrap(REPORTED_TERMS[name], 74):
            print(f"      {line}")
    print()
    print("  The LAMP weight shown above is the slack-neutral one. At "
          "generation time it is")
    print("  re-derived from slack = available light / light the pilot plan "
          "needed, and the")
    print("  band it lands in is printed in the plan. The band edges and the "
          "tight weight are")
    print("  ARBITRARY and labelled as such; only the DIRECTION is measured.")
    print()
    print("=== THE DWARF COST MODEL AS IT STANDS ===")
    print(f"  {learned['dwarf'].describe()}")
    print()
    print("  NOT derived and NOT invented: the follow probability, the block "
          "probability per move,")
    print("  and whether either depends on the room. Two legs and three "
          "throws cannot support any")
    print("  of them, so they stay named constants with their sample size "
          "attached (§0e rule 1c).")
    print()
    print("How a record changes the next generation:")
    print("  matched move step -> that edge becomes `verified run <id>` and "
          "costs 0 in the risk term")
    print("  mismatched move   -> "
          + ("that edge is removed from routing entirely"
             if DROP_FAILED_EDGES
             else f"that edge costs {FAILED_EDGE_PENALTY_TURNS} extra turns"))
    print(f"  closed runs       -> the dwarf BLOCK allowance, once "
          f"{DWARF_MIN_SAMPLE} hostile-room entries have been observed;")
    print(f"                       the AXE HIT RATE, once {DWARF_MIN_SAMPLE} "
          f"throws have been recorded with --axe-throws/--axe-kills;")
    print(f"                       the FOLLOW RATE, once {DWARF_MIN_SAMPLE} "
          f"appearances have been recorded with")
    print("                       --dwarf-appearances/--dwarf-follows. Until "
          "then each stays at its observed")
    print("                       fraction or at UNKNOWN, with the sample "
          "size printed beside it.")
    print("  the map           -> NOT touched. New connections are written by "
          "hand from observed play (§10). The planner never edits the map.")
    return 0


# ===========================================================================
# MAIN
# ===========================================================================

FRESH_STATE = {
    "source": "--fresh (a NEW game, not the live snapshot)",
    "room": START_ROOM, "carried": [], "bottle": "", "banked": [],
    "banked_unknown": [], "lamp_on": False, "lamp": DEFAULT_LAMP_BUDGET,
    "score": 0, "score_total": SCORE_TOTAL, "game_turn": 0,
    # A fresh game starts at End of Road holding nothing, with all four
    # items back on the Well House floor and the grate re-locked.
    "has_lamp": False, "has_bottle": False, "grate_open": False,
    # No axe exists in a new game until a dwarf throws one and misses, which
    # is an unpredictable event, so a fresh plan has no axe to route to.
    "axe": "",
}


def build_start(args, base):
    """The starting State: the live snapshot, overridden field by field."""
    have = ([h.strip() for h in args.have.split(",") if h.strip()]
            if args.have is not None else list(base["carried"]))
    banked = ([b.strip() for b in args.banked.split(",") if b.strip()]
              if args.banked is not None else list(base["banked"]))
    done = {d.strip() for d in args.done.split(",") if d.strip()} \
        if args.done else set()
    start = args.start or base["room"]
    bottle = base["bottle"] if args.bottle is None else (
        "" if args.bottle == "empty" else args.bottle)

    bad = [d for d in done if d not in ERRAND_NAMES]
    if bad:
        raise SystemExit(f"--done: unknown errand(s) {', '.join(sorted(bad))}; "
                         f"known: {', '.join(ERRAND_NAMES)}")
    # A treasure can be banked that this planner has never heard of — that
    # is the expected outcome of exploration, and it must not be fatal. It is
    # dropped from the planner's set (there is nothing to route for something
    # already in the Well House) and reported, so the next thing anyone does
    # is add it to TREASURE_ROOMS with its observed room.
    outside = sorted(b for b in banked if b not in TREASURE_ROOMS)
    banked = [b for b in banked if b in TREASURE_ROOMS]

    held = frozenset(h for h in have if h in TREASURE_ROOMS)
    done |= set(held) | set(banked)
    if "plant2" in done:
        done.add("plant1")
    if "release" in done:
        done.add("bird")
    if "bird" in done:
        done.add("cage")
    if "wave" in done:
        done.add("rod")

    cage = "carried" if "cage" in have else ("gone" if "cage" in done
                                             else "R07")
    bird = ("carried" if "bird" in have else
            "released" if "release" in done else
            "R10" if "bird" not in done else "carried")
    rod = ("carried" if "rod" in have else
           "gone" if "wave" in done else
           "R08" if "rod" not in done else "gone")
    keys = "keys" in have
    # The axe: held if --have/the snapshot's Inventory names it, else
    # wherever the snapshot says it is lying, else unknown. It is no longer
    # part of `extra`, which is what made it an anonymous inventory line the
    # cost model could not see.
    axe = "carried" if "axe" in have else (base.get("axe") or "")
    counted = set(held) | {"lamp", "bottle", "cage", "bird", "rod", "keys",
                           "water", "oil", "axe"}
    extra = len([h for h in have if h not in counted])

    # Possession. --have, when given, is the whole truth about the pack;
    # otherwise the snapshot's Inventory line is.
    if args.have is not None:
        has_lamp = "lamp" in have
        has_btl = "bottle" in have
    else:
        has_lamp = bool(base.get("has_lamp", True))
        has_btl = bool(base.get("has_bottle", True))

    # An errand for something we already have is already done, so it never
    # enters a plan. This is what keeps the new kit errands invisible on a
    # mid-game re-plan while making them appear on a fresh one.
    done = set(done)
    if args.done is None:
        # The snapshot speaks GATE names; the planner tracks ERRANDS. Mapping
        # them was missing, so a built crystal bridge (`crystal` -> "bridge")
        # never reached flags_of(), which looks for the `wave` errand.
        g2e = {"bridge": ("rod", "wave"), "snake": ("cage", "bird", "release"),
               "beanstalk": ("plant1", "plant2"), "door": ("oildoor",),
               "grate": ("grate",), "troll": ("toll",),
               "trollhome": ("toll", "scaretroll"),
               "trollgone": ("toll", "scaretroll")}
        for g in base.get("gates_done", []):
            done |= set(g2e.get(g, (g,)))
    if has_lamp:
        done.add("lamp")
    if has_btl:
        done.add("bottle")
    if keys:
        done.add("keys")
    if base.get("grate_open", True):
        done.add("grate")

    st = State(start, frozenset(done & (set(ERRAND_NAMES) | set(held)
                                        | set(banked))),
               bottle, rod, cage, bird, held, keys, extra, has_lamp, has_btl,
               axe)
    if lines(st) > CARRY_LIMIT:
        raise SystemExit(f"the start state already uses {lines(st)} inventory "
                         f"lines, over the limit of {CARRY_LIMIT}")
    return st, frozenset(banked), have, outside


def read_command_list(spec):
    """Commands to score: a file, stdin, or the executed history.

    `LOG` pulls the commands actually sent out of colossal_moves.md, via
    colossal_dwarf_sim.py, which owns every regex that reads that file. One
    log parser, one place to fix it.
    """
    if spec == "LOG":
        if not DWARF_SIM_FILE.exists():
            raise SystemExit(f"--score LOG needs {DWARF_SIM_FILE.name}, "
                             f"which owns the move-log parser, and it is not "
                             f"on disk")
        import importlib.util
        sp = importlib.util.spec_from_file_location("colossal_dwarf_sim",
                                                    DWARF_SIM_FILE)
        mod = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(mod)
        return [(t, c) for t, c in mod.commands_from_log()]
    text = (sys.stdin.read() if spec == "-"
            else pathlib.Path(spec).read_text(encoding="utf-8"))
    out = []
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.strip().strip("`")
        if not line or line.startswith("#"):
            continue
        # Tolerate a pasted step table: "| 12 | `n` | R20 | ..." and "12. n".
        m = re.match(r"^\|?\s*\d+\s*[.|)]\s*`?([^|`]+)`?", line)
        out.append((f"L{i:04d}", (m.group(1) if m else line).strip()))
    if not out:
        raise SystemExit(f"--score {spec}: no commands found. One command per "
                         f"line; blank lines and # comments are skipped.")
    return out


def cmd_score(args):
    """--score: price an existing command list. Plans nothing, writes nothing.

    This is the operator-facing door onto the same function a backtest calls.
    It deliberately shares `score_commands` with the API rather than
    re-deriving anything, so a number printed here and a number tabulated by
    an independent scorer cannot disagree.
    """
    global ORDER, MODEL
    ORDER = OBJECTIVES[args.objective]
    pairs = read_command_list(args.score)
    if args.score_turns:
        lo, _, hi = args.score_turns.partition("-")
        lo, hi = lo.strip(), (hi.strip() or lo.strip())
        ids = [t for t, _c in pairs]
        for want in (lo, hi):
            if want not in ids:
                raise SystemExit(f"--score-turns: {want} is not in the "
                                 f"{len(ids)} turn ids read from "
                                 f"{args.score} (first {ids[0]}, last "
                                 f"{ids[-1]})")
        pairs = [(t, c) for t, c in pairs if lo <= t <= hi]
    base = dict(FRESH_STATE) if args.fresh else read_state()
    # Whether the lamp is ALREADY lit where we stand. A mid-run re-plan must
    # not open with `on`: it costs a turn and mis-counts the burn.
    global LAMP_ALREADY_ON, KEEP_LAMP_ON, LAMP_RESERVE
    LAMP_ALREADY_ON = (bool(base.get("lamp_on", False))
                       or bool(getattr(args, "lamp_lit", False)))
    if getattr(args, "keep_lamp_on", False):
        KEEP_LAMP_ON, LAMP_RESERVE = True, 0
    lamp_budget = base["lamp"] if args.lamp is None else args.lamp
    graph, prov, _dropped, _rooms, _edges, _ign, _turns = load_world()
    learned = ({"proven": {}, "failed": {}, "dwarf": DwarfModel(),
                "dwarf_derived": False, "closed_runs": 0, "notes": []}
               if args.no_learn else learn(load_plans()))
    apply_learning(graph, prov, learned)
    dwarf = (DwarfModel(forced=args.dwarf,
                        provenance="forced on the command line")
             if args.dwarf is not None else learned["dwarf"])
    st0, _already, _have, _outside = build_start(args, base)
    cmds = [c for _t, c in pairs]
    pursuers = ([int(x) for x in args.score_pursuers.split(",") if x.strip()]
                if args.score_pursuers else [])

    # Two models, both reported: the slack-neutral one and the slack-derived
    # one. `needed` for a SCORED list is what that list actually burned, so
    # unlike a plan there is no pilot pass — the sequence is its own pilot.
    MODEL = CostModel(objective=args.objective, legacy=args.legacy_cost)
    dists = Distances(graph, prov, dwarf)
    first = score_commands(cmds, st0, graph, prov, lamp_budget,
                           dwarf=dwarf, model=MODEL, dists=dists,
                           pursuers=pursuers,
                           lamp_on=args.score_lamp_on)
    MODEL = CostModel(lamp_available=max(lamp_budget - LAMP_RESERVE, 0),
                      lamp_needed=first["vector"][1],
                      objective=args.objective, legacy=args.legacy_cost,
                      pilot={"lamp_used": first["vector"][1],
                             "source": "the scored sequence itself"})
    res = score_commands(cmds, st0, graph, prov, lamp_budget,
                         dwarf=dwarf, model=MODEL, dists=dists,
                         pursuers=pursuers,
                         lamp_on=args.score_lamp_on)
    res["source"] = args.score
    res["starting_state"] = base
    res["turn_ids"] = [t for t, _c in pairs]
    res["neutral_weighted"] = first["weighted"]

    if args.json:
        json.dump({"generated_by": "colossal_route.py --score",
                   "argv": list(sys.argv[1:]), "scored": res},
                  sys.stdout, indent=2, sort_keys=True, default=str)
        sys.stdout.write("\n")
        return 0

    print(f"=== SCORING {len(cmds)} COMMANDS FROM {args.score} ===")
    print(f"starting state    : {base['source']}  room {st0.room}  "
          f"lamp {lamp_budget}")
    print(f"cost model        : {res['model']}")
    print()
    print(f"{'term':<10} {'count':>8} {'weight':>9} {'weighted':>10}  "
          f"provenance")
    for t in TERMS:
        d = res["terms"][t]
        w = ("—" if d["weight"] is None
             else f"{d['weight_in_commands']:g} cmd")
        wt = "—" if d["weighted"] is None else f"{d['weighted'] / COST_SCALE:.2f}"
        print(f"{t:<10} {d['count']:>8} {w:>9} {wt:>10}  "
              f"{d['provenance_label']}")
    tot = ("— (legacy model: a strict ordering has no total)"
           if res["weighted"] is None
           else f"{res['weighted'] / COST_SCALE:.2f} command-equivalents")
    print(f"{'TOTAL':<10} {'':>8} {'':>9} {'':>10}  {tot}")
    print()
    print(f"canonical vector  : {tuple(res['vector'])} "
          f"({', '.join(TERMS)})")
    print(f"commands emitted  : {res['commands_emitted']}")
    print(f"pursuer source    : {res['pursuers_source']}")
    print()
    print("=== REPORTED AND NOT WEIGHTED ===")
    for name in sorted(res["reported"]):
        d = res["reported"][name]
        nums = ", ".join(f"{k}={v}" for k, v in sorted(d.items())
                         if k != "note")
        print(f"  {name}: {nums}")
        print(f"      {d['note']}")
    print()
    if res["anomalies"]:
        print(f"=== {len(res['anomalies'])} ANOMALIES — commands the "
              f"simulator could not account for ===")
        print("  Expected on a real history: desk chatter, refusals, dwarf")
        print("  blocks, `check stats`. Listed, never silently dropped, "
              "because")
        print("  dropping them would score a different run from the one "
              "played.")
        for a in res["anomalies"][:20]:
            print(f"    {a}")
        if len(res["anomalies"]) > 20:
            print(f"    ... and {len(res['anomalies']) - 20} more")
    else:
        print("no anomalies: every command was accounted for")
    return 0


def parse_args(argv):
    ap = argparse.ArgumentParser(
        description="Deterministic speed-run planner for Colossal Cave. "
                    "Reads the live state from colossal_state.md by default.",
        epilog="The standard for the files it writes is "
               "colossal_speedrun_workflow.md; colossal_workflow.md §15 is "
               "the entry point.")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fresh", action="store_true",
                    help="plan a NEW game instead of reading "
                         "colossal_state.md. Explicit by design.")
    ap.add_argument("--explore", action="store_true",
                    help="plan an exploration sortie instead of a collection "
                         "run: probe untried exits and get home inside the "
                         "lamp reserve")
    ap.add_argument("--objective", choices=sorted(OBJECTIVES),
                    default="commands",
                    help="which cost term outranks which, in collection mode")
    ap.add_argument("--budget", type=int, default=EXPLORE_BUDGET_COMMANDS,
                    metavar="N",
                    help="ceiling on travel+probe commands in an --explore "
                         "sortie. The two lamp switches are additional.")
    ap.add_argument("--blind", action="store_true",
                    help="probe every untried compass direction (the old "
                         "behaviour). By default the frontier is FILTERED by "
                         "the game's own travel table: a probe the source says "
                         "goes nowhere, or only to an already-mapped room, is "
                         "dropped, and one that can reach an unmapped location "
                         "gets SOURCE_PROBE_BONUS. Rooms the source cannot "
                         "identify (maze ids) are never filtered.")
    ap.add_argument("--maze", action="store_true",
                    help="let an --explore sortie probe the mapped maze rooms "
                         "(MA-MH). Off by default: the maze is only partly "
                         "mapped and a wrong turn there is costly. Needed to "
                         "hunt the vending machine / fresh batteries.")
    ap.add_argument("--probe", default=None, metavar="ROOM[,ROOM]",
                    help="restrict an --explore sortie to these rooms, "
                         "overriding the ranking — use it to spend light on "
                         "a declared passage instead of free surface probes")
    ap.add_argument("--lamp", type=int, default=None, metavar="N",
                    help="lamp turns remaining (default: from the snapshot)")
    ap.add_argument("--from", dest="start", default=None, metavar="ROOM",
                    help="room the plan starts in (default: from the "
                         "snapshot). It always ENDS in R02.")
    ap.add_argument("--legs", nargs="?", const="auto", default=None,
                    metavar="G1/G2/...",
                    help="plan in LEGS (sub-run plans), each a separate search "
                         "in its own process, chained by end state. 'auto' "
                         "(the default value) puts the troll side, vase and "
                         "rug first, then the rest; or give groups like "
                         "vase,rug,spices,chain/diamonds,gold,... Each leg is "
                         "its own standard plan file")
    ap.add_argument("--leg-label", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--chain-file", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--validate-chain", default=None, metavar="CHAIN_PAGE",
                    help="replay a chain page's _replay.txt in the real engine "
                         "over --seeds seeds; write the result into the page "
                         "and the manifest")
    ap.add_argument("--seeds", type=int, default=None,
                    help="seeds for --validate-chain (default 200)")
    ap.add_argument("--bait", default=None, metavar="TREASURE",
                    help="pirate bait (pirate_bait_leg_workflow.md): a leg that "
                         "wants this treasure and the chest carries it to R92, "
                         "is robbed, and loots the den at once; the chain "
                         "page gets an endgame leg and a _replay.txt. Use `gold`")
    ap.add_argument("--eggs-later", action="store_true",
                    help="with --toll eggs: the toll leg leaves the eggs in the Giant Room; a later leg that lists eggs banks them")
    ap.add_argument("--toll", choices=("silver", "eggs"), default="silver",
                    help="what pays the troll: the silver (default, fewest "
                         "turns; the silver is not banked) or the eggs (the "
                         "silver is banked, +12; fee fie foe foo brings the "
                         "eggs back to R36 for a second fetch)")
    ap.add_argument("--leg-review", action="store_true",
                    help="rank every order of the default legs and every "
                         "one-treasure move between them (run_cycle §8)")
    ap.add_argument("--review-from", default=None, metavar="G1/G2/...",
                    help="with --leg-review: start the hill climb from this "
                         "grouping instead of the adopted one (user 2026-12-07: "
                         "optimise from the RAtweaked grouping)")
    ap.add_argument("--max-per-leg", type=int, default=MAX_LEG_TREASURES,
                    help="with --leg-review: most treasures in one leg")
    ap.add_argument("--adopt", action="store_true",
                    help="with --leg-review: make the best chain the default")
    ap.add_argument("--hostile", default="",
                    help="extra rooms to price as dwarf hubs (comma list), "
                         "e.g. R21 for Y2: every move touching them is charged "
                         "the block allowance, so routes avoid them when an "
                         "equal alternative exists")
    ap.add_argument("--map-edges-only", action="store_true",
                    help="--legs: do not add the source exits (default adds them)")
    ap.add_argument("--source-edges", action="store_true",
                    help="add the source's unconditional exits the map has not "
                         "walked (priced as unverified; engine-check the chain)")
    ap.add_argument("--keep-lamp-on", action="store_true",
                    help="never emit `off`: the lamp stays lit for the whole "
                         "run and the lamp reserve is not planned around "
                         "(default for --legs chains; see KEEP_LAMP_ON)")
    ap.add_argument("--allow-lamp-off", action="store_true",
                    help="--legs: the old behaviour, `off` on surface stops")
    ap.add_argument("--lamp-lit", action="store_true",
                    help="the lamp is already lit where this plan starts")
    ap.add_argument("--no-leg-cache", action="store_true",
                    help="re-plan every leg even when the leg cache has it")
    ap.add_argument("--single", action="store_true",
                    help="force ONE search for the default full-game plan "
                         "(it does not fit in memory with every treasure)")
    ap.add_argument("--treasures", default=None,
                    help="treasure nouns to end up banked (default: every "
                         "located treasure not already banked)")
    ap.add_argument("--have", default=None, metavar="a,b")
    ap.add_argument("--banked", default=None, metavar="t1,t2")
    ap.add_argument("--done", default=None, metavar="n1,n2",
                    help="errands already performed: "
                         + ", ".join(ERRAND_NAMES))
    ap.add_argument("--bottle", default=None,
                    choices=["water", "oil", "empty"])
    ap.add_argument("--dwarf", type=int, default=None, metavar="N")
    ap.add_argument("--legacy-cost", action="store_true", dest="legacy_cost",
                    help="score with the PRE-2026-12-05 cost model: a strict "
                         "lexicographic (commands, lamp, risk) ordering, no "
                         "weights, no slack awareness. For before/after "
                         "comparison, not for planning.")
    ap.add_argument("--score", metavar="FILE",
                    help="do not plan: SCORE an existing command list under "
                         "the cost model. One command per line; `-` reads "
                         "stdin; `LOG` reads the commands actually executed "
                         "out of colossal_moves.md. Prints the per-term "
                         "breakdown and the per-step state; --json for the "
                         "machine-readable form. Writes nothing.")
    ap.add_argument("--score-turns", metavar="FIRST[-LAST]", default=None,
                    dest="score_turns",
                    help="with --score LOG: score only this turn-id range, "
                         "e.g. T0300-T0447. Scoring the whole history from a "
                         "fresh-game premise diverges on the first desk turn, "
                         "so a leg is scored as a leg, with --from giving the "
                         "room it started in.")
    ap.add_argument("--score-lamp-on", action="store_true",
                    dest="score_lamp_on",
                    help="with --score: the slice BEGINS with the lamp lit. "
                         "A mid-run leg usually does, and scoring it as if "
                         "the lamp were out under-counts the light it burned.")
    ap.add_argument("--score-pursuers", metavar="N[,N...]", default=None,
                    dest="score_pursuers",
                    help="with --score: step numbers at which a pursuer was "
                         "OBSERVED present, so the hostile-exposure count is "
                         "the real one instead of the hostile-room guess")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--no-learn", action="store_true")
    ap.add_argument("--duplicate-ok", action="store_true",
                    dest="duplicate_ok",
                    help="write a new instance file even when an existing "
                         "generation is byte-identical in plan")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--stamp", default=None)

    g = ap.add_argument_group("recording an execution")
    g.add_argument("--record", metavar="FILE")
    g.add_argument("--step", type=int)
    g.add_argument("--actual", default="")
    g.add_argument("--match", choices=["ok", "mismatch", "unjudged"])
    g.add_argument("--close", metavar="FILE")
    g.add_argument("--outcome", choices=["completed", "abandoned",
                                         "superseded"])
    g.add_argument("--reached", type=int)
    g.add_argument("--actual-turns", type=int, dest="actual_turns")
    g.add_argument("--actual-lamp", type=int, dest="actual_lamp")
    g.add_argument("--score-gained", type=int, dest="score_gained")
    g.add_argument("--new-rooms", type=int, dest="new_rooms")
    g.add_argument("--dwarf-turns", type=int, dest="dwarf_turns")
    g.add_argument("--hostile-entries", type=int, dest="hostile_entries")
    # The counts the dwarf model has no other way of learning. All optional;
    # a record without them keeps every rate at its observed fraction.
    g.add_argument("--axe-throws", type=int, dest="axe_throws",
                   help="throws of the axe during the run")
    g.add_argument("--axe-kills", type=int, dest="axe_kills",
                   help="dwarves actually killed by those throws")
    g.add_argument("--dwarf-appearances", type=int, dest="dwarf_appearances",
                   help="dwarves that appeared at all — the denominator the "
                        "follow rate has never had")
    g.add_argument("--dwarf-follows", type=int, dest="dwarf_follows",
                   help="how many of those followed out of the room")
    g.add_argument("--discovery", action="append", default=None,
                   help="a DISCOVERIES entry (repeatable): what was found, "
                        "the turn id, the verbatim text; with --record or --close")
    g.add_argument("--why")
    g.add_argument("--right")
    g.add_argument("--wrong")
    g.add_argument("--changes")
    g.add_argument("--index", action="store_true")
    g.add_argument("--learn", action="store_true", dest="show_learn")
    return ap.parse_args(argv)


LEG_FIRST = ("vase", "rug", "spices", "chain")
# THE DEFAULT FULL-GAME PLAN ALWAYS RUNS IN LEGS (user instruction, cycle 7).
# Leg 1: the troll side, vase and rug. Leg 2: the original treasures (the
# silver is the toll). Leg 3: what was modelled after that -- the emerald and
# pyramid now; the chest and the endgame join it once they are modelled.
LEG_THIRD = ("emerald", "pyramid")
# At most this many treasures in one leg (user instruction, cycle 7): a leg
# of 7 sits near STATE_CAP and every 8-treasure leg the review tried, but one,
# was refused. Overflow from the default grouping goes to the third leg.
MAX_LEG_TREASURES = 6


def _strip_opts(argv, names_with_value, flags):
    out, skip = [], False
    for i, a in enumerate(argv):
        if skip:
            skip = False
            continue
        key = a.split("=", 1)[0]
        if key in names_with_value:
            skip = "=" not in a
            continue
        if key in flags:
            # --legs takes an OPTIONAL value
            if key == "--legs" and "=" not in a and i + 1 < len(argv) \
                    and not argv[i + 1].startswith("--"):
                skip = True
            continue
        out.append(a)
    return out


# LEG CACHE (user instruction, cycle 7): adding a leg must not re-plan the
# legs before it. A leg's result is cached under a key of its exact arguments
# (start state included, run-id and label excluded), the bytes of the map, move
# log and state file, and LEG_CACHE_VERSION. BUMP LEG_CACHE_VERSION whenever a
# change to this planner could change an existing leg's route (search, costs,
# simulator rules); a change that only adds treasures for a later leg does not.
LEG_CACHE_VERSION = "7.6"   # 7.6: R41 routable (one-way drop as an edge); 7.5: bait note; 7.4: pirate bait leg (lit pacing), axe after it; 7.2: fresh bottle full
LEG_CACHE_FILE = pathlib.Path(__file__).resolve().parent / "colossal_leg_cache.json"
# FORMAT (colossal_speedrun_workflow.md, "The leg cache file"):
# {"format": 1, "version": LEG_CACHE_VERSION,
#  "legs": {KEY: {"groups": [...], "run_id": "...", "plan_file": "..."|null,
#                 "created": ISO-UTC, "version": "...", "stdout": "..."}}}
# KEY = _leg_key(): sha256 of LEG_CACHE_VERSION, the leg's arguments (minus
# run id / label / chain file / --no-write / --no-leg-cache), the planner's
# graph + verified edges, the map bytes, the dwarf model, and the state file
# when the leg is not --fresh. Entries under another version are ignored.


def _cache_load():
    try:
        d = json.loads(LEG_CACHE_FILE.read_text(encoding="utf-8"))
        if d.get("format") == 1:
            return d
    except (OSError, ValueError):
        pass
    return {"format": 1, "version": LEG_CACHE_VERSION, "legs": {}}


def _cache_get(key):
    e = _cache_load()["legs"].get(key)
    return e if e and e.get("version") == LEG_CACHE_VERSION else None


def _cache_put(key, entry):
    d = _cache_load()
    d["version"] = LEG_CACHE_VERSION
    d["legs"][key] = entry
    LEG_CACHE_FILE.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n",
                              encoding="utf-8")


def _leg_key(sub):
    import hashlib
    h = hashlib.sha256(LEG_CACHE_VERSION.encode())
    args, skip = [], False
    for a in sub:
        if skip:
            skip = False
            continue
        if a in ("--run-id", "--leg-label", "--chain-file"):
            skip = True
            continue
        if a in ("--no-leg-cache", "--no-write"):
            continue
        args.append(a)
    h.update("\x00".join(args).encode())
    # What the planner READS, not the raw files: the move log matters only
    # through which map rows it verifies (prov), so a played turn that
    # verifies no new edge leaves every cached leg valid.
    if not hasattr(_leg_key, "_world"):
        g, prov, dropped, *_ = load_world()
        _leg_key._world = repr((sorted((k, sorted(v.items())) for k, v in g.items()),
                                sorted(map(repr, prov.items())),
                                sorted(map(repr, dropped))))
    h.update(_leg_key._world.encode())
    h.update(MAP_FILE.read_bytes())
    h.update(DWARF_SIM_FILE.read_bytes() if DWARF_SIM_FILE.exists() else b"")
    if "--fresh" not in args:                    # leg 1 of a live-state plan
        h.update(STATE_FILE.read_bytes() if STATE_FILE.exists() else b"")
    return h.hexdigest()[:24]


LEG_GROUPS_FILE = pathlib.Path(__file__).resolve().parent / "colossal_leg_groups.json"


def _adopted_groups(want):
    """The chain --leg-review adopted, if it covers exactly these treasures."""
    try:
        d = json.loads(LEG_GROUPS_FILE.read_text())
    except (OSError, ValueError):
        return None
    if d.get("toll", "silver") != TOLL_WITH:
        return None                    # reviewed for the other toll
    g = [list(x) for x in d.get("groups", [])]
    flat = [t for x in g for t in x]
    wanted = set(want) - ({"silver"} if TOLL_WITH == "silver" and
                          any(t in want for t in LEG_FIRST) else set())
    if TOLL_WITH == "eggs" and any(t in want for t in LEG_FIRST):
        wanted |= {"eggs"}
    return g if set(flat) == wanted and len(flat) == len(set(flat)) else None


def _chain_total(argv_base, groups):
    """Plan one chain of legs in a child (cache on); totals or None."""
    import subprocess as _sp
    spec = "/".join(",".join(g) for g in groups)
    r = _sp.run([sys.executable, "-I", str(pathlib.Path(__file__).resolve())]
                + argv_base + ["--legs", spec, "--no-write"],
                capture_output=True, text=True)
    out = r.stdout
    if r.returncode != 0 or "LEGS TOTAL" not in out:
        return None, (r.stderr.strip().splitlines() or ["failed"])[-1][:120]
    tail = out.split("LEGS TOTAL", 1)[1]
    num = lambda k: int(re.search(k + r"\s*:\s*(\d+)", tail).group(1))
    left = int(re.search(r"(\d+) left at the end", tail).group(1))
    per = [int(m) for m in re.findall(r"^projected turns\s*:\s*(\d+)",
                                      out.split("LEGS TOTAL", 1)[0], re.M)]
    return {"turns": num("projected turns"), "commands": num("commands"),
            "lamp_left": left, "per_leg": per}, None


def default_groups(want):
    """The built-in leg grouping for these treasures (no adopted review):
    the ONE definition both the default plan and --leg-review start from."""
    first = [t for t in LEG_FIRST if t in want]
    third = [t for t in LEG_THIRD if t in want]
    if first and TOLL_WITH == "eggs":
        # The eggs pay the troll in the troll leg, come back by fee fie
        # foe foo, are fetched again and banked; the silver is banked.
        # vase+rug+troll side+eggs+silver (6) is over STATE_CAP (cycle 7),
        # so the vase and rug move to the third leg.
        third += [t for t in ("vase", "rug") if t in first]
        first = [t for t in first if t not in ("vase", "rug")]
        first += [t for t in ("eggs", "silver") if t in want or t == "eggs"]
    rest = [t for t in want if t not in first and t not in third]
    if first and "silver" in rest and TOLL_WITH == "silver":
        rest.remove("silver")            # spent as the troll's toll
    while len(rest) > MAX_LEG_TREASURES:      # cap: overflow to leg 3
        third.insert(0, rest.pop())
    groups = [g for g in (first, rest, third) if g]
    if BAIT and BAIT in want and "chest" in want:
        # pirate_bait_leg_workflow.md: bait FIRST (the pirate is near his
        # den right after the first dwarf), the den LAST (seeing the chest
        # starts the closing clock).
        groups = [[t for t in g if t not in (BAIT, "chest")] for g in groups]
        # The den is visited in the bait leg itself: seeing the chest makes
        # the pirate inert for the rest of the game (no later robberies).
        groups = [[BAIT, "chest"]] + [g for g in groups if g]
    return groups


def cmd_leg_review(args, argv):
    """REVIEW THE DEFAULT CHAIN (run_cycle_workflow.md §8): a cap-aware hill
    climb over chains of legs, with the leg cache.
      1. CAP: while a leg holds more than --max-per-leg treasures, apply the
         cheapest move of one treasure out of it.
      2. IMPROVE: try every ORDER of the legs and every single-treasure MOVE
         between legs (within the cap); take the best if it saves turns;
         repeat until nothing improves.
    A leg that fails its self-simulation, or a chain that ends under the lamp
    reserve, drops out. Ranked by projected turns, then commands. --adopt
    writes the result to colossal_leg_groups.json for the default plan.
    Chains of separately optimal legs: better, not proven globally optimal."""
    import itertools
    cap = args.max_per_leg
    base = _strip_opts(argv, {"--legs", "--treasures", "--max-per-leg", "--review-from"},
                       {"--leg-review", "--adopt"})
    if "--fresh" not in base:
        base = ["--fresh"] + base
    want = [t for t in TREASURE_ORDER if CONDITIONAL_TREASURES.get(t, "") == ""
            and (t != "silver" or TOLL_WITH == "eggs")]
    want = [t for t in want if t not in (args.banked or "").split(",")]
    if getattr(args, "review_from", None):
        cur = [[t for t in g.split(",") if t] for g in args.review_from.split("/")]
    else:
        cur = _adopted_groups(want + ["silver"]) or default_groups(want)
    cur = [g for g in cur if g]
    memo = {}

    def ev(groups):
        key = tuple(tuple(g) for g in groups)
        if key not in memo:
            memo[key] = _chain_total(base, groups)
        return memo[key]

    def show(name, groups, res, err):
        print(f"  {name:30} " + (f"turns {res['turns']:4}  cmds {res['commands']:4}  "
                                 f"lamp {res['lamp_left']:3}  legs {res['per_leg']}  "
                                 + " / ".join(",".join(g) for g in groups)
                                 if res else f"FAILED: {err}"), flush=True)

    def moves(groups, only_from=None):
        out = {}
        for i, g in enumerate(groups):
            if only_from is not None and i != only_from:
                continue
            for t in g:
                for j in range(len(groups)):
                    if j == i or len(groups[j]) >= cap:
                        continue
                    ng = [[x for x in h if x != t] for h in groups]
                    ng[j] = ng[j] + [t]
                    out[f"move {t} L{i + 1}->L{j + 1}"] = [h for h in ng if h]
        return out

    def best_of(cands):
        rows = []
        for name, groups in cands.items():
            res, err = ev(groups)
            show(name, groups, res, err)
            if res and res["lamp_left"] >= LAMP_RESERVE:
                rows.append((res["turns"], res["commands"], name, groups, res))
        rows.sort(key=lambda r: r[:2])
        return rows[0] if rows else None

    start_res, err = ev(cur) if all(len(g) <= cap + 1 for g in cur) else (None, "skipped")
    print(f"START: {' / '.join(','.join(g) for g in cur)}  -> "
          + (f"{start_res['turns']} turns" if start_res else f"not planned ({err})"))
    rnd = 0
    while any(len(g) > cap for g in cur):
        rnd += 1
        big = max(range(len(cur)), key=lambda i: len(cur[i]))
        print(f"=== CAP round {rnd}: leg {big + 1} holds {len(cur[big])} > {cap} ===")
        b = best_of(moves(cur, only_from=big))
        if not b:
            print("no move out of the oversized leg passed; stopping")
            return 1
        cur = b[3]
    cur_res, _ = ev(cur)
    while True:
        rnd += 1
        print(f"=== IMPROVE round {rnd}: from {cur_res['turns']} turns ===")
        cands = {"order " + "".join(str(i + 1) for i in perm): [cur[i] for i in perm]
                 for perm in itertools.permutations(range(len(cur)))
                 if list(perm) != list(range(len(cur)))}
        cands.update(moves(cur))
        b = best_of(cands)
        if not b or (b[0], b[1]) >= (cur_res["turns"], cur_res["commands"]):
            break
        cur, cur_res = b[3], b[4]
        print(f"  -> took {b[2]}: {cur_res['turns']} turns")
    print("=== LEG REVIEW ===")
    if start_res:
        print(f"start chain       : {start_res['turns']} turns, "
              f"{start_res['commands']} commands")
    print(f"best chain        : {' / '.join(','.join(g) for g in cur)}")
    print(f"best total        : {cur_res['turns']} turns, {cur_res['commands']} "
          f"commands, lamp left {cur_res['lamp_left']}, legs {cur_res['per_leg']}")
    print(f"max per leg       : {cap}")
    if args.adopt:
        LEG_GROUPS_FILE.write_text(json.dumps(
            {"groups": cur, "toll": TOLL_WITH, "turns": cur_res["turns"],
             "commands": cur_res["commands"], "max_per_leg": cap,
             "reviewed": datetime.datetime.now(datetime.timezone.utc).isoformat(
                 timespec="seconds")}, indent=1) + "\n")
        print(f"ADOPTED           : wrote {LEG_GROUPS_FILE.name}")
    return 0


def cmd_legs(args, argv):
    """Plan in LEGS: one search per leg, each in its own process (so memory
    is released between legs), each written as a standard sub-run plan, each
    leg starting from the previous leg's END STATE as the simulator computed
    it. One search over all 12 routable treasures used 1.9 GB at 1.2M states
    and was OOM-killed on an 8 GB machine; a leg of 4-7 treasures takes
    seconds. A chain of legs is NOT jointly optimal, and the summary says so."""
    import subprocess as _sp
    if args.fresh:
        banked = [b for b in (args.banked or "").split(",") if b]
        done0 = set((args.done or "").split(","))
    else:
        base = read_state()
        banked = list(base["banked"]) + [b for b in (args.banked or "").split(",") if b]
        done0 = set((args.done or "").split(","))
    if args.legs == "auto":
        want = ([t.strip() for t in args.treasures.split(",") if t.strip()]
                if args.treasures else
                [t for t in TREASURE_ORDER if t not in banked
                 and (CONDITIONAL_TREASURES.get(t, "") in done0 | {""}
                      or (t == "chest" and BAIT))])
        groups = default_groups(want)
        adopted = _adopted_groups(want)
        if adopted:
            groups = adopted
            print("LEG GROUPS: adopted by --leg-review ("
                  + str(LEG_GROUPS_FILE.name) + "): "
                  + " / ".join(",".join(g) for g in groups))
    else:
        groups = [[t.strip() for t in g.split(",") if t.strip()]
                  for g in args.legs.split("/") if g.strip()]
    if not groups:
        print("nothing to plan: no treasure left for any leg")
        return 0
    base_argv = _strip_opts(argv, {"--treasures", "--run-id", "--from", "--have",
                                   "--banked", "--done", "--bottle", "--lamp",
                                   "--leg-label"}, {"--legs"})
    t0 = datetime.datetime.now(datetime.timezone.utc)
    end, totals_all, files = None, collections.Counter(), []
    chain_name = f"colossal_speedrun_{t0.strftime('%Y%m%dT%H%M%SZ')}_chain.md"
    leg_rows = []
    for i, grp in enumerate(groups, 1):
        rid = (t0 + datetime.timedelta(seconds=i - 1)).strftime("%Y%m%dT%H%M%SZ")
        sub = list(base_argv) + ["--treasures", ",".join(grp), "--run-id", rid,
                                 "--leg-label", f"{i} of {len(groups)}"]
        if not args.allow_lamp_off:
            sub = [a for a in sub if a not in ("--keep-lamp-on", "--lamp-lit")]
            sub += ["--keep-lamp-on"] + (["--lamp-lit"] if end is not None else [])
        # Full-game chain defaults since 2026-12-06 (colossal_strategy.md §5, M3): the source's
        # unconditional exits, and Y2 priced as a dwarf hub.
        if not args.map_edges_only and "--source-edges" not in sub:
            sub += ["--source-edges"]
        if not args.hostile and "--hostile" not in sub:
            sub += ["--hostile", "R21"]
        if not args.no_write:
            sub += ["--chain-file", chain_name]
        if end is None:
            # LEG 1 keeps the caller's live-state options (a re-plan after a
            # divergence passes them); they were stripped from base_argv only
            # so that later legs can take the previous leg's end state.
            for opt in ("--from", "--have", "--banked", "--done", "--bottle", "--lamp"):
                v = getattr(args, "start" if opt == "--from" else opt[2:], None)
                if v not in (None, ""):
                    sub += [opt, str(v)]
        start_desc = ("fresh game, R02" if end is None else
                      f"{end['room']}, lamp {end['lamp_left']}, carrying "
                      f"{', '.join(end['carried']) or 'nothing'}")
        if end is not None:
            have = [x for x in end["carried"]
                    if x in ("lamp", "bottle", "keys", "rod", "cage", "bird", "axe")]
            done = sorted(d for d in end["done"] if d in ERRAND_NAMES)
            sub = [a for a in sub if a != "--fresh"] + [
                "--fresh", "--from", end["room"], "--have", ",".join(have) or "",
                "--banked", ",".join(sorted(set(banked))),
                "--done", ",".join(done), "--bottle", end["bottle"],
                "--lamp", str(end["lamp_left"])]
        print(f"=== LEG {i} of {len(groups)}: {', '.join(grp)} ===")
        key = _leg_key(sub)
        cached = None if args.no_leg_cache else _cache_get(key)
        if cached and not args.no_write:
            if not cached.get("plan_file") or not (HERE / cached["plan_file"]).exists():
                cached = None      # no written plan to reuse; write one now
        if cached:
            out = cached["stdout"]
            print(f"REUSED leg {i} from the leg cache ({key}); not re-planned"
                  + (f" — plan {cached['plan_file']}" if cached.get("plan_file") else ""))
            rid = cached.get("run_id", rid)

            class _R:
                returncode = 0
                stderr = ""
            r = _R()
        else:
            r = _sp.run([sys.executable, "-I", str(pathlib.Path(__file__).resolve())] + sub,
                        capture_output=True, text=True)
            out = r.stdout
            if r.returncode == 0 and "END_STATE: " in out and "SELF-SIMULATION   : PASSED" in out:
                wrote = re.search(r"^wrote\s*:\s*(colossal_speedrun_\S+\.md)", out, re.M)
                _cache_put(key, {
                    "stdout": out, "run_id": rid, "groups": grp,
                    "plan_file": wrote.group(1) if wrote else None,
                    "created": datetime.datetime.now(datetime.timezone.utc)
                    .isoformat(timespec="seconds"),
                    "version": LEG_CACHE_VERSION})
        keep = [l for l in out.splitlines()
                if l.startswith(("commands  ", "projected ", "lamp burned",
                                 "wall clock", "unverified steps", "SELF-SIM",
                                 "wrote ", "NOT WRITING", "    NOTE", "PLANNING WITHOUT"))]
        print("\n".join(keep))
        if r.returncode != 0 or "END_STATE: " not in out:
            print(r.stderr[-1500:], file=sys.stderr)
            print(f"LEG {i} FAILED — the legs after it were not planned.",
                  file=sys.stderr)
            return r.returncode or 1
        end = json.loads(out.split("END_STATE: ", 1)[1].splitlines()[0])
        if BAIT and "pirbait" in end.get("done", []) and "axe" not in end["carried"]:
            # The bait leg waits for the first dwarf, whose thrown axe is kept
            # (Rule 46; run 15). It takes a pack line in every later leg
            # (engine replay: `get silver` failed on 185/200 seeds without it).
            end["carried"] = list(end["carried"]) + ["axe"]
        banked += end["banked"]
        _g = lambda k: (re.search(r"^" + k + r"\s*:\s*(.*)$", out, re.M) or
                        [None, "?"])[1].strip()
        wrote = (re.search(r"^wrote\s*:\s*(colossal_speedrun_\S+\.md)", out, re.M)
                 or re.search(r"identical to (colossal_speedrun_\S+\.md)", out))
        leg_rows.append({
            "i": i, "goal": grp, "start": start_desc,
            "file": (cached.get("plan_file") if cached else
                     (wrote.group(1) if wrote else None)),
            "commands": _g("commands"), "turns": _g("projected turns"),
            "score": _g("projected score"), "lamp": _g("lamp burned"),
            "sim": "PASSED" if "SELF-SIMULATION   : PASSED" in out else "NOT PASSED",
            "reused": bool(cached), "end": end,
            "cmds": plan_commands(out)})
        for l in out.splitlines():
            for key in ("commands", "projected turns", "lamp burned"):
                if l.startswith(key):
                    num = re.search(r":\s*(\d+)", l)
                    if num:
                        totals_all[key] += int(num.group(1))
        files.append(rid)
    print("=== LEGS TOTAL (a chain of legs, NOT jointly optimal) ===")
    print(f"legs              : {len(groups)} — " + " / ".join(",".join(g) for g in groups))
    print(f"commands          : {totals_all['commands']}")
    print(f"projected turns   : {totals_all['projected turns']}")
    print(f"lamp burned       : {totals_all['lamp burned']}, "
          f"{end['lamp_left']} left at the end")
    print(f"banked at the end : {', '.join(sorted(set(banked)))}")
    if not args.no_write:
        print("sub-run plans     : " + ", ".join(f"colossal_speedrun_{f}.md" for f in files))
        write_chain_file(chain_name, args, argv, groups, leg_rows, totals_all,
                         end, banked)
        print(f"chain file        : {chain_name}")
    return 0


def plan_commands(out):
    """[(command, expected room)] from a leg's printed PLAN table."""
    sec = out.split("=== PLAN", 1)[1] if "=== PLAN" in out else ""
    rows = []
    for ln in sec.splitlines()[1:]:
        parts = re.split(r"\s{2,}", ln.strip())
        if len(parts) >= 3 and parts[0].isdigit():
            rows.append((parts[1], parts[2]))
        elif rows:
            break                      # the PLAN table ends; later tables differ
    return rows


SHED_ITEMS = {"keys": ("unlock", "lock", "open grate", "close grate"),
              "bottle": ("fill", "water", "oil", "pour", "drink")}


def live_deltas(rows):
    """Turn savings applied ON TOP of the leg plans (run 17/18 evaluation;
    engine-checked through the chain's replay file).
    Returns {leg index (0-based): {"pre": [commands sent before step 1],
    "skip": {step numbers not sent}}}.
      SHED  — keys/bottle still carried at the start of a leg that starts at
              R02, when no later command uses them (no unlock/fill/water/oil
              ...) AND the shed spares at least 2 later `drop`/`get` steps
              (a carried item's shed costs one `drop`; run 23: M3 leg 4's
              `drop keys` spared nothing), are dropped there; every later
              `drop`/`get` of them is skipped.
      LAMP  — an `off` ... `on` pair at R02 with only drops/gets between is
              skipped, inside a leg and ACROSS a leg boundary (the last `off`
              of leg k and the first `on` of leg k+1); the engine check
              proves the lamp lasts.
    The last leg's final `off` + leg E's `on` are handled by last_leg_ends_off."""
    out = {k: {"pre": [], "skip": set()} for k in range(len(rows))}
    carried, shed_done = set(), set()
    cmdsL = [[c for c, _r in r.get("cmds", [])] for r in rows]
    roomsL = [[rm for _c, rm in r.get("cmds", [])] for r in rows]
    for k in range(len(rows)):
        cmds, rooms, d = cmdsL[k], roomsL[k], out[k]
        later = [c for cc in cmdsL[k:] for c in cc]
        starts_home = bool(rooms) and (rooms[0] == "R02" or (
            k > 0 and roomsL[k - 1] and roomsL[k - 1][-1] == "R02"))
        for item, verbs in SHED_ITEMS.items():
            if item in shed_done:
                d["skip"] |= {i + 1 for i, c in enumerate(cmds)
                              if c in (f"drop {item}", f"get {item}")}
                continue
            used = any(c.startswith(v) for c in later for v in verbs)
            # Shed only when it SAVES turns: a carried item costs one
            # `drop` here, so it must spare at least one later drop/get
            # (user, run 23: `drop keys` before M3 leg 4 cost a turn and
            # skipped nothing; the keys fit leg 4's carry peak of 7).
            spared = sum(c in (f"drop {item}", f"get {item}") for c in later)
            worth = spared >= (2 if item in carried else 1)
            if starts_home and not used and worth and (item in carried or f"drop {item}" in cmds):
                if item in carried:
                    d["pre"].append(f"drop {item}")
                shed_done.add(item)
                d["skip"] |= {i + 1 for i, c in enumerate(cmds)
                              if c in (f"drop {item}", f"get {item}")}
        for i, c in enumerate(cmds):
            if c == "off" and rooms[i] == "R02":
                j = i + 1
                while j < len(cmds) and (cmds[j].startswith("drop ")
                                         or cmds[j].startswith("get ")):
                    j += 1
                if j < len(cmds) and cmds[j] == "on" and rooms[j] == "R02":
                    d["skip"] |= {i + 1, j + 1}
                elif j == len(cmds) and k + 1 < len(rows):
                    nx, nr = cmdsL[k + 1], roomsL[k + 1]
                    m = 0
                    while m < len(nx) and (nx[m].startswith("get ")
                                           or nx[m].startswith("drop ")):
                        m += 1
                    if m < len(nx) and nx[m] == "on" and nr[m] == "R02":
                        d["skip"].add(i + 1)
                        out[k + 1]["skip"].add(m + 1)
        for c in cmds:
            if c.startswith("get "):
                carried.add(c[4:])
            elif c.startswith("drop "):
                carried.discard(c[5:])
    return {k: v for k, v in out.items() if v["pre"] or v["skip"]}


def last_leg_ends_off(rows):
    """True when the last treasure leg ends with `off` at R02. Leg E starts
    with `on` there, so both are skipped: 2 turns saved (run 17 evaluation)."""
    cmds = rows[-1].get("cmds", []) if rows else []
    return bool(cmds) and cmds[-1][0] == "off"


def lamp_lit_after_legs(rows):
    """True when the lamp is still lit after the last leg: either the chain
    never turns it off (KEEP_LAMP_ON), or its only trailing `off` is skipped
    as a live delta. Leg E's `on` is then a wasted turn and is not emitted."""
    lit = False
    for r in rows or []:
        for c, _room in r.get("cmds", []):
            if c == "on":
                lit = True
            elif c == "off":
                lit = False
    return lit or last_leg_ends_off(rows)


def endgame_commands(skip_on=False):
    """The 350 endgame (pirate_bait_leg_workflow.md §9), routed on OUR map.
    Played live in run 16 up to the blast (349; the magazine skipped); this
    version adds the magazine at no turn cost (cycle 7 iteration 1 fix):

      1. `on`, `plugh`, `s` to R20; `inventory` REPEATED until "cave closing
         soon" (the clock does not tick at Y2; `inventory` ticks it without
         re-describing the room: no dark-pit roll, no hint room).
      2. `n` (Y2), `plugh` = the PANIC: refused, clock2 -> 15.
      3. Y2 -> R26 -> Anteroom (`get magazine`) -> Witt's End (`drop
         magazine`) within those 15 turns, then `inventory` REPEATED until
         the cave closes. The closing teleport takes you out of Witt's End,
         so you spend < 10 turns there: the Witt's End hint (20 turns,
         cost 3) is never offered and no 5% exit draw is needed.
      4. `sw`, `get rod`, `ne`, `drop rod`, `sw`, `blast` (+45).
    Returns [(command, room-or-note, replay-dialect command)]."""
    import colossal_mapparse as _mp
    text = MAP_FILE.read_text(encoding="utf-8")
    fl = {"lamp", "bridge", "snake", "beanstalk", "troll", "crystal", "door"}
    to_r26 = _mp.route(text, "R21", "R26", fl) or []
    if not to_r26:
        raise ParseError("endgame: the map no longer routes R21 -> R26; fix the map")
    L = [] if skip_on else [("on", "R02", "on")]
    L += [("plugh", "R21 Y2 (no clock tick here)", "plugh"),
         ("s", "R20 (clock1 ticks here)", "s"),
         ("inventory (x K-1, K = 'clock1 left' from `colossal_clock.py /tmp/run.txt "
          "--from-line N`; NOT until the message)",
          "R20; ticks the clock, no room description, no hint; knife-free", "wait-closing"),
         ("n", "R21 Y2 — the K-th tick: 'cave closing soon' prints HERE (run-23 delta, "
          "1 turn saved; if it does not, `s` + `inventory` until it does, then `n`)", "n"),
         ("plugh (refused while closing: the PANIC cuts the last clock to 15)",
          "R21", "plugh")]
    L += [(c, r, c) for c, r in to_r26]
    L += [("e", "R63 Anteroom", "e"), ("get magazine", "R63", "get magazine"),
          ("e", "R64 Witt's End", "e"),
          ("drop magazine", "R64 (+1 at game end)", "drop magazine"),
          ("inventory (REPEAT until 'the cave is now closed')",
           "R64 -> the Repository NE end (S115); < 10 turns at Witt's End, so "
           "its hint (20 turns) is never offered", "wait"),
          ("sw", "S116 Repository SW end", "sw"),
          ("get rod", "S116 (the marked rod)", "get rod"),
          ("ne", "S115", "ne"), ("drop rod", "S115", "drop rod"),
          ("sw", "S116", "sw"),
          ("blast", "+45 (marked rod at NE, you at SW); the game ends", "blast")]
    return L


def write_replay_file(name, rows):
    """All legs' commands plus the endgame, in colossal_replay.py's dialect
    (the pirate-bait `look` at R92 becomes `bait`). Validate a chain with
    `python3 -I colossal_replay.py <file> --seeds 200` before playing it."""
    out = [f"# {name}: every leg of the chain, then the endgame. GENERATED.",
           "# colossal_replay.py dialect: bait / wait-closing / wait are specials."]
    skip = last_leg_ends_off(rows)
    deltas = live_deltas(rows)
    for k, r in enumerate(rows):
        out.append(f"# --- leg {r['i']}: {', '.join(r['goal'])}")
        dk = deltas.get(k, {"pre": [], "skip": set()})
        out += dk["pre"]
        cmds = [cr for n, cr in enumerate(r.get("cmds", []), 1) if n not in dk["skip"]]
        if skip and k == len(rows) - 1:
            cmds = cmds[:-1]                 # the last leg's final `off`
        for c, room in cmds:
            out.append("bait" if (c == "look" and room == BAIT_ROOM and BAIT) else c)
    out.append("# --- endgame")
    out += [rp for _c, _r, rp in endgame_commands(skip_on=lamp_lit_after_legs(rows))]
    fn = name.replace("_chain.md", "_replay.txt")
    (HERE / fn).write_text("\n".join(out) + "\n", encoding="utf-8")
    return fn


def write_chain_file(name, args, argv, groups, rows, totals, end, banked):
    """One page that ties a --legs plan together: what the chain does, each
    leg's goal, plan file, start, expected commands/turns/score/lamp, and the
    totals. Generated with the legs; never edited afterwards (each leg's
    execution is recorded in its OWN plan file)."""
    adopted = _adopted_groups([t for g in groups for t in g]
                              + (["silver"] if "spices" in sum(groups, []) else []))
    src = ("adopted by `--leg-review` (colossal_leg_groups.json)" if adopted == groups
           else "the default grouping" if args.legs == "auto"
           else f"`--legs {args.legs}`")
    L = []
    w = L.append
    w(f"# Speed-run CHAIN — {len(groups)} legs — GENERATED")
    w("")
    w(f"**Last updated:** {stamp_now(None)}")
    w("")
    w(f"**Generated:** {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}Z")
    w("")
    w("## What this run does")
    w("")
    w(f"Collects and banks **{len(sum(groups, []))} treasures** "
      f"({', '.join(sum(groups, []))}) from "
      f"{'a fresh game' if args.fresh else 'the current state'}, in "
      f"{len(groups)} legs played back to back. Each leg is a standard "
      f"sub-run plan, with its own self-simulation, and starts where the "
      f"previous leg's simulation ended. Grouping: {src}. A chain of "
      f"separately optimal legs: good, not proven globally optimal.")
    w("")
    w(("The troll is paid with the EGGS (`--toll eggs`): they come back by "
       "`fee fie foe foo` and are fetched again, and the silver is banked. "
       if TOLL_WITH == "eggs" else "")
      + (f"Leg 1 BAITS THE PIRATE with the {BAIT} at R92 and takes the chest "
         f"from his den at once, which switches him off for the rest of the "
         f"game; the last leg is the ENDGAME (magazine, closing, `blast`). "
         f"Rules and rationale: `pirate_bait_leg_workflow.md`." if BAIT else
         "Not in this chain: "
         + ("" if TOLL_WITH == "eggs" else "the silver (spent as the troll's toll), ")
         + "the chest (it needs the pirate; `pirate_bait_leg_workflow.md`, "
         "plan it with `--bait gold`), the endgame and the magazine."))
    w("")
    w(f"Generated by `colossal_route.py {' '.join(argv)}`.")
    w("")
    w("## The legs")
    w("")
    w("| Leg | Goal (treasures) | Plan file | Starts at | Commands | "
      "Projected turns | Projected score | Lamp | Self-sim |")
    w("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        w(f"| **{r['i']}** | {', '.join(r['goal'])} | `{r['file'] or '(not written)'}`"
          f"{' (cached)' if r['reused'] else ''} | {r['start']} | {r['commands']} | "
          f"{r['turns'].split('(')[0].strip()} | {r['score']} | {r['lamp']} | {r['sim']} |")
    w("")
    w("## Expected results (whole chain)")
    w("")
    w(f"- commands: **{totals['commands']}**")
    w(f"- projected turns: **{totals['projected turns']}**")
    w(f"- lamp burned: **{totals['lamp burned']}**, {end['lamp_left']} left at the end")
    gain = sum(int(m.group(1)) for r in rows
               for m in [re.search(r"->\s*(\d+)", r["score"])] if m)
    nd = sorted({t for r in rows for t in re.findall(r"not derivable for (.*)$",
                                                       r["score"])})
    w(f"- score gained (each leg's 'projected score' counts only its own "
      f"gain): **+{gain}**" + (f", plus the not-derivable points for {', '.join(nd)}"
                                if nd else "") + "; the fresh-game floor (36) is "
      "on top, and +25 more the moment the first dwarf appears (source "
      "dwarf_stage; near-certain on any long underground run — run 15 "
      "scored it in Bedquilt)")
    w(f"- banked at the end: {', '.join(sorted(set(banked)))}")
    w(f"- ends in {end['room']} carrying {', '.join(end['carried']) or 'nothing'}")
    w("")
    if BAIT:
        skip_on = lamp_lit_after_legs(rows)
        eg = endgame_commands(skip_on=skip_on)
        rf = write_replay_file(name, rows)
        w(f"## Leg E — the endgame (+71: magazine 1, closing 25, blast 45)")
        w("")
        w("Played after the last treasure leg, from R02. Protocol and "
          "rationale: `pirate_bait_leg_workflow.md` (Endgame). REPEAT lines "
          "are draws or waits: their turn count varies.")
        if skip_on:
            w("")
            w("**Do NOT send the last leg's final `off`** (the lamp stays lit; "
              "leg E then starts without `on`): 2 turns saved.")
        deltas = live_deltas(rows)
        if deltas:
            w("")
            w("### Live deltas (applied on top of the leg plans; in the replay file)")
            w("")
            for k, dk in sorted(deltas.items()):
                parts = []
                if dk["pre"]:
                    parts.append("send " + ", ".join(f"`{c}`" for c in dk["pre"])
                                 + " at R02 before step 1")
                if dk["skip"]:
                    cm = rows[k].get("cmds", [])
                    parts.append("skip steps " + ", ".join(
                        f"{n} `{cm[n - 1][0]}`" for n in sorted(dk["skip"])))
                w(f"- Leg {rows[k]['i']}: " + "; ".join(parts) + ".")
        w("")
        w("| # | Command | Where / why |")
        w("|---|---|---|")
        for k, (c, r, _rp) in enumerate(eg, 1):
            w(f"| {k} | `{c.split(' (')[0]}`{(' ' + c[len(c.split(' (')[0]):].strip()) if ' (' in c else ''} | {r} |")
        w("")
        w(f"**Whole-chain engine check:** `python3 -I colossal_replay.py {rf} "
          f"--seeds 200` (every leg plus this endgame, in the real game).")
        w("")
    w("## How to play it")
    w("")
    w("Play leg 1's plan file to the end, then leg 2's, then leg 3's, "
      "recording every step in that leg's own file (`--record`, `--close`; "
      "colossal_speedrun_workflow.md). If a leg diverges, re-plan the REST "
      "from the live state (`--legs` with `--from/--have/--banked/--done/"
      "--lamp`); the later legs of this chain are then stale. After the "
      "run: `--leg-review` (run_cycle_workflow.md §8).")
    (HERE / name).write_text("\n".join(L) + "\n", encoding="utf-8")
    refresh_chain_files()


def main(argv=None):
    global ORDER, MODEL
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parse_args(argv)
    global TOLL_WITH, BAIT, EGGS_LATER
    TOLL_WITH = args.toll
    EGGS_LATER = bool(getattr(args, 'eggs_later', False))
    BAIT = args.bait

    if args.record:
        if args.step is None or not args.actual:
            raise SystemExit("--record needs --step N and --actual \"...\"")
        return cmd_record(args)
    if args.close:
        if not args.outcome:
            raise SystemExit("--close needs --outcome "
                             "completed|abandoned|superseded")
        return cmd_close(args)
    if args.validate_chain:
        return validate_chain(args.validate_chain, args.seeds or 200)
    if args.index:
        write_index(load_plans())
        print(f"wrote {INDEX_FILE.name}")
        return 0
    if args.show_learn:
        return cmd_learn()
    if args.score:
        return cmd_score(args)
    if getattr(args, "leg_review", False):
        return cmd_leg_review(args, argv)
    # The default FULL-GAME plan (collect, every treasure, no --treasures) is
    # always planned in legs: one search over every treasure does not fit in
    # memory (1.9 GB at 1.2M states; OOM-killed at 8 GB). --single forces the
    # old one-search behaviour for experiments.
    if (not args.legs and args.treasures is None and not args.explore
            and not getattr(args, "single", False) and not args.leg_label):
        args.legs = "auto"
        print("DEFAULT FULL-GAME PLAN: planning in legs (use --treasures for one "
              "leg, or --single to force one search)")
    if getattr(args, "leg_review", False):
        return cmd_leg_review(args, argv)
    if args.legs:
        return cmd_legs(args, argv)

    ORDER = OBJECTIVES[args.objective]
    # The slack-neutral model, used for the PILOT pass. Replaced below once
    # the pilot has said how much light the job actually needs.
    MODEL = CostModel(objective=args.objective, legacy=args.legacy_cost)
    base = dict(FRESH_STATE) if args.fresh else read_state()
    # Whether the lamp is ALREADY lit where we stand. A mid-run re-plan must
    # not open with `on`: it costs a turn and mis-counts the burn.
    global LAMP_ALREADY_ON, KEEP_LAMP_ON, LAMP_RESERVE
    LAMP_ALREADY_ON = (bool(base.get("lamp_on", False))
                       or bool(getattr(args, "lamp_lit", False)))
    if getattr(args, "keep_lamp_on", False):
        KEEP_LAMP_ON, LAMP_RESERVE = True, 0
    lamp_budget = base["lamp"] if args.lamp is None else args.lamp
    # Record the lamp we ACTUALLY planned with, not the snapshot's. Leaving
    # base["lamp"] at the snapshot value while planning against an override
    # made the archived file contradict itself: "lamp burned 103 of 207" over
    # a starting_state saying 39. An independent check caught it; a plan whose
    # own provenance is wrong cannot be reviewed or learned from later.
    if args.lamp is not None and args.lamp != base["lamp"]:
        base["lamp"] = args.lamp
        base["source"] = (f'{base.get("source", "snapshot")} + --lamp '
                          f'{args.lamp} override')

    turns_seen = log_turns()
    map_text = MAP_FILE.read_text(encoding="utf-8")
    rooms, edges, ignored = parse_map(map_text)
    global HOSTILE_ROOMS
    if getattr(args, "hostile", ""):
        HOSTILE_ROOMS = tuple(dict.fromkeys(
            list(HOSTILE_ROOMS) + [r.strip() for r in args.hostile.split(",") if r.strip()]))
    if getattr(args, "source_edges", False):
        _have = {(e.frm, e.cmd) for e in edges}
        _known = set(rooms) | {e.frm for e in edges} | {e.to for e in edges}
        _extra = source_edges(_known, _have)
        edges = list(edges) + _extra
        print(f"source edges      : +{len(_extra)} unwalked exits from the "
              f"source travel table (priced as unverified)")
    graph, prov, dropped = build_graph(edges, turns_seen)

    learned = ({"proven": {}, "failed": {}, "dwarf": DwarfModel(),
                "dwarf_derived": False, "closed_runs": 0,
                "notes": ["past execution records ignored (--no-learn)"]}
               if args.no_learn else learn(load_plans()))
    dropped += apply_learning(graph, prov, learned)
    # `dwarf` is a DwarfModel from here down. `--dwarf N` still means exactly
    # what it used to: a flat N turns per hostile move attempt, with the axe
    # and the magic words priced out of the picture.
    dwarf = (DwarfModel(forced=args.dwarf,
                        provenance="forced on the command line")
             if args.dwarf is not None else learned["dwarf"])
    if args.dwarf is not None:
        learned = dict(learned, dwarf_derived=False,
                       notes=learned["notes"]
                       + [f"dwarf allowance forced to a flat {args.dwarf} "
                          f"turns per hostile move attempt on the command "
                          f"line; the axe and the magic words are priced out"])
    dists = Distances(graph, prov, dwarf)

    st0, already, have, outside = build_start(args, base)
    global START_DONE
    START_DONE = frozenset(st0.done)
    if st0.room not in graph:
        print(f"start room {st0.room} is not in the graph", file=sys.stderr)
        return 2

    if args.treasures is None:
        want = [t for t in TREASURE_ORDER if t not in already
                and CONDITIONAL_TREASURES.get(t, "") in st0.done | {""}]
    else:
        want = [t.strip() for t in args.treasures.split(",") if t.strip()]
        unknown = [t for t in want if t not in TREASURE_ROOMS]
        if unknown:
            print(f"unknown treasure(s): {', '.join(unknown)}",
                  file=sys.stderr)
            print(f"located: {', '.join(TREASURE_ORDER)}", file=sys.stderr)
            return 2
        clash = [t for t in want if t in already]
        if clash:
            print(f"REFUSING: {', '.join(clash)} is already banked according "
                  f"to {base['source']}. Routing to a treasure that is "
                  f"sitting in the Well House is the exact plan this tool "
                  f"exists to stop writing.", file=sys.stderr)
            return 2

    # The troll side is paid for with the SILVER: wanting the spices or the
    # chain spends it as the toll, so it cannot also be a goal treasure.
    if TOLL_WITH == "eggs" and {"spices", "chain"} & set(want) \
            and "toll" not in st0.done:
        if "eggs" not in want:
            want = want + ["eggs"]
            if EGGS_LATER:
                global EGGS_TOLL_ONLY
                EGGS_TOLL_ONLY = True
                print("    NOTE: --toll eggs --eggs-later: the eggs pay the troll and "
                      "fee fie foe foo returns them to the Giant Room; a LATER leg banks them.")
            else:
                print("    NOTE: --toll eggs: the eggs pay the troll, so they are "
                      "fetched (twice) and banked in this plan.")
    elif {"spices", "chain"} & set(want) and "silver" in want and "toll" not in st0.done:
        want = [t for t in want if t != "silver"]
        print("    NOTE: the silver is spent as the troll's toll (spices/chain "
              "requested), so it is not a goal treasure in this plan.")
    for t, ev in CONDITIONAL_TREASURES.items():
        if t in want and ev not in st0.done and not (
                t == "chest" and BAIT and BAIT in want):
            print(f"REFUSING: {t} exists only after the {ev} event "
                  f"(pass --done {ev} once it has happened).", file=sys.stderr)
            if ev == "pirate":
                print("  The recipe (pirate_bait_leg_workflow.md; or plan it: "
                      "--bait gold): the "
                      "pirate is live after the first dwarf. A 'faint rustling' "
                      "means he is following you. Pick up any cheap treasure "
                      "and walk until he robs you, then fetch the chest and "
                      "loot from R94 (maze 2 dead end). Run 14 did it at "
                      "T1061-T1070.", file=sys.stderr)
            return 2

    cov = coverage(rooms, edges, graph, prov, dropped, ignored, dists,
                   want, st0.room, turns_seen)
    declared = declared_unexplored(map_text)
    global INCLUDE_MAZE
    INCLUDE_MAZE = bool(getattr(args, "maze", False))
    probes_all = frontier(graph, declared)
    if not getattr(args, "blind", False):
        probes_all = source_filter(probes_all)
    # The frontier TABLE is always computed over the WHOLE frontier, even
    # when --probe narrows the sortie: the rows the lamp cannot reach are the
    # most useful thing in an exploration plan, and filtering them out of the
    # report would hide exactly the constraint the operator needs to see.
    front_all = frontier_report(dists, probes_all, st0.room, lamp_budget, st0)
    if args.probe:
        only = {r.strip() for r in args.probe.split(",") if r.strip()}
        bad = sorted(only - set(graph))
        if bad:
            print(f"--probe: unknown room(s) {', '.join(bad)}",
                  file=sys.stderr)
            return 2
        probes_all = [p for p in probes_all if p["room"] in only]
        if not probes_all:
            print(f"--probe: {', '.join(sorted(only))} has no untried exit "
                  f"left; every direction is already recorded.",
                  file=sys.stderr)
            return 1
    front = front_all
    gap = base["score_total"] - base["score"]

    if not args.json:
        print_coverage(cov)
        print("=== STARTING STATE ===")
        print(f"source            : {base['source']}")
        print(f"room              : {st0.room}")
        print(f"carried           : {', '.join(have) or 'nothing extra'}"
              f"   bottle: {st0.bottle or 'empty'}   lines: {lines(st0)}")
        print(f"banked already    : {len(already)} — "
              f"{', '.join(sorted(already)) or 'none'}")
        if outside:
            print(f"    NOTE: {', '.join(outside)} is banked but is NOT in "
                  f"this planner's located table. Nothing to route for it, "
                  f"but add it to TREASURE_ROOMS with the room it was found "
                  f"in, so the next fresh-game plan can collect it.")
        print(f"lamp              : {lamp_budget} turns, "
              f"{lamp_budget - LAMP_RESERVE} spendable above the reserve")
        print(f"score             : {base['score']}/{base['score_total']} at "
              f"game turn {base['game_turn']}")
        print(f"located, unbanked : {', '.join(want) or 'NONE — every located '
              'treasure is already in the Well House'}")
        print(f"unfound treasure  : ~{gap} of {base['score_total']} points "
              f"unclaimed, carried by treasures NOT in the table. None has "
              f"been observed, so none is routable; finding them is what "
              f"--explore is for.")
        print(f"frontier          : {len(probes_all)} untried exits over "
              f"{len({p['room'] for p in probes_all})} rooms, "
              f"{sum(1 for p in probes_all if p['declared'])} of them flagged "
              f"unexplored by the map itself")
        aff = [r for r in front if r["affordable"]]
        decl_aff = [r for r in aff if r["declared"]]
        print(f"affordable        : {len(aff)} of {len(front)} frontier rooms "
              f"are reachable and back inside the lamp slack of "
              f"{lamp_budget - LAMP_RESERVE} turns; "
              f"{len(decl_aff)} of those have a map-DECLARED unexplored exit")
        print()
        print("=== FRONTIER, ranked by value per lamp turn (top 12) ===")
        print(f"{'room':<6} {'untried':<28} {'declared':<12} {'cmds':>5} "
              f"{'lamp':>5}  affordable")
        for r in front[:12]:
            print(f"{r['room']:<6} {','.join(r['untried'])[:27]:<28} "
                  f"{','.join(r['declared'])[:11]:<12} {r['commands']:5d} "
                  f"{r['lamp']:5d}  {'yes' if r['affordable'] else 'NO'}")
        print()
        for note in learned["notes"]:
            print(f"LEARNED: {note}")
        if learned["notes"]:
            print()

    if args.explore:
        mode = "explore"
        if args.probe:
            mode += f"/probe:{args.probe}"
        if args.budget != EXPLORE_BUDGET_COMMANDS:
            mode += f"/budget:{args.budget}"
    else:
        mode = f"collect/{args.objective}"
    mode_note = ("probe untried exits and get home inside the lamp reserve; "
                 "a probe's payoff is unknown by design"
                 if args.explore else OBJECTIVE_NOTE[args.objective])

    not_collected, probe_pairs = [], []
    if args.explore:
        legs, probe_pairs = explore_plan(dists, graph, probes_all, st0.room,
                                         lamp_budget, args.budget, st0=st0)
        commands = flatten_explore(legs, st0.room)
        treasures = frozenset()
        chain, cost, pops = [], (0, 0, 0), 0
    else:
        blocked = {t for t, _r in cov["treasures_unreachable"]} \
            | {t for t, _r, _p, _e, _x in cov["treasures_no_return"]}
        for t, r in cov["treasures_unreachable"]:
            not_collected.append(f"**{t}** ({r}): no path from {st0.room} in "
                                 f"the current graph")
        for t, r, pocket, entries, _x in cov["treasures_no_return"]:
            not_collected.append(
                f"**{t}** ({r}): reachable, but no path back to {HOME}. It "
                f"sits in the one-way pocket {', '.join(pocket)}, entered "
                f"only by " + "; ".join(f"{f} `{c}`" for f, c in entries)
                + ", and no recorded exit leaves that pocket. A gap in the "
                  "map, not a routing choice — walk the exit and add the row "
                  "(§10).")
        treasures = frozenset(t for t in want if t not in blocked)
        if blocked and not args.json:
            print(f"PLANNING WITHOUT: {', '.join(sorted(blocked))} — see the "
                  f"coverage notes above.\n")
        try:
            chain, cost, pops = search(dists, treasures, st0)
            legs = render(chain, graph, dists, treasures, st0)
            commands = flatten(legs, st0.room, LAMP_ALREADY_ON)
        except Infeasible as exc:
            print(f"NO PLAN: {exc}", file=sys.stderr)
            return 1

    def run_sim(cmds):
        steps = {(i, c) for i, (c, a, _b, _w) in enumerate(cmds, 1)
                 if (a, c) in set(probe_pairs)}
        return steps, simulate(cmds, graph, prov, treasures, st0,
                               lamp_budget, dwarf, probes=steps,
                               lamp_on=LAMP_ALREADY_ON)

    probe_steps, (ok, problems, totals, trace) = run_sim(commands)

    # ---- PASS 2: THE SLACK-DERIVED WEIGHTS -------------------------------
    # `slack = available / needed` cannot be known before a plan exists, and
    # a plan cannot be built without weights. So the pass above was a PILOT,
    # solved with the slack-neutral weights, and its lamp consumption is what
    # sizes `needed`. The weights that implies are set here, and if they land
    # in a different band from the pilot's the whole plan is re-derived under
    # them. At most one extra pass: the second pass is NOT used to re-size the
    # need, because iterating to a fixed point would make the output depend on
    # the order the bands happened to be visited in, and determinism is worth
    # more than the last few turns of precision.
    #
    # `available` is the SPENDABLE light — the budget minus the 25-turn
    # reserve — because the reserve is a constraint and was never available
    # to spend. That is also how both observed regimes were described: "203
    # of 330 spare", and "39 with 14 spendable".
    pilot = {"commands": totals["commands"], "turns": totals["turns"],
             "lamp_used": totals["lamp_used"],
             "unverified_steps": totals["unverified_steps"],
             "weights": dict(MODEL.weights), "band": MODEL.lamp_band,
             "simulation": "PASSED" if ok else "FAILED"}
    pilot_band = MODEL.lamp_band
    spendable = max(lamp_budget - LAMP_RESERVE, 0)
    MODEL = CostModel(lamp_available=spendable,
                      lamp_needed=totals["lamp_used"],
                      objective=args.objective, pilot=pilot,
                      legacy=args.legacy_cost)
    repassed = False
    if MODEL.lamp_band != pilot_band and not args.explore:
        # The weights moved band, so the pilot plan was solved against the
        # wrong objective. Rebuild from scratch: Distances memoises per
        # variant under the OLD comparison key, so reusing it would mix two
        # objectives in one plan.
        dists = Distances(graph, prov, dwarf)
        try:
            chain, cost, pops = search(dists, treasures, st0)
            legs = render(chain, graph, dists, treasures, st0)
            commands = flatten(legs, st0.room, LAMP_ALREADY_ON)
        except Infeasible as exc:
            print(f"NO PLAN after re-weighting: {exc}", file=sys.stderr)
            return 1
        probe_steps, (ok, problems, totals, trace) = run_sim(commands)
        repassed = True

    # ---- THE AXE DETOUR, decided from the finished plan ------------------
    # §0e rule 1c makes this a question of remaining exposure, not of the
    # room we are standing in, so it cannot be decided inside the search: the
    # exposure table only exists once the command list does. The decision is
    # therefore a post-pass, exactly like the lamp switching in flatten() and
    # for the same reason — it cannot improve the primary cost term, it can
    # only buy down a risk the triple does not carry.
    #
    # It is attempted at most ONCE and it is never allowed to make a plan
    # worse: if the detour breaks the self-simulation (the carry limit, the
    # lamp reserve), the plan without it stands and the output says so.
    axe_held = st0.axe == "carried"
    exposure = dwarf_exposure(trace, graph, dists, dwarf, axe_held) if ok \
        else []
    axe_note = ("the axe is in hand (from " + base["source"] + ")"
                if axe_held else
                "no axe is held and " +
                (f"the snapshot puts one at {st0.axe}" if st0.axe
                 else "no snapshot has ever said where one is"))
    axe_fetched = False
    if ok and not axe_held and st0.axe and args.explore:
        axe_note += ("; an --explore sortie is built by explore_plan() rather "
                     "than from an errand chain, so the detour is not spliced "
                     "into one — fetch the axe by hand before a long probing "
                     "sortie if the exposure table below says fighting wins")
    elif ok and not axe_held and st0.axe:
        flags0 = flags_of(st0)
        out_ = dists.cost(flags0, st0.room, st0.axe)
        fetch_cost = (out_[0] + 1) if out_ is not None else None
        if fetch_cost is None:
            axe_note += f"; {st0.axe} is unreachable from {st0.room}"
        elif lines(st0) >= CARRY_LIMIT:
            axe_note += (f"; the pack is already at {lines(st0)} of "
                         f"{CARRY_LIMIT} lines, so the axe cannot be carried "
                         f"without dropping something — an execution choice "
                         f"(§0e rule 1), not one this planner will make")
        else:
            worth, why = axe_worth_fetching(exposure, fetch_cost, axe_held)
            axe_note += f"; {why}"
            if worth:
                try:
                    legs2 = render([("takeaxe", st0.axe)] + list(chain),
                                   graph, dists, treasures, st0)
                    cmds2 = flatten(legs2, st0.room, LAMP_ALREADY_ON)
                    steps2, (ok2, prob2, tot2, trace2) = run_sim(cmds2)
                except Infeasible as exc:
                    ok2, prob2 = False, [str(exc)]
                if ok2:
                    legs, commands, probe_steps = legs2, cmds2, steps2
                    ok, problems, totals, trace = ok2, prob2, tot2, trace2
                    exposure = dwarf_exposure(trace, graph, dists, dwarf, True)
                    axe_fetched = True
                    axe_note += (f"; FETCHED — {fetch_cost} extra commands to "
                                 f"{st0.axe} and back into the route")
                else:
                    axe_note += ("; the detour was tried and REJECTED because "
                                 "it breaks the plan: "
                                 + "; ".join(prob2[:2]))
    if not ok:
        print("SELF-SIMULATION FAILED — no plan will be printed or written.",
              file=sys.stderr)
        lampish = [p for p in problems if "reserve" in p]
        if lampish and len(lampish) == len(problems):
            print(f"    THE LAMP IS THE BINDING CONSTRAINT: {len(lampish)} "
                  f"steps would run below the {LAMP_RESERVE}-turn reserve "
                  f"(§12) on a budget of {lamp_budget}.", file=sys.stderr)
            print(f"    The lamp is checked, not optimised against: plan a "
                  f"smaller run (--treasures, or --explore --budget N).",
                  file=sys.stderr)
            print(f"    First offender: {lampish[0]}", file=sys.stderr)
            return 1
        for p in problems:
            print(f"    {p}", file=sys.stderr)
        return 1

    # An independent guard against the failure that produced an impossible
    # plan: no `get` may target a treasure the snapshot says is banked.
    illegal = sorted({c for c, _a, _b, _w in commands
                      if c.startswith("get ") and c[4:] in already})
    if illegal:
        print(f"REFUSING TO EMIT: {', '.join(illegal)} — the plan collects "
              f"treasure that {base['source']} says is already banked.",
              file=sys.stderr)
        return 1

    # The unweighted variables, measured over the plan that will actually be
    # emitted. Computed here rather than inside the search because every one
    # of them is a property of the finished command list — which is also
    # exactly why none of them could be an edge weight.
    reported = reported_terms(trace, graph, dists, st0, dwarf, exposure)
    gain, unknown_pts, score_notes = score_projection(sorted(
        t for t in treasures if not (EGGS_TOLL_ONLY and t == "eggs")))
    for r in trace:
        r["edge_mark"] = ("probe" if (r["n"], r["cmd"]) in probe_steps
                          else mark(r))
    projected = {
        "commands": totals["commands"], "turns": totals["turns"],
        "lamp_used": totals["lamp_used"], "lamp_budget": lamp_budget,
        "lamp_left": totals["lamp_left"],
        "unverified_steps": totals["unverified_steps"],
        # `dwarf_turns_each` keeps its name and its type (an int) because
        # record_markdown, --close and every archived file read it. It now
        # means the block allowance per hostile MOVE ATTEMPT.
        "dwarf_entries": totals["dwarf_entries"],
        "dwarf_turns_each": dwarf.attempt_turns(),
        "hostile_attempts": totals["hostile_attempts"],
        "hostile_entries": totals["hostile_entries"],
        "move_attempts": totals["move_attempts"],
        "dwarf_model": dwarf.describe(),
        # THE COST MODEL, ITS WEIGHTS AND WHERE EVERY WEIGHT CAME FROM.
        # Archived with the plan on purpose: a plan is only reviewable
        # against the objective it was actually solved for, and "scored
        # lexicographically on three terms" stopped being a complete
        # description of that objective on 2026-12-05.
        "cost_model": MODEL.describe(),
        "cost_weights": {t: w for t, w, _l, _p in MODEL.rows()},
        "cost_provenance": [{"term": t, "weight": w,
                             "weight_in_commands": (None if w is None
                                                    else w / COST_SCALE),
                             "label": lab, "why": why}
                            for t, w, lab, why in MODEL.rows()],
        "cost_scale": COST_SCALE,
        "cost_legacy": MODEL.legacy,
        "cost_vector": [totals["turns"], totals["lamp_used"],
                        totals["unverified_steps"]],
        "cost_weighted": (None if MODEL.legacy else
                          MODEL.total((totals["turns"], totals["lamp_used"],
                                       totals["unverified_steps"]))),
        "lamp_slack": (None if MODEL.lamp_slack is None
                       else list(MODEL.lamp_slack)),
        "lamp_band": MODEL.lamp_band,
        "slack_text": MODEL.slack_text(),
        "cost_pilot": MODEL.pilot,
        "cost_repassed": repassed,
        "reported_terms": reported,
        "dwarf_kill_turns": dwarf.kill_turns(),
        "dwarf_knives_per_kill": dwarf.knives_taken(),
        "dwarf_exposure": exposure,
        "knife_exposure": knife_exposure(trace),
        "axe": st0.axe or "unknown",
        "axe_held": axe_held or axe_fetched,
        "axe_note": axe_note,
        "treasures": sorted(treasures), "score_gain": gain,
        "score_unknown": unknown_pts, "score_notes": score_notes,
        "wall_clock": wall_clock(totals["commands"]),
        "probes": len(probe_steps), "not_collected": not_collected,
        "score_gap_unfound": gap,
    }

    if args.json:
        json.dump({"generated_by": "colossal_route.py", "argv": argv,
                   "mode": mode, "mode_note": mode_note,
                   "starting_state": base, "projected": projected,
            "banked_outside_table": outside,
                   "totals": totals, "coverage": cov,
                   "learned": learned["notes"],
                   "frontier_size": len(probes_all),
                   "commands": [{"n": i, "cmd": live_cmd(c), "room_before": a,
                                 "room_after": b, "why": w}
                                for i, (c, a, b, w)
                                in enumerate(commands, 1)],
                   "trace": trace,
                   "search": {"states_expanded": pops,
                              "optimal_cost": list(cost)},
                   "simulation": "PASSED"},
                  sys.stdout, indent=2, sort_keys=True, default=str)
        sys.stdout.write("\n")
        return 0

    print(f"=== PLAN ({mode}) ===")
    if not trace:
        print("  NO COMMANDS — there is nothing for this objective to do "
              "from this starting state. That is the honest answer, not a "
              "failure.")
    else:
        print(f"{'#':>4}  {'command':<18} {'expect':<6} {'edge':<16} "
              f"{'turn':>4} {'lamp':>5}  expect result")
        for r in trace:
            print(f"{r['n']:4d}  {live_cmd(r['cmd']):<18} {r['expect_room']:<6} "
                  f"{r['edge_mark'].replace('**', ''):<16} {r['turns']:4d} "
                  f"{r['lamp_left']:5d}  {r['expect_delta']}")
    print()
    print(f"mode              : {mode} — {mode_note}")
    print(f"commands          : {projected['commands']}")
    print(f"projected turns   : {projected['turns']}  (includes "
          f"{projected['hostile_attempts']} x "
          f"{projected['dwarf_turns_each']} dwarf block allowance over "
          f"{projected['move_attempts']} move attempts)")
    print(f"projected score   : {base['score']} -> {base['score'] + gain}"
          f" / {base['score_total']}"
          + (f"   plus an amount not derivable for "
             f"{', '.join(unknown_pts)}" if unknown_pts else ""))
    print(f"lamp burned       : {projected['lamp_used']} of {lamp_budget}, "
          f"{projected['lamp_left']} left (reserve {LAMP_RESERVE})")
    print(f"wall clock        : {projected['wall_clock']} at "
          f"{PER_TURN_DELAY_SECONDS}s per command")
    print(f"unverified steps  : {projected['unverified_steps']}")
    print(f"probes            : {projected['probes']} (outcome unknown by "
          f"design)")
    print(f"axe               : {axe_note}")
    print(f"dwarf model       : {dwarf.describe()}")
    print()
    print("=== COST MODEL — the weights, and where each one came from ===")
    print(f"{'term':<10} {'count':>7} {'weight':>10} {'weighted':>9}  "
          f"provenance")
    for t, w, lab, _why in MODEL.rows():
        cnt = projected["cost_vector"][TERMS.index(t)]
        ws = "—" if w is None else f"{w / COST_SCALE:g} cmd"
        wt = "—" if w is None else f"{w * cnt / COST_SCALE:.2f}"
        print(f"{t:<10} {cnt:7d} {ws:>10} {wt:>9}  {lab}")
    if projected["cost_weighted"] is not None:
        print(f"{'TOTAL':<10} {'':>7} {'':>10} "
              f"{projected['cost_weighted'] / COST_SCALE:9.2f}  "
              f"command-equivalents")
    print(f"slack             : {MODEL.slack_text()}")
    if MODEL.pilot:
        print(f"pilot pass        : {MODEL.pilot['commands']} commands, "
              f"{MODEL.pilot['lamp_used']} lamp, band "
              f"{MODEL.pilot['band'].upper()}"
              + ("  -> RE-SOLVED under the new band"
                 if repassed else "  -> same band, no re-solve needed"))
    for note in MODEL.forced:
        print(f"forced            : {note}")
    for t, w, lab, why in MODEL.rows():
        print(f"  {t} [{lab}]: {why}")
    print()
    print("=== REPORTED AND NOT WEIGHTED — six variables in, three priced ===")
    print("Each of these was asked for as a cost term. Each is measured and "
          "handed over")
    print("unpriced, because pricing it would need a number nobody has. A "
          "weight with")
    print("nothing behind it is worse than no weight: it hides the guess "
          "behind rigour.")
    for name in sorted(reported):
        d = reported[name]
        nums = ", ".join(f"{k}={v}" for k, v in sorted(d.items())
                         if k != "note")
        print(f"  {name}: {nums}")
        print(f"      {d['note']}")
    if exposure:
        print()
        print("=== DWARF EXPOSURE — the follower tax, §0e rule 1c ===")
        print("A follower is charged per REMAINING move, not per room, and "
              "they accumulate. These")
        print("rows are a DECISION AID, not commands: whether a dwarf is "
              "actually there, and how")
        print("many, is only knowable from the reply.")
        print(f"{'#':>4}  {'attempt':<12} {'left':>5} {'walk':>5} "
              f"{'tele':>5} {'kill':>5}  {'word':<10} verdict (1 dwarf / "
              f"{DWARF_PURSUERS_SEEN_MAX})")
        for r in exposure:
            tele = "—" if r["teleport_cost"] is None else r["teleport_cost"]
            word = f"{r['word']}+{r['teleport']}" if r["word"] else "—"
            print(f"{r['n']:4d}  {r['where']:<12} {r['moves_left']:5d} "
                  f"{r['walk_on']:5d} {str(tele):>5} {r['kill_cost']:5d}  "
                  f"{word:<10} {r['verdict']} / {r['verdict_2']}")
        print(f"  walk = the follower tax over the moves left; tele = walk to "
              f"the nearest magic-word")
        print(f"  room plus one command, which clears EVERY pursuer (3 of 3); "
              f"kill = one expected")
        print(f"  kill with the axe, {projected['dwarf_knives_per_kill']} "
              f"knives taken and only ONE dwarf cleared.")
    print("SELF-SIMULATION   : PASSED")
    print("END_STATE: " + json.dumps(totals["end_state"], sort_keys=True))

    if not args.no_write:
        run_id = run_id_now(args.run_id)
        stamp = stamp_now(args.stamp)
        cmdline = "python3 -I " + " ".join(["colossal_route.py"] + argv)
        meta = {
            "schema": SCHEMA, "run_id": run_id, "generated_at": stamp,
            "generated_by": cmdline, "mode": mode, "mode_note": mode_note,
            "starting_state": base, "projected": projected,
            "learned_at_generation": learned["notes"],
            "map": {"edges": cov["edges"], "rooms": cov["rooms_in_graph"],
                    "verified": cov["edges_verified"],
                    "unverified": cov["edges_unverified"]},
            "frontier": front[:15] if args.explore else [],
            "steps": [{"n": r["n"], "cmd": r["cmd"],
                       "expect_room": r["expect_room"],
                       "expect_delta": r["expect_delta"],
                       "edge": ([r["room_before"], r["cmd"]]
                                if r["edge_verified"] is not None else None),
                       "edge_verified": r["edge_verified"],
                       "actual": None, "match": "not executed"}
                      for r in trace],
            "execution": {"status": "planned", "outcome": None,
                          "reached_step": 0, "actual_turns": None,
                          "actual_lamp_used": None, "banked": [],
                          "score_gained": None, "new_rooms": None,
                          "abandoned_why": None, "dwarf_turns_spent": None,
                          "hostile_entries_seen": None, "closed_at": None,
                          "axe_throws": None, "axe_kills": None,
                          "dwarf_appearances": None, "dwarf_follows": None},
            "postmortem": {"right": None, "wrong": None, "changes": None,
                           "derived": []},
            "also_reached_by": [],
            "leg": args.leg_label, "chain": args.chain_file,
            "end_state": totals["end_state"],
            "fingerprint": sha(json.dumps(
                {"start": {k: base[k] for k in sorted(base)},
                 "cmds": [c for c, _a, _b, _w in commands]},
                sort_keys=True)),
        }
        plan_lines = plan_markdown(meta, legs, trace, cov, learned)
        # Two-pass compose. The PLAN half does not depend on the hash, so the
        # hash is taken from the composed file itself rather than from a
        # second guess at how the file will be laid out. Guessing the layout
        # was wrong by two newlines, and the result was a file whose own
        # integrity check failed — caught here rather than days later when a
        # record could not be written.
        meta["plan_sha256"] = ""
        meta["plan_sha256"] = sha(plan_half(compose(meta, plan_lines, stamp)))
        # Two objectives can produce the same plan — when they do, say so
        # rather than archiving the same commands twice under different
        # names. The fingerprint covers the starting state and the exact
        # command list, which is what makes two plans the same plan; the
        # objective that produced it is not part of it, on purpose.
        twin = [(q, m) for q, m in load_plans()
                if m.get("fingerprint") == meta["fingerprint"]
                and m.get("chain") == meta.get("chain")]
        # A leg of a NEW chain is written even when an older chain holds the
        # same commands: each leg file names its own chain page, and records
        # of one chain's play must not land in another chain's leg.
        if twin and not args.duplicate_ok:
            q, m = twin[0]
            print(f"NOT WRITING a new file: this plan is identical to "
                  f"{q.name} (mode {m['mode']}) — same starting state, same "
                  f"commands.")
            print(f"    objective {mode} reaches the same plan as "
                  f"{m['mode']} here. Pass --duplicate-ok to archive it "
                  f"anyway.")
            known = set(m.get("also_reached_by") or []) | {m["mode"]}
            if mode not in known:
                m["also_reached_by"] = sorted(
                    set(m.get("also_reached_by") or []) | {mode})
                rewrite_record(q, m)
                print(f"    recorded in {q.name}: the same plan is reached by "
                      + ", ".join(sorted(known | {mode})))
            write_index(load_plans())
            return 0
        path = HERE / f"colossal_speedrun_{run_id}.md"
        if path.exists():
            raise SystemExit(f"{path.name} exists — generations are never "
                             f"overwritten. Wait a second or pass --run-id.")
        path.write_text(compose(meta, plan_lines, stamp), encoding="utf-8")
        back = path.read_text(encoding="utf-8")
        if sha(plan_half(back)) != meta["plan_sha256"]:
            path.unlink()
            raise SystemExit(f"{path.name}: the PLAN hash does not match what "
                             f"was written. The file has been removed rather "
                             f"than left behind unrecordable.")
        write_index(load_plans())
        print(f"wrote             : {path.name}")
        print(f"index             : {INDEX_FILE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
