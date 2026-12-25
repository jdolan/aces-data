# sopwith-strutter: where its polishing stands, 25 December 2026

**State:** branch `polish-sopwith-strutter`, commit `b1c0cb67` (worktree `~/Coding/polish-sopwith-strutter`), handed to
Aircraft. Engine, guns, struts, wires, wheels and cockpit wood have materials of their own, the cowling is dull bare
aluminium, the frame lines are soft: clearly better than the old main, not yet the N.28. Pictures:
`~/Coding/aces-sources/pictures/sopwith-strutter-b1c0cb67/`; before: `sopwith-strutter-08c40344/`.

**Rebuild** (about 8 minutes; one command does it all, in order: mgg8.py, seams.py, acsurfaces, acdetail, acweapon,
metals.py, acocclusion):
`ACES_SOURCES=$HOME/Coding/aces-sources ACES_PYTHON=$HOME/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh bash scripts/aces/aircraft/sopwith-strutter/convert.sh`
- Don't run `metals.py` alone after changing how it lays faces: the faces have moved already, so it only rewrites the
  textures. A change of laying needs the whole convert.sh.
- `seams.py` must run once, after mgg8.py and before `acsurfaces.py build`; it keeps a digest in
  `build/aircraft/sopwith-strutter.work/seams.json` and does nothing to skins it softened already.
- The values in `metals.py` FINISH and in `surfaces/sopwith-strutter.py` MATERIALS must stay the same, pair by pair.
- The proving second convert.sh was not run on b1c0cb67; check_aces was not run on it either (both passed on 621005a8,
  check_g_aces on 41bc448b).

**Left to do,** worst first:
1. Cockpit: the woodwork ahead of the pilot is a loud orange and no instrument shows from the eye. The pine laid by
   `boards()` in metals.py: darken it or use a paler wood; the board was never examined. No photograph of it exists.
2. Lower and upper wings' roundels wash to lilac in the sun (views 01, 10). Look at the markings' fade in
   `detail/sopwith-strutter.py` (`wings`, dirt=0.3, wear=0.45) and the clean skin's blue.
3. Geometry: the Clerget's pushrods are square sticks; one tail control wire ends short of the fuselage skin (view 05,
   near 1568,1174 of 3840x2160). Try `aircraft/fokker-e3/wires.py`.
4. Flying wires read as thick black cord in shade (shared casting); the propeller lacks its tips' brass sheathing.
5. The wings' khaki (80,68,40) is browner than the fuselage's (72,72,56); the upper wing's paint is soft toward the
   leading edge (the source's 110 texels/m); wheel covers are plain khaki (the photographed machines have white, or red and white); no second livery.
6. Audit leftovers: 3 engine parts on the fuselage skin (the cowl cheeks' rims), 0.01 m2 of the tail reads white.

**Tried, and no good:** shared `gunsteel` on the Vickers (flat light grey) and on wires (thick black cord); shared
`casting` on the crankcase and undercarriage legs (white in the sun); spruce on the centre-section struts (they are
metal tube); `fabric` detail at 6.0 (a smeared weave: 3.0 now); rib `ridge` at full scale (dark bands: 0.5 wings, 0.33
tail); cowl aluminium at colour 86, hardness 1.5 (white); judging the wing tops' colour from a render (they are dark
khaki in the skin; the sun lightens them).

**Decisions that must survive:** photographs settle these. Cowling and nose panels bare dull aluminium (both originals,
`lebourget-4.jpg`, `brussels-nose.jpg`; only the RAF Museum reproduction paints them: Jay has not said he prefers
paint). Centre-section struts dark painted metal tube; interplane struts varnished wood; propeller red-brown mahogany.
Default serial A.8226 stays. `.mat` values come from the recipes, none saved by Jay in the viewer.

**Outside the repository:** the source model `~/Coding/aces-sources/sopwith-strutter/sopwith_1_12_strutter.glb`
(spec.SOURCE, under ACES_SOURCES); photographs and `sources.md` in `~/Coding/aces-sources/photos/sopwith-strutter/`
(36, read by no script). `metals.py` imports `scripts/aces/aircraft/aeg-g4/metals.py`: a change there changes this.
