"""Forms and materials for what stands on the map (assets/terrain.py): broken rock, coursed masonry, fluted drums, barked
trunks and roots, conifer boughs, leaf sprays, fronds, grass and moss, as 3D Builds shapes (gb/pd.py).

Unlike a figure, terrain is drawn in tiles: 1 unit is one tile (a metre in the part files), +Y north, +Z up, the tile's
centre at the origin. A pixel of the master is about 0.002, one of the shipped sprite 0.004.

A plant is a few parts built once (a bough, a spray of leaves, a tuft) and set down many times by Kit.copy: the copies
share one mesh and take their own shade. No weapon is modelled here.
"""
import math
import random
from concurrent.futures import ThreadPoolExecutor

import bmesh
import bpy
import numpy as np
from bmesh.types import BMVert
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from . import b3d
from . import pd as PD
from .grit import COL, _G, _lerp
from .mat import _CACHE, MODE, _maprange, _math, _mix

TAU = 2.0 * math.pi
FAMILY = 'terrain'
CAM = Vector((0.0, -math.sqrt(0.5), math.sqrt(0.5)))        # toward the house camera


# ================================================================ small tools
def V(*a):
    return Vector(a)


def degs(m):
    """A rotation matrix (3x3) as the turn: option."""
    return tuple(math.degrees(a) for a in Matrix(m).to_euler('XYZ'))


def turn_to(n, spin=0.0):
    """The turn: that lays local +Z along n, first spun about it."""
    q = Vector(n).normalized().to_track_quat('Z', 'Y').to_matrix()
    return degs(q @ Matrix.Rotation(spin, 3, 'Z'))


def turn_y(d, up=(0.0, 0.0, 1.0), roll=0.0):
    """The turn: that lays local +Y along d (a leaf from its stalk to its tip) and keeps +Z as near `up` as it can."""
    y = Vector(d).normalized()
    x = y.cross(Vector(up))
    if x.length < 1e-4:
        x = Vector((1, 0, 0))
    x.normalize()
    m = Matrix((x, y, x.cross(y))).transposed()
    return degs(m @ Matrix.Rotation(roll, 3, 'Y'))


def rnd_dir(r):
    return V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)).normalized()


def ground(z=-0.004, size=3.0):
    """Cut everything off at the ground."""
    s = size / 2
    return PD.cut(PD.slab([(-s, -s), (s, -s), (s, s), (-s, s)], 1.0, on='xy', at=(0, 0, z - 0.5)), blend=0.001)


def box(x0, x1, y0, y1, z0, z1, **kw):
    """A plain block between bounds."""
    return PD.slab([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z1 - z0, on='xy', at=(0, 0, (z0 + z1) / 2), **kw)


# ================================================================ parts: queued, built four at a time, loaded
def _islands(n, F):
    """A label for each vertex: which separate piece of the mesh it belongs to."""
    par = np.arange(n)
    a = np.concatenate([F[:, 0], F[:, 1]])
    b = np.concatenate([F[:, 1], F[:, 2]])
    while True:
        la, lb = par[a], par[b]
        d = la != lb
        if not d.any():
            return par
        lo, hi = np.minimum(la[d], lb[d]), np.maximum(la[d], lb[d])
        np.minimum.at(par, hi, lo)
        while True:
            q = par[par]
            if (q == par).all():
                break
            par = q


def _hash(q):
    x = np.sin(q * 127.1 + 311.7) * 43758.5453
    return x - np.floor(x)


class Kit:
    """One sprite's parts. add() queues a Sculpt; build() writes them, builds what changed (four 3D Builds runs at once)
    and loads them; copy() sets another down."""

    def __init__(self):
        self.q, self.ob = [], {}

    def add(self, name, mat, shapes, blend=0.004, detail=0.003, wear=0.006, smooth=60.0, color='#6b6860'):
        s = PD.Sculpt(FAMILY, name, blend=blend, detail=detail, color=color)
        s.add(*shapes)
        self.q.append((s, mat, wear, smooth))
        return s

    def build(self):
        for s, *_ in self.q:
            s.write()
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(lambda e: b3d.export(FAMILY, [e[0].name]), self.q))
        for s, mat, wear, smooth in self.q:
            ob = b3d.load(FAMILY, s.name, mat, smooth=smooth, wear=wear)
            _tag(ob)
            self.ob[s.name] = ob
        self.q = []
        return self.ob

    def stock(self, *names):
        """Parts that are only ever copied: taken off the stage."""
        for n in names:
            ob = self.ob[n]
            bpy.context.scene.collection.objects.unlink(ob)

    def copy(self, name, at=(0, 0, 0), rot=None, scale=1.0, mat=None):
        """Another of a part, sharing its mesh: rot a 3x3 matrix or degrees about x, y, z."""
        src = self.ob[name]
        c = bpy.data.objects.new(name, src.data)
        bpy.context.scene.collection.objects.link(c)
        R = Matrix(rot).to_4x4() if rot is not None and hasattr(rot[0], '__len__') else \
            Euler([math.radians(a) for a in (rot or (0, 0, 0))], 'XYZ').to_matrix().to_4x4()
        S = Matrix.Diagonal((*((scale,) * 3 if isinstance(scale, (int, float)) else scale), 1.0))
        c.matrix_world = Matrix.Translation(Vector(at)) @ R @ S
        if mat is not None:
            c.material_slots[0].link = 'OBJECT'
            c.material_slots[0].material = mat
        return c


def _tag(ob):
    """Give each separate piece of a part its own tone, and its own patch of texture to be cut from: a wall's stones came
    from different beds. Both are read from where the piece stands, across a tile's width alike, so a stone that spans
    the seam between two wall tiles is one stone."""
    me = ob.data
    n = len(me.vertices)
    P = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', P)
    P = P.reshape(-1, 3)
    F = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', F)
    lab = _islands(n, F.reshape(-1, 3))
    _, inv = np.unique(lab, return_inverse=True)
    cnt = np.bincount(inv)
    C = np.stack([np.bincount(inv, P[:, k]) / cnt for k in range(3)], 1)
    q = np.round(np.stack([np.mod(C[:, 0] + 10.0, 1.0), C[:, 1], C[:, 2]], 1) / 0.004) * 0.004
    q[:, 0] = np.mod(q[:, 0] + 0.002, 1.0)
    key = q @ np.array((3.7, 11.3, 23.9))
    tone = _hash(key)
    off = np.stack([_hash(key + 5.1), _hash(key + 9.7), _hash(key + 17.3)], 1) * 40.0
    G = P - C[inv] + off[inv]
    me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', tone[inv].astype(np.float32))
    me.attributes.new('grain', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', G.astype(np.float32).ravel())


class Skin:
    """A built part's surface, to set moss on."""

    def __init__(self, *obs):
        self.trees = [BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in obs]

    def down(self, x, y, z=3.0):
        best = None
        for t in self.trees:
            p, n, _, _ = t.ray_cast(V(x, y, z), V(0, 0, -1))
            if p is not None and (best is None or p.z > best[0].z):
                best = (p, n)
        return best

    def near(self, p):
        best, bd = None, 1e9
        for t in self.trees:
            q, n, _, d = t.find_nearest(Vector(p))
            if q is not None and d < bd:
                best, bd = (q, n), d
        return best


def moss_on(skin, r, patches, box_, size=(0.011, 0.026), spread=0.07, per=45, up=0.35, z0=0.05, thick=0.42, keep=None):
    """Cushions of moss where a surface faces the sky: each patch a crowd of small domes, big in its middle, thinning to
    its ragged edge. box_: (x0, x1, y0, y1) to look in."""
    out = []
    tries = 0
    done = 0
    while done < patches and tries < patches * 60:
        tries += 1
        hit = skin.down(r.uniform(box_[0], box_[1]), r.uniform(box_[2], box_[3]))
        if hit is None or hit[1].z < up + 0.15 or hit[0].z < z0 or (keep and not keep(hit[0])):
            continue
        done += 1
        c = hit[0]
        sx, sy = spread * r.uniform(0.6, 1.3), spread * r.uniform(0.6, 1.3)
        for _ in range(int(per * r.uniform(0.7, 1.3))):
            u, w = r.gauss(0, 0.43), r.gauss(0, 0.43)
            h = skin.down(c.x + u * sx, c.y + w * sy)
            if h is None or h[1].z < up or h[0].z < z0 or abs(h[0].z - c.z) > spread * 1.6:
                continue
            s = (size[0] + (size[1] * 1.35 - size[0]) * math.exp(-(u * u + w * w) * 2.2)) * r.uniform(0.7, 1.2)
            out.append(PD.ball(h[0] + h[1] * s * 0.03, (s, s * r.uniform(0.75, 1.0), s * thick), turn=turn_to(h[1], r.uniform(0, 3)), blend=0.005))
    return out


# ================================================================ stone
class Hull:
    """A few random points' convex hull: a rock's planes and corners. Draws from rnd (numpy) just as the first terrain
    kit's rock() did, so a rock keeps the outline the board knows."""

    def __init__(self, rnd, size, n=16, shrink=0.97):
        sx, sy, sz = size
        self.size = size
        bm = bmesh.new()
        for _ in range(n):
            d = rnd.normal(size=3)
            d /= np.linalg.norm(d)
            r = rnd.uniform(0.72, 1.0) * shrink
            bm.verts.new((d[0] * sx * 0.5 * r, d[1] * sy * 0.5 * r, d[2] * sz * 0.5 * r))
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        junk = [e for e in res.get('geom_interior', []) + res.get('geom_unused', []) if isinstance(e, BMVert)]
        if junk:
            bmesh.ops.delete(bm, geom=list(set(junk)), context='VERTS')
        bm.normal_update()
        self.faces = []
        for f in bm.faces:
            nr = f.normal.copy()
            c = f.calc_center_median()
            if nr.dot(c) < 0:
                nr.negate()
            self.faces.append((nr, nr.dot(c), f.calc_area(), c.copy()))
        self.faces.sort(key=lambda e: -e[2])
        self.edges = []
        for e in bm.edges:
            if len(e.link_faces) == 2:
                a, b = (f.normal.copy() for f in e.link_faces)
                a, b = (q if q.dot(f.calc_center_median()) > 0 else -q for q, f in zip((a, b), e.link_faces))
                self.edges.append((e.verts[0].co.copy(), e.verts[1].co.copy(), a, b))
        bm.free()

    def ray(self, o, d):
        """Where a ray from inside leaves the hull, and the face's normal there."""
        best, nn = 1e9, V(0, 0, 1)
        for n, h, _, _ in self.faces:
            q = n.dot(d)
            if q > 1e-6:
                t = (h - n.dot(o)) / q
                if t < best:
                    best, nn = t, n
        return o + d * best, nn


def crack(hull, r, L, w, face=CAM, steps=9, fork=0.5):
    """A fissure wandering over a rock's surface from a place that faces `face`: closed-in cuts, one or two forking."""
    d = (Vector(face) + rnd_dir(r) * 0.75).normalized()
    p, n = hull.ray(V(0, 0, 0), d)
    t = n.cross(rnd_dir(r)).normalized()
    out = []

    def walk(p, n, t, L, w, steps):
        pts = [p]
        for k in range(steps):
            t2 = (t + n.cross(t) * r.uniform(-0.75, 0.75)).normalized()
            q, n2 = hull.ray(V(0, 0, 0), (p + t2 * L / steps).normalized())
            pts.append(q)
            t = (t2 - n2 * t2.dot(n2)).normalized()
            p, n = q, n2
        ws = [w * (0.35 + 0.65 * math.sin(math.pi * min(1.0, (k + 0.6) / (len(pts) - 0.4)))) * r.uniform(0.75, 1.2) for k in range(len(pts))]
        ws[-1] = w * 0.3
        out.append(PD.limb(pts, ws))
        return pts, n, t
    pts, n1, t1 = walk(p, n, t, L, w, steps)
    if r.random() < fork:
        k = len(pts) // 2
        q, n2 = hull.ray(V(0, 0, 0), pts[k].normalized())
        walk(q, n2, (n2.cross(t) * r.choice((-1, 1)) + t * 0.6).normalized(), L * 0.45, w * 0.75, max(3, steps // 2))
    return [PD.cut(s, blend=0.0025) for s in out]


def chip(r, e, m, along, bite, half, blend=0.003):
    """A corner or an arris broken off at e: a tilted flat cut `bite` deep across the outward direction m, ending in a
    broken step `half` away on each side."""
    q = 0.6
    sq = [(-q, -q), (q, -q), (q, q), (-q, q)]

    def hs(n, p):
        return PD.slab(sq, 2 * q, on='xy', at=Vector(p) + n * q, turn=turn_to(n))
    e, m, along = Vector(e), Vector(m), Vector(along)
    n1 = (m + rnd_dir(r) * 0.3).normalized()
    a = (-along + m * r.uniform(0.0, 0.7) + rnd_dir(r) * 0.3).normalized()
    b = (along + m * r.uniform(0.0, 0.7) + rnd_dir(r) * 0.3).normalized()
    return PD.cut(PD.group([hs(n1, e - m * bite), PD.keep(hs(a, e + along * half), blend=0.002), PD.keep(hs(b, e - along * half), blend=0.002)],
                           blend=0.002), blend=blend)


def rock(hull, r, R=None, t=(0, 0, 0), scale=1.0, edge=0.01, facets=5, chips=1.0, dish=3, cracks=2, strata=None, rough=1.0,
         crack_w=0.011, face=CAM, extra=(), rubble=False):
    """A broken stone from its hull: the great planes, a second fracture laid across some of them, dished scars, arrises
    chipped away in scallops, bedding planes opened by frost, cracks; its whole skin dented and grained.
    R, t: how it lies (a 3x3 matrix, a place); strata: (axis, how many)."""
    s = max(hull.size)
    sc = min(s, 1.15 * sorted(hull.size)[1])
    R = Matrix(R) if R is not None else Matrix.Identity(3)
    look = R.inverted() @ Vector(face)
    sq = [(-s, -s), (s, -s), (s, s), (-s, s)]

    def plane(n, h, bl):
        return PD.cut(PD.slab(sq, 2 * s, on='xy', at=n * (h + s), turn=turn_to(n)), blend=bl)
    out = [PD.ball((0, 0, 0), hull.size)]
    amin = 0.008 * s * s
    for n, h, a, c in hull.faces:
        if a > amin or rubble:
            out.append(plane(n, h, edge * r.uniform(0.5, 1.5)))
    big = PD.ball((0, 0, 0), tuple(1.6 * q for q in hull.size))
    if rough:
        out.append(PD.raise_(big, by=0.013 * sc * rough, rough=0.3 * sc, blend=0.1 * sc))
    seen = [f for f in hull.faces if f[0].dot(look) > 0.1]

    def half(n, h):
        return PD.slab(sq, 2 * s, on='xy', at=n * (h + s), turn=turn_to(n))
    for i, (n, h, a, c) in enumerate(seen[:facets]):
        tn = n.cross(rnd_dir(r)).normalized()
        w = math.sqrt(a)
        k = r.uniform(0.06, 0.17)                       # another fracture across the face: a low arris down it
        n2 = (n + tn * k).normalized()
        out.append(plane(n2, n2.dot(c + tn * w * r.uniform(0.0, 0.3)), edge * 0.35))
        for j in range(2 if i < 3 else 1):              # and a sheet spalled off it, to a broken step
            tn = (tn * -0.8 + n.cross(rnd_dir(r)).normalized()).normalized()
            d = sc * r.uniform(0.012, 0.034) * (1 + 0.6 * j)
            n1 = (n + rnd_dir(r) * 0.07).normalized()
            n3 = (tn + n * r.uniform(-0.1, 0.5) + rnd_dir(r) * 0.12).normalized()
            q = c + tn * w * r.uniform(0.12, 0.42)
            out.append(PD.cut(PD.group([half(n1, n1.dot(c) - d), PD.keep(half(n3, n3.dot(q)), blend=0.003)], blend=0.003), blend=0.003))
    for n, h, a, c in r.sample(seen, min(dish, len(seen))):     # where a flake came away
        q = math.sqrt(a) * r.uniform(0.7, 1.3)
        tn = n.cross(rnd_dir(r)).normalized() * math.sqrt(a) * r.uniform(0.1, 0.4)
        out.append(PD.cut(PD.ball(c + tn + n * (q - 0.022 * sc * r.uniform(0.6, 1.4)), 2 * q), blend=edge * 0.35))
    if strata:
        ax, m = Vector(strata[0]).normalized(), strata[1]
        e1 = ax.cross(V(0, 1, 0.3)).normalized()
        e2 = ax.cross(e1)
        reach = max(abs(ax.dot(f[3])) for f in hull.faces) * 0.86
        for k in range(m):
            o = ax * reach * (-1 + 2 * (k + r.uniform(0.25, 0.75)) / m)
            a0, span = r.uniform(0, TAU), r.uniform(1.6, 4.5)
            pts = []
            for j in range(12):
                q = a0 + span * j / 11
                p, _ = hull.ray(o + ax * r.uniform(-0.006, 0.006) * s, e1 * math.cos(q) + e2 * math.sin(q))
                pts.append(p)
            w = r.uniform(0.012, 0.024) * sc
            out.append(PD.cut(PD.limb(pts, [w * (0.3 + 0.8 * math.sin(math.pi * (j + 0.5) / 12)) for j in range(12)]), blend=0.006))
    for p, q, a, b in hull.edges:                       # arrises knocked off, a splinter at a time
        L = (q - p).length
        m = (a + b).normalized()
        if m.dot(look) < -0.1 or a.dot(b) > 0.95:
            continue
        for _ in range(int(L / (0.2 * s) * chips + r.random())):
            out.append(chip(r, p.lerp(q, r.uniform(0.08, 0.92)), m, (q - p).normalized(), sc * r.uniform(0.012, 0.036), sc * r.uniform(0.03, 0.1)))
    out += list(extra)
    if rough:
        out.append(PD.raise_(big, by=0.0075 * s ** 0.5 * rough, rough=0.085 * s ** 0.5, blend=0.05))
        out.append(PD.raise_(big, by=0.0016 * rough, rough=0.03, blend=0.02))
    for _ in range(cracks):
        out += crack(hull, r, s * r.uniform(0.35, 0.7), crack_w * r.uniform(0.8, 1.2), look)
    if scale != 1.0:
        raise ValueError('scale the hull, not the rock')
    return PD.group(out, at=tuple(t), turn=degs(R), blend=edge)


def pebble(r, s, squash=0.62):
    """A small loose stone, standing on the origin."""
    out = [PD.ball((0, 0, 0), (s * 1.3, s * 1.15, s * squash * 1.3))]
    for k in range(9):
        z = 1 - 2 * (k + 0.5) / 9
        q = math.sqrt(1 - z * z)
        n = (V(math.cos(2.4 * k) * q, math.sin(2.4 * k) * q, z) + rnd_dir(r) * 0.4).normalized()
        h = math.sqrt((n.x * 0.55) ** 2 + (n.y * 0.46) ** 2 + (n.z * 0.5 * squash) ** 2) * s * r.uniform(0.62, 0.98)
        out.append(PD.cut(PD.slab([(-s, -s), (s, -s), (s, s), (-s, s)], s, on='xy', at=n * (h + s / 2), turn=turn_to(n)), blend=0.035 * s))
    out.append(PD.raise_(PD.ball((0, 0, 0), 2 * s), by=0.03 * s, rough=0.3 * s, blend=0.1 * s))
    return [PD.group(out, at=(0, 0, s * squash * 0.26), blend=0.03 * s)]


# ================================================================ masonry
def ashlar(r, pts, z0, z1, round_=0.016, chips=2, tilt=1.2, sink=0.004, split=0.0, broken=0.0, flush=None, rough=1.0):
    """A dressed stone of a wall: its outline from above (four corners, anticlockwise from the south-west), its bed and
    its top. Its edges are worn round, its corners knocked off, its face dished and pecked. split: the chance it has
    cracked across; broken: that a piece is gone; flush: a y its south face must not pass."""
    c = V(sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4, (z0 + z1) / 2)
    h = z1 - z0
    loc = [V(p[0], p[1], 0) - V(c.x, c.y, 0) for p in pts]
    out_ = []
    for k in range(4):                                  # each side a little out of true
        a, b = loc[k], loc[(k + 1) % 4]
        n = V((b - a).y, -(b - a).x, 0).normalized()
        out_.append(a)
        for u in (0.3, 0.68):
            j = r.uniform(-0.007, 0.003) if not (flush is not None and k == 0) else r.uniform(-0.003, 0.0)
            out_.append(a.lerp(b, u + r.uniform(-0.08, 0.08)) + n * j)
    out = [PD.slab([(p.x, p.y) for p in out_], h, on='xy', corner=0.016, round=round_)]
    w, d = (loc[1] - loc[0]).length, (loc[3] - loc[0]).length
    big = PD.ball((0, 0, 0), (2.5 * w, 2.5 * d, 4 * h))
    out.append(PD.raise_(PD.ball((r.uniform(-0.2, 0.2) * w, r.uniform(-0.2, 0.2) * d, h / 2), (w * 0.9, d * 0.9, h)), by=-0.006 * rough * r.uniform(0.3, 1.4), blend=0.05))
    up = V(0, 0, 1)
    for _ in range(chips):                              # arrises and corners, on the top and the south face
        k = r.choice((0, 0, 1, 2, 3, 0))
        a, b = loc[k], loc[(k + 1) % 4]
        t = (b - a).normalized()
        n = V(t.y, -t.x, 0)
        if r.random() < 0.55:
            u = r.uniform(0.05, 0.95)
            out.append(chip(r, a.lerp(b, u) + up * (h / 2 - 0.004), (n + up).normalized(), t, r.uniform(0.008, 0.024), r.uniform(0.018, 0.06)))
        else:
            m = (a.normalized() + up * r.uniform(0.2, 1.0)).normalized()
            out.append(chip(r, a * 0.97 + up * (h / 2 - 0.004), m, up.cross(m), r.uniform(0.012, 0.034), 0.09))
    if r.random() < broken:                             # half of it is gone, down to a ragged slope
        t = V(r.choice((-1, 1)) * r.uniform(0.5, 1), r.uniform(-1, 0.4), 0).normalized()
        n1 = (up + t * r.uniform(0.35, 1.0) + rnd_dir(r) * 0.15).normalized()
        q = 0.6
        out.append(PD.cut(PD.slab([(-q, -q), (q, -q), (q, q), (-q, q)], 2 * q, on='xy', at=up * h * 0.3 + t * w * r.uniform(-0.1, 0.15) + n1 * q, turn=turn_to(n1)), blend=0.004))
    if r.random() < split:
        x = r.uniform(-0.25, 0.25) * w
        pts_ = [V(x + r.uniform(-0.03, 0.03), y, z) for y, z in ((-0.62 * d, -h * 0.4), (-0.56 * d, h * 0.42), (-0.25 * d, h * 0.52), (0.05 * d, h * 0.52), (0.3 * d, h * 0.52), (0.6 * d, h * 0.5))]
        out.append(PD.cut(PD.limb(pts_, [0.016, 0.02, 0.013, 0.015, 0.011, 0.012]), blend=0.002))
    out.append(PD.raise_(big, by=0.0065 * rough, rough=0.075, blend=0.02))
    out.append(PD.raise_(big, by=0.0018 * rough, rough=0.034, blend=0.02))
    c.z -= abs(r.gauss(0, sink))
    return PD.group(out, at=c, turn=(r.gauss(0, tilt), r.gauss(0, tilt), 0), blend=0.003)


# ================================================================ columns
def disc(rad, z0, z1, round_, n=40, **kw):
    return PD.slab([(rad * math.cos(TAU * k / n), rad * math.sin(TAU * k / n)) for k in range(n)], z1 - z0, on='xy', at=(0, 0, (z0 + z1) / 2), round=round_, **kw)


def drum(r, r0, r1, z0, z1, flutes=18, deep=0.085, chips=7, scars=3, snapped=0.0, cracks=1, view=None):
    """A drum of a fluted shaft on the z axis: hollow flutes meeting in arrises, the arrises broken away in lengths, its
    rims spalled. snapped: how far down (m) its broken top falls away. view: the side to spend the damage on."""
    view = Vector(view or CAM)
    h = z1 - z0
    pts = []
    m = 7
    for f in range(flutes):
        for j in range(m):
            u = j / m
            a = TAU * (f + u) / flutes
            q = 1.0 - deep * math.sin(math.pi * u) ** 0.75
            pts.append((q * math.cos(a), q * math.sin(a)))
    rad = (r0 + r1) / 2
    out = [PD.slab([(rad * x, rad * y) for x, y in pts], h, on='xy', at=(0, 0, (z0 + z1) / 2), round=0.008)]
    side = V(view.x, view.y, 0)
    a0 = math.atan2(side.y, side.x) if side.length > 0.1 else 0.0
    for _ in range(chips):                              # an arris gone for a hand's length
        f = round((a0 + r.gauss(0, 0.8)) / TAU * flutes)
        a = TAU * f / flutes
        z = r.uniform(z0, z1)
        L = r.uniform(0.015, 0.07)
        q = rad + 0.012 - r.uniform(0.002, 0.01)
        out.append(PD.cut(PD.ball((q * math.cos(a), q * math.sin(a), z), (0.03, 0.03, 2 * L), turn=(0, 0, r.uniform(-20, 20))), blend=0.003))
    for _ in range(scars):                              # the rim spalled where the next drum bore on it
        a = a0 + r.gauss(0, 0.9)
        n = V(math.cos(a), math.sin(a), 0)
        top = r.random() < 0.6
        e = n * rad + V(0, 0, z1 if top else z0)
        out.append(chip(r, e, (n + V(0, 0, 0.8 if top else -0.8)).normalized(), n.cross(V(0, 0, 1)), r.uniform(0.012, 0.032), r.uniform(0.03, 0.085)))
    if snapped:
        q = 0.6
        sq = [(-q, -q), (q, -q), (q, q), (-q, q)]
        for k in range(5):                              # broken through: planes at odds, steps between them
            a = TAU * k / 5 + r.uniform(-0.5, 0.5)
            t = V(math.cos(a), math.sin(a), 0)
            n1 = (V(0, 0, 1) + t * r.uniform(-0.1, 0.55)).normalized()
            p = t * rad * r.uniform(0.1, 0.5) + V(0, 0, z1 - snapped * (0.05 + 0.85 * ((k * 2) % 5) / 4))
            n3 = (t + rnd_dir(r) * 0.3).normalized()
            out.append(PD.cut(PD.group([PD.slab(sq, 2 * q, on='xy', at=p + n1 * q, turn=turn_to(n1)), PD.keep(PD.slab(sq, 2 * q, on='xy', at=t * rad * r.uniform(-0.25, 0.3) + n3 * q, turn=turn_to(n3)), blend=0.003)], blend=0.003), blend=0.003))
        out.append(PD.raise_(PD.ball((0, 0, z1), (3 * rad, 3 * rad, 2.2 * snapped)), by=0.005, rough=0.06, blend=0.02))
    for _ in range(cracks):
        a = a0 + r.uniform(-0.9, 0.9)
        z = z1 if r.random() < 0.5 else z0
        sg = -1 if z == z1 else 1
        pts_ = []
        for k in range(8):
            q = rad * (1.0 - deep * 0.4)
            pts_.append((q * math.cos(a), q * math.sin(a), z + sg * h * 0.8 * k / 7))
            a += r.uniform(-0.13, 0.13)
        out.append(PD.cut(PD.limb(pts_, [0.02 - 0.0018 * k for k in range(8)]), blend=0.002))
    big = PD.ball((0, 0, (z0 + z1) / 2), (4 * rad, 4 * rad, 2.5 * h))
    out += [PD.raise_(big, by=0.0028, rough=0.09, blend=0.02), PD.raise_(big, by=0.0012, rough=0.032, blend=0.02)]
    return out


# ================================================================ wood
class Skeleton:
    """A tree's limbs as centre lines and radii, grown just as the first terrain kit grew them (the same draws from rnd,
    so a tree keeps the shape the board knows)."""

    def __init__(self, rnd, nz):
        self.rnd, self.nz = rnd, nz
        self.limbs, self.roots, self.tips = [], [], []

    def branch(self, p0, d0, L, r0, depth, gnarl, lift, shrink, kids, snap=0.0, order=0):
        rnd = self.rnd
        up = np.array((0.0, 0.0, 1.0))

        def unit(v):
            return v / max(np.linalg.norm(v), 1e-9)
        m = max(4, int(L / 0.035))
        P = [np.asarray(p0, np.float64)]
        d = unit(np.asarray(d0, np.float64))
        for i in range(m):
            d = unit(d + rnd.normal(0.0, gnarl, 3) * (0.5 + 0.5 * i / m) + up * lift)
            P.append(P[-1] + d * L / m)
        P = np.array(P)
        broken = depth > 0 and rnd.uniform() < snap
        r1 = r0 * shrink if depth > 0 else 0.0025
        Rr = np.linspace(r0, r1, m + 1)
        self.limbs.append(dict(P=P, R=Rr, depth=depth, broken=broken, order=order))
        if depth == 0 or broken:
            if not broken:
                self.tips.append((P[-1], d))
            return
        nk = int(rnd.integers(kids[0], kids[1] + 1))
        a0 = rnd.uniform(0.0, TAU)
        for j in range(nk):
            tpos = 1.0 if j == 0 else rnd.uniform(0.45, 0.95)
            f = tpos * m
            i = min(int(f), m - 1)
            p = P[i] + (P[i + 1] - P[i]) * (f - i)
            tang = unit(P[i + 1] - P[i])
            e1 = unit(np.cross(tang, up + 1e-3))
            e2 = np.cross(tang, e1)
            a = a0 + TAU * j / nk + rnd.uniform(-0.5, 0.5)
            spread = rnd.uniform(0.45, 0.85) if j else rnd.uniform(0.15, 0.4)
            dk = unit(tang + (e1 * math.cos(a) + e2 * math.sin(a)) * spread)
            rk = (Rr[i] if j else r1) * (shrink if j else 1.0)
            self.branch(p, dk, L * rnd.uniform(0.6, 0.82), rk, depth - 1, gnarl, lift, shrink, kids, snap, order + 1)

    def root(self, base, r, n=5, reach=0.16):
        rnd = self.rnd
        a0 = rnd.uniform(0.0, TAU)
        for j in range(n):
            a = a0 + TAU * j / n + rnd.uniform(-0.3, 0.3)
            L = reach * rnd.uniform(0.7, 1.2)
            s = np.linspace(0.0, 1.0, 6)
            P = np.column_stack((base[0] + np.cos(a) * L * s, base[1] + np.sin(a) * L * s, r * 1.6 * (1.0 - s) ** 2 - 0.012 * s))
            P[:, :2] += self.nz.vec(P, 9.0, 2)[:, :2] * 0.04 * s[:, None]
            self.roots.append(dict(P=P, R=np.linspace(r * 0.62, r * 0.12, 6), a=a))

    def fit(self, h_max, r_max, top=0.98, pad=0.0):
        """Scale it about its foot to stand under a height, inside a radius, and below `top` on the screen."""
        P = np.concatenate([e['P'] for e in self.limbs])
        k = min(1.0, h_max / (P[:, 2].max() + pad), r_max / (np.hypot(P[:, 0], P[:, 1]).max() + pad))
        k = min(k, top / ((P[:, 1] + P[:, 2]).max() + pad) / math.sqrt(0.5))
        for e in self.limbs + self.roots:
            e['P'], e['R'] = e['P'] * k, e['R'] * k
        self.tips = [(p * k, d) for p, d in self.tips]
        return k

    def shift(self, t):
        for e in self.limbs + self.roots:
            e['P'] = e['P'] + np.asarray(t)
        self.tips = [(p + np.asarray(t), d) for p, d in self.tips]


def frames(P):
    """Parallel-transport frames along a polyline: tangents, normals, binormals."""
    P = np.asarray(P, np.float64)
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]
    T[0], T[-1] = P[1] - P[0], P[-1] - P[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    N = np.zeros_like(P)
    ref = np.array((0.0, 1.0, 0.0)) if abs(T[0][1]) < 0.95 else np.array((1.0, 0.0, 0.0))
    N[0] = ref - T[0] * (ref @ T[0])
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        v = N[i - 1] - T[i] * (N[i - 1] @ T[i])
        N[i] = v / max(np.linalg.norm(v), 1e-9)
    return T, N, np.cross(T, N)


def ridges(r, P, R, w=0.02, piece=(0.05, 0.14), gap=0.3, twist=0.0, proud=0.3, wander=0.22, side=None, lo=0.0, hi=1.0, flare=None, thin=0.55):
    """Bark along a limb: ridges side by side round it, each broken into plates that swell, wander and pinch out, with the
    furrows between them left open. w: a ridge's width; twist: turns of the grain along it; side: a direction the
    camera is in, to leave the far side plain."""
    P, R = np.asarray(P, np.float64), np.asarray(R, np.float64)
    T, N, B = frames(P)
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    S = s[-1]

    def at(u, a, k):
        q = np.clip(u, 0, 1) * S
        p, n, b = (np.array([np.interp(q, s, X[:, j]) for j in range(3)]) for X in (P, N, B))
        rr = np.interp(q, s, R)
        d = n * math.cos(a) + b * math.sin(a)
        return p + d * rr * k, d, rr
    out = []
    n = max(5, int(round(TAU * float(R[: max(1, len(R) // 2)].mean()) / w)))
    for k in range(n):
        a0 = TAU * (k + r.uniform(-0.2, 0.2)) / n
        ph, fq = r.uniform(0, TAU), r.uniform(18, 34)
        u = lo + r.uniform(-0.04, 0.03) / S
        while u < hi:
            L = r.uniform(*piece) / S
            u1 = min(hi, u + L)
            m = max(3, int((u1 - u) * S / 0.022) + 2)
            pts, ds = [], []
            seen = side is None
            for j in range(m):
                t = u + (u1 - u) * j / (m - 1)
                a = a0 + twist * TAU * t + wander * math.sin(ph + t * S * fq) * min(1.0, 0.03 / max(np.interp(t * S, s, R), 1e-3) + 0.35)
                swell = math.sin(math.pi * (j + 0.35) / (m - 0.3)) ** 0.5
                p, d, rr = at(t, a, 1.0)
                ww = min(w, TAU * rr / n) * (thin + 0.5 * swell) * r.uniform(0.85, 1.12)
                p = p + d * (ww * (proud - 0.5) * 1.0 + ww * 0.18 * swell)
                if side is not None and d @ np.asarray(side) > -0.25:
                    seen = True
                pts.append(tuple(p))
                ds.append(ww)
            if seen and len(pts) > 1:
                out.append(PD.limb(pts, ds, blend=0.0025))
            u = u1 + r.uniform(0.1, 1.0) * gap * 0.03 / S
    return out


def limb_of(P, R, blend=None, least=0.0065, step=1, **kw):
    """A tree's limb as one shape."""
    P, R = P[::step] if (len(P) - 1) % step == 0 else P, R[::step] if (len(P) - 1) % step == 0 else R
    d = [max(2 * float(q), least) for q in R]
    return PD.limb([tuple(p) for p in P], d, blend=blend if blend is not None else max(0.003, 0.5 * float(R[0])), **kw)


def knot(r, p, d, q):
    """A healed scar where a bough came off: a swollen ring round a hollow. p on the bark, d outward, q its size."""
    d = Vector(d).normalized()
    p = Vector(p)
    ring = []
    for k in range(9):
        a = TAU * k / 8
        ring.append(((0.42 + 0.05 * math.sin(3 * a)) * q * math.cos(a), 0.55 * q * math.sin(a), 0.0))
    ring[-1] = ring[0]
    return [PD.group([PD.ball((0, 0, -0.1 * q), (1.3 * q, 1.6 * q, 0.7 * q)), PD.limb(ring, 0.3 * q, blend=0.1 * q),
                      PD.cut(PD.ball((0, 0, 0.14 * q), (0.56 * q, 0.8 * q, 0.9 * q)), blend=0.06 * q)], at=p, turn=turn_to(d, r.uniform(-0.3, 0.3)), blend=0.35 * q)]


def snapped(r, p, d, rad, L=None):
    """The splintered end of a broken limb: shards of every length standing round its rim."""
    d = Vector(d).normalized()
    p = Vector(p)
    e1 = d.cross(V(0.3, 1, 0.1)).normalized()
    e2 = d.cross(e1)
    out = []
    for k in range(7):
        a = TAU * k / 7 + r.uniform(-0.3, 0.3)
        o = (e1 * math.cos(a) + e2 * math.sin(a)) * rad * r.uniform(0.35, 0.75)
        out.append(PD.limb([p - d * rad * 0.8 + o, p + o, p + o * 0.9 + d * (L or rad * 2.2) * r.uniform(0.3, 1.0)], [rad * 0.75, rad * 0.6, max(0.004, rad * 0.14)], blend=0.002))
    return out


# ================================================================ leaves
def copies(points, d, **kw):
    """One ball at each point."""
    return f'ball([{", ".join(PD._pt(p) for p in points)}], d: {PD._size(d)}{PD._opts(kw)})'


def needles(points, dirs, L, w, bins=60, seed=0):
    """A crowd of needles: each a sliver at a point along a direction. Those that lie alike share one line of the part."""
    ga = math.pi * (3 - math.sqrt(5))
    D = []
    for k in range(bins):
        z = 1 - 2 * (k + 0.5) / bins
        q = math.sqrt(1 - z * z)
        D.append((math.cos(ga * k) * q, math.sin(ga * k) * q, z))
    D = np.array(D)
    dirs = np.asarray(dirs, np.float64)
    dirs = dirs / np.linalg.norm(dirs, axis=1, keepdims=True)
    k = (dirs @ D.T).argmax(1)
    out = []
    for b in range(bins):
        idx = np.nonzero(k == b)[0]
        if len(idx):
            d = D[b]
            pts = [tuple(np.asarray(points[i]) + d * L * 0.45) for i in idx]
            out.append(copies(pts, (w, w * 0.8, L), turn=turn_to(d), blend=0.0008))
    return out


def bough(r, L, droop=0.42, full=1.0, pairs=None, gap=0.08, width=0.44, fringe=True):
    """A spruce's bough, from the trunk out along +Y: a stem that sags and lifts at its tip, branchlets feathered down
    both sides, needles standing off every one. (wood, needles)."""
    def stem(u):
        return V(0.02 * math.sin(u * 5 + L * 9) * L, L * u, L * (0.06 * u - droop * u * u + 0.24 * droop * u ** 3))
    bare = full < 0.6
    wood = [PD.limb([stem(u) for u in np.linspace(0, 1, 8)], [0.02 * (1 - 0.72 * u) * (0.5 + L) for u in np.linspace(0, 1, 8)], blend=0.002)]
    pairs = pairs or max(4, int(L / 0.03))
    pts, dirs, body = [], [], []

    def feather(a, b, ln, dens=1.0):
        """needles round a branchlet from a to b"""
        d = (b - a).normalized()
        sd = d.cross(V(0, 0, 1)).normalized()
        n = max(2, int(ln / 0.0085 * dens))
        for j in range(n):
            t = (j + r.random()) / n
            p = a.lerp(b, t)
            for sg in (-1, 1):
                pts.append(p)
                dirs.append(d * r.uniform(0.7, 1.1) + sd * sg * r.uniform(0.45, 1.0) + V(0, 0, r.uniform(-0.75, 0.2)))
            if r.random() < 0.6:
                pts.append(p)
                dirs.append(d * 1.0 + sd * r.uniform(-0.4, 0.4) + V(0, 0, r.uniform(0.15, 0.6)))
    for k in range(pairs):
        u = 0.1 + 0.88 * (k + 0.5) / pairs
        p, q = stem(u), stem(min(1, u + 0.04))
        f = (q - p).normalized()
        sd = f.cross(V(0, 0, 1)).normalized()
        ln = L * width * (1.0 - 0.78 * u) * min(1.0, 0.5 + 3.2 * u) + 0.028
        for sg in (-1, 1):
            if r.random() < gap:
                continue
            thick = r.random() < full
            l_ = ln * r.uniform(0.72, 1.15)
            d = (f * r.uniform(0.65, 0.95) + sd * sg * r.uniform(0.7, 1.0) + V(0, 0, r.uniform(-0.42, -0.08))).normalized()
            mid = p + d * l_ * 0.55
            end = p + (d + V(0, 0, -0.22)).normalized() * l_
            if bare and not thick:
                if r.random() < 0.35:
                    continue
                l_ *= r.uniform(0.35, 0.9)
                mid = p + d * l_ * 0.5 + rnd_dir(r) * 0.012
                end = mid + (d + rnd_dir(r) * 0.5).normalized() * l_ * 0.5
            w_ = 0.68 if bare else 1.0
            body.append(PD.limb([p, mid, end], [0.0095 * w_, 0.008 * w_, 0.0048], blend=0.002))
            if thick:
                feather(p, mid, l_ * 0.55)
                feather(mid, end, l_ * 0.5)
            if l_ > 0.085:                              # and it forks again
                for g in (-1, 1):
                    d2 = (d + sd * g * 0.7 + f * (0.4 if g * sg < 0 else -0.1) + V(0, 0, -0.15)).normalized()
                    e2 = mid + d2 * l_ * 0.38
                    body.append(PD.limb([mid, e2], [0.007, 0.0045], blend=0.002))
                    if thick:
                        feather(mid, e2, l_ * 0.38, 0.9)
    feather(stem(0.86), stem(1.0), L * 0.14, 1.3)
    end = stem(1.0)
    f = (end - stem(0.95)).normalized()
    for _ in range(6):
        pts.append(end)
        dirs.append(f + rnd_dir(r) * 0.45)
    lo = 0.034 if L > 0.12 else 0.028
    half = len(pts) // 2
    order = list(range(len(pts)))
    r.shuffle(order)
    ln = []
    for part, l_ in ((order[:half], lo * 1.12), (order[half:], lo * 0.82)):
        ln += needles([pts[i] for i in part], [dirs[i] for i in part], l_, 0.0062)
    return (wood + body, ln) if bare else (wood, body + ln)


def leaf(r, at, d, L, w=0.55, up=(0, 0, 1), curl=0.25, lobes=0, t=0.0034, roll=0.0, stalk=0.2):
    """A leaf from its stalk at `at` along d: a thin blade of green, cupped, its tip curling under; lobes: an oak's."""
    pts, ds = [(0, 0, 0), (0, stalk * L * 0.6, 0.004)], [0.0036, 0.0036]
    n = 3 + 2 * lobes
    for k in range(n):
        u = (k + 0.5) / n
        q = math.sin(math.pi * (0.08 + 0.9 * u) ** 0.85) ** 0.8
        if lobes:
            q *= 1.0 if k % 2 == 0 else 0.62
        y = stalk * L + (1 - stalk) * L * u
        pts.append((0, y, 0.004 + curl * L * (0.35 * u - 0.9 * u * u)))
        ds.append((max(0.004, L * w * q), max(0.004, 0.8 * (1 - stalk) * L / n), t))
    pts.append((0, L, 0.004 - curl * L * 0.62))
    ds.append((0.004, 0.004, t))
    return PD.limb(pts, ds, at=tuple(at), turn=turn_y(d, up, roll), blend=0.0008)


def spray(r, n=11, L=0.13, size=(0.036, 0.058), lobes=0, w=0.6, droop=0.3):
    """A twig and its leaves, from the origin out along +Y: (wood, leaves)."""
    P = [V(0, 0, 0)]
    d = V(0, 1, 0.1)
    for k in range(4):
        d = (d + rnd_dir(r) * 0.25 + V(0, 0, -0.08)).normalized()
        P.append(P[-1] + d * L / 4)
    wood = [PD.limb(P, [0.008, 0.007, 0.006, 0.005, 0.004], blend=0.002)]
    out = []
    for k in range(n):
        u = 0.12 + 0.88 * (k + 0.5) / n
        i = min(3, int(u * 4))
        p = P[i].lerp(P[i + 1], u * 4 - i)
        t = (P[i + 1] - P[i]).normalized()
        a = 2.4 * k + r.uniform(-0.5, 0.5)
        e1 = t.cross(V(0, 0, 1)).normalized()
        e2 = t.cross(e1)
        o = e1 * math.cos(a) + e2 * math.sin(a) * 0.6
        dd = (t * r.uniform(0.2, 0.9) + o + V(0, 0, -droop * r.uniform(0.2, 1.4))).normalized()
        if k % 3 == 0:
            q = p + dd * L * 0.22
            wood.append(PD.limb([p, q], [0.0055, 0.0038], blend=0.002))
            p = q
        out.append(leaf(r, p, dd, r.uniform(*size), w=w * r.uniform(0.85, 1.15), curl=r.uniform(0.1, 0.5), lobes=lobes, roll=r.gauss(0, 0.5), up=V(0, 0, 1) + rnd_dir(r) * 0.45))
    return wood, out


def grass(r, n=16, h=(0.05, 0.13), w=0.0125, base=0.022, lean=(0.05, 0.75), curl=(0.2, 1.3), heads=0.0):
    """A tussock of grass bursting from one root: leaves of every length, the outer ones lying down, folded along their
    middle; heads: how many carry seed."""
    out = [PD.ball((0, 0, -0.004), (base * 2.0, base * 2.0, 0.018))]
    for k in range(n):
        az = TAU * k / n * 2.4 + r.uniform(-0.4, 0.4)
        u = (k + 0.5) / n
        q = base * math.sqrt(r.random())
        L = (h[1] + (h[0] - h[1]) * u) * r.uniform(0.7, 1.12)
        a, c = lean[0] + (lean[1] - lean[0]) * u, r.uniform(*curl)
        p = V(0, 0, 0)
        pts, ds = [V(0, 0, -0.01), p.copy()], [w * 0.55, w * 0.7]
        for j in range(4):
            a += c / 4 * (0.5 + j / 4)
            p = p + V(0, math.sin(a), math.cos(a)) * L / 4
            pts.append(p.copy())
            k_ = (1.0, 0.85, 0.55, 0.22)[j]
            ds.append((max(w * k_ * r.uniform(0.9, 1.1), 0.003), max(0.45 * w * k_, 0.0028), max(0.45 * w * k_, 0.0028)))
        shapes = [PD.limb(pts, ds, blend=0.001)]
        if r.random() < heads:
            t = (pts[-1] - pts[-2]).normalized()
            for j in range(7):
                shapes.append(PD.ball(pts[-1] - t * 0.004 * j * 1.6 + V(0.002 * (-1) ** j, 0, 0), (0.0062, 0.0062, 0.0085), blend=0.001))
        out.append(PD.group(shapes, at=(math.cos(az) * q, math.sin(az) * q, 0), turn=(0, 0, math.degrees(az) - 90), blend=0.001))
    return out


def frond(r, L=0.28, rise=0.2, pairs=11, wide=0.36, end=0.72, droop=0.35, bend=0.0, gone=0.06):
    """A bracken frond from the origin out along +Y: a stem that climbs, arches and falls, leaflets in pairs shortening to
    its tip, each cut into teeth and hanging: (stem, leaflets)."""
    def stem(u):
        return V(bend * u * u * L, L * u, rise * math.sin(max(u, 1e-4) * math.pi * end) ** 0.7)
    st = [PD.limb([stem(u) for u in np.linspace(0.0, 1.0, 11)], [0.0085 - 0.0052 * u for u in np.linspace(0, 1, 11)], blend=0.0015)]
    lf = []
    for k in range(pairs):
        u = 0.2 + 0.79 * (k + 0.4) / pairs
        p, q = stem(u), stem(min(1.0, u + 0.03))
        f = (q - p).normalized()
        side = f.cross(V(0, 0, 1)).normalized()
        nrm = side.cross(f)
        v0 = (u - 0.2) / 0.8
        ln = wide * L * (1.0 - v0) ** 0.75 * min(1.0, 0.62 + 2.2 * v0) + 0.012
        for sg in (-1, 1):
            if r.random() < gone:
                continue
            l_ = ln * r.uniform(0.82, 1.1)
            w = max(0.009, min(L * 0.8 / pairs * 1.12, 0.4 * l_ + 0.005))
            m = 7
            pts, ds = [], []
            sag = droop * r.uniform(0.5, 1.5)
            for j in range(m):
                v = j / (m - 1)
                pts.append(p + side * sg * l_ * v * 0.93 + f * l_ * (0.42 * v - 0.08 * v * v) + nrm * l_ * 0.05 * math.sin(v * 3) - V(0, 0, l_ * sag * v * v))
                kk = (1.0 - v) ** 0.6 * (1.0 if j % 2 == 0 else 0.72) + 0.12
                ds.append((max(w * kk * 0.9, 0.0035), max(w * kk, 0.0035), 0.0038))
            lf.append(PD.limb(pts, ds, blend=0.001))
    return st, lf


# ================================================================ materials
def _key(kind, name):
    k = ((kind, name), MODE['revenant'])
    return _CACHE.get(k), k


def _attr(g, name, out='Fac'):
    a = g.N.new('ShaderNodeAttribute')
    a.attribute_name = name
    return a.outputs[out]


def _up(g):
    sep = g.N.new('ShaderNodeSeparateXYZ')
    g.L.new(g.geo.outputs['Normal'], sep.inputs[0])
    return sep.outputs['Z']


def _own(g, amount, copies=True):
    """Each piece its own shade (and each copy, if there are copies): (a multiplier, a random number)."""
    nt = g.nt
    v = _math(nt, 'MULTIPLY', _attr(g, 'tone'), 7.31)
    if copies:
        oi = g.N.new('ShaderNodeObjectInfo')
        v = _math(nt, 'ADD', v, _math(nt, 'MULTIPLY', oi.outputs['Random'], 13.17))
    fr = g.N.new('ShaderNodeMath')
    fr.operation = 'FRACT'
    g.L.new(v, fr.inputs[0])
    return _maprange(nt, fr.outputs[0], 0.0, 1.0, 1.0 - amount, 1.0 + 0.6 * amount), fr.outputs[0]


def _moss_col(g, fine):
    return _mix(g.nt, 'MIX', g.col('#252c14', 'cloth'), g.col('#4b5427', 'cloth'), _maprange(g.nt, fine, 0.3, 0.7))


def stone(name, color='#6b6860', color2='#45433e', moss=0.0, lichen=0.5, mud=1.0, mud_h=0.12, seed=31, scale=1.0, island=0.0,
          per=False, copies=False, edge=0.5, warm=0.0, relief=1.0):
    """Weathered stone whose planes, chips and cracks are modelled: mottled and grained, its arrises worn pale, its
    hollows black, lichen in scabs, moss where it faces the sky. per: each separate stone cut from its own bed (a wall);
    island: how much their tones differ; warm: how much of them is a browner stone."""
    hit, key = _key('q_stone', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.05)
    nt = g.nt
    if per:
        g.obj = _attr(g, 'grain', 'Vector')
    big = g.noise(2.6 * scale, detail=5.0, rough=0.6, w=1.0)
    mid = g.noise(11.0 * scale, detail=6.0, rough=0.65, w=2.0)
    fine = g.noise(55.0 * scale, detail=5.0, rough=0.7, w=3.0)
    speck = g.noise(240.0 * scale, detail=2.0, w=4.0)
    c1, c2 = g.col(color, 'stone'), g.col(color2, 'stone')
    col = _mix(nt, 'MIX', c1, c2, _maprange(nt, big, 0.36, 0.74))
    if warm > 0:
        col = _mix(nt, 'MIX', col, g.col('#7a6a52', 'stone'), _maprange(nt, g.noise(1.9 * scale, detail=4.0, w=21.0), 0.42, 0.7, 0.0, warm))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, mid, 0.25, 0.75, 0.7, 1.22))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, speck, 0.3, 0.7, 0.84, 1.12))
    if island or copies:
        shade, rn = _own(g, island, copies)
        col = _mix(nt, 'MULTIPLY', col, shade)
        if warm > 0:
            col = _mix(nt, 'MULTIPLY', col, _mix(nt, 'MIX', (1.0, 1.0, 1.0), (1.03, 0.97, 0.88), _maprange(nt, rn, 0.62, 0.7, 0.0, min(1.0, 2.5 * warm))))
    streak = _maprange(nt, g.noise(7.0 * scale, detail=5.0, vec=g.stretched(1.0, 1.0, 0.14), w=25.0), 0.5, 0.72, 0.0, 0.4)  # where the rain runs
    col = _mix(nt, 'MIX', col, g.col('#2b2925', 'stone'), streak)
    pale = tuple(min(1.0, c * 2.2 + 0.015) for c in c1)
    col = _mix(nt, 'MIX', col, pale, _math(nt, 'MULTIPLY', g.edge, edge))
    lm = None
    if lichen > 0:
        blot = _maprange(nt, g.noise(7.0 * scale, detail=8.0, rough=0.75, w=11.0), 0.65 - 0.1 * lichen, 0.675 - 0.1 * lichen)
        lm = _math(nt, 'MULTIPLY', blot, _maprange(nt, fine, 0.3, 0.55))
        lc = _mix(nt, 'MIX', g.col('#96998a', 'stone'), g.col('#988a4e', 'stone'), _maprange(nt, g.noise(3.0 * scale, w=12.0), 0.44, 0.6))
        col = _mix(nt, 'MIX', col, lc, _math(nt, 'MULTIPLY', lm, 0.7))
    col = _mix(nt, 'MIX', col, g.col('#100e0b', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.85))
    rgh = 0.9
    mm = None
    if moss > 0:
        drive = _math(nt, 'ADD', _math(nt, 'ADD', _up(g), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(5.0 * scale, detail=6.0, w=14.0), 0.5), 1.5)),
                      _math(nt, 'MULTIPLY', g.cavity, 0.45))
        t = 1.3 - 0.85 * moss
        mm = _maprange(nt, drive, t, t + 0.16)
        col = _mix(nt, 'MIX', col, _moss_col(g, fine), _math(nt, 'MULTIPLY', mm, 0.92))
        rgh = _lerp(nt, rgh, 1.0, mm)
    if mud > 0:
        col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=mud_h, amount=mud))
    g.bump(mid, 3.0 * relief)
    g.bump(fine, 2.5 * relief)
    g.bump(speck, 0.6)
    if lm is not None:
        g.bump(lm, 1.4)
    if mm is not None:
        g.bump(_math(nt, 'MULTIPLY', mm, g.noise(90.0, detail=3.0, w=15.0)), 4.0)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.3
    m = g.finish(col, rgh, 0.0)
    _CACHE[key] = m
    return m


def soft(name, color='#262d15', pale='#525a2a', seed=6, speck=150.0, bump=4.0, edge=0.3, rough=0.95, cav='#10140a', mud=0.0):
    """A plain matt stuff with a nap: moss, buds, seed heads."""
    hit, key = _key('q_soft', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.02)
    nt = g.nt
    fine = g.noise(speck, detail=3.0, w=1.0)
    col = _mix(nt, 'MIX', g.col(color, 'cloth'), g.col(pale, 'cloth'),
               _maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', fine, 0.6), _math(nt, 'MULTIPLY', g.noise(9.0, w=2.0), 0.5)), 0.42, 0.72))
    col = _mix(nt, 'MIX', col, g.col(pale, 'cloth'), _math(nt, 'MULTIPLY', g.edge, edge))
    col = _mix(nt, 'MIX', col, g.col(cav, 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.8))
    if mud > 0:
        col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=0.1, amount=mud))
    g.bump(fine, bump)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.2
    m = g.finish(col, rough, 0.0)
    _CACHE[key] = m
    return m


def moss():
    return soft('moss_cushion', '#252c14', '#4d5628', seed=6)


def bark(name, color='#43382d', seed=33, moss=0.3, lichen=0.35, mud=1.0, pale=None, bare=(0.12, 0.4), dim=None, edge=0.5):
    """Bark whose ridges, plates and furrows are modelled: the furrows black, the ridges' backs worn grey, moss on what
    faces the sky, lichen in scabs. pale: a dead tree's own wood (hex) silvering through above the heights `bare`; dim: the
    heights over which it darkens again, up into the crown."""
    hit, key = _key('q_bark', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.03)
    nt = g.nt
    vec = g.stretched(1.0, 1.0, 0.18)
    grain = g.noise(34.0, detail=6.0, rough=0.62, distort=0.2, vec=vec, w=1.0)
    fine = g.noise(70.0, detail=4.0, w=3.0)
    c = g.col(color, 'wood')
    col = _mix(nt, 'MULTIPLY', c, _maprange(nt, grain, 0.28, 0.72, 0.6, 1.35))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.noise(6.0, detail=5.0, w=2.0), 0.3, 0.7, 0.75, 1.2))
    wash = '#8d8374'
    if pale:
        up = _maprange(nt, _math(nt, 'ADD', g.wz, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(5.0, detail=4.0, vec=vec, w=8.0), 0.5), 0.5)), bare[0], bare[1])
        pc = _mix(nt, 'MULTIPLY', g.col(pale, 'wood'), _maprange(nt, grain, 0.28, 0.72, 0.62, 1.22))
        pc = _mix(nt, 'MIX', pc, g.col('#6a5a45', 'wood'), _maprange(nt, g.noise(4.0, detail=5.0, vec=vec, w=9.0), 0.5, 0.72, 0.0, 0.6))
        col = _mix(nt, 'MIX', col, pc, up)
        wash = '#9c968a'
    col = _mix(nt, 'MIX', col, g.col(wash, 'wood'), _math(nt, 'MULTIPLY', g.edge, edge))
    if dim:
        col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.wz, dim[0], dim[1], 1.0, dim[2]))
    if lichen > 0:
        lm = _math(nt, 'MULTIPLY', _maprange(nt, g.noise(9.0, detail=8.0, rough=0.75, w=11.0), 0.66 - 0.1 * lichen, 0.69 - 0.1 * lichen), _maprange(nt, fine, 0.3, 0.55))
        col = _mix(nt, 'MIX', col, g.col('#8a8f7a', 'stone'), _math(nt, 'MULTIPLY', lm, 0.7))
    if moss > 0:
        drive = _math(nt, 'ADD', _up(g), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(7.0, detail=6.0, w=14.0), 0.5), 1.5))
        t = 1.25 - 0.85 * moss
        mm = _maprange(nt, drive, t, t + 0.2)
        col = _mix(nt, 'MIX', col, _moss_col(g, fine), mm)
        g.bump(_math(nt, 'MULTIPLY', mm, g.noise(110.0, detail=3.0, w=15.0)), 3.0)
    col = _mix(nt, 'MIX', col, g.col('#0b0906', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.9))
    if mud > 0:
        col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=0.07, amount=mud * 0.8))
    g.bump(grain, 2.2)
    g.bump(fine, 1.2)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.25
    m = g.finish(col, 0.9, 0.0)
    _CACHE[key] = m
    return m


def green(name, root='#1b2413', color='#2f3f22', tip='#5b6a3a', dead='#5a4326', dead_share=0.2, h=None, axis='Z', seed=35, vary=0.3, edge=0.45,
          rough=0.62, thin=0.15, dark=0.75, sky=0.0):
    """Leaves modelled one by one: dark within the crowd, their edges catching the light; each piece and each copy its own
    shade, some of it dead. h: run from `root` to `tip` over this distance along an axis (a tuft from its roots up).
    sky: how much paler the side that faces up."""
    hit, key = _key('q_green', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.05)
    nt = g.nt
    shade, rn = _own(g, vary)
    pat = g.noise(9.0, detail=3.0, w=1.0)
    if h:
        sep = g.N.new('ShaderNodeSeparateXYZ')
        g.L.new(g.obj, sep.inputs[0])
        t = _math(nt, 'ADD', _maprange(nt, sep.outputs[axis], 0.0, h), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', pat, 0.5), 0.6))
    else:
        t = _math(nt, 'ADD', _math(nt, 'MULTIPLY', rn, 0.7), _math(nt, 'MULTIPLY', pat, 0.6))
    col = _mix(nt, 'MIX', g.col(root, 'cloth'), g.col(color, 'cloth'), _maprange(nt, t, 0.0, 0.4))
    col = _mix(nt, 'MIX', col, g.col(tip, 'cloth'), _maprange(nt, t, 0.45, 1.1))
    if dead_share > 0:
        q = g.N.new('ShaderNodeMath')
        q.operation = 'FRACT'
        g.L.new(_math(nt, 'MULTIPLY', rn, 37.0), q.inputs[0])
        dm = _maprange(nt, _math(nt, 'ADD', q.outputs[0], _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(6.0, w=3.0), 0.5), 0.8)), 1.0 - dead_share - 0.05, 1.0 - dead_share + 0.05)
        col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', g.col(dead, 'cloth'), _maprange(nt, pat, 0.3, 0.7, 0.7, 1.3)), dm)
    col = _mix(nt, 'MULTIPLY', col, shade)
    if sky:
        col = _mix(nt, 'MULTIPLY', col, _maprange(nt, _up(g), -0.3, 0.9, 1.0 - 0.4 * sky, 1.0 + sky))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.edge, 0.0, 1.0, 1.0, 1.0 + edge))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, g.cavity, 0.0, 1.0, 1.0, 1.0 - dark))
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.35
    if thin:
        try:
            g.bsdf.inputs['Subsurface Weight'].default_value = thin
            g.bsdf.inputs['Subsurface Radius'].default_value = (0.5, 0.8, 0.3)
            g.bsdf.inputs['Subsurface Scale'].default_value = 0.01
        except KeyError:
            pass
    m = g.finish(col, rough, 0.0)
    _CACHE[key] = m
    return m


def earth(name='mortar', color='#4a443a', seed=43, moss=0.0):
    """Old lime mortar and packed rubble (a wall's heart): crumbling, gritty, damp and dark in its hollows."""
    hit, key = _key('q_earth', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.05)
    nt = g.nt
    a = g.noise(9.0, detail=7.0, rough=0.7, w=1.0)
    fine = g.noise(70.0, detail=4.0, w=2.0)
    col = _mix(nt, 'MULTIPLY', g.col(color, 'earth'), _maprange(nt, a, 0.25, 0.75, 0.6, 1.3))
    col = _mix(nt, 'MIX', col, g.col('#6d675a', 'stone'), _maprange(nt, fine, 0.62, 0.72, 0.0, 0.5))
    col = _mix(nt, 'MIX', col, g.col('#6d675a', 'stone'), _math(nt, 'MULTIPLY', g.edge, 0.35))
    col = _mix(nt, 'MIX', col, g.col('#0f0d0a', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.85))
    if moss > 0:
        drive = _math(nt, 'ADD', _up(g), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(5.0, detail=6.0, w=14.0), 0.5), 1.4))
        t = 1.3 - 0.9 * moss
        col = _mix(nt, 'MIX', col, _moss_col(g, fine), _maprange(nt, drive, t, t + 0.2))
    g.bump(a, 4.0)
    g.bump(fine, 3.0)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.2
    m = g.finish(col, 0.97, 0.0)
    _CACHE[key] = m
    return m
