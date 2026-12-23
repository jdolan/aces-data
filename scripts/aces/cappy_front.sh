#!/bin/sh
# Paints cappy's front, no man's land, into the map again: the terrain map without the woods the front has
# shelled, the grass mask without the grass, the ground texture with its normal and specular maps, each season's as
# textures/cappy/ground-<season>, summer's too, with _norm and _spec after the season (the engine looks for the
# season's first, and falls back to summer's, which textures/cappy/ground.mat names as its variant, for there is no
# ground.jpg), and the chart the game's map draws, with the front's trenches, wire and shelled ground on it. The
# terrain map, the grass mask and the chart are in charts/cappy/. Whatever else the mask comes to touch must be drawn
# again here too, or it goes stale when the front moves. The ground is shaded by the heightmap too, so run this
# again when the heightmap changes.
#
#   cappy_front.sh
#
# It runs `terrainfu` (or the command in TERRAINFU) from anywhere. The front is painted in cappy.xcf, its layer
# `front`, brown over transparency, the shelled ground as it shows from the air; `make xcf` in src/aces/maps makes
# its mask, cappy-front.png, which fades out beyond the painted band as one drawn from points does. So paint the
# front there, make the images, and run this again.
#
# The front runs north to south through the middle of the map, between the teams' flats, painted level in the
# heightmap: the Entente's in the west (Bertangles' at -6820, 3320), and the Central Powers' in the east (Cappy's at
# 6640, 1290). It kinks to follow the ground as real lines did, crosses rivers and roads, and is 300 to 600 metres
# across between the trenches. The nearest flat is 3.5 km from it.
# It was first drawn from points, by `terrainfu front --point`, through (150 8300), (-420 6500), (-150 4800),
# (350 3200), (-80 1500), (-380 0), (200 -1700), (520 -3300), (-100 -5000), (-480 -6600) and (0 -8300), with half
# widths of 170 to 300, and was packed into cappy.xcf from that mask.
#
# The terrain map's woods are cleared in the front so that misc_vegetation, which plants trees by its green, plants
# none there. The shipped terrain map is therefore the source's with the front's woods cleared: if the source map is
# drawn again with `terrainfu map`, run this again. The ground and the chart are painted from the source's, and clear
# the woods themselves by the mask, the chart drawing those that stood as shattered.
#
# The chart also draws the buildings the generated cappy.map stands, build/aces/maps/cappy.map, which `make` in
# src/aces/maps writes, so make the map first.
set -e
root=$(cd "$(dirname "$0")/../.." && pwd)
terrainfu=${TERRAINFU:-terrainfu}
maps=$root/src/aces/maps
charts=$root/target/aces/charts/cappy
textures=$root/target/aces/textures/cappy
size=16224

mkdir -p "$charts" "$textures"
$terrainfu front "$maps/cappy-front.png" --size $size --mask "$maps/cappy-front.png" \
  --terrain "$maps/cappy-terrain.png" --clear-woods "$charts/terrain.png"
$terrainfu mask "$charts/terrain.png" "$charts/grass.png" --front "$maps/cappy-front.png"
for season in summer autumn winter spring; do
  $terrainfu ground "$maps/cappy-heightmap.png" "$textures/ground-$season.jpg" --size $size $size --z-range 0 800 \
    --terrain "$maps/cappy-terrain.png" --front "$maps/cappy-front.png" \
    --city "$maps/cappy-city.png" --pixels 4096 \
    --cell 184 --season $season \
    --normalmap "$textures/ground-${season}_norm.jpg" --specularmap "$textures/ground-${season}_spec.jpg"
done
$terrainfu chart "$maps/cappy-heightmap.png" "$charts/chart.jpg" --size $size $size --z-range 0 800 \
  --terrain "$maps/cappy-terrain.png" --front "$maps/cappy-front.png" --map "$root/build/aces/maps/cappy.map" \
  --buildings "$root/target/aces/models/mapobjects/buildings/buildings.json" --pixels 4096
