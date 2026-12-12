# Map

> **RUN 2 NOTICE (T0096).** The cave LAYOUT carries over from run 1 — rooms,
> exits and the maze are unchanged. **Item state does NOT.** Every "items
> currently here" line below records run-1 positions and is now wrong. The
> original placements are restored: lamp/keys/food/bottle in R02, cage in R07,
> rod in R08, bird in R10, axe gone, **crystal bridge gone** (the rod must be
> waved again), diamonds back in R14.
>
> Treat room text, exits and hazards as trustworthy; treat item locations as
> historical until re-observed.

**Last updated:** 2026-12-07 01:17 (UTC-07) / 08:17Z

Only exits **confirmed by actually traversing them** go in the confirmed table.
Everything else is a hypothesis and is tagged `[inferred]`.

## Rooms visited

### R01 · End of Road
- First seen: T0001
- Text:
  > YOU ARE STANDING AT THE END OF A ROAD BEFORE A SMALL BRICK BUILDING. AROUND
  > YOU IS A FOREST. A SMALL STREAM FLOWS OUT OF THE BUILDING AND DOWN A GULLY.
- Items: none loose
- Confirmed exits: `in` → R02 (T0006); `s` → R03 Valley (T0014)
- Revisit text (brief form): `YOU'RE AT END OF ROAD AGAIN.` (T0013)
- Suspected exits `[inferred]`, from classic 1977:
  `w` → road, `n` → forest, `e` → back up the road

### R02 · Well House
- First seen: T0006
- Text:
  > YOU ARE INSIDE A BUILDING, A WELL HOUSE FOR A LARGE SPRING. THERE ARE SOME
  > KEYS ON THE GROUND HERE. THERE IS A SHINY BRASS LAMP NEARBY. THERE IS FOOD
  > HERE. THERE IS A BOTTLE OF WATER HERE.
- Items originally present: keys, brass lamp, food, bottle of water — all four
  taken at T0008-T0011
- **A FRESH GAME RESTORES ALL FOUR** (verified T0283, run 3): keys, lamp,
  food and bottle are on the floor again. Any plan that assumes the lamp and
  bottle are carried is wrong at turn 0 — see `colossal_workflow.md` §0d.
- Revisit text (brief form): `YOU'RE INSIDE BUILDING.` (T0025)
- Confirmed exits: `out` → R01 (T0013); `xyzzy` → R08 Debris Room (T0028)
- Suspected exits `[inferred]`: `plugh` → Y2
- This is the classic treasure-deposit room and our home base.

### R03 · Valley
- First seen: T0014
- Text:
  > YOU ARE IN A VALLEY IN THE FOREST BESIDE A STREAM TUMBLING ALONG A ROCKY BED.
- Items: none loose
- Confirmed exits: `s` → R04 Slit in Streambed (T0015)
- Suspected exits `[inferred]`: `n` → R01; `d` → follows the stream

### R04 · Slit in Streambed
- First seen: T0015
- Text:
  > AT YOUR FEET ALL THE WATER OF THE STREAM SPLASHES INTO A 2-INCH SLIT IN THE
  > ROCK. DOWNSTREAM THE STREAMBED IS BARE ROCK.
- Items: none loose
- Confirmed exits: `s` → R05 Outside Grate (T0016)
- Suspected exits `[inferred]`: `n` → R03 Valley.
  The slit itself is too narrow to enter — in the classic game trying to enter
  it is refused.

### R05 · Outside Grate  ← cave entrance
- First seen: T0016
- Text:
  > YOU ARE IN A 20-FOOT DEPRESSION FLOORED WITH BARE DIRT. SET INTO THE DIRT IS
  > A STRONG STEEL GRATE MOUNTED IN CONCRETE. A DRY STREAMBED LEADS INTO THE
  > DEPRESSION. THE GRATE IS LOCKED.
- Fixtures: **grate**. Unlocked at T0017 in run 2; **a FRESH GAME re-locks it**
  — run 3 read "The grate is locked." at T0290. `unlock grate` needs the keys
  from the Well House and replies "The grate is now unlocked." No separate
  `open` action is needed. See `colossal_workflow.md` §0d.
- Confirmed exits: `d` → R06 Below the Grate (T0019)
- Suspected exits `[inferred]`: `n` → R04
- **Hazard boundary.** Everything below this room needs the lamp lit.

---

## UNDERGROUND

### R06 · Below the Grate
- First seen: T0019
- Text:
  > YOU ARE IN A SMALL CHAMBER BENEATH A 3X3 STEEL GRATE TO THE SURFACE. A LOW
  > CRAWL OVER COBBLES LEADS INWARD TO THE WEST. THE GRATE IS OPEN.
- Items: none loose
- Confirmed exits: `w` → R07 Cobble Crawl (T0020)
- Suspected exits `[inferred]`: `u` → R05 back to the surface
- Lamp required.

### R07 · Cobble Crawl
- First seen: T0020
- Text:
  > YOU ARE CRAWLING OVER COBBLES IN A LOW PASSAGE. THERE IS A DIM LIGHT AT THE
  > EAST END OF THE PASSAGE. THERE IS A SMALL WICKER CAGE DISCARDED NEARBY.
- Items: small wicker cage — **TAKEN at T0021**; room now bare
- Confirmed exits: `w` → R08 Debris Room (T0022)
- Suspected exits `[inferred]`: `e` → R06 (the dim light is daylight through
  the grate); `d` → pit
- Lamp required.

### R08 · Debris Room
- First seen: T0022
- Text:
  > YOU ARE IN A DEBRIS ROOM FILLED WITH STUFF WASHED IN FROM THE SURFACE. A LOW
  > WIDE PASSAGE WITH COBBLES BECOMES PLUGGED WITH MUD AND DEBRIS HERE, BUT AN
  > AWKWARD CANYON LEADS UPWARD AND WEST. A NOTE ON THE WALL SAYS "MAGIC WORD
  > XYZZY". A THREE FOOT BLACK ROD WITH A RUSTY STAR ON AN END LIES NEARBY.
- Items: black rod — **TAKEN at T0023**; room now bare of loose items
- Fixtures: note on the wall reading `MAGIC WORD XYZZY`
- Confirmed exits: none yet
- Confirmed exits: `xyzzy` → R02 Well House (T0025); `w` → R09 Awkward Canyon (T0030)
- Suspected exits `[inferred]`: `e` → R07
- Lamp required.

### R09 · Awkward Canyon
- First seen: T0030
- Text:
  > YOU ARE IN AN AWKWARD SLOPING EAST/WEST CANYON.
- Items: none
- Confirmed exits: `w` → R10 Bird Chamber (T0031)
- Suspected exits `[inferred]`: `e` → R08
- Lamp required.

### R10 · Bird Chamber
- First seen: T0031
- Text:
  > YOU ARE IN A SPLENDID CHAMBER THIRTY FEET HIGH. THE WALLS ARE FROZEN RIVERS
  > OF ORANGE STONE. AN AWKWARD CANYON AND A GOOD PASSAGE EXIT FROM EAST AND
  > WEST SIDES OF THE CHAMBER. A CHEERFUL LITTLE BIRD IS SITTING HERE SINGING.
- Items: none left. Bird caught T0033, rod recovered T0034.
- Confirmed exits: `w` → R11 Top of Small Pit (T0035)
- Suspected exits `[inferred]`: `e` → R09 awkward canyon
- Lamp required.
- **Caution:** do not attempt to catch the bird while carrying the black rod.

### R11 · Top of Small Pit
- First seen: T0035
- Text:
  > AT YOUR FEET IS A SMALL PIT BREATHING TRACES OF WHITE MIST. AN EAST PASSAGE
  > ENDS HERE EXCEPT FOR A SMALL CRACK LEADING ON. ROUGH STONE STEPS LEAD DOWN
  > THE PIT.
- Items: none
- Confirmed exits: `d` → R12 Hall of Mists (T0036)
- Suspected exits `[inferred]`: `e` → R10
- **Not a hazard while lit.** The steps make this a safe descent. The fatal pit
  of the T0028 darkness warning is a different thing: falling in unseen.
- The "small crack" is scenery, not an exit `[inferred, untested]`.

### R12 · Hall of Mists  ← major junction
- First seen: T0036
- Text:
  > YOU ARE AT ONE END OF A VAST HALL STRETCHING FORWARD OUT OF SIGHT TO THE
  > WEST. THERE ARE OPENINGS TO EITHER SIDE. NEARBY, A WIDE STONE STAIRCASE
  > LEADS DOWNWARD. THE HALL IS FILLED WITH WISPS OF WHITE MIST SWAYING TO AND
  > FRO ALMOST AS IF ALIVE. A COLD WIND BLOWS UP THE STAIRCASE. THERE IS A
  > PASSAGE AT THE TOP OF A DOME BEHIND YOU. ROUGH STONE STEPS LEAD UP THE DOME.
- Items: none
- Confirmed exits: `w` → R13 East Bank of Fissure (T0037)
- `u` → R11 via the dome — **OBSERVED** (walked in an earlier run; the climb is
  refused only while carrying the **gold**, confirmed run 6). Other suspected
  exits `[inferred]`:
  `d` → down the staircase; `s` and `n` → side openings (nugget room is one)
- **ONE-WAY TRAP — ✅ CONFIRMED BY OBSERVATION, run 6. No longer inferred.**
  Carrying the gold, `u` at R12 answers: **"The dome is unclimbable."**
  At T0077 the dome DID allow a climb while carrying the **diamonds**, so the
  constraint is specifically the **gold**, not 'any treasure'. Both halves of
  that are now measured rather than assumed.
- **CONSEQUENCE, and it is severe:** R12's only exits are `u` (the dome), `w`
  (west, into the Hall of Mists / maze branch, which has no surface route) and
  `n`/`d` → **R19**, where the snake bars every exit. So with the dome shut by
  the gold, **there is NO route from R12 to the surface**. Verified by BFS with
  the dome edge removed: NO PATH.
- **Therefore the gold nugget cannot be banked until the SNAKE is released**
  (bird + cage → `release bird`). The gold is not "a treasure with an awkward
  route"; it is **gated behind the bird**, exactly like R19's other exits.
  Any plan that collects the gold without the bird cannot deliver it.

### R13 · East Bank of Fissure
- First seen: T0037
- Text:
  > YOU ARE ON THE EAST BANK OF A FISSURE SLICING CLEAR ACROSS THE HALL. THE
  > MIST IS QUITE THICK HERE, AND THE FISSURE IS TOO WIDE TO JUMP.
- Items: **black rod** (dropped T0045 to free a carry line). The little axe
  that the dwarf dropped at T0040 was taken at T0046.
- Fixtures: **crystal bridge — EXISTS** since T0038 (confirmed T0040)
- Confirmed exits: `w` → R14 West Side of Fissure (T0050)
- Suspected exits `[inferred]`: `e` → R12
- **Do NOT jump the fissure** — fatal in classic 1977. The game states it is
  too wide, which is a warning, not a dare.
- Solution CONFIRMED: `wave rod` conjured the bridge (T0038, seen T0040).
- **Never `wave rod` here again** — it would remove the bridge.
- Dwarves spawn in this area.

### R14 · West Side of Fissure  ← first puzzle-gated room
- First seen: T0050
- Text:
  > YOU ARE ON THE WEST SIDE OF THE FISSURE IN THE HALL OF MISTS.
  > A CRYSTAL BRIDGE NOW SPANS THE FISSURE.
  > THERE ARE DIAMONDS HERE!
- Items: **TASTY FOOD** (dropped T0051, still here at T0074). The diamonds
  that were here were taken at T0052.
- Revisit at T0074 printed the FULL room text, not a brief form — unlike R15
  and R16. Reason unknown; recorded as an observation only.
- Confirmed exits: `w` → R15 West End of Hall of Mists (T0053)
- Suspected exits `[inferred]`: `e` → R13 across the bridge
- **Reachable only while the crystal bridge stands.** If the bridge is ever
  removed with `wave rod`, anything left here is stranded.
- Lamp required.

### R15 · West End of Hall of Mists  ← three-way junction
- First seen: T0053
- Text:
  > YOU ARE AT THE WEST END OF HALL OF MISTS. A LOW WIDE CRAWL CONTINUES WEST
  > AND ANOTHER GOES NORTH. TO THE SOUTH IS A LITTLE PASSAGE 6 FEET OFF THE
  > FLOOR.
- Items: none
- Confirmed exits: `w` → R16 (T0054); reverse `R16 -e-> R15` confirmed T0073
- Brief revisit form: `YOU'RE AT WEST END OF HALL OF MISTS.`
- **Stated but untried: `n` crawl** — the only unexplored direction here.
  Deliberately skipped at T0073 because we are carrying treasure. Revisit once
  the diamonds are banked.
- Stated but untried: `s` passage 6 feet off the floor (suspected second maze
  entrance)
- **CAUTION on `s`:** very likely the entrance to the maze of twisty little
  passages `[inferred, classic, unverified]`. Avoid while carrying treasure —
  the maze is the biggest turn and lamp sink in the game and is where the
  pirate's chest is hidden.
- Lamp required.

### R16 · East End of Long Hall
- First seen: T0054
- Text:
  > YOU ARE AT THE EAST END OF A VERY LONG HALL APPARENTLY WITHOUT SIDE
  > CHAMBERS. TO THE EAST A LOW WIDE CRAWL SLANTS UP. TO THE NORTH A ROUND TWO
  > FOOT HOLE SLANTS DOWN.
- Items: none
- Confirmed exits: `w` → R17 West End of Long Hall (T0055) — **an exit the
  room text never mentioned**; reverse `R17 -e-> R16` confirmed T0072
- Brief revisit form: `YOU'RE AT EAST END OF LONG HALL.`
- `n` (the two-foot hole) **CLOSED T0233: it leads to R47 Crossover.** Previously: `e` (crawl up, toward R15) · `n` (two foot
  hole, down)
- Lamp required.

### R17 · West End of Long Hall
- First seen: T0055
- Text:
  > YOU ARE AT THE WEST END OF A VERY LONG FEATURELESS HALL. THE HALL JOINS UP
  > WITH A NARROW NORTH/SOUTH PASSAGE.
- Items: none
- Confirmed exits: `s` → the MAZE, all different (T0056). The maze returns here
  via `MA -d->` (T0069).
- Stated in the text: a narrow `n`/`s` passage
- Unstated but likely: `e` back along the hall to R16
- **`s` IS A MAZE MOUTH.** Do not take it carrying treasure.
- Lamp required.

## NORTH / WEST CAVE — found in run 2 (R18-R27)

Ten rooms, all first entered 2026-12-04. **This whole section existed only in
`colossal_moves.md` for a day before being written up here** — see the note at
the end of this section.

### R18 · Nugget of Gold Room
> This is a low room with a crude note on the wall. The note says, "you won't
> get it up the steps". There is a large sparkling nugget of gold here!
- Dead-end side chamber, `s` off R12.
- **The note is literal and CONFIRMED by test:** carrying the gold, `u` at R12
  returns "The dome is unclimbable." Same exit succeeds without it.
- The correct noun is **`gold`**. `nugget` is not in the vocabulary.

### R19 · Hall of the Mountain King
> You are in the Hall of the Mountain King, with passages off in all
> directions. A huge green fierce snake bars the way!
- The snake is removed by **`release bird`** (worked first try). The bird is
  not consumed — it reappears here, singing. The cage was left at R02.
- **HOSTILE: two dwarves met here and in R23 within ~10 turns.** Keep the axe.

### R28 · Bedquilt
- First seen: run 4 (table rows only); transcribed verbatim run 9
- Text:
  > You are in Bedquilt, a long east/west passage with holes everywhere. To
  > explore at random select north, south, up, or down.
- Exits: `w` → R29 · `e` → R26 · `s` → R34. **`u` is a DRAW (see below)**
- SELF-LOOPS (predictable, cost a turn, never progress): `n`, `s`, `d` — all
  answer "wound up back in the main passage". In
  `colossal_mapparse.SELF_LOOPS`.
- **`u` IS A RANDOM DRAW. MEASURED RUN 9. Do not route through it.**
  The map recorded `u` → R25 Dusty Rock Room from ONE observation, and run 8's
  audit then removed it from the Rule 19 blocklist, arguing that blocking it
  "trusts the room's ADVERTISEMENT over the OBSERVATION — Rule 21b inverted —
  and it cost a real edge on the main corridor west."
  **That audit was WRONG.** Run 9 sent `u` from R28 expecting R25 and arrived
  in a room that is not R25 and was not in the map at all:
  "You are in a secret n/s canyon above a sizable passage."
- **One observation of a draw looks exactly like an edge.** That is the whole
  difficulty: `R28 u -> R25` was recorded because it happened once, and
  happening once is what a draw does. The room's advertisement was the better
  evidence here, and "advertisement is not evidence" was applied too broadly.
  The correct reading: an advertisement is not PROOF of an exit, but a room
  that explicitly says it dispatches you at random is making a claim about its
  MECHANIC, and a single contrary sample does not refute it.
- Sequence of errors on this one edge, worth keeping because it reversed three
  times: run 7 desynced Leg B through it; run 7's hurried blocklist blocked it;
  run 8's audit UNBLOCKED it as over-blocking; run 9 wrote "only e and w are
  deterministic", then reverted that on the strength of run 8's audit, then
  sent `u` and desynced exactly as run 7 had.
- **An advertisement is not evidence, in either direction.** R64 Witt's End
  advertises "all directions" and every one is a draw; R27 Shell Room names
  three passages and "every ADVERTISED exit walked" is not the same claim as
  mapped; R49 names three crawls and four of its unadvertised directions are
  now closed by test. Go by what was sent and what came back.

### R29 · Swiss Cheese Room
- First seen: run 4 (table rows only); transcribed verbatim run 9
- Text:
  > You are in a room whose walls resemble Swiss Cheese. Obvious passages go
  > west, east, ne, and nw. Part of the room is occupied by a large bedrock
  > block.
- Exits: `w` → R31 (T0316) · `e` → R28
- Run 9 took a dwarf here and could not shed it over five rooms of walking;
  the fight that followed killed the run (Rule 46).

### R31 · East End of Twopit Room  ← the lip of the ☠ R38 trap
- First seen: T0316, via R29 Swiss Cheese `w`
- Text:
  > You are at the east end of the twopit room. The floor here is littered
  > with thin rock slabs, which make it easy to descend the pits... the only
  > big one is on the wall directly over the west pit where you can't get to
  > it.
- Exits: `w` → R32 (T0317) · `d` → R38, the east pit and the OIL (T0376)
- **`d` from here is the move that killed run 8.** R38 below has ONE exit; a
  dwarf followed down and blocked it. The decision is made standing HERE, so
  this is the room a pre-move check has to be able to identify.
- Added as a section in run 8: R31 existed only as table rows, so
  `colossal_log._rooms_by_title` could not match the game's own reply to it
  and `colossal_premove.py` could not infer the room you are deciding from.
  Several rooms are still in that state — see the note under R38.

### R38 · East Pit (Twopit Room)  ← ☠ ONE-EXIT TRAP
- First seen: T0376, via R31 East End of Twopit `d`
- Text:
  > You are at the bottom of the eastern pit in the twopit room. There is a
  > small pool of oil in one corner of the pit.
- Revisit text (brief form): `You're in east pit.`
- **`fill bottle` here yields OIL, not water.** The iron door's key.
- Exits: `u` → R31. **`d` and `w` are WALLS** (T0380, T0379).
- **☠ ONE EXIT. This room killed run 8.** A dwarf followed me down, blocked
  the single `u`, and there was nowhere else to go. `colossal_ask.py danger
  R38` has printed the correct warning since run 6 — the failure was never
  that the knowledge was missing, it was that nothing made it appear at the
  moment of the decision. The ingest guard now fires on its own.
- Added as a section in run 8: R38 existed only as a table row, so the guard
  could neither identify the room nor count its exits.

### R45 · Jumble of Rock
- First seen: T0300 (region opened from Y2 `e`)
- Text:
  > You are in a jumble of rock, with cracks everywhere.
- Items: none
- Reached by Y2 (R21) `e`, through the "wall of broken rock" — **which is an
  exit, not scenery.** `u` reaches R12 Hall of Mists.
- Added as a section in run 7: R45 existed only as a table row, so the ingest
  guard could not match its text and flagged this room as possibly-new every
  time it was crossed. It sits on the main `plugh e u` route, so that was
  every single run.

### R47 · Crossover
- First seen: T0231
- Text:
  > You are at a crossover of a high n/s passage and a low e/w one.
- Items: none
- **A HUB** — the link between the Mt King region and the run-1 Hall of Mists
  chain. Confirmed exits: `e` → R23 West Side Chamber (T0238) · `w` → R16
  East End of Long Hall (T0232) · `s` → R17 West End of Long Hall (T0236) ·
  `n` → R48 Dead End (T0234).
- **☠ The pirate robbed run 7 here (T0682)**, one move after `get coins` at
  R23. Not a maze. See "THE PIRATE TOOK THE DIAMONDS" for the corrected rule.
- Added as a section in run 7: R47 existed only as a table row, so the
  ingest guard could not recognise its name and reported this hub as
  possibly-unmapped every time it was entered.

### R20 · Low N/S Passage
> You are in a low n/s passage at a hole in the floor. The hole goes down to an
> e/w passage. There are bars of silver here!
- **Bars of silver** (taken). Noun `silver` correct first try.
- The hole in the floor goes down to R24.

### R21 · Y2
> You are in a large room, with a passage to the south, a passage to the west,
> and a wall of broken rock to the east. There is a large "Y2" on a rock.
- **`plugh` teleports R21 <-> R02 Well House, both ways.** This is the route
  that defeats the dome.
- A dwarf's thrown axe was found here. **West passage and the broken rock east
  are unexplored.**

### R22 · South Side Chamber
> You are in the south side chamber. There is precious jewelry here!
- **Precious jewelry** (taken). Noun `jewelry` correct first try.

### R23 · West Side Chamber of the Hall of the Mountain King
> A passage continues west and up here. There are many coins here!
- **Many coins** (taken). Noun `coins` correct first try.
- **West and up are UNEXPLORED.**

### R24 · Dirty Passage
> You are in a dirty broken passage. To the east is a crawl. To the west is a
> large passage. Above you is a hole to another passage.
- East crawl unexplored.

### R25 · Dusty Rock Room
> You are in a large room full of dusty rocks. There is a big hole in the
> floor. There are cracks everywhere, and a passage leading east.

### R26 · Complex Junction  ← major hub
> A low hands and knees passage from the north joins a higher crawl from the
> east to make a walking passage going west. There is also a large room above.
- **Gateway to the western cave. West, east and up are UNEXPLORED.**
- Surface is five moves away: `u` `e` `u` `n` `plugh`.

### R27 · Shell Room
> The floor and walls are littered with bits of shells imbedded in the stone.
> A shallow passage proceeds downward, and a somewhat steeper one leads up.
> There is an enormous clam here with its shell tightly closed.
- **SOLVED.** With the trident in hand, `open clam` gives: "A glistening pearl
  falls out of the clam and rolls away. Goodness, this must really be an
  oyster... it has now snapped shut again."
- **THE PEARL DOES NOT STAY HERE.** It rolls down TWO rooms: `d` to R42 Long
  Sloping Corridor (not there), then `d` again to R43 Cul-de-Sac. A `get pearl`
  in the wrong room answers "I see no pearl here" and costs a turn.

### WESTERN CAVE — R28-R34, found 2026-12-04

Reached from R26 Complex Junction going west.

| Room | Description / contents |
|---|---|
| **R28 Bedquilt** | "a long east/west passage with holes everywhere. To explore at random select north, south, up, or down." The game itself warns it is random. n/s/u/d all unexplored. |
| **R29 Swiss Cheese Room** | "walls resemble Swiss Cheese. Obvious passages go west, east, ne, and nw. Part of the room is occupied by a large bedrock block." `ne` unexplored. |
| **R30 Soft Room** | Heavy curtains, thick pile carpet, moss ceiling. **A small velvet pillow — TAKEN.** |
| **R31 East End of Twopit Room** | Thin rock slabs make the pits easy to descend. A big hole high on the wall over the west pit. East pit unexplored. |
| **R32 West End of Twopit Room** | The beanstalk now pokes out of the west pit. |
| **R33 West Pit** | **The plant.** Large hole in the wall 25 feet up. |
| **R34 Slab Room** | Immense fallen slab. East and west passages are blocked by boulders. **`n` -> R28 Bedquilt (walked).** `u` still unexplored. |

**THE PLANT (R33) — SOLVED, TWO WATERINGS.** `water plant` took it from a
tiny plant to a **12-foot beanstalk**, which then bellows for more. The bottle
is empty after each watering. **A SECOND watering makes it climbable — this is
OBSERVED, not inferred: a previous run watered twice and the climb worked**
(and `R33 climb -> R35` is recorded as walked in run 5). The earlier
`[inferred, classic]` hedge on this line is removed.

**Cost of the second watering, measured by the router:** the nearest
*verified* water is the surface stream — `R33 -> R02` is 9 moves
(`u w n e u e u n plugh`) and `R02 -> R33` is 10, so **19 moves plus a
`fill bottle`** per refill. R66 Bottom of Stream Pit is 8/9 moves each way
(17 round trip) and would save only two moves, and **filling there has never
been tested** — do not build a plan on it, though it is worth one probe since
R66 has five untried core directions anyway. **SUPERSEDED 2026-12-06:** the
source flags R66 (loc 38) as water, R24 has a `bedquilt` place-word to R28,
and with both the planner's leg 2 refills at R66 (chain 180125Z: 288 vs 298
projected turns; engine 452/800 at 350 vs 416/800, deaths 323 vs 341). First
live use of the R66 fill and of R24 `bedquilt` verifies them. R40 Cavern with Waterfall is a
water source but sits ABOVE the beanstalk, so it cannot help open it.

**VERIFIED RETURN ROUTE, western cave to surface — 6 moves:**
`R34/R32 ... -> R28 Bedquilt -e-> R26 Complex Junction -u-> R25 Dusty Rock
-e-> R24 Dirty Passage -u-> R20 Low N/S -n-> R21 Y2 -plugh-> R02 Well House.`
Every edge walked in this direction. This is the lifeline out of the west.

**Loops confirmed, so nobody retries them:**
- R28 Bedquilt `s` → "crawled around in some little holes and wound up back in
  the main passage" → R28 itself. **A dwarf appeared on this move.**
- R29 Swiss Cheese `nw` → "crawled around in some little holes and wound up
  back in the main passage" → R29 itself.
- R34 Slab Room `s` → R32 West End of Twopit Room.

### ABOVE THE TWOPIT ROOM — R35-R37, found 2026-12-04

Reached by growing and climbing the beanstalk in R33 West Pit.

| Room | Description / contents |
|---|---|
| **R35 Narrow Corridor** | "a long, narrow corridor stretching out of sight to the west. At the eastern end is a hole through which you can see a profusion of leaves." The hole is the top of the beanstalk. |
| **R36 Giant Room** | Ceiling too high for the lamp. Cavernous passages east, north, south. **"fee fie foe foo" scrawled on the west wall** — in classic that returns the eggs to the nest. **A large nest full of GOLDEN EGGS — TAKEN.** `s` exit unexplored. |
| **R37 Immense N/S Passage** | "The way north is barred by a massive, rusty, iron door." **OIL IS NOW IN HAND** — this is the next thing to try. |
| **R38 East Pit** (Twopit Room) | "There is a small pool of oil in one corner of the pit." `fill bottle` here yields **oil**, not water. The door's key. |
| **R40 Cavern with Waterfall** | "a magnificent cavern with a rushing stream, which cascades over a sparkling waterfall into a roaring whirlpool which disappears through a hole in the floor." **JEWEL-ENCRUSTED TRIDENT — TAKEN.** Exits south (through the door) and **west, unexplored**. **A WATER SOURCE** — the nearest one to the plant that is not the surface. |
| **R41 Steep Incline** | "You are at the top of a steep incline above a large room. You could climb down here, but you would not be able to climb up. There is a passage leading back to the north." **ONE-WAY DOWN** to R49 (taken in run 5; planner routes it since 2026-12-07: M3tweaked leg 4 R40 `w`, R41 `d`/`climb`, R49 `bedquilt`). West of R40; return is `n`. |
| **R42 Long Sloping Corridor** | "a long sloping corridor with ragged sharp walls." Below the Shell Room. The pearl is NOT here — it rolls one further down. |
| **R43 Cul-de-Sac** | Below R42. **Where the pearl comes to rest.** The TASTY FOOD was dropped here to free a carry line — retrieve it before the bear, if there is a bear. |
| **R47 Crossover** | "a crossover of a high n/s passage and a low e/w one." **A HUB.** `e` R23 West Side Chamber · `w` R16 · `s` R17 · `n` a dead end. **This is the link between the Mt King region and the run-1 Hall of Mists chain.** |
| **R48 Dead End** | North of the Crossover. "Dead end". Nothing. |
| **R45 Jumble of Rock** | Y2 `e`, through the "wall of broken rock" — **which is an exit, not scenery.** "You are in a jumble of rock, with cracks everywhere." `u` reaches Hall of Mists. |
| **R46 Window on Pit** | Y2 `w`. A low window over a huge pit, mist thickening to the right, marks in the dust, and a shadowy figure at a similar window 25 feet across. **No treasure.** Atmosphere in the main game. |
| **R44 Arched Hall** | Shell Room `u`. "A coral passage once continued up and east from here, but is now blocked by debris. The air smells of sea water." **DEAD END — nothing here.** |
| **R39 Cave-in Dead End** | Whole description: "The passage here is blocked by a recent cave-in." Reached by `e` from the Giant Room. `d` and `w` refused; **only `s` leaves**, back to the Giant Room. Nothing here. |

**THE IRON DOOR IS THE NEXT PUZZLE.** It needs **oil** `[inferred, classic]`
and the bottle is empty — the water went into the plant. **The same bottle
serves both puzzles**, so they compete.

Suspected oil source `[inferred, classic, UNVERIFIED]`: the **East Pit** of the
Twopit Room, already on our unexplored list and directly on the route home.

**GIANT ROOM EXIT TRAP:** you arrive from the Narrow Corridor going `w`, but
`e` does NOT take you back — it dead-ends at the cave-in. **Leave by `s`.**
Four turns were lost to this.

**When lost, `check stats` names the room for free.** In the cave-in dead end
its Room field printed the cave-in sentence itself, which is how the room was
identified without spending turns probing directions.

**How to climb the beanstalk — hard-won:** stand IN R33 West Pit and send the
single word `climb`. From the rim it answers "I don't know how to apply that
word here"; `climb beanstalk` answers "I don't understand that!".

### Connections confirmed in run 2

| From | Dir | To | Reverse confirmed? |
|---|---|---|---|
| R12 Hall of Mists | `s` | R18 Nugget Room | T0164 | yes — R18 `n` -> R12 |
| R12 Hall of Mists | `n` | R19 Hall of Mt King | T0176 | **NO — see warning below** |
| R19 Hall of Mt King | `n` | R20 Low N/S Passage | T0178 | yes — R20 `s` -> R19 |
| R19 Hall of Mt King | `s` | R22 South Side Chamber | T0182 | yes — R22 `n` -> R19 |
| R19 Hall of Mt King | `w` | R23 West Side Chamber | T0226 | yes — R23 `e` -> R19 |
| R20 Low N/S Passage | `n` | R21 Y2 | T0179 | yes — R21 `s` -> R20 |
| R20 Low N/S Passage | `d` | R24 Dirty Passage | T0247 | not tested |
| R21 Y2 | `plugh` | R02 Well House | T0180 | yes, both directions |
| R24 Dirty Passage | `w` | R25 Dusty Rock Room | T0192 | not tested |
| R25 Dusty Rock Room | `d` | R26 Complex Junction | T0193 | not tested |
| R26 Complex Junction | `n` | R27 Shell Room | T0194 | not tested |
| R26 Complex Junction | `w` | R28 Bedquilt | T0250 | not tested |
| R28 Bedquilt | `w` | R29 Swiss Cheese Room | T0254 | not tested |
| R29 Swiss Cheese | `e` | R30 Soft Room | — | yes — R30 `w` -> R29 |
| R29 Swiss Cheese | `w` | R31 East End Twopit | T0316 | not tested |
| R31 East End Twopit | `w` | R32 West End Twopit | T0317 | not tested |
| R32 West End Twopit | `d` | R33 West Pit | T0318 | yes — R33 `u` -> R32 |
| R32 West End Twopit | `w` | R34 Slab Room | T0321 | yes — R34 `s` -> R32 |
| R33 West Pit | `climb` | R35 Narrow Corridor | T0384 | not tested |
| R35 Narrow Corridor | `w` | R36 Giant Room | T0385 | not tested |
| R36 Giant Room | `n` | R37 Immense N/S Passage | T0387 | yes — R37 `s` -> R36 |
| R23 West Side Chamber | `w` | R47 Crossover | T0231 | yes — R47 `e` -> R23 |
| R47 Crossover | `w` | R16 East End of Long Hall | T0232 | not tested |
| R16 East End of Long Hall | `n` | R47 Crossover | T0233 | n/a — the hole is one-way into the hub |
| R47 Crossover | `n` | R48 Dead End | T0234 | yes — R48 `s` -> R47 |
| R47 Crossover | `s` | R17 West End of Long Hall | T0236 | yes — R17 `n` -> R47 |
| R47 Crossover | `e` | R23 West Side Chamber | T0238 | yes |
| R21 Y2 | `w` | R46 Window on Pit | T0212 | yes — R46 `e` -> R21 |
| R46 Window on Pit | `e` | R21 Y2 | T0213 | yes |
| R21 Y2 | `e` | R45 Jumble of Rock | T0214 | not tested |
| R45 Jumble of Rock | `u` | R12 Hall of Mists | T0215 | not tested |
| R12 Hall of Mists | `d` | R19 Hall of the Mountain King | T0216 | not tested |
| R37 Immense N/S Passage | `n` | R40 Cavern with Waterfall | T0389 | not tested — **requires `oil door` first** |
| R40 Cavern with Waterfall | `w` | R41 Steep Incline | — | yes — R41 `n` -> R40 |
| R27 Shell Room | `d` | R42 Long Sloping Corridor | T0402 | not tested |
| R27 Shell Room | `u` | R44 Arched Hall (dead end) | — | yes — R44 `d` -> R27 |
| R42 Long Sloping Corridor | `d` | R43 Cul-de-Sac (pearl) | T0403 | not tested |
| R40 Cavern with Waterfall | `s` | R37 Immense N/S Passage | T0392 | **walked, but only inside a BATCHED log entry — see note below** |
| R43 Cul-de-Sac | `u` | R42 Long Sloping Corridor | T0406 | **walked, batched entry only** |
| R42 Long Sloping Corridor | `u` | R27 Shell Room | T0407 | **walked, batched entry only** |
| R27 Shell Room | `s` | R26 Complex Junction | T0408 | **derived at T0291, WALKED AND CONFIRMED at T0408** |
| R36 Giant Room | `s` | R35 Narrow Corridor | T0394 | **NO — R35 `w` goes to R36, but R36 `e` does NOT return** |
| R36 Giant Room | `e` | R39 Cave-in Dead End | — | no — R39 `s` -> R36 |
| R35 Narrow Corridor | `d` | R33 West Pit | T0395 | not tested |
| R31 East End Twopit | `d` | R38 East Pit (OIL) | T0376 | yes — R38 `u` -> R31 |
| R32 West End Twopit | `e` | R31 East End Twopit | T0375 | yes |
| R34 Slab Room | `n` | R28 Bedquilt | T0322 | not tested — **a shortcut; Slab `n` was listed unexplored** |
| R28 Bedquilt | `e` | R26 Complex Junction | T0256 | yes — R26 `w` -> R28 |
| R26 Complex Junction | `u` | R25 Dusty Rock Room | T0257 | yes — R25 `d` -> R26 |
| R25 Dusty Rock Room | `e` | R24 Dirty Passage | T0258 | yes — R24 `w` -> R25 |
| R24 Dirty Passage | `u` | R20 Low N/S Passage | T0259 | yes — R20 `d` -> R24 |
### ⚠ THREE EDGES THAT NEARLY STRANDED THE TRIDENT AND PEARL

**R40 `s`, R43 `u` and R42 `u` were walked on 2026-12-04 and were MISSING from
this file until the route planner refused to route out of those rooms.**

Without them R40/R41 form a sink and R42/R43 have no exits at all, so a planner
reading this map concludes that **entering the waterfall cavern strands the
run** and drops the trident and pearl from the plan. Both treasures are in fact
banked — the map was wrong, not the game.

**Why they were missing is the §13 failure, and this is the concrete cost of
it.** Those moves were sent inside batched log entries — T0203 records
`drop trident / w / n / get trident / fill bottle / s / s / s / d / ...` as ONE
entry. The individual transitions were never written down anywhere, so they
never reached the map. **Batching the log did not just cost verification, it
destroyed map data.**

They are restored above from known play and marked unverifiable, because the
batched entries cannot prove them individually and inventing a turn id to make
a checker green would be worse than an honest gap.

### R27 `s` -> R26 — RECOVERED FROM THE LOG, NOT WALKED AGAIN

The route planner found that R27, R42, R43 and R44 form a **closed pocket**:
one entrance (R26 `n`), and no recorded way out. On that map, walking in for
the pearl strands the run. But we DID walk out — the trident and pearl are
banked — so the exit existed and was never written down. Another batching
casualty (§13).

**It did not need re-walking. It is uniquely determined by T0204.** That entry
reads `u / u / s / u / e / u / n / plugh` from R43, ending in R02. The first
two `u`s are R43 -> R42 -> R27. Then `s`, then `u e u n`, then `plugh`.

Searching the whole known graph, **R26 is the ONLY room from which `u e u n`
reaches R21** (R26 `u` R25, R25 `e` R24, R24 `u` R20, R20 `n` R21, then
`plugh` home). So the `s` landed in R26 and nowhere else is consistent.

**This row deliberately cites NO turn id, and that is not an oversight.**
Citing T0204 made `colossal_check.py` fail, correctly: it compares a cited
turn's `Room after` against the edge destination, and T0204's `Room after` is
R02 — the end of a 12-command batch, not the result of the `s`. A batched
entry cannot verify any single edge inside it. Marking the row with a turn id
it does not support would have bought a green check with a false claim, which
is the §13 failure wearing a checkmark.

**UPDATE — the derivation was correct.** Run 3 leg 1 walked R27 `s` at T0408
and arrived at the complex junction, exactly as reconstructed. The Shell Room's
own text also reads "A low hands and knees passage enters from the south",
independently confirming it. The row now carries that turn id.

This is worth keeping as a method note: **a batched log entry is not useless,
it is just not self-verifying.** Where a command sequence is recorded whole,
the individual transitions can sometimes be recovered by walking the suffix
against the known graph and finding the unique room that fits. That is how
this edge came back. It does not license guessing — the reconciliation
produced exactly one candidate out of 55 rooms, and anything less than unique
should stay unrecorded.

### ONE-OFF BACKFILL, 2026-12-05 — 26 rows upgraded from the log

**Most "unverified" edges were never uncertain. They were badly logged.**

Run 2 batched up to 25 commands into a single log entry (§13), so edges that
had been walked many times carried no citable turn id and the checker could
not confirm them. That is a record-keeping failure, not doubt about the cave.

Run 3 logged **one entry per command**, which made those same edges citable
at last. A mechanical pass matched every turn-less map row against the log on
**command + room-before + room-after**, and wrote in the turn id where an
exact match existed:

| | |
|---|---|
| rows already carrying a turn id | 63 |
| **rows upgraded from the log** | **26** |
| rows still unverifiable | 4 |

Planner edge confidence went from **61 verified / 44 unverified** to
**89 verified / 17 unverified**.

**This was a backfill, not an amnesty.** Nothing was marked verified by
decree; every upgraded row cites a real entry that can be re-checked, and
`colossal_check.py` validates all of them on every run. Batched entries were
deliberately skipped as proof, because a 25-command blob cannot verify any
single edge inside it.

**The four rows that remain turn-less are genuinely unwalked** — side rooms
and dead ends that run 3 never entered: R29 `e` to the Soft Room, R40 `w` to
the Steep Incline, R27 `u` to the Arched Hall, R36 `e` to the Cave-in Dead
End. They keep the dash. The remaining unverified count in the planner also
includes reverse-column and prose-derived edges, which have no turn id by
nature.

**The rule stands unchanged for everything from here on:** an edge is
verified when it cites a turn id that exists in the log, and nothing else
counts. The one-off fixed the backlog; it did not relax the standard.

### ⚠ ASYMMETRY WARNING — the planning error of run 2

**THE GAME WARNS ABOUT THIS ITSELF, IN `help`:** *"cave passages turn a lot,
and that leaving a room to the north does not guarantee entering the next from
the south."* That text was one free command away for ~130 turns and was not
read until after the error. See `colossal_workflow.md` §11.


**`n` from R12 reaches R19, but `s` from R19 does NOT return to R12** — it
opens R22 instead. A collection route was planned on the assumption that it
would, and the assumption was never checked against the "reverse confirmed"
column that exists in this file precisely for that purpose.

**There is still no known direct route from R19 back to R12.** The gold had to
be fetched by the old surface approach (`xyzzy`, `w`, `w`, `w`, `d`).

Cost that time was one wasted turn, and it happened to uncover a treasure. In
the maze or above a pit it would not have ended that way.

### Why this section was a day late

Every one of these rooms was recorded in `colossal_moves.md` as it was found,
and none reached this file until the user asked how many rooms we had mapped.
**The log is append-only and 190 entries long; the map is the artifact anyone
would actually read.** Logging is not mapping. When a new room is found, both
files get written, in the same turn.

## MAZE (all different) — mapped by exact wording

> **THE MAZE IS NOT FINISHED — proved T0447.** For a long time this file
> implied the eight rooms below were the whole all-different maze, and
> `colossal_route.py` excluded maze rooms from the frontier with the comment
> "the maze is mapped". The very FIRST probe of the first maze sortie, `d`
> from MD, landed in a ninth room. Assume there are more.
>
> **The near-misses are the hazard.** MI reads "a maze of TWISTING LITTLE
> passages"; MA is "TWISTY LITTLE", MC is "LITTLE TWISTING". Three distinct
> rooms separated only by word order. Transcribe character-exact, compare
> mechanically, and never identify a maze room by eye.

**The room descriptions differ by word order, and that is the only room
identity available.** Transcribe them character-exact. Do not paraphrase,
reorder, or normalise — doing so destroys the identifier.

> **CASE WARNING (T0084).** These are recorded in UPPERCASE because that is how
> the bot spoke for the first 83 turns. The owner has since disabled uppercase
> output to dodge Facebook spam detection, so replies now arrive in mixed case.
> **Compare case-insensitively.** A literal match would now fail on every row
> and the maze map would silently stop working — not with an error, but with
> rooms matching nothing.
>
> Word ORDER is the identifier. Case is not, and never was.

| ID | Exact text (after "YOU ARE IN ") | First seen |
|---|---|---|
| MA | `A MAZE OF TWISTY LITTLE PASSAGES, ALL DIFFERENT.` | T0056 |
| MB | `A MAZE OF LITTLE TWISTY PASSAGES, ALL DIFFERENT.` | T0057 |
| MC | `A MAZE OF LITTLE TWISTING PASSAGES, ALL DIFFERENT.` | T0058 |
| MD | `A TWISTING MAZE OF LITTLE PASSAGES, ALL DIFFERENT.` | T0059 |
| ME | `A TWISTY LITTLE MAZE OF PASSAGES, ALL DIFFERENT.` | T0061 |
| MF | `A LITTLE MAZE OF TWISTING PASSAGES, ALL DIFFERENT.` | T0062 |
| MG | `A LITTLE TWISTY MAZE OF PASSAGES, ALL DIFFERENT.` | T0064 |
| MH | `A TWISTING LITTLE MAZE OF PASSAGES, ALL DIFFERENT.` | T0065 |
| MI | `A MAZE OF TWISTING LITTLE PASSAGES, ALL DIFFERENT.` | **T0447 — NEW.** ~~keys on the floor as a marker (T0449)~~ **GONE — see marker note below** |
| MJ | `A TWISTY MAZE OF LITTLE PASSAGES, ALL DIFFERENT.` | **T0450 — NEW, run 3 leg 2** |
| MK | `A LITTLE MAZE OF TWISTY PASSAGES, ALL DIFFERENT.` | **T0453 — NEW, run 3 leg 2** |

> **DROPPED MARKERS DO NOT SURVIVE A RESTART (T0619).** This file recorded
> "THE KEYS ARE ON THE FLOOR HERE as a marker" at MI as though it were a
> property of the room. Run 7 walked into MI and the floor was bare. Nothing
> stole them: `new adventure` rebuilt the world, and every object went back
> to its original place. A marker identifies a room **within one run only**.
> Any object-placement line in this file is a fact about the run that wrote
> it, not about the cave — read every one with the run it came from.

**Near-identical pairs — read these character by character:**
- ME `A TWISTY LITTLE MAZE OF` vs MH `A TWISTING LITTLE MAZE OF` (TWISTY/TWISTING)
- MB `OF LITTLE TWISTY` vs MC `OF LITTLE TWISTING` (TWISTY/TWISTING)

**ME vs MG is the dangerous pair:** `A TWISTY LITTLE MAZE OF` versus
`A LITTLE TWISTY MAZE OF`. Two words transposed. Misread these and the map
silently merges two rooms.

**MB and MC differ by four letters** (TWISTY / TWISTING). Read them slowly.
**MC and MD use the same words in a different arrangement** — the modifier
moves around the whole phrase, so differences are not always adjacent.

### Maze connections

| From | Command | To | Turn | Notes |
|---|---|---|---|---|
| R17 West End of Long Hall | `s` | MA | T0056 | entrance. **Executed T0056, identity CONFIRMED T0057** — at T0056 the room was logged only as 'a maze room'; it became MA once a second, differently-worded room proved the texts are unique. |
| MA | `n` | MB | T0057 | does NOT reverse the entrance |
| MB | `s` | MC | T0058 | does NOT reverse MA->n->MB either |
| MC | `u` | MD | T0059 | up does not leave the maze |
| MD | `u` | **MA** | T0060 | **first confirmed revisit — cycle closed** |
| MA | `u` | ME | T0061 | |
| ME | `u` | MF | T0062 | |
| MF | `u` | **MB** | T0063 | second revisit |
| MB | `u` | MG | T0064 | **leaves the six-room loop** |
| MG | `u` | MH | T0065 | |
| MH | `u` | **MC** | T0066 | **closes the `u` cycle over all 8 known rooms** |
| MD | `d` | **MI** | T0447 | **NEW EDGE — the first probe of leg 2 found a ninth maze room** |
| MI | `u` | **MJ** | T0450 | **NEW EDGE — the second probe found a tenth** |
| MJ | `d` | **MH** | T0451 | **NEW EDGE — the branch REJOINS the known maze here** |
| MH | `d` | **MJ** | T0452 | **NEW EDGE — and it is also `d`, so MH and MJ link by DOWN in both directions** |
| MJ | `u` | **MK** | T0453 | **NEW EDGE — a third new room, found by the fourth probe** |
| MK | `d` | **MB** | T0454 | **NEW EDGE — the branch rejoins the ring a second time** |
| MB | `d` | **ME** | T0455 | **NEW EDGE — the DOWN directions were never probed in run 2** |
| ME | `d` | **MK** | T0456 | **NEW EDGE — closes a second cycle: MB d ME d MK d MB, all DOWN** |
| MK | `n` | **MD** | T0457 | **NEW EDGE — the first NORTH probe in the maze, and it hit** |
| MD | `s` | **MF** | T0458 | **NEW EDGE — second compass probe, second hit** |
| MF | `e` | **MD** | T0459 | **NEW EDGE — MD/MF link both ways by DIFFERENT directions** |
| MD | `w` | **MK** | T0460 | **NEW EDGE — fourth compass probe, fourth hit** |
| MK | `ne` | **MG** | T0461 | **NEW EDGE — the first DIAGONAL probe in the maze** |
| MG | `sw` | **MC** | T0462 | **NEW EDGE — second diagonal, also a hit** |
| MA | `ne` | **MD** | T0606 | **NEW EDGE — run 7, Probe Block 2, first diagonal** |
| MD | `nw` | **MC** | T0607 | **NEW EDGE — run 7** |
| MC | `se` | **MG** | T0608 | **NEW EDGE — run 7** |
| MG | `sw` | **MC** | T0609 | **RE-CONFIRMED** run 7, independently of T0462. This probe was the control: it reproduced a known edge, which is what licenses trusting the three new rows above it. |
| MC | `ne` | **MK** | T0610 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MK | `nw` | **MA** | T0611 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MA | `se` | **MH** | T0612 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MH | `sw` | **MF** | T0613 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MF | `ne` | **MJ** | T0614 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MJ | `nw` | **MG** | T0615 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MG | `se` | **MA** | T0616 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MA | `sw` | **MK** | T0617 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MK | `se` | **MF** | T0618 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MF | `sw` | **MI** | T0619 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MI | `ne` | **ME** | T0620 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| ME | `nw` | **MB** | T0621 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MB | `se` | **MJ** | T0622 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MJ | `sw` | **MD** | T0623 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MD | `ne` | **MH** | T0624 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MH | `nw` | **MK** | T0625 | **NEW EDGE — run 7, Probe Block 2 diagonal sweep** |
| MK | `sw` | **MJ** | T0626 | **NEW EDGE — run 7** |
| MJ | `nw` | **MG** | T0627 | RE-CONFIRMED (first seen T0615) |
| MG | `se` | **MA** | T0628 | RE-CONFIRMED (first seen T0616) |
| MA | `ne` | **MD** | T0629 | RE-CONFIRMED (first seen T0606) |
| MD | `sw` | **ME** | T0630 | **NEW EDGE — run 7** |
| ME | `nw` | **MB** | T0631 | RE-CONFIRMED (first seen T0621) |
| MB | `se` | **MJ** | T0632 | RE-CONFIRMED (first seen T0622) |
| MJ | `ne` | **MB** | T0633 | **NEW EDGE — run 7** |
| MB | `nw` | **MI** | T0634 | **NEW EDGE — run 7, `nw` sweep** |
| MI | `nw` | **MD** | T0635 | **NEW EDGE — run 7, `nw` sweep** |
| MD | `nw` | **MC** | T0636 | RE-CONFIRMED (first seen T0607) |
| MC | `nw` | **MF** | T0637 | **NEW EDGE — run 7, `nw` sweep** |
| MF | `nw` | **MH** | T0638 | **NEW EDGE — run 7, `nw` sweep** |
| MH | `nw` | **MK** | T0639 | RE-CONFIRMED (first seen T0625) |
| MK | `nw` | **MA** | T0640 | RE-CONFIRMED (first seen T0611) |
| MA | `nw` | **MJ** | T0641 | **NEW EDGE — run 7. MA's four diagonals are now COMPLETE.** |
| MJ | `nw` | **MG** | T0642 | RE-CONFIRMED (first seen T0615) |
| MG | `nw` | **ME** | T0643 | **NEW EDGE — run 7. This closes `nw`: all 11 rooms' nw exits are now known.** |
| ME | `se` | **MI** | T0644 | **NEW EDGE — run 7, `se` sweep** |
| MI | `se` | **MK** | T0645 | **NEW EDGE — run 7, `se` sweep** |
| MK | `se` | **MF** | T0646 | RE-CONFIRMED (first seen T0618) |
| MF | `se` | **ME** | T0647 | **NEW EDGE — run 7, `se` sweep** |
| ME | `se` | **MI** | T0648 | RE-CONFIRMED (T0644, same run) |
| MI | `se` | **MK** | T0649 | RE-CONFIRMED (T0645, same run). ME→MI→MK→MF→ME is a closed `se` 4-cycle; further `se` walking from inside it teaches nothing. |
| MK | `ne` | **MG** | T0650 | RE-CONFIRMED (first seen T0461) |
| MG | `ne` | **MI** | T0651 | **NEW EDGE — run 7, `ne` sweep** |
| MI | `ne` | **ME** | T0652 | RE-CONFIRMED (first seen T0620) |
| ME | `ne` | **MC** | T0653 | **NEW EDGE — run 7, `ne` sweep** |
| MC | `ne` | **MK** | T0654 | RE-CONFIRMED (first seen T0610) |
| MK | `ne` | **MG** | T0655 | RE-CONFIRMED |
| MG | `ne` | **MI** | T0656 | RE-CONFIRMED (T0651, same run) |
| MI | `ne` | **ME** | T0657 | RE-CONFIRMED. MK→MG→MI→ME→MC→MK is a closed `ne` 5-cycle. Turn 117, lamp 216, score 63, verified by `check stats`. |
| ME | `sw` | **MG** | T0658 | **NEW EDGE — run 7, `sw` sweep** |
| MG | `sw` | **MC** | T0659 | RE-CONFIRMED (first seen T0462) |
| MC | `sw` | **MB** | T0660 | **NEW EDGE — run 7, `sw` sweep** |
| MB | `sw` | **MA** | T0661 | **NEW EDGE — run 7, `sw` sweep** |
| MA | `sw` | **MK** | T0662 | RE-CONFIRMED (first seen T0617) |
| MK | `sw` | **MJ** | T0663 | RE-CONFIRMED (first seen T0626) |
| MJ | `se` | **MC** | T0664 | **NEW EDGE — run 7** |
| MC | `se` | **MG** | T0665 | RE-CONFIRMED (first seen T0608) |
| MG | `ne` | **MI** | T0666 | RE-CONFIRMED (first seen T0651) |
| MI | `sw` | **MH** | T0667 | **NEW EDGE — run 7. This closes `sw`: all 11 rooms known.** |
| MH | `se` | **MD** | T0668 | **NEW EDGE — run 7** |
| MD | `ne` | **MH** | T0669 | RE-CONFIRMED (first seen T0624) |
| MH | `se` | **MD** | T0670 | RE-CONFIRMED (T0668, same run) |
| MD | `se` | **MB** | T0671 | **NEW EDGE — run 7. This closes `se`: all 11 rooms known.** |
| MB | `ne` | **MF** | T0672 | **NEW EDGE — run 7** |
| MF | `ne` | **MJ** | T0673 | RE-CONFIRMED (first seen T0614) |
| MJ | `ne` | **MB** | T0674 | RE-CONFIRMED (first seen T0633) |
| MB | `nw` | **MI** | T0675 | RE-CONFIRMED (first seen T0634) — routing leg, predicted before sending |
| MI | `sw` | **MH** | T0676 | RE-CONFIRMED (T0667) — routing leg, predicted before sending |
| MH | `ne` | **MA** | T0677 | **NEW EDGE — run 7. THE LAST OF THE 44. Every diagonal of every all-different maze room is now mapped.** |
| MC | `d` | **MA** | T0067 | **executed T0067, CONFIRMED T0068.** Silent execution — no reply; the destination was established by the `look` at T0068, not by T0067 itself. |
| MA | `d` | **R17 West End of Long Hall** | T0069 | **THE MAZE EXIT. Executed T0069, CONFIRMED T0071.** Silent execution during the rate-limit block; destination established by the `look` at T0071. |

**Maze links do not reverse.** Two tests, two failures. Do not assume any
backtrack works.

### STRUCTURAL FINDING — the diagonals are four permutations (PROVEN T0677)

**All 44 diagonals of the eleven all-different rooms are now mapped**
(run 7, T0606–T0677, 72 probes). Four facts fall out of the completed table,
and each one kills a hypothesis this file used to entertain:

| Fact | Consequence |
|---|---|
| Every one of the 44 destinations is another all-different room | **No diagonal leaves the maze.** The only exit remains `MA` `d` → R17. Probing diagonals for an escape is proven futile, not merely unpromising. |
| Not one diagonal was refused | **There are no diagonal walls in this maze.** A diagonal always costs exactly one turn and always moves you. |
| Each of `ne`/`nw`/`se`/`sw` is a *bijection* on the 11 rooms | Every room has exactly one diagonal predecessor per direction. The maze is strongly connected by diagonals alone. |
| None of the four has a fixed point | **No diagonal ever returns you to the room you left.** A diagonal is never a no-op. |

**What this means for routing:** any room reaches any other room using
diagonals alone, so a diagonal leg never needs a fallback. It also means a
diagonal probe can never be a wall-discovery, so `colossal_check.py walls`
will never gain a row from this maze's diagonals.

**What it does NOT say — a correction made before this paragraph was wrong
for more than a minute.** The draft of this finding concluded "no vending
machine was seen, so the machine must be in the all-alike maze." That
contradicts a verified record two sections up: **MV, the vending machine
dead end, was walked and used in run 6**, and it hangs off `MF` `s` — an
ORTHOGONAL exit, not a diagonal. The diagonals connect MA–MK to each other
and nothing else, so they were never going to pass MV. The §0n lesson is
exactly this: do not let a fresh negative result overwrite a positive one
that was actually observed.

**What it does say:** 72 arrivals across all eleven rooms produced no object
line of any kind, and an object in a room is announced on arrival. So no
treasure lies loose in MA–MK. The pirate's chest therefore remains where the
treasure manifest's PIRATE'S CHEST row puts it — **the all-alike maze**, by
elimination, supported by the dust message read at MV: *"not the maze where
the pirate leaves his chest."*

### STRUCTURAL FINDING — the `u` cycle (claimed T0063, retracted T0064, PROVEN T0066)

    MC -u-> MD -u-> MA -u-> ME -u-> MF -u-> MB -u-> MG -u-> MH -u-> MC

**Eight rooms, eight `u` edges, closed.** `u` is eliminated as an escape route
and can be struck off every row of the table.

**The history of this claim is the lesson, so it is kept in full:**

| Turn | Claim | Basis | Outcome |
|---|---|---|---|
| T0063 | "`u` is a closed loop / a treadmill" | 5 of 6 `u` edges known; the rest extrapolated | **FALSE** — `MB -u-> MG` left the set one move later |
| T0066 | "`u` is a closed loop" | **every** known room's `u` edge observed; all land inside | **TRUE** |

Same words, different epistemic status. A region is closed when every member
has been checked — not when several checks in a row happened to agree. Both
feel identical from the inside; the only way to tell them apart is to count
observations against assertions.

**Remaining caveat:** closed over the rooms we KNOW. A ninth room found via
another direction may have a `u` that leaves.

This is the payoff of keeping a fixed order and recording every edge: the loop
is only visible because every `u` result was written down. Wandering would have
found the same six rooms and learned nothing about how they join up.

**Room identity is confirmed workable (T0060):** after four moves we returned to
text seen before (MA), exactly as the method predicts.
*Caveat:* this relies on no two maze rooms sharing wording — implied by ALL
DIFFERENT but not independently verified `[inferred]`. **Symptom if it is
false:** a room's recorded exits suddenly contradict an earlier record. If that
happens, the map has silently merged two rooms.

### Exploration method (adopted T0058, **corrected T0059**)

The first wording said "from each room, try directions in a fixed order". That
is impossible here: links do not reverse, so after one direction you are
elsewhere and cannot finish sweeping the room you left.

**What actually works — treat it as a directed graph:**

1. Identify the room you are in by its exact text.
2. Try the lowest **untried** direction for THAT room, in the order
   `u` `d` `n` `s` `e` `w`.
3. Record the result as an edge and repeat.

Rooms recur as you wander, and each recurrence fills in another cell. The table
fills scattered, not row by row. It still terminates and still yields a
complete map, because every room is uniquely identifiable by its text.

`u` is CLOSED over these eight rooms (see above) — struck off every row.

| Room | u | d | n | s | e | w |
|---|---|---|---|---|---|---|
| MA | ME | **R17 (EXIT)** | MB | ? | ? | ? |
| MA | `s` | **MI** | run4 | **NEW — MA s was untested since run 3** |
| R08 Debris Room | `e` | **R07 Cobble Crawl** | run4 | **NEW — probed; the cage route that avoids the locked grate** |
| R19 Hall of Mt King | `n` | R20 Low N/S Passage | run4 | re-walked, snake released |
| R20 Low N/S Passage | `d` | **R24 Dirty Broken Passage** | run4 | **NEW GROUND** |
| R24 | `w` | **R25 Dusty Rock Room** | run4 | **NEW GROUND** |
| R25 | `d` | **R26 Complex Junction** | run4 | **NEW GROUND** |
| R26 | `n` | **R27 Shell Room** | run4 | **NEW GROUND — enormous CLAM here** |
| R27 | `d` | **R42 Ragged Corridor** | run4 | **NEW GROUND** |
| R42 | `d` | **R43 Cul-de-Sac** | run4 | **NEW GROUND — empty; the pearl needs the clam opened** |
| R43 | `u` | R42 | run4 | reverses |
| R42 | `u` | R27 | run4 | reverses |
| R27 | `s` | R26 | run4 | reverses |
| R26 | `u` | R25 | run4 | reverses |
| R25 | `e` | R24 | run4 | reverses |
| R24 | `u` | R20 | run4 | reverses |
| R20 | `n` | R21 Y2 | run4 | **the 2-command way home: `n` then `plugh`** |
| MI | `u` | **MJ** | run4 | **NEW** |
| MJ | `d` | **MH** | run4 | **NEW** |
| MH | `n` | **MI** | run4 | **NEW** |
| MI | `d` | **MG** | run4 | **NEW** |
| MG | `s` | **MK** | run4 | **NEW** |
| MK | `e` | **MC** | run4 | **NEW** |
| MC | `w` | **MH** | run4 | **NEW** |
| MH | `s` | **MG** | run4 | **NEW** |
| MG | `e` | **MB** | run4 | **NEW** |
| MB | `w` | **MD** | run4 | **NEW** |
| MD | `n` | **MG** | run4 | **NEW** |
| MG | `n` | **MJ** | run4 | **NEW** |
| MJ | `w` | **MI** | run4 | **NEW** |
| MI | `n` | **MC** | run4 | **NEW** |
| MC | `s` | **MJ** | run4 | **NEW** |
| MJ | `e` | **MA** | run4 | **NEW** |
| MA | `w` | **MC** | run4 | **NEW** |
| MC | `n` | **ME** | run4 | **NEW** |
| ME | `e` | **MH** | run4 | **NEW** |
| MG | `w` | **MF** | run4 | **NEW** |
| MF | `d` | **MC** | run4 | **NEW** |
| ME | `s` | **MD** | run4 | **NEW** |
| MD | `w` | **MK** | run4 | **NEW** |
| MB | MG | ? | ? | MC | ? | ? |
| MC | MD | MA | ? | ? | ? | ? |
| MD | MA | ? | ? | ? | ? | ? |
| ME | MF | ? | ? | ? | ? | ? |
| MF | MB | ? | ? | ? | ? | ? |
| MG | MH | ? | ? | ? | ? | ? |
| MH | MC | ? | ? | ? | ? | ? |

### THE WAY OUT

    MA  --d-->  R17 West End of Long Hall

The maze is entered by `R17 -s-> MA` and left by `MA -d-> R17`. **The entrance
room is also the exit room** — unusually forgiving for an Adventure maze.

**If lost in here again:** navigate to MA (`A MAZE OF TWISTY LITTLE PASSAGES,
ALL DIFFERENT.`) using the edge table, then `d`.

Explored T0056-T0069: 8 rooms, 11 edges, `u` closed over all 8. No pirate
encountered while carrying the diamonds.

### Why the exact text matters — a worked example (T0067-T0068)

`d` was sent from MC and **no reply came**. The command had in fact executed.
A single `look` resolved it: the text read MA, not MC, so we had moved.

That diagnosis was possible **only** because every maze description had been
recorded character-exact. If these had been paraphrased or tidied into "another
maze room", the probe would have returned something unidentifiable and the
position would have been genuinely lost. The transcription rule below is not
pedantry; it is the thing that makes a lost turn recoverable.

Corollary: **never re-send a movement command in the maze.** A silent execution
plus a resend produces a FALSE EDGE in the table — the map would record
`MC -d-> X` where X is really two rooms away. A corrupted map misleads every
later decision, which is far worse than a wasted turn.

### Provenance rule for edges (added T0087)

Three maze edges were **executed on one turn and confirmed on a later one**,
because the bot executed the move without replying. The map originally cited
only the turn the command was sent, while the move log recorded that turn's
outcome as UNKNOWN — so the two documents flatly disagreed, and the map was
asserting something its own evidence did not support.

**Rule: when an edge is confirmed later than it was executed, the row must say
both turns.** `colossal_check.py edges` enforces this; it treats a map
destination asserted against an UNKNOWN log outcome as an error unless the row
carries a `CONFIRMED T00xx` marker.

### Maze discipline

- Carrying the diamonds in here. **Never drop a treasure as a maze marker.**
  Expendable markers only; nothing we cannot afford to lose.
- Every maze move costs a turn of lamp and a chance of the pirate appearing.
- Record the exact text after every single move, before deciding anything.

## Connection table (confirmed only)

| From | Command | To | Turn confirmed | Reverse confirmed? |
|---|---|---|---|---|
| R01 End of Road | `in` | R02 Well House | T0006 | yes, T0013 |
| R02 Well House | `out` | R01 End of Road | T0013 | yes, T0006 |
| R01 End of Road | `s` | R03 Valley | T0014 | not yet |
| R03 Valley | `s` | R04 Slit in Streambed | T0015 | not yet |
| R04 Slit in Streambed | `s` | R05 Outside Grate | T0016 | not yet |
| R05 Outside Grate | `d` | R06 Below the Grate | T0019 | not yet |
| R06 Below the Grate | `w` | R07 Cobble Crawl | T0020 | not yet |
| R07 Cobble Crawl | `w` | R08 Debris Room | T0022 | not yet |
| R08 Debris Room | `xyzzy` | R02 Well House | T0025 | yes, T0028 |
| R02 Well House | `xyzzy` | R08 Debris Room | T0028 | yes, T0025 |
| R08 Debris Room | `w` | R09 Awkward Canyon | T0030 | yes, T0080 |
| R09 Awkward Canyon | `e` | R08 Debris Room | T0080 | yes, T0030 |
| R09 Awkward Canyon | `w` | R10 Bird Chamber | T0031 | yes, T0079 |
| R10 Bird Chamber | `e` | R09 Awkward Canyon | T0079 | yes, T0031 |
| R10 Bird Chamber | `w` | R11 Top of Small Pit | T0035 | yes, T0078 |
| R11 Top of Small Pit | `e` | R10 Bird Chamber | T0078 | yes, T0035 |
| R11 Top of Small Pit | `d` | R12 Hall of Mists | T0036 | yes, T0077 |
| R12 Hall of Mists | `u` | R11 Top of Small Pit | T0077 | yes, T0036 |
| R12 Hall of Mists | `w` | R13 East Bank of Fissure | T0037 | yes, T0076 |
| R13 East Bank of Fissure | `e` | R12 Hall of Mists | T0076 | yes, T0037 |
| R13 East Bank of Fissure | `w` | R14 West Side of Fissure | T0050 | yes, T0075 |
| R14 West Side of Fissure | `e` | R13 East Bank of Fissure | T0075 | yes, T0050 |
| R14 West Side of Fissure | `w` | R15 West End of Hall of Mists | T0053 | yes, T0074 |
| R15 West End of Hall of Mists | `e` | R14 West Side of Fissure | T0074 | yes, T0053 |
| R15 West End of Hall of Mists | `s` | **AA** | T0468 | **THE ALL ALIKE MAZE ENTRANCE** |
| AA | `n` | **AA** | T0470 | **SELF-LOOP — proved by the bottle marker, not by room text** |
| AA | `u` | **R15 West End of Hall of Mists** | T0472 | **THE ALL-ALIKE MAZE EXIT** — in by `s`, out by `u` |
| AA | `e` | **AB** | T0475 | **NEW ROOM** — identified by ABSENCE of the bottle line |
| AB | `w` | **AA** | T0476 | **first REVERSING pair in this maze**; tether closed |
| AA | `d` | — | T0474 | **REFUSED** — first refusal in either maze |
| AA | `w` | **AD** | T0477, re-confirmed T0491 | identified by the axe marker |
| AD | `e` | **AC** | T0478 | **DEAD END — empty**; free landmark, unique text |
| AC | `w` | **AX2** | T0479 | provisional |
| AX2 | `u` | — | T0480 | **REFUSED** — proves AX2 is not AA |
| AX2 | `w` | **AD** | T0481 | provisional |
| AD | `u` | — | T0484 | **REFUSED** |
| AD | `n` | **AA** | T0485 | **RECONNECT** — axe-marked room is adjacent to AA |
| AA | `s` | **AY1** | T0486 | provisional — **AY1 = source loc 45** (its run-4 exits n→AB, e/s dead ends, u→AH match the table; walked again T1031) |
| AY1 | `n` | **AB** | T0487 | `n` did NOT reverse `s`; run 4 identified the room as AB; source: loc 45 `n` → loc 43 |
| AB | `w` | **AA** | T0488 | recovery in one move |
| AA | `ne` | — | T0489 | **REFUSED** |
| AD | `w` | **AD** | T0492 | **SELF-LOOP** |
| AD | `s` | **AD** | T0493 | **SELF-LOOP** |
| AD | `d` | — | T0494 | REFUSED |
| AD | `sw` | — | T0495 | REFUSED |
| AD | `ne` | — | T0496 | REFUSED |
| AD | `nw` | — | T0497 | REFUSED |
| AD | `se` | — | T0498 | REFUSED |
| AA | `nw` | — | T0500 | REFUSED |
| AA | `se` | — | T0501 | REFUSED |
| AA | `sw` | — | T0502 | REFUSED |
| AH | `n` | — | run4 | REFUSED — food room |
| AH | `e` | — | run4 | REFUSED |
| AH | `s` | — | run4 | REFUSED |
| AH | `w` | — | run4 | REFUSED |
| AH | `u` | **AY1** | run4 | food room -> rod room |
| AY1 | `u` | **AH** | run4 | rod room -> food room |
| AY1 | `d` | **AH** | run4 | **both u and d reach AH** |
| AY1 | `w` | — | run4 | REFUSED |
| AY1 | `e` | **ADW** | run4 | **NEW DEAD END**, empty; reverses by `w` |
| ADW | `w` | **AY1** | run4 | dead end reverses — distinct from the `e`-exit dead end |
| AB | `s` | **AZ1** | run4 | keys room -> bottle room |
| AB | `e` | **AY1** | run4 | keys room -> rod room |
| AZ1 | `e` | **AB** | run4 | bottle room -> keys room |
| AZ1 | `u` | — | run4 | REFUSED |
| AZ1 | `d` | **ADZd** | run4 | **DEAD END**, empty; exits `u` |
| AZ1 | `n` | **ADZn** | run4 | **DEAD END**, empty; exits `s` |
| AH | `d` | **AY1** | run4 | food room -> rod room; AH connects ONLY to AY1 |
| AY1 | `n` | **AB** | run4 | **identified the room north of AY1 as AB** |
| AY1 | `s` | **ADYs** | run4 | **DEAD END**, empty |
| AB | `u` | — | T0504 | REFUSED |
| AB | `d` | — | T0505 | REFUSED |
| AB | `ne` | — | T0506 | REFUSED |
| AB | `nw` | — | T0507 | REFUSED |
| AB | `sw` | — | T0508 | REFUSED |
| R15 West End of Hall of Mists | `w` | R16 East End of Long Hall | T0054 | yes, T0073 |
| R15 West End of Hall of Mists | `n` | **R14 West Side of Fissure** | T0695 | **NEW EDGE — run 7.** A second, independent route to R14: *"crawled through a very low wide passage parallel to and north of the Hall of Mists."* R15 `e` also reaches R14 (T0074), so R14 has two doors from R15. |
| R16 East End of Long Hall | `e` | R15 West End of Hall of Mists | T0073 | yes, T0054 |
| R16 East End of Long Hall | `w` | R17 West End of Long Hall | T0055 | yes, T0072 |
| R17 West End of Long Hall | `e` | R16 East End of Long Hall | T0072 | yes, T0055 |

## Behaviour notes

- **Brief vs full revisit text is not uniform.** Six rooms printed a brief form
  (`YOU'RE AT ...`) on revisit; R14 (T0074) and R09 (T0079) printed the FULL
  text. Candidate explanation `[inferred]`: in classic 1977 some rooms have no
  short description, so the long one is always used. **Two instances, not a
  rule.** Test by revisiting either room a third time.

- **Room prose does NOT list every exit.** Confirmed at T0055: R16 named only
  `e` and `n`, but `w` worked. Therefore a direction missing from a room's
  description has **not** been shown to be a wall — the text is simply silent.
  Every "Stated exits" list below is a lower bound, never a complete map of the
  room. When a route seems to dead-end, try the unlisted directions before
  concluding anything.

- The game prints the **full** room description on first visit and a brief
  `YOU'RE AT <ROOM> AGAIN.` on revisit (T0013). When logging a revisit, the
  brief text is not a new room — check this list before adding a room.

## Not yet visited, expected `[inferred]`

Y2 · West Bank of Fissure (across the bridge) · the side chambers off R12
(one holds the gold nugget) · the staircase down from R12 · everything deeper.

Listed only as expectations from the classic game. They must not be treated as
facts about this bot until walked. **R12 Hall of Mists was on this list and has
now been visited — check the Rooms section above before adding anything here.**

## Hazard summary

| Where | Hazard |
|---|---|
| Anywhere unlit | Darkness kills on the next movement. Light before entering, teleports included (T0028). |
| R13 East Bank | Do not jump the fissure — fatal. Do not `wave rod` again — removes the bridge. |
| R13 and deeper | Dwarves. First seen T0040: thrown knife, missed, dropped an axe. |
| R12 Hall of Mists | The dome cannot be climbed carrying the gold nugget `[inferred]`. One-way commitment. |
| R14 West Side | Reachable only via the crystal bridge. Removing the bridge strands anything left there. |
| ANY unexplored passage | Do not enter carrying treasure. Stated generally after T0056, where a room-specific version of this rule failed to fire. |
| R17 `s` exit | **CONFIRMED maze entrance** (all different), T0056. |
| R15 `s` exit | **CONFIRMED ALL ALIKE MAZE ENTRANCE**, T0468. Suspected since T0053, untested for 414 turns. |

## Route from the surface (all confirmed)

R01 End of Road → `in` → R02 Well House → `out` → R01 → `s` → R03 Valley →
`s` → R04 Slit → `s` → R05 Outside Grate → `d` → R06 Below Grate → `w` →
R07 Cobble Crawl → `w` → R08 Debris Room → `w` → R09 Awkward Canyon → `w` →
R10 Bird Chamber → `w` → R11 Top of Small Pit → `d` → R12 Hall of Mists →
`w` → R13 East Bank of Fissure.

**Shortcut:** `xyzzy` jumps R02 ↔ R08 in one move, skipping R01 and R03-R07.

**Return route R17 → R08 is fully verified in both directions** (T0072-T0080):
R17 -e-> R16 -e-> R15 -e-> R14 -e-> R13 -e-> R12 -u-> R11 -e-> R10 -e-> R09
-e-> R08. Nine edges, all traversed, no dead ends. From R08, `xyzzy` reaches
the Well House.

### ★ RUN 8 — THE PLOVER REGION. TWO NEW ROOMS, TWO NEW TREASURES

**Found in four turns from a standing start**, by testing a one-word
hypothesis the map had never tried. For seven runs this file contained **no
mention** of an emerald, a pyramid, a Plover Room, an Alcove or a Dark Room.

#### R67 · Plover Room  ← NEW
- First seen: run 8, **T0750**, by saying **`plover` at Y2 (R21)**
- Text:
  > You're in a small chamber lit by an eerie green light. An extremely narrow
  > tunnel exits to the west. A dark corridor leads ne. There is an emerald
  > here the size of a PLOVER's egg!
- Revisit text (brief form): `You're in PLOVER room.`
- **EMERALD** here — a treasure absent from every previous manifest
- **Self-lit.** The green light means no lamp is needed in this room
- Exits: `ne` → R68 · `w` → the Alcove (**carry-limited, see below**) ·
  `plover` → R21 Y2

#### R68 · Dark Room  ← NEW
- First seen: run 8, **T0752**, via R67 `ne`
- Text:
  > You're in the dark-room. A corridor leading south is the only exit. A
  > massive stone tablet imbedded in the wall reads: "Congratulations on
  > bringing light into the dark-room!" There is a platinum pyramid here,
  > 8 inches on a side!
- **PLATINUM PYRAMID** — second treasure absent from every previous manifest
- **Needs the lamp.** The tablet congratulates you for bringing light, so the
  room is dark; the teleport route works precisely BECAUSE it carries the lamp
- Exits: `s` → R67 (stated as the only exit)

#### The `plover` magic word — Y2 ⇄ Plover Room

**Tight tunnel, WALKED run 15:** R89 Alcove `e` → R67 (T1300) and R67 `w` →
R89 carrying only the emerald (T1302). It passes only an EMPTY hand or the
emerald alone (source action 301). R67 is lit; R89 and R68 are dark. `plover` with the
emerald in hand drops it (action 302; seen at T0759). The planner reads the
tunnel as an errand, not as an edge. Treat its first use as a probe.


| From | Command | To | Turn |
|---|---|---|---|
| R21 Y2 | `plover` | **R67** | T0750 |
| R67 | `plover` | **R21 Y2** | T0755 |
| R67 | `ne` | **R68** | T0752 | **NEW EDGE — run 8.** Recorded in prose only until the run-9 plan validator refused the route: prose is invisible to every tool. |
| R68 | `s` | **R67** | T0754 | **NEW EDGE — run 8.** R68's only exit. |

Two-way, and it carries your whole pack — **with one exception, below.**

### ⚠ CARRY RULES — A NEW KIND OF CONSTRAINT (run 8)

A **gate** asks *what do you hold* (lamp, keys, bottle). A **carry rule** asks
*how much, and what kind*. The model had only gates, and run 8 walked straight
into the second kind:

| Edge | Rule | Evidence |
|---|---|---|
| R67 `w` → Alcove | **at most ONE item, and only the emerald** | `w` with 6 lines → *"Something you're carrying won't fit through the tunnel with you. You'd best take inventory and drop something."* |
| R67 `plover` → Y2 | **STRIPS the emerald** | carried the emerald aboard, arrived at the well house, `drop emerald` → *"I see no emerald here."* The emerald was back on the Plover Room floor |

**Consequence — the emerald cannot be banked by teleport.** The pyramid can
(and was, run 8). The emerald must leave through the tight tunnel west to the
**Alcove**, and the lamp cannot follow it, so the extraction has to be run from
the **Alcove side**: arrive there WITH a lamp, drop everything, squeeze `e`
empty, take the emerald, squeeze `w` back, re-collect the pack. The Alcove is
reached overland — `[inferred]` via R50 Oriental `n` → Misty Cavern — which is
why **R50 `n` remains the run's mapping objective even though the teleport
already paid out.**

**Now modelled, so no later run has to rediscover it:**
`colossal_mapparse.CARRY_RULES` / `carry_ok()` / `carry_strips()`,
`colossal_ask.py carry`, a FATAL in `colossal_plan_review.py`, and a reactive
`CARRY RULE — NOT A WALL` guard in the ingester — the refusal must **not** be
recorded as a wall, because the edge exists and works when the pack is right.

### AA · All-alike maze, entrance room  ← FIRST ALL-ALIKE ROOM
- First seen: T0468
- Text:
  > You are in a maze of twisty little passages, all alike.
- **Identity is held by a MARKER, not by text.** The empty bottle was dropped
  here at T0469. A reply that reads `There is an empty bottle here.` is AA.
  A reply without it is some other all-alike room.
- Reached by: R15 `s` (T0468)
- Known exits: `n` -> AA (self-loop, T0470)
- **EXIT FOUND T0472: AA `u` -> R15.** In by `s`, out by `u` — not a reversing pair.
- AA is therefore a **safe beachhead**: known door in, known door out, marked floor.
- `d` from AA: **REFUSED** T0474 — "There is no way to go that direction."
  **The first refusal recorded anywhere in either maze.** A refusal is a wall,
  and walls are what dead ends are made of.
- **FULLY RESOLVED T0502 — all ten directions tested.**
  Real exits: `e` -> AB, `w` -> AD, `s` -> AY1, `u` -> R15 (leaves the maze).
  `n` is a self-loop. `d`, `ne`, `nw`, `se`, `sw` are all walls — FIVE walls.

### RUN 7 — ALL-ALIKE SORTIE: two walls, two unidentified rooms, one way home

Entered R15 `s` → AA, dropped the **rod** as AA's marker (the bottle and axe
markers in the AA/AD records above are from earlier runs and **did not
survive the restart** — see the dropped-marker note in the all-different
section). The rod was therefore the ONLY identifiable room in the maze.

| From | Command | To | Turn | Notes |
|---|---|---|---|---|
| AB | `n` | — | T0689 | **WALL** — "There is no way to go that direction." First test of AB `n`. |
| AB | `s` | loc 44 | T0690 | **NEW EDGE.** Identity RESOLVED run 12 from the source travel table (43 `s` → 44) and walked again at T0938. Was "unidentified". |
| unidentified (AB `s`) | `e` | **unidentified** | T0691 | **NEW EDGE.** Moved again. |
| unidentified (AB `s` `e`) | `u` | — | T0692 | **WALL** |
| unidentified (AB `s` `e`) | `w` | **AA** | T0693 | **NEW EDGE — and the way home.** Confirmed by the rod: the reply read *"A three foot black rod with a rusty star on an end lies nearby."* |
| AA | `u` | R15 West End of Hall of Mists | T0694 | RE-CONFIRMED (first seen T0472) |
| AB | `e` | **unidentified (now food-marked)** | T0721 | **NEW EDGE — run 7 second sortie.** AB was carrying the keys by then, so this departure is from a CONFIRMED AB. |
| unidentified (food-marked) | `n` | **UNKNOWN — not a wall** | T0723 | *"A little dwarf with a big knife blocks your way"* — a BLOCK, not a refusal. The direction is still untested, and the knife that followed killed the run. **Do not enter this as a wall row.** |

**MARKERS CURRENTLY ON THE FLOOR THIS RUN** (they survived the death):

| Marker | Room | Dropped |
|---|---|---|
| three foot black rod | **AA** | T0687 |
| keys | **AB** | T0720 |
| food | **AB `e`** (unidentified) | T0722 |

Three identifiable rooms is the most this maze has ever had at once. A future
sortie this run should walk in, read the item line, and know exactly where it
stands — which is the whole technique the AA/AD records describe and which no
run had the spare objects to actually execute.


> **⚠ THE TWO NEW ROOMS ARE NOT NAMED, AND MUST NOT BE.** They carried no
> item line and no unique text, so nothing distinguishes them from AB, AD,
> AY1, AG or any other all-alike room reached by a different route. Giving
> them ids would manufacture two rooms that may already be in this table —
> which is precisely the run-5 mistake (ten mapped rooms announced as new).
> The EDGES above are solid: a refusal is a wall whatever room you stand in,
> and `w` → AA is proven by the marker. The ROOMS stay anonymous until a
> marker is dropped in them.
>
> **THE REAL CONSTRAINT, and the reason this sortie was short: you need one
> droppable item per room you intend to identify, and the lamp is not
> droppable.** Run 7 walked in with exactly one spare object. Two moves past
> AA I was unidentifiable, and the only reason this ends in knowledge rather
> than a lost run is that `w` happened to lead back to the marked room.
> **Before the next all-alike attempt, collect spares first** — magazine,
> bottle, bird, cage, any junk — and budget one per room.

### AB · All-alike maze, second room
- First seen: T0475, via AA `e`
- Text:
  > You are in a maze of twisty little passages, all alike.
- **UNMARKED.** We hold no spare item, so AB has no identity anchor of its own.
  It is recognised only as "the room reached by AA `e` that has no bottle".
  Any future visit that arrives by another route CANNOT be confirmed as AB.
- Known exits: `w` -> AA (T0476)
- Untried from AB: `n`, `s`, `e`, `u`, `d`, and all four diagonals

### AC · All-alike maze — DEAD END  ← free landmark
- First seen: T0478
- Text:
  > Dead end
- **Identity is FREE.** `Dead end` is unique text in a maze where every other
  room reads alike, so this room needs no marker. The only self-identifying
  room found in the all-alike maze.
- **EMPTY** — the reply carried no item line. Not the vending machine.
- Known: reached by AD `e`; leaves by `w` -> AX2.

### AD · All-alike maze — axe-marked room  ← second beachhead
- First seen: T0477 (identified T0491 by the axe)
- **Identity marker: the little axe**, dropped T0483. A reply reading
  `There is a little axe here.` is AD.
- Known exits: `n` -> AA (T0485); `e` -> AC the dead end (T0478). `u` REFUSED (T0484).
- **Reached from AA by `w`** (T0477/T0491). Sits between AA and the only known dead end.
- **FULLY RESOLVED T0498 — all ten directions tested.** AD has exactly TWO
  real exits: `n` -> AA and `e` -> AC (the dead end). `w` and `s` are
  self-loops; `u`, `d`, `ne`, `nw`, `se`, `sw` are walls.
- **Structural significance:** a 2-exit corridor room. The all-different maze
  produced 26 edges and no walls at all; AD alone produced six walls. The
  all-alike maze is SPARSE where the other was dense, which is consistent
  with it being the maze that actually contains dead ends — and items.
- Adjacent to AA, which makes it a usable second anchor.


> ## ⚠ ITEM STATE IS RUN-SPECIFIC; TOPOLOGY IS NOT
>
> This map mixes two kinds of fact. **Edges, rooms and walls persist across
> runs.** **Item annotations do not.** Notes like "black rod — TAKEN at T0023"
> or "the bird is loose in R19" describe RUN 3 and are FALSE in run 4: a new
> game puts every item back where it started. Added T0573 after a review
> found the map asserting run-3 item positions during a fresh run.
>
> When reading this map in a new run, trust the connection tables and the
> wall records; re-verify anything about what is lying on a floor.

## ROOM ID ALIASES

**None.** Run 14 merged every resolved id into its surviving one, at the
user's instruction: AY2 → AB, AX1 → AD, AX3 → AD, ADEAD1 → AC. Each was
replaced in the map and in the log's room fields; the game replies were not
touched. Merge future resolutions the same way rather than adding rows here.

## KNOWN OBJECTS — LOCATED AND NOT

| object | where | condition | evidence |
|---|---|---|---|
| ~~**VENDING MACHINE**~~ | ✅ **FOUND — MV, the dead end south of MF, in the ALL-DIFFERENT maze** | coins | **walked and used in run 6**: `drop coins` → "There are fresh batteries here." |
| **PIRATE'S CHEST** | **the all-alike maze** `[inferred]` | — | by elimination: the dust message at MV says *"This is not the maze where the pirate leaves his treasure chest."* Never seen. |
| **GOLDEN CHAIN** | R62 Barren Room, far side of the troll bridge | **food** (tame bear) + **keys** (unlock) + a toll treasure | seen in run 5, not taken |

**⛔ THE OLD ENTRY IN THIS TABLE WAS WRONG FOR THREE RUNS** and is kept struck through because
the error is the lesson. It read *"somewhere in the all-alike maze"*, citing T0542: *"there is a
vending machine in **the maze**. Bring some coins with you."* **The game never said which maze.**
There are two, and I was standing in the all-alike one. An ambiguous definite article was filed as
a location, and this table then presented it as established fact to every later run.

The follow-on reasoning was worse: five dead ends in the all-alike maze came back empty, and
instead of doubting the premise I concluded the machine must be "behind the unexplored frontier"
and kept mapping. **Five negative results in a row are evidence about the premise, not about the
frontier.** See workflow §0n (Rules 26–28) and the corrected Rule 15.

### ADEAD5 · All-alike maze — single-exit dead end  ← FULLY FINGERPRINTED
- First seen: T0542, entered by `d` from the room above.
- **Signature (complete, no marker needed):**
  `ne nw se sw d n e w s = WALL` (nine walls) · **`u` = the only exit.**
- **EMPTY** — bare `Dead end`, no item line.
- Cost to establish: 9 knocks, zero movement risk. Dead ends are the cheapest
  rooms in this maze to identify.

### DEAD-END CATALOGUE (they ARE distinguishable, by exit direction)

| id | exit | notes |
|---|---|---|
| `AC` | `w` | reached from AD `e` |
| `ADEAD2` | `s` | reached from AZ1 `n` |
| third encounter | `w` | `e` and `n` were walls |
| `ADEAD5` | `u` only | nine walls; fully fingerprinted |

All four were EMPTY. The vending machine is behind the unexplored frontier.

### AG · All-alike maze — the TWO-DEAD-END room  ← most distinctive signature found
- First seen: T0552, entered by `u` from ADEAD5.
- **Signature:** `ne nw se sw u = WALL` · `d` -> **ADEAD5** · `n` -> **ADEAD6**
- Untested: `s`, `e`, `w`.
- **Adjacent to TWO dead ends.** No other known room touches more than one
  (AD touches AC). If a future run needs a landmark in this maze and has no
  markers, AG is the one to look for: two dead ends one step away is a
  fingerprint nothing else has matched.

### AH · All-alike maze — the FOOD room  ← four-walled vertical corridor
- Marked with the **food** (run 4, Leg C).
- **Signature: `n`, `e`, `s`, `w` ALL WALLS.** Only `u` and `d` move.
  `u` -> AY1. `d` -> the room where dwarf #2 was met.
- The most constrained room found so far: a pure vertical shaft.

### AY1 · All-alike maze — the ROD room
- Marked with the **rod** (run 4, Leg C).
- `u` -> AH and `d` -> AH — **both vertical directions reach the same room.**
- `e` -> ADW (dead end, empty, reverses by `w`). `w` = WALL. `n` -> AB.

### ADW · All-alike maze — dead end east of the rod room
- Reached by AY1 `e`; **exits `w` back to AY1** — a true reversing pair.
- **EMPTY.** Distinct from the dead end met earlier in Leg C, which exits `e`.

## RUN 4 — NEW GROUND TAKEN AFTER `release bird`

| from | cmd | to | note |
|---|---|---|---|
| R19 | `s` | **R22 South Side Chamber** | **PRECIOUS JEWELRY** — banked |
| R19 | `e` | R12 Hall of Mists | new link |
| R20 | `e` / `w` | — | WALLS |
| R21 Y2 | `w` | **Window on Pit** | shadowy figure across the chasm; `w` is a wall |
| R24 | `e` | **Brink of clean climbable pit** | new |
| brink | `d` | **Bottom of small pit, little stream** | new |
| R26 | `w` | **R28 BEDQUILT** | the big declared-unexplored room |
| R28 | `n`/`s`/`d` | **R28** | **SOURCE CORRECTION (run 10): NOT a pure self-loop. Each is a DRAW that MOSTLY stays: `s` 80% stay / 20% Slab Room; `d` 80% stay / 20% Anteroom (loc 106, the magazine); `n` 60% stay / 30% large low room (loc 72) / 10% junction of three canyons (loc 71). `colossal_source.py exits R28`. What we saw is the 80% case.** Original note: **SELF-LOOP, not random** — "crawled around in some little holes and wound up back in the main passage". Predictable, costs a turn, never progresses. NOT a wall. |
| R28 | `u` | R25 Dusty Rock Room | **SOURCE CORRECTION (run 10): a DRAW — 80% stay, 10% R70, 10% R25 (`colossal_source.py exits R28`). Run 9's landing in R70 was this draw, not a mis-recorded edge.** Original note: **RESTORED as a real edge, run 8.** It had been swept into the random blocklist purely because Bedquilt's text says "to explore at random select north, south, up, or down" — trusting the room's ADVERTISEMENT over the OBSERVATION, which is Rule 21b inverted. The map records it as a deterministic shortcut. **Confirm it on the next pass through R28**; if it ever lands anywhere but R25, move it to RANDOM_EXITS and say so here. |
| R28 | `w` | **R29 SWISS CHEESE ROOM** | declared-unexplored since run 3 |
| R29 | `w` | R31 East End of Twopit | links new region to known ground |
<!-- removed run 10: `| R29 | ne | — | dwarf BLOCKED, still untested |` --> 
> **Run 10 correction:** this table once held R29 `ne` as a WALL (`—`), recorded
> from a DWARF BLOCK. A block is not a wall (Rule D3), and the rows below record
> `ne` → R28 Bedquilt, as does the source. The gate refused a real exit on it.

## RUN 5 — THE SLAB/DRAGON REGION (iteration 2)

| from | cmd | to | note |
|---|---|---|---|
| R29 Swiss Cheese | `ne` | R28 Bedquilt | resolves the run-3 declared-unexplored `ne` |
| R29 | `nw` | R29 | random self-loop |
| R31 East Twopit | `w` | **R32 West End of Twopit** | **NEW** |
| R32 | `w` | R34 Slab Room | |
| R34 Slab | `u` | **SECRET N/S CANYON above a large room** | **NEW — resolves the run-3 declared-unexplored `u`** |
| secret canyon | `n` | **MIRROR CANYON** | **NEW** — the dwarves' two-sided mirror |
| Mirror Canyon | `n` | **RESERVOIR** | **NEW** — terminus, only passage back south |
| secret canyon | `s` | **DRAGON CANYON** | **NEW** — huge green dragon on a PERSIAN RUG |
| Dragon Canyon | — | — | **DRAGON KILLED BARE-HANDED** (`kill dragon` -> "With what? Your bare hands?" -> killed). **PERSIAN RUG taken** |
| Dragon Canyon | `e` | **SECRET E/W CANYON** | **NEW** — crosses a tight canyon 15 ft below; going down may be one-way |

### RUN 5 — SORTIE 2: TWOPIT PITS, SOFT ROOM, SWISS CHEESE CORRECTION

| From | Cmd | To | Note |
|---|---|---|---|
| R31 East Twopit | d | **Bottom of east pit** | NEW. "small pool of oil in one corner" — oil source for the iron door |
| bottom of east pit | u | R31 East Twopit | |
| R32 West Twopit | d | **Bottom of west pit** | NEW. "large hole in the wall about 25 feet above you"; **tiny plant murmuring "water, water"** — beanstalk puzzle, needs the bottle |
| bottom of west pit | u | R32 West Twopit | |
| R34 Slab Room | s | R32 West Twopit | resolves a declared-unexplored exit |
| R31 Swiss Cheese | e | **Soft Room** | NEW. **velvet pillow** taken (cushions the Ming vase) |
| R31 Swiss Cheese | nw | R31 Swiss Cheese | **self-loop** — "crawled around in some little holes and wound up back in the main passage" |

**MAP CORRECTION:** Swiss Cheese `e` goes to the **Soft Room**, not Bedquilt. The earlier entry was wrong — I had assumed the edge without testing it, then walked a chain of `e`s that silently diverged. Bedquilt is reached from Swiss Cheese by **`ne`** (confirmed run 5 sortie 1).

**Soft Room fingerprint — 5 walls, 1 exit:** `n` wall, `s` wall, `e` wall, `u` wall, `d` wall, `w` → Swiss Cheese. A true single-exit dead end, and the first room in the all-different maze region with any walls at all.

**Swiss Cheese full exit list (game-stated):** west, east, ne, nw + "large bedrock block" occupying part of the room.
- w → R32/East Twopit · e → Soft Room · ne → Bedquilt · nw → self-loop

### DWARF COMBAT — MEASURED (run 5, Swiss Cheese)

First full axe fight observed to completion:

| Throw | Result | Dwarf's knife |
|---|---|---|
| 1 | "dodges out of the way" | thrown, **missed** |
| 2 | "dodges out of the way" | thrown, **missed** |
| 3 | "dodges out of the way" | thrown, **missed** |
| 4 | **"You killed a little dwarf. The body vanishes in a cloud of greasy black smoke."** | — (dead before throwing) |

- **4 throws to kill; 3 dodges.** Each throw drops the axe in the room — `get axe` after **every** throw or the next throw has nothing to throw.
- The dwarf threw 4 knives and missed all 4. Knife misses cost nothing; no damage taken in the whole fight.
- `throw axe` and the dwarf's counterattack resolve in the **same reply** — same one-reply rule as `kill dragon`. Never send a follow-up `yes`.
- Cost: 8 turns (4 throws + 4 gets), ~8 lamp.

### RUN 5 — SORTIE 3: THE WITT'S END REGION (found via a Bedquilt random draw)

| From | Cmd | To | Note |
|---|---|---|---|
| Bedquilt | d | **Anteroom** | RANDOM draw — see workflow Rule 19. Took 3 draws (2 returned to Bedquilt) |
| **Complex Junction** | **e** | **Anteroom** | **DETERMINISTIC** — this is the real route. Verified. |
| Complex Junction | d | — | **wall** |
| Complex Junction | s | — | **wall** |
| Anteroom | u | Complex Junction | verified |
| Anteroom | e | **Witt's End** | NEW |
| **Witt's End** | **e** | **Anteroom** | **leaves on the first try** — see note below |

**Anteroom** (NEW): "an anteroom leading to a large passage to the east. Small passages go west and up. The remnants of recent digging are evident."
- Sign in midair: cave under construction beyond this point, proceed at own risk, [witt construction company]
- Held **a few recent issues of "spelunker today" magazine** — taken.
- Exits: e → Witt's End · u → Complex Junction · w → **UNTESTED**

**Witt's End** (NEW): "Passages lead off in *all* directions."

**+1 POINT CONFIRMED — the magazine drop.** `drop magazine` at Witt's End took the score from **79 → 80**. Measured, not assumed: `check stats` read 79 before the drop and 80 after. This is the cheapest scoring action found so far — 1 point for carrying a free, non-treasure item to a reachable room.

**~~Witt's End is NOT a trap in this implementation.~~ ⛔ WRONG, AND EXPENSIVELY SO — run 7.**
I wrote that off **one** `e` that happened to succeed first try, and added "do not budget escape
turns for it". Run 7 needed **about ELEVEN `e` attempts** to get out, fought a dwarf while
trapped, and burned ~25 turns. **Witt's End is exactly the trap its reputation says it is.**
This is Rule 21a — *confirm with a second attempt* — applied to an **exit** rather than a wall.
One success is one sample of a random draw; I recorded it as a deterministic edge and wrote
reassuring advice on top of it.

**Route to the Witt's End region, deterministic end to end:**
`R20 → d → R24 → w → R25 → d → R26 (Complex Junction) → e → Anteroom → e → Witt's End`
No random exit anywhere in it, so it is safe for a planned route — unlike the Bedquilt draw that found it.

**Running total, run 5: 11 new rooms.**

### RUN 5 — SORTIE 4: COMPLEX JUNCTION UPPER BRANCH (all deterministic)

| From | Cmd | To | Note |
|---|---|---|---|
| Bedquilt | e | R26 Complex Junction | deterministic (e/w are real exits; n/s/u/d are the random draws) |
| Anteroom | w | Bedquilt | deterministic |
| R26 Complex Junction | u | **Dusty Rock Room** | NEW — "large room above" |
| Dusty Rock Room | w | — | wall |
| Dusty Rock Room | e | **Dirty Passage** | NEW |
| Dirty Passage | e | **Brink of a small clean climbable pit** | NEW |
| Brink of clean pit | d | **Bottom of a small pit with a little stream** | NEW |

**R26 COMPLEX JUNCTION — NOW FULLY MAPPED.** Game text: "A low hands and knees passage from the north joins a higher crawl from the east to make a walking passage going west. There is also a large room above. The air is damp here."

| Cmd | Destination |
|---|---|
| n | R27 Shell Room (the low hands-and-knees passage) |
| e | Anteroom (the higher crawl) |
| w | Bedquilt (the walking passage) |
| u | Dusty Rock Room (the large room above) |
| d | **wall** |
| s | **wall** |

Every direction accounted for, and each one matches a phrase in the room description. The description is a complete exit list — worth reading as one before probing blind.

**Dusty Rock Room** (NEW): "a large room full of dusty rocks. There is a big hole in the floor. There are cracks everywhere, and a passage leading east." · d → Complex Junction (the big hole) · e → Dirty Passage · w wall

**Brink of a small clean climbable pit** (NEW): "A crawl leads west." · w → Dirty Passage · d → bottom of the pit

**Bottom of a small pit with a little stream** (NEW): "a little stream, which enters and exits through tiny slits." The slits are too small to follow — expect `u` to be the only exit.

**Run 5 totals at turn 100:** score 80/350, lamp 233 remaining, **14 new rooms**, 1 dwarf killed, 1 dragon killed, rug banked, +1 for the magazines.

### RUN 5 — SORTIE 5: THE SHELL ROOM BRANCH (now exhausted)

| From | Cmd | To | Note |
|---|---|---|---|
| R27 Shell Room | u | **Arched Hall** | NEW |
| Arched Hall | u | — | **wall** — "a coral passage once continued up and east from here, but is now blocked by debris" |
| Arched Hall | d | R27 Shell Room | |
| R27 Shell Room | d | **Ragged Corridor** | NEW — "a long sloping corridor with ragged sharp walls" |
| Ragged Corridor | d | **Cul-de-sac** | NEW — "about eight feet across" |
| Cul-de-sac | d | — | **wall** |

**R27 Shell Room — every ADVERTISED exit walked** (`u`, `d`, `s`). `n`, `e`, `w` were **never sent** — the room names three passages and I tested those three. Not the same as fully mapped; see the R49/R50 correction below. "There is an enormous clam here with its shell tightly closed."
u → Arched Hall · d → Ragged Corridor · s → R26 Complex Junction. The clam needs the **trident** to open (yields a pearl); we have never held the trident.

**The Shell Room branch is a closed cul-de-sac tree.** Both ends (Arched Hall, Cul-de-sac) are dead ends, and the Arched Hall's blockage is permanent scenery, not a gate — "blocked by debris" is not a puzzle, there is nothing to open. No reason to spend turns here again except to open the clam once a trident exists.

**Run 5 new-room count: 17.**

### WHY THE GIANT ROOM AND THE WATERFALL HAVE NEVER APPEARED

The Giant Room / Cavern-with-Waterfall region is **gated behind the beanstalk**, which is why five runs of eastward and downward exploration never touched it:

1. The **tiny plant** at the bottom of the **west pit** (R32 `d`) murmurs "water, water".
2. Watering it requires the **bottle filled with water** — carried, not found down there.
3. The grown plant becomes the **beanstalk**, and `climb` at R33 is already in the router's `GATES` table as the `beanstalk` gate.
4. Only above the beanstalk do the Narrow Corridor / Giant Room / Waterfall rooms open up.

**This run cannot reach it: the bottle was left in the well house.** The carry plan took lamp + cage + axe only. That is the single decision that capped this run's territory — not lamp, of which 215 remained. [inferred: that the region lies specifically above the beanstalk, from the plant's position and the existing beanstalk gate; the rooms themselves have not been observed]

**For the next iteration's plan: the bottle is not optional.** Carry lamp + bottle(+water) and water the plant early; the beanstalk is the largest single block of unexplored territory known to exist.

## ⚠ CORRECTION — RUN 5 SORTIES 4 & 5 WERE NOT NEW GROUND

I wrote three "NEW" tables above for rooms this map had **already catalogued**, because I explored
without reading my own room catalogue (the R28–R48 section, found 2026-12-04) first.
Striking the false claims, by room:

| I called it | It actually is | Already recorded |
|---|---|---|
| "Dusty Rock Room — NEW" | **R25** | run 4, with `d`/`e` edges |
| "Dirty Passage — NEW" | **R24** | run 4, with `w`/`u` edges |
| "Brink of a small clean climbable pit — NEW" | that exact room | **run 4** table, `R24 e` |
| "Bottom of a small pit with a little stream — NEW" | that exact room | **run 4** table, `brink d` |
| "Soft Room — NEW" | **R30**, "A small velvet pillow — TAKEN" | 2026-12-04 catalogue |
| "Bottom of east pit — NEW" | **R38 East Pit**, "small pool of oil in one corner" | 2026-12-04 catalogue |
| "Bottom of west pit — NEW" | **R33 West Pit**, the plant | 2026-12-04 catalogue |
| "Ragged Corridor — NEW" | **R42 Long Sloping Corridor** | 2026-12-04 catalogue |
| "Cul-de-sac — NEW" | **R43 Cul-de-Sac**, where the pearl comes to rest | 2026-12-04 catalogue |
| "Arched Hall — NEW" | **R44 Arched Hall**, "DEAD END — nothing here" | 2026-12-04 catalogue |

**Also wrong:** my sortie-5 note "WHY THE GIANT ROOM AND THE WATERFALL HAVE NEVER APPEARED" and its
`[inferred]` claim that the region lies above the beanstalk. **R35 Narrow Corridor, R36 Giant Room,
R37 Immense N/S Passage, R40 Cavern with Waterfall and R41 Steep Incline were all visited on
2026-12-04** — the **golden eggs** and the **jewel-encrusted trident** were taken there. It is not
an inference and it is not unvisited. Disregard that whole note.

**Genuinely new in run 5 sorties 2–5: the Anteroom and Witt's End. Two rooms.**
(Neither appears anywhere in the map before line 1148. The +1 magazine score and the full dwarf-fight
measurement are also new and stand.)

**What sorties 2–5 did legitimately contribute** — resolving exits the catalogue listed as unexplored:
- R26 Complex Junction: catalogue said "**West, east and up are UNEXPLORED**" → all three resolved
  (w → R28 Bedquilt, e → Anteroom, u → R25). R26 is now complete, including `d`/`s` walls.
- R31 "East pit unexplored" → resolved (→ R38, the oil).
- R29 Swiss Cheese `ne` "unexplored" → resolved (→ R28 Bedquilt).
- R30 Soft Room: the 5-wall fingerprint (n/s/e/u/d all walls, `w` only exit) was never recorded.
- R27 Shell Room `u`/`d` confirmed walked end to end.

### THE REAL REMAINING UNEXPLORED LIST (from the catalogue, not from memory)

| Target | Status | Reachable this run? |
|---|---|---|
| **R36 Giant Room `s`** | unexplored | **No** — above the beanstalk |
| **R40 Cavern with Waterfall `w`** | unexplored | **No** — above the beanstalk |
| **R41 Steep Incline `d`** | one-way down, **NOT TAKEN** | **No** — above the beanstalk |
| Witt's End, directions other than `e` | untested | yes, but it is a known all-directions room |
| R27 clam | needs the trident | no trident this run |

**All three substantial targets sit above the beanstalk, and the beanstalk needs the bottle.**
This run carried lamp + cage + axe and left the bottle in the well house, so its new-territory
ceiling was two rooms — reached at turn ~92 with 215 lamp still unburned. The binding constraint
was the carry manifest, decided before the run started. Not the lamp, and not the map.

## RUN 5 — SORTIE 6: THE BEANSTALK BREAKTHROUGH. BEST RUN ON RECORD.

Score **82 → 128/350** in one sortie. Previous best score across all runs was 82.

### The chain, every step verified

| From | Cmd | To / result |
|---|---|---|
| R33 West Pit | `water plant` | tiny plant → **12-foot beanstalk**, "water!! Water!!" (bottle now empty) |
| well house | `fill bottle` | **"Your bottle is now full of water."** — the well house IS a water source |
| R33 West Pit | `water plant` | **"gigantic beanstalk stretching all the way up to the hole"** — gate open |
| R33 | `climb` | R35 Narrow Corridor |
| R35 | `w` | R36 Giant Room (**golden eggs** present again — items reset per run) |
| R36 | `s` | **R35 Narrow Corridor** — the long-unexplored `s` is just a loop back. Target resolved, no new ground. |
| R35 | `e` | R33 West Pit — **the beanstalk is two-way** |
| R38 East Pit | `fill bottle` | **"full of oil"** |
| R37 | `oil door` | "The oil has freed up the hinges so that the door will now move, although it requires some effort." |
| R37 | `open door` → `n` | **R40 Cavern with Waterfall** — gate DONE. **jewel-encrusted trident** present |
| R40 | `w` | R41 Steep Incline |
| R41 | `d` | **LARGE LOW ROOM — NEW** (one-way; never taken before) |
| Large Low Room | `se` | **ORIENTAL ROOM — NEW. THE MING VASE.** |
| Oriental Room | `se` | R29 Swiss Cheese |
| well house | `drop vase` | **"The vase is now resting, delicately, on a velvet pillow."** |

### THE +44

`drop vase` + `drop eggs` + `drop trident` in the well house: **84 → 128**. The vase survived
because the **velvet pillow was already lying on the well-house floor** — dropped there earlier in
this same run to free a carry line, before the vase was known to exist. Dropping the vase anywhere
without the pillow in the room shatters it.

**The pillow and the vase are a two-item puzzle spanning two regions:** pillow in R30 Soft Room
(off Swiss Cheese `e`), vase in the Oriental Room (below the one-way incline). Any future run must
carry the pillow to the bank *before* fetching the vase, or carry both at once.

### NEW ROOMS (verified absent from this map before this sortie)

- **Large Low Room** — "a large low room. Crawls lead north, se, and sw." `se` → Oriental Room. **`n` and `sw` UNEXPLORED.**
- **Oriental Room** — "Ancient Oriental cave drawings cover the walls. A gently sloping passage leads upward to the north, another passage leads se, and a hands and knees crawl leads west." `se` → Swiss Cheese. **`n` and `w` UNEXPLORED.**

### R32 · West End of Twopit Room
- First seen: T0317, via R31 East End of Twopit `w`
- Text:
  > You are at the west end of the twopit room. There is a large hole in the
  > wall above the pit at this end of the room.
- Short form, seen run 9: `You're at west end of twopit room.`
- Exits: `d` → R33 (the west pit and the PLANT) · `e` → R31 · `w` → R34
- Once the plant is grown the text gains a beanstalk line: 12-foot after one
  watering, "a huge beanstalk growing out of the west pit up to the hole"
  after the second. The room id does not change.

### R33 · West Pit (Twopit Room)  ← the PLANT
- First seen: run 5; transcribed verbatim run 9
- Text:
  > You are at the bottom of the western pit in the twopit room. There is a
  > large hole in the wall about 25 feet above you.
- Exits: `u` → R32 · `climb` → R35, **GATED on the beanstalk**
- **GATED EXITS MAKE THIS A RULE 24 TRAP UNTIL WATERED TWICE.** With the plant
  tiny or 12-foot, `climb` does not work and `u` is the only way out, so
  `colossal_ask.py danger R33` reporting "2 exits" was wrong until it was made
  gate-aware in run 9. Plant states: tiny (murmuring "water, water"), 12-foot
  (bellowing "water!! Water!!"), gigantic (climbable).

### R34 · Slab Room
- First seen: run 9 (first verbatim transcription)
- Text:
  > You are in a large low circular chamber whose floor is an immense slab
  > fallen from the ceiling (slab room). East and west there once were large
  > passages, but they are now filled with boulders. Low small passages go
  > north and south, and the south one quickly bends west around the boulders.
- Exits: `n` → R28 Bedquilt · `e` → R32
- The two-move R32 → R34 → R28 shortcut is why the outbound and return legs of
  the twopit route are not mirror images.

### R35 · Narrow Corridor (above the beanstalk)
- First seen: run 9, via R33 `climb`
- Text:
  > You are in a long, narrow corridor stretching out of sight to the west. At
  > the eastern end is a hole through which you can see a profusion of leaves.
- Exits: `w` → R36 Giant Room · back down the beanstalk at the eastern hole
- Reached ONLY by `climb` at R33 with a gigantic beanstalk.

### R36 GIANT ROOM — every ADVERTISED exit walked (`n`, `s`, `e`)
`n` → R37 Immense N/S Passage · `s` → R35 Narrow Corridor · `e` → R39 Cave-in Dead End.
The room advertises "passages east, north, and south", and `w` carries the
"fee fie foe foo" inscription. **`w` was never sent**, so calling it "a wall, not an
exit" was an assumption from the description, not a test. `u`/`d` likewise untested.

### DWARF COMBAT — VARIANCE MEASURED
Second full fight: **killed on throw 1.** First fight took **4 throws**. So each throw is an
independent chance, roughly a third. **Do not batch a fixed number of combat rounds** — after the
kill, `throw axe` answers "There is nothing here to attack" and `get axe` answers "You are already
carrying it!", both wasting a turn. I wasted 3 turns this way. Fight one round per read.

### ACCESS PROBLEM, UNSOLVED
The Large Low Room / Oriental Room pair was entered **only** via the one-way `R41 d` drop. The exit
`Oriental se → Swiss Cheese` is deterministic, but its reverse (`Swiss Cheese nw`) **refused** on
retest — see workflow Rule 21. So the region currently has a known way out and **no known
repeatable way in** except the full beanstalk + oil + door + incline chain. Finding a two-way link
is the highest-value next objective: it would cut a long gated route down to a few moves.

## RUN 5 — SORTIE 7: ACROSS THE TROLL BRIDGE. THE ENTIRE FAR SIDE, MAPPED.

### Getting there

| From | Cmd | Result |
|---|---|---|
| Large Low Room | `sw` | **Sloping / long winding corridor** — NEW, "sloping out of sight in both directions" |
| sloping corridor | `d` | Large Low Room (loops back) |
| sloping corridor | `u` | **SW SIDE OF CHASM — THE TROLL BRIDGE** — NEW |
| sw side of chasm | `cross` (unpaid) | **"The troll refuses to let you cross."** — gate confirmed |
| sw side of chasm | `throw silver` | **"The troll catches your treasure and scurries away out of sight."** |
| sw side of chasm | `cross` | **FAR SIDE OF THE CHASM.** "The troll is nowhere to be seen." |

**The toll is any treasure, and it is gone for good.** I paid with the **bars of silver from R20**,
deliberately, rather than un-banking the golden eggs: the silver was unbanked and sat directly on
the route, so paying with it cost zero detour and zero banked score.

### THE FAR SIDE — 8 ROOMS, every ADVERTISED exit walked
*(not 'no exits left untested': in each room I sent the directions the room named,
plus the few that got me back. Unadvertised directions were not probed — the same
distinction the R49/R50 correction is about.)*

| Room | Exits | Contents |
|---|---|---|
| **Far side of chasm** | `ne` → long e/w corridor · bridge back | — |
| **Long east/west corridor** | `e` → fork · `w` → far side of chasm | "A faint rumbling noise can be heard in the distance." |
| **Fork in path** | `ne` → warm junction · `se` → limestone passage · `w` → corridor | "The left fork leads northeast... the right fork leads southeast down a gentle slope." |
| **Junction with warm walls** | `n` → breath-taking view · `s` → fork · `e` → spices chamber | "a steady roar, so loud that the entire cave seems to be trembling" |
| **Breath-taking View** | `s` → warm junction **(only exit)** | The volcano. 1282 chars of description, **no treasure** — a pure terminus. |
| **Small chamber of boulders** | `w` → warm junction **(only exit)** | **RARE SPICES — TAKEN** |
| **Limestone passage** | `n` → fork · `s` → front of barren room | "oddly shaped limestone formations" |
| **Front of barren room** | `e` → barren room · `n` → limestone · `s` **wall** | Sign: "Caution! Bear in room!" |
| **Barren Room** | back the way you came **(only exit)** | **Ferocious cave bear, locked to the wall with a GOLDEN CHAIN** |

### THE GOLDEN CHAIN — BLOCKED, AND EXACTLY WHY

The chain is a treasure and it is reachable, but it needs **two items this run did not carry**:
**food** (to tame the bear) and the **keys** (to unlock the chain). Both were sitting in the well
house the whole time. This is Rule 20a again, in the same run: the manifest, not the lamp, decided
what could be taken. Lamp at the moment of the block: **68**, ample.

### BREATH-TAKING VIEW — READ THE WHOLE REPLY
Its description is **1282 characters** and the tool output truncated it mid-sentence. The only exit
(`s`) is in the **final clause**. Had I read the truncated version I would have recorded the room
with no exits at all. Workflow Rule 17 held; the tail had to be fetched explicitly.

### RUN 5 FINAL TALLY

- **Score 128 → 132** (spices in hand), from a starting best-ever of 82.
- **Genuinely new rooms this run: 22** — the sortie-1 Slab/dragon group, Anteroom, Witt's End,
  Large Low Room, Oriental Room, dead-end crawl, sloping corridor, and the 8 far-side rooms.
- **Gates opened: beanstalk** (two waterings) and **iron door** (oil), **troll bridge** (silver).
- **Treasures banked: Persian rug, golden eggs, jewel-encrusted trident, Ming vase** (on the pillow).
- **Treasures in hand: rare spices.**
- **Known treasures still out there: golden chain** (needs food + keys), **pearl** (needs trident at
  the clam), plus whatever lies past R19 and in the all-alike maze.

### ⚠ FAR-SIDE EDGE CORRECTION (cost 4 turns on the return leg)

I recorded **"Front of barren room: `n` → limestone passage"**. **Wrong — `n` is a WALL.**
The way back to the limestone passage is **`w`**.

| Room | Corrected exits |
|---|---|
| **Front of barren room** | `e` → Barren Room · **`w` → limestone passage** · `n` **wall** · `s` **wall** |
| **Limestone passage** | `n` → fork in path · `s` → front of barren room · `w` **wall** |

I inferred `n` from "I walked south to get here, so north goes back" — the same reversibility
assumption that Rule 18 already warns about. On the return leg, with the lamp at 62, it cost two
refused `n` attempts plus a wasted `cross` in the wrong room. **Reversibility is a hypothesis.**

### THE TROLL CHARGES BOTH WAYS — CONFIRMED BY PAYING TWICE

| Attempt | Reply |
|---|---|
| `cross` outbound, unpaid | "The troll refuses to let you cross." |
| `throw silver` | "The troll catches your treasure and scurries away out of sight." |
| `cross` outbound, paid | **far side reached**, "The troll is nowhere to be seen." |
| `cross` homeward | **"The troll steps out from beneath the bridge and blocks your way."** |
| `throw spices` | caught, scurries away |
| `cross` homeward, paid | **sw side reached** |

**Two treasures per round trip.** The troll vanishes after payment but **returns when you try to
cross back** — "nowhere to be seen" is not "gone". I paid the **spices** to get home, so the spices
were lost: carried to within 11 moves of the bank and then spent as toll. Net treasure from the
entire far side: **zero**.

**Rule for the next run: carry a cheap throwaway treasure for each crossing**, or solve the troll
properly. The classic answer is the bear — tame it with **food** and bring it to the bridge — which
also happens to be the same **food + keys** needed for the golden chain in the Barren Room. One
trip with food and keys therefore wins the chain *and* removes the toll.

## RUN 5 — FINAL: 148/350, 309 TURNS. BEST BY A FACTOR OF ~1.8.

| | |
|---|---|
| **Final score** | **148/350** (previous best across all runs: 82) |
| Turns | 309 |
| Lamp left | 24 — run ended on light, with every reachable objective taken |
| **Banked** | Persian rug · golden eggs · jewel-encrusted trident · **Ming vase** (on the pillow) · **pearl** |
| Spent as toll | bars of silver, rare spices |
| Killed | 1 dragon (bare hands), 2 dwarves (axe) |
| Gates opened | beanstalk (2 waterings) · iron door (oil) · troll bridge (treasure, both ways) |
| **New rooms** | **22** |

**The pearl run, end to end, cost 21 turns on 38 lamp:** `get trident` at the bank → `plugh` → R20
→ R24 → R25 → R26 → R27 → `open clam` → `d` → `d` → `get pearl` → back up and `plugh` → `drop pearl`
+ `drop trident`. Worth **+16**. The trident had to be *un-banked and re-banked*, which costs nothing
as long as it goes back.

### STILL OUTSTANDING

| Target | Needs |
|---|---|
| **Golden chain** (Barren Room) | **food** (tame bear) + **keys** (unlock) + a toll treasure |
| **All-alike maze** completion | markers/coins; see §0i doctrine |
| **All-different maze** | 21 untested directions remain |
| Vending machine | coins |

## CANONICAL IDS AND PARSEABLE EDGES FOR RUN 5'S DISCOVERIES

Run 5's rooms were written up under the game's prose names only. `colossal_mapparse.edges()`
reads **`| RNN ... | `cmd` | RNN ... |`** rows — command in backticks — so none of the 22 new
rooms were routable: the planner could not reach the Ming vase, the bear, or the troll bridge
even though all of them had been walked. Prose is a record; only an ID'd row is a *map*.

| ID | Room |
|---|---|
| R49 | Large Low Room |
| R50 | Oriental Room (the Ming vase) |
| R51 | Dead End Crawl (off R49 `n`) |
| R52 | Sloping / long winding corridor |
| R53 | SW side of chasm — near side, troll bridge |
| R54 | Far (NE) side of chasm |
| R55 | Long east/west corridor |
| R56 | Fork in path |
| R57 | Junction with warm walls |
| R58 | Breath-taking View (the volcano) |
| R59 | Boulder chamber (the rare spices) |
| R60 | Limestone passage |
| R61 | Front of Barren Room |
| R62 | Barren Room (the bear, the golden chain) |
| R63 | Anteroom (the magazines) |
| R64 | Witt's End |
| R65 | Brink of a small clean climbable pit |
| R66 | Bottom of a small pit with a little stream |

| from | cmd | to | turn | reverse confirmed? |
|---|---|---|---|---|
| R41 Steep Incline | `d` | R49 Large Low Room | run5 | **NO — one-way drop, cannot climb back** |
| R49 Large Low Room | `n` | R51 Dead End Crawl | run5 | yes — R51 `s` -> R49 |
| R49 Large Low Room | `se` | R50 Oriental Room | run5 | not tested |
| R49 Large Low Room | `sw` | R52 Sloping Corridor | run5 | yes — R52 `d` -> R49 |
| R50 Oriental Room | `se` | R29 Swiss Cheese Room | run5 | **NO — R29 `nw` is refused** |
| R52 Sloping Corridor | `u` | R53 SW Side of Chasm | run5 | yes — R53 `sw` -> R52 |
| R53 SW Side of Chasm | `cross` | R54 Far Side of Chasm | run5 | yes — R54 `cross` -> R53 |
| R54 Far Side of Chasm | `ne` | R55 Long E/W Corridor | run5 | yes — R55 `w` -> R54 |
| R55 Long E/W Corridor | `e` | R56 Fork in Path | run5 | yes — R56 `w` -> R55 |
| R56 Fork in Path | `ne` | R57 Junction with Warm Walls | run5 | yes — R57 `s` -> R56 |
| R56 Fork in Path | `se` | R60 Limestone Passage | run5 | yes — R60 `n` -> R56 |
| R57 Junction with Warm Walls | `n` | R58 Breath-taking View | run5 | yes — R58 `s` -> R57 |
| R57 Junction with Warm Walls | `e` | R59 Boulder Chamber | run5 | yes — R59 `w` -> R57 |
| R60 Limestone Passage | `s` | R61 Front of Barren Room | run5 | yes — R61 `w` -> R60 |
| R61 Front of Barren Room | `e` | R62 Barren Room | run5 | yes — R62 `w` -> R61 |
| R26 Complex Junction | `e` | R63 Anteroom | run5 | yes — R63 `u` -> R26 |
| R63 Anteroom | `w` | R28 Bedquilt | run5 | not tested |
| R63 Anteroom | `e` | R64 Witt's End | run5 | yes — R64 `e` -> R63 |
| R29 Swiss Cheese Room | `e` | R30 Soft Room | run5 | yes — R30 `w` -> R29 |
| R30 Soft Room | `n` | — | run5 | **REFUSED** |
| R30 Soft Room | `s` | — | run5 | **REFUSED** |
| R30 Soft Room | `e` | — | run5 | **REFUSED** |
| R30 Soft Room | `u` | — | run5 | **REFUSED** |
| R30 Soft Room | `d` | — | run5 | **REFUSED** |
| R29 Swiss Cheese Room | `ne` | R28 Bedquilt | run5 | not tested |
| R31 East End of Twopit | `d` | R38 East Pit | run5 | yes — R38 `u` -> R31 |
| R32 West End of Twopit | `d` | R33 West Pit | run5 | yes — R33 `u` -> R32 |
| R34 Slab Room | `s` | R32 West End of Twopit | run5 | not tested |
| R35 Narrow Corridor | `e` | R33 West Pit | run5 | yes — R33 `climb` -> R35 |
| R36 Giant Room | `s` | R35 Narrow Corridor | run5 | yes — R35 `w` -> R36 |
| R27 Shell Room | `u` | R44 Arched Hall | run5 | yes — R44 `d` -> R27 |
| R27 Shell Room | `d` | R42 Long Sloping Corridor | run5 | yes — R42 `u` -> R27 |
| R42 Long Sloping Corridor | `d` | R43 Cul-de-Sac | run5 | yes — R43 `u` -> R42 |
| R24 Dirty Passage | `e` | R65 Brink of Clean Pit | run5 | yes — R65 `w` -> R24 |
| R65 Brink of Clean Pit | `d` | R66 Bottom of Stream Pit | run5 | yes — R66 `u` -> R65 |

**Walls, recorded so nobody re-probes them:** R51 is a dead end;
R58's only exit is `s`; R59's only exit is `w`; R62's only exit is `w`; R61 `n` and `s` are
**walls** (the way back to R60 is `w`); R30 refuses `n`,`s`,`e`,`u`,`d`; R29 `nw` refused
3 of 4 attempts; R26 `d` and `s` are walls; R44 `u` is blocked by debris.

**R53/R54 `cross` is gated on `troll`** — registered in `colossal_mapparse.GATES`. The gate is
a **toll, not an unlock**: it opens for exactly one crossing per treasure thrown, in whichever
direction. Treating it as a normal gate is how a plan ends up stranded on the far side with
nothing left to throw. A route that crosses twice needs **two** treasures in the manifest.

### ⚠ `plugh` WAS NEVER AN EDGE — THE WHOLE WESTERN CAVE WAS UNROUTABLE

`plugh` is the most-used command in run 5 — roughly a dozen traversals — and it appeared
**nowhere in the connection table**. Consequence: from R02 the router could reach only **42**
rooms, none of them R33, R50 or R62. Every planned route to the west cave, the beanstalk, the
Ming vase or the bear returned **NO PATH**, and the map looked broken when the omission was a
missing row. `xyzzy` (R02 → R08) was there; its twin was not.

| from | cmd | to | turn | reverse confirmed? |
|---|---|---|---|---|
| R02 Well House | `plugh` | R21 Y2 | run5 | yes — R21 `plugh` -> R02 |
| R08 | `xyzzy` | R02 Well House | run5 | yes — R02 `xyzzy` -> R08 |

**Both directions walked repeatedly in run 5.** A magic word is an edge like any other; it
having no compass direction is exactly why it slipped out of a table organised by direction.


## RUN 6 — ALL-DIFFERENT MAZE: THE 21 UNTESTED DIRECTIONS

Run 6 lost its bottle, keys and food to a dwarf's knife, which deleted the bear/chain objective
and left the maze as the only unexplored ground still reachable (lamp + rod only).

| from | cmd | to | turn | reverse confirmed? |
|---|---|---|---|---|
| MA | `e` | MG | run6 | not tested |
| MG | `d` | MD | run6 | not tested |
| MD | `e` | MJ | run6 | not tested |
| MJ | `n` | MF | run6 | not tested |
| MF | `n` | MK | run6 | not tested |
| MK | `s` | MH | run6 | not tested |
| MH | `e` | ME | run6 | not tested |
| ME | `w` | MJ | run6 | not tested |
| MJ | `s` | ME | run6 | **dwarf blocked the 1st attempt, through on the 2nd** |
| ME | `n` | MA | run6 | not tested |
| MI | `s` | MB | run6 | not tested |
| MB | `n` | MH | run6 | not tested |
| MH | `w` | MB | run6 | **dwarf blocked the 1st attempt, through on the 2nd** |
| MB | `e` | MK | run6 | not tested |
| MK | `u` | MI | run6 | not tested |
| MI | `e` | MF | run6 | not tested |
| MF | `w` | MG | run6 | confirmed twice in run 6 |
| MI | `w` | MA | run6 | not tested |
| **MF** | `s` | **MV Vending Machine dead end** | run6 | yes — MV `n` -> MF |
| MK | `w` | ME | run6 | not tested |
| MC | `e` | MI | run6 | not tested |
| MV | `e` | — | run6 | **REFUSED** — "There is no way to go that direction" |
| MV | `u` | — | run6 | **REFUSED** |
| MV | `d` | — | run6 | **REFUSED** |

**Identification is by the exact wording**, read against the table at the top of the maze
section — never from where I expected to be. The two traps, both live in this run:
- **MD** `A TWISTING MAZE OF LITTLE` vs **MJ** `A TWISTY MAZE OF LITTLE` — *twisting* / *twisty*.
- **ME** `A TWISTY LITTLE MAZE OF` vs **MG** `A LITTLE TWISTY MAZE OF` — transposed.

### RUN 8 — THE FAR SIDE OF THE CHASM: R54 TAKEN OFF 0/6 (partial)

Reached by paying the troll with the **jewel-encrusted trident**
(`throw trident` → *"The troll catches your treasure and scurries away out of
sight"*), then `cross`. The next reply read *"The troll is nowhere to be
seen"* — **one payment clears him for the run**, so the return crossing is
free and the bear is NOT needed to remove the toll. That corrects the older
note implying food+keys were required to make the bridge passable.

| From | Command | To | Turn | Notes |
|---|---|---|---|---|
| R49 | `e` | — | run8 | **WALL** — first test of an unadvertised R49 exit |
| R49 | `w` | — | run9 | **WALL** — "There is no way to go that direction" |
| R49 | `u` | — | run9 | **WALL** — "There is no way to go that direction" |
| R49 | `d` | — | run9 | **WALL** — "There is no way to go that direction" |
| R53 | `n` | — | run9 | **WALL** — R53 was 0/6; all six now closed |
| R53 | `s` | — | run9 | **WALL** |
| R53 | `e` | — | run9 | **WALL** |
| R53 | `w` | — | run9 | **WALL** |
| R53 | `u` | — | run9 | **WALL** |
| R53 | `d` | — | run9 | **WALL** |
| R54 | `u` | — | run9 | **WALL** — run 8 sent this but it NEVER DELIVERED (Rule 45); now actually tested |
| R54 | `d` | — | run9 | **WALL** — same, run 8's send never reached the game |
| R53 | `throw trident` | — | run8 | toll paid; troll scurries away |
| R54 | `n` | — | run8 | **WALL** |
| R54 | `s` | — | run8 | **WALL** |
| R54 | `e` | — | run8 | **WALL** |
| R54 | `w` | — | run8 | **WALL** |

**R54 `u` and `d` were SENT BUT NEVER ANSWERED** — the bot stopped replying
mid-probe (three consecutive messages, including `check stats`, drew no
response). They are **untested, not walls**. Do not record them either way:
an unanswered command is not evidence, and writing it down as a wall would
be the Rule 21b failure in reverse.

**R54 is therefore 4/6, not 6/6.** Its only known real exit remains `ne` to
R55, plus the bridge back.

### R40 `w` — A STALE "UNEXPLORED" NOTE, RESOLVED

R40's room summary called its west exit *"unexplored"* while the connection
table already carried `R40 w → R41 Steep Incline`. Run 8 sent it: it is R41,
exactly as the table said. **The summary was stale, not the table.** The
"last lead above the one-way drop" was never a lead at all.

### ☠ RUN 7 DEATH — the numbers, measured (T0723)

Killed by a dwarf's knife in the all-alike maze, two rooms past AA, on the
`n` probe out of the food-marked room. Six knives were thrown over roughly
twelve rooms of unbroken pursuit; the sixth connected. Reincarnation was
offered and auto-accepted.

| Quantity | Before | After | Measured |
|---|---|---|---|
| Score | 75 | **65** | **death costs exactly 10 points** |
| Turns | 175 | 185 | — |
| Lamp | Lit (≈155) | **Off (150)** | **fuel SURVIVES death.** The lamp is not consumed, only dropped and switched off |
| Carrying | lamp, axe, bottle | **nothing** | everything carried is scattered |
| Banked diamonds at R02 | present | **present** | **banked treasure survives death** — this is the argument for banking early |
| Markers dropped in the maze | rod@AA, keys@AB, food@(AB `e`) | **still there** | dropped items are not scattered by YOUR death |

> **WHERE YOUR PACK GOES — MEASURED, run 8.** It is **dropped intact in the
> room where you died**, not scattered. Died at R31; the return visit read
> *"There are some keys on the ground here. There is food here. **There is a
> bottle of oil here.** There is a little axe here."* Four items, four
> recovered, and **the oil was still in the bottle** — a fill survives death
> and need not be redone. Only the lamp is relocated, and only to R01.
>
> This corrects the long-standing claim that everything is "scattered into
> the cave", which is what persuaded run 6 that the bottle, the oil, the iron
> door and all access to R40/R41/R49/R50 were gone. They were not. Nobody
> walked back to look. **Death costs 10 points and the walk back.**

**Recovery** is the procedure `colossal_ask.py death` prints, and the ingest
guard now volunteers it unprompted: **the lamp goes to R01, NOT the well
house** — `out` / `get lamp` / `on`. Never send `yes`; the reincarnation
prompt is auto-answered.

> **CORRECTION — "a magic word clears ALL pursuers" is NOT reliable.** The
> dwarf guard has long advised `plugh`/`xyzzy` to shed pursuit. In run 7,
> `plugh` from the well house landed at Y2 and the reply opened with *"There
> is a threatening little dwarf in the room with you! One sharp nasty knife
> is thrown at you!"* — a knife on the arrival turn. Whether that dwarf
> followed through the magic word or was already standing at Y2 is **not
> determinable from one observation**, and that is exactly the point:
> arriving by magic word does not guarantee a dwarf-free room, so the move
> cannot be relied on as an escape. Treat it as "may help", not "clears".

> **DEATH RECOVERY — PROCEDURE VERIFIED END TO END (T0726–T0728).** The
> guard's instruction was followed exactly and worked exactly: from the well
> house, `out` → *"You're at end of road again. **There is a shiny brass lamp
> nearby.**"* → `get lamp` → `on`. **The lamp really is at R01**, which is the
> claim run 6 got wrong and wasted a declared-unrecoverable run on. Lamp fuel
> was intact at 150 and the run continued for another 20 turns. No `yes` was
> ever sent; the reincarnation prompt is auto-answered.
>
> **DWARF PURSUIT BREAKS, BUT NOT QUICKLY (T0734–T0739).** A dwarf was
> waiting IN AA on re-entry and threw a knife on the arrival turn. It then
> followed through three consecutive rooms (AA → R15 → R14 → R13) with a
> "threatening little dwarf" line each time, and **vanished between R13 and
> R10** — no dwarf line from the bird chamber onward. So plain movement DOES
> shed a dwarf, after roughly six rooms. Useful, but six rooms is a long way
> to walk unarmed, and it is a tendency observed once, not a counter.

> **`throw axe` is a coin flip, not a solution.** Two throws, two misses
> ("he dodges out of the way"), four turns spent, and the dwarf still had me.
> Earlier in this same run one throw killed a dwarf. **Never plan a fight
> into a route**, and never enter a maze with a dwarf attached: in the
> all-alike maze a `blocks your way` refusal and a wall are indistinguishable,
> so the fight corrupts the mapping as well as risking the run.

### ☠ THE PIRATE TOOK THE DIAMONDS

Entering MA: *"Out from the shadows behind you pounces a bearded pirate! ... he snatches your
treasure and vanishes into the gloom"* — he hides it **"with me chest deep in the maze"**.

The diamonds were picked up at R14 five moves earlier.

> **CORRECTION (run 7, T0682) — THE MAZE IS NOT THE TRIGGER.** This section
> used to read "**carrying any treasure into the maze** feeds the pirate,"
> and that rule is WRONG. In run 7 the pirate pounced at **R47, the
> crossover** — not a maze room — exactly ONE move after `get coins` at R23.
> No maze had been entered with the treasure at all.
>
> Both robberies share the only thing that actually matters: **I was carrying
> treasure in the deep cave.** The maze was a coincidence of the first
> sighting, and this file promoted that coincidence to a rule. Two data
> points, one common factor; the maze was never the common factor.
>
> **Corrected rule: while you carry treasure anywhere below ground, the
> pirate may appear on ANY move. There is no safe corridor.** The only
> defence is to shorten the carry — bank at the well house as directly as
> possible, and never detour while holding treasure.

The upside is unchanged: his chest holds the stolen goods *and* is itself a
treasure, so the chest is worth the loot plus the chest — but it has never
been found.


## ★★ THE ALL-DIFFERENT MAZE — FULLY MAPPED: 66 CORE DIRECTIONS *AND* ALL 44 DIAGONALS

Run 6 closed the last **21 untested core directions** in one sortie, on lamp and rod alone. The
edges themselves are the `run6` rows in the connection table above and in the generated
*maze-matrix* block below; they are not listed a third time here.

**Not one of the 21 was a wall.** Every single direction led to another maze room. That is the
structural opposite of the all-alike maze, which measured **47% walls** — and it is why the
fingerprint/knock algorithm was always going to be useless here and essential there.

### MV — THE VENDING MACHINE DEAD END

> *Dead end. There is a message scrawled in the dust in a flowery script, reading: "This is not
> the maze where the pirate leaves his treasure chest." There is a massive vending machine here.
> The instructions on it read: "Drop coins here to receive fresh batteries."*

- **Only exit is `n` → MF.** (The first `n` was dwarf-blocked; the second went through.)
- Needs **coins**, which this run did not have — they were never collected and the carried items
  were lost to the death at turn 49.
- **15 commands from the well house**, needing only lamp + rod + coins. See workflow Rule 26.

### WHAT THIS SETTLES ABOUT BOTH MAZES

| | all-different (MA–MK, MV) | all-alike |
|---|---|---|
| Rooms | 11 + MV dead end | ~6 known + dead ends |
| Walls | **0 of 66** | **47%** |
| Identity | unique wording per room | identical; needs markers/fingerprints |
| **Vending machine** | **YES — MV, off MF `s`** | no |
| **Pirate's chest** | **NO** — the dust message says so outright | **yes, by elimination** |

### ★★★ THE VENDING MACHINE, USED. BATTERIES IN HAND (run 6, turn ~133)

| Command | Reply |
|---|---|
| `drop coins` (at MV) | **"There are fresh batteries here."** |
| `get batteries` | **OK** |

**The transaction is `drop coins`, not `buy batteries`.** The machine's own instruction —
"Drop coins here to receive fresh batteries" — is literal, and the batteries appear as a floor
item that must then be picked up. Two commands, two turns.

**Full verified sequence, well house to batteries — needs only lamp, rod, coins:**
`in` · `get lamp` · `on` · `xyzzy` · `get rod` · `xyzzy` · `plugh` · `e` · `u` · `w` ·
`wave rod` · `w` · `w` · `w` · `w` (R17) · `n` (R47) · `e` (R23) · `get coins` · `w` · `s`
(R17) · `s` (MA) · `e` (MG) · `d` (MD) · `d` (MI) · `e` (MF) · `s` (MV) · `drop coins` ·
`get batteries`

**The coins are spent.** They are a treasure (score) traded for lamp life. Whether that is worth
it depends on the run: with 213 lamp left when I bought them, it was not strictly necessary —
but it is the only way to extend a run past the lamp, so on a long run it is the difference
between finishing and going dark.

**This closes the objective that runs 3, 4 and 5 were built around** — and it was reached in a
run that had already *died once* and lost its keys, food and bottle. It needed none of them.


### VOCABULARY — `get nugget` IS NOT A COMMAND

`get nugget` → **"I don't know that word."** The noun is **`gold`**: `get gold` → OK.
The room is called the "nugget of gold room" and its description says "a large sparkling
nugget of gold", so "nugget" reads like the obvious noun and is not in the parser's vocabulary.
Cost: one wasted turn standing in a one-exit room with a dwarf throwing knives.

**When a `get` fails with "I don't know that word", the object exists and the NOUN is wrong** —
try the other word in its name before concluding anything about the item.


## THE ALL-DIFFERENT MAZE AS A MATRIX

**Generated** — see *GENERATED — maze-matrix* below, owned by `colossal_views.py`
(a second, standalone generator existed briefly and was deleted: one view, one owner). It used to be pasted here by hand, which is the thing this
whole exercise is trying to stop: a pasted table is a snapshot that silently stops
matching the data it was copied from.

### ⚠ UNTESTED IS NOT A WALL — AND "FULLY MAPPED" MEANT "ADVERTISED EXITS WALKED"

One error, found in four places in run 6's review: **R27, R36, the far side, and R49/R50 were all
labelled fully mapped when what had happened was that the directions the room's description named
were sent.** Those are different claims and only one was earned. R49 was written up as having no
`e`/`w`/`u`/`d`; none of the four was ever sent.

**The description is a hint in both directions.** R29 advertises `nw` and **refuses** it; R50
advertises `n`, which has **never been tried**. An advertised exit may not exist and an
unadvertised one may. Only an attempt is evidence — workflow Rule 21b.

**Where the live list is:** the generated *exploration-gaps* and *maze-matrix* blocks below, and
`python3 colossal_ask.py gaps`. This section deliberately no longer lists the gaps by hand; the
hand-written list that used to sit here went stale the moment run 6 closed the 21 maze directions
it named, which is the same failure one level up.

**Standing leads, as of run 6:** **R50 `n`** (advertised, upward, never sent — the best single
lead in the cave, and it may give the Oriental region a second entrance); R50 `w`; R49 `e w u d`;
**R64 Witt's End**, where only `e` of "passages lead off in *all* directions" has been tried;
**42 all-different diagonals**, of which the only 2 ever tried (`MG sw`→MC, `MK ne`→MG) were both
passages.

**The two mazes behave oppositely on diagonals.** All-alike: 19 of 19 knocks were walls, which is
why Rule 14.2 says not to bother. All-different: 2 of 2 were passages. A rule learned in one maze
was silently carried into the other; Rule 14.2 is now scoped to the all-alike maze only.

**A blank cell in the matrix is "no edge recorded", not "wall".** The grids
(`colossal_maze_grid.py`) keep *wall* and *never tried* as separate states by reading the `—`
destination rows, which is why MV's refusals had to be entered as rows rather than left as prose.


## GENERATED — maze-matrix

<!-- BEGIN GENERATED: maze-matrix — owned by colossal_views.py, do not hand-edit -->

| from | `n` | `s` | `e` | `w` | `ne` | `nw` | `se` | `sw` | `u` | `d` |
|---|---|---|---|---|---|---|---|---|---|---|
| **MA** | MB | MI | MG | MC | MD | MJ | MH | MK | ME | R17 |
| **MB** | MH | MC | MK | MD | MF | MI | MJ | MA | MG | ME |
| **MC** | ME | MJ | MI | MH | MK | MF | MG | MB | MD | MA |
| **MD** | MG | MF | MJ | MK | MH | MC | MB | ME | MA | MI |
| **ME** | MA | MD | MH | MJ | MC | MB | MI | MG | MF | MK |
| **MF** | MK | **MV** | MD | MG | MJ | MH | ME | MI | MB | MC |
| **MG** | MJ | MK | MB | MF | MI | ME | MA | MC | MH | MD |
| **MH** | MI | MG | ME | MB | MA | MK | MD | MF | MC | MJ |
| **MI** | MC | MB | MF | MA | ME | MD | MK | MH | MJ | MG |
| **MJ** | MF | ME | MA | MI | MB | MG | MC | MD | MK | MH |
| **MK** | MD | MH | MC | ME | MG | MA | MF | MJ | MI | MB |
| **MV** | MF | · | wall | · | · | · | · | · | wall | wall |

111 passages · 3 recorded walls · 6 never tried. A `·` is **not** a wall — it means nobody has sent it.

<!-- END GENERATED: maze-matrix -->


## GENERATED — key-routes

<!-- BEGIN GENERATED: key-routes — owned by colossal_views.py, do not hand-edit -->

| from | to | gates assumed | moves | route |
|---|---|---|---|---|
| R02 | R33 — the plant / beanstalk foot | bridge | 7 | `plugh s d bedquilt slab s d` |
| R02 | MV — the VENDING MACHINE (lamp+rod+coins only) | bridge | 12 | `xyzzy pit d w w w w w s n ne s` |
| R02 | R50 — the Ming vase | beanstalk, bridge, door | 6 | `plugh s d bedquilt w oriental` |
| R02 | R62 — the bear / golden chain | beanstalk, bridge, door, troll | 12 | `plugh s d bedquilt w oriental w sw u cross barren e` |
| R12 | R02 — Hall of Mists home (dome open) | bridge | 3 | `u debris xyzzy` |
| R12 | R02 — Hall of Mists home CARRYING THE GOLD | bridge, gold | 13 | `w w w s e s s s n e d debris xyzzy` |

Computed by `colossal_mapparse.route`. **NO PATH** with the gold is correct and load-bearing: the dome is shut while carrying it and R12 has no other way out, so the gold is bird-gated.

<!-- END GENERATED: key-routes -->


## GENERATED — exploration-gaps

<!-- BEGIN GENERATED: exploration-gaps — owned by colossal_views.py, do not hand-edit -->

| room | core tested | never sent |
|---|---|---|
| R02 | 0/6 | n s e w u d |
| R67 | 0/6 | n s e w u d |
| R89 | 0/6 | n s e w u d |
| R94 | 0/6 | n s e w u d |
| AC | 1/6 | n s e u d |
| AG | 1/6 | n s e w d |
| AP50 | 1/6 | n e w u d |
| AP52 | 1/6 | s e w u d |
| AP55 | 1/6 | n s w u d |
| AP58 | 1/6 | n s w u d |
| AP85 | 1/6 | n s w u d |
| R04 | 1/6 | n e w u d |
| R05 | 1/6 | n s e w u |
| R06 | 1/6 | n s e u d |
| R07 | 1/6 | n s e u d |
| R18 | 1/6 | s e w u d |
| R22 | 1/6 | s e w u d |
| R33 | 1/6 | n s e w d |
| R43 | 1/6 | n s e w d |
| R44 | 1/6 | n s e w u |
| R45 | 1/6 | n s e w d |
| R46 | 1/6 | n s w u d |
| R48 | 1/6 | n e w u d |
| R51 | 1/6 | n e w u d |
| R56 | 1/6 | n s e u d |

99 rooms have at least one untested core direction; 18 are complete. Top 25 shown. Rooms whose real exits are words (R02: `out`/`plugh`/`xyzzy`) score 0/6 and are not unexplored.

<!-- END GENERATED: exploration-gaps -->


## WALLS RECOVERED FROM THE MOVE LOG (run 6 review)

`colossal_check.py walls` compares every *"There is no way to go that direction"* in
`colossal_moves.md` against the `—` rows here, and found **22 refusals that were observed and
never recorded as rows**. They had been written as prose — "the only exit is `n`", "nine walls"
— which is invisible to `mp.walls()`, so the gap report and the maze grids showed them as
**never tried**. A wall that is not a row is a direction somebody will spend a turn re-testing.

Every row below carries the turn id it came from, so each is checkable against the log.

| from | cmd | to | turn | note |
|---|---|---|---|---|
| AB | `n` | — | T0510 | **REFUSED**, recovered from the log |
| AB | `se` | — | T0509 | **REFUSED**, recovered from the log |
| ADEAD5 | `d` | — | T0546 | **REFUSED**, recovered from the log |
| ADEAD5 | `e` | — | T0548 | **REFUSED**, recovered from the log |
| ADEAD5 | `n` | — | T0547 | **REFUSED**, recovered from the log |
| ADEAD5 | `ne` | — | T0542 | **REFUSED**, recovered from the log |
| ADEAD5 | `nw` | — | T0543 | **REFUSED**, recovered from the log |
| ADEAD5 | `se` | — | T0544 | **REFUSED**, recovered from the log |
| ADEAD5 | `sw` | — | T0545 | **REFUSED**, recovered from the log |
| ADEAD5 | `w` | — | T0549 | **REFUSED**, recovered from the log |
| AG | `ne` | — | T0552 | **REFUSED**, recovered from the log |
| AG | `nw` | — | T0553 | **REFUSED**, recovered from the log |
| AG | `se` | — | T0554 | **REFUSED**, recovered from the log |
| AG | `sw` | — | T0555 | **REFUSED**, recovered from the log |
| AG | `u` | — | T0556 | **REFUSED**, recovered from the log |
| AZ | `d` | — | T0522 | **REFUSED**, recovered from the log |
| AZ | `n` | — | T0518 | **REFUSED**, recovered from the log |
| AZ | `u` | — | T0524 | **REFUSED**, recovered from the log |
| AZ | `w` | — | T0520 | **REFUSED**, recovered from the log |
| AZ1 | `w` | — | T0512 | **REFUSED**, recovered from the log |
| R38 | `d` | — | T0380 | **REFUSED**, recovered from the log |
| R38 | `w` | — | T0379 | **REFUSED**, recovered from the log |

**The check now runs in the brief**, so this cannot silently recur: a refusal in the log with no
row here is a failing check, not a quiet omission. This is workflow R13.5 ("record walls, not
just moves") moved out of prose and into something that enforces itself.

## RUN 7 — "THE KNOWLEDGE RUN"

### R55 · Long East/West Corridor
- First seen: run 5, via R54 `ne`; transcribed verbatim run 9
- Text:
  > You're in a long east/west corridor. A faint rumbling noise can be heard
  > in the distance.
- Short form, seen run 9 (T0773, via R56 `w`): `You're in corridor.`
  Recorded because the heading name ("Long East/West Corridor") does NOT
  appear in it, so `colossal_log._rooms_by_title` can only match this room
  from the recorded form. Without this line the reply resolved to nothing and
  fired "TEXT NOT IN MAP" for a room mapped in run 5.
- Exits: `e` → R56 · `w` → R54 (back to the chasm)
- The rumbling grows toward the NE fork at R56; it is the volcano view, not
  a hazard.

### R56 · Fork in the Path
- First seen: run 5; transcribed verbatim run 9
- Text:
  > The path forks here. The left fork leads northeast. A dull rumbling seems
  > to get louder in that direction. The right fork leads southeast down a
  > gentle slope. The main corridor enters from the west.
- Exits: `ne` → (volcano view side) · `se` → R60 · `w` → R55
- The room names all three of its exits, which is unusual and makes it one of
  the few rooms where "every advertised exit" is likely to be every exit.

### R60 · Limestone Passage
- First seen: run 5; transcribed verbatim run 9
- Text:
  > You are walking along a gently sloping north/south passage lined with
  > oddly shaped limestone formations.
- Exits: `n` → R56 · `s` → R61

### R61 · In Front of Barren Room
- First seen: run 5; transcribed verbatim run 9
- Text:
  > You are standing at the entrance to a large, barren room. A sign posted
  > above the entrance reads: "Caution! Bear in room!"
- Short form: `You're in front of barren room.`
- Exits: `e` → R62 (the bear) · `w` → R60

### R62 · Barren Room  ← ☠ ONE-EXIT, and the GOLDEN CHAIN
- First seen: run 9 — **no earlier run reached it**
- Text:
  > You are inside a barren room. The center of the room is completely empty
  > except for some dust. Marks in the dust lead away toward the far end of
  > the room. The only exit is the way you came in. There is a ferocious cave
  > bear eying you from the far end of the room! The bear is locked to the
  > wall with a golden chain!
- Exits: `w` → R61. **THE ROOM SAYS SO ITSELF**: "The only exit is the way you
  came in." This is a structural one-exit room, not a gated one, so Rule 24
  applies permanently — never enter with a dwarf, and do not linger.
- **The chain sequence, both steps CONFIRMED run 9** (they were `[inferred]`
  in the plan):
  - `feed bear` → "The bear eagerly wolfs down your food, after which he
    seems to calm down considerably and even becomes rather friendly."
  - `unlock chain` → "The chain is now unlocked." (needs the keys)
  - `get chain` → OK. **TREASURE.**
- **The food is CONSUMED by `feed bear`.** The plan's later `drop food` step
  is moot and would be a wasted turn — there is nothing left to drop.
- Five turns of business in a one-exit room is the exposure here. Run 9 cut it
  to three by dropping the spent keys OUTSIDE instead of in the room.

### R53 · SW Side of Chasm  ← the troll bridge
- First seen: run 5, via R52 Sloping Corridor `u`
- Text:
  > You are on one side of a large, deep chasm. A heavy white mist rising up
  > from below obscures all view of the far side. A sw path leads away from
  > the chasm into a winding corridor. A rickety wooden bridge extends across
  > the chasm, vanishing into the mist. A sign posted on the bridge reads,
  > "stop! Pay troll!"
- After payment the last line becomes: `The troll is nowhere to be seen.`
- Exits: `sw` → R52 · `cross` → R54, **GATED on `troll`**
- Walls: **`n`, `s`, `e`, `w`, `u`, `d` — all six closed run 9.** The room was
  0/6 before this. It has exactly two ways out.
- **THE GATE IS NAMED `troll`, NOT `bridge`.** The snapshot has written
  "bridge" in `Gates done` since run 8, and `GATES[("R53","cross")]` looks for
  `troll`, so the toll could be PAID and the router would still refuse to plan
  a crossing. Nothing caught it because a gate that reads shut is
  indistinguishable from one not yet opened. `mapparse.gates_done()` now
  aliases bridge -> troll.
- **PAY BEFORE PROBING.** With the toll unpaid, `cross` is gated and `sw` is
  the ONLY usable exit, so this is a Rule 24 room — and the plan originally
  had six probes standing here first. Paying first costs nothing and makes it
  a two-exit room. `colossal_ask.py danger R53` only reports this correctly
  because it was made gate-aware in run 9.
- `throw trident` is a recorded WALL here: the troll does not take just any
  treasure offered any way.

### R67 / R68 · Plover Room and Dark Room — TRANSCRIPTION PENDING

Run 9 visited both in Phase B and took the platinum pyramid from R68, but did
NOT capture their long-form text character-exact, so no `- Text:` block is
written here. **A paraphrase would be worse than nothing**: the room matchers
compare verbatim, so an approximate block would make real replies fail to
match while looking as if the room were transcribed.

What is known and safe to state:
- R67 short form seen run 9: `You're in PLOVER room. There is an emerald here
  the size of a PLOVER's egg!`
- R67 is reached by `plover` at Y2 and returns there the same way.
- `plover` carries the whole pack EXCEPT the emerald, which stays on the R67
  floor (run 8). `R67 w` accepts **max 1 line, emerald only**; `R69 e` the
  same. So the emerald leaves only through the Alcove tunnel, with an
  otherwise EMPTY pack.
- R68 is `ne` from R67 and held the pyramid; `s` returns to R67.

Phase I goes to R67. Capture both long forms on that visit and replace this
note with proper sections.

### R70 · Secret N/S Canyon  ← NEW, DISCOVERED RUN 9

- First seen: run 9, by a RANDOM DRAW on `R28 u` while routing home. Not
  reached deliberately; the draw is what found it (see the R28 section).
- Text, character-exact:
  > You are in a secret n/s canyon above a sizable passage.
- Exits: **`d` → R28 Bedquilt (TESTED run 9, the escape route).** `n` and `s`
  are advertised by the name and still UNTESTED; per the R28 lesson on this
  page, an advertisement is not proof of an exit. (Source: `n` → loc 71
  junction of three secret canyons, `s` → loc 111 top of stalactite.)

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R70 Secret N/S Canyon | `d` | R28 Bedquilt | T0787 | no — R28 `u` is a DRAW (10% here) |
- So the draw is survivable: `R28 u` dispatches you here, and `d` brings you
  straight back. That is worth knowing before the next desync — being thrown
  into R70 is a detour, not a trap.
- Arrived carrying 6 lines (lamp, keys, axe, trident, chain, pillow),
  including TWO unbanked treasures, which is the worst state in which to be
  in unmapped ground: the pirate strikes anywhere below ground (run 7, robbed
  at R47, a plain crossover).
- **This is the room the speedrun's Phase J was looking for** — the plan's
  stated goal was "into the least explored territory so we can find new rooms
  and new treasure". It was found by the one move the plan would never have
  chosen, because routing through a draw is forbidden.

### R37 · Immense North/South Passage  ← the IRON DOOR
- First seen: T0389; transcribed verbatim run 9
- Text, door SHUT:
  > You are at one end of an immense north/south passage. The way north is
  > barred by a massive, rusty, iron door.
- Text, after `oil door`:
  > ...The way north leads through a massive, rusty, iron door.
- Exits: `s` → R36 Giant Room · `n` → R40, **GATED on `door`**
- **A RULE 24 TRAP UNTIL THE DOOR IS OILED AND OPENED.** Two exits are
  recorded but `n` is gated, so with the door shut `s` is the only usable one.
  `colossal_ask.py danger R37` reports this correctly only since it was made
  gate-aware in run 9; before that it called the room safe on two exits.
- Sequence: `oil door` ("The oil has freed up the hinges so that the door
  will now move, although it requires some effort.") then `open door` (OK).
  The text changes from "barred by" to "leads through" after the oil.

### R41 · Steep Incline  ← ONE-WAY DOWN
- First seen: run 5; transcribed verbatim run 9
- Text:
  > You are at the top of a steep incline above a large room. You could climb
  > down here, but you would not be able to climb up. There is a passage
  > leading back to the north.
- Exits: `d` → R49 (**ONE-WAY, the room says so itself**) · `n` → R40
- The game states the one-way property in the room description, which is rare
  and worth trusting: there is no need to test `u` from R49 to learn it.

### R52 · Sloping Corridor
- First seen: run 5; transcribed verbatim run 9
- Text:
  > You are in a long winding corridor sloping out of sight in both
  > directions.
- Exits: `u` → R53 (the chasm) · `d` → R49

### R54 · NE Side of Chasm  ← far side, past the troll
- First seen: run 8; transcribed verbatim run 9
- Text:
  > You are on the far side of the chasm. A ne path leads away from the chasm
  > on this side. A rickety wooden bridge extends across the chasm, vanishing
  > into the mist. A sign posted on the bridge reads, "stop! Pay troll!"
- Short form: `You're on ne side of chasm.` After payment the troll line
  becomes `The troll is nowhere to be seen.`
- Exits: `ne` → R55 · `cross` → R53, **GATED on `troll`**
- Walls: `n`, `s`, `e`, `w` and **`u`, `d` (run 9)**. The `u`/`d` pair was
  SENT in run 8 but never delivered (Rule 45), so it read as tested when it
  was not; run 9 actually tested them.
- **THE TOLL IS PER CROSSING, EACH WAY. ONE PAYMENT DOES NOT CLEAR THE RUN.**
  Measured run 9: paid `throw silver` on the outbound crossing, the reply read
  "The troll is nowhere to be seen", walked to R62 and back, and the return
  `cross` was REFUSED — "The troll steps out from beneath the bridge and
  blocks your way... insists you throw him a treasure before you may cross."
- **The claim that one payment clears the run was WRONG, and so was my
  "confirmed run 9" on it.** The plan carried it from run 8; I then upgraded it
  to confirmed on the evidence that the troll was ABSENT while I walked AWAY
  from the bridge. Absence beside the bridge is not a free crossing, and
  walking away is not crossing. That is the same mistake as reading `0/20` on
  a pacing counter during a block and concluding the rate was fine: the
  measurement did not test the claim.
- `colossal_ask.py prereq chain` had it RIGHT the whole time — "the troll
  charges ONE treasure PER CROSSING, EACH WAY -- hence two" — and the plan and
  this file disagreed with it. **When two sources disagree, the computed tool
  beats the prose.**
- So a round trip across the chasm costs TWO treasures. Pay the outbound with
  something expendable and the return with the GOLDEN EGGS, because the eggs
  are the only treasure with a recovery path: "fee fie foe foo" at R36 Giant
  Room returns them to the nest in classic Adventure. R36 is 9 moves from R53.

### R50 · Oriental Room  (source loc 97)
- First seen: run 5; text transcribed from T0892 (cycle 7: R50 had table rows
  only, so tools that match a room by its text could not find it)
- Text:
  > This is the Oriental room. Ancient Oriental cave drawings cover the walls.
  > A gently sloping passage leads upward to the north, another passage leads
  > se, and a hands and knees crawl leads west.
- Holds the Ming vase at the start (needs the pillow).

### R49 · Large Low Room  ← reached ONLY by the one-way drop
- First seen: run 5, via R41 Steep Incline `d`
- Text:
  > You are in a large low room. Crawls lead north, se, and sw.
- Exits: `n` → R51 · `se` → R50 Oriental Room · `sw` → R52
- Walls: `e` (run 8), **`w`, `u`, `d` (run 9)** — all answered "There is no
  way to go that direction"
- **Entry is ONE-WAY.** R41 says so in its own text: "You could climb down
  here, but you would not be able to climb up." The verified way back out is
  `se se ne u e u n plugh` (8 moves, via R50), so this is not a trap.
- **Still untested: `s`, `ne`, `nw`.** The room advertises exactly three
  crawls and all three are walked, so these are very likely walls — but
  "advertises three" is not "has three". R27 Shell Room was recorded as
  "every ADVERTISED exit walked" and that is a different claim from mapped;
  R64 Witt's End advertised "all directions" and every one was a self-loop.
  Four of the seven unadvertised directions here are now closed by test.

### R64 WITT'S END — ALL FIVE UNTESTED DIRECTIONS CLOSED  ⚠ SUPERSEDED

> **SUPERSEDED BY "R64 WITT'S END — CORRECTED, RUN 7. IT IS A TRAP." BELOW.**
> Read that section, not this one. This one was written when only `e` had been
> tried and it leaves the impression that `e` is a dependable exit. It is not:
> `e` is a RANDOM DRAW and took ~11 attempts to release. Kept for the history
> of how the room was mapped, not as current guidance.


The room advertises *"Passages lead off in **all** directions"* and only `e` had ever been tried.
All five now have been, and **every one returns you to R64**:

| from | cmd | result |
|---|---|---|
| R64 | `n` | "crawled around in some little holes and wound up back in the main passage" |
| R64 | `s` | same wording |
| R64 | `u` | same wording |
| R64 | `d` | same wording |
| R64 | `w` | **DIFFERENT WORDING** — "crawled around in some little holes and **found your way blocked by a recent cave-in**. You are now back in the main passage." |

**These are NOT edges and NOT walls.** The "little holes" sentence is the Rule 19 tell for a
**random draw that failed**, exactly as at Bedquilt and R29 `nw`. They are recorded here as
observations, not as rows, because a row would make the router believe in a passage that does not
reliably exist.

**Witt's End is a five-way trap with one real exit (`e` → R63 Anteroom).** Its reputation is
earned: the advertised "all directions" is true only in the sense that all of them are holes you
crawl back out of. **Nothing here is worth a second visit** beyond dropping the magazines.

**The `w` wording is new and is the interesting part.** "Blocked by a recent cave-in" is a
*different* failure message from the other four, which matters because **Rule 21** says a
fingerprint may use only "did I move?" — and this is a clean example of why. Five directions,
identical outcome (no movement), two different sentences. Anyone keying off the words would read
`w` as a distinct kind of exit; keying off movement, it is the same as the other four.

**+1 scored** for `drop magazine` here, confirming the run-5 measurement a second time.


### R64 WITT'S END — CORRECTED, RUN 7. IT IS A TRAP.

**All ten directions tested; every one returns you to R64**, including `e`:

| cmd | result |
|---|---|
| `n` `s` `u` `d` `ne` `nw` `se` `sw` | "crawled around in some little holes and wound up back in the main passage" |
| `w` | **distinct wording** — "...and **found your way blocked by a recent cave-in**" |
| `e` | **the real exit — but a RANDOM DRAW.** ~11 attempts before it released |

**None of these are edges.** The "little holes" sentence is the Rule 19 tell for a failed draw, so
`R64 e -> R63` is not a reliable edge — it is the only direction that *can* work, and it works
occasionally.

**The game offers help, and I never saw it.** After enough failures it printed *"Do you need help
getting out of here?"* and the hint **"Don't go west."** My DOM reader was truncating every reply
to ~100 characters to save tokens, so the offer was cut off mid-sentence; the user read it off
their own screen and handed it to me. See workflow **Rule 42** and `colossal_read.py` — the reader
is now a generated tool with no text truncation, enforced by tests.

**`read magazine` is a dead end:** *"I'm afraid the magazine is written in dwarvish."*

**Cost in run 7:** ~25 turns, one dwarf fight, and an axe left on the floor for six turns because
I was not piping batches through the guards that would have shouted about it. **Witt's End is
worth exactly one visit:** walk in, `drop magazine` for **+1**, then send `e` and expect to send
it many times.

## SOURCE LEADS — what the game's data says exists and we have NOT walked

**Not evidence.** From `source/advent.dat` via `colossal_source.py`. A lead becomes
a map row only when a move with a turn id confirms it. Written as prose (loc
numbers, not connection rows) so the edge and uncited-row checks never mistake a
lead for a recorded edge. Refresh: `colossal_source.py unseen`.

- **Secret canyon system and the DRAGON (rug, 16 pts).** R34 Slab Room `climb` ->
  loc 69 (secret N/S canyon above a large room) -> `s` -> loc 119, the dragon's
  canyon. `kill dragon`, `yes`; the rug starts there. Dead dragon: the room is
  loc 120, whose `e` -> loc 74. Loc 69 `n` -> loc 109 mirror canyon,
  `reservoir` -> loc 113.
- **Secret E/W canyon and the tight canyons.** R19 Mountain King `secret` -> loc
  74 (no snake condition; `sw` gets there 35% of the time). 74 `w` -> 121 (the
  dragon from the east), `d` -> loc 75, ONE-WAY: 75 has no way back up. 75 `n` ->
  loc 77, `s` -> 76 (too tight). 77 `w` -> 78 (boulders, dead end), `n`/`crawl`
  -> R29 Swiss Cheese. So the loop runs Mt King -> 74 -> 75 -> 77 -> Swiss Cheese.
- **R70's untested exits.** `n` -> loc 71 junction of three secret canyons (71
  `n` -> 110 window on pit, `se` -> Bedquilt); `s` -> loc 111 top of stalactite,
  whose `d`/`climb`/`jump` drops ONE-WAY into the all-alike maze at random.
- **Small ones.** R24 Dirty Passage `e`/`crawl` -> loc 37 brink of a small clean
  pit, `d` -> loc 38 (pit with a stream). R02 `downstream` -> loc 79 sewer pipes
  (a message; you come back). Loc 57 brink of pit sits in the all-alike maze
  (`d` -> R10 Bird Chamber).
- **Cul-de-sac, loc 105.** Where the PEARL rolls when the clam is opened.

## RUN 10 — NEW ROOMS (explore cycle 1, planned from the game's own data)

Each room below was reached by a source lead and is now EVIDENCE: verbatim
text, the turn that reached it, and connection rows citing that turn.

### R71 · Secret E/W Canyon above a Tight Canyon  ← NEW, run 10 (source loc 74)
- First seen: **T0824**, by `secret` from R19 — with the snake STILL there.
  The source said `secret` has no snake condition; confirmed. No bird needed.
- Text, character-exact:
  > You are in a secret canyon which here runs e/w. It crosses over a very
  > tight canyon 15 feet below. If you go down you may not be able to get back
  > up.
- Source exits (leads until walked): `e` → R19, `w` → the dragon's canyon
  (loc 121 alive / 120 dead), `d` → loc 75, ONE-WAY (the text says so too).

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R19 Hall of the Mountain King | `secret` | R71 Secret E/W Canyon | T0824 | no |

### R72 · Dragon's Canyon, east side  ← NEW, run 10 (source loc 121)
- First seen: **T0825**, by `w` from R71.
- Text, character-exact, dragon ALIVE:
  > You are in a secret canyon which exits to the north and east. A huge green
  > fierce dragon bars the way! The dragon is sprawled out on a persian rug!!
- `kill dragon` (T0826) killed it in ONE command: the bot AUTO-ANSWERED the
  game's "With what? Your bare hands?" question. No `yes` needed — and none
  should be sent. The game then moved us to R73 (source: loc 120).

### R73 · Dragon's Canyon, middle (the dead dragon)  ← NEW, run 10 (source loc 120)
- First seen: **T0826**, moved here by the game when the dragon died.
- Text, character-exact, right after the kill:
  > You are in a secret canyon which exits to the north and east. The body of
  > a huge green dead dragon is lying off to one side. There is a persian rug
  > spread out on the floor!
- **The PERSIAN RUG** (treasure, 16 pts): `get rug` → OK (T0827).
- Source exits (leads): `n` → loc 69 (canyon above a large room), `e` → R71.

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R71 Secret E/W Canyon | `w` | R72 Dragon's Canyon east | T0825 | no |

### R74 · Wide Place in a Very Tight N/S Canyon  ← NEW, run 10 (source loc 75)
- First seen: **T0829**, by the ONE-WAY `d` from R71. There is no way back up.
- Text, character-exact:
  > You are at a wide place in a very tight n/s canyon.
- Exits walked: `s` → R75 (T0830), `n` → R76 (T0832).

### R75 · Too Tight to Go Further South  ← NEW, run 10 (source loc 76)
- First seen: **T0830**. A dead end; `n` → R74 (T0831).
- Text, character-exact:
  > The canyon here becomes too tight to go further south.

### R76 · Tall E/W Canyon  ← NEW, run 10 (source loc 77)
- First seen: **T0832**.
- Text, character-exact:
  > You are in a tall e/w canyon. A low tight crawl goes 3 feet north and
  > seems to open up.
- Exits walked: `w` → R77 (T0833). Source: `n`/`crawl` → R29 Swiss Cheese,
  `e` → R74. (Swiss Cheese's `canyon` place-word reaches here.)

### R77 · Boulders, Dead End  ← NEW, run 10 (source loc 78)
- First seen: **T0833**. The way back is `s` (T0834), NOT `e`: asymmetric,
  exactly as the source's travel table said.
- Text, character-exact:
  > The canyon runs into a mass of boulders -- dead end.

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R73 Dragon's Canyon middle | `e` | R71 Secret E/W Canyon | T0828 | no |
| R71 Secret E/W Canyon | `d` | R74 Wide Place in Tight Canyon | T0829 | **one-way** (no way up) |
| R74 Wide Place in Tight Canyon | `s` | R75 Too Tight | T0830 | yes — R75 `n` -> R74 (T0831) |
| R75 Too Tight | `n` | R74 Wide Place in Tight Canyon | T0831 | yes |
| R74 Wide Place in Tight Canyon | `n` | R76 Tall E/W Canyon | T0832 | no |
| R76 Tall E/W Canyon | `w` | R77 Boulders Dead End | T0833 | asymmetric — back is `s` |
| R77 Boulders Dead End | `s` | R76 Tall E/W Canyon | T0834 | asymmetric |
| R76 Tall E/W Canyon | `n` | R29 Swiss Cheese | T0835 | not tested (source: `n`/`crawl` -> loc 66); the pocket's way out, recorded run 14 from the log |

### R78 · Secret N/S Canyon above a Large Room  ← NEW, run 10 (source loc 69)
- First seen: **T0838**, by `climb` from R34 Slab Room.
- Text, character-exact:
  > You are in a secret n/s canyon above a large room.
- Exits walked: `n` → R79 (T0839). Source: `s` → the dragon's canyon (R73 now
  the dragon is dead), `d`/`slab` → R34.

### R79 · Mirror Canyon  ← NEW, run 10 (source loc 109)
- First seen: **T0839**. The game printed the LONG description: a first visit.
- Text, character-exact:
  > You are in a north/south canyon about 25 feet across. The floor is covered
  > by white mist seeping in from the north. The walls extend upward for well
  > over 100 feet. Suspended from some unseen point far above you, an enormous
  > two-sided mirror is hanging parallel to and midway between the canyon
  > walls. (The mirror is obviously provided for the use of the dwarves, who as
  > you know, are extremely vain.) a small window can be seen in either wall,
  > some fifty feet up.
- **The word "dwarves" here is NOT a dwarf.** The gate once read it as one and
  called this a one-exit dwarf trap (fixed run 10: DWARF_RE matches only the
  game's presence messages).
- Exits walked: `n` → R80 (T0840), `s` → R78 (T0842). Short name: "mirror canyon".

### R80 · Reservoir  ← NEW, run 10 (source loc 113)
- First seen: **T0840**.
- Text, character-exact:
  > You are at the edge of a large underground reservoir. An opaque cloud of
  > white mist fills the room and rises rapidly upward. The lake is fed by a
  > stream, which tumbles out of a hole in the wall about 10 feet overhead and
  > splashes noisily into the water somewhere within the mist. The only
  > passage goes back toward the south.
- **WATER (source: section 9 liquid bit).** A bottle can be filled here
  [UNTESTED — no bottle carried run 10]. Also water at loc 38, the pit off R24
  `e`: both far nearer the beanstalk than the surface.
- Exits walked: `s` → R79 (T0841).

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R28 Bedquilt | `slab` | R34 Slab Room | T0837 | no — place-word, deterministic |
| R34 Slab Room | `climb` | R78 Canyon above a Large Room | T0838 | no |
| R78 Canyon above a Large Room | `n` | R79 Mirror Canyon | T0839 | yes — R79 `s` -> R78 (T0842) |
| R79 Mirror Canyon | `n` | R80 Reservoir | T0840 | yes — R80 `s` -> R79 (T0841) |
| R80 Reservoir | `s` | R79 Mirror Canyon | T0841 | yes |
| R79 Mirror Canyon | `s` | R78 Canyon above a Large Room | T0842 | yes |

### R65 · Brink of a Small Clean Climbable Pit  ← first TRANSCRIBED run 10 (source loc 37; named R65 in run 5, provisionally R65 in run 10)
- First seen: **T0848**, by `e` from R24 Dirty Passage (its "To the east is a crawl").
- Text, character-exact:
  > You are on the brink of a small clean climbable pit. A crawl leads west.
- Exits walked: `d` → R66 (T0849), `w` → R24 (T0851).

### R66 · Bottom of a Small Pit with a Stream  ← first TRANSCRIBED run 10 (source loc 38; named R66 in run 5, provisionally R66 in run 10)
- First seen: **T0849**.
- Text, character-exact:
  > You are in the bottom of a small pit with a little stream, which enters
  > and exits through tiny slits.
- **WATER** (the stream; source section 9). R24 → `e`, `d` is 2 moves, so the
  beanstalk's second watering is ~9 moves away instead of ~19 [fill UNTESTED].
- Exits walked: `u` → R65 (T0850).

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R24 Dirty Passage | `e` | R65 Brink of Small Clean Pit | T0848 | yes — R65 `w` -> R24 (T0851) |
| R65 Brink of Small Clean Pit | `d` | R66 Bottom of Small Pit | T0849 | yes — R66 `u` -> R65 (T0850) |
| R66 Bottom of Small Pit | `u` | R65 Brink of Small Clean Pit | T0850 | yes |
| R65 Brink of Small Clean Pit | `w` | R24 Dirty Passage | T0851 | yes |

### R83 · Junction of Three Secret Canyons  ← NEW, run 10 (source loc 71)
- First seen: **T0867**, by `n` from R70.
- Text, character-exact:
  > You are in a secret canyon at a junction of three canyons, bearing north,
  > south, and se. The north one is as tall as the other two combined.
- Short form (T0869): "You're at junction of three secret canyons."
- Exits walked: `n` → R84 (T0868), `s` → R70 (T0870). Source lead: `se` → R28 Bedquilt (UNTESTED).

### R84 · Window on Pit (east side)  ← NEW, run 10 (source loc 110)
- First seen: **T0868**. Dead end; the "shadowy figure" is the window across the pit.
- Text, character-exact:
  > You're at a low window overlooking a huge pit, which extends up out of
  > sight. A floor is indistinctly visible over 50 feet below. Traces of white
  > mist cover the floor of the pit, becoming thicker to the left. Marks in the
  > dust around the window would seem to indicate that someone has been here
  > recently. Directly across the pit from you and 25 feet away there is a
  > similar window looking into a lighted room. A shadowy figure can be seen
  > there peering back at you. The shadowy figure seems to be trying to attract
  > your attention.
- Exits walked: `w` → R83 (T0869). **NEVER `jump`** (source: broken neck, death).

### R85 · Top of Stalactite  ← NEW, run 10 (source loc 111)
- First seen: **T0871**, by `s` from R70.
- Text, character-exact:
  > A large stalactite extends from the roof and almost reaches the floor
  > below. You could climb down it, and jump from it to the floor, but having
  > done so you would be unable to reach it to climb back up.
- Exits walked: `n` → R70 (T0872). Source: `d` is one-way into the maze (UNTESTED, avoid).

**Draw observed (not an edge):** R28 Bedquilt `u` stayed at T0865 and reached R70 at T0866 (source: 10% R70, 10% R25, 80% stay).

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R70 Secret N/S Canyon | `n` | R83 Junction of Three Secret Canyons | T0867 | yes — R83 `s` -> R70 (T0870) |
| R83 Junction of Three Secret Canyons | `n` | R84 Window on Pit | T0868 | yes — R84 `w` -> R83 (T0869) |
| R84 Window on Pit | `w` | R83 Junction of Three Secret Canyons | T0869 | yes |
| R83 Junction of Three Secret Canyons | `s` | R70 Secret N/S Canyon | T0870 | yes |
| R70 Secret N/S Canyon | `s` | R85 Top of Stalactite | T0871 | yes — R85 `n` -> R70 (T0872) |
| R85 Top of Stalactite | `n` | R70 Secret N/S Canyon | T0872 | yes |

## RUN 11 — NEW ROOMS (explore cycle 2)

### R86 · Hill in Road  ← NEW, run 11 (source loc 2) · SURFACE
- First seen: **T0874**, by `w` from R01.
- Text, character-exact:
  > You have walked up a hill, still in the forest. The road slopes back down
  > the other side of the hill. There is a building in the distance.
- Exits walked: `s` → R87 (T0875). Source: road/east/north/d → R01, forest → loc 5.

### R87 · Open Forest  ← NEW, run 11 (source loc 5) · SURFACE
- First seen: **T0875**.
- Text, character-exact:
  > You are in open forest, with a deep valley to one side.
- Exits walked: `e` → R03 Valley (T0876). Source: forest/north is a 50% draw (loc 5 or loc 6).

### R88 · Misty Cavern  ← NEW, run 11 (source loc 98)
- First seen: **T0894**, by `n` from R50 Oriental Room.
- Text, character-exact:
  > You are following a wide path around the outer edge of a large cavern.
  > Far below, through a heavy white mist, strange splashing noises can be
  > heard. The mist rises up through a fissure in the ceiling. The path exits
  > to the south and west.
- Short form (T0896): "You're in misty cavern."
- Exits walked: `w` → R89 (T0895), `s` → R50 (T0897).

### R89 · Alcove  ← NEW, run 11 (source loc 99)
- First seen: **T0895**.
- Text, character-exact:
  > You are in an alcove. A small nw path seems to widen after a short
  > distance. An extremely tight tunnel leads east. It looks like a very tight
  > squeeze. An eerie light can be seen at the other end.
- Exits walked: `nw` → R88 (T0896). Source: `e` → R67 Plover Room only when
  carrying (almost) nothing — UNTESTED.

### R90 · Anteroom  ← NEW, run 11 (source loc 106)
- First seen: **T0904**, by Bedquilt `d` (draw: 3 stays T0901–T0903, then here).
- Text, character-exact:
  > You are in an anteroom leading to a large passage to the east. Small
  > passages go west and up. The remnants of recent digging are evident. A
  > sign in midair here says "cave under construction beyond this point.
  > Proceed at own risk. [witt construction company]" There are a few recent
  > issues of "spelunker today" magazine here.
- Short form (T0909): "You're in anteroom."
- Exits walked: `e` → R91 (T0906), `u` → R26 Complex Junction (T0910). Source: `w` → R28.
- **Magazine** (`get magazine` T0905) — +1 point if left at Witt's End.

### R91 · Witt's End  ← NEW, run 11 (source loc 108)
- First seen: **T0906**.
- Text, character-exact:
  > You are at Witt's End. Passages lead off in *all* directions.
- Stay text (T0908): "You have crawled around in some little holes and wound up back in the main passage. You're at Witt's End."
- **Every exit but `w` is a 5% draw** back to R90; `w` is a message. Left on the 2nd `e` (T0909).
- `drop magazine` here (T0907) scores +1.

**Draws observed (not edges):** R28 Bedquilt `d` stayed T0901–T0903 and reached R90 Anteroom at T0904 (source: 20%); R91 Witt's End `e` stayed at T0908 and reached R90 at T0909 (source: 5%).

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R01 End of Road | `w` | R86 Hill in Road | T0874 | not tested |
| R86 Hill in Road | `s` | R87 Open Forest | T0875 | not tested |
| R87 Open Forest | `e` | R03 Valley | T0876 | not tested |
| R03 Valley | `n` | R01 End of Road | T0877 | not tested |
| R29 Swiss Cheese | `oriental` | R50 Oriental Room | T0892 | yes — R50 `se` -> R29 (T0898). **The cheap way back IN that runs 5–10 thought did not exist** |
| R50 Oriental Room | `n` | R88 Misty Cavern | T0894 | yes — R88 `s` -> R50 (T0897) |
| R88 Misty Cavern | `w` | R89 Alcove | T0895 | yes — R89 `nw` -> R88 (T0896) |
| R89 Alcove | `nw` | R88 Misty Cavern | T0896 | yes |
| R88 Misty Cavern | `s` | R50 Oriental Room | T0897 | yes |
| R50 Oriental Room | `se` | R29 Swiss Cheese | T0898 | yes |
| R29 Swiss Cheese | `ne` | R28 Bedquilt | T0899 | not tested |
| R90 Anteroom | `e` | R91 Witt's End | T0906 | draw back — T0909 (2nd try) |
| R90 Anteroom | `u` | R26 Complex Junction | T0910 | not tested |

## RUN 12 — THE ALL-ALIKE MAZE BY THE SOURCE'S TRAVEL TABLE (explore cycle 3)

The source's maze table matched every step: AA = loc 42, AB = loc 43, then
`s` `s` `s` `n` through locs 44, 50, 52, 55 (all the generic "all alike"
text, T0938–T0941; our ids AZ1, AP50, AP52, AP55), then the two new rooms below.

### SOURCE LOC IDENTITIES — maze rooms (read by colossal_source.py `loc_to_r`)

Maze rooms all print the same text, so the source tool cannot match them to
our ids by text. This table is the explicit link, each row backed by a walk
whose every step matched the source's travel table (turn ids in the edge
table below). Explicit rows win over text matching.

| Our id | Source loc | Evidence |
|---|---|---|
| AA | loc 42 | T0468 (R15 `s`), run 12 T0937 |
| AB | loc 43 | T0475, run 12 |
| AZ1 | loc 44 | run 4 bottle room; run 12 T0938 |
| AP50 | loc 50 | run 12 T0939 |
| AP52 | loc 52 | run 12 T0940 |
| AP55 | loc 55 | run 12 T0941 |
| R92 | loc 57 | run 12 T0942 (unique text too) |
| R93 | loc 84 | run 12 T0943 |
| R94 | loc 114 | run 12 T0944 (the pirate's den) |
| AX2 | loc 80 | SAME ROOM AS AD (source: AC's only exit `w` is loc 80, and loc 80 `w` loops). Not merged: the move log's room fields say AX2 and the log is append-only |
| R63 | loc 106 | SAME ROOM AS R90, the Anteroom (run 5 id). Not merged, as for AX2 |
| R64 | loc 108 | SAME ROOM AS R91, Witt's End (run 5 id). Not merged, as for AX2 |
| S46 | loc 46 | source only, never walked |
| S47 | loc 47 | source only, never walked |
| S49 | loc 49 | source only, never walked |
| S51 | loc 51 | source only, never walked |
| S53 | loc 53 | source only, never walked |
| S54 | loc 54 | source only, never walked |
| S56 | loc 56 | source only, never walked |
| S86 | loc 86 | source only, never walked |
| S115 | loc 115 | source only, never walked |
| S116 | loc 116 | source only, never walked |
| R40 | loc 95 | table row R40 Cavern with Waterfall quotes the loc 95 text (no ### section, so text matching missed it) |
| ADZd | loc 48 | run 4: AZ1 `d` = source loc 44 `d` -> 48 (dead end) |
| ADZn | loc 82 | run 4: AZ1 `n` = source loc 44 `n` -> 82 (dead end) |
| AP58 | loc 58 | run 14 T1052: R92 `s` = source loc 57 `s` -> 58 (dead end) |
| AP83 | loc 83 | run 14 T1054: R92 `n` = source loc 57 `n` -> 83 |
| AP85 | loc 85 | run 14 T1055: AP83 `w` = source loc 83 `w` -> 85 (dead end) |
| MV | loc 140 | walked edge MF `s` -> MV matches the source travel table (the vending-machine dead end) |
| MA | loc 107 | exact text, all-different maze table (word order identifies the room) |
| MF | loc 112 | exact text, all-different maze table (word order identifies the room) |
| MI | loc 131 | exact text, all-different maze table (word order identifies the room) |
| MK | loc 132 | exact text, all-different maze table (word order identifies the room) |
| MD | loc 133 | exact text, all-different maze table (word order identifies the room) |
| MH | loc 134 | exact text, all-different maze table (word order identifies the room) |
| ME | loc 135 | exact text, all-different maze table (word order identifies the room) |
| MJ | loc 136 | exact text, all-different maze table (word order identifies the room) |
| MG | loc 137 | exact text, all-different maze table (word order identifies the room) |
| MC | loc 138 | exact text, all-different maze table (word order identifies the room) |
| MB | loc 139 | exact text, all-different maze table (word order identifies the room) |
| R23 | loc 30 | walked edge R47 `e` -> R23 matches the source travel table |
| R46 | loc 35 | Y2 `w` (T0212) = source loc 33 `w` -> 35; loc 35 and 110 print identical text |
| AY1 | loc 45 | walked edge AA `s` -> AY1 matches the source travel table |
| R48 | loc 63 | walked edge R47 `n` -> R48 matches the source travel table |
| R51 | loc 73 | walked edge R49 `n` -> R51 matches the source travel table |
| AD | loc 80 | walked edge AA `w` -> AD matches the source travel table |
| AC | loc 81 | walked edge AD `e` -> AC matches the source travel table |
| AH | loc 87 | walked edge AY1 `u` -> AH matches the source travel table |
| R36 | loc 92 | walked edge R35 `w` -> R36 matches the source travel table |
| R39 | loc 93 | walked edge R36 `e` -> R39 matches the source travel table |
| R30 | loc 96 | walked edge R29 `e` -> R30 matches the source travel table |
| R44 | loc 102 | walked edge R27 `u` -> R44 matches the source travel table |
| R42 | loc 104 | walked edge R27 `d` -> R42 matches the source travel table |
| R43 | loc 105 | walked edge R42 `d` -> R43 matches the source travel table |
| R90 | loc 106 | run 11 heading (Anteroom) |
| R91 | loc 108 | walked edge R90 `e` -> R91 matches the source travel table |
| R84 | loc 110 | run 10 heading; loc 110 = the west-side twin of loc 35 |

**The pirate route, every step walked (run 12):** R15 `s` AA `e` AB `s` AZ1
`s` AP50 `s` AP52 `n` AP55 `e` R92 `e` R93 `nw` R94. Out: R94 `se` R93 `n`
R92 `d` R10 (one-way). Pirate/bait strategy: `pirate_bait_leg_workflow.md`.

### AZ1 · All-alike maze, run-4 bottle room (source loc 44)
- Generic all-alike text. Walked in: AB `s` (run 4, T0938). Walked out: `s` → AP50 (T0939), `e` → AB (run 4).
- Source exits (LEADS, not edges): `e` loc 43 (AB), `s` loc 50 (AP50), `d` loc 48 (dead end), `n` loc 82 (dead end). Run 4 walked `d` and `n` as ADZd / ADZn dead ends.

### AP50 · All-alike maze, den route step 4 (source loc 50)
- Generic text. Walked: AZ1 `s` → here (T0939); `s` → AP52 (T0940).
- Source exits (LEADS): `e` loc 44 (AZ1), `w` loc 49, `d` loc 51, `s` loc 52 (AP52).

### AP52 · All-alike maze, den route step 5, self-loop `s` (source loc 52)
- Generic text. Walked: AP50 `s` → here (T0940); `n` → AP55 (T0941).
- Source exits (LEADS): `w` loc 50 (AP50), `e` loc 51, `s` loc 52 (SELF-LOOP), `u` loc 53, `n` loc 55 (AP55), `d` loc 86 (dead end).

### AP55 · All-alike maze, den route step 6, beside the Brink (source loc 55)
- Generic text. Walked: AP52 `n` → here (T0941); `e` → R92 (T0942).
- Source exits (LEADS): `w` loc 52 (AP52), `n` loc 55 (SELF-LOOP), `d` loc 56 (dead end), `e` loc 57 (R92).

### R93 · All-alike maze, the den's doorstep (source loc 84)
- Generic text. Walked: R92 `e` → here (T0943); `nw` → R94 (T0944); `n` → R92 (T0946).
- Source exits (LEADS): `n` loc 57 (R92), `w` loc 83, `nw` loc 114 (R94). The pirate's first step out of the den always lands here.


### SOURCE MESSAGE LOCATIONS (not rooms)

Locs 16, 20, 21, 22, 26, 32, 40, 59, 79, 89, 90 are messages, not places: the
travel table prints a text (a death, "the crack is far too small", "you
clamber up the plant…") and moves you on at once. They need no map id.

### SOURCE-ONLY ROOMS — in the game's data, never walked (ids S<loc>)

Every non-message location of the source now has an id in this map. These
have never been entered, so their exits are LEADS (`colossal_source.py
exits S<loc>` or the loc number), not edges; the planner cannot route
through them until a walk with a turn id confirms an exit.

#### S46 · dead end (source loc 46)
- Text: dead end
- Source exits (LEADS): west/out -> loc 45 AY1 you are in a maze of twisty little passages, a

#### S47 · dead end (source loc 47)
- Text: dead end
- Source exits (LEADS): east/out -> loc 45 AY1 you are in a maze of twisty little passages, a

#### S49 · you are in a maze of twisty little passages, all alike. (source loc 49)
- Text: you are in a maze of twisty little passages, all alike.
- Source exits (LEADS): east -> loc 50 AP50 you are in a maze of twisty little passages, a; west -> loc 51 ---- you are in a maze of twisty little passages, a

#### S51 · you are in a maze of twisty little passages, all alike. (source loc 51)
- Text: you are in a maze of twisty little passages, all alike.
- Source exits (LEADS): west -> loc 49 ---- you are in a maze of twisty little passages, a; upward -> loc 50 AP50 you are in a maze of twisty little passages, a; east -> loc 52 AP52 you are in a maze of twisty little passages, a; south -> loc 53 ---- you are in a maze of twisty little passages, a

#### S53 · you are in a maze of twisty little passages, all alike. (source loc 53)
- Text: you are in a maze of twisty little passages, all alike.
- Source exits (LEADS): west -> loc 51 ---- you are in a maze of twisty little passages, a; north -> loc 52 AP52 you are in a maze of twisty little passages, a; south -> loc 54 ---- dead end

#### S54 · dead end (source loc 54)
- Text: dead end
- Source exits (LEADS): west/out -> loc 53 ---- you are in a maze of twisty little passages, a

#### S56 · dead end (source loc 56)
- Text: dead end
- Source exits (LEADS): upward/out -> loc 55 AP55 you are in a maze of twisty little passages, a

#### S86 · dead end (source loc 86)
- Text: dead end
- Source exits (LEADS): upward/out -> loc 52 AP52 you are in a maze of twisty little passages, a

#### S115 · YOU'RE AT NE END. (source loc 115)
- Text: you are at the northeast end of an immense room, even larger than the giant room. it appears to be a repository for the "adventure" program. massive torches far overhead bathe the room with smoky yell
- Source exits (LEADS): sw -> loc 116 ---- YOU'RE AT SW END.

#### S116 · YOU'RE AT SW END. (source loc 116)
- Text: you are at the southwest end of the repository. to one side is a pit full of fierce green snakes. on the other side is a row of small wicker cages, each of which contains a little sulking bird. in one
- Source exits (LEADS): ne -> loc 115 ---- YOU'RE AT NE END.; d -> message 93 (you stay put)

### R92 · Brink of Pit  ← NEW, run 12 (source loc 57)
- First seen: **T0942**, by `e` from maze loc 55.
- Text, character-exact:
  > You are on the brink of a thirty foot pit with a massive orange column
  > down one wall. You could climb down here but you could not get back up.
  > The maze continues at this level.
- Short form (T0946): "You're at brink of pit."
- Exits walked: `e` → loc 84 (T0943), `d` → **R10 Bird Chamber** (T0947, one-way: the
  fastest way OUT of the all-alike maze).

### R94 · Pirate's Den (dead end)  ← NEW, run 12 (source loc 114)

**Source note (cycle 7, annotation only — no reply edited):** "faint rustling
noises from the darkness behind you" (T0523 and later) is the PIRATE following
an empty-handed player, not a dwarf. Carry any treasure and he robs you, then
his chest and loot wait here. Recipe and rules: `pirate_bait_leg_workflow.md`.

**Source path (cycle 7; walked in run 12, T0937–T0947, now machine-readable as AA, AB, AZ1, AP50, AP52, AP55):** from R15
West End of Hall of Mists `s e s s s n e e nw` reaches the den (locs 42, 43,
44, 50, 52, 55, 57=R92, 84=R93, 114=R94). The way out is `se n d`, to R10
Bird Chamber. Computed by a BFS over the source's unconditional exits; the
adventuregamers MazeAlike route agrees. The last three steps are verified
(T0943–T0947).

- First seen: **T0944**, by `nw` from loc 84 (R93, generic maze text, T0943).
- Text, character-exact:
  > Dead end
- **No chest at T0944**: the pirate had not appeared this game, so the chest was
  not yet placed. The chest lives HERE once he has.
- Exits walked: `se` → loc 84 (T0945). Source: `se` is the only exit.

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| AB | `s` | AZ1 | T0938 | source (AZ1 = loc 44, the run-4 bottle room) |
| AZ1 | `s` | AP50 | T0939 | source (AP50 = loc 50) |
| AP50 | `s` | AP52 | T0940 | source (AP52 = loc 52) |
| AP52 | `n` | AP55 | T0941 | source (AP55 = loc 55) |
| AP55 | `e` | R92 Brink of Pit | T0942 | source: R92 `w` -> AP55 (untested) |
| R92 Brink of Pit | `e` | R93 (loc 84) | T0943 | yes — R93 `n` -> R92 (T0946) |
| R93 (loc 84) | `nw` | R94 Pirate's Den | T0944 | yes — R94 `se` -> R93 (T0945) |
| R94 Pirate's Den | `se` | R93 (loc 84) | T0945 | yes |
| R93 (loc 84) | `n` | R92 Brink of Pit | T0946 | yes |
| R92 Brink of Pit | `d` | R10 Bird Chamber | T0947 | **one-way** |

## RUN 13 — ACROSS THE TROLL BRIDGE WITH THE BEAR (explore cycle 4)

### THE BEAR SCARES OFF THE TROLL — ONE TOLL, NOT TWO
| Turn | Command | Reply |
|---|---|---|
| T0979 | `throw silver` (R53) | "The troll catches your treasure and scurries away out of sight." |
| T0980 | `cross` | far side reached |
| T0992 | `feed bear` (R62) | "The bear eagerly wolfs down your food, after which he seems to calm down considerably and even becomes rather friendly." |
| T0993 | `unlock chain` | "The chain is now unlocked." |
| T0994 | `get chain` | OK |
| T0995 | `get bear` | OK — then every room reply opens "You are being followed by a very large, tame bear." |
| T0999 | `cross` (R54, carrying the bear) | "The troll steps out from beneath the bridge and blocks your way." — you do NOT move |
| T1000 | `drop bear` | "The bear lumbers toward the troll, who lets out a startled shriek and scurries away. The bear soon gives up the pursuit and wanders back." |
| T1001 | `cross` | SW side, "The troll is nowhere to be seen." — **free crossing, troll gone for good** |

**Never `cross` while carrying the bear when the troll will NOT block** (source:
the bridge collapses under the bear — fatal). It blocked here because the
outbound crossing had already been made (port: troll prop 1).

### R57 · Junction with Warm Walls — transcribed run 13 (source loc 125)
- Text, character-exact (T0983):
  > The walls are quite warm here. From the north can be heard a steady roar,
  > so loud that the entire cave seems to be trembling. Another passage leads
  > south, and a low crawl goes east.
- Short form (T0986): "You're at junction with warm walls."

### R58 · Breath-taking View — transcribed run 13 (source loc 126)
- Text, character-exact (T0987), 1282 characters:
  > You are on the edge of a breath-taking view. Far below you is an active
  > volcano, from which great gouts of molten lava come surging out, cascading
  > back down into the depths. The glowing rock fills the farthest reaches of
  > the cavern with a blood-red glare, giving every- thing an eerie, macabre
  > appearance. The air is filled with flickering sparks of ash and a heavy
  > smell of brimstone. The walls are hot to the touch, and the thundering of
  > the volcano drowns out all other sounds. Embedded in the jagged roof far
  > overhead are myriad twisted formations composed of pure white alabaster,
  > which scatter the murky light into sinister apparitions upon the walls. To
  > one side is a deep gorge, filled with a bizarre chaos of tortured rock which
  > seems to have been crafted by the devil himself. An immense river of fire
  > crashes out from the depths of the volcano, burns its way through the gorge,
  > and plummets into a bottomless pit far off to your left. To the right, an
  > immense geyser of blistering steam erupts continuously from a barren island
  > in the center of a sulfurous lake, which bubbles ominously. The far right
  > wall is aflame with an incandescence of its own, which lends an additional
  > infernal splendor to the already hellish scene. A dark, foreboding passage
  > exits to the south.

### R59 · Chamber of Boulders — transcribed run 13 (source loc 127)
- Text, character-exact (T0984):
  > You are in a small chamber filled with large boulders. The walls are very
  > warm, causing the air in the room to be almost stifling from the heat. The
  > only exit is a crawl heading west, through which is coming a low rumbling.
  > There are rare spices here!

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R50 Oriental Room | `w` | R49 Large Low Room | T0976 | yes — R49 `se` -> R50 (run5) |
| R56 Fork in Path | `barren` | R61 Front of Barren Room | T0990 | source place-word |
| R62 Barren Room | `fork` | R56 Fork in Path | T0996 | source place-word |
| R49 Large Low Room | `bedquilt` | R28 Bedquilt | T1004 | source place-word — **Large Low Room to Bedquilt in ONE move** |

## RUN 14 — THE PIRATE'S CHEST, AND EVERY DEAD END OF THE ALL-ALIKE MAZE (explore cycle 5)

### ☠→💰 THE PIRATE CAME, AND HIS CHEST WAS AT THE DEN
| Turn | Where | Command | Reply |
|---|---|---|---|
| T1060 | R94 → loc 84 | `se` | "Out from the shadows behind you pounces a bearded pirate! "Har, har," he chortles, "I'll just take all this booty and hide it away with me chest deep in the maze!" he snatches your treasure and vanishes into the gloom. You are in a maze of twisty little passages, all alike." |
| T1061 | loc 84 → R94 | `nw` | "Dead end There are diamonds here! The pirate's treasure chest is here!" |
| T1062 | R94 | `get chest` | OK — **the first time any run has held the chest** |
| T1063 | R94 | `get diamonds` | OK — the stolen diamonds, recovered |

The robbery happened one move AFTER leaving the den, carrying the diamonds as
bait; the loot and the chest were placed at the den (loc 114) immediately.
**Recipe:** carry one treasure into the all-alike maze and walk the tour below;
if robbed, go to R94 (`… e`, `nw` from Brink of Pit).

### The all-alike maze, every dead end identified (source table, walked run 14)
Every generic reply matched the source's travel table, move for move.

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| AA | `s` | AY1 | T1031 | AY1 = loc 45 |
| loc 45 | `e` | loc 46 (dead end) | T1032 | yes — loc 46 `w` -> loc 45 (T1033) |
| loc 45 | `s` | loc 47 (dead end) | T1034 | yes — loc 47 `e` -> loc 45 (T1035) |
| loc 45 | `u` | loc 87 | T1036 | yes — loc 87 `u` -> loc 45 (T1037) |
| loc 45 | `n` | AB | T1038 | source |
| loc 44 | `d` | loc 48 (dead end) | T1040 | yes — loc 48 `u` -> loc 44 (T1041) |
| loc 44 | `n` | loc 82 (dead end) | T1042 | yes — loc 82 `s` -> loc 44 (T1043) |
| loc 52 | `d` | loc 86 (dead end) | T1046 | yes — loc 86 `u` -> loc 52 (T1047) |
| loc 55 | `d` | loc 56 (dead end) | T1049 | yes — loc 56 `u` -> loc 55 (T1050) |
| R92 Brink of Pit | `s` | AP58 (dead end) | T1052 | yes — AP58 `e` -> R92 (T1053) |
| R92 Brink of Pit | `n` | AP83 | T1054 | source |
| AP83 | `w` | AP85 (dead end) | T1055 | yes — AP85 `e` -> AP83 (T1056) |
| AP83 | `e` | R93 (loc 84) | T1057 | source |

Every dead end's text is exactly: "Dead end"

## RUN 14 (continued) — THE LAST FOREST ROOM (explore cycle 6, plan 20261206T025239Z)

### R95 · Open Forest near a Road  ← NEW (source loc 6) · SURFACE
- First seen: **T1077**, by `n` from R87 (a draw: T1076 `n` stayed in R87 —
  "You're in forest." — the source gives forest/forward/north 50% loc 5, else loc 6).
- Text, character-exact:
  > You are in open forest near both a valley and a road.
- Source exits: road/north → R01, valley/east/west/d → R03, forest/south → R87.

**Draw observed (not an edge):** R87 `n` stayed at T1076 and reached R95 at T1077.


## 2026-12-06 — SOURCE PLACE-WORD AT R24, for the R66 refill (not yet walked)

The source (advent.dat travel, loc 36 → loc 65, verb `bedqu`) lets `bedquilt`
take you from R24 Dirty Passage straight to R28 Bedquilt. R66 Bottom of
Stream Pit is a WATER room in the source (section 9 bit 2; loc 38), and the
engine replay filled the bottle there and grew the beanstalk on every seed.
**Both VERIFIED live in run 22:** R24 `bedquilt` → R28 at T2546 (and T2577, T2593);
`fill bottle` at R66 → "Your bottle is now full of water." at T2590.

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R24 Dirty Passage | `bedquilt` | R28 Bedquilt | T2546 | source place-word (loc 36 → 65); walked run 22 (also T2577, T2593) |

## 2026-12-06 — SOURCE PLACE-WORDS VERIFIED LIVE in run 23 (chain M3 `…200712Z`)

Each was priced UNVERIFIED by `--source-edges` (first travel row
unconditional) and walked for the first time in run 23. All landed where the
source says.

| From | Cmd | To | Turn | Reverse confirmed? |
|---|---|---|---|---|
| R08 | `pit` | R11 | T2842 | source place-word; walked run 23 |
| R10 | `debris` | R08 | T2869 | source place-word; walked run 23 |
| R07 | `pit` | R11 | T2887 | source place-word; walked run 23 |
| R11 | `debris` | R08 | T2937 | source place-word; walked run 23 |
| R78 | `reservoir` | R80 | T2958 | source place-word; walked run 23 |
| R54 | `barren` | R61 | T2984 | source place-word; walked run 23 |
| R59 | `fork` | R56 | T2994 | source place-word; walked run 23 |
| R40 | `giant` | R36 | T3034 | source place-word; walked run 23 |
| R43 | `shell` | R27 | T3046 | source place-word; walked run 23 |
