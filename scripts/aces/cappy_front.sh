#!/bin/sh
# Paints cappy's front, no man's land, into the map again: the terrain map without the woods the front has
# shelled, the grass mask without the grass, the ground texture with its normal and specular maps, each season's as
# cappy-ground-<season>, summer's too, with _norm and _spec after the season (the engine looks for the season's
# first, and falls back to summer's, which cappy-ground.mat names as its variant, for there is no cappy-ground.jpg),
# and the chart the game's map draws, with the front's trenches, wire and shelled ground on it. Whatever else the mask comes to
# touch must be drawn again here too, or it goes stale when the front moves.
#
# It paints the gun sites too, src/aces/maps/cappy-sites.txt, which scripts/aces/gun_sites.py writes: their
# clearings, tracks, pits and blast into each season's ground, and their clearings out of the grass and the trees.
# Run it again when the sites move.
#
#   cappy_front.sh
#
# It runs `terrainfu` (or the command in TERRAINFU) from anywhere. The front is painted in cappy.xcf, its layer
# `front`, brown over transparency, the shelled ground as it shows from the air; `make xcf` in src/aces/maps makes
# its mask, cappy-front.png, which fades out beyond the painted band as one drawn from points does. So paint the
# front there, make the images, and run this again.
#
# The front runs north to south through the middle of the map, between the teams' places: the Entente's in the
# west (Bertangles at -6800, 3300; the air start near Chuignes at -6530, 0), and the Central Powers' in the east
# (Cappy at 6640, 1290; the air start near Dompierre at 6530, 0). It kinks to follow the ground as real lines did,
# crosses rivers and roads, and is 300 to 600 metres across between the trenches. The nearest place is over 5 km away.
# It was first drawn from points, by `terrainfu front --point`, through (150 8300), (-420 6500), (-150 4800),
# (350 3200), (-80 1500), (-380 0), (200 -1700), (520 -3300), (-100 -5000), (-480 -6600) and (0 -8300), with half
# widths of 170 to 300, and was packed into cappy.xcf from that mask.
#
# The terrain map's woods are cleared in the front so that misc_vegetation, which plants trees by its green, plants
# none there. The shipped terrain map is therefore the source's with the front's woods cleared: if the source map is
# drawn again with `terrainfu map`, run this again. The ground and the chart are painted from the source's, and clear
# the woods themselves by the mask, the chart drawing those that stood as shattered.
#
# The chart also draws the buildings the shipped cappy.map stands, so make the map first if they have moved.
set -e
root=$(cd "$(dirname "$0")/../.." && pwd)
terrainfu=${TERRAINFU:-terrainfu}
maps=$root/src/aces/maps
shipped=$root/target/aces/maps
textures=$root/target/aces/textures/aces
size=16224

$terrainfu front "$maps/cappy-front.png" --size $size --mask "$maps/cappy-front.png" \
  --terrain "$maps/cappy-terrain.png" --clear-woods "$shipped/cappy-terrain.png" --sites "$maps/cappy-sites.txt"
$terrainfu mask "$shipped/cappy-terrain.png" "$shipped/cappy-grass.png" --front "$maps/cappy-front.png" \
  --sites "$maps/cappy-sites.txt" --size $size $size
for season in summer autumn winter spring; do
  $terrainfu ground "$maps/cappy-heightmap.png" "$textures/cappy-ground-$season.jpg" --size $size $size --z-range 0 800 \
    --terrain "$maps/cappy-terrain.png" --front "$maps/cappy-front.png" --sites "$maps/cappy-sites.txt" \
    --city "$maps/cappy-city.png" --pixels 4096 \
    --cell 184 --season $season \
    --normalmap "$textures/cappy-ground-${season}_norm.jpg" --specularmap "$textures/cappy-ground-${season}_spec.jpg"
done
$terrainfu chart "$maps/cappy-heightmap.png" "$shipped/cappy-chart.jpg" --size $size $size --z-range 0 800 \
  --terrain "$maps/cappy-terrain.png" --front "$maps/cappy-front.png" --map "$shipped/cappy.map" \
  --buildings "$root/target/aces/models/mapobjects/buildings/buildings.json" --pixels 4096
