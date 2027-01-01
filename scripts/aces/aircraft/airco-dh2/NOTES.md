# airco-dh2: where its polishing stands, 25 December 2026

**State:** branch `polish-airco-dh2` (worktree `~/Coding/polish-airco-dh2`); the last pass of 25 Dec is on top of 6762baaa.
A 4096 skin in PC10 over clear-doped linen, varnished struts and boom uprights, round grey booms, plain linen wheel covers,
a dark-stained skid, the dials on a notched bulkhead, and a `hawker` livery (serial 5964 on the rudder). Not yet the N.28.

**Rebuild:** `bash scripts/aces/aircraft/airco-dh2/rebuild.sh` (finishes.py, skin.py, cockpit.py, acsurfaces build,
acdetail classes and build, finishes.py, board.py). It ran to the end once on 6762baaa and changed nothing but that
commit's own panel.jpg, seat_spec.png and acsurfaces.json; it was never run twice in a row. Never edit it while it runs.
Do NOT `git checkout main -- *.obj` to get un-split OBJs: main's are split already. The conversion's OBJs are in
commit 08c40344. finishes.py and board.py are safe to run again on split OBJs ("the parts have their materials",
"has its board"); board.py must come after finishes.py. The livery is built by acdetail.py from liveries/airco-dh2.py.

**The drum racks** beside the cockpit are on gun steel, as their drums: their only walls are the flanged ends, which read white
in the grey paint (Jay).

**Left to do, worst first:**
0. The altimeter sits low and central (board.py's DIALS), partly behind the Lewis's mount in the pilot's view; the wall is
   too narrow (0.3 across) for three dials level beside the notch. A wider wall, or a smaller dial, would cure it.
1. Drum racks beside the cockpit are lumpy (`lay_rack` in finishes.py; the source mesh is coarse).
2. The nacelle's PC10 side panel is a little yellower than the wings (skin.py `recolour()`: the source's green class).
3. Rotary engine and four-bladed airscrew have no colour photograph behind them (no replica has either).
4. Not run on the last commits: audit, check_aces, a blind second look, the ten-view views.sh set.
**Tried, and no good:**
- Three dials level either side of the gun: the wall at 0.22 up is 0.3 across, the notch 0.085, a dial 0.125 wide.
- Redrawing roundels from hand-typed boxes with the old roundel's shade: off-centre, ghost rings. Measure the blue.
- Testing "is this texel dope" to find wing-edge faces (`edges()`'s first form): found none. Test the face's facing.
- The fleet's oil 0.9 / weep 1.0 / 7 patches: dark streaks and blotches on a pale skin. Now 0.3 / 0.4 / 2, grime 0.5.
- `caudron-g3/bulkhead.py` for the wall: it hulls, so it cannot notch for the Lewis.

**Decisions that must survive:**
- `texture.mat` (and `texture-hawker.mat`): roughness 1, specularity 2.75 since relief.py (1 January 2027, below); before, Jay's saved 1.3 and 3.25.
  Dials and glass: roughness 0.
- Default paint is plain: PC10 (90,83,50) above, linen (190,177,145) below, grey nose, no serial. The replicas' red wheel
  covers and red-and-white outer struts are a flight's marking and are deliberately left out.
- Rudder relief is a third of the wings' (the photographs show no ribs on it). Wing ribs: 0.2575 m apart from 0.155 m.
- `hawker` is the default plus a black serial only; Aircraft put it in ai.lst.

**Outside the repository:**
- `~/Coding/aces-sources/dh2/dl/x/Airco-DH2/Models/` (the FlightGear source: dh2.ac, texture.png, Interior/, Engine/)
- `~/Coding/aces-sources/dh2/up/{skin,interior,seat,panel}.png` (written by skin.py and cockpit.py, read by acsurfaces)
- `~/Coding/aces-sources/photos/airco-dh2/` (13 photographs and sources.md; looked at only)
- Pictures: `~/Coding/aces-sources/pictures/airco-dh2-08c40344/` (before), `airco-dh2-9e084406/`, `airco-dh2-7e3fb5f7/`.

**Done in the last pass:** `smooth()` in finishes.py rounds the tyres' and the tail booms' normals (it writes the same on a second run);
covers are plain linen; `skid()` makes a stained copy of the shared spruce; dials re-set in board.py. The whole rebuild.sh was NOT
run after these: only finishes.py and board.py (twice, the same), so the new MATERIALS rule `skid` in surfaces/airco-dh2.py is unproved.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py airco-dh2`, as rebuild.sh ends now: 111,731 triangles to 110,292 in all its
parts, the airframe's 26,314 to 24,893. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 642 pictures before and after: none of 444 million pixels differs; from 49 places of the seat and
the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to change
anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 92 triangles: 111,731 to 110,384, where the thinning before left 110,292. Thinned from the OBJs of
462087e0. Looked at old against new from 1,293 places round all that went, 0.5 to 4 m off: no pixels of 1,337 million
differ in all the 1,935 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January 2027: the skin's relief and shine, from its members (`relief.py`, last in rebuild.sh).** acsurfaces.py gave the
wings a broad even wave a rib and the nacelle a weave all over. relief.py draws `texture_norm.jpg` and `texture_spec.png`
anew from where each texel lies on the aircraft, on acskinbake.py with the Albatros's tools:
- wings: ribs 0.2585 m apart from 0.156 m, where skin.py's tapes are painted (the paint lies 14 mm off the centre line,
  to the left above and to the right below; the ribs go with it). Sag 3.6 mm a bay (2.8 mm was tried first, and read fainter than the D.Va from the three-quarter view), which from above and from the
  three-quarter view stands as clear as the Albatros D.Va's; taut at the edges and at the ailerons' open hinges; tapes
  with stitches; two spars underneath. Tailplane and elevator: ribs at the six painted tapes a side, 3.2 mm. Rudder: its
  painted cross tapes, 0.8 mm. The fin: flat, in a hem.
- nacelle, by the photographs: the nose bowl, the decking and the floor are sheet metal in grey paint, smooth, in
  enamel's shine; the side is one linen panel, taut, laced at its edges, no frame showing. The panel is read once from
  the default's paint into `src/aces/aircraft/airco-dh2/nacelle_cloth.png`; delete that file if skin.py moves the panel.
- the colour of both skins is shaded once, lightly, and the painted weave goes (relief.json is the stamp; a second
  run changes nothing). Hue moved 0.53 degrees in the mean; the sheet is 3.5 of 255 darker.
- `texture.mat` and `texture-hawker.mat`: roughness 1, specularity 2.75, in place of Jay's saved 1.3 and 3.25
  (detail/airco-dh2.py still writes those; relief.py, after it, writes these: the maps are made for roughness 1).
The whole rebuild.sh was not run with it: only relief.py, twice, the same. Seen in viewModel, not in the game.
