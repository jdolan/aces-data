# airco-dh2: where its polishing stands, 25 December 2026

**State:** branch `polish-airco-dh2` at 6762baaa (worktree `~/Coding/polish-airco-dh2`), all of it on aces-data main.
A 4096 skin in PC10 over clear-doped linen, varnished struts and boom uprights, grey booms, the dials on a notched
bulkhead, and a `hawker` livery (serial 5964 on the rudder). Clearly better than the conversion; not yet the N.28.

**Rebuild:** `bash scripts/aces/aircraft/airco-dh2/rebuild.sh` (finishes.py, skin.py, cockpit.py, acsurfaces build,
acdetail classes and build, finishes.py, board.py). It ran to the end once on 6762baaa and changed nothing but that
commit's own panel.jpg, seat_spec.png and acsurfaces.json; it was never run twice in a row. Never edit it while it runs.
Do NOT `git checkout main -- *.obj` to get un-split OBJs: main's are split already. The conversion's OBJs are in
commit 08c40344. finishes.py and board.py are safe to run again on split OBJs ("the parts have their materials",
"has its board"); board.py must come after finishes.py. The livery is built by acdetail.py from liveries/airco-dh2.py.

**Left to do, worst first:**
1. Wheel covers are flat khaki cloth and the tyres' section shows corners (wheels.obj; acround.py finds them round
   already, so it is the tyre's profile: needs more rings across the tread, or a normal map).
2. Tail booms are flat-sided grey bars (structure → `paint`): want smooth normals about their length.
3. Dials are small (about 50 px in the pilot's view) and not set evenly about the gun; no watch or inclinometer
   (board.py's dial table).
4. Drum racks beside the cockpit are lumpy (`lay_rack` in finishes.py; the source mesh is coarse).
5. The nacelle's PC10 side panel is a little yellower than the wings (skin.py `recolour()`: the source's green class).
6. Tail skid is orange varnish: it wears the shared spruce, as the struts do; a darker wood needs a material of its own.
7. Rotary engine and four-bladed airscrew have no colour photograph behind them (no replica has either).
8. Not run on the last commits: audit, check_aces, a blind second look, the ten-view views.sh set.

**Tried, and no good:**
- Redrawing roundels from hand-typed boxes with the old roundel's shade: off-centre, ghost rings. Measure the blue.
- Testing "is this texel dope" to find wing-edge faces (`edges()`'s first form): found none. Test the face's facing.
- The fleet's oil 0.9 / weep 1.0 / 7 patches: dark streaks and blotches on a pale skin. Now 0.3 / 0.4 / 2, grime 0.5.
- `caudron-g3/bulkhead.py` for the wall: it hulls, so it cannot notch for the Lewis.

**Decisions that must survive:**
- `texture.mat` (and `texture-hawker.mat`): roughness 1.3, hardness 1, specularity 3.25 (Jay's saved values).
  Dials and glass: roughness 0.
- Default paint is plain: PC10 (90,83,50) above, linen (190,177,145) below, grey nose, no serial. The replicas' red wheel
  covers and red-and-white outer struts are a flight's marking and are deliberately left out.
- Rudder relief is a third of the wings' (the photographs show no ribs on it). Wing ribs: 0.2575 m apart from 0.155 m.
- `hawker` is the default plus a black serial only; Aircraft put it in ai.lst.

**Outside the repository:**
- `~/Coding/aces-sources/dh2/dl/x/Airco-DH2/Models/` (the FlightGear source: dh2.ac, texture.png, Interior/, Engine/)
- `~/Coding/aces-sources/dh2/up/{skin,interior,seat,panel}.png` (written by skin.py and cockpit.py, read by acsurfaces)
- `~/Coding/aces-sources/tools/pictures/heavy.sh`
- `~/Coding/aces-sources/photos/airco-dh2/` (13 photographs and sources.md; looked at only)
- Pictures: `~/Coding/aces-sources/pictures/airco-dh2-08c40344/` (before), `airco-dh2-9e084406/`, `airco-dh2-7e3fb5f7/`.
