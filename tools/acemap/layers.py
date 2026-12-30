"""The .map in TrenchBroom's layers: terrain, ring, buildings, bridges and rails, so that one can be hidden or selected when the map is opened.

A layer is a `func_group` entity with `_tb_type` `_tb_layer`, a `_tb_name` and a `_tb_id`; the brushes of the layer are its own, and every other entity in it
carries `_tb_layer` with that id. quemap reads them (`ParseLayers` and `LayerForEntity` in src/quemap/map.c) and merges a `func_group`'s brushes into the
world, after worldspawn's own, in the order of the file. So worldspawn is left with none, the layers that hold brushes come in the order that the brushes were
in, and the compiled world is made of the same brushes in the same order: what differs in the BSP is its entity text.

Which layer a thing is in is the stage that made it. The runner shows each stage's map to a `Marks` (below); a brush of worldspawn's is in the layer of the first
stage whose map held it, and an entity in that of the stage after which it was first there.
"""

LAYERS = (("terrain", 0), ("ring", 1), ("buildings", 2), ("bridges", 3), ("rails", 4))  # name, sort index: the order TrenchBroom lists them in
ID = {name: str(i + 1) for i, (name, _) in enumerate(LAYERS)}
FILE_ORDER = ("terrain", "buildings", "ring")  # the order of worldspawn's brushes, which the layers' file order keeps
BUILDINGS = ("aces/buildings-standin", "common/hull")


def split(lines):
    """The map's entities, each `[header, keys, brushes]`: the `// entity` comment, the lines of key-values, and the brushes as lists of lines."""
    entities = []
    i = 0
    n = len(lines)
    preamble = []
    while i < n:
        header = None
        while i < n and lines[i].startswith("//"):
            if not entities and not lines[i].startswith("// entity"):
                preamble.append(lines[i])  # // Game: and // Format:, before worldspawn
            header = lines[i]
            i += 1
        if i >= n or lines[i].strip() != "{":
            if i < n and not lines[i].strip():
                i += 1
                continue
            raise ValueError("a .map entity is to open with {, at line %d" % (i + 1))
        i += 1
        keys, brushes = [], []
        while lines[i].strip() != "}":
            if lines[i].startswith("//"):
                i += 1
            elif lines[i].strip() == "{":
                start = i
                while lines[i].strip() != "}":
                    i += 1
                i += 1
                brushes.append(lines[start:i])
            else:
                keys.append(lines[i])
                i += 1
        i += 1
        entities.append([header, keys, brushes])
    return entities, preamble


def value(keys, name):
    prefix = '"%s" "' % name
    for line in keys:
        if line.startswith(prefix):
            return line[len(prefix):].rstrip()[:-1]
    return None


def is_sky(brush):
    """Whether every face of the brush (its lines, or its text) is sky: the map's own sky box, which the ring takes out and replaces."""
    text = brush if isinstance(brush, str) else "".join(brush)
    faces = text.count("\n(") + (1 if text.startswith("(") else 0)
    return "common/sky" in text and text.count(" common/sky ") == faces


class Marks:
    """What the stages of the map's pipeline made, kept as they go: the runner hands each stage's map text to `stage`, with the layer of the stage.
    worldspawn's brushes lie in the order that the stages laid them, so each layer's are those up to the count after its last stage. The map's own sky
    box is not counted: the ring takes it out (and the stand-ins replace the hulls, and the ring's first brushes are the terrain's, made again, in place,
    so only what a stage leaves in the list tells). An entity is in the layer of the stage after which it was first there, an entity being only added."""

    def __init__(self):
        self.stages = []  # (layer, worldspawn's brushes that are not sky, the entities), after each stage

    def stage(self, layer, text):
        second = text.find("\n// entity 1\n")
        world = text if second < 0 else text[:second + 1]
        brushes = 0
        for part in world.split("// brush ")[1:]:
            brushes += 0 if is_sky(part.split("\n", 1)[1]) else 1
        self.stages.append((layer, brushes, text.count("\n// entity ")))

    def brushes(self, brushes):
        """The layer of each of worldspawn's `brushes`, as lists of lines: by their place among those that are not sky, a sky brush with the one before."""
        ends = {}
        for layer, count, _ in self.stages:
            ends[layer] = count
        bounds = []
        start = 0
        for layer in FILE_ORDER:
            if layer in ends:
                start = max(start, ends[layer])
                bounds.append((start, layer))
        out = []
        place = 0
        for brush in brushes:
            if not is_sky(brush):
                place += 1
            for end, layer in bounds:
                if max(place, 1) <= end:
                    out.append(layer)
                    break
            else:
                raise ValueError("brush %d of worldspawn's is in no layer" % len(out))
        return out

    def entity_layers(self, total):
        """The layer of each of the `total` entities, worldspawn first."""
        out = []
        for layer, _, entities in self.stages:
            out += [layer] * max(0, min(entities, total) - len(out))
        if len(out) < total:
            raise ValueError("%d entities are in no layer" % (total - len(out)))
        return out


def put(text_lines, entities, out):
    n = 0
    for header, keys, brushes in entities:
        out.append("// entity %d\n{\n" % n)
        out.extend(keys)
        for number, brush in enumerate(brushes):
            out.append("// brush %d\n" % number)
            out.extend(brush)
        out.append("}\n")
        n += 1


def apply(text, name, marks):
    """The map `text` of `name`, in layers, by the `marks` of the stages that made it. A map that holds layers already is left as it is."""
    lines = text.splitlines(keepends=True)
    entities, preamble = split(lines)
    if not entities or value(entities[0][1], "classname") != "worldspawn":
        raise ValueError("a .map is to open with worldspawn")
    if any(value(k, "_tb_type") for _, k, _ in entities):
        return text
    world = entities[0]
    which = marks.brushes(world[2])
    kinds = marks.entity_layers(len(entities))
    held = {layer: [] for layer in FILE_ORDER}
    for brush, layer in zip(world[2], which):
        held[layer].append(brush)
    rest = []
    used = set(layer for layer in FILE_ORDER if held[layer])
    for (header, keys, brushes), layer in zip(entities[1:], kinds[1:]):
        used.add(layer)
        keys = keys[:1] + ['"_tb_layer" "%s"\n' % ID[layer]] + keys[1:] if keys and keys[0].startswith('"classname"') else ['"_tb_layer" "%s"\n' % ID[layer]] + keys
        rest.append([header, keys, brushes])
    out_entities = [[None, world[1], []]]
    for layer in FILE_ORDER:
        if held[layer]:
            out_entities.append([None, group(layer), held[layer]])
    # a layer with only entities in it is still defined, and where its definition lies moves no brush
    for layer, _ in LAYERS:
        if layer in used and not held.get(layer):
            out_entities.append([None, group(layer), []])
    out_entities += rest
    out = list(preamble)
    put(lines, out_entities, out)
    return "".join(out)


def group(layer):
    sort = dict(LAYERS)[layer]
    return ['"classname" "func_group"\n', '"_tb_type" "_tb_layer"\n', '"_tb_name" "%s"\n' % layer, '"_tb_id" "%s"\n' % ID[layer],
            '"_tb_layer_sort_index" "%d"\n' % sort]


def apply_file(path, name, marks):
    with open(path) as f:
        text = f.read()
    result = apply(text, name, marks)
    if result != text:
        with open(path, "w") as f:
            f.write(result)
