# Painting liveries for the aces aircraft

This is a handoff for whoever paints historical liveries for the aces aircraft, starting with the
Fokker Dr.I. Read it before you paint anything. It records what the textures look like, what the
geometry forbids, how the maps that go with a livery are made, and what the game cannot do yet.

The short version:

1. Draw the label overlay of the skin you will paint (`acsurfaces.py labels`). It shows which part
   of the model uses which texels.
2. Paint at 2048 px over the **original** texture from the model's source, never over the Upscayl
   upscale that ships.
3. Parts that share texels show the same paint. On the Dr.I that blocks some features of the target
   liveries (section 2). Separating them is an OBJ change, not a painting job.
4. Keep the shipped normal map and remake the specular map from your paint (section 3).
5. A livery is a `<livery>.skin` file in the aircraft's directory that maps its materials to yours
   (section 4). The pilot chooses it in the respawn menu.

Paths below are relative to the aces-data checkout, `$Q` (`~/Coding/aces-data`). The scripts
need numpy, scipy and Pillow. quetoo's tools venv has them:
`~/Coding/quetoo/src/tools/.venv/bin/python3`.

Never launch quetoo or quetoo-dedicated to check your work: Jay plays on this machine, and a test
launch's `+set` cvars persist into his config. Preview with `acview.py` (section 5) and let Jay
look in the game.

## 1. How an aircraft's textures are laid out

### Files

Each aircraft is a directory, `target/aces/models/aircraft/<aircraft>/`:

- `<aircraft>.obj` is the airframe. `aileron-left.obj`, `elevator.obj` and the other control
  surfaces are lifted out of it by `scripts/aces/acparts.py`, and `wheels.obj` (the main wheels,
  both of them, tyres, spokes and hubs) by `scripts/aces/acwheels.py`. `propeller.obj` and
  `propeller-hub.obj` hold the propeller. The crew are not the aircraft's: each is the shared
  pilot model, `target/aces/players/pilot`, which a livery does not paint.
- `aircraft.json` is the aircraft's spec sheet. Its `parts` say how the control surfaces turn, how
  the wheels roll and where the wings and tail break away (`acbreak.py`), and its `seats` where the
  crew sit (`pilots.py`). The scripts that lift parts rewrite only that key, through
  `scripts/aces/acjson.py`, and keep the rest of the file, comments and all. `model.cfg` says where
  the eye is.
- Each OBJ face group names a material: `usemtl aircraft/<aircraft>/<name>`. That is
  `<name>.mat` beside it, whose `diffusemap` is `<name>.jpg` (or `.png`).
- `<name>_norm.jpg` and `<name>_spec.jpg` are its normal and specular maps. The engine finds them by
  suffix, or by the `.mat`'s `normalmap` and `specularmap` keys.
- `acsurfaces.json` records how the maps were made, for an aircraft with a recipe in
  `scripts/aces/surfaces/`.

The OBJs carry **no part names**, only materials. Part names come from the model's source.

### Sources

Each aircraft's model notes, `target/aces/docs/models-<aircraft>.txt`, name its source, give the
exact conversion command, say how each texture was upscaled, and give its licence. Read them
before you paint.

- **Licences.** The FlightGear models are GPL (version 2 or later), and so are your paintings
  over their textures. Some X-Plane models forbid redistributing derivatives. The SPAD XIII's is
  one; see `target/aces/docs/models-spad-s13.license.txt`.
- **The sources** are in `~/Coding/aces-sources`. It is not a repository; see its `README.txt`.
  - FlightGear models are AC3D files whose objects are named. The Dr.I's are in
    `fg-src/dr1/Models/` (`dr1.ac`, `propulsion.ac`, `MG-ver6.ac`, `Cockpit/*.ac`).
  - X-Plane models (the SPAD XIII in `spad13/x/`, the Nieuport 17 in its zip) name no parts.
- **The original textures** sit beside the models. For the Dr.I that is `fg-src/dr1/Models/dr1.rgb`
  (1024 px SGI RGBA) and `dr1trans.rgb` (the cross, 256 px), plus `Cockpit/*.rgb` and
  `cylinder.png`.
  - Pillow cannot read every SGI file; use `ac2obj.read_sgi` from `scripts/aces/ac2obj.py`. It also
    turns the rows the right way up.
  - The Upscayl upscales are in `up/` (the Dr.I's, as `up/dr1_dr1.png` at 4096 px) or in
    `<aircraft>/up/`.
- **The shipped livery is not always the default.** The Breguet 14 ships the French army's livery,
  `Liveries/2048x2048/army.png`, where its AC3D objects name `texture.png` (the Latecoere
  airline's). The model notes say which one shipped. A recipe names the livery as the skin's
  `source` and the objects' texture as `texture`. Paint over the one that shipped.
- **The object tree.** To see an AC3D model's objects with the paths the recipes use, run from the
  model's directory. With `--list` it writes nothing; the output directory is a placeholder:

  `python3 $Q/scripts/aces/ac2obj.py dr1.ac unused fokker-dr1 --list`

### The label overlay

`scripts/aces/acsurfaces.py` labels every texel of a skin with the part that uses it.

    python3 $Q/scripts/aces/acsurfaces.py labels $Q/scripts/aces/surfaces/fokker-dr1.py OUT_DIR

It writes `OUT_DIR/dr1_labels.jpg`:
- left, the skin with each part outlined and named;
- right, each texel's class (what it is made of) as a flat colour;
- a legend below.

It prints each part's texel count, then **every pair of parts that share texels** (`shared: ...`):
those cannot be painted apart. It also checks that the source's UVs are the shipped OBJ's
(intersection over union, IoU, 0.994 on the Dr.I) and fails if they are not.

A recipe, `scripts/aces/surfaces/<aircraft>.py`, says where the source is.
- **FlightGear model.** It names the source files and `--drop` rules exactly as the conversion
  command in the model notes gives them (`FILES`, `DROPS`). It maps object paths to classes with
  `rules`.
- **Model that names no parts** (X-Plane). It splits a texture's faces by where they lie on the
  model, with `parts`.
- See `surfaces/fokker-dr1.py`, `surfaces/spad-s13.py` and the docstring of `acsurfaces.py`.
  `surfaces/common.py` holds the classes the recipes share.
- **`REGIONS`** gives a rectangle of a skin another class, whatever objects or faces sample it. It
  changes the class (relief and shine) only, never the UVs or the paint. It is for:
  - part of one object painted as another material: the S.E.5a's fin is linen above the
    fuselage and wood below it;
  - a palette, classed by what each swatch is painted as: the Triplane and the D.IV (section 2);
  - a strip or square of a metal palette that control horns share with struts, tanks or cables,
    which is steel, not the surfaces' linen: the Breguet 14, Caproni Ca.3, Fokker E.III, Gotha G.V
    and Handley Page O/400.
- **`aliases`.** A skin's `aliases` are other materials whose `diffusemap` is the skin's, at other
  values: the Albatros D.Va's `cockpit` (on `parts`), the D.IV's `interior` (on `fuselage`) and
  `propeller` (on `engine`). Their faces are classed, rasterized and UV-checked with the skin's own.
  Their `.mat` files find the maps through the diffuse map's name, so they need only a `MATERIALS`
  pattern.

To draw the overlay for an aircraft that has no recipe yet, write one with a single catch-all class:
the outlines, names and `shared:` lines are what a painter needs.

## 2. Constraints: what the geometry forbids

A texel that two parts use shows the same paint on both. Nothing in a texture can separate them;
only moving one part's UVs can.

### Fokker Dr.I, `dr1.jpg` (2048 px)

Measured with `acsurfaces.py labels`. Texel ranges are x and y in the 2048 px skin, origin top left.
56% of the skin is used; the rest is free.

| What shares texels | Where | Texels | What it blocks |
|---|---|---|---|
| All wing undersides: upper, middle and lower wing (`twing_bottom`, `mwing_bottom`, `lwing_bottom`), and parts of the ailerons' | x 1756–1964, y 55–1412 | 99% of the smaller | Undersides that differ from wing to wing. Markings painted into the skin under one wing appear under all three. |
| Middle and lower wings' tops (`mwing_top`, `lwing_top`) | x 1545–1730, y 51–1406 | 97% | A middle wing whose top differs from the lower wing's. The upper wing's top (x 1269–1481) is its own. |
| Interplane struts (`wing_strut_left/right`, wooden) and the four cabane struts (`wing_support` to `#4`, steel tube) | x 1229–1266, y 1139–1373 | 98–100% | **The vanilla Dr.I's natural wooden interplane struts beside painted steel cabane struts.** Any livery whose interplane and cabane struts differ in colour. |
| The four undercarriage legs (`under_carriage/cylinder` to `#4`) | x 1188–1226, y 1138–1375 | 98–100% | Legs that differ from one another. They are apart from the wing struts. |
| The four wheel covers (`disk_li/lo/ri/ro`) and 8,602 texels of the cowling (`metal/cowling`) | x 221–346, y 1436–1562 | covers 99–100%; cowling 76% of a cover | Wheel covers that differ from one another, or from the cowling where it uses this disc. **A face painted on the cowling (Werner Voss's) would appear on all four wheel covers if it falls in this disc.** Check it on the overlay. |
| Engine cover and wing mount (`metal/engine_cover`, `metal/wing_mount`) | x 724–1013, y 1686–1870 | 18,287 (80%) | These two metal parts in different finishes. |
| Tailplane root and the tail of the fuselage (`hstab`, `hull`) | about x 193–446, y 1596–1957 | 11,810 (18% of the tailplane) | A colour boundary between the tailplane and the rear fuselage, such as a fuselage band or a tail in a personal colour that the tailplane does not share. It bleeds across the root. |
| Elevators and tailplane, a little (1,165 and 1,458) | edges | 3–4% | Only edge bleed. |
| The four wing crosses (`wing_marks/wing_logo` to `#4`) | all of `dr1trans.png` (1024 px, alpha) | the same cross | See below. |

Parts that do **not** share:
- the fuselage's left and right sides;
- its top and its bottom;
- the upper wing's top;
- the axle wing's top and bottom (x 1047–1251, y 98–932);
- the rudder;
- the propeller (x 5–107, y 1062–2046).

Asymmetric markings (serials, personal emblems on one side) are fine on those.

The six instrument dials are on this skin too, and should not change with a livery. The fuel gauge
is its own texture (`benzin.png`).

**The wing crosses** are decals: four quads of their own, a little above the fabric, all sampling
the one cross in `dr1trans.png`. Two lie on the upper wing's top, facing up, and two under the
lower wing, facing down.
- **Shape.** All four show the same cross. A livery can change it, for example to a Balkenkreuz,
  but not give the upper and lower wings different crosses.
- **Size and place.** These are geometry: moving or resizing a cross means moving the quads in the
  OBJ. The alternative is painting the crosses into `dr1.jpg` and clearing the decal (its alpha is
  alpha-tested). The upper wing's top can take its own cross that way; the undersides cannot (see
  the first row).
- **Flat.** The crosses have no normal map. No ribs can lie under all four, because they sit at
  different places along the span.

Other textures:
- **Separate textures.** `leather`, `wood1`, `brushed_alloy`, `dirtmap`, `cylinder`, `palette`,
  `benzin` and `spring` are tiling or flat. They are shared by every part that uses them: the
  cockpit, the guns, the engine and the fittings.
- **Tinted copies.** Files with a colour suffix (`wood1_ee80ee.jpg`, `dirtmap_0f131d.jpg`) are the
  base texture multiplied by the colour of the AC3D material over it. `ac2obj.py` makes them as
  FlightGear draws them.
  - The wing skids are `wood1_ee80ee`, pink, the source material's colour. A natural-wood skid
    means remaking that one file: `wood1` times a wood colour, or `wood1` itself.
  - Changing the colour that the AC source names means a reconversion.

### Separating shared texels

Two ways, both outside a painting job:

1. **Move one part's UVs into free space on the same skin.** The Dr.I's skin is 44% unused, so
   this costs no video memory. Paint the new region; nothing is painted there now.
2. **Give the part a texture of its own.** That is a new material with its own `.mat`. Every
   material is its own texture array of four layers (diffuse, normal, specular, tint) at its
   diffuse map's size, 4 bytes a texel before mipmaps (a third more with them):
   - 64 MB at 2048 px;
   - 32 MB at 2048 by 1024;
   - 16 MB at 1024 px;
   - 4 MB at 512 px;
   - 1 MB at 256 px.

   A strut or a wheel cover needs no more than 256 or 512 px.
3. **Re-unwrap a palette's wings.** `acunwrap.py RECIPE` gives the faces of one material UVs of
   their own, from the recipe's `UNWRAP`: each wing's top and underside a planform seen from above,
   at one scale, and the material's other faces' texels copied below them. It bakes the images
   the recipe names from the old layout into the new and rewrites the OBJs. The Siemens-Schuckert
   D.IV's wings were unwrapped so, into a texture of 2048 by 1024 (half their old one's video
   memory), and now have ribs.
   - **Top and underside apart.** A wing with thickness has different faces above and below, and
     one set of texels for both takes whichever is drawn last: the D.IV's showed patches of the
     wrong hexagons. Its skins drawn both ways (the inner side of each, facing into the wing) are
     classed by place, nearer the top or the bottom, not by the way they face.
   - **Faces on edge** (leading and trailing edges, tips) are unrolled from the skin by their depth
     below it, so that they keep an area, and a tangent. Their colours are not baked from the
     palette, which maps each to a sliver: spread over the unrolled face, a sliver's steps of
     colour were saw teeth along the D.IV's leading edges. They take the skin's edge colour.
   - **Once only.** It runs on the converter's OBJs and refuses one it has rewritten. Its bakes of
     the package's texture and its upscale go beside the upscales in `~/Coding/aces-sources`, and
     the recipe's `source` and `diffuse` point at them. To redo it, convert the model again and
     restore the old diffuse first.
   - Its layout puts the other faces' texels at the foot of the texture, where the recipe's
     `REGIONS` class them; it prints their rectangles.

`acsurfaces.py split RECIPE` moves the faces a recipe's `SPLITS` select into a free rectangle of the
same texture, keeping their layout, and paints it one colour. It rewrites only the faces' vt indices,
adding vt lines; rerunning it moves nothing.
- **What it selects.** A split's `test` takes each face's place (and, with a third parameter, its
  piece of the mesh). Its `wearing` names the texels the faces sit on: parts (X-Plane), AC3D object
  patterns (FlightGear), or rectangles `(x0, y0, x1, y1)`. A rectangle catches faces whose centres
  fall between the shared part's outlines, such as horns between a propeller's blades.
- **On a FlightGear model** a split also names the AC3D objects it moves faces of (`objects`). Their
  source UVs no longer hold for the texels they left, so the labels forget those texels and take the
  moved faces' rectangle from the OBJs. No reconversion is needed.
- **A remade diffuse keeps the split's paint.** A skin with a `diffuse` key is remade from its
  upscale at every build, and the split's rectangle is painted into it before the linen tint.
- **Split so far**, each described in its model notes:
  - the Pfalz D.III's struts and centre-section tank and fittings;
  - the D.H.2's control horns, tank straps and nose fittings, painted with a copy of the wood they
    sampled (`copy`, a rectangle of the skin resized into the split's, instead of `colour`);
  - the Albatros B.II's and the SVA.5's control horns;
  - the Camel's axle and its fittings.

**Check every aircraft's horns.** Emmanuel Baranger's FlightGear models (the D.H.2, B.II, SVA.5,
Breguet, Ca.3, Gotha, O/400 and others) often put the control horns, and sometimes the fittings,
on the propeller's or the tail skid's wood, or on a strip of the metal palette. Ribbed linen comes first
in `CLASSES`, so it takes those shared texels and gives the propeller, skid or tank linen and ribs.
Read the overlay's magenta list (the `shared:` lines) on every aircraft. Where the horns wear the
wrong paint (wood), split them. Where the paint is right but the class is not (a metal strip),
`REGIONS` the strip.

To change UVs otherwise, edit them in the source model:
- **FlightGear.** Edit the UVs (or the texture) of the AC3D object in a copy of the source, and
  rerun the conversion command in the model notes (`scripts/aces/ac2obj.py`), then
  `scripts/aces/acparts.py` for the control surfaces, then `scripts/aces/acwheels.py` for the
  wheels and `scripts/aces/acround.py` to round them.
  - When rerunning a converter, copy only the `.obj` files over the aircraft's directory. Its
    textures are the upscaled ones, which the converter would overwrite.
  - The Dr.I's conversion read prepared copies of the AC3D files: absolute texture paths,
    normalized material names, five instruments pre-turned. Its notes describe them. I do not know
    where those copies are kept; `~/Coding/aces-sources/nodec/dr1.sh` points at a scratch
    directory that may be gone.
- **X-Plane.** `scripts/aces/xp2obj.py` converts; the SPAD XIII's notes give its command.
- **Afterwards**, point the recipe's `SOURCE` at the edited copy, so that the `labels` UV check
  passes, and rerun `acsurfaces.py build` (section 3).

### Other aircraft (as far as known)

- **Fokker D.VII.** Hand-authored maps, the best looking aircraft. Do not touch its normal and specular maps. Its
  diffuse maps are painted: see its liveries in section 6.
- **Sopwith Triplane, Siemens-Schuckert D.IV.** Their UVs are a palette: 80–100% of the texels
  their textures use are shared by faces from different places on the model. Per-part painting is
  hopeless there without re-unwrapping.
  - Their recipes give each texture one class and use `REGIONS` to class each swatch by what it
    is painted as (the struts' wood, the cowl's grey, the tyres' tread), not by where its faces lie.
  - No rib can be drawn on a palette: a rib placed from one face's position is wrong for every
    other face that shares the texel. The Triplane's wings have no normal map.
  - The D.IV's wings were re-unwrapped (`acunwrap.py`, above) and have ribs; a wings livery for it
    paints the new layout, which is each wing's planform, top and underside, nose up. Its recipe's
    `PAINTS` repaint the undersides off-white and the two broad interplane struts aluminium.
  - The Triplane's could be done the same way: three wings, six planforms, in its wings texture of
    2048 px (the video memory it has now), at about 250 texels a metre. Its palette also leaves
    most of its wing vertices without a tangent, which the unwrap would end. Check first which
    material its roundels are in.
- **SPAD XIII, Nieuport 17 (X-Plane).** One texture per part group: wings, fuselage with cowl, fin,
  wheels and cabane struts, tailplane, cockpit with guns, instruments, propeller. Each wing
  surface (upper and lower, top and bottom) has its own band of `ali`. Draw the overlay for the
  rest.
- **Pfalz D.III (X-Plane).** One texture, `pfalz`, a palette in places: the struts and the upper
  wing's centre-section tank and fittings sampled the wings' lozenge until `acsurfaces.py split`
  moved them into free corners and painted them (see its model notes). The tyres and wheel covers
  still sample the lozenge bands' texels.
- **The other FlightGear aircraft.** Mostly one `texture` atlas for the airframe. Every aircraft but
  the D.VII has a recipe now: draw its overlay before you paint. Each model's notes list what its
  recipe classes specially, and section 6 lists the classes that are guesses.

## 3. The pipeline

### Painting

- Paint from the original texture: the Dr.I's `fg-src/dr1/Models/dr1.rgb`, 1024 px. Paint at
  2048 px, the most an aircraft texture takes in video memory. Do not paint over the Upscayl
  upscale: its invented grain reads as relief and as grime.
- **Keep the painted ribs where the original has them.** The ribs in the normal map come from
  one of four places, named in each recipe's rib sets:
  - `stations='paint'`: each rib found as a light line in the original's paint, island by island
    (`paint_ribs` in `acsurfaces.py`). This is the Dr.I's wings.
  - `stations='comb'`: an even row of faint lines, light or dark, too broken to find one by one.
    The tool fits the spacing, or takes the recipe's `spacing`, and the phase that lays an even
    comb on them, island by island (`comb`). This is the SPAD XIII's wings, 0.156 m apart, and its
    tailplane, 0.258 m.
    - Where both wings share each panel's texels (the Camel's), give the comb `mirror=True`. It is
      then fitted on the distance from the centre line. Without it the span's direction is fitted on
      texels that belong to either wing, and the Camel's comb found 0.15 to 0.45 m on the same paint.
  - A spacing in metres from each texel's place on the model, where nothing is painted: the
    tails, and most FlightGear models' wings. Or explicit stations, where the model's own ribs or
    the paint's lines are measured once (the G.4's, the Nieuport 17's).
  - The source author's own normal map (`authored`), smoothed by a texel and raised. This is the
    Nieuport 17's `FUSO_NML.png` (6 times) and `DENTRO_NML.png` (3).

  A livery that moves or drops the painted lines disagrees with the relief of the first two.
  Authored and spaced ribs do not depend on the paint.
- **Two styles of rib**, from `surfaces/common.py`:
  - `TAPE`: a stitched tape over each rib, with rounded shoulders, and the fabric's sag between.
    Since 2026-12-19 half the height it was tuned at on the Dr.I, on softer shoulders and at a
    strength of 5, not 8: at a roughness of 1.25 its shoulders drew at up to 73 degrees and its
    stitches at 48, a row of rivets down every rib, which Jay found too strong; now about 40 and 20.
  - `RIDGE`: smooth ridges, the Fokker D.VII's own maps' style: the fabric rounded over each rib,
    sagging a little between, with no tape, stitching or seam. Calibrated on the D.VII's upper
    wing as the engine shades it (its normal map times its roughness of 8): each ridge about
    14 cm wide, its flanks at most 27 to 28 degrees, the bays within 3 degrees of flat. A
    Gaussian of 2.7 cm deviation, 2.9 mm high, at strength 8; 0.5 mm of sag.
  - Only the Camel and the S.E.5a keep `TAPE`, as Jay chose (2026-12-19); the Sopwith Triplane
    would too, but its wings are a palette and have no ribs yet. Every other aircraft takes
    `RIDGE`. Those that took `TAPE` until then (the D.H.2, D.Va, SVA.5, Breguet 14, Dr.I, O/400,
    Pfalz D.III, SPAD VII and XIII) take `ridge(ROUGHNESS, ...)`, whose strength draws as the
    D.IV's (`RIDGE` at 8, at its roughness of 2) whatever the recipe's `ROUGHNESS`, gentler where
    ribs stand closer than 0.30 m, as the Nieuport 17's tail showed they must.
- **Where faces share texels**, a texel takes the place and the metres per texel of the largest face
  over it. The Camel's elevator is mapped across its whole plan skin at a thousandth of the wings'
  metres per texel, so where it won a texel of a wing the ribs drawn there were a thousand times too
  steep: the dark wedges on its lower wing. A rib set's slopes now take each island's own scale
  (`own_texels`), and are carried three texels into the slit between a wing and its aileron, which
  only such a part uses, so that no seam cuts the ribs along the hinge.
- **Sizes and formats.** No texture over 2048 px.
  - Opaque textures are JPEG: diffuse and specular at quality 90, normal maps at 98 with no chroma
    subsampling.
  - PNG only where the alpha is used (alpha-tested or blended materials, such as `dr1trans.png`).
  - `acmaterials.save_jpeg` in `scripts/aces/acmaterials.py` writes them that way.
  - `acmaterials.py` leaves an aircraft that has a recipe in `scripts/aces/surfaces/` alone, so
    nothing resizes or converts its textures for you.
- **The shipped `dr1.jpg`** is the 4096 px upscale resized to 2048, with generated linen and wood
  grain laid faintly (2%) into the linen and the struts by `acsurfaces.py build` (the recipe's
  `diffuse` key).

### Painting with `aclivery.py`

`scripts/aces/aclivery.py LIVERIES [LIVERY ...]` paints liveries from a recipe,
`scripts/aces/liveries/<aircraft>.py`, and writes each one's diffuse and specular maps, its `.mat` and
its `.skin` (section 4). See its docstring and `liveries/fokker-dr1.py`.
- **It repaints, it does not paint from nothing.** Each step changes the texels of some parts (the
  surfaces recipe's objects), or of some places on the model (a test of each texel's position and
  facing), from one of the skin's paints to another, keeping their light and dark; so the painted
  ribs, the mottle and the crosses stay. Markings that follow the surface (Voss's face) are drawn as
  a function of each texel's place on the model.
- **Markings with white borders, cut by seams.** A step's `but_crosses` keeps the old crosses; where a
  cross's border or its pieces lie on several panels (the D.VII's wings), `but_black` keeps every large black
  or grey shape, `cross_margin` says how many texels about it stay, and a `halo` step whitens that margin
  (the border) after the new paint is laid. Until 2026-12-19 `halo` painted nothing: scipy grows a mask until
  it stops changing when told 0 iterations, so the shapes' own mask, at margin 0, was the whole skin; the
  margin it should have whitened was left in the old paint (Udet's grey-green arc). `liveries/marks.py` holds what the newer liveries share for the
  `draw` step: soft-edged discs, lettering, and pictures laid on the fuselage's sides, reading right on both.
- **Painting out a marking across a colour boundary.** `inpaint` fills the texels in from their edges inward (OpenCV, which the tools venv has), so a camouflage boundary that ran under the marking runs on through the patch, and lays the surrounding grain back. `erase` carries the nearest colour in and leaves streaks there.
- **Emblems.** `liveries/emblems.py` draws pictures from smooth outlines (Catmull-Rom curves through placed points, filled at four times the size and reduced): the 94th's hat in the ring, the 27th's eagle, the storks of SPA 3 and SPA 103, the cavallino rampante. `marks.emblem` lays one on the fuselage's sides facing the nose on both, and `marks.lettered` writes a number or name that reads right on both. A fuselage's side is only about 0.45 m tall aft of the cockpit (and the same on the SPAD XIII and VII): a marking taller than that is cut off where the side turns into the belly.
- **Discs and planes.** `disc` paints concentric discs at a texel place, crisp, for a wheel cover (the Nieuport 11's is a circle in its texture, at (1922, 390)). `marks.on_plane` lays a picture flat on a wing, its top toward the nose, by the wing's x and z; `emblems.red_star` and `emblems.rose` are new.
- **Painting out a marking on a grained paint.** `erase` smooths, which shows as a smear on linen; `grain=True`
  lays the grain back. `patch` copies clean paint from an `offset` away instead, keeping the weave (the
  Nieuport 17's horses); its `gain` scales what it copies, and a step's `select` (a test of the skin's own
  colours) picks the marking's texels. The D.VII's Mimmi! is patched so, with the lozenge of the wing's
  underside at the same span, whose printed ribs line up with the top's.
- **Padding.** `bleed` gives the unused texels near a part the colour of its nearest used texel, so that the
  mipmaps blend its edges with the new paint, not the old (the D.VII's checks lay in the padding about its
  fuselage strips).
- **A painted default.** A recipe's `SOURCES` names a directory of the checkout whose diffuse maps the liveries
  repaint, and its `DEFAULT` the steps that paint the aircraft's own diffuse maps from them, the default livery
  (`aclivery.py RECIPE default`). The D.VII's sources are the model's maps as converted, in
  `src/aces/aircraft/fokker-d7/`, its clean skins since the fleet was layered: `acdetail.py` paints its
  default and liveries now, with the same steps. Where another tool owns the default's diffuse map (`acsurfaces.py`, the
  Dr.I's `dr1.jpg`), the recipe's `DEFAULT_LIVERY` names a livery whose maps the default's `.mat` names instead,
  with no `.mat` or `.skin` of its own; `acsurfaces.py` leaves a `.mat`'s `diffusemap` alone. `palette` maps a
  pattern's few paints to others (a lozenge's upper
  colours to its lower ones), and a `draw` step's `shade` lays a pattern over a part's light and dark.
- **Repaints read the shipped paint.** Every step tests and shades the shipped texture, not what the steps before
  it painted, so a later `fill` over a region that an earlier `recolour` evened out brings the old paint's light
  and dark back. Fill first and recolour after (the D.VII's `dutch251` showed its tail's checks through the
  green so). A black paint's grime is a large share of its little light: recoloured to white, it shows as
  darker squares unless its contrast is a third of the white's.
- **Steps skip the instruments.** A step that names no parts or texels reaches the skin's padding too
  (mipmaps sample it), so give it `not_parts` for the dials and the propeller, which no livery changes.
- **Marking a model's own paint.** A surfaces recipe's `MARKS` ({skin: steps}, the steps of `aclivery.py`) draws markings into
  that skin's source and remade diffuse when `acsurfaces.py build` runs, so that the default texture carries them
  and its normal and specular maps are made from the marked paint. It is for an aircraft whose model has none (the
  Handley Page O/400's, a civil airliner's) and for which a livery would not do: it has no `.skin`.
- **The shipped diffuse** is repainted for the livery's, so it keeps the upscale's detail and the
  linen tint; the source texture is repainted the same way for its specular map. The normal map is
  the default's.
- **Shared texels still bind.** On the Dr.I the tailplane's and elevators' tops and undersides share
  texels, and so do the cowling's front ring and the wheel covers: a livery paints each pair one
  colour.
- **The surfaces recipe's `MATERIALS`** must match the livery's material too (`dr1(-...)?`), or a
  later `acsurfaces.py build` stops at it.

### Normal and specular maps

- **Normal map: share it.** `dr1_norm.jpg` is the airframe's relief, not the paint's:
  - rib tapes, stitching and sag, or smooth ridges, where the original's paint shows them (or at
    the model's own stations);
  - generated linen and wood grain;
  - a little of the original's fine detail.

  Markings never emboss. A livery on the same UVs should use the same map: in its `.mat`,
  `normalmap aircraft/fokker-dr1/dr1_norm`.
- **Specular map: remake it.** `dr1_spec.jpg` is each part's base shine (linen 0.18, metal 0.55,
  varnished wood 0.45, dials 0.6), dimmed where the paint is darker than its surroundings
  (`grime` in `acsurfaces.py`). It follows the paint, so a new livery needs its own. Otherwise
  the old livery's markings show as ghost edges in the shine.
- **What exists today.** `acsurfaces.py build` makes maps only for the shipped texture names. To
  make a livery's specular map now:
  1. Point the recipe skin's `source` at your lossless painting, and remove `diffuse`.
  2. Run `python3 $Q/scripts/aces/acsurfaces.py build $Q/scripts/aces/surfaces/fokker-dr1.py`.
  3. Keep the `dr1_spec.jpg` it writes, renamed for the livery.
  4. Restore everything else it rewrote (`git checkout` the normal map, the `.mat` files and
     `acsurfaces.json`).

  It finds the ribs in your painting, so they must be painted as in the original.
  - Under `stations='paint'` it fails ("ribs found in the paint") if they are not.
  - Under `stations='comb'` it fits a comb to whatever lines it finds, so missing or moved lines
    silently shift the ribs. Compare the rewritten normal map with the shipped one before you
    trust the specular map that came with it.

  A `--livery` option that writes only `<livery>_spec.jpg` (and the 2% tint) would be the clean
  way. It does not exist; adding it is a small change to `build_skin`.

### Leather rims

The Camel's coaming is a padded roll of its own, in a tiling leather texture, with a normal map of
its grain. `acleather.py` gives the other aircraft's rims the same: it moves the rim's faces from
the atlas they sampled (a patch of flat red, copper or black) to a material of their own, `coaming`,
lays texture coordinates along the rim and around its section, and writes a generated leather
(`coaming.jpg`, `_norm`, `_spec`): crazed, dark brown hide, its cracks a net about 1 by 3 mm, at
0.1 mm a texel, as the Camel's. Each recipe's `RIMS` says where the rim is: a box in the OBJ's axes,
for a rim that is a piece of its own, or a FlightGear model's object (`interior/inttour`,
`breguet14/boudin`), for one joined to the walls about it. The moved faces stay at the end of the
airframe's OBJ, each with its line as it was, so a second run starts again from the conversion.

- **Run it after the conversion and the splits, and before `acsurfaces.py build`**, whose
  `MATERIALS` take the coaming's values from `COAMING` in `surfaces/common.py` (a roughness of 1).
- **Liveries are untouched.** The rim no longer samples the livery's texture, so a livery's paint
  there no longer shows; the `.skin` files name no `coaming`, so every livery wears the default's.
- **Rims so far**: the S.E.5a, D.H.2, Albatros B.II and D.Va, Breguet 14, Caudron G.3 and G.4,
  Fokker E.III (its padded front), Gotha G.V (its front rim; the side rails share their texels),
  Handley Page O/400, Nieuport 17, Pfalz D.III, Siemens-Schuckert D.IV, Sopwith Triplane, SPAD VII
  and XIII. The Camel and the Dr.I had leather already.
- **None yet**: the Caproni Ca.3 (its rim, `ca3/rebord`, shares five sixths of its texels with the
  nacelle, so only scattered faces could move), the SVA.5 (its rim's texels are the windscreen
  frame's too), the Nieuport 11 (no object or piece of the model is its rim), and the D.VII, whose
  hand-made maps are not ours to remake.

### Material values

`acsurfaces.py build` writes each `.mat`'s `roughness`, `hardness` and `specularity` from the
recipe's `MATERIALS`, and the `normalmap` and `specularmap` keys that tinted copies share. Every
other key is left alone. `acsurfaces.py mats` writes only these, without remaking any map.
- **Roughness** multiplies the normal map's slopes in the shader (`material.glsl`), as the D.VII's
  hand-made maps take 8. A material with a normal map takes the recipe's `ROUGHNESS` (1 if it has
  none), or its `MATERIALS` rule's own `roughness`; one without, 0.
- The fleet's `ROUGHNESS` is calibrated on the D.VII as the engine lights it. `acview.py` renders
  each aircraft with and without its normal maps (`--flat`), from a front and a rear chase view,
  under cappy's sun from four bearings, and the RMS of the difference over the wings' pixels, as a
  share of their brightness, is how much the maps show. The D.VII's is 0.19. Each aircraft's
  `ROUGHNESS` brings its own to about 0.17, which Jay chose on the D.IV.
  - Rib height was not what was missing: the ridges' and tapes' flanks are as steep as the D.VII's,
    its 8 counted. Its maps also bend the leading and trailing edges (25 to 41 degrees along the
    chord) and carry about 1.75 times our fine relief, so its wings' mean tilt is 16 degrees to
    our 10.
- `MATERIALS` must have a pattern for every `.mat` in the directory, or the build fails. A new
  livery's `.mat` needs one.
- The Dr.I's fuselage (`fabric`) takes no relief from the source's light and dark, only its weave: the dark
  streaked panels' streaks became bumps. Its rudder has no ribs. Its struts shine at 0.6, painted wood and
  steel, against the linen's 0.18.
- The Dr.I's `dr1` is hardness 2, specularity 1.5: the specular map scales the brightness of the
  highlight per texel; specularity is its tightness. Since the engine reads a specular map's alpha
  as its gloss (2026-12-19), specularity is the tightest the material's texels shine, at alpha 1,
  and a PNG specular map's alpha scales it per texel: the exponent is (1 + specularity * alpha)^4.
  A JPEG's alpha is 1, so the maps above shine as they did.

A livery's `.mat` would be the `dr1.mat` with its own `diffusemap` and `specularmap`, and
`normalmap aircraft/fokker-dr1/dr1_norm`.

### Detail layers: a layered aircraft

Every aircraft is layered (2026-12-19; the Sopwith Triplane, D.H.2, S.E.5a and SPAD XIII first, and the
D.VIIF wears the D.VII's model): their clean skins, the
albedo a livery paints over, are kept in `src/aces/aircraft/<aircraft>/` with their clean relief
(acsurfaces.py's and acleather.py's normal maps) and a class mask, `<skin>_class.png`, that says what
each texel is made of: linen, wood, lacquer, paint, steel, blued steel, aluminium, brass, leather,
rubber, exhaust or an engine's iron. `scripts/aces/acdetail.py build` lays grime, wear, scuffs,
repairs, mud, castor oil, exhaust soot, pitting, wood grain and heat over every livery of each skin
and writes what ships: the albedo, one normal map for all its liveries, and a specular map per
livery, a PNG whose alpha is the gloss, so that each class shines with a highlight of its own. Its
recipe, `scripts/aces/detail/<aircraft>.py`, classes the texels (by the surfaces recipe's parts and
classes, by place, by colour and by rectangle), and places the engine, exhausts, cockpit, wheels and
walkways; `acdetail.py classes RECIPE DIR` writes the masks from it, and previews of them in DIR.

- **Paint a livery of a layered aircraft as before**, in its liveries recipe: `aclivery.py` refuses
  it, and `acdetail.py build` paints it over the clean skin with aclivery.py's own Painter, then
  wears it as the default is worn. Its `.mat` and `.skin` are written with its maps. A recipe's
  `DEFAULT` (the D.VII's) paints the default from the clean skin first, and its `DEFAULT_LIVERY` (the
  Dr.I's factory finish) is worn by the default's material, with no `.mat` or `.skin` of its own.
- **A tinted copy** of a texture (brushed_alloy_ccb24c, which ac2obj.py writes for a coloured
  material) keeps the untinted one's maps, and takes its hardness and specularity with them.
- **Most recipes are short:** `shared.py`'s `from_surfaces()` classes a skin by its surfaces recipe's
  classes (and bares grey metal and varnishes wood-coloured struts and plywood), `FG` adds
  FlightGear's engine, exhaust and gun parts by name, and `places()` reads the engines, cockpits,
  wheels and exhausts from aircraft.json. A texture whose texels many places share (an engine's
  cylinders, a palette) is laid in the texture: `positional=False`.
- **Change a clean skin in `src/`**, not the shipped one, which every build overwrites. A rerun
  writes the same bytes.
- **Order:** the conversion and splits, `acleather.py`, `acsurfaces.py build` (which writes a layered
  skin's relief and remade diffuse into `src/` and no specular map), `acdetail.py classes`, then
  `acdetail.py build`. The amounts are the recipe's: `GRIME`, `WEAR`, `OIL`, `DIRT`, `FADE`,
  `PATCHES`, and each skin's own.

## 4. How the game wears a livery

- **A livery is a skin file.** `target/aces/models/aircraft/<aircraft>/<livery>.skin`, in the format
  of a player's skin (`players/<model>/<skin>.skin`), but for materials rather than faces. Each line
  is `material,replacement`, both as the game names a material: the OBJ's `usemtl`, for example

      aircraft/fokker-dr1/dr1,aircraft/fokker-dr1/dr1-green

  Blank lines are skipped, and so are lines that begin with `#`.
- **List only what changes.** A face whose material the skin does not name keeps its own. (A player's
  skin differs: a face it leaves unresolved is not drawn.) So a Dr.I livery needs one line, for `dr1`,
  and the instruments, struts' wood and the rest stay as they are.
- **`default` is the aircraft as it is modelled.** It is every aircraft's first livery, whatever
  files it has, and needs none. A file named `default.skin` is ignored. It wears the aircraft's own
  materials, which are what a pilot with no livery, the bots that name `default` and the respawn menu's
  preview see. Two are painted: the D.VII's diffuse maps by its recipe's `DEFAULT`, and the Dr.I's `dr1.mat`
  names the maps of its `factory` livery (`DEFAULT_LIVERY`).
- **A livery is a complete material of its own.** `dr1-green.mat` has its own `diffusemap`, and
  points at the shared maps: `normalmap aircraft/fokker-dr1/dr1_norm`, and `specularmap` at the
  livery's own (section 3). Name a livery with letters, digits, hyphens and underscores only, in at
  most 31 characters; the name is the file's, and is sent to the other players.
- **One skin dresses every model of the aircraft:** the airframe, each control surface, the
  propeller and its hub, by their materials. The crew, the pilot model, are not dressed.
- **Textures share by name.** Two liveries of an aircraft may name one replacement, for the
  markings they share. A skin replaces up to 32 materials.
- **The pilot chooses in the respawn menu**, whose Livery row offers `default` and then every
  `.skin` file in the aircraft's directory, in order. The choice is the variant of the `aircraft`
  user info, `<aircraft>/<livery>`, which the server publishes in their client info with the aircraft
  they fly, so every player sees it. A player who flies one that a client lacks sees the default.
  Their `skin` is their pilot, the pilot model's.
- **A map parks one with `misc_model`'s `skin` key**: the livery's name, with the aircraft's `.obj`
  as its `model`. Models of one skin are drawn together as before. Only the model it names is
  drawn, not the propeller and control surfaces, which are models of their own.
- **Bots fly one of the aircraft's liveries**, the default among them, chosen by their slot, so
  that a bot keeps its livery from one flight to the next: `G_AircraftLivery` in
  `src/game/aces/g_aces_aircraft.c`.

## 5. Pitfalls, measurements and tools

- **Shared texels hide.** The OBJs have no part names, so shared texels are invisible until you
  draw the overlay. The Dr.I's wings share far more than they appear to.
- **Upscaled textures lie.** Upscayl invents fine grain. Any relief or grime taken from an upscale
  turns it into noise: the Dr.I's old maps were a hatched crinkle for that reason.
- **JPEG blocking is noise too.** Never take relief from a JPEG; take it from the lossless
  original.
- **AC3D sources.** `texrep -1` mirrors U. SGI rows are stored bottom up; `ac2obj.read_sgi`
  handles both.
- **Decals that share a texture** cannot follow the surface under each copy (the crosses above).
- **Ribs painted as an even row** of faint lines (the SPAD XIII's) defeat peak-finding: the same
  wing came out 0.12 to 0.32 m apart from one island to the next. A comb with one given spacing
  fixed it. Check every island's spacing in the build's output.
- **Authored normal maps are often faint** (the Nieuport 17's: about 1 degree) but hold the ribs
  and seams in the right places. Raised many times, their 8-bit steps terrace into contour lines,
  hence the smoothing. Some are not normal maps at all: the N17's cockpit, propeller and engine
  maps are saturated beyond a unit normal, and are not used.
- **Generated grain is one part's per texel.** Where parts of a grain class share texels, the
  first part to reach a texel lays its grain there, never the sum. Summed, the SVA.5's twelve
  cables on one strip took twelve times the grain, as dark streaks in the colour, and the Dr.I's
  struts six times.
- **Grain follows parts, not `REGIONS`.** Generated grain lands only on the texels of parts whose
  own class has grain. A texel that `REGIONS` moves into such a class from another part gets none.
  Give that class some `detail` in the recipe instead: the Triplane's wood swatch is a photograph,
  so its strut class takes `detail=5.0` and the photograph's grain is the relief.
- **Colour steps fade.** Detail fades out at every strong step of colour, so that crosses and
  numbers do not emboss. On a skin whose steps are relief (the D.IV's engine, whose cooling fins
  are painted as light and dark steps), set the skin's `edge_fade=(1.0, 2.0)` to keep them.
- **`acmaterials.py --regenerate`** remade maps from JPEG diffuses. For an aircraft with a recipe
  it now does nothing.
- **Tilt.** A normal map's strength is its mean tilt from flat, over the texels faces use.
  - `acsurfaces.py build` prints it per class.
  - `acmaterials.py --tilt DIR` prints it over the whole image, which unused texels dilute.
  - The Dr.I's ribbed linen is 11.6° mean, 95th percentile 48. The D.VII's wings, as its `.mat`
    roughness of 8 scales them, are about 16° mean, 50 at the 95th percentile.
- **Preview.** `scripts/aces/acview.py` renders an aircraft as the mesh shader lights it in the
  open: per-pixel diffuse, normal and specular maps with mipmaps, `.mat` roughness, hardness and
  specularity, Blinn-Phong with Toksvig, back faces culled and tangents per vertex as the engine
  builds them. Its light is cappy's: the sun's colour and intensity, 55 degrees up, and the sky's
  ambient, which no normal map touches. No shadows or point lights.
  - An earlier version lit with a white sun from low on one side and drew back faces. It made
    ribs look far stronger than the game shows them: do not judge relief by a grazing light.
  - `--sun-azimuth` turns the sun about the aircraft; `--flat` draws the normal maps flat;
    `--mask MATERIAL` writes which pixels a material covers.

      QUETOO=~/Coding/quetoo python3 $Q/scripts/aces/acview.py \
          $Q/target/aces/models/aircraft/fokker-dr1 out.png \
          --eye 7,6,4 --at 0.5,0,0.3 --fov 45 --sun-azimuth 90

  Axes are the game's: x toward the nose, y left, z up, in metres. To compare two versions, copy
  the aircraft's directory and pass `--name fokker-dr1` with the copy. The game looks different:
  use it to compare, not to judge.
- **Scratch only.** The tools that rendered the before-and-after sheets (five views side by side)
  and the flat texture sheets are in a scratch directory and will be lost; `acview.py` is the part
  worth keeping.

## 6. Guesses

These classes rest on the paint, a part's place or a judgement, not on a source. A livery painted
over one of these parts should not take its material from the recipe.

- **Control horns.** No source found names the horns' material for any of these aircraft.
  - The D.H.2's horns, tank straps and nose fittings sampled the propeller's wood. They were split
    and painted with a copy of that wood, since the one source found says the aircraft was wood
    throughout but for its steel-tube booms.
  - The Albatros B.II's and SVA.5's horns sampled wood and were split and painted steel
    (110 112 115). Jay keeps them so, but no source supports steel.
  - The Breguet's, Ca.3's, E.III's, Gotha's and O/400's already sampled grey metal, and only their
    class was changed.
- **Fuselages.** The SVA.5's and the Gotha's are linen; either may have been plywood. The B.II's is
  plywood, from the old model notes, not researched. The Camel's forward sides and top decking are
  linen, with only the cowl and cover plates metal.
- **Albatros D.Va tail.** The tailplane, elevator and rudder are linen with no ribs, and the fins
  plywood. How its tailplane was built is not known here.
- **Parts named by position only.** The D.H.2's tank straps (`anneaux`) and nose fittings
  (`elevators`); the O/400's fitting under the nose (`antenne`), classed as paint.
- **S.E.5a lower fin.** Wood because the paint shows wood.
- **Swatches that parts share** (palettes and metal strips):
  - D.IV: the cowl's grey is shared with the cockpit walls (metal); the fin's white with a fuselage
    band (plywood); the wheels' dark swatch with other dark parts (rubber).
  - Triplane: the black swatch is paint; the gun's orange swatch leather (the ammunition box); the
    cockpit's top band metal fittings.
  - Ca.3: the struts (`montants`) share the metal palette and take metal where they share it.
- **Pfalz D.III.** The tyres and wheel covers still share the lozenge bands' texels.
- **The Dr.I's liveries** follow modellers' and historians' accounts, which disagree. They all repaint the model's
  own paint, `dr1.jpg`, which `acsurfaces.py` makes and which, since 2026-12-19, no material wears: a red upper wing,
  tail and cowling, the rest olive, the fuselage olive forward and red aft. It was the default, and Jay asked for it
  gone; no roster entry or map named it.
  - `factory`, which the default wears (`DEFAULT_LIVERY`; it has no `.skin`): the olive-brown streaked over tan that
    the National Warplane Museum's flying Dr.I wears (Jay's reference; the recipe's `FACTORY` and `FACTORY_DARK`,
    which `lothar` and `voss` share), pale blue below, the fuselage's underside too, white cross fields and rudder,
    pale blue struts. The earlier green was a guess at olive. The crosses are the model's: the cross pattee on white
    squares, which the IdFlieg's order of 20 March 1918 replaced with the Balkenkreuz by 15 April (Wikipedia,
    'Balkenkreuz'), so this is a Dr.I of late 1917 to early 1918. The cowling, engine cover, wing mount and skid
    plate, and the wheel covers, which share the cowling's front ring, are a solid olive-brown, as a forum post on
    the IL-2 Great Battles forum ('Fokker F.I standard turquoise colour') has the F.I's cowlings and panels;
    modellers' accounts agree on the light blue undersides (modelingmadness's review of Eduard's 1/72 Dr.I) and
    differ on the streaks' shade. Guessed: the olive-brown's shade, the struts'. `lothar` and `voss` keep the
    model's olive on the forward fuselage's underside, and their metal panels.
  - `richthofen`, 425/17: all red, undersides too, with a white rudder, and the engine cover, wing mount
    and skid plate red. Whether its undersides were red or pale blue, and when its rudder was white, are
    disputed.
  - `lothar`, 454/17 in March 1918, after IPMS Stockholm's colour research
    (https://www.ipmsstockholm.se/home/fokker-dr-i-aces): factory finish and turquoise, red cowling,
    struts, legs and wheels, a yellow tail from aft of the cockpit, the cross fields overpainted in the
    factory colour. Whether its top wing was yellow is disputed; it is not here.
  - `voss`, F.I 103/17: factory finish and pale blue, a yellow cowling (after Barry Diggens; some say
    olive) with the face drawn broadly, not traced from a photograph; its wheel covers are yellow
    because they share the cowling's front ring.
  - `jacobs`, Josef Jacobs's Dr.I of Jasta 7, 1918 (it is usually given as 450/17; the profile gives no
    serial): all black, white crosses on the fuselage, a white rudder. From a profile sheet (the IL-2
    forum's DR1b.jpg, a scan of a book plate). The fuselage crosses are drawn crisp over a black field. The wings' crosses are the shared black decal on their
    white patches, so those stay black on white; the profile's white-on-black wing crosses cannot be had.
  - `jasta26`, a Dr.I of Jasta 26 from the same sheet, with its Maltese cross overpainted by the 1918
    Balkenkreuz: a black fuselage with white bands, a white X and the cross, a blue cowling, wings' tops,
    struts and wheels, a pale tail. Neither pilot nor serial is given; the bands' places are measured off
    the profile and the X is drawn, not traced.
  - `jasta18`, a Dr.I of Jasta 18 in 1918 (the one France acquired after the Armistice, per the
    profile's caption): blue to the cockpit with a white dove, pale grey-white aft, blue upper
    surfaces, struts and wheels. The serial is not given and the colours are read off a printed
    profile; the dove is drawn from polygons after the profile's pose (wings up, fanned tail).
  - What the tailplane, wheel covers and struts share binds every one of these (section 2). The
    fuselage's dark olive panels are `DARK_OLIVE`, a different olive from the wings' (`OLIVE`), so a
    livery repaints both; the struts' strip is its own green and each livery fills it, with its
    padding, flat.
- **The Fokker D.VII's liveries** (`liveries/fokker-d7.py`). The D.VII has no surfaces recipe: its liveries keep the
  default's normal and specular maps, and its steps name places, not parts. Every livery, the default too, is painted
  from the model's maps as converted, in `src/aces/aircraft/fokker-d7/` (`SOURCES`). hull.jpg has the fuselage as four long
  checked strips, the fin checked and the rudder white with its cross; the tail's checks are in wings.jpg's corners;
  the nose, struts and wheels are one navy. A livery repaints the checks and the navy by place and draws its
  markings by position. Measured on the OBJs: no top shares texels with its underside (112 texels in all, none on
  the elevators or near a cross), and the upper wing's top and underside are planforms at 242 texels a metre, so a
  disc painted there is round to within 2%. Each livery bleeds its paint into the padding, and those that keep the
  lozenge paint out the default's Mimmi! on the upper wing.
  - **The rudder's cross.** The default paints it 8 cm aft of the hinge, but the rudder's leading edge lies 3.5 cm
    inside the fin's trailing edge and the fin rises above the cross's arm, so its forward arm is cut off at the fin
    (0.12 m long against the aft arm's 0.20). Its texels are the rudder's alone; it is a placement, not a seam. The
    profiles used here (Eduard's Udet, the Commons profile of Beaulieu-Marconnay's, the built kit of Gabriel's) all
    have the cross whole on the rudder, clear of the fin. Every livery paints it out and draws it again aft
    (`RUDDER_CROSS`, which `fuselage()` adds), 0.38 m across, its forward arm 2 cm aft of the fin; the Dutch disc,
    0.40 m, takes the same place.
  - The default (`DEFAULT`), since 2026-12-19, is a factory D.VII of mid-1918 in lozenge all over, as the licence
    builders' and the later Fokker-built machines were covered (Wikipedia's 'Fokker D.VII' and 'Lozenge
    camouflage': all but the early Fokker-built machines, whose fuselages were streaked, were covered in four- or
    five-colour lozenge, the five the commoner, the lighter variant beneath). The wings keep the model's own lozenge,
    which has four paints, on top; every
    underside, the tail's too, is mapped to the lower fabric's pink, light blue, grey and ochre (after the Commons
    drawing 'Lozenge camouflage.jpg', darkened as the model's paint is); the fuselage, fin, tail and axle wing take the
    wing's lozenge, laid by place. The metal panels and wheel covers are olive drab, as the National Air and Space
    Museum's OAW-built D.VII's nose is (its collection page); the struts and legs grey-green. The crosses are the
    model's on the upper wing's top and the lower wing's underside, and a white-edged cross on each side of the
    fuselage, aft of the cockpit, with the white rudder and its cross, as the Deutsches Museum's D.VII at
    Oberschleissheim has them (the Commons photograph 'Fokker D VII in the museum of Oberschleissheim',
    Fokker_D_VII.jpg); the RAF Museum's OAW D.VII (Fokker_DVII.jpg) has the same wing crosses. Guessed: the lower
    paints' shades and which upper paint each replaces, the panels' and struts' shades, the fuselage cross's size
    (0.56 m) and place. Not painted: rib tapes of their own, serials or stencils.
  - `mimmi`: the model's own scheme, as it came and was the default until 2026-12-19: a blue nose, struts and wheels,
    a black and white checked fuselage and tail, lozenge wings and Mimmi. across the upper wing. Its rudder cross is
    moved clear of the fin, as the others'. No source for it was found; whose machine it is, is not known here.
  - `udet`, Ernst Udet's red D.VII of Jasta 4, 1918, after Eduard's profile (the colour pages of the instruction
    sheet of Limited Edition 11137, 'Du doch nicht!!'): a black nose to a line slanting from the top aft of the
    engine to the lower wing's leading edge (Windsock's, in rc-network's table, has the black nose too), a red
    fuselage, a white fin and the white rudder with its cross, Lo! brushed in white aft of the cockpit and a
    white-edged cross aft of it on both sides; the upper wing striped red and white on its top and its underside;
    a red tail with Du doch on the left elevator and nicht!! on the right, upright to a man behind, and a white
    chevron along the tailplane's leading edges, which Eduard calls uncertain; red interplane struts, wheels and
    axle wing, black cabane struts and legs. Guessed: the stripes' width (0.34 m) and slant (25 degrees from the
    chord, aft toward the left wing) read off Eduard's views; Lo! is drawn in strokes of our own and Du doch nicht!!
    is set in Noteworthy Bold, neither traced. Other accounts give the stripes black and white (the Memorial
    Flight's replica, F-AZLM, on Wikimedia Commons) or a lozenge fuselage (Eduard's 378/18).
  - `goring`, D.VII (F) 5125/18: white all over, the wings too, painted over the lozenge, as Greg VanWyngarden is
    reported to say (a forum's account; rc-network's table gives it as overall white, from Over the Front); the
    model's crosses kept and a trace of the lozenge left under the white. The checks, which 5125/18 never had, are
    painted out evenly.
  - `hantelmann`, Georg von Hantelmann's 382/18 of Jasta 15, June 1918, after Wingnut Wings' decal set 30006
    (option C; its cover profile, shown in largescaleplanes' review): a red nose to just ahead of the cockpit, a
    dark blue fuselage whose crosses show faintly through it, a white skull turned toward the nose over crossed
    bones (drawn after the decal's style, not traced), the white rudder, red wheels, and the tailplane and
    elevators in lozenge, which the set's notes say it needs. The lozenge is the upper wing underside's,
    copied in bands and darkened on the tops. The profile sheet these first came from showed a two-tone blue
    diagonal; neither Wingnut Wings' 382/18 nor any account found has one, and Eduard's notes give a darker blue
    over Berthold's old red to Beaulieu-Marconnay's machine, which `beaulieu` paints.
  - `jasta12`: blue with a white lightning bolt, from the profile sheet (its pilot's name illegible), and Jasta 12's
    white nose: rc-network's table lists several Jasta 12 D.VIIs with Jagdgeschwader II's blue fuselage and a
    white nose, and the sheet's cowling is pale. No other source found ties the bolt to Jasta 12. The struts and
    wheels keep the default's navy.
  - `dutch251`: the Dutch army's 251 of 1918 from the sheet, dark green all over with a white number and the orange
    disc in place of every cross (the Dutch marking of 1914 to 1921, fokker-history.com). The discs are round; an
    earlier note here that the wings' UVs stretch them was wrong.
  - `beaulieu`, Olivier von Beaulieu-Marconnay's D.VII of Jasta 19, September 1918, after Eduard's notes on its
    Fokker D.VIIF markings (Eduard Info, February 2024) and rc-network's table (Over the Front 10/1): the yellow
    nose of Jasta 19 to the usual line (x 1.3 m), the blue of Jagdgeschwader II, darker from there to mid-cockpit
    where Berthold's red was overpainted, and his white 4D., his old regiment's horse brand, drawn after the
    Commons profile of his Jasta 15 machine ('Fokker D VII Jasta 15 - Beaulieu-Marconnay.png'), not traced.
    Guessed: the struts, legs, wheels and axle wing yellow (the Commons profile has them red, the Jasta 15 nose's
    colour); where the darker blue ends; the brand's size and place, read off the profile. Not painted: Eduard's
    light blue repairs to the upper wing.
  - `gabriel`, Willi Gabriel's D.VII of Jasta 11, 1918 (286/18 on the model; rc-network's table, from Windsock 8/4,
    has 287/18), after the photographs of a built Wingnut Wings kit in that scheme on modelingmadness.com: Fokker's
    streaked finish (drawn here as olive and brown strokes along the fuselage over a pale olive, a pale blue
    belly), a red nose, struts and wheels, an orange stripe along each side and the top, the rear fuselage and fin
    orange with a sky blue band, chevrons of orange and sky blue across the tail, a white-edged cross. Guessed:
    every width and place, the streaks' look, and the chevrons on the tail's underside.
  - Skipped: Paul Wolff's of Jasta 13 (rc-network's table lists a green nose, a blue fuselage and a white arrow from
    Over the Front; no image of the arrow, or of the sheet's diagonal colour breaks, was found) and Lutz Beckmann's
    of Jasta 56 (a light blue fuselage, a red band with a white snake, from Cross & Cockade; no image of the snake
    was found).
- **The Triplane's Black Flight.** The default is Collishaw's 'Black Maria'. The flight's other four
  differ only by the name, which the fuselage's palette paints in a swatch of its own, so each
  livery repaints that swatch: `black-prince` (Marcus Alexander), `black-roger` (Ellis Reid; some
  say 'Black George'), `black-death` (John Sharman), `black-sheep` (Gerald Nash). Accounts disagree
  on their serials, so each keeps the default's, N533, which may not be right even for the default.
- **The SPAD XIII's `guynemer`**, n.2, S.504, of SPA 3: the default's camouflage (its colours are not
  recorded), the American roundels' blue and white swapped for French ones, the rudder's stripes
  in the French order, the 94th's hat in the ring, number, upper-wing stripe and the wheel covers'
  star painted out, and SPA 3's stork, wings low, with a white 2 on each side of the fuselage. The
  stork is drawn, not traced; whether S.504 bore the name 'Vieux Charles' is disputed, and it has
  none here.
- **The S.E.5a's `mccudden`**, B4863 of 56 Squadron, autumn 1917, chosen over Mannock's: its serial and
  letter G are given (CombatACE, Encore's kit), the squadron's white fuselage band is dated (it replaced a
  dumbbell on 25 September 1917), while Mannock's S.E.5a serials (E1295, D278, D276) and letters are argued over.
  Guessed: the band's width (0.30 m) and place (ahead of the tailplane, all round), the G's size and place
  (forward of the roundel, white), the RFC roundel on the fuselage's sides (its size, 0.41 m, and place), and
  that the paint is the default's khaki. Not painted: the blue and white hub segments Eduard's notes give 56
  Squadron's wheels, and the aircraft's own cockpit and exhaust changes.
- **The Nieuport 17's `nungesser`**, N1895 of the French escadrille N65, 1916, chosen over Bishop's (an
  RFC machine whose markings changed): the black heart edged white, with coffin, two candles and a skull and
  crossbones, from a photograph of Nungesser beside his machine (Wikimedia Commons, 'Charles Nungesser et son
  emblème') and a colour profile of N1895 (Commons, Ni-17 Nungesser). The emblem is drawn from polygons, not
  traced; its size (0.50 m wide) and place (where the Italian horse was) are guessed. The default is Italian
  (a silver fuselage, Baracca's horse, a green, white and red rudder): the horse is patched out, the rudder
  blue, white and red, its serial N 1895 (the 2614's place), French roundels drawn on the wings' tops and
  undersides (their size and place guessed; the Italian wing tips' green and red greyed), and the profile's
  striped fuselage band is not painted. Whether the heart was black or red is disputed; it is black here.
- **The Camel's `barker`**, B6313 in its 66 Squadron form (Italy, 1918), from the model-kit article on
  largescaleplanes (Hobbycraft 1/32) and Wikipedia-level accounts: a black cowl and forward fuselage, a band of four
  white and three black stripes forward of the tail, a black tail with a red heart pierced by an arrow, B6313 on
  the fuselage's plate and the rudder. Disputed or guessed: the black nose is said to be a trick of the light in
  photographs, and no photograph of 66 Squadron's B6313 is known to show the heart (the heart is one modeller's
  account, and its arrow's slant and size are guessed); the band's width (0.07 m a stripe) and place; the
  rudder keeps the tricolour; the default's roundel stays; B6313's earlier 28 Squadron forms (a large 1 and
  small c, an N in Italy, a white square) are not painted; the wheel covers, pennants and victory notches are not
  painted. The wings are the default's green.
- **The SPAD XIII's `rickenbacker`**, S4523 of the 94th Aero Squadron, 1918: the default's camouflage (its colours
  are not recorded), American roundels, rudder and upper-wing stripe and 1, with the hat in the ring and the 1 on the
  fuselage redrawn crisp. The hat's design is from memory of the insignia; its size (0.43 m tall) and the 1's
  (0.46 m) and their places are guesses.
- **The SPAD XIII's `luke`**, Frank Luke's machine of the 27th Aero Squadron, 1918: the squadron's eagle (after the
  insignia drawing on Wikimedia Commons) and a 26 (from the Commons photograph of the Phoenix Sky Harbor replica,
  whose pale blue cowl and chequered band are not painted). Guessed: which machine, its number, the eagle's size
  (0.56 m wide) and place; the camouflage, American roundels and rudder are the default's.
- **The SPAD XIII's `fonck`**, Rene Fonck's machine of SPA 103, 1918 (Commons photograph 'Rene Fonck Spad XIII Spa
  103 en 1918'): French roundels and rudder, the stork on both sides. The stork's pose (wings swept out, SPA 3's are
  raised) and size (0.62 m) are guesses; no personal marking is painted, and the rudder's S 4523 is the default's.
- **The SPAD VII's `guynemer`**, S254 'Vieux Charles' of N3 / SPA 3, 1917: SPA 3's stork (wings raised) and the
  name in brush script, over the default's camouflage, French roundels and rudder. The Commons photographs of the
  museum's Vieux Charles show a stork and a red 2 on a pale fuselage. Guessed: the stork's colour (white), size
  (0.66 m) and place, the name's script, size and place; the museum's 2, the serial and the real camouflage are not
  painted.
- **The SPAD VII's `baracca`**, Francesco Baracca's machine of the 91a Squadriglia: the black cavallino rampante
  on both sides (drawn, not traced; 0.37 m wide, its place guessed), Italian cockades on the upper wing and a green,
  white and red rudder. No reference image was fetched; the cockade's proportions, the rudder's order and Baracca's
  serial (not painted) are guesses.
- **The Camel's `brown`**, Roy Brown's B7270 of 209 Squadron, April 1918: the default's green with B7270 and a red
  cowl. The cowl is from the Commons photographs of a museum Camel marked as Brown's; no source found says the real
  B7270 had one. The default's roundel and rudder stay, and its wheel covers are already orange red.
- **The Camel's `aero148`**, an American Camel of the 148th Aero Squadron, D9516, 1918, from the Commons photograph of
  the squadron's line at Petit Synthe: the white triangle aft of the roundel, D9516 on the plate and rudder, the
  default's roundel and rudder. The photograph shows greys, so the green (the fuselage's) and the cowl's matching it
  are guesses; the triangle's size (0.40 m) is read off the photograph. Springs' own machine was not documented to
  hand, so this is the squadron's, not his.
- **The Albatros D.Va's `richthofen`**, the red D.V 1177/17 of Jasta 11, 1917: red fuselage, tail, spinner and
  undercarriage, crosses kept, D.1177/17 on the rudder, the default's wings. The source folder's 'red baron' repaint
  was a reference only. Disputed or guessed: the red's value, the wings (some profiles have red tops), the struts and
  wheels (left black and grey), the serial's size and font. Not painted: Hermann Goering's Jasta 27 D.V and Collishaw's
  Camel, for which nothing documented was found (see the report of this batch).
- **The Albatros D.Va's `schleich`**, Schleich's black Albatros: the default's black with a white band behind the
  cockpit (from the Commons photograph 'Schleich Albatros seite'); the photograph also shows a pale lower side and rear
  that are not painted. The band's width (0.12 m) and place are guesses, and no serial is painted.
- **The Nieuport 11's `navarre`**, N 576 of escadrille N 67, 1916, after Kovozavody Prostejov's 1/72 box illustration
  and a profile (flyingmachines.ru) that names N.576 as Navarre's: clear linen, French roundels, a diagonal red, white
  and blue band, tricolour wheel covers, N 576. Guessed: that the illustration is his machine, the band's width and
  lean, and the unreadable small lettering (not painted).
- **The Nieuport 11's `rose`**, the Musee de l'Air et de l'Espace's Nieuport XI as shown (museeairespace.fr): clear
  linen, the aluminium cowling, a red rose, a rudder lettered N 556. The museum says it carries, with no historical
  foundation, the insignia of Commander de Rose. Guessed: the rose's drawing and size, the rudder's number; the
  wing-edge binding is not painted.
- **The Nieuport 11's `redair`**, a Red Air Fleet Nieuport XI, c. 1919, after Copper State Models' 'Nieuport XI late' box
  art: pale green over red-brown, a red star and XI, 1546 on the rudder. The decal option and the machine were not
  found. Guessed: the unit and date, the stars on the wings, every colour and size.
- **The Handley Page O/400's default paint** is FlightGear's airliner of after the war, and now carries RFC roundels, from
  the 1918 pattern: blue outermost, white, a red heart; on the upper wing's top and the lower wing's underside, and on the fuselage's
  sides. Guessed: their sizes (2.0, 1.7 and 1.0 m across), their places along the span (7.0 and 6.0 m out) and
  along the fuselage (aft of the windows); the proportions of the rings; and that the roundels are not
  on the other wing surfaces. Its two rudders are striped blue, white and red in thirds of their chord, blue at the
  hinge as the S.E.5a's; whether the O/400's stripes were broader (they often were) is guessed.
- **Rib styles and stations.**
  - Which aircraft take smooth ridges rests on the dates they entered service, from Wikipedia's
    articles: the B.II 1914, the G.3 1914, the G.4 November 1915, the E.III December 1915. The
    Ca.3's series was in service from August 1915, as the Ca.1, though Wikipedia dates the Ca.3
    itself 1916. The D.H.2 (February 1916) and the Nieuport 11 (January 1916) fall just after;
    Jay chose the Nieuport 11, the Nieuport 17, the D.IV and the Gotha.
  - The D.IV's ribs are 0.30 m apart, a guess: no drawing to hand gives its rib spacing.
  - The Nieuport 17's are at the lines its paint draws on the wings' tops. Each wing's paint misses
    one (+0.71 m on the upper, +1.26 m on the lower), taken from the author's map or the other
    side.
