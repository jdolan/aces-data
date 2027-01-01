"""The pictures of the river vessels: each material's diffuse, normal and specular map, made of noise and of the lines
that a boat's plating and planking have, at real scale, tiling, and weathered as a work boat of the war was: tarred black,
rust weeping from its rivets, grey planks, soot round a funnel.

Every function takes the seed and returns a `Map`: the diffuse (linear-ish sRGB 0 to 1), the height in metres (its texels are
`tile / N` across), the specular's reflectance (0.04 for paint, tar, canvas and wood; more for bare metal), and the gloss,
which goes in the specularmap's alpha. `write` makes the files. Needs numpy, scipy and Pillow.
"""
import os
from collections import namedtuple

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

N = 512
Map = namedtuple('Map', 'diffuse height reflectance gloss')

GAMMA = 2.2
DIELECTRIC = 0.04


def srgb(linear):
    return np.clip(linear, 0, 1) ** (1 / GAMMA)


def field(seed, beta=2.0, ax=1.0, ay=1.0, n=None):
    """Tiling noise of zero mean and unit deviation, its spectrum falling as f^-beta; `ax` and `ay` stretch it, so that a
    number above 1 makes it longer (smoother) along that axis: planks' grain is `ax` 12, long along u."""
    n = n or N
    rng = np.random.default_rng(seed)
    f = np.fft.rfft2(rng.normal(size=(n, n)))
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.rfftfreq(n)[None, :] * n
    r = np.sqrt((fx * ax) ** 2 + (fy * ay) ** 2) + 1.0
    out = np.fft.irfft2(f / r ** beta, s=(n, n))
    return (out - out.mean()) / (out.std() + 1e-12)


def unit(a):
    a = a - a.min()
    return a / (a.max() + 1e-12)


def mix(a, b, m):
    return a * (1 - m[..., None]) + b * m[..., None]


def tone(rgb, n, seed, coarse=0.25, fine=0.3):
    n = n or N
    """A colour with mottling: a coarse cloud and a fine grain."""
    rgb = np.array(rgb, float)
    g = 1 + coarse * field(seed, 2.4, n=n) * 0.5 + fine * field(seed + 1, 0.6, n=n) * 0.35
    return rgb[None, None] * g[..., None]


def plating(t, courses, butt, rivet_pitch, seed, bump=0.0025):
    """The height of lapped iron plating: `courses` strakes of plate over the tile, each stepped at its lap, butt joints every
    `butt` metres staggered from strake to strake, and a row of rivets along every seam. Returns the height in metres and the
    seams' mask, the rivets' mask (for rust to weep from), and the row's position 0 to 1 within its plate."""
    rng = np.random.default_rng(seed)
    px = t / N
    y, x = np.mgrid[0:N, 0:N].astype(float)
    course_h = N / courses
    row = np.floor(y / course_h)
    within = (y % course_h) / course_h
    height = np.zeros((N, N))
    height += bump * (1 - within)                                    # each plate sags a little to the lap below it
    seam = np.exp(-((np.minimum(within, 1 - within) * course_h) / 2.5) ** 2)
    height -= 0.0012 * seam
    rivets = np.zeros((N, N))
    butts = max(1, int(round(t / butt)))
    bw = N / butts
    for r in range(courses):
        off = rng.random() * bw
        u = ((x + off) % bw)
        bj = np.exp(-(np.minimum(u, bw - u) / 2.2) ** 2) * (row == r)
        seam = np.maximum(seam, bj * 0.8)
        height -= 0.0009 * bj
    # rivets on the lap, every pitch: small domes
    pitch = rivet_pitch / px
    cx = (x % pitch) - pitch / 2
    for edge in (0.07, 0.93):
        cy = (within - edge) * course_h
        d2 = cx ** 2 + cy ** 2
        rivets = np.maximum(rivets, np.exp(-d2 / (2 * 2.4 ** 2)))
    height += 0.0012 * rivets
    return height, seam, rivets, within


def weep(seed, rivets, strength=1.0):
    """Rust streaks running down from the rivets: the rivets' mask smeared down the tile and broken up by noise."""
    streak = ndimage.uniform_filter1d(rivets, size=140, axis=0, origin=-70, mode='wrap')
    streak = ndimage.gaussian_filter(streak, (6, 1.2), mode='wrap')
    cloud = unit(field(seed, 1.4, ax=1.0, ay=14.0))
    return np.clip(streak * 2.4 * (0.4 + cloud) * strength, 0, 1)


def stains(seed, amount=0.5):
    """Long, irregular dark stains down a hull's side."""
    return np.clip(unit(field(seed, 1.6, ax=1.0, ay=10.0)) * 2 - 0.8, 0, 1) * amount


def tar(seed, t=2.0, base=(0.075, 0.070, 0.065), rust=(0.20, 0.085, 0.04), gloss=0.28, rusty=1.0, courses=4):
    h, seam, rivets, within = plating(t, courses, 1.0, 0.045, seed)
    cloud = field(seed + 2, 2.2)
    d = tone(base, N, seed + 3, coarse=0.5, fine=0.5)
    wear = np.clip(unit(field(seed + 5, 1.2)) * 1.6 - 0.75, 0, 1)                 # the tar worn thin: a brownish grey
    d = mix(d, np.array((0.13, 0.115, 0.10)), wear * 0.6)
    r = np.clip(weep(seed + 6, rivets) * rusty * 1.6 + np.clip(unit(field(seed + 7, 2.0)) * 2 - 1.5, 0, 1) * rusty, 0, 1)
    d = mix(d, np.array(rust) * (0.6 + 0.6 * unit(field(seed + 8, 0.9)))[..., None], r * 0.85)
    d *= (1 - 0.35 * stains(seed + 9))[..., None]
    d *= (1 + 0.15 * seam)[..., None]
    h = h + 0.0006 * field(seed + 10, 1.0) + 0.0008 * r
    g = gloss * (0.7 + 0.3 * unit(field(seed + 11, 1.6))) * (1 - 0.6 * r)
    refl = DIELECTRIC * (1 + 0.5 * r)
    return Map(np.clip(d, 0, 1), h, refl, g)


def antifouling(seed, t=2.0):
    base = tar(seed, t, base=(0.20, 0.072, 0.050), rust=(0.17, 0.09, 0.05), gloss=0.2, rusty=0.5)
    slime = np.clip(unit(field(seed + 20, 1.8, ay=3.0)) * 2 - 1.15, 0, 1)
    d = mix(base.diffuse, np.array((0.07, 0.10, 0.05)), slime * 0.6)
    d *= (0.8 + 0.2 * unit(field(seed + 21, 1.0)))[..., None]
    return base._replace(diffuse=np.clip(d, 0, 1))


def inner(seed, t=2.0):
    """The inside of a hold: red oxide paint, dull and rubbed."""
    base = tar(seed, t, base=(0.19, 0.075, 0.055), rust=(0.22, 0.10, 0.05), gloss=0.15, rusty=0.7)
    d = base.diffuse * (0.75 + 0.3 * unit(field(seed + 30, 1.4)))[..., None]
    return base._replace(diffuse=np.clip(d, 0, 1))


def planks(seed, t=1.0, across=8, colour=(0.33, 0.27, 0.20), gloss=0.12, paint=None, wear=0.0):
    """Planks running along u (the tile's rows are the planks' widths): grain, caulked seams, butt ends, nail heads. `paint`
    covers them in a colour, worn through to the wood where `wear` says."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:N, 0:N].astype(float)
    pw = N / across
    plank = np.floor(y / pw).astype(int)
    fy = (y % pw) / pw
    edge = np.minimum(fy, 1 - fy) * pw
    seam = np.exp(-(edge / 2.6) ** 2)
    shade = (0.78 + 0.4 * rng.random(across))[plank]
    grain = field(seed + 1, 1.6, ax=12.0, ay=1.0)                  # long along u
    fine = field(seed + 2, 0.7, ax=8.0, ay=1.0)
    d = np.array(colour)[None, None] * (shade * (1 + 0.16 * grain + 0.10 * fine))[..., None]
    h = -0.0018 * seam + 0.0005 * grain + 0.0004 * fine
    # butt ends, one or two to a plank, at random
    for p in range(across):
        for _ in range(1 + int(rng.random() < 0.5)):
            at = rng.random() * N
            m = (plank == p) * np.exp(-(((x - at + N / 2) % N - N / 2) / 2.2) ** 2)
            h -= 0.0015 * m
            seam = np.maximum(seam, m * 0.8)
            for nail in (-1, 1):
                nx = (at + nail * 0.022 * N) % N
                nm = (plank == p) * np.exp(-(((x - nx + N / 2) % N - N / 2) ** 2 + (y - (p + 0.5) * pw) ** 2) / 6.0)
                d *= (1 - 0.5 * nm)[..., None]
    d *= (1 - 0.6 * seam)[..., None]
    dirt = unit(field(seed + 3, 2.0))
    d = mix(d, np.array(colour) * 0.55, np.clip(dirt * 1.5 - 0.7, 0, 1))
    if paint is not None:
        worn = np.clip(unit(field(seed + 4, 1.4)) * 2.2 - 1.05 + wear, 0, 1) * np.clip(0.4 + 0.8 * seam + 0.3 * grain, 0, 1)
        coat = np.array(paint)[None, None] * (1 + 0.12 * field(seed + 5, 1.0) + 0.1 * grain)[..., None]
        d = mix(coat, d, np.clip(worn, 0, 1))
    refl = np.full((N, N), DIELECTRIC)
    return Map(np.clip(d, 0, 1), h, refl, gloss * (0.8 + 0.4 * unit(field(seed + 6, 1.5))))


def boards_vertical(seed, t=1.0, across=6, colour=(0.10, 0.14, 0.11), wear=0.2):
    """Painted boards on a cabin's side, running along u, dull paint chipped to grey wood."""
    return planks(seed, t, across, colour=(0.30, 0.26, 0.21), gloss=0.2, paint=colour, wear=wear)


def weave(seed, t=1.0, colour=(0.36, 0.34, 0.27), threads=96):
    """Canvas: a plain weave, dirty, with sun-bleached and soot streaks and a few stitched seams."""
    y, x = np.mgrid[0:N, 0:N].astype(float)
    p = N / threads
    a = np.sin(x / p * 2 * np.pi)
    b = np.sin(y / p * 2 * np.pi)
    over = ((np.floor(x / p).astype(int) + np.floor(y / p).astype(int)) % 2) == 0
    h = np.where(over, 0.5 * (a * a * 0 + 1) * (0.6 + 0.4 * b), 0.5 * (0.6 + 0.4 * a)) * 0.0007
    cloud = unit(field(seed, 2.2))
    d = tone(colour, N, seed + 1, coarse=0.28, fine=0.2) * (0.94 + 0.10 * over)[..., None]
    streak = unit(field(seed + 2, 1.6, ax=1.0, ay=12.0))
    d = mix(d, np.array(colour) * 0.6, np.clip(streak * 1.8 - 1.0, 0, 1) * 0.6)
    d = mix(d, np.array(colour) * 1.15 + 0.02, np.clip(cloud * 1.6 - 1.0, 0, 1) * 0.3)
    seam = np.exp(-(((y % (N / 2)) - 1) / 2.0) ** 2)                  # two seams across the tile
    d *= (1 - 0.3 * seam)[..., None]
    return Map(np.clip(d, 0, 1), h - 0.0004 * seam, DIELECTRIC, np.full((N, N), 0.08))


def rusty_iron(seed, t=1.0, base=(0.075, 0.068, 0.062), rust=(0.24, 0.11, 0.05), amount=0.6, gloss=0.25):
    cloud = unit(field(seed, 1.8))
    fine = field(seed + 1, 0.8)
    mask = np.clip((cloud - (1 - amount)) * 5, 0, 1)
    d = tone(base, N, seed + 2, 0.5, 0.4)
    d = mix(d, np.array(rust)[None, None] * (0.6 + 0.6 * unit(field(seed + 3, 1.0)))[..., None], mask * 0.9)
    h = 0.0006 * fine + 0.0012 * mask * unit(field(seed + 4, 1.2))
    g = gloss * (1 - 0.7 * mask) * (0.7 + 0.3 * unit(field(seed + 5, 1.4)))
    return Map(np.clip(d, 0, 1), h, DIELECTRIC * (1 + 0.5 * mask), g)


def engine(seed, t=1.0):
    """Machinery: black oily iron, rubbed bright where hands and moving parts wear it."""
    cloud = unit(field(seed, 1.6))
    worn = np.clip((unit(field(seed + 1, 1.2, ax=6.0, ay=1.0)) - 0.62) * 5, 0, 1)
    d = tone((0.045, 0.045, 0.047), N, seed + 2, 0.4, 0.4)
    d = mix(d, np.array((0.20, 0.20, 0.21)), worn * 0.7)
    oil = np.clip(unit(field(seed + 3, 2.0)) * 1.6 - 0.6, 0, 1)
    d *= (1 - 0.3 * oil)[..., None]
    refl = DIELECTRIC + (0.32 - DIELECTRIC) * worn
    return Map(np.clip(d, 0, 1), 0.0005 * field(seed + 4, 0.9), refl, 0.3 + 0.35 * worn + 0.2 * oil)


def funnel(seed, t=8.0, height_m=8.0):
    """A funnel's plating over its whole height, in the tile's rows (the tile is `t` metres high): soot black above,
    rust and grey paint below, a lighter band at the foot. Row r of the picture is the height (1 - r/N...) the mapping
    gives: a face at height z is in row frac(-z/t) * N."""
    h, seam, rivets, within = plating(t, 9, 1.5, 0.08, seed, bump=0.004)
    row = np.arange(N)[:, None] / N
    z = (t * (1 - row)) % t                                                # the height of each row, metres
    z = np.broadcast_to(z, (N, N))
    soot = np.clip((z - 5.2) / 1.6, 0, 1)                                  # black above 6.8 m, and thinning to 5 m
    cloud = unit(field(seed + 1, 2.0))
    streak = unit(field(seed + 2, 1.4, ax=1.0, ay=10.0))
    d = tone((0.22, 0.17, 0.13), N, seed + 3, 0.5, 0.3)                     # weathered red-brown lead paint
    r = np.clip(weep(seed + 4, rivets) * 1.2 + np.clip(cloud * 2 - 1.1, 0, 1), 0, 1)
    d = mix(d, np.array((0.25, 0.10, 0.04)) * (0.6 + 0.6 * streak)[..., None], r * 0.7)
    d = mix(d, np.array((0.035, 0.033, 0.031)) * (0.7 + 0.6 * cloud)[..., None], soot * (0.75 + 0.25 * streak))
    d = d * (1 - 0.35 * np.clip(z - 6.5, 0, 0.5)[..., None] * 0)                  # no more
    lead = np.clip(1 - np.abs(z - 2.95) / 0.12, 0, 1)                       # a collar at 2.95 m
    d = mix(d, np.array((0.06, 0.055, 0.05)), lead * 0.8)
    return Map(np.clip(d, 0, 1), h + 0.0005 * field(seed + 6, 0.9), DIELECTRIC * (1 + 0.4 * r), 0.22 * (1 - 0.6 * soot) + 0.06)


def wood(seed, t=1.0, colour=(0.30, 0.24, 0.17)):
    """Weathered oak, grey and checked, with the grain running along u."""
    grain = field(seed, 1.5, ax=14.0, ay=1.0)
    fine = field(seed + 1, 0.6, ax=8.0, ay=1.0)
    checks = np.clip(unit(field(seed + 2, 0.9, ax=20.0, ay=1.0)) * 3 - 2.3, 0, 1)
    d = np.array(colour)[None, None] * (1 + 0.18 * grain + 0.1 * fine)[..., None]
    d = mix(d, np.array(colour) * 0.3, checks * 0.7)
    d = mix(d, np.array((0.36, 0.34, 0.30)), np.clip(unit(field(seed + 3, 1.8)) * 1.4 - 0.7, 0, 0.6))
    return Map(np.clip(d, 0, 1), 0.0006 * grain - 0.0012 * checks, DIELECTRIC, 0.14 * (1 - 0.5 * checks))


def brass(seed, t=1.0):
    """Tarnished brass: a bare metal, dull."""
    cloud = unit(field(seed, 1.6))
    worn = np.clip((cloud - 0.55) * 3, 0, 1)
    d = mix(tone((0.42, 0.29, 0.10), N, seed + 1, 0.4, 0.3), np.array((0.15, 0.11, 0.05)), np.clip(1 - worn, 0, 1) * 0.5)
    refl = np.stack([np.full((N, N), 0.83), np.full((N, N), 0.62), np.full((N, N), 0.25)], -1) * (0.5 + 0.5 * worn)[..., None]
    return Map(np.clip(d, 0, 1), 0.0004 * field(seed + 2, 0.8), refl, 0.25 + 0.3 * worn)


def window(seed, t=0.5):
    """A cabin's window: dark glass, dirty, and glossy."""
    d = tone((0.03, 0.04, 0.045), N, seed, 0.3, 0.2)
    dust = np.clip(unit(field(seed + 1, 2.0)) * 1.3 - 0.6, 0, 1)
    d = mix(d, np.array((0.14, 0.14, 0.13)), dust * 0.5)
    return Map(np.clip(d, 0, 1), np.zeros((N, N)), DIELECTRIC, 0.75 * (1 - 0.6 * dust))


def mark(base_map, kind, seed, size=512):
    """The canvas or tarpaulin with a team's marking: the British roundel, the German cross, or, for a civilian, none."""
    img = Image.fromarray((np.array(Image.fromarray((np.clip(base_map.diffuse, 0, 1) * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS))))
    d = ImageDraw.Draw(img)
    c = size // 2
    s = size / 128.0
    if kind == 'team1':
        for radius, colour in ((58, (26, 42, 104)), (40, (220, 218, 208)), (22, (150, 32, 30))):
            d.ellipse((c - radius * s, c - radius * s, c + radius * s, c + radius * s), fill=colour)
    elif kind == 'team2':
        for half, thick, colour in ((60, 22, (214, 212, 204)), (56, 17, (18, 18, 18))):
            d.rectangle((c - half * s, c - thick * s, c + half * s, c + thick * s), fill=colour)
            d.rectangle((c - thick * s, c - half * s, c + thick * s, c + half * s), fill=colour)
    rgb = np.asarray(img).astype(float) / 255
    # the painted marking is a little rougher than the cloth that it is on: it is the same cloth, its paint worn
    wear = unit(field(seed, 1.6, n=size))
    if kind != 'civilian':
        rgb = rgb * (0.82 + 0.3 * wear)[..., None]
    m = Map(np.clip(rgb, 0, 1), np.array(Image.fromarray(base_map.height.astype(np.float32)).resize((size, size), Image.BILINEAR)),
            DIELECTRIC, np.full((size, size), 0.08))
    return m


def chars(m, seed):
    """The same material burnt: soot black, a little of its own colour left."""
    n = m.diffuse.shape[0]
    soot = 0.55 + 0.45 * unit(field(seed, 1.2, n=n))
    return np.clip(m.diffuse * 0.2 * soot[..., None], 0, 1)


def normal_map(height, tile):
    """RGB normal map: red along +u, green down the image, from a height in metres over a tile of `tile` metres."""
    n = height.shape[0]
    px = tile / n
    sx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * px)
    sy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * px)
    sx, sy = np.clip(sx, -1.2, 1.2), np.clip(sy, -1.2, 1.2)
    v = np.stack([-sx, -sy, np.ones_like(sx)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return Image.fromarray(np.clip(np.round(v * 127.5 + 127.5), 0, 255).astype(np.uint8), 'RGB')


def spec_map(reflectance, gloss):
    """The specularmap: the linear reflectance (a number, or a picture's worth of one or of three) as sRGB, and the gloss."""
    n = gloss.shape[0]
    r = np.asarray(reflectance, float)
    if r.ndim == 0:
        r = np.full((n, n), float(r))
    if r.ndim == 2:
        r = np.repeat(r[..., None], 3, -1)
    a = np.concatenate([srgb(r), np.clip(gloss, 0, 1)[..., None]], -1)
    return Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8), 'RGBA')


def write_jpeg(img, path, quality=90, subsampling=2):
    img.convert('RGB').save(path, quality=quality, subsampling=subsampling, optimize=True)


def write(directory, vessel, name, m, tile, metal=False, specularity=2.5, roughness=1.0, suffix=''):
    """The files of one material: `name.jpg`, `name_norm.jpg`, `name_spec.png`, `name.mat`."""
    os.makedirs(directory, exist_ok=True)
    size = m.diffuse.shape[0]
    write_jpeg(Image.fromarray((np.clip(m.diffuse, 0, 1) * 255 + 0.5).astype(np.uint8)), os.path.join(directory, name + '.jpg'))
    normal_map(m.height, tile).save(os.path.join(directory, name + '_norm.jpg'), quality=98, subsampling=0)
    spec_map(m.reflectance, m.gloss).save(os.path.join(directory, name + '_spec.png'), optimize=True)
    write_mat(directory, vessel, name, name, name + '_norm', name + '_spec', metal, specularity, roughness)


def write_mat(directory, vessel, name, diffuse, normal, spec, metal=False, specularity=2.5, roughness=1.0):
    text = '{\n\tdiffusemap vehicles/%s/%s\n\tnormalmap vehicles/%s/%s\n\tspecularmap vehicles/%s/%s\n' % (
        vessel, diffuse, vessel, normal, vessel, spec)
    text += '\troughness %g\n\tspecularity %g\n' % (roughness, specularity)
    if metal:
        text += '\tsurface "metal"\n'
    text += '}\n'
    open(os.path.join(directory, name + '.mat'), 'w').write(text)
