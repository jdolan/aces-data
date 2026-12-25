# caudron-g3 and caudron-g4: where its polishing stands, 25 December 2026

**State:** polish-caudron at d4c9c591 (bbd6f0c6 plus checkuv.py; bbd6f0c6 was handed over). Both are cream linen biplanes
with spruce struts, steel wires, spoked wheels, sharp cockades, 4096 skins; the G.3 has a pale aluminium cowl, the G.4 cream ones.

**Rebuild,** from the worktree's root (the OBJs on main already hold the polish; a from-scratch build starts from the
converted ones):
    git checkout 8da7e535^ -- target/aces/models/aircraft/caudron-g3/*.obj target/aces/models/aircraft/caudron-g4/*.obj
    scripts/aces/aircraft/caudron-g3/rebuild.sh caudron-g3
    scripts/aces/aircraft/caudron-g3/rebuild.sh caudron-g4
    python -I -B scripts/aces/aircraft/caudron-g3/checkuv.py caudron-g3   (and caudron-g4: "wrong 0, past the end 0")
rebuild.sh runs struts, finishes, bulkhead, acsurfaces build, acdetail classes, cream, markings, acdetail build.
Do NOT run bulkhead.py or the wheel part of finishes.py on OBJs that already have them expecting a change: each acts
only on faces still on the skin, so a changed constant (SPOKES, NOSE, the board) needs the checkout above first.
cream.py and markings.py must run once, between the two builds; twice tints twice. The skins' size follows
src/aces/aircraft/<name>/texture.jpg (4096): shrink that and everything comes out 2048.

**Left to do,** worst first:
1. Spokes read as a dark tangle from far off and some catch the sun white (wheels-*.obj): fewer, thicker spokes
   (SPOKES, SPOKE in finishes.py) or a duller finish than gunsteel; add a steel rim band at the tyre's inner radius.
2. The rudders' red stripe has a stucco relief side-lit (G.3 view 10): lower 'detail' for the ribbed class in
   surfaces/caudron-g*.py CLASSES.
3. A few triangles at the top of the G.3's nose by the windscreen facet: run finishes.py's smooth() over the NOSE faces.
4. The blind second look, a second rebuild to prove the first, and a look in the game were never done.
5. G.4: only one machine photographed (C1720); the pilot's legs lie in the gunner's cockpit (the pose; hidden in game).

**Tried, and no good:** repaint.py for the nacelle's brown bands (they are acdetail's rotary oil: oil=0.5 cured it);
relief on the cowl sheet (flecks: it must be flat); materials/steel on small parts (speckles like granite: gunsteel);
moving only the stretched nose faces to plain linen (patchwork: move the ring, NOSE); filling the painted-out script
from the nearest texel any way (smears across the stripes: fill along the stripe); acgunmetal.py on the G.4's Lewis
(it wore another aircraft's material: BORROWED in finishes.py); seeding only the shipped texture.jpg for 4096.

**Decisions that must survive:** Jay: honey laminated propellers straight through a small dark steel plate, no eye-shaped
block (his photograph of C1720). Photographs: bare spoked wheels (all four machines); no "Avions Caudron" script;
G.3 cowl metal (Hendon 3066), G.4 cowls cream (C1720), kept by the Orchestrator; linen cream by cream.py's
(1.04, 1.0, 0.84); fins and rudders ribs at 0.33 (Hendon); RIB_LIMIT 30; PATCHES 0; GRIME 0.5, oil 0.5; G.3 eye 0.86 0 0.86.

**Outside the repository:** ~/Coding/aces-sources/caudron-g3/dl/x/Caudron-G3/Models and
~/Coding/aces-sources/caudron-g4/dl/x/Caudron-G4/Models (the source models, SOURCE in the recipes);
~/Coding/aces-sources/caudron-g3-up/texture.png and caudron-g4-up/texture.png (the 4096 skins, made by
scripts/aces/aircraft/upscale4096.py SOURCE/texture.png OUT remacri-4x); ~/Coding/aces-sources/tools/pictures/heavy.sh
(optional queue); photographs in ~/Coding/aces-sources/photos/caudron-g3 and caudron-g4 (read only by people).

# Handover: caudron
