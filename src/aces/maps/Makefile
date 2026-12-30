# Builds the aces maps from their GIMP files, through quetoo's map tools. Run it in this directory:
#
#   make            writes each map into $(MAPS_DIR), its chart and masks into $(GAME)/charts/<map>, and its ground
#                   in each season into $(GAME)/textures/<map>
#   make <map>      does so for one map: cappy, verdun, argonne, vosges, flanders, st-mihiel, london or grappa
#   make bsp        makes them all, then compiles each and packs it into $(GAME)/map-<map>.pk3, as make does in the
#                   repository's root
#   make roads      writes the roads that vehicles drive, $(GAME)/scenarios/<map>/_roads.ent, of each map that has a
#                   hubs file in $(VEHICLES); make check-roads reads them back against the painting
#
# <map>.xcf is a map's one source, and what is painted there is what the map is: no rule changes the land or the masks
# after. Its layers are the woods, the roads, the city, the rivers, the front and the heightmap. The images the tools
# read are exported from it into $(IMAGES_DIR), and are not committed, so a build needs GIMP 3. What a painting cannot
# say, such as a map's size and its heights, is in its settings below.
#
# The tools are in the quetoo repository beside this one. They need Python 3, Pillow and numpy; `make
# install-tools` in quetoo/src/tools makes a virtual environment with them, which is used if it is there.

TOOLS ?= ../../../../quetoo/src/tools
PYTHON ?= $(if $(wildcard $(TOOLS)/.venv/bin/python3),$(TOOLS)/.venv/bin/python3,python3)
GAME ?= ../../../target/aces

# the exported images and the generated .map are built outside $(GAME). The .map ships in the map's pk3, for a terrain's
# brushes make a large one, over the 100 MB a file in this repository may be, which compresses to a tenth of it or less.
# A map's other files are kept by kind, in a directory of its name: charts/<map>/ and textures/<map>/
IMAGES_DIR ?= ../../../build/aces/images
MAPS_DIR ?= ../../../build/aces/maps

# a ground texture is a material: three layers of one size, which the engine compresses, 256 MB at 8192 in graphics
# memory. Its diffuse, normal and specular maps, and its height, are all authored at GROUND_PIXELS: the engine stretches a
# smaller one to the diffuse's, and parallax and its self-shadow would read a blur
GROUND_PIXELS ?= 8192

# one normal map and one height serve all four seasons of a ground, named for its diffuse, as ground_norm.jpg and
# ground_height.jpg: the seasons' differ from summer's in a few of their texels, by a few levels of 255, and winter's snow
# only softens the banks of the rivers, so summer's rule writes them. The specular maps are a season's own, for wet earth
# and snow shine differently. Parallax reads the height, an image of the same size: the relief's fine part, the relief less
# its blur of HEIGHT_DETAIL metres (sigma), for the trenches and craters, not the land's swells, which would slide the ground
# against all that stands on it. It is black at the band's low, in metres, and white at its high, and clipped beyond. The
# shader shifts the texture down from white, so the band lies mostly below the ground, and its high is no more than 2 or 3 m
# above the level that most of the ground has: HEIGHT_BAND is -5 2, and a map whose relief is deeper has a <map>_BAND of its
# own, about the 1st to the 99th percentile of its relief, which terrainfu prints with the share it clips. A map whose land
# is mountains has the land's shape in its terrain mesh already, and a <map>_DETAIL shorter than the 60 m: the longest blur
# at which a band of -8 3 clips 5 to 8% of the height, so that its relief is the ledges, tracks, banks and trenches.
# terrainfu prints the parallax that shifts the ground as deep as that; the ground's material says it.
# The material's roughness multiplies the normal map's slopes as the shader draws them, so the woods' canopy, a crown's own
# relief in metres, is painted that much shallower: the rule reads it from the ground's ground.mat, so that the two agree.
HEIGHT_BAND ?= -5 2
HEIGHT_DETAIL ?= 60
SUMMER = --normalmap $(GAME)/textures/$(1)/ground_norm.jpg --height-image $(GAME)/textures/$(1)/ground_height.jpg \
	--height-detail $(or $($(1)_DETAIL),$(HEIGHT_DETAIL)) --height-range $(or $($(1)_BAND),$(HEIGHT_BAND)) \
	--roughness $(or $(shell awk '$$1 == "roughness" {print $$2}' $(GAME)/textures/$(1)/ground.mat),1)

# the chart is an image of the whole terrain
CHART_PIXELS ?= 4096

MAPS = cappy verdun argonne vosges flanders st-mihiel london grappa
SEASONS = spring summer autumn winter

# a ring (#1368) is the land past a map's edge, out to the world's end: a terrain of its own about the map's, a ground painted over the whole
# world, and a sky box round it, so that no map ends in a grey sea. RING_MAPS are the maps that have one; `make RING_MAPS= <map>` makes a map as
# it was, without. The world is RING_SIZE across (65536 is the engine's limit, and the sky box's walls need room inside it) and its land lies
# between the heights RING_Z, or a map's own <map>_RING_Z where its mountains rise past them. The ring's ground is one texture of RING_PIXELS, whose texels are a world's 8 units: it is the map's own ground
# painted again, over the whole world, from `terrainfu ring-heights` and `ring-world`, with the roads, rivers and the front that leave the map
# carried on. Its ground is painted after the map's own, and takes the map's colours in the parcels that cross the map's edge, out to RING_EASE
# units beyond it; the map's own ground keeps its colours, and over its outermost RING_EASE units its sharpness is taken RING_SOFTEN of the
# way to the ring's. A ring's brushes are the last stage of its map's pipe (`terrainfu ring`), and a map's <map>_RING says how they are cut: a ring is
# its own grid of cells that grow outward from the map's, each a quadtree whose leaves halve where the ground departs from the heights by more
# than a tolerance that grows with the distance: --finest, --growth, --cap and --tolerance NEAR FAR, which is what the brushes cost
RING_MAPS ?= cappy london grappa verdun flanders argonne st-mihiel vosges
RING_SIZE = 64000
RING_Z = -500 1500
RING_PIXELS = 8192
RING_EASE = 350
RING_SOFTEN = 0.8
# a belt of trees all the way round a map's edge, over the seam between its ground and its ring's: forest on both sides of the edge, 100 to 300
# units across, wherever nothing else is painted (`terrainfu treeline`).
# charts/<map>/vegetation.png is all of the forest that the map's trees grow on: the map's woods, the belt and the ring's woods, over the map
# and TREELINE_MARGIN units beyond its edge, which is more than the belt reaches. A misc_vegetation of the map's scenarios names it as its mask,
# and is as wide as the map and twice the margin. Both grounds paint forest floor under it.
TREELINE_MARGIN = 800

# the roads that vehicles drive: `terrainfu roadnet` reads a map's painted roads, as ground paints them, and writes the
# roads between the hubs that scripts/aces/vehicles/<map>.json lists (its aerodromes, villages and depots) as chains of
# path_corner, one a road on its middle, which a vehicle drives both ways, to scenarios/<map>/_roads.ent, which the game reads
# whole. `make roads` makes each map's that has a hubs file; `make check-roads` reads them back against the painting and the
# ground, with check_roads.py. A road is cut at the water, as no map's has a bridge, and a little inside the chart's edge, and
# its crossings are listed in the file's head. A road is moved from a building that stands within 4 units of it, where the
# painted road has room, by the generated map's buildings; and its corners keep to the ground, within a unit. A hub that no road comes within reach of, as the
# aerodromes' are, is optional and left out, with how far it is, until a road is painted to it.
VEHICLES ?= ../../../scripts/aces/vehicles

# terrainfu is a package in the tools directory, which PYTHONPATH puts first so that it finds mapfile there too
TERRAINFU = PYTHONPATH=$(TOOLS) $(PYTHON) -m terrainfu
SCENERYFU = $(PYTHON) $(TOOLS)/sceneryfu.py
STANDINFU = $(PYTHON) $(TOOLS)/standinfu.py
TERRACEFU = $(PYTHON) $(TOOLS)/terracefu.py
SKINFU = $(PYTHON) $(TOOLS)/skinfu.py
BLOCKFU = $(PYTHON) $(TOOLS)/blockfu.py
BRIDGEFU = $(PYTHON) $(TOOLS)/bridgefu.py
LONDONFU = $(PYTHON) $(TOOLS)/londonfu.py
MAP_DEPENDS = Makefile $(TOOLS)/mapfile.py $(TOOLS)/terrainfu/brushes.py $(TOOLS)/terrainfu/water.py \
	$(TOOLS)/sceneryfu.py $(TOOLS)/standinfu.py
GROUND_DEPENDS = Makefile $(TOOLS)/terrainfu/ground.py $(TOOLS)/terrainfu/front.py $(TOOLS)/terrainfu/country.py
CHART_DEPENDS = Makefile $(TOOLS)/terrainfu/chart.py $(TOOLS)/terrainfu/front.py

BUILDINGS = $(GAME)/models/mapobjects/buildings/buildings.json
STANDIN_ATLAS = $(GAME)/textures/aces/buildings-standin.png

# every terraced city's texture, which terracefu paints with its normal map and winter's; its material is terraces.mat
TERRACE_TEXTURE = $(GAME)/textures/aces/terraces.jpg
# every railway's skin texture, which skinfu paints with its normal and specular maps and winter's; its material is rails.mat
RAILS_TEXTURE = $(GAME)/models/mapobjects/rails/rails.png
# every town of blocks' roofs, which blockfu paints as they are seen from above; its material is roofs.mat, and its
# blocks' walls show the terraces' texture
ROOFS_TEXTURE = $(GAME)/textures/aces/roofs.jpg

# each map is a pipeline, which must stop at its first failure
SHELL = /bin/bash

.PHONY: all bsp $(MAPS)
.DELETE_ON_ERROR:
all: $(MAPS)

bsp: all
	$(MAKE) -C ../../.. maps

# Each map's settings:
#
#   _NAME       the name the game shows
#   _SIZE       the terrain's extent, square, in units of a metre, centred on the origin
#   _HALF       half of it, for chart_bounds, which tells the client game where the chart lies
#   _Z          the heights, in metres, of the heightmap's black and white
#   _XCF        what the export needs besides: --heightmap-pixels, where the heightmap is not of the default size
#   _FRONT      what the front's mask needs besides: its --pixels, where it is not of the default size
#   _GROUND     how the ground is painted: --cell, the span of the relief that its normal map leaves to the brushes
#   _BRIDGES_ARGS  what `terrainfu bridges` takes besides: --also X Y for a crossing that an aerodrome's one way in needs, which no
#               hub's route names (St-Mihiel's f4)
#   _BRIDGES    set to 1 where a map's roads go over its rivers on decks: <map>-bridges.json lists them, `make bridges-<map>` writes it
#               from the roads and the hubs (it may be edited, and kept), bridgefu stands them in the map as func_walls and `terrainfu
#               roadnet` carries the roads over them. Their textures, aces/bridge-stone and bridge-road, are drawn by `bridgefu --paint`
#   _ROADS      how wide the ground paints the roads, as `terrainfu ground --road-width` takes it, besides the terrain map's red, which
#               keeps its corridor: --road-width SIDE [MAIN], and --road-main-over where the map has roads of two widths. The map's
#               aerodromes' roads are side roads. `make roads` writes the same widths to the roads' corners, for the vehicles' lanes
#   _BOXES      set to 1 where the buildings' footprints, the bounding boxes of their models, cover the map's streets (London's blocks):
#               `terrainfu roadnet` then keeps the roads on the painted middle, moved from no building and cut for none
#   _RAILS_ARGS what `terrainfu railnet` takes besides, as --village-spur does for a map whose buildings have one
#   _RAILS      set to 1 where a map has railways: the layer `rails` of the map's .xcf is the railway, drawn, and scripts/aces/vehicles/
#               <map>-rails.json names each line, with its team and first point (and, where the layer has not been drawn yet, its points,
#               from which `make rails-<map>` lays the flattest way and draws it as the layer). `make rails-<map>` lays the track along
#               the layer, which `terrainfu xcf` writes as <map>-rails.png, into scenarios/<map>/_rails.ent, which is a source and kept;
#               `make check-rails-<map>` fails where that file and the layer lie apart. The terrain map's woods are cleared from under
#               the drawing, the ground, the chart and the grass draw and keep off the track, and sceneryfu stands no building on it
#   _RAILS_SURVEY  a map's rails file of a surveyed line, london-rails-survey.json: until the layer `rails` is drawn, `make rails-<map>` lays the
#               track along this and not the flattest way, and draws it
#   _RAILS_GRADE  set to 1 where the track is to have the earthworks of a railway (`terrainfu railgrade`): `terrainfu xcf` cuts and banks the made
#               heightmap along scenarios/<map>/_rails.ent, by the least that holds the rule (4% at worst, 2% on the mean), with a level bed, sides
#               at 1 in 1.5 and a ramp for each road that crosses, and clears the woods from the slopes; the build stops if a line still breaks the
#               rule. `terrainfu brushes` halves the leaves where the grading moved the ground, and a leaf more (the footprint, <map>-grade.png;
#               --rail-finest, --rail-tolerance, --rail-margin; _RAIL_BRUSHES says them otherwise) so that the brushes carry the bed, and
#               `make rails-<map>` reads the track's heights from the graded heightmap. A map without it is made as it always was
#   _SETTLED    its preset paints about the villages' buildings and behind the front, which the .map and the
#               scenarios' airfields and guns give
#   _TERRAIN    how the land is cut into brushes. Each cell is a quadtree, whose leaves halve until the ground is within
#               --tolerance of the heightmap, down to --finest, and to --shore along the water's painted edge
#   _BUILDINGS  how its villages are built, besides what every map's are
#   _RUINS      where a map has ruins of its own: how they stand, in a pass before _BUILDINGS' that draws ruins alone
#   _WATER      where a map's water has a material of its own, its name, in place of aces/water
#   _WATER_STREAMS  1 where a stream on a steep fall keeps to the ground that touches it (`terrainfu brushes --water-streams`: it changes the
#               water of the maps that have such streams, a little, so a map asks for it): Cappy's south-west stream
#   _KEYS       worldspawn keys of the map's own, which follow and so override those that every map has
#   _BLOCKS     where a map's city is too large for houses, and each of its street blocks is one solid block: what
#               blockfu needs besides. Such a map has no villages, grows no grass in its city, and has no front line,
#               and so no teams.dat
#   _HOUSES     where a town of blocks is built house by house, as a list that the client game draws: what londonfu
#               needs besides. Its blocks are --hidden, solid but not drawn, and londonfu writes the list to
#               charts/<map>/terraces.dat, and its designs' models and textures under --models
#   _SURVEY     the survey's classes that the london preset paints its greens, railways and main roads by, as well as
#               the yards and pavements of the _HOUSES' list
#   _TERRACES  where a map's painted city is built up in terraces, which take the place of its buildings: what
#               terracefu needs besides. Its streets have pavements, its open ground is painted as gardens, and it grows
#               no grass; with --cobbles its streets are cobbled and with --walls its back yards are walled, both as models
#               that it writes under --models with their textures; and its clumps of trees are planted by
#               charts/<map>/trees.png, by the misc_vegetation of its scenarios that name it
#   _TOWN        where a map's painted city takes in the cores of villages besides the towns that its terraces build:
#                an --at point in each town, for `terrainfu town`. The terraces, their gardens and bare yards keep to them
#   _SKIN        a map's railway laid as a skin on the ground, as thin models cut to the ground's facets, with a misc_model
#                for each 500 m square of the map: skinfu, after bridgefu. It lays the lines of the map's _rails.ent, a level
#                crossing where a road of its _roads.ent crosses one, under --models models/mapobjects/rails/<map>; its
#                texture, which every map shares, is in models/mapobjects/rails. The roads file is the committed one, and not a
#                prerequisite, which would be a cycle: make the map again after the roads change
#
# Buildings line the roads. A barn or a shed stands behind a quarter of the houses, and sheds are drawn half as often as
# sceneryfu would draw them, so that they are one building in twenty, not one in seven. None stands on the fields of
# the map's sortie, which has every aerodrome, or within 100 m of them. The land fades into the sky from
# 4096 m until it is lost at 8192 m (fog_horizon), and toward the walls (fog_edge).

# cappy: rolling chalk farmland on the Somme, invented, 16 km across, named for the village whose field Richthofen's
# JG I flew from in 1918. The box's walls stop short of +/- 8192 by more than quemap pads the root volume with, so that
# it still halves evenly into blocks.
#
# The rivers run down the floors of its ravines. terrainfu brushes lays a river's water a little below its banks and
# never lets it rise downstream, so across a closed hollow it would lie as low as the hollow's floor all the way over
# the rim, in a gorge. So the hollows on the rivers are painted as lakes, filled to their rims (the layer water-lakes),
# but for any under 2 m deep or that would drown a road. The east river ends in its lake, which is kept below the road.
#
# The front runs north to south through the middle, 300 to 600 m across between the trenches, and 3.5 km or more from
# the heightmap's eight flats, four behind each side's lines, on which the scenarios lay their aerodromes. Each side has
# four villages and some 34 km of road. A track worn to a gun position meets its road as a lane does, which
# --village-spur keeps sceneryfu from taking for a village.
#
# Each of its eight aerodromes has a road from its hangars to the nearest road, the layer roads-aerodromes of cappy.xcf, which
# `make aerodromes-cappy` lays with terrainfu aerodromes (it changes the .xcf: look at it, and commit it). It is a road to the
# ground, the chart and the vehicles, but it carries no farms: sceneryfu stands them at random along every road's edge, and one
# road more would move them all, and bake the map and its pk3 again for nothing. So <map>_AERODROMES has terrainfu xcf write
# <map>-houses.png, the terrain map without the layers that end in -aerodromes, and the map is stood by that. The roads are
# lined with trees where the old roads are, the layer forest-aerodromes (not near a landing ground), and so are left out of the
# houses image too. <map>_AERODROMES are the options that terrainfu aerodromes takes: the ground's preset, whose seed picks the
# stretches, and the villages' spur.
cappy_NAME = Cappy
cappy_SIZE = 16224
cappy_HALF = 8112
cappy_Z = 0 800
cappy_XCF = --heightmap-pixels 1024
cappy_PRESET = picardy
cappy_GROUND = --cell 184 --preset $(cappy_PRESET) --front-relief 3.55
cappy_SETTLED = 1
cappy_AERODROMES = --preset picardy --village-spur 300
cappy_ROADS = --road-width 6 8 --road-main-over 0
cappy_BRIDGES = 1
cappy_RAILS = 1
cappy_RAILS_ARGS = --village-spur 300
cappy_SKIN = 1
cappy_TERRAIN = --cell 184 --tolerance 4 --finest 23 --shore 6 --shore-width 6 --base -64 --sky-box 6000
cappy_BUILDINGS = --village-spur 300
cappy_RING = --cell 184 --finest 92 --growth 2 --cap 4096 --tolerance 10 80 --grade 0.5 --sky-box 6000
# the ring's land is the map's edge heights carried on, their deviation from the edge's smooth line carried straight out for --edge-carry units and
# then dying away over --edge-reach: a valley that the edge cuts runs on, as Cappy's two do at the west edge, where a short reach (120 units) made a
# cliff of 50 degrees at a river's mouth, and an exponential from the edge (600) still closed the valley's floor by 85 m in 300 units
cappy_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
cappy_WATER_STREAMS = 1

# verdun: the hills about a walled town on the Meuse, invented, 12 km across. Its painted city is built up in terraces,
# brushes of the BSP, and its land is coarser than cappy's, to leave room for them. Its terraces keep off the winch of a
# balloon that stands in the town
verdun_NAME = Verdun
verdun_SIZE = 12000
verdun_HALF = 6000
verdun_Z = 0 400
verdun_GROUND = --cell 120 --preset verdun --front-relief 3.55
verdun_BAND = -8 3
verdun_SETTLED = 1
verdun_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base -64 --sky-box 6000 \
	--water-margin 2 --water-river-depth 5
verdun_BUILDINGS = --city-density 0.1
# a road from each aerodrome's hangars to the nearest road, the layers roads-aerodromes and forest-aerodromes of verdun.xcf, but those
# of f1 and g3, which no road reaches without crossing the water or the front (terrainfu aerodromes says so)
verdun_AERODROMES = --preset verdun --wade f1
verdun_ROADS = --road-width 6 8
verdun_BRIDGES = 1
verdun_BRIDGES_ARGS = --also -4375 -3257
verdun_TERRACES = --cobbles --walls --models $(GAME)/models/mapobjects/streets/verdun --keep-out -1200 3000 20
# two railways, one for each team: the west line, in from the west edge toward the front, and the south-east one, in from the south edge. The
# ground of the Meuse's valley floor holds neither within the rule, so the made heightmap is cut and banked along both. The lines are the
# router's, moved sideways by up to 60 units to where the cutting and banking are least (`terrainfu railshift`, over the images made without
# grading): verdun-rails-survey.json, which the layer `rails` of verdun.xcf was drawn from
verdun_RAILS = 1
verdun_RAILS_ARGS = --village-spur 0
verdun_RAILS_SURVEY = verdun-rails-survey.json
verdun_RAILS_GRADE = 1
verdun_SKIN = 1
# the land past the map's edge: Cappy's ring, cut for Verdun's grid (--cell 188, its leaves halved once at the edge), with its valleys carried on
verdun_RING = --cell 188 --finest 94 --growth 2 --cap 4096 --tolerance 10 80 --grade 0.5 --sky-box 6000
verdun_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
# the Meuse and the rivers that are as wide as it: those that leave the map by its borders, round it from its north (terrainfu ring --help), go on as wide
# as they leave to the world's edge, along the headings they leave by (the land is noise: it has no valleys to follow, and --river-valleys ends a river at the
# head of one); the narrowest, a stream on the north border, dies into the land. Two pairs would cross: the east's stream, 4, runs into the river 3, 2.9 km out
# along it, and of the two that leave by the west, the lower, 6, runs into 5, 12 km out along it (they would cross at 19)
verdun_RING_RIVERS = --river-keep 1 2 3 5 6 --river-join 4 3 2900 --river-join 6 5 12000

# argonne: the real forest and the valleys about it, 18 km across, painted from the surveys that
# target/aces/docs/maps-argonne.txt credits. Its villages are the real ones, at their churches, and its towns' cores are
# the painted city
argonne_NAME = Argonne
argonne_SIZE = 18000
argonne_HALF = 9000
argonne_Z = 100 400
argonne_XCF = --heightmap-pixels 4096
argonne_FRONT = --pixels 4096
argonne_GROUND = --cell 120 --preset argonne --front-relief 3.55
argonne_BAND = -8 3
argonne_SETTLED = 1
argonne_AERODROMES = --preset argonne
argonne_ROADS = --road-width 6 8
argonne_BRIDGES = 1
argonne_RAILS = 1
argonne_RAILS_ARGS = --village-spur 0
argonne_SKIN = 1
# the land past the edge is invented, as Cappy's is: the map's edge heights carried on (--edge-carry) and dying away (--edge-reach)
argonne_RING = --cell 188 --finest 94 --growth 2 --cap 4096 --tolerance 10 80 --grade 0.5 --sky-box 6000
argonne_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
argonne_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base 36 --sky-box 6000 \
	--water-margin 2 --water-river-depth 5
argonne_BUILDINGS = --city-density 0.1 --village-radius 180 \
	--village -6264 -7302 --village -8925 -563 --village 2925 8513 --village 7449 854 --village 6845 7986 \
	--village -298 3096 --village 8350 -6480 --village -4815 -6294 --village 5778 -6827 --village 1255 3437 \
	--village -1924 5290 --village -675 6609 --village -1910 6892 --village 2339 422 --village -4215 -7516 \
	--village -5893 -3837 --village 3229 -6254 --village 166 -431 --village 7069 -8382 --village 2077 5439 \
	--village 1451 -4276 --village -3759 7744

# vosges: the real mountains and the plain of Alsace beneath them, 18 km across, from the surveys that
# target/aces/docs/maps-vosges.txt credits, as argonne is. Its summits need a higher box of sky
vosges_NAME = Vosges
vosges_SIZE = 18000
vosges_HALF = 9000
vosges_Z = 200 1450
vosges_XCF = --heightmap-pixels 4096
vosges_FRONT = --pixels 4096
vosges_GROUND = --cell 120 --preset vosges --front-relief 3.55
vosges_BAND = -8 3
vosges_DETAIL = 30
vosges_SETTLED = 1
# Nobody runs `make aerodromes-vosges` until all of Vosges' roads are laid again together (aerodromes, net, grounds and chart): with today's tools it moves the other fields' roads too, and does not lay the g2 link as it is painted. Branch vosges-link has the --link to use then.
vosges_AERODROMES = --preset vosges --link -4838 -6428 -4619 -6400 --link 5843 -1058 6037 -1008 --link 7297 -1106 7681 -1110 --link -5120 -4209 -5187 -4144
vosges_ROADS = --road-width 6 8
vosges_BRIDGES = 1
vosges_RAILS = 1
vosges_RAILS_ARGS = --village-spur 0
vosges_SKIN = 1
# the land past the edge is invented, as Cappy's is: the map's edge heights carried on (--edge-carry) and dying away (--edge-reach)
vosges_RING = --cell 188 --finest 94 --growth 2 --cap 4096 --tolerance 10 80 --grade 0.5 --sky-box 7000
vosges_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
vosges_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base 136 --sky-box 7000 \
	--water-margin 2 --water-river-depth 5
vosges_BUILDINGS = --city-density 0.1 --village-radius 180 \
	--village 7860 -1523 --village 8630 -475 --village 7998 -7294 --village 7756 8118 --village 8166 7598 \
	--village 4026 -513 --village 3612 -562 --village 4521 -427 --village -1688 14 --village -1798 -1074 \
	--village -5689 5130 --village -6852 5943 --village -7085 6884 --village -4984 7540 --village -7964 -6206 \
	--village -5551 -6485 --village -7211 -2049 --village -4962 -4313 --village -8798 7929 --village 6974 4083 \
	--village -1655 6580 --village 4705 7507 --village 6862 5262 --village 6198 6707 --village 5077 7869 \
	--village 1920 737 --village 3862 716 --village 3777 2394 --village -2428 -7052 --village 3334 -6781 \
	--village -680 -5782 --village 289 -4427 --village 1659 -5864 --village -3531 1839 --village -4061 3273 \
	--village -2741 -3607 --village -4300 -2757 --village -2044 -2263 --village -97 -715 --village -5127 -8806 \
	--village 6512 -7565 --village 2515 -2528
vosges_TERRACES = --cobbles --walls --models $(GAME)/models/mapobjects/streets/vosges
# Thann and Soultz. Cernay, which the war all but destroyed, is left as it is
vosges_TOWN = --at -1945 -272 --at 7630 7792

# flanders: the Ypres salient, 16 km across, from the surveys that target/aces/docs/maps-flanders.txt credits, with
# what has been built since 1918 painted out. The front is the salient as it stood from mid-1915 to mid-1917. Ypres
# and the villages near the lines are ruins, stood by a pass of their own, and the whole villages behind them are kept
# off a strip along the front, off Ypres and off the ruined villages
flanders_NAME = Flanders
flanders_SIZE = 16224
flanders_HALF = 8112
flanders_Z = 0 100
flanders_GROUND = --cell 184 --preset flanders --front-relief 3.55
flanders_SETTLED = 1
flanders_AERODROMES = --preset flanders
flanders_ROADS = --road-width 6 8 --road-main-over 0
flanders_BRIDGES = 1
flanders_RAILS = 1
flanders_RAILS_ARGS = --village-spur 0
flanders_SKIN = 1
# the land past the edge is invented, as Cappy's is: the map's edge heights carried on (--edge-carry) and dying away (--edge-reach)
flanders_RING = --cell 184 --finest 92 --growth 2 --cap 4096 --tolerance 10 80 --grade 0.5 --sky-box 6000
flanders_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
flanders_TERRAIN = --cell 184 --tolerance 4 --finest 23 --shore 12 --shore-width 6 --base -64 --sky-box 6000 \
	--water-margin 2
flanders_RUINS = --city $(IMAGES_DIR)/flanders-city.png --city-density 0.35 --village-density 0.9 --farm-density 0 --village 247 -2069 \
	--village -1233 -3493 --village -1338 445 --village -2464 -333 --village -2042 -1001 --village -5804 3374 \
	--village -2814 3561 --village 0 2559 --village 704 -222 --village 3322 847 --village -3383 -6151 \
	--village -4651 -5338 --village -1540 5373
flanders_BUILDINGS = --city-density 0 --village -8394 -1195 --village -8093 2265 --village -5843 115 \
	--village -7674 -4967 --village 1231 5930 --village 5670 3930 --village 4357 1181 --village 3945 -3447 \
	--village 2897 -5806 --village -134 -6641 --village 4169 7233 --village 6057 -1999 --keep-out -8048 8350 750 \
	--keep-out -7803 7682 750 --keep-out -7558 7014 750 --keep-out -7313 6346 750 --keep-out -6985 5752 750 \
	--keep-out -6658 5159 750 --keep-out -6331 4565 750 --keep-out -5944 3897 750 --keep-out -5558 3229 750 \
	--keep-out -4820 2895 750 --keep-out -4081 2560 750 --keep-out -3636 2152 750 --keep-out -3190 1744 750 \
	--keep-out -2745 1336 750 --keep-out -1936 1168 750 --keep-out -1126 1001 750 --keep-out -563 334 750 \
	--keep-out -0 -334 750 --keep-out 317 -1057 750 --keep-out 634 -1780 750 --keep-out 423 -2559 750 \
	--keep-out 211 -3337 750 --keep-out -176 -3894 750 --keep-out -564 -4450 750 --keep-out -1304 -4950 750 \
	--keep-out -2044 -5451 750 --keep-out -2784 -5839 750 --keep-out -3524 -6228 750 --keep-out -4159 -6673 750 \
	--keep-out -4794 -7117 750 --keep-out -5076 -7729 750 --keep-out -5359 -8341 750 --keep-out -3873 -1556 850 \
	--keep-out 247 -2069 350 --keep-out -1233 -3493 350 --keep-out -1338 445 350 --keep-out -2464 -333 350 \
	--keep-out -2042 -1001 350 --keep-out -5804 3374 350 --keep-out -2814 3561 350 --keep-out 0 2559 350 \
	--keep-out 704 -222 350 --keep-out 3322 847 350 --keep-out -3383 -6151 350 --keep-out -4651 -5338 350 \
	--keep-out -1540 5373 350

# st-mihiel: the salient as it stood on 11 September 1918, 18 km across, from the surveys that
# target/aces/docs/maps-st-mihiel.txt credits, as argonne is, with what has been made since 1918 painted out of the
# ground, the lake of Madine and the high-speed railway above all. St-Mihiel is its painted city, built up in terraces,
# as Verdun's is. The villages within about a kilometre of the front are ruins, and the whole ones are kept off a
# strip along it
st-mihiel_NAME = St-Mihiel
st-mihiel_SIZE = 18000
st-mihiel_HALF = 9000
st-mihiel_Z = 150 450
st-mihiel_XCF = --heightmap-pixels 4096
st-mihiel_FRONT = --pixels 4096
st-mihiel_GROUND = --cell 120 --preset st-mihiel --front-relief 3.55
st-mihiel_BAND = -6 3
st-mihiel_SETTLED = 1
st-mihiel_AERODROMES = --preset st-mihiel
st-mihiel_ROADS = --road-width 6 8
st-mihiel_BRIDGES = 1
st-mihiel_BRIDGES_ARGS = --also -7349 -6313
st-mihiel_RAILS = 1
st-mihiel_RAILS_ARGS = --village-spur 0
st-mihiel_SKIN = 1
# the land past the edge is invented, as Cappy's is: the map's edge heights carried on (--edge-carry) and dying away (--edge-reach)
st-mihiel_RING = --cell 188 --finest 94 --growth 2 --cap 4096 --tolerance 10 80 --grade 0.5 --sky-box 6000
st-mihiel_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
st-mihiel_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base 86 --sky-box 6000 \
	--water-margin 2 --water-river-depth 5
st-mihiel_RUINS = --village-radius 180 --village-density 0.9 --farm-density 0 --village -5733 3739 \
	--village -3829 5501 --village -5224 8563 --village -5738 -4573 --village 676 -6136 --village -6605 -4835 \
	--village 2969 -4427 --village 8319 -5013 --village -8439 -116
st-mihiel_BUILDINGS = --city-density 0.1 --village-radius 180 --village -8876 1730 --village -8281 3907 \
	--village -2750 5374 --village -1007 2484 --village -8566 6923 --village -759 7904 --village -582 -7507 \
	--village -3363 -8379 --village -6458 -2309 --village -6077 -2484 --village -7399 -6957 --village -7065 -1379 \
	--village 5445 7825 --village 6510 -2210 --village 1944 -4240 --village 2779 6133 --village 608 4149 \
	--village 2567 -422 --village 6605 -7399 --village 2228 -1470 --village 4870 2452 --village 3181 659 \
	--village -2680 3502 --village 715 837 --keep-out -3659 9732 750 --keep-out -3904 8898 750 \
	--keep-out -4148 8064 750 --keep-out -4393 7230 750 --keep-out -4760 6452 750 --keep-out -5126 5674 750 \
	--keep-out -5493 4896 750 --keep-out -5860 4118 750 --keep-out -6227 3340 750 --keep-out -6595 2599 750 \
	--keep-out -6962 1858 750 --keep-out -7329 1117 750 --keep-out -7697 376 750 --keep-out -8064 -364 750 \
	--keep-out -8431 -1105 750 --keep-out -8212 -1745 750 --keep-out -7993 -2385 750 --keep-out -7774 -3024 750 \
	--keep-out -7555 -3664 750 --keep-out -6767 -4026 750 --keep-out -5979 -4389 750 --keep-out -5191 -4751 750 \
	--keep-out -4402 -5113 750 --keep-out -3669 -5280 750 --keep-out -2935 -5447 750 --keep-out -2202 -5614 750 \
	--keep-out -1468 -5781 750 --keep-out -734 -5948 750 --keep-out -1 -6116 750 --keep-out 880 -5982 750 \
	--keep-out 1760 -5848 750 --keep-out 2641 -5714 750 --keep-out 3521 -5581 750 --keep-out 4401 -5447 750 \
	--keep-out 5135 -5424 750 --keep-out 5869 -5401 750 --keep-out 6602 -5378 750 --keep-out 7336 -5355 750 \
	--keep-out 8070 -5332 750 --keep-out 8803 -5145 750 --keep-out 9536 -4959 750 --keep-out -5733 3739 350 \
	--keep-out -3829 5501 350 --keep-out -5224 8563 350 --keep-out -5738 -4573 350 --keep-out 676 -6136 350 \
	--keep-out -6605 -4835 350 --keep-out 2969 -4427 350 --keep-out 8319 -5013 350 --keep-out -8439 -116 350
st-mihiel_TERRACES = --cobbles --walls --models $(GAME)/models/mapobjects/streets/st-mihiel
st-mihiel_TOWN = --at -6379 -2138

# grappa: Monte Grappa and the Piave as the front stood through 1918, 20 km across, from the surveys that
# target/aces/docs/maps-grappa.txt credits. Its ground is its own preset's, with snow above 1,150 m in spring, and
# its land is laid 12 m true rather than 6, for its mountains' brushes are many. The villages within 3 km of the front
# are ruins, and the whole ones are kept off a strip along it
grappa_NAME = Grappa
grappa_SIZE = 20000
grappa_HALF = 10000
grappa_Z = 0 2000
grappa_XCF = --heightmap-pixels 4096
grappa_FRONT = --pixels 4096
grappa_GROUND = --cell 188 --preset grappa --snowline 1150 --front-relief 3.55
grappa_BAND = -8 3
grappa_DETAIL = 15
grappa_SETTLED = 1
grappa_AERODROMES = --preset grappa --steep-wall 25 --cross 6633 2382 6045 1509
grappa_ROADS = --road-width 6 8
grappa_BRIDGES = 1
grappa_TERRAIN = --cell 188 --tolerance 12 --finest 31 --shore 31 --shore-width 6 --base -64 --sky-box 7000 \
	--water-margin 2 --water-river-depth 5
# the ring (#1368): the land past Grappa's edge is TINITALY's, as the map's is (grappa-survey.png: the 64 km of the world, cut and turned as the map's
# own heightmap was, at 16 m a pixel), so that its ridges and valleys go on through the edge as they run; the offset between the survey and the map's own
# heightmap (an airfield levelled, the Lake of Corlo painted out) dies away over 400 m. Its range is wider than the global -500 to 1500, so that no peak
# is cut off: the survey's highest land in the world is 2,843 m
# the river that leaves by the north edge (0 and 1: two channels of one) and the one by the east (3) go on past the map's edge at the width they leave it, as
# London's Thames does, and do not taper to a point a few km out in a field; the streams (2, 4, 5) taper as they did. All of them run along their valley
# floors, over the survey: the Piave's up its valley towards Belluno and down it round the Montello, and never over a hill
grappa_RING = --cell 188 --finest 124 --growth 2 --cap 4096 --tolerance 12 20 --grade 0.5 --sky-box 7000
grappa_RING_SURVEY = grappa-survey.png
grappa_RING_HEIGHTS = --survey $(grappa_RING_SURVEY) --survey-z-range 0 3000 --survey-smooth 30 --reach 400 --smooth 1500
grappa_RING_RIVERS = --river-keep 0 1 3 --river-valleys
# its woods are the map's own rule: ESA WorldCover's tree cover (grappa-trees.png, cut as the survey is), thinned from 1,200 m and gone by 1,550 m as the map's
# are, and not eased in from the edge, for they are real woods on both sides of it
grappa_RING_WOODS = grappa-trees.png
grappa_RING_WORLD = --woods-map $(grappa_RING_WOODS) --woods-thin 1200 1550 --ease 0
grappa_RING_Z = -100 2900
# the land is lost in the haze farther off, so that the mountains show, and the clouds ride above Grappa
grappa_KEYS = --key fog_horizon "8192 24576" --key cloud_base 2300 --key cloud_top 3200
grappa_RUINS = --village-radius 180 --village-density 0.9 --farm-density 0 --village 2002 -786 --village 2284 3754 \
	--village 9179 -1013 --village 5625 278 --village 4248 2644
grappa_BUILDINGS = --city-density 0.1 --village-radius 180 --village -5356 -6879 --village 974 -4575 --village -2563 -5325 \
	--village 3930 -4546 --village -917 -5304 --village 843 -2726 --village -7293 -7665 --village 8859 -5866 \
	--village 4158 4978 --village 5477 5036 --village -331 -9608 --village 3823 -8087 --village -1662 -3709 \
	--village -4131 -6792 --village 4871 8039 --keep-out -10262 2065 450 --keep-out -9637 2381 450 \
	--keep-out -9013 2697 450 --keep-out -8985 2711 450 --keep-out -8344 2430 450 --keep-out -7703 2148 450 \
	--keep-out -7062 1867 450 --keep-out -6577 1654 450 --keep-out -5905 1851 450 --keep-out -5233 2047 450 \
	--keep-out -4561 2244 450 --keep-out -3890 2440 450 --keep-out -3218 2637 450 --keep-out -3070 2680 450 \
	--keep-out -2376 2589 450 --keep-out -1682 2497 450 --keep-out -988 2406 450 --keep-out -870 2390 450 \
	--keep-out -230 2107 450 --keep-out 410 1823 450 --keep-out 1050 1540 450 --keep-out 1299 1430 450 \
	--keep-out 1968 1225 450 --keep-out 2637 1019 450 --keep-out 3307 814 450 --keep-out 3976 608 450 \
	--keep-out 4244 526 450 --keep-out 4933 402 450 --keep-out 5622 278 450 --keep-out 6311 154 450 \
	--keep-out 6453 128 450 --keep-out 7093 -154 450 --keep-out 7734 -437 450 --keep-out 8374 -719 450 \
	--keep-out 8625 -830 450 --keep-out 9287 -1056 450 --keep-out 9950 -1283 450 --keep-out 2002 -786 350 \
	--keep-out 2284 3754 350 --keep-out 9179 -1013 350 --keep-out 5625 278 350 --keep-out 4248 2644 350

# the manifest of the ruins alone, which a map's _RUINS pass stands
RUINS = $(IMAGES_DIR)/ruins.json

$(RUINS): $(BUILDINGS)
	@mkdir -p $(@D)
	$(PYTHON) -c 'import json, sys; m = json.load(open(sys.argv[1])); \
		m["buildings"] = [b for b in m["buildings"] if b["category"] == "ruin"]; json.dump(m, open(sys.argv[2], "w"))' $< $@

$(TERRACE_TEXTURE): $(TOOLS)/terracefu.py
	@mkdir -p $(@D)
	$(TERRACEFU) --paint $@

$(RAILS_TEXTURE): $(TOOLS)/skinfu.py
	@mkdir -p $(@D)
	$(SKINFU) --paint $(@D)

# london: the city by night as a Zeppelin found it, 18 km from Hampstead to the Royal Docks, painted from the survey
# that target/aces/docs/maps-london.txt credits
london_NAME = London
london_SIZE = 18000
london_HALF = 9000
london_Z = -20 180
london_XCF = --heightmap-pixels 4096
london_FRONT = --pixels 4096
london_GROUND = --cell 120 --preset london
# the survey's main roads, railways and open greens, which scripts/aces/london_survey.py draws from the data that
# target/aces/docs/maps-london.txt credits
london_SURVEY = london-survey.png
london_TERRAIN = --cell 281 --tolerance 12 --finest 70 --shore 46 --shore-width 6 --base -64 --sky-box 6000 \
	--water-margin 1 --water-river-depth 3
# its river is paler than the other maps', to catch the moon, which the raiders steered by
london_WATER = aces/water-london
# its blocks are solid but not drawn: the client game draws London's terraces where londonfu's list says. A block is a convex hull
# of its pixels, and a street that bends round one lies in it, an invisible wall for a pilot and a lorry. None stands within a lane
# of the roads that vehicles drive, nor of the streets painted 6 units or more from their middle to their edges: 4 of a main road's
# middle, 3 of a side road's. Not of every street, for London has 4,100 km of them: quemap's planes and a pk3's 100 MB run out
# at a third of that. The roads file is the committed one, and not a prerequisite, which would be a cycle: `make roads` reads this
# map's ground (--map), and the blocks stand on none of it. Make the map again after the roads change.
london_BLOCKS = --heights 8 13 --bridges --landmarks london-landmarks.json --hide -9000 -9000 9000 9000 \
	--along $(GAME)/scenarios/london/_roads.ent --streets 6
london_HOUSES = --models $(GAME)/models/mapobjects/london
# the four fields on the ground, f1 to f4, have a road each to the nearest street, the layer roads-aerodromes of london.xcf (`make
# aerodromes-london`); the Zeppelins' stations g1 to g4, 3500 units up over Essex, have no ground and no hangars. The terrain map's
# streets are the city's every street, and the ground narrows none of them: london_ROADS is not set
london_BOXES = 1
london_AERODROMES = --preset london --only f1 f2 f3 f4
# two railways, King's Cross north and London Bridge south-east, taken whole from the survey (scripts/aces/vehicles/london-rails.json), and moved sideways
# no more than 10 units where the city is painted and no more than 60 in the open (`terrainfu railshift --city`), to where their cuttings and banks are
# least; london-rails-survey.json says where. The layer `rails` of london.xcf is drawn from it, and the made heightmap is cut and banked along it
london_RAILS = 1
london_RAILS_ARGS = --village-spur 0
london_RAILS_SURVEY = london-rails-survey.json
london_RAILS_GRADE = 1
london_SKIN = 1
# the land past the city's edge: Cappy's ring, cut for the city's own grid (--cell 281, its leaves halved once at the edge) and with its valleys carried on
london_RING = --cell 281 --finest 140 --growth 2 --cap 4096 --tolerance 10 80 --sky-box 6000
london_RING_HEIGHTS = --edge-reach 500 --edge-carry 300
# The Thames is a great river: the ring keeps it as wide as it leaves the map and widens it to the world's edge, and the dock beside it, which the map's
# painting runs off its east edge, bends into it 5000 units out and ends there. The numbers are the order in which the rivers leave the map, round it from
# its north border and each from its north to its south (terrainfu ring --help): the five along the north border are the Lea's reservoirs, which go on
# 1200 units past the edge and end in an oval, 5 to 7 the canal, the dock and the Thames on the east, and 8 the Thames' way in on the west
london_RING_RIVERS = --river-keep 7 8 --river-widen 7 1.6 --river-join 6 7 5000 --river-lake 0 1 2 3 4 --lake-length 1200

$(ROOFS_TEXTURE): $(TOOLS)/blockfu.py
	@mkdir -p $(@D)
	$(BLOCKFU) --paint $@

# The rules for one map, $(1).
#
# One export makes its four images: the heightmap stands for them all, and is the oldest.
#
# The buildings' stand-ins come last in the .map, after the passes that find the ground, which would take one for
# ground: a brush of each building's shape and colours, which aircraft strike and the BSP draws at any distance. Every
# map's are coloured from the one atlas. _tb_def points TrenchBroom at aces' own entity definitions, from the map's own
# directory.
#
# The client game plants the trees by charts/<map>/terrain.png, the painted terrain map with the woods that the front
# has shelled cleared, and grows the grass by grass.png: the fields, which are what that leaves once its roads,
# villages, woods and rivers are taken, and no man's land. It draws the map from chart.jpg, a trench map of the painted
# land, its front and the buildings that the generated .map stands, and draws the names and marks over it, live.
#
# The game tells whose ground an aircraft has come down on by teams.dat: 512 squares a side over the terrain, a byte to
# each and nothing else, 0 in no man's land, 1 on team 1's ground and 2 on team 2's. The front, as it is painted, cuts
# the map in two, and the aerodromes of its sortie, which has them all, say whose each part is.
# $(IMAGES_DIR)/<map>-teams.jpg shows it over the chart, team 1's ground blue and team 2's red.
#
# A ground's normal map is a JPEG, which holds no height: parallax on the ground, which a PNG would give, looked wrong
# over terrain this coarse
define MAP_RULES

# the widths that a map's roads are painted and written to the roads' corners, if the map sets _ROADS; its aerodromes' roads are side
# roads, which are what its terrain map has and the houses image has not
ROAD_WIDTHS_$(1) = $($(1)_ROADS) $(if $($(1)_ROADS),$(if $($(1)_AERODROMES),--main-roads $(IMAGES_DIR)/$(1)-houses.png))

# the railway's lines, if the map has them and they are laid: every pass that draws or keeps off them takes them, and is made again
# when they change
RAILS_FILE_$(1) = $(wildcard $(GAME)/scenarios/$(1)/_rails.ent)
RAILS_$(1) = $(if $($(1)_RAILS),$$(if $$(RAILS_FILE_$(1)),--rails $$(RAILS_FILE_$(1))))
RAILS_DEPENDS_$(1) = $(if $($(1)_RAILS),$$(RAILS_FILE_$(1)))
# its skin: the lines laid, and the roads that cross them
ROADS_FILE_$(1) = $(wildcard $(GAME)/scenarios/$(1)/_roads.ent)
SKIN_$(1) = $(if $($(1)_SKIN),--lines $$(RAILS_FILE_$(1)) $$(if $$(ROADS_FILE_$(1)),--roads $$(ROADS_FILE_$(1))) --models $(GAME)/models/mapobjects/rails/$(1))
# the earthworks of a graded railway, which need the track: a map that sets the switch and has no `_rails.ent` stops, as it should
GRADE_$(1) = $(if $($(1)_RAILS_GRADE),--grade-rails --z-range $($(1)_Z))
RAIL_BRUSHES_$(1) = $(if $($(1)_RAILS_GRADE),--rail-footprint $(IMAGES_DIR)/$(1)-grade.png $($(1)_RAIL_BRUSHES))
# nothing stands on the earthworks of a graded railway, nor beside them
RAIL_STANDS_$(1) = $(if $($(1)_RAILS_GRADE),--rail-footprint $(IMAGES_DIR)/$(1)-grade.png)

$(1): $(MAPS_DIR)/$(1).map $(GAME)/charts/$(1)/terrain.png $(GAME)/charts/$(1)/grass.png $(GAME)/charts/$(1)/chart.jpg \
	$(if $($(1)_BLOCKS),$(ROOFS_TEXTURE) $(TERRACE_TEXTURE),$(GAME)/charts/$(1)/teams.dat) \
	$(SEASONS:%=$(GAME)/textures/$(1)/ground-%.jpg) $(if $($(1)_TERRACES),$(TERRACE_TEXTURE)) $(if $($(1)_SKIN),$(RAILS_TEXTURE)) $$(RING_TEXTURES_$(1))

$(IMAGES_DIR)/$(1)-heightmap.png: $(1).xcf $(TOOLS)/terrainfu/xcf.py $$(RAILS_DEPENDS_$(1))
	@mkdir -p $$(@D)
	$$(TERRAINFU) xcf $$< $$(@D) --size $$($(1)_SIZE) $$($(1)_XCF) $$(RAILS_$(1)) $$(GRADE_$(1))
	@touch $$@
	@touch $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png $(IMAGES_DIR)/$(1)-front.png \
	$(if $($(1)_AERODROMES),$(IMAGES_DIR)/$(1)-houses.png) $(if $($(1)_RAILS_GRADE),$(IMAGES_DIR)/$(1)-grade.png)

$(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png $(IMAGES_DIR)/$(1)-front.png \
	$(if $($(1)_AERODROMES),$(IMAGES_DIR)/$(1)-houses.png) $(if $($(1)_RAILS_GRADE),$(IMAGES_DIR)/$(1)-grade.png): $(IMAGES_DIR)/$(1)-heightmap.png ;

$(IMAGES_DIR)/$(1)-town.png: $(IMAGES_DIR)/$(1)-city.png $(TOOLS)/terrainfu/town.py
	$$(TERRAINFU) town $$< $$@ --size $$($(1)_SIZE) $$($(1)_SIZE) $$($(1)_TOWN)

$(MAPS_DIR)/$(1).map: $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png $(IMAGES_DIR)/$(1)-city.png \
		$(BUILDINGS) $(if $($(1)_RUINS),$(RUINS)) $(GAME)/scenarios/$(1)/sortie-template.ent $(MAP_DEPENDS) $$(RAILS_DEPENDS_$(1)) \
		$(if $($(1)_TERRACES),$(TOOLS)/terracefu.py) $(if $($(1)_BLOCKS),$(TOOLS)/blockfu.py $(wildcard $(1)-landmarks.json)) \
		$(if $($(1)_HOUSES),$(TOOLS)/londonfu.py $(TOOLS)/terracefu.py) \
		$(if $($(1)_SKIN),$(TOOLS)/skinfu.py $(TOOLS)/terracefu.py) \
		$(if $($(1)_TOWN),$(IMAGES_DIR)/$(1)-town.png) $(if $($(1)_BRIDGES),$(1)-bridges.json $(TOOLS)/bridgefu.py $(TOOLS)/terrainfu/bridges.py) \
		$$(RING_DEPENDS_$(1))
	@mkdir -p $$(@D) $(GAME)/charts/$(1)
	set -o pipefail; \
	$$(TERRAINFU) brushes $$< --size $$($(1)_SIZE) $$($(1)_SIZE) --z-range $$($(1)_Z) $$($(1)_TERRAIN) $$(RAIL_BRUSHES_$(1)) \
	--texture $(1)/ground --texture-span $$(GROUND_PIXELS) $$(GROUND_PIXELS) \
	--water $(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png --water-texture $$(or $$($(1)_WATER),aces/water) $$(if $$($(1)_WATER_STREAMS),--water-streams) \
	--key _tb_textures "textures/$(1);textures/aces;textures/common;textures/quake2" \
	--key _tb_def "external:../scripts/Aces.fgd" --key message "$$($(1)_NAME)" --key games aces --key sky miramar \
	--key ambient 0.05 --key fog_edge 900 --key fog_horizon "4096 8192" --key trace_epsilon 0.01 --key voxels 0 \
	--key chart_bounds "-$$($(1)_HALF) -$$($(1)_HALF) $$($(1)_HALF) $$($(1)_HALF)" $$($(1)_KEYS) \
	$(if $($(1)_RUINS),| $$(SCENERYFU) --buildings $$(RUINS) --terrain $$(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png --fields $$(GAME)/scenarios/$(1)/sortie-template.ent --max-slope 15 --margin 50 --seed 7 $$($(1)_RUINS) $$(RAILS_$(1))) \
	$(if $($(1)_BLOCKS),| $$(BLOCKFU) --terrain $(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png --city $(IMAGES_DIR)/$(1)-city.png $$($(1)_BLOCKS) $$(RAILS_$(1)),\
	| $$(SCENERYFU) --buildings $(BUILDINGS) --terrain $(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png --city $(IMAGES_DIR)/$(1)-city.png \
	--fields $(GAME)/scenarios/$(1)/sortie-template.ent \
	--max-slope 15 --margin 50 --yard-density 0.25 --weight shed 0.5 1 --seed 6 $$($(1)_BUILDINGS) $$(RAILS_$(1)) $$(RAIL_STANDS_$(1))) \
	$(if $($(1)_HOUSES),| $$(LONDONFU) --terrain $(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png --city $(IMAGES_DIR)/$(1)-city.png --list $(GAME)/charts/$(1)/terraces.dat $$($(1)_HOUSES) $$(RAILS_$(1))) \
	$(if $($(1)_TERRACES),| $$(TERRACEFU) --buildings $(BUILDINGS) --terrain $(IMAGES_DIR)/$(1)-$(if $($(1)_AERODROMES),houses,terrain).png --city $(IMAGES_DIR)/$(1)-$(if $($(1)_TOWN),town,city).png --fields $(GAME)/scenarios/$(1)/sortie-template.ent --trees $(GAME)/charts/$(1)/trees.png $$($(1)_TERRACES)) \
	$(if $($(1)_BRIDGES),| $$(BRIDGEFU) --bridges $(1)-bridges.json) \
	$(if $($(1)_SKIN),| $$(SKINFU) $$(SKIN_$(1))) \
	| $$(STANDINFU) --buildings $(BUILDINGS) --atlas $(IMAGES_DIR)/$(1)-standin.png $$(or $$(RING_PIPE_$(1)),-o $$@)
	@cmp -s $(IMAGES_DIR)/$(1)-standin.png $(STANDIN_ATLAS) || cp $(IMAGES_DIR)/$(1)-standin.png $(STANDIN_ATLAS)

$(GAME)/charts/$(1)/terrain.png: $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-front.png $(TOOLS)/terrainfu/front.py
	@mkdir -p $$(@D)
	$$(TERRAINFU) front $(IMAGES_DIR)/$(1)-front-again.png --size $$($(1)_SIZE) $$($(1)_FRONT) \
	--mask $(IMAGES_DIR)/$(1)-front.png --terrain $$< --clear-woods $$@
	@rm -f $(IMAGES_DIR)/$(1)-front-again.png

$(GAME)/charts/$(1)/grass.png: $(GAME)/charts/$(1)/terrain.png $(IMAGES_DIR)/$(1)-front.png $(TOOLS)/terrainfu/mask.py $$(RAILS_DEPENDS_$(1)) \
		$(if $($(1)_TERRACES)$($(1)_BLOCKS),$(IMAGES_DIR)/$(1)-$(if $($(1)_TOWN),town,city).png)
	$$(TERRAINFU) mask $$< $$@ --front $(IMAGES_DIR)/$(1)-front.png $(if $($(1)_TERRACES)$($(1)_BLOCKS),--city $(IMAGES_DIR)/$(1)-$(if $($(1)_TOWN),town,city).png) \
	$$(if $$(RAILS_$(1)),$$(RAILS_$(1)) --size $$($(1)_SIZE))

$(GAME)/charts/$(1)/chart.jpg: $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-front.png \
		$(MAPS_DIR)/$(1).map $(BUILDINGS) $(CHART_DEPENDS) $$(RAILS_DEPENDS_$(1))
	@mkdir -p $$(@D)
	$$(TERRAINFU) chart $$< $$@ --size $$($(1)_SIZE) $$($(1)_SIZE) --z-range $$($(1)_Z) \
	--terrain $(IMAGES_DIR)/$(1)-terrain.png --front $(IMAGES_DIR)/$(1)-front.png --map $(MAPS_DIR)/$(1).map \
	--buildings $(BUILDINGS) --pixels $$(CHART_PIXELS) $$(RAILS_$(1))

$(GAME)/charts/$(1)/teams.dat: $(IMAGES_DIR)/$(1)-front.png $(GAME)/scenarios/$(1)/sortie-template.ent $(GAME)/charts/$(1)/chart.jpg \
		$(TOOLS)/terrainfu/teams.py
	$$(TERRAINFU) teams $$< $$@ --size $$($(1)_SIZE) --scenario $(GAME)/scenarios/$(1)/sortie-template.ent \
	--chart $(GAME)/charts/$(1)/chart.jpg --picture $(IMAGES_DIR)/$(1)-teams.jpg

$(SEASONS:%=$(GAME)/textures/$(1)/ground-%.jpg): $(GAME)/textures/$(1)/ground-%.jpg: $(IMAGES_DIR)/$(1)-heightmap.png \
		$(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png $(IMAGES_DIR)/$(1)-front.png $(GROUND_DEPENDS) $$(RAILS_DEPENDS_$(1)) \
		$(if $($(1)_TOWN),$(IMAGES_DIR)/$(1)-town.png) $(if $($(1)_SETTLED),$(MAPS_DIR)/$(1).map) \
		$(if $($(1)_SURVEY),$($(1)_SURVEY) $(MAPS_DIR)/$(1).map $(TOOLS)/terrainfu/london.py) $$(if $$(RING_PIPE_$(1)),$(TOOLS)/terrainfu/ringedge.py $(GAME)/charts/$(1)/vegetation.png)
	@mkdir -p $$(@D)
	$$(TERRAINFU) ground $$< $$@ --size $$($(1)_SIZE) $$($(1)_SIZE) --z-range $$($(1)_Z) $$($(1)_GROUND) --season $$* \
	--terrain $(IMAGES_DIR)/$(1)-terrain.png --front $(IMAGES_DIR)/$(1)-front.png --city $(IMAGES_DIR)/$(1)-city.png \
	--pixels $$(GROUND_PIXELS) \
	--specularmap $$(@:.jpg=_spec.jpg) $$(if $$(filter summer,$$*),$$(call SUMMER,$(1))) \
	$(if $($(1)_TERRACES),--gardens $(if $($(1)_TOWN),$(IMAGES_DIR)/$(1)-town.png)) \
	$(if $($(1)_SURVEY),--survey $($(1)_SURVEY) --houses $(GAME)/charts/$(1)/terraces.dat) \
	$(if $($(1)_SETTLED),--map $(MAPS_DIR)/$(1).map --buildings $(BUILDINGS) \
	--keep-off $(GAME)/scenarios/$(1)/_aerodromes.ent $(GAME)/scenarios/$(1)/_guns.ent) \
	$$(ROAD_WIDTHS_$(1)) $$(RAILS_$(1)) \
	$$(if $$(RING_PIPE_$(1)),--edge-ring-size $(RING_SIZE) --edge-ring-pixels $(RING_PIXELS) --edge-ease $(RING_EASE) --edge-soften $(RING_SOFTEN) --treeline $(GAME)/charts/$(1)/vegetation.png --treeline-margin $(TREELINE_MARGIN))

$(GAME)/scenarios/$(1)/_roads.ent: $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-terrain.png $(VEHICLES)/$(1).json \
		$(MAPS_DIR)/$(1).map $(TOOLS)/terrainfu/roadnet.py $(TOOLS)/terrainfu/ground.py $(if $($(1)_BRIDGES),$(1)-bridges.json) \
		$(if $($(1)_BOXES),$(wildcard $(1)-landmarks.json)) $(if $($(1)_RAILS_GRADE),$$(RAILS_DEPENDS_$(1)))
	$$(TERRAINFU) roadnet $(IMAGES_DIR)/$(1)-terrain.png $$@ --hubs $(VEHICLES)/$(1).json --size $$($(1)_SIZE) \
	--heights $$< --z-range $$($(1)_Z) --map $(MAPS_DIR)/$(1).map $$(if $$($(1)_BOXES),$(if $(wildcard $(1)-landmarks.json),--landmarks $(1)-landmarks.json),--buildings $(BUILDINGS)) $$(ROAD_WIDTHS_$(1)) $(if $($(1)_RAILS_GRADE),$$(RAILS_$(1))) \
	$(if $($(1)_BRIDGES),--bridges $(1)-bridges.json)

check-roads-$(1): $(GAME)/scenarios/$(1)/_roads.ent
	$$(PYTHON) $(TOOLS)/check_roads.py $$< $(IMAGES_DIR)/$(1)-terrain.png --size $$($(1)_SIZE) --hubs $(VEHICLES)/$(1).json \
	--heights $(IMAGES_DIR)/$(1)-heightmap.png --z-range $$($(1)_Z) --map $(MAPS_DIR)/$(1).map

endef

# What a ring is made from, for each map in RING_MAPS: its heights (`terrainfu ring-heights`), the world's heightmap, terrain map and front
# (`ring-world`: the map's laid in the middle of the world, and the rivers, roads and front that leave it carried on), the ground painted from
# them in each season, and the .map's last stage, which the map's rule reads as RING_PIPE_<map>. A texel of the ring's world is 8 units, which
# no trench or coil of wire can fill: the painter lays the earth and the craters that a texel can hold (--front-coarse). The fields are drawn at
# the map's own size (--fields-size), so that they line up across its edge. A ring has no water brushes: what water there is, is painted. The
# worldspawn's shadow_bounds is the painted map, as chart_bounds is: beyond it the sun's shadows fade out
define RING_RULES

RING_PIPE_$(1) = | $$(TERRAINFU) ring --heightmap $(IMAGES_DIR)/$(1)-heightmap.png --size $($(1)_SIZE) --z-range $($(1)_Z) $($(1)_RING) $($(1)_RING_RIVERS) \
	--ring $(IMAGES_DIR)/$(1)-ring.png --ring-size $(RING_SIZE) --ring-z-range $(or $($(1)_RING_Z),$(RING_Z)) --terrain $(IMAGES_DIR)/$(1)-terrain.png \
	--texture $(1)/ring --texture-span $(RING_PIXELS) $(RING_PIXELS) --key fog_edge 0 --key fog_horizon "8192 30000" \
	--key shadow_bounds "-$($(1)_HALF) -$($(1)_HALF) $($(1)_HALF) $($(1)_HALF)" -o $$@
RING_DEPENDS_$(1) = $(IMAGES_DIR)/$(1)-ring.png $(IMAGES_DIR)/$(1)-terrain.png $(TOOLS)/terrainfu/ring.py $(TOOLS)/terrainfu/ringlines.py $(TOOLS)/terrainfu/ringvalleys.py
RING_TEXTURES_$(1) = $(SEASONS:%=$(GAME)/textures/$(1)/ring-%.jpg)

$(IMAGES_DIR)/$(1)-ring.png: $(IMAGES_DIR)/$(1)-heightmap.png $(TOOLS)/terrainfu/ringheights.py $($(1)_RING_SURVEY) Makefile
	$$(TERRAINFU) ring-heights $$@ --heightmap $$< --size $($(1)_SIZE) --z-range $($(1)_Z) --ring-size $(RING_SIZE) --ring-z-range $(or $($(1)_RING_Z),$(RING_Z)) \
	--pixels $(RING_PIXELS) $($(1)_RING_HEIGHTS)

$(IMAGES_DIR)/$(1)-world-terrain.png $(IMAGES_DIR)/$(1)-world-front.png: $(IMAGES_DIR)/$(1)-world-heightmap.png ;

$(IMAGES_DIR)/$(1)-world-heightmap.png: $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-front.png \
		$(IMAGES_DIR)/$(1)-ring.png $(TOOLS)/terrainfu/ringworld.py $(TOOLS)/terrainfu/ringlines.py $(TOOLS)/terrainfu/ringvalleys.py $($(1)_RING_WOODS)
	$$(TERRAINFU) ring-world $$@ $(IMAGES_DIR)/$(1)-world-terrain.png --heightmap $$< --terrain $(IMAGES_DIR)/$(1)-terrain.png \
	--ring $(IMAGES_DIR)/$(1)-ring.png --size $($(1)_SIZE) --z-range $($(1)_Z) --ring-size $(RING_SIZE) --ring-z-range $(or $($(1)_RING_Z),$(RING_Z)) \
	$($(1)_RING_RIVERS) $($(1)_RING_WORLD) --front $(IMAGES_DIR)/$(1)-front.png --front-out $(IMAGES_DIR)/$(1)-world-front.png
	@touch $(IMAGES_DIR)/$(1)-world-terrain.png $(IMAGES_DIR)/$(1)-world-front.png

$(SEASONS:%=$(GAME)/textures/$(1)/ring-%.jpg): $(GAME)/textures/$(1)/ring-%.jpg: $(IMAGES_DIR)/$(1)-world-heightmap.png \
		$(IMAGES_DIR)/$(1)-world-terrain.png $(IMAGES_DIR)/$(1)-world-front.png $(GROUND_DEPENDS) $(GAME)/textures/$(1)/ground-%.jpg \
		$(TOOLS)/terrainfu/ringedge.py $(GAME)/charts/$(1)/vegetation.png
	@mkdir -p $$(@D)
	$$(TERRAINFU) ground $$< $$@ --size $(RING_SIZE) $(RING_SIZE) --z-range $(or $($(1)_RING_Z),$(RING_Z)) $($(1)_GROUND) --season $$* \
	--terrain $(IMAGES_DIR)/$(1)-world-terrain.png --front $(IMAGES_DIR)/$(1)-world-front.png --front-coarse \
	--fields-size $($(1)_SIZE) $($(1)_SIZE) --pixels $(RING_PIXELS) $($(1)_ROADS) --specularmap $$(@:.jpg=_spec.jpg) \
	--edge-map $(GAME)/textures/$(1)/ground-$$*.jpg --edge-ease $(RING_EASE) \
	--treeline $(GAME)/charts/$(1)/vegetation.png --treeline-margin $(TREELINE_MARGIN)

$(GAME)/charts/$(1)/vegetation.png: $(IMAGES_DIR)/$(1)-world-terrain.png $(IMAGES_DIR)/$(1)-world-front.png $(GAME)/charts/$(1)/terrain.png \
		$$(RAILS_DEPENDS_$(1)) $(TOOLS)/terrainfu/treeline.py $(TOOLS)/terrainfu/rails.py $(TOOLS)/terrainfu/ringheights.py
	@mkdir -p $$(@D)
	$$(TERRAINFU) treeline $$< $$@ --world-size $(RING_SIZE) --size $($(1)_SIZE) --terrain $(GAME)/charts/$(1)/terrain.png \
	--margin $(TREELINE_MARGIN) --front $(IMAGES_DIR)/$(1)-world-front.png $$(RAILS_$(1))

endef

# the ring's variables first: a map's rules read them in their prerequisites
$(foreach map,$(filter $(MAPS),$(RING_MAPS)),$(eval $(call RING_RULES,$(map))))
$(foreach map,$(MAPS),$(eval $(call MAP_RULES,$(map))))

# `make aerodromes-<map>` lays the roads to a map's aerodromes into its .xcf, for each map that sets <map>_AERODROMES
define AERODROMES_RULES
aerodromes-$(1): $(1).xcf $(MAPS_DIR)/$(1).map $(GAME)/scenarios/$(1)/_aerodromes.ent
	$$(TERRAINFU) aerodromes $$< $$< --size $$($(1)_SIZE) --z-range $$($(1)_Z) $$($(1)_AERODROMES) --aerodromes $(GAME)/scenarios/$(1)/_aerodromes.ent \
	--map $(MAPS_DIR)/$(1).map --buildings $(BUILDINGS) \
	--keep-off $(wildcard $(GAME)/scenarios/$(1)/_guns.ent $(GAME)/scenarios/$(1)/_nests.ent)

.PHONY: aerodromes-$(1)
endef

$(foreach map,$(MAPS),$(if $($(map)_AERODROMES),$(eval $(call AERODROMES_RULES,$(map)))))

# `make bridges-<map>` lists the decks that carry a map's roads over its rivers, from its terrain map and its hubs, into <map>-bridges.json,
# for each map that sets <map>_BRIDGES: a river up to 210 units of water, on a hub's route or no wider than 40 with the road gone on beyond
define BRIDGES_RULES
bridges-$(1): $(IMAGES_DIR)/$(1)-terrain.png $(VEHICLES)/$(1).json
	$$(TERRAINFU) bridges $$< $(1)-bridges.json --hubs $(VEHICLES)/$(1).json --size $$($(1)_SIZE) $$(ROAD_WIDTHS_$(1)) $$($(1)_BRIDGES_ARGS)

.PHONY: bridges-$(1)
endef

$(foreach map,$(MAPS),$(if $($(map)_BRIDGES),$(eval $(call BRIDGES_RULES,$(map)))))

# `make rails-<map>` lays the railways of each map that sets <map>_RAILS: `terrainfu railnet` finds the flattest line within each one's
# corridor of the points in scripts/aces/vehicles/<map>-rails.json, over the map's images, and writes scenarios/<map>/_rails.ent, which is
# committed with the roads' and is not made by any other rule; `terrainfu raillayer` then draws the lines as the layer `rails` of the
# .xcf, which the xcf's images do not take, and the .xcf is newer than they are, which are made again, with the woods cleared under the track
define RAILS_RULES
rails-$(1): $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-front.png $(VEHICLES)/$(1)-rails.json \
		$(GAME)/scenarios/$(1)/_aerodromes.ent
	$$(TERRAINFU) railnet $(1) --points $(VEHICLES)/$(1)-rails.json --images $(IMAGES_DIR) --size $$($(1)_SIZE) --z-range $$($(1)_Z) \
	--aerodromes $(GAME)/scenarios/$(1)/_aerodromes.ent --keep-off $(wildcard $(GAME)/scenarios/$(1)/_guns.ent $(GAME)/scenarios/$(1)/_nests.ent) \
	$$($(1)_RAILS_ARGS) $$(if $$(wildcard $(IMAGES_DIR)/$(1)-rails.png),--drawn $(IMAGES_DIR)/$(1)-rails.png,$(if $($(1)_RAILS_SURVEY),--drawn $($(1)_RAILS_SURVEY))) \
	$(if $($(1)_RAILS_GRADE),--graded) --ent $(GAME)/scenarios/$(1)/_rails.ent
	$$(if $$(wildcard $(IMAGES_DIR)/$(1)-rails.png),,$$(TERRAINFU) raillayer $(1).xcf $(1).xcf --rails $(GAME)/scenarios/$(1)/_rails.ent --size $$($(1)_SIZE) --like $(IMAGES_DIR)/$(1)-terrain.png)

# `make check-rails-<map>` reads the track back against the layer `rails` that it was laid from, and fails where they lie apart: a line that is
# painted in the layer and not laid, or laid and not painted, or a layer that has changed since it was laid
check-rails-$(1): $(IMAGES_DIR)/$(1)-heightmap.png
	@if [ -f $(IMAGES_DIR)/$(1)-rails.png ]; then \
	$$(TERRAINFU) railnet $(1) --check-only $(GAME)/scenarios/$(1)/_rails.ent --drawn $(IMAGES_DIR)/$(1)-rails.png --size $$($(1)_SIZE); fi

.PHONY: rails-$(1) check-rails-$(1)
endef

$(foreach map,$(MAPS),$(if $($(map)_RAILS),$(eval $(call RAILS_RULES,$(map)))))

ROAD_MAPS = $(filter $(MAPS),$(patsubst $(VEHICLES)/%.json,%,$(wildcard $(VEHICLES)/*.json)))
roads: $(ROAD_MAPS:%=$(GAME)/scenarios/%/_roads.ent)
check-roads: $(ROAD_MAPS:%=check-roads-%)
RAIL_MAPS = $(foreach map,$(MAPS),$(if $($(map)_RAILS),$(map)))
check-rails: $(RAIL_MAPS:%=check-rails-%)
.PHONY: check-rails
.PHONY: roads check-roads $(MAPS:%=check-roads-%)
