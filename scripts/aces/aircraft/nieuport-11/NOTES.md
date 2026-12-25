# nieuport-11: where its polishing stands, 25 December 2026

**State:** `polish-nieuport-11` at `52a0f64b` (worktree `~/Coding/polish-nieuport-11`), handed over and reported live.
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
1. The Lewis (`nieuport-11.obj`, gunsteel) is a plain dark shape with a blank drum: needs modelled drum ribs and a jacket, or relief in a tile of its own.
2. Wing and tailplane paint is soft, 227 texels/m against the N.28's 300, camouflage edges blurred along the chord: repaint the patches as crisp shapes on the clean skin (`mend_skin.calm` knows their colours), or a 4096 skin.
3. The cowl shows facets (`finishes.lay_cowl`): the source's ring is coarse; smooth normals across its faces, or subdivide.
4. Cockpit: the altimeter stands off the board's right edge (the source places it so), the board's middle fitting is flat black and white; cockpit not re-shot after the deck.
5. Navarre's band steps where the deck meets the sides: `band()` in `liveries/nieuport-11.py` leans with height; make it constant above the shoulder.
6. Wheel covers carry bright chipped flecks (acdetail wear on the cover): lower `wear` for that part.
7. Ribs 31 degrees at the steepest, limit 30: lower the ribbed class's depth a little in `surfaces/nieuport-11.py`.
8. Small rectangle outlines from the source's art on the wings; 3 rods (the fuselage's edge strips, `baguette`) still on the skin, kept on purpose; copper induction pipes never identified among the engine's pieces.
9. `grime=0.4` on the skin in `detail/nieuport-11.py` was never proved to be read; `OIL = 0.3` certainly is.

**Tried, and no good:** cowl base at 92 read white, at 48 too dull (now 64, shine 68); shared `materials/casting` on the
cabane and legs read black; splitting tyre from cover by mean radius saw-toothed (split at a vertex ring, `TYRE = 0.215`);
shading redrawn roundels by the old paint left a halo; a streak guard at 2.6 never fired (1.0 does).

**Decisions that must survive:** from Le Bourget's original (c/n 976, "N556"): cabane bare grey steel, legs aluminium
grey, polished aluminium cowl, golden laminated propeller, no ribs on the rudder, soft raised rib bands on the wings,
black cylinders, plain cream wheel covers. The default alone wears N 131 / 110 / 63 (`DEFAULT` in the liveries
recipe). Dials and glass keep `roughness 0` (set in the surfaces recipe's MATERIALS). Nothing copied from the N.28.
Jay gave no word of his own on this aircraft.

**Outside the repository:** the rebuild reads nothing from elsewhere but the tools
`~/Coding/aces-sources/tools/pictures/heavy.sh` and the venv `~/Coding/quetoo/src/tools/.venv/bin/python3`;
`finishes.py` imports `scripts/aces/aircraft/aeg-g4/metals.py` (in the repository, another aircraft's).
Photographs, looked at only: `~/Coding/aces-sources/photos/nieuport-11/` with `sources.md`.
