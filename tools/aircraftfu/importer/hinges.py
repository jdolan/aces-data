"""Each part's hinge from its geometry: the axis a control surface turns on is the line along its leading edge, found from the part's OBJ,
and the wheels turn on a line across their centre. Conventions follow the finished aircraft (the D.III's aircraft.json): ailerons and elevator
have an axis toward +y (left), the rudder's is [0, 0, 1]; travel in degrees for an input from -1 to 1."""
import numpy as np

TRAVEL = {
    'aileron-left': [[-1, 20], [0, 0], [1, -20]],
    'aileron-right': [[-1, -20], [0, 0], [1, 20]],
    'elevator': [[-1, -22], [0, 0], [1, 22]],
    'rudder': [[-1, -40], [1, 40]],
}
DRIVER = {'aileron-left': 'aileron', 'aileron-right': 'aileron', 'elevator': 'elevator', 'rudder': 'rudder'}


def read_vertices(path):
    """A part OBJ's vertices in game axes: the file writes `v X Z Y`, a game point (X, Y, Z)."""
    pts = []
    for line in open(path):
        if line.startswith('v '):
            a, b, c = (float(x) for x in line.split()[1:4])
            pts.append((a, c, b))
    return np.array(pts)


def leading_edge(pts, along, bins=12):
    """The points of greatest x (the nose is +x) in each of `bins` slices of the part along its span (axis `along`: 1 for y, 2 for z)."""
    lo, hi = pts[:, along].min(), pts[:, along].max()
    edges = np.linspace(lo, hi, bins + 1)
    out = []
    for k in range(bins):
        sel = pts[(pts[:, along] >= edges[k]) & (pts[:, along] <= edges[k + 1])]
        if len(sel):
            out.append(sel[sel[:, 0].argmax()])
    return np.array(out)


def fit_line(points):
    """-> (a point on the line, its direction), the first principal component."""
    c = points.mean(axis=0)
    u, s, vt = np.linalg.svd(points - c)
    return c, vt[0]


def hinge(stem, path):
    """-> dict pivot, axis, travel, driver for a control surface from its OBJ, and the fit's residual in metres (how straight the edge is).
    The fit uses the middle 60% of the span, where the edge is straight and not rounded off at the tip or the root. A rudder's or an elevator's
    axis is exactly vertical or across, as the finished aircraft's are: only its place is fitted."""
    pts = read_vertices(path)
    along = 2 if stem == 'rudder' else 1
    edge = leading_edge(pts, along)
    lo, hi = edge[:, along].min(), edge[:, along].max()
    mid = edge[(edge[:, along] >= lo + 0.2 * (hi - lo)) & (edge[:, along] <= hi - 0.2 * (hi - lo))]
    if len(mid) < 3:
        mid = edge
    if stem in ('rudder', 'elevator'):
        d = np.array([0.0, 0.0, 1.0]) if stem == 'rudder' else np.array([0.0, 1.0, 0.0])
        c = np.array([np.median(mid[:, 0]), pts[:, 1].mean(), pts[:, 2].mean()]) if stem == 'rudder' else \
            np.array([np.median(mid[:, 0]), 0.0, np.median(mid[:, 2])])
        residual = float(np.median(np.abs(mid[:, 0] - c[0])))
        pivot = c
    else:
        c, d = fit_line(mid)
        if d[along] < 0:
            d = -d
        residual = float(np.abs(np.cross(mid - c, d)).max())
        t = ((pts[:, along].min() + pts[:, along].max()) / 2 - c[along]) / d[along]
        pivot = c + d * t
    return dict(pivot=[round(float(x), 4) for x in pivot], axis=[round(float(x), 4) for x in d], travel=TRAVEL[stem], driver=DRIVER[stem],
                residual=residual)


def wheels(path):
    """-> pivot (the middle of the wheels' bounds at the axle's height), axis [0, 1, 0] and the radius of one wheel."""
    pts = read_vertices(path)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    radius = float(max(hi[0] - lo[0], hi[2] - lo[2]) / 2)
    return dict(pivot=[round(float((lo[0] + hi[0]) / 2), 4), 0, round(float((lo[2] + hi[2]) / 2), 4)], axis=[0, 1, 0], radius=round(radius, 4),
                driver='wheels', lowest=float(lo[2]), track=float(hi[1] - lo[1]) - 2 * 0)
