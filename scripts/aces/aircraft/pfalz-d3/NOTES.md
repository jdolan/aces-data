# pfalz-d3: where its polishing stands, 25 December 2026
**State.** Pictures and model: db8efa33, merged into main. f3f70036 on the branch adds two scripts only (rebuild.sh,
wires.py), no asset: merge it. It looks like a plain grey-hulled D.III in muted printed lozenge with a white rudder,
laminated propeller, blue-black Mercedes; liveries `silver` and `berthold`. Last pictures:
~/Coding/aces-sources/pictures/pfalz-d3-db8efa33/ (11 berthold, 12 silver).
**Rebuild.** From the repository's root: `scripts/aces/aircraft/pfalz-d3/rebuild.sh`. It checks the source model out of
`6b726550^` (the OBJ files, propeller.png, propeller.mat, panel.jpg), removes the made sheets and skins, and runs
finishes.py, skin.py, finishes.py, skin.py; the second passes must say "the parts have their materials" and "the skins
wear their own". Do NOT start from main's files: finishes.py classifies only the source's two groups, so from polished
files a changed rule does nothing, silently. rebuild.sh was saved from the scratch copy with its first lines changed and
was not run again in that form: read it once before trusting it. check_aces was last run at b8e3f000 (228, 0 failures);
not since, by tonight.md's leave.
**Left to do, worst first.**
1. Cockpit: still the source's one atlas (panel.jpg), only recoloured. No dials drawn by script. Cure: find each dial's
   faces in the `panel` group, then draw them as the Gotha's cockpit.py does.
2. Front cabane struts' metal feet end clear of the skin (view 05, about 2375,1060 of 3840x2160). Cure: a ray from the
   foot down to the hull's faces, and move the foot's lowest ring to it. The nearest hull vertex is no measure.
3. Propeller hub: since db8efa33 it lies on the cowl's shell sheet (red in berthold). Never looked at closely in the
   default livery: look at 05 and 08 first.
4. Berthold: red and blue meet in a hard line; no winged sword; the cowl's red a shade brighter than the hull's.
5. The cowl's joints and fasteners are placed by me, not from a drawing (COWL_JOINTS, COWL_LINES in skin.py).
6. Fuselage facets show from the nose; a dotted cable shadow by the tail in view 10; no bottom seam on the hull.
**Tried, and no good.**
- Darkening the lozenge's texture alone: it still rendered pastel. The D.VII's finish values did it (below).
- Lifting the elevator rods and drawing in the lining and bulkhead, for the chip under the belly: not the cause (still
  in finishes.py, harmless). The cause was fuselage stations with too few vertices (Section in skin.py).
- Fasteners on the cowl's repeating tile: a grid. It has a sheet of its own now.
- Two rules taking wires for fuselage faces, for Berthold's red wires: wrong, removed. See wires.py.
- Telling cowl shell from wire by bounding box alone: a diagonal wire fills its box. It needs the face count too.
**Decisions that must survive.**
- Jay, by the Orchestrator: lozenge a fifth less saturated, the ochre most; no pale tape streaks; rudder flat and matt,
  no ribs, no white border; never darken a finish only for the viewer's light.
- .mat values, written by skin.py: wings (8.0, 1.0, 1.25), the D.VII's; hull (1.0, 1.3, 2.25); cowl and iron
  (1.0, 1.3, 1.5); propeller (3.0, 1.0, 1.5); jacket (1.5, 1.0, 1.25); exhaust (2.0, 1.0, 1.0).
- Berthold: the photograph shows dark nose, pale rear, white rudder, no fuselage cross; red and blue are from later
  profiles (film of 1917 shows red dark, blue pale). The sword stays undrawn until a clear photograph is found.
**Outside the repository.** The rebuild reads nothing outside it. Inside it, it imports other aircraft's scripts:
aircraft/handley-page-o400/finishes.py, aircraft/gotha-g5/repaint.py, aircraft/aeg-g4/metals.py, acmaps.py: a change
there changes the Pfalz. Photographs (never into the repository): ~/Coding/aces-sources/photos/pfalz-d3/ with
sources.md; Berthold's is commons-berthold-pfalz-d3-jasta18.png.
