"""The commands of a map's build, in order, from the map's settings.

A step is a list of stages: the stages of one step are a pipeline, each reading the map text that the one before it wrote. A stage is a program of
quetoo's tools ("terrainfu", with its first argument the subcommand, or "sceneryfu", "terracefu", "bridgefu", "skinfu", "standinfu") and its arguments.
This is today's Makefile, MAP_RULES and RING_RULES, as one function, so that a map's build is read in one place: nothing is run here.

A settings file (<map>.json) holds what a map's lines in the Makefile held, under their names in lower case, and `$(GAME)` and `$(IMAGES_DIR)` in them
mean what they meant there. What a map does not say is the Makefile's default.
"""
import os
import shlex
from collections import namedtuple

SEASONS = ("spring", "summer", "autumn", "winter")

# the shared settings of the Makefile
GROUND_PIXELS = 8192
CHART_PIXELS = 4096
HEIGHT_BAND = "-5 2"
HEIGHT_DETAIL = "60"
RING_SIZE = 64000
RING_Z = "-500 1500"
RING_PIXELS = 8192
SHARE_GB = 6.0  # what the seasons of a picture may keep of what they share (terrainfu ground --share)
RING_EASE = 350
RING_SOFTEN = 0.8
TREELINE_MARGIN = 800

Stage = namedtuple("Stage", "program args")
Step = namedtuple("Step", "name stages")

# what a map's settings may say: any other is refused, not built differently
KNOWN = set("name size half z xcf front ground band detail settled aerodromes roads bridges rails rails_grade rail_brushes skin terrain water "
            "water_streams keys ruins buildings blocks houses terraces town survey ring ring_survey ring_heights ring_rivers ring_woods "
            "ring_world ring_z".split())


class Dirs(namedtuple("Dirs", "game images maps src charts textures")):
    """Where a map's files are: the game's target folder, the images made on the way, the generated .map, the folder of the map's .xcf, and the
    folders that the run writes the charts and the textures to (the game's own, as make does, or a folder of the run's)."""

    def __new__(cls, game, images, maps, src="", charts=None, textures=None):
        return super().__new__(cls, game, images, maps, src, charts or game + "/charts", textures or game + "/textures")

    def path(self, text):
        return text.replace("$(GAME)", self.game).replace("$(IMAGES_DIR)", self.images).replace("$(SRC)/", self.src + "/" if self.src else "")


def words(text, dirs):
    return shlex.split(dirs.path(text or ""))


def sharing(season, share):
    """What the seasons of a picture keep for one another: each keeps up to `share` GB, and the last lets it go."""
    return ["--share", str(share)] + (["--share-last"] if season == SEASONS[-1] else []) if share else []


def build(name, s, dirs, exists=os.path.exists, roughness=None, pixels=GROUND_PIXELS, ring_pixels=RING_PIXELS, share=SHARE_GB):
    """The steps of building map `name` from settings `s`, as a list of Step.

    `exists` says whether a file is there, as the Makefile's `$(wildcard)` does, and `roughness` is the value of the ground material's `roughness`
    (what the Makefile reads from ground.mat with awk), or None. `pixels` is the size of the map's own ground, as the Makefile's GROUND_PIXELS is.
    """
    unknown = set(s) - KNOWN
    if unknown:
        raise ValueError("%s: acesmap does not know %s" % (name, ", ".join(sorted(unknown))))

    game, images, maps = dirs.game, dirs.images, dirs.maps
    size = s["size"]
    z = s["z"]
    half = s["half"]
    img = lambda suffix, ext="png": "%s/%s-%s.%s" % (images, name, suffix, ext)
    chart = lambda f: "%s/%s/%s" % (dirs.charts, name, f)
    scenario = lambda f: "%s/scenarios/%s/%s" % (game, name, f)
    texture = lambda f: "%s/%s/%s" % (dirs.textures, name, f)
    mapfile = "%s/%s.map" % (maps, name)
    buildings = "%s/models/mapobjects/buildings/buildings.json" % game
    ring = bool(s.get("ring"))
    ring_z = (s.get("ring_z") or RING_Z).split()
    terrain = img("houses") if s.get("aerodromes") else img("terrain")
    city = img("town") if s.get("town") else img("city")

    rails_file = scenario("_rails.ent")
    rails = ["--rails", rails_file] if s.get("rails") and exists(rails_file) else []
    grade = ["--rail-footprint", img("grade")] if s.get("rails_grade") else []
    roads_file = scenario("_roads.ent")
    road_widths = words(s.get("roads"), dirs) + (["--main-roads", img("houses")] if s.get("roads") and s.get("aerodromes") else [])

    steps = []

    xcf = ["xcf", os.path.join(dirs.src, "%s.xcf" % name), images, "--size", str(size)] + words(s.get("xcf"), dirs) + rails
    if s.get("rails_grade"):
        xcf += ["--grade-rails", "--z-range"] + z.split()
    steps.append(Step("images", [Stage("terrainfu", xcf)]))

    if s.get("town"):
        steps.append(Step("town", [Stage("terrainfu", ["town", img("city"), img("town"), "--size", str(size), str(size)] + words(s["town"], dirs))]))
    if s.get("ruins"):
        steps.append(Step("ruins", [Stage("acesmap", ["ruins", buildings, "%s/ruins.json" % images])]))

    if ring:
        steps.append(Step("ring-heights", [Stage("terrainfu", [
            "ring-heights", img("ring"), "--heightmap", img("heightmap"), "--size", str(size), "--z-range"] + z.split() + [
            "--ring-size", str(RING_SIZE), "--ring-z-range"] + ring_z + ["--pixels", str(RING_PIXELS)] + words(s.get("ring_heights"), dirs))]))

    # the .map: a pipeline of the stages that a map has
    pipe = [Stage("terrainfu", [
        "brushes", img("heightmap"), "--size", str(size), str(size), "--z-range"] + z.split() + words(s.get("terrain"), dirs)
        + (grade + words(s.get("rail_brushes"), dirs) if s.get("rails_grade") else []) + [
        "--texture", "%s/ground" % name, "--texture-span", str(pixels), str(pixels),
        "--water", terrain, "--water-texture", s.get("water") or "aces/water"] + (["--water-streams"] if s.get("water_streams") else []) + [
        "--key", "_tb_textures", "textures/%s;textures/aces;textures/common;textures/quake2" % name,
        "--key", "_tb_def", "external:../scripts/Aces.fgd", "--key", "message", s["name"], "--key", "games", "aces", "--key", "sky", "miramar",
        "--key", "ambient", "0.05", "--key", "fog_edge", "900", "--key", "fog_horizon", "4096 8192", "--key", "trace_epsilon", "0.01",
        "--key", "voxels", "0", "--key", "chart_bounds", "-%d -%d %d %d" % (half, half, half, half)] + words(s.get("keys"), dirs))]
    fields = scenario("sortie-template.ent")
    if s.get("ruins"):
        pipe.append(Stage("sceneryfu", [
            "--buildings", "%s/ruins.json" % images, "--terrain", terrain, "--fields", fields, "--max-slope", "15", "--margin", "50", "--seed", "7"]
            + words(s["ruins"], dirs) + rails))
    if s.get("blocks"):
        pipe.append(Stage("blockfu", ["--terrain", terrain, "--city", img("city")] + words(s["blocks"], dirs) + rails))
    else:
        pipe.append(Stage("sceneryfu", [
            "--buildings", buildings, "--terrain", terrain, "--city", img("city"), "--fields", fields,
            "--max-slope", "15", "--margin", "50", "--yard-density", "0.25", "--weight", "shed", "0.5", "1", "--seed", "6"]
            + words(s.get("buildings"), dirs) + rails + (["--rail-footprint", img("grade")] if s.get("rails_grade") else [])))
    if s.get("houses"):
        pipe.append(Stage("londonfu", ["--terrain", terrain, "--city", img("city"), "--list", chart("terraces.dat")]
                          + words(s["houses"], dirs) + rails))
    if s.get("terraces"):
        pipe.append(Stage("terracefu", [
            "--buildings", buildings, "--terrain", terrain, "--city", city, "--fields", scenario("sortie-template.ent"),
            "--trees", chart("trees.png")] + words(s["terraces"], dirs)))
    if s.get("bridges"):
        pipe.append(Stage("bridgefu", ["--bridges", os.path.join(dirs.src, "%s-bridges.json" % name)]))
    if s.get("skin"):
        pipe.append(Stage("skinfu", ["--lines", rails_file] + (["--roads", roads_file] if exists(roads_file) else []) + [
            "--models", "%s/models/mapobjects/rails/%s" % (game, name)]))
    stand = ["--buildings", buildings, "--atlas", img("standin")]
    if ring:
        pipe.append(Stage("standinfu", stand))
        pipe.append(Stage("terrainfu", [
            "ring", "--heightmap", img("heightmap"), "--size", str(size), "--z-range"] + z.split() + words(s.get("ring"), dirs)
            + words(s.get("ring_rivers"), dirs) + [
            "--ring", img("ring"), "--ring-size", str(RING_SIZE), "--ring-z-range"] + ring_z + ["--terrain", img("terrain"),
            "--texture", "%s/ring" % name, "--texture-span", str(RING_PIXELS), str(RING_PIXELS), "--key", "fog_edge", "0",
            "--key", "fog_horizon", "8192 30000", "--key", "shadow_bounds", "-%d -%d %d %d" % (half, half, half, half), "-o", mapfile]))
    else:
        pipe.append(Stage("standinfu", stand + ["-o", mapfile]))
    steps.append(Step("map", pipe))

    # the charts
    steps.append(Step("terrain-chart", [Stage("terrainfu", [
        "front", img("front-again"), "--size", str(size)] + words(s.get("front"), dirs) + [
        "--mask", img("front"), "--terrain", img("terrain"), "--clear-woods", chart("terrain.png")])]))
    steps.append(Step("grass", [Stage("terrainfu", [
        "mask", chart("terrain.png"), chart("grass.png"), "--front", img("front")]
        + (["--city", city] if s.get("terraces") or s.get("blocks") else []) + (rails + ["--size", str(size)] if rails else []))]))
    steps.append(Step("chart", [Stage("terrainfu", [
        "chart", img("heightmap"), chart("chart.jpg"), "--size", str(size), str(size), "--z-range"] + z.split() + [
        "--terrain", img("terrain"), "--front", img("front"), "--map", mapfile, "--buildings", buildings,
        "--pixels", str(CHART_PIXELS)] + rails)]))
    if not s.get("blocks"):
        steps.append(Step("teams", [Stage("terrainfu", [
            "teams", img("front"), chart("teams.dat"), "--size", str(size), "--scenario", scenario("sortie-template.ent"),
            "--chart", chart("chart.jpg"), "--picture", img("teams", "jpg")])]))

    if ring:
        steps.append(Step("ring-world", [Stage("terrainfu", [
            "ring-world", img("world-heightmap"), img("world-terrain"), "--heightmap", img("heightmap"), "--terrain", img("terrain"),
            "--ring", img("ring"), "--size", str(size), "--z-range"] + z.split() + ["--ring-size", str(RING_SIZE), "--ring-z-range"] + ring_z
            + words(s.get("ring_rivers"), dirs) + words(s.get("ring_world"), dirs) + ["--front", img("front"), "--front-out", img("world-front")])]))
        steps.append(Step("treeline", [Stage("terrainfu", [
            "treeline", img("world-terrain"), chart("vegetation.png"), "--world-size", str(RING_SIZE), "--size", str(size),
            "--terrain", chart("terrain.png"), "--margin", str(TREELINE_MARGIN), "--front", img("world-front")] + rails)]))

    # the map's ground, a season at a time
    for season in SEASONS:
        out = texture("ground-%s.jpg" % season)
        args = ["ground", img("heightmap"), out, "--size", str(size), str(size), "--z-range"] + z.split() + words(s.get("ground"), dirs) + [
            "--season", season, "--terrain", img("terrain"), "--front", img("front"), "--city", img("city"), "--pixels", str(pixels),
            "--specularmap", out[:-4] + "_spec.jpg"] + sharing(season, share)
        if season == "summer":
            args += ["--normalmap", texture("ground_norm.jpg"), "--height-image", texture("ground_height.jpg"),
                     "--height-detail", s.get("detail") or HEIGHT_DETAIL, "--height-range"] + (s.get("band") or HEIGHT_BAND).split() + [
                     "--roughness", str(roughness if roughness is not None else 1)]
        if s.get("terraces"):
            args += ["--gardens"] + ([img("town")] if s.get("town") else [])
        if s.get("survey"):
            args += ["--survey"] + words(s["survey"], dirs) + ["--houses", chart("terraces.dat")]
        if s.get("settled"):
            args += ["--map", mapfile, "--buildings", buildings, "--keep-off", scenario("_aerodromes.ent"), scenario("_guns.ent")]
        args += road_widths + rails
        if ring:
            args += ["--edge-ring-size", str(RING_SIZE), "--edge-ring-pixels", str(ring_pixels), "--edge-ease", str(RING_EASE),
                     "--edge-soften", str(RING_SOFTEN), "--treeline", chart("vegetation.png"), "--treeline-margin", str(TREELINE_MARGIN)]
        steps.append(Step("ground-" + season, [Stage("terrainfu", args)]))

    # the ring's ground, painted again over the whole world
    if ring:
        for season in SEASONS:
            out = texture("ring-%s.jpg" % season)
            args = ["ground", img("world-heightmap"), out, "--size", str(RING_SIZE), str(RING_SIZE), "--z-range"] + ring_z + words(
                s.get("ground"), dirs) + ["--season", season, "--terrain", img("world-terrain"), "--front", img("world-front"), "--front-coarse",
                "--fields-size", str(size), str(size), "--pixels", str(ring_pixels)] + words(s.get("roads"), dirs) + [
                "--specularmap", out[:-4] + "_spec.jpg", "--edge-map", texture("ground-%s.jpg" % season), "--edge-ease", str(RING_EASE),
                "--treeline", chart("vegetation.png"), "--treeline-margin", str(TREELINE_MARGIN)] + sharing(season, share)
            steps.append(Step("ring-" + season, [Stage("terrainfu", args)]))
    return steps
