# sopwith-pup: where its polishing stands, 25 December 2026
**State:** polish-sopwith-pup at 8a14b2f4, all of it in aces-data main. It wears the Shuttleworth Collection's 9917:
chocolate PC10 above, clear linen sides, bare aluminium cowl and nose panels, spruce struts, black undercarriage, plywood
behind the cockpit. Clearly better than it was; not yet the N.28's standard (see Left to do).

**Rebuild** (from a clean checkout, about four minutes):
`ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh bash scripts/aces/aircraft/sopwith-pup/convert.sh`
Its order: mgg8 -> pc10.py (mine: repaints the clean skins) -> acwheels, acround, acbreak -> acsurfaces build -> acdetail
-> acsurfaces mats -> finishes.py (mine: moves faces to their own and shared materials) -> acocclusion.
Always the whole conversion: finishes.py finds nothing on OBJs it has already moved, and pc10.py must come before
acsurfaces. A second conversion to prove the first was never run by me. Textures re-encode by a few bytes each time.

**Left to do, worst first:**
1. Broad chordwise darker streaks on the upper wing and tailplane at a glancing angle (wip/e-01.jpg). Not grime, oil,
   wear or the painted mottle (all cut, no change). Suspect the ribbed class's relief or specular map in acsurfaces;
   try RIB_LIMIT lower still, or look at wings_norm.jpg and wings_spec.png directly.
2. Cockpit and instrument board never examined. The windscreen's glass drew as a white slab in the pilot's view.
3. Propeller is red mahogany with plies showing; 9917's is nearly black (finishes.py `mahogany()`, the multiplier).
4. Plywood decking only behind the cockpit; its flanks beside the cockpit stay brown (`lay_fuselage`: those faces
   fail the `rgb.max() < 135` test or the height floor DECK). A few pale ragged faces at the cockpit's front right.
5. The Vickers' breech is a plain dark block (only the jacket has its own material, `jacket`, unseen close up by me).
6. Audit's wood lines: 1 rod with grain across, 2 with none (in fittings); median sharpness 194 texels/m.
7. No second livery. No blind look was taken at rounds two and three.

**Tried, and no good:** aeg `lay_tile`/wrap on struts with the shared spruce (squeezes the grain twentyfold: use
`lay_wood`); shared casting on the crankcase (reads as fur: gunsteel); aeg.propeller's relief and shine on this
propeller of 113 charts (white flecks: flat normal, low shine); a brown as light as the source's olive (reads tan).

**Decisions that must survive:** PC10 is chocolate brown, by shuttleworth-9917-a/-b/-c.jpg (Aircraft told Jay he may
have the olive back: then drop pc10.py's repaint, keep its fading of the tapes). RIB_LIMIT 10: the photographs show fine
lines, no standing ribs. Undercarriage legs black; wheel covers dark dope; cowl bare brushed aluminium, never mirror.
Wheel radius 0.35525 in aircraft.json is what acwheels.py measures now, and is right (Aircraft).

**Outside the repository:** the source model `~/Coding/aces-sources/sopwith-pup/sopwith_pup.glb`; photographs (looked
at only) `~/Coding/aces-sources/photos/sopwith-pup/` with sources.md; pictures `~/Coding/aces-sources/pictures/sopwith-pup-53f4dd36/`
(before), `-f0bba47a/` (round two) and `plans/aircraft-polish/pictures/sopwith-pup/wip/`.
