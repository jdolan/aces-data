"""The pilot model, target/aces/players/pilot, as the client game hangs it together, for the scripts that draw it
(acview.py, pilot_icon.py): its lower body, upper body and head, each an MD3 that pilot_figure.py writes, the upper
on the lower's tag_torso and the head on the upper's tag_head, at a frame of a sequence of its animation.cfg, and
scaled by its model.cfg, so in metres from the seat, in the game's axes (x forward, y left, z up).

Cg_AddCrew starts each crewman in the first frame of his sequences: his legs seated (LEGS_IDLECR), or standing
(LEGS_IDLE) where his seat's "stance" is "standing"; his torso at ease (TORSO_STAND1), or at the ready
(TORSO_STAND2) if he works a gun, the gun of a mount whose muzzle is within CREW_REACH of his seat and nearer
it than any other crewman's (Cg_SeatMount). The pilot, the first seat's, works none.
"""
import math, re, struct
from pathlib import Path

# The sequences of a player model's animation.cfg, in its order, as EntityAnimation numbers them.
SEQUENCES = ('BOTH_DEATH1', 'BOTH_DEAD1', 'BOTH_DEATH2', 'BOTH_DEAD2', 'BOTH_DEATH3', 'BOTH_DEAD3', 'TORSO_GESTURE',
             'TORSO_ATTACK1', 'TORSO_ATTACK2', 'TORSO_DROP', 'TORSO_RAISE', 'TORSO_STAND1', 'TORSO_STAND2',
             'LEGS_WALKCR', 'LEGS_WALK', 'LEGS_RUN', 'LEGS_BACK', 'LEGS_SWIM', 'LEGS_JUMP1', 'LEGS_LAND1', 'LEGS_JUMP2',
             'LEGS_LAND2', 'LEGS_IDLE', 'LEGS_IDLECR', 'LEGS_TURN')

# How far a gunner's seat may be from his gun's muzzle, in metres, as the client game's CG_CREW_REACH has it.
CREW_REACH = 1.0

# An MD3's positions are 16-bit, in 64ths of its units, as the renderer's MD3_XYZ_SCALE reads them.
XYZ_SCALE = 1.0 / 64.0


def read(path):
    """An MD3: its tags, by frame, each name's (origin, (axis0, axis1, axis2)); and its surfaces, each (name,
    triangles, texcoords, frames), a frame's vertices each (position, normal)."""
    data = Path(path).read_bytes()
    (magic, version, _, _, frames, tags, surfaces, _, _, ofs_tags, ofs_surfaces, _) = \
        struct.unpack_from('<4si64siiiiiiiii', data)
    if magic != b'IDP3' or version != 15:
        raise ValueError('%s: not an MD3' % path)

    tag_list = []
    for f in range(frames):
        frame = {}
        for t in range(tags):
            name, *v = struct.unpack_from('<64s12f', data, ofs_tags + (f * tags + t) * 112)
            frame[name.split(b'\0')[0].decode()] = (tuple(v[0:3]), (tuple(v[3:6]), tuple(v[6:9]), tuple(v[9:12])))
        tag_list.append(frame)

    out, ofs = [], ofs_surfaces
    for _ in range(surfaces):
        (_, name, _, nframes, _, nverts, ntris, ofs_tris, _, ofs_st, ofs_xyz, ofs_end) = \
            struct.unpack_from('<4s64s10i', data, ofs)
        tris = [struct.unpack_from('<3i', data, ofs + ofs_tris + i * 12) for i in range(ntris)]
        st = [struct.unpack_from('<2f', data, ofs + ofs_st + i * 8) for i in range(nverts)]
        verts = []
        for f in range(nframes):
            frame = []
            for i in range(nverts):
                x, y, z, n = struct.unpack_from('<3hH', data, ofs + ofs_xyz + (f * nverts + i) * 8)
                lat, lng = (n >> 8) * 2 * math.pi / 256, (n & 0xff) * 2 * math.pi / 256
                normal = (math.cos(lat) * math.sin(lng), math.sin(lat) * math.sin(lng), math.cos(lng))
                frame.append(((x * XYZ_SCALE, y * XYZ_SCALE, z * XYZ_SCALE), normal))
            verts.append(frame)
        out.append((name.split(b'\0')[0].decode(), tris, st, verts))
        ofs += ofs_end
    return tag_list, out


def animations(text):
    """An animation.cfg's sequences, each (first, count), by name, as R_LoadMd3Animations reads them: the legs'
    frames are numbered after the torso's, so they are moved back by LEGS_WALKCR's first less TORSO_GESTURE's."""
    rows = []
    for line in text.splitlines():
        fields = line.split('//')[0].split()
        if len(fields) >= 4 and all(f.lstrip('-').isdigit() for f in fields[:4]):
            rows.append((int(fields[0]), int(fields[1])))
    if len(rows) < len(SEQUENCES):
        raise ValueError('animation.cfg holds %d sequences, not %d' % (len(rows), len(SEQUENCES)))
    seqs = dict(zip(SEQUENCES, rows))
    skip = seqs['LEGS_WALKCR'][0] - seqs['TORSO_GESTURE'][0]
    return {name: (first - skip if name.startswith('LEGS') else first, n) for name, (first, n) in seqs.items()}


def world_scale(text):
    """A model.cfg's world scale, which the lower body, and the rest hung on it, is drawn at; 1 if it sets none."""
    block = re.search(r'\{[^{}]*"type"\s+"world"[^{}]*\}', re.sub(r'//[^\n]*', '', text))
    scale = re.search(r'"scale"\s+"([-0-9.]+)"', block.group(0)) if block else None
    return float(scale.group(1)) if scale else 1.0


def hang(tag, p, normal=False):
    """A point, or a normal, of a part hung on the tag, in its parent's space: the tag's axes are its columns."""
    origin, (a0, a1, a2) = tag
    o = (0.0, 0.0, 0.0) if normal else origin
    return tuple(o[k] + p[0] * a0[k] + p[1] * a1[k] + p[2] * a2[k] for k in range(3))


def figure(directory, legs='LEGS_IDLECR', torso='TORSO_STAND1', parts=('lower', 'upper', 'head'), offset=(0, 0, 0)):
    """The figure at the first frame of its legs' sequence and its torso's, as an OBJ's loader gives a mesh: its
    vertices, texcoords (an OBJ's, v up), normals, triangles of (vertex, texcoord, normal) indexes, and each
    triangle's surface, in lower case; in metres, from `offset`, the seat it is drawn at."""
    directory = Path(directory)
    seqs = animations((directory / 'animation.cfg').read_text())
    config = directory / 'model.cfg'
    scale = world_scale(config.read_text()) if config.is_file() else 1.0
    lower, upper, head = (read(directory / ('%s.md3' % p)) for p in ('lower', 'upper', 'head'))
    lf, uf = seqs[legs][0], seqs[torso][0]
    chains = {'lower': (lower, lf, ()), 'upper': (upper, uf, (lower[0][lf]['tag_torso'],)),
              'head': (head, 0, (upper[0][uf]['tag_head'], lower[0][lf]['tag_torso']))}
    v, vt, vn, tris, names = [], [], [], [], []
    for part in parts:
        (_, surfaces), frame, tags = chains[part]
        for name, triangles, st, frames in surfaces:
            base = len(v)
            for (p, n), (s, t) in zip(frames[frame], st):
                for tag in tags:
                    p, n = hang(tag, p), hang(tag, n, True)
                v.append(tuple(c * scale + o for c, o in zip(p, offset)))
                vn.append(n)
                vt.append((s, 1.0 - t))
            tris += [[(base + i,) * 3 for i in tri] for tri in triangles]
            names += [name.lower()] * len(triangles)
    return v, vt, vn, tris, names


def poses(craft):
    """The sequences each seat's crewman of an aircraft.json starts in, (legs, torso), the pilot's first."""
    seats = [tuple(float(c) for c in seat['origin']) for seat in craft.get('seats') or []]
    gunners = set()
    for mount in craft.get('mounts') or []:
        muzzle = tuple(float(c) for c in mount['muzzle'])
        reach = [(sum((a - b) ** 2 for a, b in zip(seats[i], muzzle)), i) for i in range(1, len(seats))]
        reach = [r for r in reach if r[0] < CREW_REACH ** 2]
        if reach:
            gunners.add(min(reach)[1])
    return [('LEGS_IDLE' if seat.get('stance') == 'standing' else 'LEGS_IDLECR',
             'TORSO_STAND2' if i in gunners else 'TORSO_STAND1') for i, seat in enumerate(craft.get('seats') or [])]
