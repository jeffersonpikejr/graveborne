"""Forms and materials for the props and the scatter kit (assets/props.py): split boards, laid rope, tied sacks, chipped
stone, moss, tufts and fronds, bones, casks and wheels, as 3D Builds shapes (gb/pd.py). No weapon is modelled here.

Shapes are lists or groups in metres, for Sculpt.add(). A thing with a grain (a board, a stave) is drawn along its own
axis, so its wood's figure follows it: a part is one direction of boards, and each board, standing a hair clear of the
next, takes its own tone.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from . import forms as FM
from . import pd as PD
from .grit import COL, _G
from .mat import _CACHE, _maprange, _math, _mix
from .terrain import _frames, _key, _up

TAU = 2.0 * math.pi


# ================================================================ small tools
def V(*a):
    return Vector(a)


def turn_to(n, spin=0.0):
    """The turn: that lays local +Z along n (a group's, a slab's), first spun about it."""
    q = Vector(n).to_track_quat('Z', 'Y')
    e = (q.to_matrix() @ Matrix.Rotation(spin, 3, 'Z')).to_euler('XYZ')
    return tuple(math.degrees(a) for a in e)


def turn_x(d, up=(0.0, 0.0, 1.0)):
    """The turn: that lays local +X along d and keeps local +Z as near `up` as it can (a board from here to there)."""
    x = Vector(d).normalized()
    y = Vector(up).cross(x)
    if y.length < 1e-4:
        y = Vector((0, 1, 0))
    y.normalize()
    M_ = Matrix((x, y, x.cross(y))).transposed()
    return tuple(math.degrees(a) for a in M_.to_euler('XYZ'))


def ground(z=-0.003, size=6.0):
    """Cut everything off at the ground."""
    s = size / 2
    return PD.cut(PD.slab([(-s, -s), (s, -s), (s, s), (-s, s)], 2.0, on='xy', at=(0, 0, z - 1.0)), blend=0.0015)


def ground_in(M_, z=-0.003):
    """The same cut for a part drawn in its own space and then set down by the matrix M_ (world from part)."""
    inv = M_.inverted()
    n = (inv.to_3x3() @ V(0, 0, 1)).normalized()
    p = inv @ V(0, 0, z)
    q = 3.0
    return PD.cut(PD.slab([(-q, -q), (q, -q), (q, q), (-q, q)], 2.0, on='xy', at=p - n * 1.0, turn=turn_to(n)), blend=0.0015)


def smooth_path(points, step):
    """The points joined by a smooth curve, stepped evenly."""
    P = np.asarray([tuple(p) for p in points], np.float64)
    Q = np.vstack((2 * P[0] - P[1], P, 2 * P[-1] - P[-2]))
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.linspace(0, 1, 12, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-1])
    out = np.array(out)
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))))
    n = max(2, int(round(s[-1] / step)) + 1)
    u = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(u, s, out[:, k]) for k in range(3)])


# ================================================================ loading: copies, surfaces
def copy(ob, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Another of a loaded part, sharing its mesh. rot in degrees (x, y, z)."""
    c = bpy.data.objects.new(ob.name, ob.data)
    bpy.context.scene.collection.objects.link(c)
    place(c, at, rot, scale)
    return c


def place(ob, at=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    ob.location = tuple(at)
    ob.rotation_euler = Euler([math.radians(a) for a in rot], 'XYZ')
    ob.scale = (scale,) * 3 if isinstance(scale, (int, float)) else tuple(scale)
    return ob


class Skin:
    """A built part's surface, to set moss, nails or cords on."""

    def __init__(self, *obs):
        self.trees = [BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in obs]

    def down(self, x, y, z=5.0):
        """The highest point over (x, y) and its normal, or None."""
        best = None
        for t in self.trees:
            p, n, _, _ = t.ray_cast(V(x, y, z), V(0, 0, -1))
            if p is not None and (best is None or p.z > best[0].z):
                best = (p, n)
        return best

    def cast(self, o, d):
        best, bd = None, 1e9
        for t in self.trees:
            p, n, _, q = t.ray_cast(Vector(o), Vector(d).normalized())
            if p is not None and q < bd:
                best, bd = (p, n), q
        return best


def moss_on(skin, rnd, n, box, up=0.55, size=(0.03, 0.07), z0=0.02, thick=0.4, near=None):
    """Cushions of moss where a surface faces the sky: a lumpy pad and its small heads. box: (x0, x1, y0, y1).
    near(p): keep a place or not."""
    out = []
    tries = 0
    while len(out) < n and tries < n * 30:
        tries += 1
        hit = skin.down(rnd.uniform(box[0], box[1]), rnd.uniform(box[2], box[3]))
        if hit is None or hit[1].z < up or hit[0].z < z0 or (near and not near(hit[0])):
            continue
        p, nr = hit
        s = rnd.uniform(*size)
        out.append(PD.ball(p - nr * s * 0.08, (s, s * rnd.uniform(0.6, 1.0), s * thick), turn=turn_to(nr, rnd.uniform(0, 3.1)), blend=0.008))
        for _ in range(4):
            a, r = rnd.uniform(0, TAU), rnd.uniform(0.15, 0.62) * s
            h2 = skin.down(p.x + math.cos(a) * r, p.y + math.sin(a) * r)
            if h2 and h2[1].z > up * 0.7:
                q = s * rnd.uniform(0.22, 0.42)
                out.append(PD.ball(h2[0] + h2[1] * q * 0.1, (q, q, q * 0.7), blend=0.004))
    return out


# ================================================================ stone
def rock(rnd, size, at=(0, 0, 0), yaw=0.0, tilt=0.0, planes=11, nicks=16, lump=0.014, chip=0.1, edge=0.006, cracks=1, flat=0.8):
    """A broken stone, centred: a lump sawn by big fracture planes, its corners knocked off by small ones, dented and
    pitted. size: its extents; edge: how worn its arrises are (m)."""
    a, b, c = (s / 2 for s in size)
    s = max(size)
    sq = [(-s, -s), (s, -s), (s, s), (-s, s)]
    out = [PD.ball((0, 0, 0), (2.3 * a, 2.3 * b, 2.3 * c))]
    dirs = []

    def far(n):
        return math.sqrt((a * n.x) ** 2 + (b * n.y) ** 2 + (c * n.z) ** 2)

    ga = math.pi * (3 - math.sqrt(5))
    for k in range(planes):         # the big faces, spread all round it
        z = 1 - 2 * (k + 0.5) / planes
        r = math.sqrt(1 - z * z)
        n = V(math.cos(ga * k) * r, math.sin(ga * k) * r, z) + V(*(rnd.gauss(0, 0.22) for _ in range(3)))
        n.normalize()
        dirs.append((n, far(n) * rnd.uniform(flat - 0.08, flat + 0.14), edge))
    for _ in range(nicks):          # and where a corner has gone
        n = V(*(rnd.gauss(0, 1) for _ in range(3))).normalized()
        dirs.append((n, far(n) * rnd.uniform(0.95, 1.06), edge * 0.7))
    for n, h, bl in dirs:
        out.append(PD.cut(PD.slab(sq, 2 * s, on='xy', at=n * (h + s), turn=turn_to(n, rnd.uniform(0, 3))), blend=bl))
    big = PD.ball((0, 0, 0), (3 * a, 3 * b, 3 * c))
    if lump:
        out.append(PD.raise_(big, by=lump * s, rough=0.3 * s, blend=0.1 * s))
    for _ in range(3):              # shallow dishes where a flake came away
        n = V(rnd.gauss(0, 1), rnd.gauss(-0.6, 0.8), rnd.gauss(0.4, 0.6)).normalized()
        face = min(h / n.dot(m) for m, h, _ in dirs if n.dot(m) > 0.05)
        q = s * rnd.uniform(0.35, 0.6)
        out.append(PD.cut(PD.ball(n * (face + q - s * rnd.uniform(0.02, 0.04)), 2 * q), blend=edge * 0.6))
    if chip:
        out.append(PD.raise_(big, by=min(0.0032, 0.1 * chip * s), rough=max(0.011, 0.075 * s), blend=0.02))
    for _ in range(cracks):
        n = V(rnd.gauss(0, 0.6), -1, rnd.gauss(0.5, 0.5)).normalized()
        t = n.cross(V(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        side = n.cross(t)
        pts = [n * far(n) + t * s * u + side * s * rnd.uniform(-0.06, 0.06) for u in (-0.42, -0.25, -0.1, 0.08, 0.22, 0.4)]
        w = max(0.006, 0.014 * s)
        out.append(PD.cut(f'[{PD.limb(pts, [w * 0.4, w, w * 1.3, w, w * 0.9, w * 0.3])}]', on_surface=0, blend=0.002))
    return PD.group(out, at=at, turn=(tilt, 0, math.degrees(yaw)), blend=edge)


# ================================================================ timber
def board(rnd, L, W, T, ends=(0.012, 0.012), splits=2, grain=3, knots=1, bites=1, bow=0.0, deep=0.0025, **kw):
    """A riven board: along X, its face up Z, centred. ends: how ragged each end is broken (m); splits: cracks run in
    from the ends; grain: grooves along its faces; bites: gouges out of its edges."""
    n = 7
    half = W / 2

    def end(sg, rag):
        ph = rnd.uniform(0, 6)
        return [(sg * (L / 2 - rag * abs(math.sin(ph + k * 1.9)) * rnd.uniform(0.2, 1.0)), -half + W * k / (n - 1)) for k in range(n)]
    right, left = end(1, ends[1]), end(-1, ends[0])
    m = max(3, int(L / 0.14))
    top = [(L / 2 - L * k / m, half + rnd.uniform(-0.003, 0.002)) for k in range(1, m)]
    bot = [(-L / 2 + L * k / m, -half + rnd.uniform(-0.002, 0.003)) for k in range(1, m)]
    out = [PD.slab(right + top + left[::-1] + bot, T, on='xy', corner=0.002, round=min(0.45 * T, 0.012))]
    for k in range(splits):
        sg = 1 if rnd.random() < 0.5 else -1
        y = rnd.uniform(-0.36, 0.36) * W
        d = L * rnd.uniform(0.12, 0.34)
        w = rnd.uniform(0.006, 0.011)
        out.append(PD.cut(PD.limb([(sg * (L / 2 + 0.03), y, 0), (sg * (L / 2 - d * 0.5), y + rnd.uniform(-0.004, 0.004), 0),
                                   (sg * (L / 2 - d), y + rnd.uniform(-0.01, 0.01), 0)], [(w * 1.3, w * 1.3, T * 3), (w, w * 0.8, T * 3), (0.002, 0.0015, T * 3)]), blend=0.0015))
    for k in range(grain):
        y = (-0.5 + (k + rnd.uniform(0.3, 0.7)) / grain) * W
        x0, x1 = rnd.uniform(-0.5, -0.2) * L, rnd.uniform(0.2, 0.5) * L
        pts = [(x0 + (x1 - x0) * u, y + rnd.uniform(-0.004, 0.004), 0) for u in (0, 0.33, 0.66, 1)]
        out.append(PD.raise_(PD.limb(pts, (0.007, 0.007, T * 2.5)), by=-deep, blend=0.004))
    for _ in range(knots):
        x, y = rnd.uniform(-0.38, 0.38) * L, rnd.uniform(-0.28, 0.28) * W
        out.append(PD.raise_(PD.ball((x, y, 0), (0.05, 0.034, T * 2.5)), by=0.0025, blend=0.012))
        out.append(PD.raise_(PD.ball((x, y, 0), (0.014, 0.01, T * 2.5)), by=-0.004, blend=0.004))
    for _ in range(bites):
        x, sg = rnd.uniform(-0.42, 0.42) * L, rnd.choice((-1, 1))
        q = rnd.uniform(0.02, 0.05)
        out.append(PD.cut(PD.ball((x, sg * (half + q * 0.22), rnd.choice((-1, 1)) * T * 0.4), (q * 1.8, q, T * 1.3)), blend=0.003))
    if bow:
        out = [PD.group(out)]
    return PD.group(out, **{'blend': 0.002, **kw})


def nails(at, normal=(0, 0, 1), d=0.017):
    """Hammered nail heads: square, a little proud, each knocked its own way."""
    out = []
    for i, p in enumerate(at):
        n = Vector(normal) if not isinstance(normal, list) else Vector(normal[i])
        n = (n + V(math.sin(i * 7.1), math.cos(i * 5.3), math.sin(i * 3.7)) * 0.12).normalized()
        out.append(PD.ball(p, (d, d, d * 0.62), turn=turn_to(n, i * 1.7)))
    return out


def rope(points, r=0.01, pitch=None, strands=3, closed=False):
    """A laid rope along the points: strands twisted round one another."""
    pitch = pitch or r * 6.5
    P = smooth_path(points, pitch / 6.0)
    _, N, B = _frames(P)
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    turns = max(1, round(s[-1] / pitch)) / s[-1] if closed else 1.0 / pitch
    out = []
    for k in range(strands):
        a = TAU * (s * turns + k / strands)
        Q = P + (N * np.cos(a)[:, None] + B * np.sin(a)[:, None]) * r * 0.52
        if closed:
            Q[-1] = Q[0]
        out.append(PD.limb([tuple(q) for q in Q], r * 1.16, blend=0.0012))
    return out


def fray(at, d, rnd, r=0.01, L=0.05, n=6):
    """A rope's cut end come undone."""
    d = Vector(d).normalized()
    out = []
    for _ in range(n):
        e = (d + V(*(rnd.gauss(0, 0.42) for _ in range(3)))).normalized()
        p = Vector(at)
        out.append(PD.limb([p, p + (d + e) * L * 0.25, p + e * L * rnd.uniform(0.7, 1.1)], [r * 0.8, r * 0.6, r * 0.3], blend=0.002))
    return out


# ================================================================ sacks
def sack(rnd, rx, ry, h, folds=15, tie=0.8, slump=0.0, patch=False):
    """A tied sack standing on the origin: (its cloth, the cord at its neck). Its neck is gathered into folds that die
    down its shoulders; its foot spreads and creases; its mouth flares in a ragged frill over the tie."""
    zt = h * tie
    q = min(rx, ry)
    prof = ((0.03, 0.8), (0.16, 1.0), (0.36, 1.02), (0.55, 0.92), (0.7, 0.7), (0.8, 0.46), (0.9, 0.27), (1.0, 0.2))
    out = [PD.limb([(slump * (z ** 2) * h, 0, z * zt) for z, _ in prof], [(2 * rx * w, 2 * ry * w, 0.03) for _, w in prof], blend=0.02)]
    for _ in range(5):              # what's in it pushes out
        a = rnd.uniform(0, TAU)
        z = rnd.uniform(0.12, 0.5)
        out.append(PD.ball((math.cos(a) * rx * 0.62, math.sin(a) * ry * 0.62, z * zt), (rx * 0.95, ry * 0.95, zt * 0.42), blend=0.05))

    def at(a, z, k=1.0):
        w = np.interp(z, [p[0] for p in prof], [p[1] for p in prof])
        return (math.cos(a) * rx * w * k + slump * z * z * h, math.sin(a) * ry * w * k, z * zt)
    ridges, creases = [], []
    for k in range(folds):          # the gathers
        a = TAU * (k + rnd.uniform(-0.25, 0.25)) / folds
        z1 = rnd.uniform(0.34, 0.66)
        da = rnd.uniform(-0.2, 0.2)
        ridges.append(PD.limb([at(a, 0.985, 1.06), at(a + da * 0.2, 0.86, 1.05), at(a + da * 0.5, 0.74, 1.03), at(a + da, z1, 1.0)],
                              [0.02 * q / 0.2, 0.03 * q / 0.2, 0.026 * q / 0.2, 0.006], blend=0.01))
    out.append(PD.group(ridges, on_surface=0.0))
    for k in range(6):              # it sits in creases
        a = rnd.uniform(0, TAU)
        z = rnd.uniform(0.07, 0.26)
        w = rnd.uniform(0.3, 0.6)
        creases.append(PD.limb([at(a - w, z + rnd.uniform(-0.04, 0.04), 1.03), at(a - w * 0.3, z - 0.02, 1.03), at(a + w * 0.3, z, 1.03), at(a + w, z + rnd.uniform(-0.03, 0.07), 1.03)],
                               [0.005, 0.018, 0.02, 0.005], blend=0.012))
    out.append(PD.group(creases, on_surface=0.0))
    a0 = rnd.uniform(-2.6, -0.6)    # the side seam
    out.append(PD.limb([at(a0, z, 1.0) for z in (0.05, 0.2, 0.36, 0.52, 0.68, 0.8)], 0.011, blend=0.004, on_surface=0.0))
    fr = []                         # the frill
    n = 11
    c = at(0, 1.0, 0.0)
    for k in range(n):
        a = TAU * k / n + rnd.uniform(-0.15, 0.15)
        up = h - zt
        r0, r1 = q * 0.13, q * rnd.uniform(0.3, 0.5)
        z1 = zt + up * rnd.uniform(0.6, 1.05)
        fr.append(PD.limb([(c[0] + math.cos(a) * r0, math.sin(a) * r0, zt - 0.01), (c[0] + math.cos(a) * r0 * 1.2, math.sin(a) * r0 * 1.2, zt + up * 0.3),
                           (c[0] + math.cos(a) * r1, math.sin(a) * r1, z1)], [q * 0.16, q * 0.15, (q * 0.2, q * 0.2, 0.02)], blend=0.006))
    out += fr
    out.append(PD.cut(PD.ball((c[0], 0, zt + (h - zt) * 1.0), (q * 0.42, q * 0.42, (h - zt) * 1.1)), blend=0.006))
    out.append(PD.raise_(PD.ball((0, 0, zt * 0.45), (3 * rx, 3 * ry, zt * 1.3)), by=0.0035, rough=0.03, blend=0.03))
    cord = []
    rr = q * 0.215
    for t in range(2):
        cord += rope([(c[0] + math.cos(a) * rr, math.sin(a) * rr, zt + 0.004 + 0.016 * t - 0.004 * math.sin(a)) for a in np.linspace(0, TAU, 13)], 0.0085)
    e = V(c[0] + math.cos(a0) * rr, math.sin(a0) * rr, zt)
    o = V(math.cos(a0), math.sin(a0), 0)
    s_ = V(-o.y, o.x, 0)
    for sg in (-1, 1):
        cord += rope([e, e + o * 0.03 + s_ * sg * 0.016 + V(0, 0, -0.02), e + o * 0.042 * (q / 0.2) + s_ * sg * 0.03 + V(0, 0, -0.085)], 0.0075)
    cord.append(PD.ball(e + o * 0.006, 0.027, blend=0.004))
    return PD.group(out, blend=0.008), PD.group(cord, blend=0.0012)


# ================================================================ leaves
def leaf(rnd, at, az, L, w=0.013, lean=0.12, curl=0.7, t=0.0045, n=5):
    """A grass blade: from `at`, it leans toward azimuth az (radians) and curls over by `curl` more, tapering to nothing."""
    pts, a = [V(0, 0, -0.012)], lean
    p = V(0, 0, 0)
    pts.append(p.copy())
    for k in range(n - 1):
        a += curl / (n - 1) * (0.5 + k / (n - 1))
        p = p + V(0, -math.sin(a), math.cos(a)) * L / (n - 1)
        pts.append(p.copy())
    ws = [0.55, 0.7] + [(1.0, 0.92, 0.62, 0.2)[min(3, int(4 * k / (n - 1)))] for k in range(n - 1)]
    ws[-1] = 0.2
    d = [(max(w * q, 0.003), max(t * (0.55 + 0.45 * q), 0.0028), max(t * (0.55 + 0.45 * q), 0.0028)) for q in ws]
    return PD.limb(pts, d, at=tuple(at), turn=(0, 0, math.degrees(az) + 90.0), blend=0.001)


def tuft(rnd, n=15, h=(0.09, 0.22), w=0.013, base=0.03, lean=(0.05, 0.6), curl=(0.4, 1.2)):
    """A tussock: blades of every length bursting from one root."""
    out = [PD.ball((0, 0, -0.004), (base * 1.8, base * 1.8, 0.02))]
    for k in range(n):
        az = TAU * k / n * 2.4 + rnd.uniform(-0.4, 0.4)
        u = (k + 0.5) / n
        r = base * math.sqrt(rnd.random())
        out.append(leaf(rnd, (math.cos(az) * r, math.sin(az) * r, 0), az, h[1] + (h[0] - h[1]) * u * rnd.uniform(0.7, 1.1), w * rnd.uniform(0.75, 1.15),
                         lean[0] + (lean[1] - lean[0]) * u, rnd.uniform(*curl)))
    return out


def frond(rnd, L=0.5, rise=0.3, pairs=17, wide=0.32, droop=0.55, turn=0.0):
    """One fern frond, from the origin out along +Y: a stem that arches over, and pairs of lobed leaflets, longest a
    third of the way out, each cut into teeth and hanging a little from the stem."""
    def stem(u):
        return V(turn * u * u * L, L * (u - 0.1 * u * u), rise * math.sin(min(u, 1.0) * math.pi * droop) ** 0.75 if u > 0 else 0.0)
    out = [PD.limb([stem(u) for u in np.linspace(0.0, 1.0, 11)], [0.0105 - 0.0075 * u for u in np.linspace(0, 1, 11)], blend=0.0015)]
    for k in range(pairs):
        u = 0.16 + 0.82 * (k + 0.5) / pairs
        p, q = stem(u), stem(min(1.0, u + 0.03))
        f = (q - p).normalized()
        side = f.cross(V(0, 0, 1)).normalized()
        ln = wide * L * (math.sin(min(1.0, (u - 0.06) / 0.94) ** 0.62 * math.pi) ** 0.8 * 0.94 + 0.06)
        for sg in (-1, 1):
            if rnd.random() < 0.05:
                continue            # something ate it
            l_ = ln * rnd.uniform(0.82, 1.08)
            w = max(0.008, min(L * 0.82 / pairs * 1.22, 0.36 * l_ + 0.006))
            m = 7
            pts, ds = [], []
            sag = rnd.uniform(0.12, 0.3)
            for j in range(m):
                v = j / (m - 1)
                pts.append(p + side * sg * l_ * v * 0.94 + f * l_ * (0.34 * v - 0.05 * v * v) + V(0, 0, l_ * (0.06 * v - sag * v * v)))
                k_ = (1.0 - v) ** 0.55 * (1.0 if j % 2 == 0 else 0.76) + 0.12
                ds.append((max(w * k_ * 0.9, 0.0035), max(w * k_, 0.0035), 0.0042))
            out.append(PD.limb(pts, ds, blend=0.001))
    return out


# ================================================================ bones
def long_bone(a, b, r=0.02, snapped=False, bend=0.03, spin=0.0):
    """A thigh bone or its like from a to b: a bowed shaft, a ball on its neck at one end, two knuckles at the other;
    or snapped short, its broken end splintered and hollow."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    out = [PD.limb([(0, 0, 0.03 * L), (0, -bend * L * 0.7, 0.3 * L), (0, -bend * L, 0.55 * L), (0, 0, (0.8 if snapped else 0.95) * L)],
                   [2.3 * r, 1.7 * r, 1.6 * r, 2.1 * r], blend=0.006),
           PD.ball((0.75 * r, 0, 0.0), (1.75 * r, 2.0 * r, 1.9 * r), pair=True, blend=0.007),
           PD.cut(PD.limb([(0, -2 * r, -0.9 * r), (0, 2 * r, -0.9 * r)], 0.7 * r), blend=0.004)]
    if snapped:
        out.append(PD.group([PD.limb([(math.cos(q) * 0.7 * r, math.sin(q) * 0.7 * r, 0.74 * L), (math.cos(q) * 0.74 * r, math.sin(q) * 0.74 * r, (0.86 + 0.07 * math.sin(q * 2.3)) * L)],
                                     [0.8 * r, 0.3 * r]) for q in np.linspace(0, TAU, 7)[:-1]], blend=0.003))
        out.append(PD.cut(PD.limb([(0, 0, 0.78 * L), (0, 0, 1.1 * L)], [0.7 * r, 1.0 * r]), blend=0.002))
    else:
        out += [PD.limb([(0, 0, 0.95 * L), (0.9 * r, 0, 0.99 * L)], [1.7 * r, 1.3 * r], blend=0.006),
                PD.ball((1.5 * r, 0, L), 2.0 * r, blend=0.004), PD.ball((-0.8 * r, 0, 0.985 * L), (1.7 * r, 1.8 * r, 2.2 * r), blend=0.006)]
    out.append(PD.raise_(PD.ball((0, 0, L / 2), (8 * r, 8 * r, 1.4 * L)), by=0.0014, rough=0.014, blend=0.01))
    m = (Vector(d).to_track_quat('Z', 'Y').to_matrix() @ Matrix.Rotation(spin, 3, 'Z')).to_euler('XYZ')
    return PD.group(out, at=tuple(a), turn=tuple(math.degrees(q) for q in m), blend=0.004)


def rib(rnd, r, h, w=0.017, reach=0.95, **kw):
    """A rib standing in the XZ plane, from its head at x = r over the top and down: thick at the spine, flat and thin
    at its end. reach: how much of the arch is left."""
    a = np.linspace(0.02, math.pi * reach, 9)
    pts = [(r * math.cos(q), -0.012 * math.sin(q * 2), h * math.sin(q)) for q in a]
    k = np.linspace(1.0, 0.62, 9)
    return PD.limb(pts, [(w * q, w * 1.35 * q, w * q) for q in k], **kw)


def vertebra(s=1.0, **kw):
    """One bone of a spine lying along Y, its spur up."""
    return PD.group([PD.ball((0, 0, 0), (0.042 * s, 0.026 * s, 0.036 * s)), PD.limb([(0, 0, 0.008 * s), (0, 0.008 * s, 0.04 * s)], [0.017 * s, 0.01 * s], blend=0.005),
                     PD.limb([(-0.04 * s, 0.004 * s, 0.01 * s), (0, 0, 0.004 * s), (0.04 * s, 0.004 * s, 0.01 * s)], [0.011 * s, 0.016 * s, 0.011 * s], blend=0.005)], **{'blend': 0.004, **kw})


def skull(rnd, jaw=False, hole=True):
    """A human skull on the ground, facing -Y, life size: (its bone, the dark in its sockets)."""
    out = [PD.ball((0, 0.02, 0.1), (0.142, 0.182, 0.142)), PD.ball((0, -0.034, 0.108), (0.118, 0.09, 0.1), blend=0.03),
           PD.ball((0.04, 0.042, 0.112), (0.07, 0.09, 0.08), pair=True, blend=0.04), PD.ball((0, 0.082, 0.082), (0.1, 0.06, 0.09), blend=0.03),
           PD.ball((0, -0.05, 0.05), (0.082, 0.062, 0.07), blend=0.018),
           PD.raise_(PD.ball((0.07, -0.024, 0.088), (0.036, 0.085, 0.07), pair=True), by=-0.008, blend=0.022),
           PD.limb([(-0.054, -0.06, 0.09), (-0.03, -0.077, 0.101), (0, -0.076, 0.096), (0.03, -0.077, 0.101), (0.054, -0.06, 0.09)],
                   [0.013, 0.018, 0.015, 0.018, 0.013], blend=0.007),
           PD.limb([(0.026, -0.079, 0.05), (0.05, -0.07, 0.056), (0.065, -0.044, 0.063), (0.07, -0.008, 0.066), (0.066, 0.02, 0.07)],
                   [0.02, 0.022, 0.017, 0.011, 0.012], pair=True, blend=0.006),
           PD.ball((0, -0.072, 0.03), (0.064, 0.044, 0.036), blend=0.012),
           PD.limb([(0, -0.08, 0.09), (0, -0.092, 0.073)], [0.015, 0.013], blend=0.006),
           PD.cut(PD.ball((0.028, -0.09, 0.0765), (0.04, 0.066, 0.036), pair=True), blend=0.004),
           PD.cut(PD.group([PD.ball((0.007, -0.1, 0.053), (0.015, 0.05, 0.02), pair=True), PD.ball((0, -0.1, 0.066), (0.012, 0.045, 0.02))], blend=0.004), blend=0.002),
           PD.limb([(0.062, 0.03, 0.055), (0.056, 0.034, 0.03)], [0.022, 0.012], pair=True, blend=0.008)]
    teeth = []
    for k, a in enumerate(np.linspace(-58, 58, 10)):
        if k in (3, 8):
            continue
        q = math.radians(a - 90)
        teeth.append(PD.ball((0.031 * math.cos(q), -0.062 + 0.034 * math.sin(q), 0.0135), (0.0088, 0.0088, 0.017), blend=0.0016))
    out += teeth
    out += [PD.cut(f'[{PD.limb([(0.012, -0.05, 0.17), (0.022, -0.02, 0.18), (0.014, 0.01, 0.18), (0.028, 0.04, 0.18), (0.02, 0.075, 0.17)], [0.003, 0.005, 0.0055, 0.005, 0.003])}]',
                   on_surface=0, blend=0.0015),
            PD.cut(f'[{PD.limb([(0.022, -0.02, 0.18), (0.045, -0.026, 0.165), (0.06, -0.012, 0.15)], [0.005, 0.0045, 0.003])}]', on_surface=0, blend=0.0015)]
    if hole:                        # what killed him
        out += [PD.cut(PD.group([PD.ball((-0.036, -0.004, 0.166), (0.036, 0.03, 0.036)), PD.ball((-0.022, 0.012, 0.17), (0.022, 0.026, 0.036)), PD.ball((-0.046, -0.02, 0.158), 0.02)]), blend=0.0015),
                PD.cut(f'[{PD.limb([(-0.046, -0.03, 0.17), (-0.05, -0.055, 0.14), (-0.044, -0.068, 0.12)], [0.005, 0.004, 0.003])}]', on_surface=0, blend=0.0015)]
    out.append(PD.raise_(PD.ball((0, 0, 0.09), 0.4), by=0.0012, rough=0.012, blend=0.01))
    dark = [PD.ball((0.028, -0.066, 0.077), (0.037, 0.04, 0.033), pair=True), PD.ball((0, -0.075, 0.058), (0.02, 0.022, 0.026))]
    if hole:
        dark.append(PD.ball((-0.033, 0.002, 0.143), (0.036, 0.034, 0.02)))
    if jaw:
        out.append(jawbone(at=(0, 0.004, -0.004)))
    return PD.group(out, blend=0.003), PD.group(dark, blend=0.001)


def jawbone(**kw):
    """A lower jaw, its teeth up."""
    out = [PD.limb([(0.05, 0.022, 0.056), (0.053, 0.012, 0.028), (0.046, -0.016, 0.012), (0.03, -0.058, 0.01), (0, -0.074, 0.011), (-0.03, -0.058, 0.01), (-0.046, -0.016, 0.012), (-0.053, 0.012, 0.028), (-0.05, 0.022, 0.056)],
                   [(0.011, 0.018, 0.013), (0.012, 0.028, 0.02), (0.013, 0.018, 0.021), (0.014, 0.015, 0.021), (0.017, 0.015, 0.024), (0.014, 0.015, 0.021), (0.013, 0.018, 0.021), (0.012, 0.028, 0.02), (0.011, 0.018, 0.013)])]
    for k, a in enumerate(np.linspace(-66, 66, 10)):
        if k in (2, 6):
            continue
        q = math.radians(a - 90)
        out.append(PD.ball((0.034 * math.cos(q), -0.03 + 0.04 * math.sin(q), 0.0255), (0.0085, 0.0085, 0.013), blend=0.0014))
    return PD.group(out, **{'blend': 0.004, **kw})


# ================================================================ casks and wheels
def arc_slab(r0, r1, a0, a1, th, n=None, bite=None, **kw):
    """A flat ring sector in the XZ plane (angles in degrees), th thick along Y."""
    n = n or max(4, int(abs(a1 - a0) / 2.6))
    o = [(math.cos(math.radians(a0 + (a1 - a0) * k / n)), math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    return PD.slab([(r1 * c, r1 * s) for c, s in o] + [(r0 * c, r0 * s) for c, s in reversed(o)], th, on='xz', **kw)


def wheel(rnd, R=0.55, spokes=10, felloes=5, gone=(), arc=None, snapped=()):
    """A cart wheel in the XZ plane, its axle along Y: (felloes, spokes and nave, iron). arc=(a0, a1) degrees: the part
    of the rim that is left; gone: spokes missing; snapped: spokes broken short."""
    a0, a1 = arc or (0.0, 360.0)
    rim, sp, iron = [], [], []
    seg = 360.0 / felloes
    k = 0
    while k * seg < a1:
        b0, b1 = max(a0, k * seg), min(a1, (k + 1) * seg)
        k += 1
        if b1 - b0 < 6:
            continue
        g = 0.35
        f = [arc_slab(R - 0.072, R, b0 + g, b1 - g, 0.07, round=0.014, corner=0.003)]
        for q in np.arange(b0 + 8, b1 - 4, 9):          # the grain worn open along it
            f.append(PD.raise_(PD.limb([(math.cos(math.radians(q + e)) * (R - 0.036 + 0.01 * math.sin(q)), 0, math.sin(math.radians(q + e)) * (R - 0.036 + 0.01 * math.sin(q))) for e in (-5, 0, 5)],
                                       (0.007, 0.2, 0.007)), by=-0.0025, blend=0.004))
        for _ in range(2):
            q = math.radians(rnd.uniform(b0, b1))
            f.append(PD.cut(PD.ball((math.cos(q) * (R - 0.074), rnd.choice((-1, 1)) * 0.03, math.sin(q) * (R - 0.074)), rnd.uniform(0.02, 0.045)), blend=0.003))
        rim.append(PD.group(f, blend=0.002))
    if arc:                                             # where it broke: splintered
        for q, sg in ((a0, 1), (a1, -1)):
            for j in range(5):
                rr = R - 0.012 - 0.012 * j
                e = [math.radians(q + sg * u) for u in (7, 1, -rnd.uniform(1.5, 7))]
                rim.append(PD.limb([(rr * math.cos(t), 0.014 * math.sin(j * 2.2), rr * math.sin(t)) for t in e], [0.02, 0.016, 0.004], blend=0.003))
    for i in range(spokes):
        if i in gone:
            continue
        q = 360.0 * (i + 0.5) / spokes
        ln = R - 0.06
        if i in snapped:
            ln = R * rnd.uniform(0.42, 0.66)
        s_ = [PD.limb([(0.06, 0, 0), (0.15, 0, 0), (0.3, 0, 0), (ln, 0, 0)], [(0.03, 0.05, 0.036), (0.03, 0.046, 0.034), (0.03, 0.036, 0.03), (0.02, 0.034, 0.032)], blend=0.004)]
        if i in snapped:
            s_ += [PD.limb([(ln - 0.04, y, z), (ln + rnd.uniform(0.01, 0.06), y * 1.2, z * 1.3)], [0.018, 0.003], blend=0.002) for y, z in ((0.009, 0.006), (-0.01, 0.003), (0.0, -0.009))]
        s_.append(PD.raise_(PD.limb([(0.1, 0, 0), (0.25, 0, 0.002), (ln, 0, 0)], (0.006, 0.2, 0.006)), by=-0.002, blend=0.004))
        sp.append(PD.group(s_, turn=(0, -q, 0), blend=0.003))
    nave = [PD.limb([(0, 0, z) for z in (-0.13, -0.1, -0.05, 0.0, 0.05, 0.1, 0.13)], [(2 * r, 2 * r, 0.02) for r in (0.056, 0.066, 0.088, 0.096, 0.088, 0.066, 0.056)]),
            PD.cut(PD.limb([(0, 0, -0.2), (0, 0, -0.112)], 0.05), blend=0.002), PD.cut(PD.limb([(0, 0, 0.2), (0, 0, 0.112)], 0.05), blend=0.002)]
    for a in (20, 130, 245, 310):                       # the nave has checked
        q = math.radians(a)
        nave.append(PD.cut(PD.limb([(0.1 * math.cos(q), 0.1 * math.sin(q), -0.09), (0.098 * math.cos(q + 0.05), 0.098 * math.sin(q + 0.05), 0.03)], [(0.008, 0.008, 0.02), (0.003, 0.003, 0.02)]), blend=0.0015))
    sp.append(PD.group(nave, turn=(90, 0, 0), blend=0.004))
    bands = [FM.ring(z, r, r, 0.018, 0.012) for z, r in ((-0.108, 0.066), (0.108, 0.066), (-0.062, 0.087), (0.062, 0.087))]
    bands += [PD.limb([(0, 0, -0.16), (0, 0, 0.16)], 0.046), PD.ball((0, 0, -0.158), (0.062, 0.062, 0.022)), PD.ball((0, 0, 0.158), (0.062, 0.062, 0.022)),
              PD.limb([(-0.045, 0, 0.148), (0.045, 0, 0.148)], 0.013), PD.limb([(-0.045, 0, -0.148), (0.045, 0, -0.148)], 0.013)]
    iron.append(PD.group(bands, turn=(90, 0, 0), blend=0.0015))
    t0, t1 = (a0, a1) if arc else (0.0, 180.0)
    iron.append(arc_slab(R - 0.002, R + 0.016, t0 - (3 if arc else 0.2), t1 + (5 if arc else 0.2), 0.082, round=0.006))
    if not arc:
        iron.append(arc_slab(R - 0.002, R + 0.016, 179.8, 360.2, 0.082, round=0.006))
    dogs = []                                           # the clamps that hold each joint
    for k in range(felloes):
        q = k * seg
        if a0 + 5 < q < a1 - 5 or not arc:
            for y in (-0.038, 0.038):
                dogs.append(arc_slab(R - 0.05, R - 0.026, q - 4.6, q + 4.6, 0.01, n=3, at=(0, y, 0), round=0.004))
                dogs += [PD.ball((math.cos(math.radians(q + e)) * (R - 0.038), y * 1.16, math.sin(math.radians(q + e)) * (R - 0.038)), (0.015, 0.012, 0.015)) for e in (-3.2, 3.2)]
    iron += dogs
    return rim, sp, iron


def cask(rnd, r=0.21, h=0.72, staves=14, head='broken', belly=0.22):
    """A cask standing on the origin: (staves, head boards, hoops, the dark inside). head: 'whole' or 'broken' in."""
    def rad(z):
        return r * (1.0 + belly * max(0.0, math.sin(math.pi * z / h)) ** 0.9)
    st, hd, ir, dk = [], [], [], []
    zs = [0.0, 0.14, 0.32, 0.5, 0.68, 0.86, 1.0]
    for k in range(staves):
        a = TAU * k / staves
        top = h - abs(rnd.gauss(0, 0.006))
        half = [math.pi * (rad(z * h) + 0.004) / staves - 0.0022 for z in zs]
        g = [PD.limb([(0, -rad(z * h) + 0.012, z * top) for z in zs], [(2.5 * w, 0.028, 0.02) for w in half], blend=0.002)]
        side = [(w, z * top) for w, z in zip(half, zs)]
        g.append(PD.keep(PD.slab([(x, z - (0.02 if i == 0 else 0)) for i, (x, z) in enumerate(side)] + [(-x, z) for x, z in reversed(side)], 3.0, on='xz'), blend=0.002))
        for _ in range(2):
            x = rnd.uniform(-0.5, 0.5) * half[3]
            g.append(PD.raise_(PD.limb([(x, -0.3, rnd.uniform(0, 0.3) * h), (x + rnd.uniform(-0.005, 0.005), -0.3, h * 0.5), (x, -0.3, rnd.uniform(0.7, 1.0) * h)], (0.006, 0.9, 0.006)), by=-0.0024, blend=0.004))
        if rnd.random() < 0.45:
            x = rnd.uniform(-0.4, 0.4) * half[0]
            g.append(PD.cut(PD.limb([(x, -0.2, h + 0.03), (x + 0.004, -0.2, h * rnd.uniform(0.72, 0.88))], [(0.009, 0.5, 0.009), (0.0015, 0.5, 0.002)]), blend=0.001))
        st.append(PD.group(g, turn=(0, 0, math.degrees(a)), blend=0.002))
    rh, zh = rad(h * 0.93) - 0.008, h - 0.035
    n = 5
    for k in range(n):
        w = 2 * rh / n
        x = -rh + w * (k + 0.5)
        if head == 'broken' and k in (2, 3):
            if k == 2:              # a stub left at the back
                hd.append(PD.group([PD.slab([(x - w / 2 + 0.002, rh * 0.35), (x - w * 0.1, rh * 0.2), (x + w * 0.2, rh * 0.42), (x + w / 2 - 0.002, rh * 0.28), (x + w / 2 - 0.002, rh), (x - w / 2 + 0.002, rh)], 0.022, on='xy', at=(0, 0, zh), round=0.006)], blend=0.002))
            continue
        g = [PD.slab([(x - w / 2 + 0.002, -rh * 1.05), (x + w / 2 - 0.002, -rh * 1.05), (x + w / 2 - 0.002, rh * 1.05), (x - w / 2 + 0.002, rh * 1.05)], 0.022, on='xy', at=(0, 0, zh), round=0.006),
             PD.keep(PD.limb([(0, 0, zh - 0.1), (0, 0, zh + 0.1)], 2 * rh), blend=0.001),
             PD.raise_(PD.limb([(x + rnd.uniform(-0.3, 0.3) * w, -rh, zh), (x, 0, zh), (x + rnd.uniform(-0.3, 0.3) * w, rh, zh)], (0.006, 0.006, 0.08)), by=-0.002, blend=0.004)]
        hd.append(PD.group(g, blend=0.002))
    for i, (u, w) in enumerate(((0.06, 0.042), (0.25, 0.036), (0.75, 0.036), (0.935, 0.042))):
        z = u * h
        rr = rad(z) + 0.004
        tl = (0.0, 0.007, -0.012, 0.004)[i]
        ir.append(PD.group([FM.ring(z, rr, rr, w, 0.011, n=24, wave=lambda a, tl=tl: tl * math.cos(math.radians(a - 60))), FM.ring(z + w * 0.42, rr + 0.001, rr + 0.001, 0.007, 0.012, n=24, wave=lambda a, tl=tl: tl * math.cos(math.radians(a - 60)), blend=0.002)], blend=0.0015))
        q = math.radians(-112 + 37 * i)
        for dq in (0.0, 0.11):
            ir.append(PD.ball(((rr + 0.006) * math.cos(q + dq), (rr + 0.006) * math.sin(q + dq), z + tl * math.cos(q - 1.05)), 0.014, blend=0.0008))
    dk.append(PD.limb([(0, 0, z * h) for z in (0.03, 0.3, 0.6, 0.88)], [(2 * rad(z * h) - 0.026,) * 2 + (0.02,) for z in (0.03, 0.3, 0.6, 0.88)]))
    if head == 'broken':
        dk.append(PD.cut(PD.limb([(0, 0, h * 0.72), (0, 0, h * 1.2)], 2 * rh - 0.02), blend=0.004))
    return st, hd, ir, dk


# ================================================================ materials: 3D Builds parts carry no UVs, so all in object space
def _polar(g, along, around, axis='y'):
    """Object space turned to a wheel's (axle along Y) or a tree's (axis 'z') own: (angle, radius, along the axle)."""
    nt = g.nt
    sep = g.N.new('ShaderNodeSeparateXYZ')
    g.L.new(g.obj, sep.inputs[0])
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    u, w, ax = {'y': (x, z, y), 'z': (x, y, z), 'x': (y, z, x)}[axis]
    ang = _math(nt, 'ARCTAN2', w, u)
    rad = _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', u, u), _math(nt, 'MULTIPLY', w, w)))
    com = g.N.new('ShaderNodeCombineXYZ')
    g.L.new(_math(nt, 'MULTIPLY', ang, around), com.inputs[0])
    g.L.new(_math(nt, 'MULTIPLY', rad, along), com.inputs[1])
    g.L.new(ax, com.inputs[2])
    return com.outputs[0], rad, ang


def _tone(g, amount):
    """Each board, each copy, its own shade."""
    nt = g.nt
    oi = g.N.new('ShaderNodeObjectInfo')
    fr = g.N.new('ShaderNodeMath')
    fr.operation = 'FRACT'
    g.L.new(_math(nt, 'ADD', _math(nt, 'MULTIPLY', g.geo.outputs['Random Per Island'], 7.31), _math(nt, 'MULTIPLY', oi.outputs['Random'], 3.17)), fr.inputs[0])
    return _maprange(nt, fr.outputs[0], 0.0, 1.0, 1.0 - amount, 1.0 + 0.6 * amount), fr.outputs[0]


def lumber(name, color='#4a3a2a', seed=45, axis='x', mud=1.0, mud_h=0.16, wear=0.5, moss=0.0, blood=0.0, tone=0.3, dark=0.8):
    """Worked wood left out in the weather. axis: the way its grain runs in the part's space: 'x', 'y', 'z', 'rim' (round
    a wheel), 'spoke' (out from its nave), 'rings' (a sawn end across Z) or 'rings_x'. Each board takes its own tone; its edges wear
    pale and silver, its grooves, splits and joints pack with grime."""
    hit, key = _key('p_lumber', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.03)
    nt = g.nt
    if axis in 'xyz':
        vec = g.stretched(*{'x': (0.06, 1.0, 1.0), 'y': (1.0, 0.06, 1.0), 'z': (1.0, 1.0, 0.06)}[axis])
    elif axis == 'rim':
        vec = _polar(g, 1.0, 0.03)[0]
    elif axis == 'spoke':
        vec = _polar(g, 0.06, 0.25)[0]
    else:
        vec = _polar(g, 1.0, 0.004, axis[-1] if axis[-2] == '_' else 'z')[0]
    shade, rnd = _tone(g, tone)
    grain = g.noise(38.0, detail=6.0, vec=vec, w=1.0)
    broad = g.noise(11.0, detail=3.0, vec=vec, w=4.0)
    split = _maprange(nt, _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', g.noise(14.0, detail=2.0, vec=vec, w=2.0), 0.5)), 0.0, 0.012, 1.0, 0.0)
    c = g.col(color, 'wood')
    col = _mix(nt, 'MULTIPLY', c, _maprange(nt, grain, 0.3, 0.7, 0.62, 1.22))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, broad, 0.3, 0.7, 0.8, 1.15))
    col = _mix(nt, 'MULTIPLY', col, shade)
    grey = _maprange(nt, _math(nt, 'ADD', g.noise(3.0, detail=6.0, w=3.0), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', rnd, 0.5), 0.2)), 0.4, 0.7, 0.0, wear)
    col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', g.col('#77716a', 'wood'), _maprange(nt, grain, 0.3, 0.7, 0.68, 1.18)), grey)
    col = _mix(nt, 'MIX', col, tuple(min(1.0, q * 2.6 + 0.02) for q in c), _math(nt, 'MULTIPLY', g.edge, 0.55))
    col = _mix(nt, 'MIX', col, g.col('#0f0c09', 'wood'), _math(nt, 'MULTIPLY', split, dark))
    col = _mix(nt, 'MIX', col, g.col('#17110b', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.85))
    bm = g.blood(blood)
    if bm is not None:
        col = _mix(nt, 'MIX', col, g.col(COL['oxblood_dry'], 'cloth'), bm)
    if moss > 0:
        drive = _math(nt, 'ADD', _up(g), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(7.0, detail=6.0, w=14.0), 0.5), 1.4))
        t = 1.25 - 0.85 * moss
        col = _mix(nt, 'MIX', col, _mix(nt, 'MIX', g.col('#232a13', 'cloth'), g.col('#454d24', 'cloth'), _maprange(nt, g.noise(60.0, w=15.0), 0.3, 0.7)),
                   _maprange(nt, drive, t, t + 0.2))
    if mud > 0:
        col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=mud_h, amount=mud))
    g.bump(grain, 1.6)
    g.bump(split, -3.0)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.3
    m = g.finish(col, 0.82, 0.0)
    _CACHE[key] = m
    return m


def rind(name, color='#3d3229', seed=33, axis='x', moss=0.3, lichen=0.3, mud=1.0):
    """Bark whose plates and furrows are modelled: the furrows black, the plates' lips worn grey, moss where it faces
    the sky, lichen in scabs. axis: the trunk's."""
    hit, key = _key('p_rind', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.03)
    nt = g.nt
    vec = g.stretched(*{'x': (0.22, 1.0, 1.0), 'z': (1.0, 1.0, 0.22)}[axis])
    n = g.noise(26.0, detail=5.0, rough=0.62, distort=0.3, vec=vec, w=1.0)
    fur = _maprange(nt, _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', n, 0.5)), 0.0, 0.05, 1.0, 0.0)
    patch = g.noise(6.0, detail=5.0, w=2.0)
    fine = g.noise(70.0, detail=4.0, w=3.0)
    c = g.col(color, 'wood')
    col = _mix(nt, 'MULTIPLY', c, _maprange(nt, g.noise(13.0, detail=4.0, vec=vec, w=5.0), 0.25, 0.75, 0.6, 1.35))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, patch, 0.3, 0.7, 0.75, 1.2))
    col = _mix(nt, 'MIX', col, g.col('#8a7f70', 'wood'), _math(nt, 'MULTIPLY', g.edge, 0.42))
    col = _mix(nt, 'MIX', col, g.col('#0e0b08', 'wood'), _math(nt, 'MULTIPLY', fur, 0.6))
    if lichen > 0:
        lm = _math(nt, 'MULTIPLY', _maprange(nt, g.noise(9.0, detail=8.0, rough=0.75, w=11.0), 0.66 - 0.1 * lichen, 0.69 - 0.1 * lichen), _maprange(nt, fine, 0.3, 0.55))
        col = _mix(nt, 'MIX', col, g.col('#858a74', 'stone'), _math(nt, 'MULTIPLY', lm, 0.75))
    if moss > 0:
        drive = _math(nt, 'ADD', _up(g), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(7.0, detail=6.0, w=14.0), 0.5), 1.4))
        t = 1.25 - 0.85 * moss
        mm = _maprange(nt, drive, t, t + 0.2)
        col = _mix(nt, 'MIX', col, _mix(nt, 'MIX', g.col('#28301a', 'cloth'), g.col('#4d5628', 'cloth'), _maprange(nt, fine, 0.3, 0.7)), mm)
        g.bump(_math(nt, 'MULTIPLY', mm, g.noise(110.0, detail=3.0, w=15.0)), 3.0)
    col = _mix(nt, 'MIX', col, g.col('#0c0a07', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.88))
    if mud > 0:
        col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=0.08, amount=mud))
    g.bump(fur, -3.0)
    g.bump(fine, 1.5)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.25
    m = g.finish(col, 0.9, 0.0)
    _CACHE[key] = m
    return m


def sward(name, root='#1d2110', color='#39411e', tip='#7a7440', dead='#8a7647', dead_share=0.3, h=0.2, seed=35, rough=0.62, flat=False):
    """Grass and leaves modelled blade by blade: dark at the root, paler to the tip (h: how tall, m; flat: by distance
    out along the frond instead), each tuft its own shade, some of it dead."""
    hit, key = _key('p_sward', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.05)
    nt = g.nt
    sep = g.N.new('ShaderNodeSeparateXYZ')
    g.L.new(g.obj, sep.inputs[0])
    up = _maprange(nt, sep.outputs['Y' if flat else 'Z'], 0.0, h)
    shade, rnd = _tone(g, 0.28)
    pat = g.noise(9.0, detail=3.0, w=1.0)
    t = _math(nt, 'ADD', up, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', pat, 0.5), 0.6))
    col = _mix(nt, 'MIX', g.col(root, 'cloth'), g.col(color, 'cloth'), _maprange(nt, t, 0.0, 0.35))
    col = _mix(nt, 'MIX', col, g.col(tip, 'cloth'), _maprange(nt, t, 0.4, 1.1))
    if dead_share > 0:
        dm = _maprange(nt, _math(nt, 'ADD', g.noise(14.0, detail=2.0, w=3.0), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', rnd, 0.5), 0.3)), 0.72 - 0.35 * dead_share, 0.78 - 0.35 * dead_share)
        col = _mix(nt, 'MIX', col, g.col(dead, 'cloth'), _math(nt, 'MULTIPLY', dm, _maprange(nt, up, 0.1, 0.5)))
    col = _mix(nt, 'MULTIPLY', col, shade)
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.cavity, 0.0, 1.0, 1.0, 0.4))
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.35
    try:
        g.bsdf.inputs['Subsurface Weight'].default_value = 0.15
        g.bsdf.inputs['Subsurface Radius'].default_value = (0.5, 0.8, 0.3)
        g.bsdf.inputs['Subsurface Scale'].default_value = 0.01
    except KeyError:
        pass
    m = g.finish(col, rough, 0.0)
    _CACHE[key] = m
    return m


def soft(name, color='#35261a', pale='#6b5338', seed=5, speck=120.0, bump=3.0, edge=0.5, rough=0.95, cav='#0d0a07'):
    """A plain matt stuff with a nap: moss, a reed's felt head, bracket fungus."""
    hit, key = _key('p_soft', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.02)
    nt = g.nt
    fine = g.noise(speck, detail=3.0, w=1.0)
    col = _mix(nt, 'MIX', g.col(color, 'cloth'), g.col(pale, 'cloth'), _maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', fine, 0.6), _math(nt, 'MULTIPLY', g.noise(14.0, w=2.0), 0.5)), 0.42, 0.72))
    col = _mix(nt, 'MIX', col, g.col(pale, 'cloth'), _math(nt, 'MULTIPLY', g.edge, edge))
    col = _mix(nt, 'MIX', col, g.col(cav, 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.8))
    g.bump(fine, bump)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.2
    m = g.finish(col, rough, 0.0)
    _CACHE[key] = m
    return m


def moss():
    return soft('moss_cushion', '#262d15', '#525a2a', seed=6, speck=150.0, bump=4.0, edge=0.3, cav='#10140a')
