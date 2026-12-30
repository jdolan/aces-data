# fokker-e3: where its polishing stands, 25 December 2026

**State (25 Dec, finishing):** even cream linen with fine ribs and faint frame lines, grey-green tubes of its own (`tube`),
a cowl turned in large looping strokes on mid grey, a round compass, its own propeller painter. Older state:

**State:** branch `polish-e3` at `bbebc824` (worktree `~/Coding/aces-data-e3`), all of it on aces-data main. Clear-doped
cream linen with sharp crosses above and below the wings, a pale satin aluminium cowl with a faint turning in its shine
and a riveted band, round black tyres, cream wheel covers, thin rudder and elevator, a laminated orange-brown airscrew.

**Rebuild**, from `scripts/aces`, with `P=~/Coding/quetoo/src/tools/.venv/bin/python3` and
`H=scripts/aces/tools/heavy.sh`, in this order:
1. `$P -I -B aircraft/fokker-e3/finishes.py` (materials of its own: cowl, band, linen, lining, floor, propeller, gunsteel, glass)
2. `$P -I -B aircraft/fokker-e3/wires.py` (wire ends 1 cm under the first skin)
3. `$P -I -B aircraft/fokker-e3/shape.py` (tyres as tori, rudder and elevator 25 mm thick, compass flat on the board)
3a. `$P -I -B aircraft/fokker-e3/skin.py` (the clean skin's linen laid as one even cream; its mask is `linen.png` beside it)
4. `$H $P -I -B acsurfaces.py build surfaces/fokker-e3.py`
5. `$H $P -I -B acdetail.py classes detail/fokker-e3.py`, then `$H $P -I -B acdetail.py build detail/fokker-e3.py`
6. `$P -I -B aircraft/fokker-e3/crosses.py` (skin to 4096, crosses redrawn, copied under the wings, a line on each rib)
Steps 1 to 3 change the shipped OBJs in place and do nothing on a second run. Between steps 5 and 6 the skin is 2048
and has no sharp crosses: **never commit before step 6 has ended.** A whole rerun changes nothing (proven 24 Dec).
There is no rebuild from the original download here: the OBJs on main are the starting point.

**Left to do:** nothing known, until the next blind look.

**Dropped:** the rudder's rim, faceted (some 35 sides: it shows only in a close crop of the side view, not at any
distance that a player sees it from). The cowl as a mirror (the engine reflects no surroundings: the turning is drawn
in colour and shine on mid grey instead). The audit's "compass reads white" (0.00 m2, its card is white) and
"may glare: cowl" (looked at in 05: no glare). Steepest relief 25 degrees against 24 (one degree, ribs alone).

**Not mine:** the pilot's arm may pass through the windscreen and breech in view 07 (the seat: Aircraft's).

**Tried, and no good:** borrowing the AEG's propeller painter (its woods changed and ours turned orange: the painter is
now our own); scratches and pits on cloth (plaster: `relief=0.0, scratches=0.0` on the skin); a warm or pale cowl (reads
as cream paint beside the linen, and its fine strokes as lace); flattening the clean skin alone (the sackcloth is also acsurfaces' generated weave, `weave` and
`tint_weave`, and the clouds are acdetail's fade and grime: all three had to go down together); cowl as filled strokes (granite); as 1 cm lines in colour (grey worms); albedo 106 (reads as
grey-green cloth); any relief on the cowl (the normal map's JPEG blocks show in the highlight: keep `np.zeros`);
fitting rib spans affinely per island (1.3 m wrong: do it per face); sliding the compass sideways only (it still
overhangs by perspective); wires ended at the nearest skin (ends inside the thin wing came out underneath).

**Decisions that must survive:** turned metal on the cowl, not plain (Orchestrator, for Jay); cowl albedo 128,130,132, 44 looping strokes of 16 to 26 cm, a sixth in colour, `cowl.mat` roughness 0.5, hardness 2, specularity 2.5; clear glass 238,242,244; wheel covers
cream 204,190,160; lining 112,93,62; floor 58,44,32; `RIB_LIMIT = 24.0`; `PATCHES = 2`, `OIL = 0.3`, grime 0.15, `FADE_AMOUNT = 0.15`, `WEAR = 0.5`; linen cream 192,176,140, weave 0.005 at period 2; the
band follows the replicas (the original 210/16 has rivets but no strap). No second livery exists.

**Outside the repository:** the rebuild reads nothing from elsewhere. Photographs, to look at only:
`~/Coding/aces-sources/photos/fokker-e3/` (14 photographs and `sources.md`; three rows there still say "not yet
gone by": san-diego, gatow, cockpit, though all three were used). Pictures: `~/Coding/aces-sources/pictures/`
`fokker-e3-71a7ac61` (before), `fokker-e3-fa3621f7`, `fokker-e3-round2`, `fokker-e3-dfd59f27`, `fokker-e3-round4` (last;
`fokker-e3-dcbb558f` is a link to it).

**30 December: baked afresh and thinned.** The shipped occlusion was older than the model, so `tools/aircraftfu/convert/acocclusion.py`
ran first; from a few metres it looks as it did. Then `tools/aircraftfu/convert/acthin.py fokker-e3`, as rebuild.sh ends now: 100,822
triangles to 98,868 in all its parts, the airframe's 17,330 to 15,709. Triangles are only taken out, those that each
part hides itself; no corner is moved. Looked at in 684 pictures before and after: 6 pixels of 473 million differ,
none in patches and none of sky through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures.
A thinned OBJ is marked, and is neither baked nor thinned again: to change anything earlier, bring back the OBJs from
718e1778. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 320 triangles: 100,822 to 99,188, where the thinning before left 98,868. Thinned from the OBJs of
718e1778. Looked at old against new from 1,965 places round all that went, 0.5 to 4 m off: 12 pixels of 1,831 million
differ in all the 2,649 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.
