"""The small pieces the ground sheets are laid from (blender/ground3d.py), as 3D Builds shapes (gb/pd.py): churned mud,
crazed earth, sods, tussocks, pebbles, flagstones, boards, ripples, crust; and the little country of the march map.

Ground is drawn in tiles, like terrain: 1 unit is one battle tile (a metre in the part files), +Y north, +Z up. A pixel
of a sheet is 1/128 tile, about 0.008, so nothing here is finer than half of that. A piece lies on z = 0 round its own
origin; its rim dives under, so that pieces laid over one another make one land. No weapon is modelled here.
"""
import math

import bpy
from mathutils import Vector

from . import pd as PD
from .grit import _G, flat as grit_flat
from .mat import _maprange, _math, _mix, hexlin as _hexlin

TAU = 2.0 * math.pi
FAMILY = 'ground'
SPAN = 8.0          # tiles across a sheet


SAT = 0.74          # the house grade (AgX, high contrast) deepens colour: ground is written a little greyer than its hex


def hexlin(h, keep=None):
    c = _hexlin(h)
    y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    return tuple(y + (v - y) * (SAT if keep is None else keep) for v in c)


def V(*a):
    return Vector(a)


def _rn(r, s):
    return r.uniform(-s, s)


# ================================================================ plain geometry
def clip(poly, n, h):
    """The part of a convex polygon where p . n <= h."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        a, b = p[0] * n[0] + p[1] * n[1] - h, q[0] * n[0] + q[1] * n[1] - h
        if a <= 0:
            out.append(p)
        if (a < 0 < b) or (b < 0 < a):
            t = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def cells(pts, reach, wrap=None):
    """Voronoi cells of flat points, each a convex polygon round its own point. wrap: the period of both axes."""
    out = []
    for i, p in enumerate(pts):
        poly = [(-reach, -reach), (reach, -reach), (reach, reach), (-reach, reach)]
        for j, q in enumerate(pts):
            for ox in ((-wrap, 0.0, wrap) if wrap else (0.0,)):
                for oy in ((-wrap, 0.0, wrap) if wrap else (0.0,)):
                    d = (q[0] + ox - p[0], q[1] + oy - p[1])
                    L2 = d[0] * d[0] + d[1] * d[1]
                    if L2 < 1e-9 or L2 > 5.7 * reach * reach:
                        continue
                    poly = clip(poly, d, L2 / 2)
                    if not poly:
                        break
        out.append(poly)
    return out


def shrink(poly, by):
    """A convex polygon with every side moved in by `by`; None if nothing is left."""
    out = list(poly)
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        ex, ey = q[0] - p[0], q[1] - p[1]
        L = math.hypot(ex, ey)
        if L < 1e-9:
            continue
        n = (ey / L, -ex / L)
        out = clip(out, n, p[0] * n[0] + p[1] * n[1] - by)
        if len(out) < 3:
            return None
    clean = [p for i, p in enumerate(out) if math.dist(p, out[i - 1]) > 0.006]
    return clean if len(clean) >= 3 else None


def area(poly):
    return 0.5 * abs(sum(poly[i - 1][0] * p[1] - p[0] * poly[i - 1][1] for i, p in enumerate(poly)))


def ragged(poly, r, by=0.008, step=0.06):
    """A polygon's sides broken into short lengths that wander: a worn or snapped edge."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        L = math.dist(p, q)
        n = max(1, int(L / step))
        for k in range(n):
            t = k / n
            w = min(by if k else by * 0.6, 0.22 * L / n, 0.22 * math.dist(p, poly[i - 1]))      # never so far that it crosses itself
            out.append((p[0] + (q[0] - p[0]) * t + _rn(r, w), p[1] + (q[1] - p[1]) * t + _rn(r, w)))
    return out


def everywhere(by, rough, size=4.0, blend=None):
    """Dent a whole piece: bumps and hollows `rough` wide."""
    return PD.raise_(PD.ball((0, 0, 0), size), by=by, rough=rough, blend=blend if blend else rough * 0.6)


def dots(points, d, blend=None, down=False):
    """The same ball at every point. down: each is dropped onto the surface below it."""
    return (f'ball([{", ".join(PD._pt(p) for p in points)}], d: {PD._size(d)}' + (f', blend: {PD._n(blend)}' if blend else '')
            + (', toward: [0, 0, -1]' if down else '') + ')')


# ================================================================ earth
def dome(r, R, top=0.012, deep=0.075, n=6):
    """A patch of land: low swells whose rims go under. R: how far it reaches."""
    out = [PD.ball((0, 0, top - deep), (2.0 * R, 1.84 * R, 2 * deep))]
    for k in range(n):
        a = TAU * (k + r.random() * 0.7) / n
        q = R * r.uniform(0.36, 0.56)
        s = R * r.uniform(0.62, 0.95)
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), top - deep - r.uniform(0.0, 0.012)), (s * 1.25, s, 2 * deep), blend=0.05))
    return out


def print_of(r, at, yaw, L=0.165, hoof=False, deep=0.017):
    """A boot's print or a hoof's, trodden and half filled in: the mud it squeezed up round it, then the hollow."""
    w = L * 0.4
    p = dict(at=tuple(at), turn=(0, 0, yaw))
    if hoof:
        L *= 0.62
        body = [PD.ball((0, 0, 0), (L, L * 1.05, 0.12)), PD.ball((0, -L * 0.34, 0), (L * 0.7, L * 0.5, 0.12))]
        rim = PD.ball((_rn(r, 0.01), 0.03, 0), (L * 1.6, L * 1.3, 0.14))
    else:
        body = [PD.ball((0, L * 0.16, 0), (w, L * 0.66, 0.12)), PD.ball((0, -L * 0.32, 0), (w * 0.8, L * 0.34, 0.12), blend=0.004)]
        rim = PD.ball((_rn(r, 0.012), _rn(r, 0.02), 0), (w * 1.7, L * 1.25, 0.14))
    return [PD.raise_(PD.group([rim], **p), by=r.uniform(0.003, 0.008) * (0.35 if hoof else 1.0), blend=0.035),
            PD.raise_(PD.group(body, **p), by=-deep * r.uniform(0.7, 1.15), blend=r.uniform(0.014, 0.024))]


def mud(r, R=0.82, prints=4, clods=60, hoofs=2, ruts=1, lump=1.0):
    """Churned mud: heaved lumps and slumped hollows, clods, the prints of boots and hooves, a dragged furrow."""
    out = dome(r, R)
    for _ in range(int(9 * lump)):
        a, q = r.uniform(0, TAU), R * 0.72 * math.sqrt(r.random())
        s = r.uniform(0.1, 0.24)
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), 0.0), (s * r.uniform(1.0, 1.6), s, r.uniform(0.03, 0.06) * lump), turn=(0, 0, r.uniform(0, 180)), blend=0.03))
    for _ in range(ruts):
        a = r.uniform(0, TAU)
        d, n = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        o = n * _rn(r, 0.3)
        P = [o + d * t + n * _rn(r, 0.03) + V(0, 0, 0.012) for t in (-0.5, -0.24, 0.0, 0.25, 0.48)]
        for s in (-1, 1):
            out.append(PD.limb([p + n * s * 0.05 + V(0, 0, -0.008) for p in P], [(0.05, 0.05, 0.03)] * 5, blend=0.03))
        out.append(PD.cut(PD.limb([p + V(0, 0, 0.022) for p in P], [0.02, 0.07, 0.08, 0.065, 0.016]), blend=0.035))
    out.append(everywhere(0.017 * lump, 0.17, blend=0.08))
    for k in range(prints + hoofs):
        a, q = r.uniform(0, TAU), R * 0.66 * math.sqrt(r.random())
        out += print_of(r, (q * math.cos(a), q * math.sin(a), 0.004), r.uniform(0, 360), hoof=k >= prints)
    for _ in range(clods):
        a, q = r.uniform(0, TAU), R * 0.86 * math.sqrt(r.random())
        s = 0.016 + 0.045 * r.random() ** 2.4
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), 0.004 - 0.1 * (q / R) ** 4 * 0.5), (s * r.uniform(1, 1.5), s, s * 0.7), turn=(0, 0, r.uniform(0, 180)), blend=0.006))
    out += [everywhere(0.0075, 0.07, blend=0.045), everywhere(0.0026, 0.028, blend=0.018)]
    return out


def pack(r, R=0.82, prints=3, stones=26):
    """Trodden earth: flat, scuffed, small stones beaten in flush."""
    out = dome(r, R, top=0.008, deep=0.055)
    out.append(everywhere(0.008, 0.2, blend=0.1))
    for k in range(prints):
        a, q = r.uniform(0, TAU), R * 0.66 * math.sqrt(r.random())
        out += print_of(r, (q * math.cos(a), q * math.sin(a), 0.008), r.uniform(0, 360), hoof=r.random() < 0.25, deep=0.009)
    for _ in range(stones):
        a, q = r.uniform(0, TAU), R * 0.8 * math.sqrt(r.random())
        s = 0.018 + 0.04 * r.random() ** 2
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), 0.002 - 0.05 * (q / R) ** 4), (s * r.uniform(1, 1.6), s, 0.024), turn=(0, 0, r.uniform(0, 180)), blend=0.004))
    for _ in range(4):                  # scuffs
        a, q, b = r.uniform(0, TAU), R * 0.7 * math.sqrt(r.random()), r.uniform(0, TAU)
        c = V(q * math.cos(a), q * math.sin(a), 0.0)
        d = V(math.cos(b), math.sin(b), 0) * r.uniform(0.05, 0.13)
        out.append(PD.raise_(PD.limb([c - d, c + V(_rn(r, 0.02), _rn(r, 0.02), 0), c + d], [(0.012, 0.012, 0.08), (0.034, 0.034, 0.08), (0.014, 0.014, 0.08)]), by=-0.006, blend=0.02))
    out += [everywhere(0.0045, 0.055, blend=0.03), everywhere(0.0028, 0.022, blend=0.014)]
    return out


def craze(r, R=0.62, size=0.15, gap=0.012):
    """Mud dried and shrunk into plates, each curled a little at its edges and tipped its own way."""
    n = int(3.1 * R * R / (size * size))
    pts = []
    while len(pts) < n:
        a, q = r.uniform(0, TAU), R * math.sqrt(r.random())
        p = (q * math.cos(a), q * math.sin(a))
        if all(math.dist(p, o) > size * 0.62 for o in pts) or r.random() < 0.02:
            pts.append(p)
    out = [PD.ball((0, 0, -0.068), (2.1 * R, 2.0 * R, 0.1))]
    for p, c in zip(pts, cells(pts, size * 1.3)):
        c = shrink(c, gap / 2 * r.uniform(0.6, 1.6)) if c else None
        if not c:
            continue
        q = math.hypot(*p) / R
        z = -0.012 - 0.045 * q ** 3 + _rn(r, 0.003)
        out.append(PD.slab(ragged(c, r, 0.004, 0.05), 0.034, on='xy', round=0.01, at=(*p, z), turn=(_rn(r, 3), _rn(r, 3), 0), blend=0.0015))
        out.append(PD.raise_(PD.ball((*p, z + 0.017), (size * 0.75, size * 0.75, 0.05)), by=-0.004, blend=size * 0.3))
    out += [everywhere(0.0035, 0.06, blend=0.035), everywhere(0.002, 0.02, blend=0.012)]
    return out


def clod(r, s=0.08):
    """A clod of earth turned up and broken: lumps stuck together, its skin crumbling."""
    out = [PD.ball((0, 0, 0.1 * s), (s * 1.1, s * 0.85, s * 0.7))]
    for _ in range(9):
        d = V(_rn(r, 1), _rn(r, 1), r.uniform(-0.2, 0.8)).normalized()
        out.append(PD.ball(V(d.x * 0.42 * s, d.y * 0.34 * s, 0.1 * s + d.z * 0.26 * s), s * r.uniform(0.26, 0.5), blend=0.08 * s))
    out += [everywhere(0.07 * s, 0.3 * s), everywhere(0.03 * s, 0.13 * s)]
    return out


def sod(r, R=0.34, h=0.05):
    """A cushion of old turf the wear has left standing: a mossy, tufted top, a crumbling edge."""
    out = [PD.ball((0, 0, 0), (1.5 * R, 1.35 * R, 1.55 * h))]
    n = 11
    lumps = [(0.0, 0.0, 1.3 * R)] * 5
    for k in range(n):
        a = TAU * (k + r.random() * 0.8) / n
        q = R * r.uniform(0.42, 0.74)
        s = R * r.uniform(0.42, 0.72)
        lumps.append((q * math.cos(a), q * math.sin(a), s))
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), -0.004), (s * 1.2, s, 1.5 * h * r.uniform(0.75, 1.1)), turn=(0, 0, r.uniform(0, 180)), blend=0.03))
    out.append(everywhere(0.011, 0.09, blend=0.05))
    for s, m in ((0.034, 60), (0.022, 130), (0.015, 150)):      # the nap: moss and the stubs of grass
        pts = []
        for _ in range(m):
            a, (x, y, q) = r.uniform(0, TAU), r.choice(lumps)
            q *= 0.45 * math.sqrt(r.random())
            pts.append((x + q * math.cos(a), y + q * math.sin(a), 0.3))
        out.append(dots(pts, (s, s, s * 0.9), blend=0.005, down=True))
    out.append(everywhere(0.005, 0.024, blend=0.014))
    return out


def moss(r, R=0.12, n=46):
    """Moss in cushions: a crowd of small domes, big in the middle, thinning to a ragged edge."""
    out = []
    for k in range(n):
        a, q = r.uniform(0, TAU), R * min(1.0, abs(r.gauss(0, 0.48)))
        s = R * (0.2 + 0.34 * math.exp(-(q / R) ** 2 * 3)) * r.uniform(0.7, 1.2)
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), 0.0), (s, s * r.uniform(0.8, 1), s * 0.85), blend=0.005))
    out.append(everywhere(0.0035, 0.014, blend=0.008))
    return out


# ================================================================ stones
def pebble(r, s=0.06):
    """A river pebble: an egg with a flat or two worn on it."""
    q = (s * r.uniform(1.05, 1.45), s * r.uniform(0.8, 1.0), s * r.uniform(0.5, 0.7))
    out = [PD.ball((0, 0, 0.12 * s), q), everywhere(0.05 * s, 0.6 * s)]
    for _ in range(3):
        d = V(_rn(r, 1), _rn(r, 1), r.uniform(0.0, 1.0)).normalized()
        k = 0.5 / math.sqrt(sum((d[i] / q[i]) ** 2 for i in range(3)))
        out.append(PD.cut(PD.ball(V(0, 0, 0.12 * s) + d * (k + 1.36 * s), 3.0 * s), blend=0.14 * s))
    out.append(everywhere(0.012 * s, 0.14 * s))
    return out


def shard(r, s=0.1, flat=0.6, n=12, spall=5):
    """A stone broken off a crag: planes cut through a lump, spalled along its edges."""
    q = (s * 1.3, s, s * flat)
    sq = [(-s * 2, -s * 2), (s * 2, -s * 2), (s * 2, s * 2), (-s * 2, s * 2)]
    out = [PD.ball((0, 0, 0.1 * s), tuple(1.2 * c for c in q))]
    for k in range(n):
        d = V(_rn(r, 1), _rn(r, 1), r.uniform(-0.15, 1.1)).normalized()
        h = 0.5 / math.sqrt(sum((d[i] / q[i]) ** 2 for i in range(3))) * r.uniform(0.74, 1.02)
        e = d.to_track_quat('Z', 'Y').to_euler('XYZ')
        out.append(PD.cut(PD.slab(sq, 2 * s, on='xy', at=V(0, 0, 0.1 * s) + d * (h + s), turn=tuple(math.degrees(a) for a in e)), blend=0.02 * s + 0.0008))
    for _ in range(spall):
        a = r.uniform(0, TAU)
        out.append(PD.cut(PD.ball((0.62 * s * math.cos(a), 0.5 * s * math.sin(a), (0.1 + 0.5 * flat) * s), 0.36 * s * r.uniform(0.6, 1.2)), blend=0.03 * s))
    out += [everywhere(0.028 * s, 0.24 * s), everywhere(0.01 * s, 0.09 * s)]
    return out


def slate(r, s=0.3):
    """A flat stone lying in the ground, only its worn back showing, a crack across it."""
    k = r.randint(4, 6)
    long_ = r.uniform(1.15, 1.6)
    poly = []
    for i in range(k):
        a = TAU * (i + _rn(r, 0.3)) / k
        q = s * 0.5 * r.uniform(0.75, 1.15)
        poly.append((q * math.cos(a) * long_, q * math.sin(a)))
    out = [PD.slab(ragged(poly, r, 0.009, 0.05), 0.09, on='xy', round=0.03, at=(0, 0, -0.012), turn=(_rn(r, 4), _rn(r, 4), 0)),
           PD.raise_(PD.ball((_rn(r, 0.05), _rn(r, 0.05), 0.03), (s * 0.7, s * 0.6, 0.1)), by=-0.006, blend=0.07)]
    out.append(PD.cut(PD.slab([(-s, 0.06), (s, 0.12), (s, s), (-s, s)], 0.03, on='xy', at=(0, 0, 0.042), turn=(2, 0, r.uniform(0, 360))), blend=0.003))
    out += [everywhere(0.007, 0.075, blend=0.04), everywhere(0.003, 0.022, blend=0.012)]
    a = r.uniform(0, TAU)
    d, n = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
    out.append(PD.cut(PD.limb([d * (s * t) + n * _rn(r, 0.028) + V(0, 0, 0.04) for t in (-0.7, -0.35, -0.05, 0.25, 0.62)], [(0.011, 0.011, 0.05)] * 5), blend=0.002))
    return out


# ================================================================ what grows
def tuft(r, n=62, L=(0.05, 0.15), w=0.0112, base=0.062, wind=0.85, rise=(0.3, 1.2)):
    """A tussock seen from above: leaves bursting from one root and bowing outward, more of them down the wind (+X)."""
    out = [PD.ball((0, 0, -0.008), (base * 2.2, base * 1.7, 0.026))]
    for k in range(n):
        az = r.uniform(0, TAU)
        d = V(math.cos(az) + wind, math.sin(az), 0)
        Lk = r.uniform(*L) * min(1.2, 0.5 + 0.4 * d.length)
        d.normalize()
        side = V(-d.y, d.x, 0) * _rn(r, 0.35)
        q, t = base * math.sqrt(r.random()), r.uniform(0, TAU)
        o = V(1.15 * q * math.cos(t) - base * 0.4, q * math.sin(t), 0)
        a = r.uniform(*rise)                    # how steeply it leaves the root
        pts, ds = [], []
        for j in range(5):
            u = j / 4.0
            z = Lk * (math.sin(a) * u - (0.32 + 0.55 * math.sin(a)) * u * u)
            x = Lk * (math.cos(a) * u + (1 - math.cos(a)) * u * u)
            pts.append(o + d * x + side * (Lk * u * u) + V(0, 0, max(0.004, z + 0.008)))
            k_ = (0.7, 1.0, 0.85, 0.55, 0.22)[j]
            ds.append((max(w * k_, 0.0035), max(w * k_, 0.0035), max(0.4 * w * k_, 0.0032)))
        out.append(PD.limb(pts, ds, blend=0.0012))
    return out


def lawn(r, R=0.19, n=170, L=(0.03, 0.075), w=0.0105, wind=0.5):
    """Short rough grass, thick as a pelt, lying down the wind."""
    out = []
    for k in range(n):
        a, q = r.uniform(0, TAU), R * r.random() ** 0.6
        o = V(q * math.cos(a), q * math.sin(a), 0.0)
        b = r.gauss(0, 0.9)
        d = V(math.cos(b) + wind * 0.4, math.sin(b), 0).normalized()
        Lk = r.uniform(*L)
        h = r.uniform(0.25, 0.6) * Lk
        pts = [o + V(0, 0, -0.004), o + d * Lk * 0.35 + V(0, 0, h * 0.8), o + d * Lk * 0.75 + V(0, 0, h), o + d * Lk + V(_rn(r, 0.008), _rn(r, 0.008), h * 0.6)]
        out.append(PD.limb(pts, [(w, w, 0.005), (w, w, 0.0045), (w * 0.7, w * 0.7, 0.004), (0.0034, 0.0034, 0.0034)], blend=0.001))
    return out


def straw(r, n=15, L=(0.12, 0.3), w=0.0075, heads=0.5):
    """Last year's stalks, dead and blown flat, some with their seed heads."""
    out = []
    for k in range(n):
        az = r.gauss(0, 0.42)
        d = V(math.cos(az), math.sin(az), 0)
        side = V(-d.y, d.x, 0)
        Lk, bow = r.uniform(*L), _rn(r, 0.12)
        o = V(_rn(r, 0.1) - 0.1, _rn(r, 0.11), 0)
        h = r.uniform(0.015, 0.05)
        kink = r.random() < 0.35
        pts = []
        for j in range(5):
            u = j / 4.0
            pts.append(o + d * Lk * u + side * (bow * Lk * u * u + (0.05 * (u - 0.5) if kink and u > 0.5 else 0)) + V(0, 0, 0.004 + h * math.sin(math.pi * min(u * 0.8, 1))))
        out.append(PD.limb(pts, [w, w, w * 0.8, w * 0.65, 0.004], blend=0.001))
        if r.random() < heads:
            t = (pts[-1] - pts[-2]).normalized()
            for j in range(6):
                out.append(PD.ball(pts[-1] - t * 0.0085 * j + side * 0.004 * (-1) ** j, (0.0105, 0.0105, 0.009), blend=0.001))
    return out


def rosette(r, n=9, L=(0.06, 0.11), w=0.36):
    """A dock or plantain flat on the ground: broad ribbed leaves in a whorl, eaten and torn."""
    out = [PD.ball((0, 0, 0.0), (0.03, 0.03, 0.02))]
    for k in range(n):
        az = 137.5 * k + _rn(r, 14)
        Lk = r.uniform(*L) * (1.0 - 0.45 * k / n)
        z = 0.006 + 0.0035 * k
        c = r.uniform(0.05, 0.2)
        pts, ds = [(0.0, 0, 0)], [(0.008, 0.008, 0.007)]
        for u in (0.25, 0.5, 0.75, 0.92, 1.0):
            q = math.sin(math.pi * (0.12 + 0.84 * u) ** 0.9) ** 0.75
            pts.append((Lk * u, _rn(r, 0.004), Lk * (0.5 * c * u + 0.12 * u - (c + 0.18) * u * u)))
            ds.append((Lk * 0.26, max(0.006, Lk * w * q), 0.0055))
        leaf = [PD.limb(pts, ds), PD.limb([(0, 0, 0.003), (Lk * 0.5, 0, Lk * (0.06 - 0.02) + 0.004), (Lk * 0.93, 0, -Lk * c * 0.3 + 0.002)], [0.007, 0.006, 0.004], blend=0.002)]
        if r.random() < 0.4:
            leaf.append(PD.cut(PD.ball((Lk * r.uniform(0.5, 0.9), _rn(r, 1) and math.copysign(Lk * w * 0.5, _rn(r, 1)), 0), (Lk * 0.2, Lk * 0.2, 0.1)), blend=0.001))
        out.append(PD.group(leaf, at=(0, 0, z), turn=(_rn(r, 10), 0, az), blend=0.001))
    return out


def frond(r, L=0.24, pairs=9, wide=0.4, droop=0.3):
    """Bracken lying over: one frond from the origin along +X, leaflets in pairs shortening to its tip."""
    out = []
    bow = _rn(r, 0.25)

    def at(u):
        return V(L * u, bow * L * u * u, 0.012 + L * (0.42 * u - (0.42 + droop * 0.4) * u * u))
    out.append(PD.limb([at(u) for u in (0, 0.25, 0.5, 0.75, 1.0)], [0.0085, 0.0075, 0.006, 0.0045, 0.0036]))
    for k in range(pairs):
        u = 0.16 + 0.8 * (k + 0.5) / pairs
        p, t = at(u), (at(min(1, u + 0.05)) - at(u - 0.05)).normalized()
        s = V(-t.y, t.x, 0).normalized()
        q = L * wide * (1 - u) ** 0.8 * (0.6 + 0.4 * min(1, u * 5)) + 0.012
        for sg in (-1, 1):
            if r.random() < 0.05:
                continue
            e = p + s * sg * q + t * q * 0.42 + V(0, 0, -q * r.uniform(0.1, 0.3))
            m = p.lerp(e, 0.5) + V(0, 0, q * 0.05)
            wv = L / pairs * 0.78
            out.append(PD.limb([p, m, e], [(wv * 0.7, wv * 0.7, 0.0045), (wv, wv, 0.0045), (0.0045, 0.0045, 0.004)], blend=0.001))
    return out


def bracken(r, n=5, L=(0.18, 0.3)):
    out = [PD.ball((0, 0, 0), (0.03, 0.03, 0.025))]
    for k in range(n):
        out.append(PD.group(frond(r, r.uniform(*L)), at=(0, 0, 0.004 * k), turn=(_rn(r, 8), _rn(r, 6), 360.0 * k / n + _rn(r, 24)), blend=0.001))
    return out


def duckweed(r, R=0.13, n=190):
    """Weed on standing water: a raft of small round leaves, its edge adrift."""
    out = []
    for s, m in ((0.024, n), (0.015, n // 2)):
        pts = []
        for _ in range(m):
            a, q = r.uniform(0, TAU), R * min(1.15, abs(r.gauss(0, 0.5)))
            pts.append((q * math.cos(a) * 1.3, q * math.sin(a), r.uniform(0.0, 0.003)))
        out.append(dots(pts, (s, s, 0.007), blend=0.0008))
    return out


# ================================================================ litter
def leaf(r, L=0.055, lobes=2, w=0.62):
    """A fallen leaf, curled as it dried."""
    pts, ds = [(-L * 0.72, 0, 0.004), (-L * 0.5, 0, 0.005)], [0.004, 0.0042]
    n = 3 + 2 * lobes
    c = r.uniform(0.12, 0.4)
    for k in range(n):
        u = (k + 0.5) / n
        q = math.sin(math.pi * (0.1 + 0.86 * u) ** 0.85) ** 0.7 * (1.0 if k % 2 == 0 or not lobes else 0.66)
        pts.append((L * (u - 0.5), _rn(r, 0.002), 0.006 + c * L * (2 * u - 1) ** 2 * (1 if r.random() < 0.8 else 0.4)))
        ds.append((L * 0.9 / n, max(0.006, L * w * q), 0.0042))
    return [PD.limb(pts, ds), PD.raise_(PD.limb([(-L * 0.45, 0, 0.012), (L * 0.42, 0, 0.012)], (0.004, 0.004, 0.05)), by=-0.0012, blend=0.002)]


def twig(r, L=0.3, thick=0.016, forks=3):
    """A dead twig: crooked, knotted, its side shoots snapped short."""
    P = []
    y = 0.0
    for k in range(6):
        y += _rn(r, 0.022) * L / 0.3
        P.append(V(-L / 2 + L * k / 5, y, thick * 0.3 + _rn(r, 0.004)))
    D = [thick * (1.0 - 0.55 * k / 5) * r.uniform(0.9, 1.1) for k in range(6)]
    out = [PD.limb(P, D)]
    for _ in range(forks):
        k = r.randint(1, 4)
        s = r.choice((-1, 1))
        q = r.uniform(0.12, 0.34) * L
        p = P[k].lerp(P[k + 1], r.random())
        e = p + V(q * 0.72, s * q * 0.7, 0.012)
        out.append(PD.limb([p, p.lerp(e, 0.5) + V(0, s * 0.008, 0.004), e], [D[k] * 0.75, D[k] * 0.55, max(0.004, D[k] * 0.3)], blend=0.004))
        out.append(PD.ball(p, D[k] * 1.35, blend=0.006))
    out.append(everywhere(0.0018, 0.02))
    return out


def needles(r, R=0.12, n=95, L=(0.035, 0.065)):
    """Conifer needles fallen in drifts, two by two."""
    out = []
    lay = r.uniform(0, TAU)
    for _ in range(n):
        a, q = r.uniform(0, TAU), R * min(1.3, abs(r.gauss(0, 0.55)))
        b = lay + r.gauss(0, 0.8)
        o = V(q * math.cos(a) * 1.3, q * math.sin(a), 0.002 + 0.008 * r.random())
        d = V(math.cos(b), math.sin(b), 0) * r.uniform(*L)
        s = V(-d.y, d.x, 0) * _rn(r, 0.2)
        out.append(PD.limb([o, o + d * 0.5 + s * 0.5 + V(0, 0, 0.003), o + d], [0.0048, 0.0052, 0.0034], blend=0.0006))
    return out


def root(r, L=1.3, thick=0.1, arms=4):
    """A tree's root breaking the ground: it winds, forks, and goes under again at both ends."""
    n = 8
    P, D = [], []
    y, dy = 0.0, _rn(r, 0.05)
    for k in range(n):
        u = k / (n - 1)
        dy = 0.6 * dy + _rn(r, 0.075)
        y += dy
        z = -0.012 + 0.03 * math.sin(math.pi * u) + _rn(r, 0.016)
        if k in (0, n - 1):
            z = -0.09
        P.append(V(L * (u - 0.5), y, z))
        D.append(thick * (1.0 - 0.62 * u) * r.uniform(0.86, 1.14))
    out = [PD.limb(P, D)]
    for j in range(arms):
        k = r.randint(1, n - 3)
        s = 1 if j % 2 else -1
        p = P[k].lerp(P[k + 1], r.random())
        q = r.uniform(0.2, 0.42) * L
        a = p + V(q * 0.4, s * q * 0.34, -0.004)
        b = p + V(q * 0.8, s * q * r.uniform(0.35, 0.6), -0.012)
        c = p + V(q * 1.1, s * q * r.uniform(0.5, 0.9), -0.06)
        out.append(PD.limb([p, a, b, c], [D[k] * 0.72, D[k] * 0.52, D[k] * 0.36, 0.012], blend=0.02))
    for j in range(6):                  # the bark's strands, twisting along it
        ph = r.uniform(0, TAU)
        pts = []
        for k in range(1, n - 1):
            a = ph + k * 0.45
            pts.append(P[k] + V(0, math.cos(a), abs(math.sin(a))) * D[k] * 0.47)
        out.append(PD.limb(pts, [max(0.007, D[k] * 0.17) for k in range(1, n - 1)], blend=0.006))
    out += [everywhere(0.005, 0.06, blend=0.03), everywhere(0.0024, 0.02, blend=0.012)]
    return out


def bone(r, kind='long', L=0.17):
    """What a grave gives back: a long bone, a rib, a few small ones. Half sunk, weathered."""
    if kind == 'long':
        t = L * 0.1
        out = [PD.limb([(-L / 2, 0, 0.004), (-L * 0.2, _rn(r, 0.004), 0.008), (L * 0.2, _rn(r, 0.004), 0.008), (L / 2, 0, 0.004)], [t * 1.3, t * 0.95, t * 0.95, t * 1.35])]
        for s in (-1, 1):
            for q in (-1, 1):
                out.append(PD.ball((s * L * 0.51, q * t * 0.55, 0.005), (t * 1.3, t * 1.15, t * 1.1), blend=0.006))
    elif kind == 'rib':
        out = [PD.limb([(L * 0.62 * math.cos(a), L * 0.62 * math.sin(a) - L * 0.4, 0.004 + 0.012 * math.sin(a)) for a in [math.radians(18 + 26 * k) for k in range(6)]],
                       [(0.012, 0.012, 0.009), (0.016, 0.016, 0.01), (0.017, 0.017, 0.01), (0.017, 0.017, 0.01), (0.015, 0.015, 0.01), 0.014])]
    else:
        out = []
        for _ in range(5):
            c = V(_rn(r, L * 0.5), _rn(r, L * 0.4), 0.005)
            a = r.uniform(0, TAU)
            d = V(math.cos(a), math.sin(a), 0) * r.uniform(0.012, 0.02)
            out.append(PD.group([PD.limb([c - d, c, c + d], [0.013, 0.008, 0.012])], blend=0.0015))
    out += [everywhere(0.0014, 0.018), PD.cut(PD.ball((L * 0.12, L * 0.03, 0.02), (0.02, 0.012, 0.016)), blend=0.002)]
    return out


# ================================================================ laid floors
def flag(r, w, h, crack=0.0, thick=0.1):
    """One paving stone, centred: hollowed by feet, its corners rounded and chipped, perhaps broken across."""
    a, b = w / 2, h / 2
    j = 0.012
    poly = [(-a + _rn(r, j), -b + _rn(r, j)), (a + _rn(r, j), -b + _rn(r, j)), (a + _rn(r, j), b + _rn(r, j)), (-a + _rn(r, j), b + _rn(r, j))]
    out = [PD.slab(ragged(poly, r, 0.0045, 0.075), thick, on='xy', corner=0.014, round=0.022, at=(0, 0, -thick / 2))]
    out.append(PD.raise_(PD.ball((_rn(r, w * 0.1), _rn(r, h * 0.1), 0), (w * 0.8, h * 0.75, 0.12)), by=-r.uniform(0.004, 0.012), blend=min(w, h) * 0.3))
    for _ in range(r.randint(1, 4)):            # knocked corners and edges
        if r.random() < 0.5:
            c = (r.choice((-a, a)), r.choice((-b, b)))
        else:
            c = (_rn(r, a), r.choice((-b, b))) if r.random() < 0.6 else (r.choice((-a, a)), _rn(r, b))
        s = r.uniform(0.035, 0.1)
        out.append(PD.cut(PD.ball((c[0], c[1], 0.012), (s * r.uniform(1, 1.6), s, s * 0.7), turn=(0, 0, r.uniform(0, 180))), blend=0.006))
    for _ in range(r.randint(0, 2)):            # a flake gone from the face
        out.append(PD.cut(PD.ball((_rn(r, a * 0.7), _rn(r, b * 0.7), 0.045), (r.uniform(0.1, 0.2), r.uniform(0.07, 0.14), 0.1), turn=(0, 0, r.uniform(0, 180))), blend=0.004))
    if r.random() < crack:
        x = _rn(r, a * 0.5)
        pts = []
        for k in range(6):
            pts.append((x, -b * 1.1 + h * 1.1 * k / 5, 0.0))
            x += _rn(r, 0.05)
        if r.random() < 0.3:
            pts = pts[:4]
        out.append(PD.cut(PD.limb(pts, [(r.uniform(0.007, 0.014), 0.01, 0.07) for _ in pts]), blend=0.002))
        if r.random() < 0.5 and len(pts) > 4:
            p = pts[2]
            s = r.choice((-1, 1))
            out.append(PD.cut(PD.limb([p, (p[0] + s * w * 0.18, p[1] + _rn(r, 0.06), 0), (p[0] + s * w * 0.4, p[1] + _rn(r, 0.12), 0)], [(0.009, 0.009, 0.06), (0.008, 0.008, 0.05), (0.005, 0.005, 0.03)]), blend=0.002))
    return out


def board(r, L, w=0.178, thick=0.05):
    """One deck board along Y, centred: split at an end, its grain weathered into ridges, knots standing proud."""
    a, b = w / 2, L / 2
    poly = [(-a, -b), (-a * 0.4, -b + _rn(r, 0.012)), (a * 0.3, -b + _rn(r, 0.012)), (a, -b), (a, b), (a * 0.4, b + _rn(r, 0.012)), (-a * 0.3, b + _rn(r, 0.012)), (-a, b)]
    out = [PD.slab(poly, thick, on='xy', corner=0.006, round=0.014, at=(0, 0, -thick / 2)),
           PD.raise_(PD.ball((0, 0, 0), (w * 0.9, L, 0.1)), by=0.004, blend=w * 0.4)]
    knots = [(_rn(r, a * 0.55), _rn(r, b * 0.8), r.uniform(0.02, 0.036)) for _ in range(max(1, int(L * 1.1)))]
    m = 9
    for k in range(m):                  # the soft wood gone from between the hard rings, bending round the knots
        x0 = -a + w * (k + 0.5) / m + _rn(r, 0.004)
        n = max(5, int(L / 0.12))
        i0 = r.randint(0, n // 3)
        i1 = r.randint(2 * n // 3, n)
        pts = []
        ph = r.uniform(0, TAU)
        for i in range(i0, i1 + 1):
            y = -b + L * i / n
            x = x0 + 0.004 * math.sin(ph + y * 3.1)
            for kx, ky, ks in knots:
                q = math.exp(-((y - ky) / (ks * 2.0)) ** 2 - ((x - kx) / (ks * 1.8)) ** 2)
                x += math.copysign(ks * 0.7, x0 - kx) * q
            pts.append((x, y, 0.0))
        dw = r.uniform(0.0055, 0.01)
        out.append(PD.raise_(PD.limb(pts, (dw, dw, 0.06)), by=-r.uniform(0.0014, 0.0034), blend=0.006))
    for kx, ky, ks in knots:
        out.append(PD.raise_(PD.ball((kx, ky, 0), (ks, ks * 1.35, 0.08)), by=0.004, blend=0.006))
        out.append(PD.raise_(PD.ball((kx, ky, 0), (ks * 0.4, ks * 0.5, 0.08)), by=-0.004, blend=0.004))
    e = r.choice((-1, 1))               # the split
    x = _rn(r, a * 0.5)
    q = r.uniform(0.16, 0.42)
    out.append(PD.cut(PD.limb([(x, e * b * 1.02, 0), (x + _rn(r, 0.012), e * (b - q * 0.5), 0), (x + _rn(r, 0.018), e * (b - q), 0)], [(0.013, 0.013, 0.12), (0.009, 0.009, 0.1), (0.004, 0.004, 0.05)]), blend=0.0015))
    for _ in range(2):                  # edges knocked away
        s, y = r.choice((-1, 1)), _rn(r, b * 0.9)
        out.append(PD.cut(PD.ball((s * (a + 0.012), y, 0.012), (0.05, r.uniform(0.09, 0.22), 0.05)), blend=0.006))
    out += [everywhere(0.0032, 0.07, blend=0.04), everywhere(0.0012, 0.018, blend=0.01)]
    return out


_CRUST = {}


def _warp(seed):
    """A shift of the whole sheet's points that wraps with it, so that straight cracks wander and both lips with them."""
    import random
    r = random.Random(seed)
    waves = []
    for lo, hi, a, n in ((7, 15, 0.024, 7), (22, 44, 0.0052, 9)):
        for _ in range(n):
            k, t = r.uniform(lo, hi), r.uniform(0, TAU)
            waves.append((round(k * math.cos(t)), round(k * math.sin(t)), r.uniform(0, TAU), a * math.cos(q := r.uniform(0, TAU)), a * math.sin(q)))

    def at(x, y):
        s = [math.sin(TAU * (m * x + n * y) / SPAN + f) for m, n, f, _, _ in waves]
        return x + sum(v * w[3] for v, w in zip(s, waves)), y + sum(v * w[4] for v, w in zip(s, waves))
    return at


def crust(seed, qx, qy, n=190, wide=(0.013, 0.03)):
    """A quarter of one sheet of dead crust, cracked through into plates (they fit round the sheet's edges): each plate
    has its broken rim, its own tilt and the finer cracks that never went through."""
    import random
    if seed not in _CRUST:
        r = random.Random(seed)
        pts = []
        gap = 0.62 * SPAN / math.sqrt(n)
        while len(pts) < n:
            p = (r.uniform(0, SPAN), r.uniform(0, SPAN))
            if all(math.hypot((p[0] - o[0] + 4) % SPAN - 4, (p[1] - o[1] + 4) % SPAN - 4) > gap for o in pts):
                pts.append(p)
        got = []
        for p, c in zip(pts, cells(pts, 1.1, wrap=SPAN)):
            c = shrink(c, (wide[0] + (wide[1] - wide[0]) * r.random() ** 2.2) / 2)
            if r.random() < 0.62:               # broken once more, by a thinner crack
                a = r.uniform(0, TAU)
                n_, h = (math.cos(a), math.sin(a)), _rn(r, 0.07)
                g = r.uniform(0.0055, 0.008)
                got += [(p, clip(c, n_, h - g)), (p, clip(c, (-n_[0], -n_[1]), -h - g))]
            else:
                got.append((p, c))
        _CRUST[seed] = got
    r = random.Random(seed * 101 + qx * 2 + qy)
    warp = _warp(seed)
    out = []
    for p, c in _CRUST[seed]:
        if not (qx * 4 <= p[0] < qx * 4 + 4 and qy * 4 <= p[1] < qy * 4 + 4):
            continue
        c = shrink(c, 0.001) if c else None
        if not c or area(c) < 0.004:
            continue
        rad = math.sqrt(area(c) / math.pi)
        lip = [warp(x + p[0], y + p[1]) for x, y in ragged(c, r, 0.002, 0.045)]
        plate = [PD.slab([(x - p[0], y - p[1]) for x, y in lip], 0.11, on='xy', round=0.014, at=(0, 0, -0.055)),
                 PD.raise_(PD.ball((0, 0, 0), (rad * 1.5, rad * 1.5, 0.12)), by=_rn(r, 0.012), blend=rad * 0.6)]
        for _ in range(r.randint(2, 4)):            # cracks that start at the rim and die inside
            a = r.uniform(0, TAU)
            q = V(math.cos(a), math.sin(a), 0) * rad * 1.3
            pts_ = [q]
            for k in range(4):
                a += _rn(r, 0.5)
                q = q - V(math.cos(a), math.sin(a), 0) * rad * r.uniform(0.25, 0.45)
                pts_.append(q)
            plate.append(PD.cut(PD.limb(pts_, [(0.02, 0.02, 0.09), (0.016, 0.016, 0.08), (0.012, 0.012, 0.06), (0.009, 0.009, 0.04), (0.005, 0.005, 0.02)]), blend=0.004))
        for _ in range(3):                          # and a bite out of the rim
            k = r.randrange(len(c))
            t = r.random()
            e = [c[k - 1][i] * t + c[k][i] * (1 - t) for i in (0, 1)]
            plate.append(PD.cut(PD.ball((e[0], e[1], 0.01), (r.uniform(0.05, 0.13), r.uniform(0.04, 0.1), 0.06)), blend=0.006))
        out.append(PD.group(plate, at=(p[0], p[1], _rn(r, 0.01)), turn=(_rn(r, 2.2), _rn(r, 2.2), 0), blend=0.003))
    whole = PD.ball((qx * 4 + 2, qy * 4 + 2, 0), (9, 9, 2))
    out += [PD.raise_(whole, by=0.0035, rough=0.11, blend=0.06), PD.raise_(whole, by=0.002, rough=0.035, blend=0.02)]
    return out


def ripples(r, L=1.1, n=7):
    """Wind on water: a few long low crests, each swelling from nothing and dying away."""
    out = [PD.ball((0, 0, -0.062), (L * 1.3, L * 0.9, 0.1))]
    for k in range(n):
        y = L * 0.34 * (2 * (k + r.random()) / n - 1)
        x = _rn(r, L * 0.18)
        q = L * r.uniform(0.18, 0.42)
        bow = _rn(r, 0.05)
        pts = [(x + q * (2 * j / 6 - 1), y + bow * (j / 3 - 1) ** 2 + _rn(r, 0.012), -0.01) for j in range(7)]
        h = r.uniform(0.014, 0.034)
        out.append(PD.limb(pts, [(0.03, 0.03 + 0.075 * math.sin(math.pi * (j + 0.5) / 7), 0.012 + h * math.sin(math.pi * (j + 0.5) / 7)) for j in range(7)], blend=0.03))
    return out


def nail(r):
    """A clenched nail's head, hammered crooked."""
    return [PD.ball((0, 0, 0.001), (0.026, 0.024, 0.012)), PD.raise_(PD.ball((0.004, 0, 0.006), 0.014), by=-0.002, blend=0.006), everywhere(0.001, 0.01)]


# ================================================================ the march map's country (1 unit = 1 battle tile still; a sheet is 8 across)
def hill(r, R=0.7, h=0.3, spurs=5):
    """A down: a long worn back, spurs running off it, the folds between them crooked and shallow."""
    a = r.uniform(0, TAU)
    d = V(math.cos(a), math.sin(a), 0)
    n = V(-d.y, d.x, 0)
    P = [d * R * t + n * _rn(r, 0.12) + V(0, 0, z * h) for t, z in ((-0.62, -0.1), (-0.2, 0.3), (0.2, 0.34), (0.62, -0.1))]
    out = [PD.ball((0, 0, -0.12), (1.9 * R, 1.7 * R, 0.24)), PD.limb(P, [R * 0.5, R * 0.74, R * 0.7, R * 0.46], blend=0.16)]
    for k in range(spurs):
        t = _rn(r, 0.5)
        s = 1 if k % 2 else -1
        o = d * R * t + V(0, 0, h * 0.2)
        e = o + n * s * R * r.uniform(0.6, 0.9) + d * _rn(r, 0.3) * R
        m = o.lerp(e, 0.5) + d * _rn(r, 0.09)
        out.append(PD.limb([o, m + V(0, 0, -0.03), e + V(0, 0, -h * 0.75)], [R * 0.44, R * 0.36, R * 0.2], blend=0.12))
    for k in range(spurs):
        t = _rn(r, 0.6)
        s = 1 if k % 2 else -1
        o = d * R * t + n * s * R * 0.12
        Q = [o]
        for _ in range(4):
            Q.append(Q[-1] + n * s * R * 0.19 + d * _rn(r, 0.09))
        out.append(PD.raise_(PD.limb(Q, [(0.012 + 0.014 * j, 0.012 + 0.014 * j, 1.5) for j in range(5)]), by=-r.uniform(0.012, 0.024), blend=0.05))
    out += [everywhere(0.028, 0.24, blend=0.12), everywhere(0.013, 0.09, blend=0.05), everywhere(0.005, 0.034, blend=0.02)]
    return out


def peak(r, R=0.85, h=0.75, ridges=5):
    """A mountain from above: sharp arêtes running down from a summit, scree chutes and broken faces between them."""
    c = V(_rn(r, 0.12), _rn(r, 0.12), h)
    out = [PD.ball((0, 0, -0.1), (1.5 * R, 1.35 * R, 0.5 * h))]
    dirs = []
    for k in range(ridges):
        a = TAU * (k + _rn(r, 0.32)) / ridges
        dirs.append(a)
        P = [c]
        n = 5
        for j in range(1, n + 1):
            u = j / n
            a += _rn(r, 0.28)
            P.append(P[-1] + V(math.cos(a), math.sin(a), 0) * R / n + V(0, 0, 0))
            P[-1].z = h * (1 - u) ** 0.9 + _rn(r, 0.03) - 0.1 * u
        for lo in range(7):             # a ridge is a tent: thin at its crest, wide at its foot
            t = lo / 6
            out.append(PD.limb([p + V(0, 0, -t * 0.34 * (0.35 + p.z / h) - 0.005) for p in P], [(0.03 + t * 0.46 * (0.5 + 0.5 * p.z / h),) * 2 + (0.09,) for p in P], blend=0.03))
        for j in range(1, n):           # and its own side ribs
            for s in (-1, 1):
                b = a + s * r.uniform(0.8, 1.4)
                q = r.uniform(0.16, 0.34) * R
                e = P[j] + V(math.cos(b), math.sin(b), 0) * q + V(0, 0, -P[j].z * 0.55 - 0.08)
                m = P[j].lerp(e, 0.5) + V(_rn(r, 0.02), _rn(r, 0.02), 0.0)
                for lo in range(3):
                    t = lo / 2
                    out.append(PD.limb([P[j] + V(0, 0, -0.02 - 0.1 * t), m + V(0, 0, -0.1 * t), e + V(0, 0, -0.1 * t)], [(0.03 + 0.12 * t,) * 2 + (0.06,), (0.026 + 0.12 * t,) * 2 + (0.05,), (0.02 + 0.1 * t,) * 2 + (0.04,)], blend=0.02))
    out += [everywhere(0.03, 0.18, blend=0.09), everywhere(0.014, 0.07, blend=0.035), everywhere(0.006, 0.03, blend=0.016)]
    return out


def fir(r, R=0.17, tiers=4):
    """A fir's crown from above: whorls of boughs, each tier smaller and higher."""
    out = []
    for t in range(tiers):
        q = R * (1 - 0.24 * t)
        z = 0.06 + 0.085 * t
        n = 10 - t
        ph = r.uniform(0, TAU)
        for k in range(n):
            a = ph + TAU * k / n + _rn(r, 0.14)
            L = q * r.uniform(0.82, 1.12)
            d = V(math.cos(a), math.sin(a), 0)
            out.append(PD.limb([V(0, 0, z + 0.05), d * L * 0.5 + V(0, 0, z + 0.03), d * L + V(0, 0, z - 0.03)], [(0.04, 0.04, 0.03), (q * 0.52, q * 0.52, 0.03), (0.026, 0.026, 0.016)], blend=0.003))
    out.append(PD.ball((0, 0, 0.08 + 0.085 * tiers), (0.028, 0.028, 0.08), blend=0.006))
    out.append(everywhere(0.006, 0.026, blend=0.014))
    return out


def crown(r, R=0.18):
    """A broadleaf's crown from above: heaped clumps of leaf."""
    out = [PD.ball((0, 0, 0.08), (1.3 * R, 1.25 * R, 1.0 * R))]
    for k in range(17):
        a, q = r.uniform(0, TAU), R * r.uniform(0.2, 0.86)
        s = R * r.uniform(0.34, 0.6)
        out.append(PD.ball((q * math.cos(a), q * math.sin(a), 0.1 + 0.13 * (1 - (q / R) ** 2)), (s, s, s * 0.8), blend=0.012))
    out += [everywhere(0.011, 0.045, blend=0.024), everywhere(0.006, 0.02, blend=0.01)]
    return out


def field(r, w=0.8, h=0.55, rows=11):
    """A strip field: ploughland in ridge and furrow, a headland round it."""
    a, b = w / 2, h / 2
    out = [PD.slab(ragged([(-a, -b), (a, -b), (a, b), (-a, b)], r, 0.012, 0.12), 0.05, on='xy', corner=0.05, round=0.03, at=(0, 0, -0.012))]
    bow = _rn(r, 0.03)
    for k in range(rows):
        y = -b * 0.86 + 2 * b * 0.86 * (k + 0.5) / rows
        out.append(PD.limb([(-a * 0.9, y, 0.008), (0, y + bow, 0.013), (a * 0.9, y + _rn(r, 0.006), 0.008)], (0.02, h * 0.62 / rows, 0.026), blend=0.008))
    out += [everywhere(0.004, 0.05, blend=0.028), everywhere(0.0026, 0.02, blend=0.012)]
    return out


def hedge(r, L=0.8):
    """A hedge between fields: a crooked line of low bushes."""
    out = []
    y = 0.0
    n = int(L / 0.045)
    for k in range(n):
        y += _rn(r, 0.008)
        s = r.uniform(0.05, 0.085)
        if r.random() < 0.9:
            out.append(PD.ball((-L / 2 + L * k / n, y, 0.01), (s, s * 0.9, s * 0.9), blend=0.012))
    out.append(everywhere(0.007, 0.024, blend=0.012))
    return out


def hut(r, w=0.13, d=0.085):
    """A thatched roof from above, sagging along its ridge, its smoke hole black."""
    a, b = w / 2, d / 2
    out = [PD.slab([(-a, -b), (a, -b), (a, b), (-a, b)], 0.06, on='xy', corner=0.012, at=(0, 0, 0.02)),
           PD.limb([(-a * 0.9, 0, 0.082), (0, 0, 0.076), (a * 0.9, 0, 0.082)], (0.024, 0.02, 0.02), blend=0.01)]
    for k in range(5):
        t = k / 4
        out.append(PD.slab([(-a - 0.006 * t, -b * (0.2 + 0.9 * t)), (a + 0.006 * t, -b * (0.2 + 0.9 * t)), (a + 0.006 * t, b * (0.2 + 0.9 * t)), (-a - 0.006 * t, b * (0.2 + 0.9 * t))], 0.014, on='xy', corner=0.008, at=(0, 0, 0.078 - 0.03 * t), blend=0.006))
    out.append(PD.cut(PD.ball((a * 0.4, 0, 0.09), 0.016), blend=0.002))
    out.append(everywhere(0.0028, 0.02, blend=0.01))
    return out


# ================================================================ materials
# Whatever covers the whole sheet is coloured by noise that wraps with it: a flat sheet rolled into a torus in four
# dimensions keeps its lengths, and 4D noise read there comes round again after SPAN tiles on both axes.
class Mat(_G):
    """The grit toolkit (gb/grit.py: worn edges, grimed hollows, bumps) for ground: noise that wraps, masks laid over
    the sheet, and each scattered piece's own numbers."""

    def __init__(self, name, seed, ao=0.04):
        super().__init__(name, seed, ao_dist=ao)
        self._torus = None

    def torus(self):
        if self._torus is None:
            nt, R = self.nt, SPAN / TAU
            sep = self.N.new('ShaderNodeSeparateXYZ')
            self.L.new(self.geo.outputs['Position'], sep.inputs[0])
            c = []
            for ax in 'XY':
                a = _math(nt, 'MULTIPLY', sep.outputs[ax], 1.0 / R)
                c += [_math(nt, 'MULTIPLY', _math(nt, 'COSINE', a), R), _math(nt, 'MULTIPLY', _math(nt, 'SINE', a), R)]
            com = self.N.new('ShaderNodeCombineXYZ')
            for i in range(3):
                self.L.new(c[i], com.inputs[i])
            self._torus = (com.outputs[0], c[3])
        return self._torus

    def wide(self, scale, detail=6.0, rough=0.6, w=0.0, distort=0.0):
        """Noise over the whole sheet; it wraps."""
        vec, ww = self.torus()
        n = self.N.new('ShaderNodeTexNoise')
        n.noise_dimensions = '4D'
        for k, v in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', distort)):
            n.inputs[k].default_value = v
        self.L.new(vec, n.inputs['Vector'])
        self.L.new(_math(self.nt, 'ADD', ww, self.seed * 7.13 + w * 3.7), n.inputs['W'])
        return n.outputs['Fac']

    def mask(self, image):
        """A picture laid over the whole sheet (0..1), read by where a thing stands."""
        mp = self.N.new('ShaderNodeVectorMath')
        mp.operation = 'SCALE'
        mp.inputs['Scale'].default_value = 1.0 / SPAN
        self.L.new(self.geo.outputs['Position'], mp.inputs[0])
        t = self.N.new('ShaderNodeTexImage')
        t.image, t.extension, t.interpolation = image, 'REPEAT', 'Linear'
        self.L.new(mp.outputs[0], t.inputs['Vector'])
        return t.outputs['Color']

    def own(self, name):
        """A scattered piece's own number (ground3d.Sheet.lay)."""
        a = self.N.new('ShaderNodeAttribute')
        a.attribute_type = 'INSTANCER'
        a.attribute_name = name
        return a.outputs['Fac']

    def part_noise(self, scale, **kw):
        """Noise that belongs to the piece, no two pieces alike."""
        vm = self.N.new('ShaderNodeVectorMath')
        vm.operation = 'ADD'
        com = self.N.new('ShaderNodeCombineXYZ')
        for i, k in enumerate((37.0, 91.0, 53.0)):
            self.L.new(_math(self.nt, 'MULTIPLY', self.own('pick'), k), com.inputs[i])
        self.L.new(self.obj, vm.inputs[0])
        self.L.new(com.outputs[0], vm.inputs[1])
        return self.noise(scale, vec=vm.outputs[0], **kw)

    def ramp(self, src, stops, step=False):
        r = self.N.new('ShaderNodeValToRGB')
        e = r.color_ramp.elements
        r.color_ramp.interpolation = 'CONSTANT' if step else 'LINEAR'
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, (*hexlin(c), 1.0)
        self.L.new(src, r.inputs['Fac'])
        return r.outputs['Color']

    def up(self):
        sep = self.N.new('ShaderNodeSeparateXYZ')
        self.L.new(self.geo.outputs['Normal'], sep.inputs[0])
        return sep.outputs['Z']

    def lz(self):
        sep = self.N.new('ShaderNodeSeparateXYZ')
        self.L.new(self.obj, sep.inputs[0])
        return sep.outputs['Z']


def soil(name, stops, pale, seed=1, dark='#0c0a07', edge=0.5, cav=0.8, grit=0.35, big=0.3, green=None, wet=None, rough=0.95, tint=None,
         scale=1.0):
    """Earth: stops, its colours from damp to dry; pale: what its crumbled edges dry to. green: (image, stops), where the
    turf's roots colour it; wet: an image, where it is sodden, dark and shining; tint: (image, colour, amount)."""
    g = Mat(name, seed)
    nt = g.nt
    a, b, c = g.wide(3.2 * scale, 8.0, 0.62, 1), g.wide(17.0 * scale, 6.0, 0.62, 2), g.wide(75.0 * scale, 3.0, 0.6, 3)
    v = _math(nt, 'ADD', _math(nt, 'ADD', _math(nt, 'MULTIPLY', a, 0.5), _math(nt, 'MULTIPLY', b, 0.34)), _math(nt, 'MULTIPLY', c, 0.16))
    v = _maprange(nt, v, 0.33, 0.67)
    col = g.ramp(v, stops)
    if green:
        m = _maprange(nt, _math(nt, 'ADD', g.mask(green[0]), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', b, 0.5), 0.9)), 0.3, 0.7)
        col = _mix(nt, 'MIX', col, g.ramp(v, green[1]), m)
    if tint:
        col = _mix(nt, 'MIX', col, hexlin(tint[1]), _math(nt, 'MULTIPLY', _maprange(nt, _math(nt, 'ADD', g.mask(tint[0]), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', b, 0.5), 0.6)), 0.25, 0.8), tint[2]))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.wide(0.9, 4.0, 0.5, 4), 0.32, 0.68, 1.0 - big, 1.0 + big * 0.7))
    if grit:                                  # small pale stones, too small to lay one by one
        sp = _maprange(nt, g.wide(62.0, 1.0, 0.4, 5), 0.69, 0.74, 0.0, grit)
        col = _mix(nt, 'MIX', col, hexlin(pale), sp)
        g.bump(sp, 3.0)
    col = _mix(nt, 'MIX', col, hexlin(pale), _math(nt, 'MULTIPLY', g.edge, edge))
    col = _mix(nt, 'MIX', col, hexlin(dark), _math(nt, 'MULTIPLY', g.cavity, cav))
    rgh = rough
    if wet:
        w = g.mask(wet)
        col = _mix(nt, 'MULTIPLY', col, _maprange(nt, w, 0.0, 1.0, 1.0, 0.5))
        rgh = _maprange(nt, _math(nt, 'ADD', w, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', b, 0.5), 0.5)), 0.2, 0.8, rough, 0.6)
    g.bump(b, 5.0)
    g.bump(c, 2.2)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.25 if wet else 0.2
    return g.finish(col, rgh, 0.0)


def grown(name, root, mid, tip, h=0.07, seed=2, dead=None, dry=None, vary=0.35, edge=0.3, rough=0.6, thin=0.12, spec=0.3, patchy=0.5, cav=0.7):
    """Grass, leaves, moss: dark at the root, paler up; each piece its own shade; `dead` a colour some pieces took (as many
    as their `dry` number says); and drifts of `dry` over the sheet."""
    g = Mat(name, seed, ao=0.03)
    nt = g.nt
    n = g.part_noise(26.0, detail=3.0)
    t = _math(nt, 'ADD', _maprange(nt, g.lz(), 0.0, h), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', n, 0.5), 0.9))
    col = _mix(nt, 'MIX', hexlin(root), hexlin(mid), _maprange(nt, t, 0.0, 0.45))
    col = _mix(nt, 'MIX', col, hexlin(tip), _maprange(nt, t, 0.45, 1.1))
    if dry:
        col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', hexlin(dry), _maprange(nt, t, 0.0, 0.8, 0.45, 1.1)), _maprange(nt, g.wide(1.4, 5.0, 0.6, 7), 0.5, 0.66, 0.0, patchy))
    if dead:
        d = _mix(nt, 'MULTIPLY', hexlin(dead), _maprange(nt, t, 0.0, 0.8, 0.5, 1.1))
        col = _mix(nt, 'MIX', col, d, _maprange(nt, _math(nt, 'ADD', g.own('dry'), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', n, 0.5), 0.5)), 0.4, 0.6))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.own('shade'), 0.0, 1.0, 1.0 - vary, 1.0 + vary))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.edge, 0.0, 1.0, 1.0, 1.0 + edge))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.cavity, 0.0, 1.0, 1.0, 1.0 - cav))
    g.bsdf.inputs['Specular IOR Level'].default_value = spec
    if thin:
        g.bsdf.inputs['Subsurface Weight'].default_value = thin
        g.bsdf.inputs['Subsurface Radius'].default_value = (0.5, 0.8, 0.3)
        g.bsdf.inputs['Subsurface Scale'].default_value = 0.012
    return g.finish(col, rough, 0.0)


def turf(name, stops, pale, dark='#0b0d06', seed=3, bare=None, edge=0.4, cav=0.85, vary=0.2):
    """A sod's nap of moss and grass stubs, its crumbled edge bare earth."""
    g = Mat(name, seed)
    nt = g.nt
    a, b, c = g.wide(4.0, 7.0, 0.62, 1), g.wide(24.0, 5.0, 0.62, 2), g.wide(90.0, 3.0, 0.6, 3)
    v = _maprange(nt, _math(nt, 'ADD', _math(nt, 'ADD', _math(nt, 'MULTIPLY', a, 0.42), _math(nt, 'MULTIPLY', b, 0.36)), _math(nt, 'MULTIPLY', c, 0.22)), 0.34, 0.66)
    col = g.ramp(v, stops)
    if bare:
        col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', hexlin(bare), _maprange(nt, b, 0.3, 0.7, 0.6, 1.3)), _maprange(nt, g.up(), 0.55, 0.8, 0.9, 0.0))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.wide(0.9, 4.0, 0.5, 4), 0.32, 0.68, 0.75, 1.2))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.own('shade'), 0.0, 1.0, 1.0 - vary, 1.0 + vary))
    col = _mix(nt, 'MIX', col, hexlin(pale), _math(nt, 'MULTIPLY', g.edge, edge))
    col = _mix(nt, 'MIX', col, hexlin(dark), _math(nt, 'MULTIPLY', g.cavity, cav))
    g.bump(b, 3.0)
    g.bump(c, 3.0)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.15
    return g.finish(col, 0.97, 0.0)


def rock(name, stops, pale, dark='#0b0a08', seed=4, lichen=0.0, soiled=None, vary=0.25, edge=0.5, cav=0.85, warm=0.0, moss=None, rough=0.85, laid=False,
         scale=1.0, spec=0.3):
    """Stone, cut from the piece's own bed (laid: from the floor's): mottled, its arrises worn pale, its hollows black; lichen
    in scabs; soiled: (colour, height) mud climbing from the ground; moss: (colour, amount) in its hollows."""
    g = Mat(name, seed)
    nt = g.nt

    def n(s, d, w):
        return g.wide(s * scale, d, 0.62, w) if laid else g.part_noise(s * scale, detail=d, rough=0.62, w=w)
    a, b, c = n(7.0, 6.0, 1.0), n(30.0, 5.0, 2.0), n(120.0, 2.0, 3.0)
    v = _maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', a, 0.6), _math(nt, 'MULTIPLY', b, 0.4)), 0.34, 0.66)
    col = g.ramp(v, stops)
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, c, 0.3, 0.7, 0.86, 1.12))
    own = g.own('shade')
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, own, 0.0, 1.0, 1.0 - vary, 1.0 + vary))
    if warm:
        col = _mix(nt, 'MULTIPLY', col, _mix(nt, 'MIX', (1.0, 1.0, 1.0), (1.1, 0.99, 0.84), _maprange(nt, g.own('pick'), 0.4, 0.8, 0.0, warm)))
    if lichen:
        lm = _math(nt, 'MULTIPLY', _maprange(nt, n(10.0, 8.0, 11.0), 0.62 - 0.1 * lichen, 0.65 - 0.1 * lichen), _maprange(nt, b, 0.35, 0.55, 0.3, 0.8))
        col = _mix(nt, 'MIX', col, _mix(nt, 'MIX', hexlin('#7f8271'), hexlin('#7d7440'), _maprange(nt, n(4.0, 2.0, 12.0), 0.45, 0.6)), lm)
        g.bump(lm, 1.0)
    col = _mix(nt, 'MIX', col, hexlin(pale), _math(nt, 'MULTIPLY', g.edge, edge))
    col = _mix(nt, 'MIX', col, hexlin(dark), _math(nt, 'MULTIPLY', g.cavity, cav))
    if moss:
        mm = _maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', g.cavity, 0.35), _math(nt, 'ADD', _math(nt, 'MULTIPLY', g.wide(1.6, 7.0, 0.66, 14), 0.8), _math(nt, 'MULTIPLY', b, 0.25))), 0.66 - 0.2 * moss[1], 0.72 - 0.2 * moss[1])
        col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', hexlin(moss[0]), _maprange(nt, c, 0.3, 0.7, 0.6, 1.4)), _math(nt, 'MULTIPLY', mm, 0.85))
        g.bump(_math(nt, 'MULTIPLY', mm, c), 4.0)
    if soiled:
        s = _maprange(nt, _math(nt, 'ADD', g.lz(), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', b, 0.5), soiled[1] * 1.6)), soiled[1] * 0.2, soiled[1], 0.9, 0.0)
        col = _mix(nt, 'MIX', col, hexlin(soiled[0]), s)
    g.bump(a, 3.0)
    g.bump(b, 2.6)
    g.bump(c, 0.7)
    g.bsdf.inputs['Specular IOR Level'].default_value = spec
    return g.finish(col, rough, 0.0)


def timber(name, stops, pale, dark='#070504', seed=5, axis='Y', vary=0.3, edge=0.45, cav=0.9, mud=None, rough=0.8, char=0.0):
    """Wood weathered along its grain (axis: the way it runs in the piece); mud: a colour trodden over it in drifts."""
    g = Mat(name, seed)
    nt = g.nt
    vm = g.N.new('ShaderNodeVectorMath')
    vm.operation = 'MULTIPLY_ADD'
    vm.inputs[1].default_value = (0.07, 1.0, 1.0) if axis == 'X' else (1.0, 0.07, 1.0)
    com = g.N.new('ShaderNodeCombineXYZ')
    for i, k in enumerate((37.0, 91.0, 53.0)):
        g.L.new(_math(nt, 'MULTIPLY', g.own('pick'), k), com.inputs[i])
    g.L.new(g.obj, vm.inputs[0])
    g.L.new(com.outputs[0], vm.inputs[2])
    gr = g.noise(48.0, detail=5.0, rough=0.65, vec=vm.outputs[0], w=1.0)
    fine = g.noise(150.0, detail=3.0, rough=0.6, vec=vm.outputs[0], w=2.0)
    v = _maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', gr, 0.65), _math(nt, 'MULTIPLY', fine, 0.35)), 0.34, 0.66)
    col = g.ramp(v, stops)
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.own('shade'), 0.0, 1.0, 1.0 - vary, 1.0 + vary))
    col = _mix(nt, 'MULTIPLY', col, _mix(nt, 'MIX', (0.94, 1.0, 1.08), (1.08, 0.99, 0.86), g.own('pick')))
    col = _mix(nt, 'MIX', col, hexlin(pale), _math(nt, 'MULTIPLY', g.edge, edge))
    if mud:
        m = _maprange(nt, _math(nt, 'ADD', g.wide(1.1, 7.0, 0.62, 5), _math(nt, 'MULTIPLY', g.cavity, 0.25)), 0.5, 0.72, 0.0, 0.75)
        col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', hexlin(mud), _maprange(nt, g.wide(30.0, 4.0, 0.6, 6), 0.3, 0.7, 0.7, 1.3)), m)
    if char:
        col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.wide(2.6, 5.0, 0.6, 8), 0.4, 0.6, 1.0 - char, 1.0))
    col = _mix(nt, 'MIX', col, hexlin(dark), _math(nt, 'MULTIPLY', g.cavity, cav))
    g.bump(gr, 2.4)
    g.bump(fine, 1.4)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.22
    return g.finish(col, rough, 0.0)


def litter(name, colours, seed=6, vary=0.3, edge=0.35, cav=0.5, rough=0.75):
    """Fallen leaves, needles, straw: each piece one of these colours."""
    g = Mat(name, seed, ao=0.02)
    nt = g.nt
    col = g.ramp(g.own('pick'), [(k / len(colours), c) for k, c in enumerate(colours)], step=True)
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.part_noise(60.0, detail=3.0), 0.3, 0.7, 0.72, 1.25))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.own('shade'), 0.0, 1.0, 1.0 - vary, 1.0 + vary))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.edge, 0.0, 1.0, 1.0, 1.0 + edge))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.cavity, 0.0, 1.0, 1.0, 1.0 - cav))
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.25
    return g.finish(col, rough, 0.0)


def pool(name, deep, shallow=None, seed=7, rough=0.07, ripple=1.0, clear=None):
    """Standing water: near black, giving back the sky. clear: an image, where the bottom shows through it."""
    g = Mat(name, seed)
    nt = g.nt
    a = g.wide(2.2, 4.0, 0.55, 1)
    col = _mix(nt, 'MIX', hexlin(deep), hexlin(shallow or deep), _maprange(nt, a, 0.4, 0.65))
    g.bump(g.wide(9.0, 3.0, 0.5, 2), 3.0 * ripple)
    g.bump(g.wide(34.0, 2.0, 0.5, 3), 0.8 * ripple)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.5
    m = g.finish(col, _maprange(nt, g.wide(1.7, 5.0, 0.6, 4), 0.35, 0.65, rough, rough * 3.0), 0.0)
    if clear:
        tr = g.N.new('ShaderNodeBsdfTransparent')
        mx = g.N.new('ShaderNodeMixShader')
        out = next(n for n in g.N if n.type == 'OUTPUT_MATERIAL')
        g.L.new(g.mask(clear), mx.inputs[0])
        g.L.new(g.bsdf.outputs[0], mx.inputs[1])
        g.L.new(tr.outputs[0], mx.inputs[2])
        g.L.new(mx.outputs[0], out.inputs['Surface'])
    return m


def abyss(name, stops, pale, deep, seed=9):
    """Rock going down out of the light: it is gone at `deep` (tiles below the ground)."""
    g = Mat(name, seed, ao=0.1)
    nt = g.nt
    a, b = g.wide(3.0, 7.0, 0.62, 1), g.wide(17.0, 5.0, 0.62, 2)
    col = g.ramp(_maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', a, 0.6), _math(nt, 'MULTIPLY', b, 0.4)), 0.34, 0.66), stops)
    col = _mix(nt, 'MIX', col, hexlin(pale), _math(nt, 'MULTIPLY', g.edge, 0.5))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.cavity, 0.0, 1.0, 1.0, 0.2))
    d = _maprange(nt, g.wz, deep, -0.05)
    col = _mix(nt, 'MULTIPLY', col, _math(nt, 'MULTIPLY', d, d))
    g.bump(b, 4.0)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.0
    return g.finish(col, 1.0, 0.0)


def ember(name, colour, strength, image=None, seed=8):
    """Light from under the ground: how strong it burns, by an image and its own flicker."""
    g = Mat(name, seed)
    nt = g.nt
    e = _maprange(nt, g.wide(3.0, 5.0, 0.6, 1), 0.3, 0.7, 0.55 * strength, 1.35 * strength)
    if image:
        e = _math(nt, 'MULTIPLY', e, g.mask(image))
    g.bsdf.inputs['Emission Color'].default_value = (*hexlin(colour, 1.0), 1.0)
    g.L.new(e, g.bsdf.inputs['Emission Strength'])
    g.bsdf.inputs['Base Color'].default_value = (0.004, 0.003, 0.006, 1.0)
    return g.m
