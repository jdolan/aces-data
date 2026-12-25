# fokker-e3: where its polishing stands, 25 December 2026

**State:** branch `polish-e3` at `bbebc824` (worktree `~/Coding/aces-data-e3`), all of it on aces-data main. Clear-doped
cream linen with sharp crosses above and below the wings, a pale satin aluminium cowl with a faint turning in its shine
and a riveted band, round black tyres, cream wheel covers, thin rudder and elevator, a laminated orange-brown airscrew.

**Rebuild**, from `scripts/aces`, with `P=~/Coding/quetoo/src/tools/.venv/bin/python3` and
`H=~/Coding/aces-sources/tools/pictures/heavy.sh`, in this order:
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

**Left to do**, worst first:
3. Cowl: pale satin, not the mirror-bright turned sheet of San Diego's 246/16. More shine wants an environment to
   reflect, which the engine has not; don't darken it to gain contrast.
4. Rudder's rim is faceted (source geometry, about 16 sides): subdivide the outline.
5. Compass is a squat oval, pressed 3 cm deep (shape.py `DEEP`) so it stays inside the board as the pilot sees it;
   the audit still says it reads white. The cockpit floor's dark wood has never been seen in a picture.
6. Undercarriage and pylon tubes read near-black: the shared casting, Aircraft's to change. Pilot's arm may pass
   through the windscreen and breech in view 07 (seat, Aircraft's). Steepest relief 25 degrees against a limit of 24.

**Tried, and no good:** flattening the clean skin alone (the sackcloth is also acsurfaces' generated weave, `weave` and
`tint_weave`, and the clouds are acdetail's fade and grime: all three had to go down together); cowl as filled strokes (granite); as 1 cm lines in colour (grey worms); albedo 106 (reads as
grey-green cloth); any relief on the cowl (the normal map's JPEG blocks show in the highlight: keep `np.zeros`);
fitting rib spans affinely per island (1.3 m wrong: do it per face); sliding the compass sideways only (it still
overhangs by perspective); wires ended at the nearest skin (ends inside the thin wing came out underneath).

**Decisions that must survive:** turned metal on the cowl, not plain (Orchestrator, for Jay); cowl albedo 168,166,159,
pattern under 5% in colour, `cowl.mat` roughness 0.5, hardness 2, specularity 2.5; clear glass 238,242,244; wheel covers
cream 204,190,160; lining 112,93,62; floor 58,44,32; `RIB_LIMIT = 24.0`; `PATCHES = 2`, `OIL = 0.3`, grime 0.15, `FADE_AMOUNT = 0.15`, `WEAR = 0.5`; linen cream 192,176,140, weave 0.005 at period 2; the
band follows the replicas (the original 210/16 has rivets but no strap). No second livery exists.

**Outside the repository:** the rebuild reads nothing from elsewhere. Photographs, to look at only:
`~/Coding/aces-sources/photos/fokker-e3/` (14 photographs and `sources.md`; three rows there still say "not yet
gone by": san-diego, gatow, cockpit, though all three were used). Pictures: `~/Coding/aces-sources/pictures/`
`fokker-e3-71a7ac61` (before), `fokker-e3-fa3621f7`, `fokker-e3-round2`, `fokker-e3-dfd59f27`, `fokker-e3-round4` (last;
`fokker-e3-dcbb558f` is a link to it).
