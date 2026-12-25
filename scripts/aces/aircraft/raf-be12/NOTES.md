# raf-be12: where its polishing stands, 25 December 2026
**State:** branch polish-raf-be12 at fcbd4365, all of it on aces-data main. Struts in spruce, wires in gunsteel, a
riveted grey cowl, black cylinders, steel Lewis guns, evened khaki and cream fabric; but the wings and tailplane still
wear broad dark bands at the rib spacing (pictures: ~/Coding/aces-sources/pictures/raf-be12-6d348b1e/, view 07).

**Rebuild** (from the worktree's root; `convert.sh` holds the same steps but was NEVER run end to end: prove it first):
1. `scripts/aces/aircraft/raf-be12/convert.sh` up to acleather (it makes the OBJs from the source model), or take the
   unsplit OBJs with `git checkout 08c40344 -- 'target/aces/models/aircraft/raf-be12/*.obj'`.
2. `python3 -I scripts/aces/aircraft/raf-be12/finishes.py` (moves parts to their materials; a second run says "the
   parts have their materials"). It needs the UNSPLIT OBJs: on split ones it finds nothing to move, and the panels keep
   the UVs of the fuselage sheet, which a re-laid cowl face has lost.
3. `python3 -I scripts/aces/aircraft/raf-be12/paint.py` (writes build/aircraft/raf-be12.paint/*.png, git-ignored; it
   reads the shipped OBJs to know which way each texel faces, so it runs after step 2).
4. `heavy.sh python3 -I scripts/aces/acsurfaces.py build scripts/aces/surfaces/raf-be12.py`
5. `python3 -I scripts/aces/acdetail.py classes scripts/aces/detail/raf-be12.py`, then `heavy.sh ... acdetail.py build`
   the same recipe (one skin alone: add its name, e.g. `be12_wings`).
6. `python3 -I scripts/aces/acsurfaces.py mats scripts/aces/surfaces/raf-be12.py`, then `acocclusion.py raf-be12`.
Do NOT let the recipe's DROPS reach finishes.py (it resets them itself), and do not hand-edit cowl/panels/exhaust/
cover/propeller .mat or textures: finishes.py writes them, the recipe's empty rule leaves them alone.

**Left to do, worst first:**
1. Dark bands across wings and tailplane. Not the ridges' height, not the paint's stripes as `even` flattens them (see
   below). Look next at: acdetail's weathering on the `ribbed` class, whether be12_wings_norm.jpg changed at all between
   0cd3ccc6 and 6d348b1e, and the upscaled sheet's stripes that are deeper than `even`'s edge of 55 levels.
2. Decking behind the cockpit smeared, LIFT HERE soft: stretched UVs on be12_fuse; re-lay them (cf. gotha-g5/deck.py).
3. Fin: dark plank lines and a stain at the rudder post (paint.py FIN rect recolours but does not even it).
4. Upper wing's leading edge a grey blur; striped faces about the nose's front grille; white scratch specks on the
   cowl's top (panels(): clip `fine` lower than 1.3).
5. Windscreen an opaque pale blue (glass_cce6f2); rudder and tailplane tips faceted (model's shape).
6. Cockpit untouched but for browner wood: coarse planks on the instrument board. Density about 197 texels/m: no 4096.
7. No second livery. The model has a two-bladed propeller; the B.E.12a photograph shows four blades.

**Tried, and no good:** shared `engine` on the cylinder block (rust camouflage) and `casting` (concrete): `enamel` is
right. Cowl grey (72,76,78) reads white, (46,49,50) too dark: (60,64,66) stays. New levels in the guns' clean skin
(acdetail's charcoal replaces it: use BLUED and `blacken`). Classing fabric by lightness (a stain on cream becomes a
hard-edged shape: class by facing). `scale=0.5` on the ridges and KEPT 0.25 -> 0.12 against the bands: no visible change.

**Decisions that must survive:** PC10 khaki above (the wings' own (70,60,44), the fin brought to it), cream below;
cowl in blue-grey paint as the B.E.2e replicas (not bare aluminium as the R.E.8); black cylinders, dull burnt exhaust,
khaki wheel covers, varnished spruce struts. Jay saved no .mat value here: the skins' specularity (1.5, 1.25) is
acdetail's own. aircraft.json was never touched.

**Outside the repository:** ~/Coding/aces-sources/raf-be12/ (the source model, and `up/be12_fuse.png`, `up/be12_wings.png`,
`up/cockpit_1.png`, `up/cockpit_2.png`, `up/Lewis3.png`: the upscaled sheets that finishes.py, paint.py and the recipe
read); ~/Coding/aces-sources/photos/raf-be12/ (22 photographs and sources.md: look only); the audit,
~/Coding/aces-data-polish/scripts/aces/acaudit.py; scripts/aces/aircraft/aeg-g4/metals.py, imported by both scripts.
