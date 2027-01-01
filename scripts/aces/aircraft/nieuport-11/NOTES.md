# nieuport-11: where its polishing stands, 25 December 2026

**State:** `polish-nieuport-11` at `52a0f64b` and the last pass (worktree `~/Coding/polish-nieuport-11`), handed over and reported live.
Calm three-colour camouflage with soft ribs, engine, gun, propeller, cowl, tubes and tyres on materials of their own,
a top deck with its own paint, three liveries without the default's ghost number. Pictures:
`~/Coding/aces-sources/pictures/nieuport-11-52a0f64b/`, before: `nieuport-11-08c40344/`.

**Rebuild:** `scripts/aces/aircraft/nieuport-11/rebuild.sh`, which runs, from `scripts/aces`, with the venv's `python3 -I -B`:
`finishes.py`; `deck_uvs.py`; `heavy.sh acsurfaces.py build surfaces/nieuport-11.py`; `mend_skin.py`;
`acdetail.py classes detail/nieuport-11.py`; `heavy.sh acdetail.py build detail/nieuport-11.py`; `acbleed.py nieuport-11 texture`.
- It starts from the **shipped OBJs**. Do NOT run `convert.sh` again and expect the same: `belly_uvs.py`, `finishes.py`
  and `deck_uvs.py` each moved faces once, on the OBJs as they then were. `finishes.py` was proved on main's OBJs only;
  `deck_uvs.py` needs its `deck.json` (where the deck's faces lay), written the first time and committed: do not delete it.
- `mend_skin.py` must run after every `acsurfaces.py build`, which remakes `src/.../texture.jpg` from the source.
- The whole of `rebuild.sh` has not been run since `deck_uvs.py` went in; each step was run by hand in that order.
- `panel.jpg` in `target/` and `interior.jpg` in `src/` are dulled in place by `mend_skin.timber`, once.

**Left to do, worst first:**
1. The Lewis (`nieuport-11.obj`, gunsteel) is a plain dark shape with a blank drum: needs modelled drum ribs and a jacket, or a material of its own with a ribbed normal tile (not attempted: the gun shares the gunsteel tile).
2. Cowl: `smooth_cowl.py` smooths its normals (faces within 50 degrees share them); not confirmed in a close picture, only that nothing got worse. If facets remain, the source's ring is coarse: subdivide it in `finishes.lay_cowl`.
3. Cockpit: the altimeter stands off the board's right edge (the source places it so), the board's middle fitting is flat black and white; cockpit not re-shot since the deck.
4. Navarre's band (`band()` in `liveries/nieuport-11.py`) is continuous over the deck in the pictures but leans with height; judged fine, a constant lean above the shoulder would make it exact.
5. Small rectangle outlines from the source's art on the wings; 3 rods (the fuselage's edge strips, `baguette`) still on the skin, kept on purpose; copper induction pipes never identified among the engine's pieces.
6. `grime=0.4` on the skin in `detail/nieuport-11.py` was never proved to be read; `OIL = 0.3` and `wear=0.6` certainly are.

**Last pass, 25 Dec (fixed):** camouflage edges crisp (`mend_skin.calm` now classes brown against green by a steep sigmoid);
RIB_LIMIT 16 (ribs 17 degrees, soft bands in the viewer); wheel-cover flecks fewer (`wear=0.6`); the propeller left as it is
on main. (Since: `finishes.py` paints it at every run, in the woods that make the one on main, WOODS.)
**A rebuild now:** `acsurfaces.py build` fails its UV check (IoU 0.946 < 0.95) once `deck_uvs.py` has run. Put the OBJs
from before the deck (`git show 8198b6f9:target/aces/models/aircraft/nieuport-11/nieuport-11.obj`, and `tail.obj`) in place for that one
step, restore the current ones, then `mend_skin.py`, `acdetail.py classes`, `acdetail.py build ... texture`, `acbleed.py`.

**Tried, and no good:** cowl base at 92 read white, at 48 too dull (now 64, shine 68); shared `aircraft/common/casting` on the
cabane and legs read black; splitting tyre from cover by mean radius saw-toothed (split at a vertex ring, `TYRE = 0.215`);
shading redrawn roundels by the old paint left a halo; a streak guard at 2.6 never fired (1.0 does).

**Decisions that must survive:** from Le Bourget's original (c/n 976, "N556"): cabane bare grey steel, legs aluminium
grey, polished aluminium cowl, golden laminated propeller, no ribs on the rudder, soft raised rib bands on the wings,
black cylinders, plain cream wheel covers. The default alone wears N 131 / 110 / 63 (`DEFAULT` in the liveries
recipe). Dials and glass keep `roughness 0` (set in the surfaces recipe's MATERIALS). Nothing copied from the N.28.
Jay gave no word of his own on this aircraft.

**Outside the repository:** the rebuild reads nothing from elsewhere but
the venv `~/Coding/quetoo/src/tools/.venv/bin/python3`;
`finishes.py` imports `scripts/aces/acpainters.py` (in the repository, shared).
Photographs, looked at only: `~/Coding/aces-sources/photos/nieuport-11/` with `sources.md`.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py nieuport-11`, as rebuild.sh ends now: 91,379 triangles to 91,010 in all its
parts, the airframe's 9,875 to 9,544. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 537 pictures before and after: none of 371 million pixels differs; from 49 places of the seat and
the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to change
anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 9 triangles: 91,379 to 91,019, where the thinning before left 91,010. Thinned from the OBJs of 462087e0.
Looked at old against new from 711 places round all that went, 0.5 to 4 m off: no pixels of 863 million differ in all
the 1,248 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.

**31 December: relief and shine from the structure.** `relief.py` (rebuild.sh runs it after `acbleed.py`) draws the skin's
normal map, one specular map a livery, the airscrew's maps and the cowl's specular map from where each texel lies on the
aircraft, with `scripts/aces/acstructure.py`; it writes over what acsurfaces.py and acdetail.py made of them, and the
skin's .mat files (roughness 1, specularity 4). It shades each livery's picture lightly and marks it (a JPEG comment): a
marked picture is left alone, with its specular map, so a run changes nothing. To draw anew, give it the unshaded
pictures: `relief.py --base DIR` (the four as at 113870da, or as acdetail.py build leaves them). Heights are in metres
times RAISE (4.5): true to scale read flat in the game. Judged in the viewer in the default, navarre, rose and redair
liveries, against the Nieuport 28. The undersides show their ribs in the colour alone, as no relief shows in shadow.
Still poor: the cowl's picture repeats round the nose, so nothing on it is placed; the rudder has a hollow and no more.
