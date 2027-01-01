# sopwith-camel: where its polishing stands, 25 December 2026

**State.** Branch `polish-sopwith-camel`, worktree `~/Coding/polish-sopwith-camel`. On main: `2cbb5a46` (spruce struts,
frame and cockpit wood; mahogany airscrew; green covers, rubber tyres; Vickers on gunsteel; ribs at 30 degrees; no ghost
letters under liveries). Then, from `camel-halfway`, the linen repainted to PC10 at
(79.5, 80, 64.5), halfway between the source's grey-green and the photographs' olive brown, and no repair patches.
**Jay chose it over both, 25 Dec: keep it.** The full brown, `b13dfe2d`, is dropped.
The last pass (25 Dec): cream undersides with rib tapes and the roundels under the lower wing alone, on a sheet of their
own (`underside`); the wings' edge faces on the covers' olive linen, which took the dark cross off the centre section; the
forward fuselage in varnished ply with brass pins; no mud from the wheels (`WHEELS = []`). Then the
belly, a stark white that the weathering made blotchy, in the undersides' cream (belly.py), its oil and
grime softened by a detail region over its island (`placed=0.3, grime=0.25`).
**26 Dec: the forward fuselage is the linen's PC10 again, on every livery (Jay).** Hendon's F6314, which the default
wears, has its plywood painted over. ply.py, which painted the varnish, is belly.py and paints the belly alone.
Pictures: `~/Coding/aces-sources/pictures/sopwith-camel-{08c40344 (before),ea574907,2cbb5a46,b13dfe2d,<last pass>}/`.

**Rebuild.** One command: `scripts/aces/aircraft/sopwith-camel/rebuild.sh` (about 6 to 15 minutes; uses heavy.sh). In order
it runs nose.py, finishes.py, `acsurfaces.py build surfaces/sopwith-camel.py`, pc10.py, belly.py,
`acdetail.py build detail/sopwith-camel.py`, windscreen.py, engine.py, metals.py, finishes.py, and puts
every `.mat` back as it was (a build rewrites all of them to recipe defaults). Never run the two builds bare, or restore
the `.mat` from git after. Not `aclivery.py`: the Camel is layered, acdetail paints its liveries. Rebuilt skins differ
from the committed ones by under a quarter of a level (JPEG), not exactly equal.
acsurfaces remakes both clean sheets from the upscale on every build, so pc10.py and belly.py always paint fresh
ones. To change the linen's colour, set BROWN in pc10.py and the same colour as PC10 in finishes.py,
liveries/sopwith-camel.py and the axle's SPLIT colour in surfaces/sopwith-camel.py, then rebuild.sh.
**The fuselage's OBJ has 63 blocks of faces; the engine loads no model of over 64** (MAX_MESH_FACES, "faces exceeds the
maximum"). Each script's move appends a block; finishes.py's `gather()` puts each material back in one, and must run
after every other script that moves faces.
The plan sheet's recipe says `rewooded`: finishes.py takes the undersides and edges off it, so the OBJs use it for less
than the source does, and acsurfaces's check would otherwise stop.

**Left to do, worst first.**
5. See-through disc and box standing off the side panel (05 at 1250,820); maroon sliver at the elevator hinge (06).
6. Top decking and cowl smeared: 11% of the area stretched, 243 texels/m on 2048 sheets.
7. Default wears one museum machine's F6314 and B; a plain default and that as a livery would be better (touches ai.lst).
8. Propeller hub 2 mm off its axis (acaxes.py); instruments and board untouched; 11 rods (thread, wood1_8c8c8c) grain across.
9. The wings' leading edges show a thin strip a shade lighter than the weathered tops: the edge faces wear the covers'
   plain olive (`disc`), which acdetail does not weather.
10. The forward fuselage and the hump's top behind the cowl are varnished ply on D1851 and B6291; here they are
    PC10, as F6314 has them. A livery of a varnished machine would paint the ply for itself: the painter is ply.py
    as it was before 26 December, in git.
11. A thin pale rim along the belly's edges, where its island meets the sides'.

**Tried, and no good.** Giving the edge faces the tops' UVs, on wings and elevators: acsurfaces stops, "the source
model's UVs are not the OBJ's" (IoU 0.63); moving them to another material instead, with `rewooded`, works. PATCHES = 0
and reclassing `/axle-assmbly/` as ribbed do not remove the cross (the reclass is still in the recipe, harmless). Mahogany
gain (2.5, 2.1, 1.9) at full ply contrast: orange stripes on the boss. Keeping `wood1` in the detail recipe after
finishes.py empties it: KeyError. Undersides at the B.E.12's cream (190, 177, 145): khaki in the wing's shade.

**Decisions that must survive.** Jay approved the aluminium nose, the softened streaks and the windscreen: keep the saved
`.mat` values (aluminium roughness 0.54, steelwork 0.38/4.37/2.07, clerget 1.49/2.43/2.75, camel_nose in the detail
recipe). Barker's black roundel on red is right, and so is his black forward fuselage. Liveries barker,
brown, aero148 stay whole; UNDER in the liveries recipe keeps the default's markings from ghosting (`markings_out()`:
the wear is laid from a fuselage with no letters, serial panels or stencils). Struts are honey-orange
spruce and the airscrew red-brown: photographs agree. Roundels under the lower wing only, none under the upper (Hendon's
F6314, NASM's B6291).

**Outside the repository.** `~/Coding/aces-sources/` holds the source model the surfaces recipe reads (its FILES; textures
`Liveries/camel_plan.png`, `Liveries/camel_side.png`, `Textures/*.rgb`). Photographs: `~/Coding/aces-sources/photos/sopwith-camel/` with sources.md (19 pictures, six machines).
finishes.py and belly.py import `scripts/aces/acpainters.py` (in the repository); finishes.py wears
`aircraft/common/spruce`, `aircraft/common/rubber`, `aircraft/common/gunsteel`. Python: `~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B`.

**Liveries from profile plates (Jay, 26 December 2026).** `mcewen` is Camel D8239 of No. 28 Squadron, Captain C. M.
McEwen's, Italy, late 1918, painted after P-A. Tilley's profile, looked at and not copied; one profile is its only
source, so it is the scheme as drawn. The nose is in red and white squares of 0.135 m, twelve from the cowl's front on
the sides and sixteen along the decking; the fin in squares of 0.115 m; the fuselage a dark brown (58, 50, 39) with the
wings left in their drab; a white D of 0.58 m ahead of the roundel; D8239 in white, 0.12 m tall, ahead of the tailplane;
the rudder's stripes with no serial. How it is painted, in liveries/sopwith-camel.py:
- The squares are laid by `girth()`: along the fuselage by x, round it by the distance over the surface from the thrust
  line, so that they wrap the cowl and the decking and both sides are a mirror. Behind the firewall (x 1.70) the
  distance is each texel column's own, summed down it (`down_columns()`); a table by station stepped the rows' edges.
  The metal nose keeps the table: its texels are shared by both sides.
- The cowl's island holds the fuel tank's and the cartridge chute's places in most of its texels (the larger face keeps
  a texel), so the cowl's places are its own projection's, fitted to the texels it keeps.
- On the decking behind the cockpit the rows are counted from the spine in whole squares, so the crown's row is two
  squares wide, a white band down the spine. The sheet sees the fuselage from the side: its top three texel rows are 2
  to 5 cm wide each, and a row edge there drew as stretched, stepped squares (Jay). Over the first two squares behind
  the sides' squares the count comes round to the sides' rows.
- Beside the cockpit two islands meet at the sheet's column 672 (x 0.93). Ahead of it the side is flat up to the
  cockpit's rim, behind it the decking's shoulder is round, and the way from the spine is 2 cm longer: counted from
  the spine the rows broke by that. `seam_step()` measures it and the side ahead takes it up by the seam. The two
  islands are not at one scale or height on the sheet, so a seam is judged by the numbers or on the model, never by
  the sheet. The fairing about the cockpit's rear is a piece of its own (lower island, X 672 to 684) that ends above
  the waist; its rows come from the spine too (`topped`), where they came from the table and were a strip out of line.
- The D sits at x 0.655, clear of x 0.93, ahead of which both sides wear the same texels: at 0.70 its edge showed on
  the other side as a white sliver (Jay).
- `plain_rudder` redraws the stripes over the whole of the serial's box, with the weave from the stripe below it.
  Painting the ink out with what lay about it took white into the blue, where the 4 crossed the stripe's edge, and
  left the letters' light edge; brown and aero148 had that too, and take the same step now.
- The step marking beside the port roundel is painted out with `avoid=roundels`, or it takes the ring's white.
- The livery ends in a `bleed`, so that the squares and not the olive lie beyond the islands' edges.
- fittings.py (in rebuild.sh after nose.py) gives the cartridge chutes and the air intakes the UVs of the skin beneath
  them. They were mapped over the cowl's and the undertray's whole islands and wore the squares in small.
Not drawn, and why: the squares on the cabane struts (they wear the spruce every aircraft shares); the wheel covers,
quartered red and white (the covers wear `disc`, one tile of linen that the wings' edges wear too, and the fuselage's
OBJ is one block short of the engine's limit). Left as it is: the hump between the guns has 1.45 cm a texel across
it, so its squares are soft from the pilot's seat; islands of its own, seen from above, would sharpen them, and the
crown's row could then be two rows. A small dark slot at the cockpit's rear rim, on both sides, is the model's and
shows on the default too: the fairing, the leather coaming and a spruce former meet there.

**The livery tools, changed with it** (every livery that uses them changes a little on its aircraft's next rebuild):
marks.py samples lettering by area and no longer at a point, which stepped small serials; aclivery's `parts` reach the
used texels at an island's edge that no part holds (they stayed unpainted, a dotted line along a spine); `erase` with
`grain` fills from the blurred paint and mirrors the real weave back, and takes `avoid`; step functions get
`P['used']` and `P['mpp']`. In acdetail a texel that no face holds has its nearest face's place, so a step that
measures along the surface must test `P['used']`.


**29 December: the airframe's occlusion baked afresh.** The shipped bake was older than the windscreen: windscreen.py
made the frame after it, and the frame's vertices kept greys that were never baked for them. `tools/aircraftfu/convert/acocclusion.py
sopwith-camel` changes 644 of the airframe's 45,489 greys by more than 0.02 (576 of them the frame's `aluminium`, the
most by 0.66), and nothing else: no place, no face, no other part's file. It is baked before the thinning because
a thinned OBJ is never baked again. Drawn before and after by the processor from the seat and from outside: the frame's
bends are a little lighter. Not seen in the game.

**29 December: thinned.** `tools/aircraftfu/convert/acthin.py sopwith-camel`, after the bake, as rebuild.sh ends now: 168,273 triangles to
114,789 in all its parts, in 88 seconds. Triangles are only taken out, those that each part hides itself; no corner is
moved and no hinge is closed. The airframe had 109,399 and has 71,795, the Clerget 35,949 and 20,792, the wheels 3,824
and 3,248. Looked at in 639 pictures before and after, from all round, close to and from the seat: 118 pixels of 442
million differ, none in a patch, none of sky through the skin; from 49 places of the seat, 2 pixels of sky in 4,050
pictures. The airframe's OBJ holds 63 blocks of faces, as it did: the engine loads no model of over 64, so count its
`usemtl` lines after any change. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 10,658 triangles: 168,273 to 125,447, where the thinning before left 114,789. Thinned from the OBJs of
370dc25e. Looked at old against new from 3,445 places round all that went, 0.5 to 4 m off: 153 pixels of 2,823 million
differ in all the 4,084 pictures, 5 in patches, 1 pixel of sky through the skin; from the seat, 1 pixel of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January: the linen's relief and shine (relief.py).** Jay: "The Camel has a decent engine cowling, but we spent time
on that specifically. The rest of the Camel's appearance is underwhelming." The wings, tail, fuselage and undersides
had the recipes' maps, which knew no rib. `relief.py`, the last painter in rebuild.sh, makes the normal and specular
maps of `camel_plan`, `underside` and `camel_side` from the model's own measures, on acskinbake.py as the S.E.5a's and
the Dr.I's do, and takes what it can from the Dr.I's script. The nose's faces (`camel_nose`, on the side sheet) keep
their normals as they shipped, in `src/aces/aircraft/sopwith-camel/camel_nose_norm.png`, and their own specular map:
Jay tuned the cowling on them.

- Ribs: the upper wing's at 0.205 m and every 0.257 m to the aileron's root at 2.52, then every 0.24 to the tip; the
  lower wing's from 0.36 every 0.265 to 2.475, then as the upper; riblets between them to the front spar; spars 0.20
  and 0.81 m behind the leading edge, which show from below as darker lines, as does each rib's tape (clear-doped linen
  lets the light through). The tailplane's ribs every 0.24 m from 0.16. The hinge gaps are open and dark.
- Depth: the cloth hangs 6.5 mm between the wings' ribs and 4.8 mm between the tail's, five times over (CLOTH), with a
  rounded cap at each rib and a tape of 38 mm on it. The rudder's tapes are 0.7 mm proud and no more: a taller one
  glinted as a bright line along its tube.
- The fuselage: linen over uprights at HULL['frames'], sagging between them and the longerons; plywood forward of
  x 0.93, pinned, with a tape over the joint. The decking is drawn from the side and its texels are 7 to 19 mm across
  the fuselage: no stringer is drawn on it, as a line two texels wide is a row of dashes, and what relief it has fades
  out where a texel is over a centimetre. Its stringers want UVs of its own.
- The shine: reflectance 0.04, the gloss spread about it (tapes and crests up, hollows and scuffs down). The
  fuselage's sides have 0.022 and 0.6 of the gloss: a flat side at 0.04 turns milky all at once, markings and all,
  when the sun mirrors in it (seen from below at 70 -40). It still pales there, and shows its uprights.
- The diffuse maps lose the source's painted weave (a bilateral filter, on cloth alone) and take a light shade:
  hollows darker, tapes and rubbed crests paler. `relief.json` holds each shaded map's digest, so a second run
  changes nothing; a map that another step writes again is shaded again.
- finishes.py no longer draws the undersides' tapes: relief.py does, with the spars.
- Values that Jay had saved change with the maps: `camel_plan` 2.46 / 2.5 to 1 / 2.75, `camel_side` and its liveries
  0.69 (mcewen 1.25) / 2.75 to 1 / 2.75, `underside` 1 / 1.5 to 1 / 2.75. The maps are made for roughness 1.
- Contrast across the ribs, band-passed 3 to 24 px and 3 to 60 px, in matched crops of the viewer's pictures: upper
  wing from behind +39% and +22%, from above +66% and +41%; lower wing +27% and +25%; tailplane +100% and +64%; rear
  fuselage +53% and +92%; the McEwen livery's fuselage +49% and +95%.
- Left as it was: the wheel covers and the wings' edge faces (`disc`, a tile 0.5 m across laid flat: no spoke can be
  drawn on it without UVs of the cover's own), the airscrew, the cockpit's materials, all of `common`.
- Running the whole of finishes.py alone moves faces in the `-lod` OBJs too (it takes every `*.obj`) and encodes
  `propeller` and `disc` again; only rebuild.sh should run it.

**1 January, later: the fuselage's sides taken down.** Jay, beside a photograph of D1851 in flight: "the Camel's
fuselage ribs are a bit overdone". There the painted sides are taut and smooth and no upright shows; ours had a dark
band at each. relief.py now draws the fuselage's sag at its true depth (2.5 mm, `HULL['sag']`, not the wings' five
times), with no crest at an upright, and leaves it out of the gloss and of the colour: the sides have an even satin
sheen, brushed less streakily, and no shading at the uprights in any livery. The longerons' tapes, the plywood's pins
and joint, and the wear about the cockpit stay. The five side pictures were shaded again from those before the first
relief (ed73e533^); `camel_plan` and `underside`, with their maps, come out byte for byte as they were. The figures
above for the rear fuselage's contrast (+53%, +92%; McEwen +49%, +95%) are the first pass's and no longer hold.
