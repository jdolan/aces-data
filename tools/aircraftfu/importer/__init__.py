"""aircraftfu's importers: one module per format behind one interface, so that a fourth format is a file and not a branch.

An importer module offers:

    EXTENSIONS            the file name endings it reads, as a tuple
    pieces(path, settings) -> [Piece]   the model's pieces, in game axes (x nose, y left, z up), in metres
    animations(path, settings) -> [Animation]   what the format says turns (FlightGear's XML, X-Plane's ANIM, glTF's nodes), else []
    convert(path, out, name, assign, settings) -> None   writes <name>.obj and one OBJ for each part the assignment names, its
                                                      materials and textures, into out

Everything after the OBJs (finding the parts, the hinges, the wheels, aircraft.json, the maps, the checks) is shared and does not know the
format. See run.py.
"""
import importlib, os

FORMATS = ('ac', 'xplane', 'fbx', 'glb')


def importer_for(path):
    ext = os.path.splitext(path)[1].lower()
    for name in FORMATS:
        try:
            module = importlib.import_module('importer.' + name)
        except ImportError:
            continue
        if ext in module.EXTENSIONS:
            return module
    raise SystemExit('aircraftfu: no importer reads %s files (have: %s)' % (ext or 'extensionless', ', '.join(FORMATS)))


class Piece:
    """One named thing in the original: a node of the file."""
    def __init__(self, name, path, tris, lo, hi, texture=None):
        self.name, self.path, self.tris, self.lo, self.hi, self.texture = name, path, tris, lo, hi, texture

    @property
    def size(self):
        return tuple(h - l for l, h in zip(self.lo, self.hi))

    @property
    def centre(self):
        return tuple((h + l) / 2 for l, h in zip(self.lo, self.hi))


class Animation:
    """A turning that the format names: the pieces it moves (by name), what drives it (elevator, aileron, rudder, wheels, spin, ...),
    its pivot and axis in game axes if it says them, and its table of (input, degrees)."""
    def __init__(self, driver, names, centre=None, axis=None, table=None):
        self.driver, self.names, self.centre, self.axis, self.table = driver, names, centre, axis, table
