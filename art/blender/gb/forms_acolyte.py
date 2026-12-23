"""The Ash Acolyte's own forms as 3D Builds shapes (gb/pd.py): hardened leather strips, ragged cloth, a worn hood, a
bare arm and an open palm, bandage, buckles, a broken manacle and its chain, tall boots, the ashfire's flame.

Hang takes a drape measured over the body (garb.Drape: how far out cloth hanging there must stand) and gives it folds and
a torn hem; whatever lies on that cloth is laid on the same surface, so nothing floats. Metres, figure space, unless a
function says otherwise. None of it is anything a soldier strikes with: those are pictures (art/weapons).
"""
import math
import random

import numpy as np
from mathutils import Vector

from . import face as F
from . import forms as FM
from . import pd as PD
from .garb import Dressed

TAU = 2.0 * math.pi


class Body(Dressed):
    """Where a posed body's surface is, for draping cloth over it: garb's measuring, without sampling a grid or making a
    mesh (garb.Drape asks for no more)."""

    def __init__(self, fr):
        self.fr = fr


# ------------------------------------------------------------------------------------------------ flat things on surfaces
def flat(points, w, t, yaw, tall=None, **kw):
    """A limb with a flat section, its width along the direction `yaw` degrees round from X: cloth, a strip, a strap.
    w, t: one size or one for each point."""
    q = math.radians(yaw)
    c, s = math.cos(q), math.sin(q)
    n = len(points)
    W = w if hasattr(w, '__len__') else [w] * n
    T = t if hasattr(t, '__len__') else [t] * n
    pts = [(p[0] * c + p[1] * s, -p[0] * s + p[1] * c, p[2]) for p in points]
    return PD.limb(pts, [(a, b, tall or b) for a, b in zip(W, T)], turn=(0.0, 0.0, yaw), **kw)


def band(points, normals, w=0.036, t=0.011, edge=1.0, **kw):
    """A strap through points on a surface of any slope, given the way out at each: strands side by side, flat on it, the
    outer two a little fuller (a stitched edge)."""
    P, N = [Vector(p) for p in points], [Vector(n) for n in normals]
    n = max(3, round(w / (t * 0.62)))
    B = []
    for i in range(len(P)):
        T = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        B.append(T.cross(N[i]).normalized())
    out = []
    for k in range(n):
        u = (k / (n - 1) - 0.5) * (w - t)
        out.append(PD.limb([p + b * u for p, b in zip(P, B)], t * (1.0 + 0.16 * edge if k in (0, n - 1) else 0.94), blend=t * 0.35))
    return PD.group(out, **kw)


def buckle(w=0.034, h=0.04, d=0.0085, **kw):
    """A plain iron buckle and its tongue, lying on -Y with the strap running along X."""
    a, b = w / 2, h / 2
    c = [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b), (-a, 0, -b)]
    return PD.group([PD.limb([p, q], d) for p, q in zip(c, c[1:])] + [PD.limb([(-a, -0.001, 0), (0, -0.006, 0), (a * 1.05, -0.003, 0)], d * 0.8)],
                    blend=0.001, **kw)


class Hang:
    """Cloth on a drape's surface, folded. n: about how many folds there would be round a full circle; depth: how far a
    fold stands out at the hem (m); start: how much of that it already has at the top; ragged: how much of its length the
    hem's tears take."""

    def __init__(self, drape, n=11, depth=0.02, start=0.15, power=0.8, seed=0, drift=5.0, ragged=0.03):
        self.d, self.depth, self.start, self.power, self.drift, self.ragged = drape, depth, start, power, drift, ragged
        rnd = random.Random(seed)
        A_ = drape.A
        self.closed = drape.closed
        self.a0, self.a1 = (0.0, 360.0) if self.closed else (float(A_[0]), float(A_[-1]))
        m = max(2, round(n * (self.a1 - self.a0) / 360.0))
        w = [rnd.uniform(0.62, 1.4) for _ in range(m)]
        self.valleys = [self.a0]
        for x in w:
            self.valleys.append(self.valleys[-1] + x / sum(w) * (self.a1 - self.a0))
        self.amp = [rnd.uniform(0.62, 1.0) for _ in range(m)]
        self.ph = [rnd.uniform(0.0, TAU) for _ in range(5)]
        if self.closed:
            self._A = np.append(A_, A_[0] + 360.0)
            self._R = np.concatenate((drape.R, drape.R[:, :1]), 1)
            self._Z = np.concatenate((drape.Zg, drape.Zg[:, :1]), 1)
        else:
            self._A, self._R, self._Z = A_, drape.R, drape.Zg

    def _grid(self, G, a, t):
        a = (a - self._A[0]) % 360.0 + self._A[0] if self.closed else min(max(a, float(self._A[0])), float(self._A[-1]))
        n = G.shape[0] - 1
        u = min(max(t, 0.0), 1.0) * n
        k = min(int(u), n - 1)
        r0, r1 = np.interp(a, self._A, G[k]), np.interp(a, self._A, G[k + 1])
        return float(r0 + (r1 - r0) * (u - k))

    def fold(self, a, t):
        """-1 in a valley's floor to +1 on a ridge."""
        b = a + self.drift * math.sin(1.9 * t + self.ph[0] + math.radians(a) * 2.0) * t
        b = (b - self.a0) % 360.0 + self.a0 if self.closed else min(max(b, self.a0), self.a1 - 1e-6)
        for i in range(len(self.amp)):
            if b < self.valleys[i + 1] or i == len(self.amp) - 1:
                u = (b - self.valleys[i]) / (self.valleys[i + 1] - self.valleys[i])
                return self.amp[i] * (1.0 - 2.0 * abs(2.0 * u - 1.0) ** 1.7)

    def at(self, a, t, lift=0.0, env=False):
        """A place on the cloth, t of the way down it. env: over the tops of the folds (what lies across them)."""
        r, z = self._grid(self._R, a, t), self._grid(self._Z, a, t)
        g = self.depth * (self.start + (1.0 - self.start) * t ** self.power)
        r += g * (0.55 if env else self.fold(a, t)) + lift
        q = math.radians(a)
        return Vector((r * math.cos(q), self.d.oy + r * math.sin(q), z))

    def tear(self, a):
        """How far down the hem still hangs at angle a (1: all of it)."""
        q = math.radians(a)
        s = 0.5 + 0.3 * math.sin(q * 5.0 + self.ph[1]) + 0.2 * math.sin(q * 11.0 + self.ph[2]) + 0.12 * math.sin(q * 23.0 + self.ph[3])
        return 1.0 - self.ragged * min(max(s, 0.0), 1.0)

    def cloth(self, n, thick=0.012, lift=0.0, rows=8, over=1.7, jag=0.0, seed=0, blend=0.007, gone=0.0, **kw):
        """Columns of cloth melted side by side, each torn to its own length (jag, on top of the hem's tears), a few of
        them ripped away much higher (gone: how many of them)."""
        rnd = random.Random(seed)
        out = []
        da = (self.a1 - self.a0) / (n if self.closed else n - 1)
        for k in range(n):
            a = self.a0 + da * k
            tb = self.tear(a) - jag * rnd.random() ** 2 - (rnd.uniform(0.12, 0.3) if rnd.random() < gone else 0.0)
            u, w = self.at(a - da / 2, 0.8 * tb), self.at(a + da / 2, 0.8 * tb)
            yaw = math.degrees(math.atan2(w.y - u.y, w.x - u.x))
            pts, ws, ts = [], [], []
            for j in range(rows):
                t = tb * j / (rows - 1)
                pts.append(self.at(a, t, lift))
                ws.append(max((self.at(a + da / 2, t) - self.at(a - da / 2, t)).length, thick) * over * (1.0 if j < rows - 1 else 0.7))
                ts.append(thick)
            out.append(flat(pts, ws, ts, yaw, blend=blend))
        return PD.group(out, **kw)


def strip(drape, a, z0, z1, w, t=0.0115, lift=0.0, lean=0.0, curl=0.0, seed=0, rows=7, crack=False, tooled=True, **kw):
    """One strip of hardened leather hanging on a drape at angle a: a flat bar with rolled edges and a raised rib down
    it, its foot cut round, worn and dented. lean: how far its foot swings round (degrees); curl: how far it stands out
    at the foot (m). Returns (shape, [rivet places])."""
    rnd = random.Random(seed)
    yaw = a + lean * 0.5 + 90.0
    q = math.radians(yaw)
    c, s = math.cos(q), math.sin(q)

    def at(f, x=0.0, y=0.0):
        """In the strip's own frame: f of the way down, x across it, y off its face."""
        p, _ = drape.point(a + lean * f * f, z0 + (z1 - z0) * f, lift * (0.05 + 0.95 * min(1.0, f * 4.0)) + curl * f ** 3)
        return Vector((p.x * c + p.y * s + x, -p.x * s + p.y * c - y, p.z))
    F_ = [k / (rows - 1) for k in range(rows)]
    foot = 0.028 / abs(z1 - z0)
    out = [PD.limb([at(f) for f in F_[:-1]] + [at(1.0 - foot), at(1.0)], [(w * (0.94 + 0.06 * f), t, t) for f in F_[:-1]] + [(w, t, t), (w * 0.62, t * 0.9, t)])]
    e = w / 2 - 0.0055
    for sx in (-1.0, 1.0):
        out.append(PD.limb([at(f, sx * e * (0.94 + 0.06 * f), 0.0025) for f in F_[:-1]] + [at(1.0 - foot * 0.9, sx * e * 0.96, 0.0025), at(0.997, sx * e * 0.42, 0.002)], 0.0098, blend=0.0025))
    if tooled:
        out.append(PD.limb([at(f, 0.0, 0.0035) for f in (0.12, 0.35, 0.6, 0.86)], [0.007, 0.0095, 0.0095, 0.007], blend=0.005))
    f0 = rnd.uniform(0.3, 0.75)              # a knock in it, and a score across
    out.append(PD.raise_(PD.ball(at(f0, rnd.uniform(-0.3, 0.3) * w, 0.004), 0.05), by=-0.003, rough=0.02, blend=0.02))
    f1 = rnd.uniform(0.35, 0.85)
    out.append(PD.raise_(PD.limb([at(f1, -w * 0.3, 0.006), at(f1 + rnd.uniform(-0.12, 0.12), w * 0.34, 0.006)], (0.005, 0.02, 0.005)), by=-0.0035, blend=0.003))
    if crack:                                # split up from the foot
        x = rnd.uniform(-0.2, 0.2) * w
        out.append(PD.cut(PD.limb([at(1.05, x), at(0.8, x * 0.4), at(0.62, x * 0.2 + 0.004)], [(0.014, 0.06, 0.014), (0.006, 0.06, 0.006), (0.002, 0.06, 0.002)]), blend=0.0015))
    back = lambda p: Vector((p.x * c - p.y * s, p.x * s + p.y * c, p.z))          # noqa: E731
    riv = [back(at(1.0 - foot * 1.25, sx * w * 0.24, 0.0055)) for sx in (-1.0, 1.0)]
    return PD.group(out, turn=(0.0, 0.0, yaw), **kw), riv


# ------------------------------------------------------------------------------------------------ the hood (head space)
def _march(P0, d, g):
    """From inside the hood out along d to where its surface, `g` metres outside face.hood_inner, is crossed."""
    P0, d = np.array(P0, np.float64), np.array(d, np.float64)
    d = d / np.linalg.norm(d)
    r = np.linspace(0.02, 0.24, 441)
    D = F.hood_inner((P0 + r[:, None] * d).astype(np.float32)) - g
    k = np.nonzero(D < 0)[0]
    return Vector(P0 + d * float(r[k[-1]] if len(k) else r[0]))


def hood_at(th, z, g):
    """A point on the hood at height z, `th` degrees round from straight ahead (+: the figure's left)."""
    q = math.radians(th)
    return _march((0.0, F.HOOD_AXIS, z), (math.sin(q), -math.cos(q), 0.0), g)


def hood_dir(d, g):
    return _march((0.0, 0.02, 0.0), d, g)


def hood(thick=0.011, seed=0):
    """A penitent's hood in head space, over exactly the room face.hood_inner leaves the hair: heavy scorched wool fallen in
    slack folds from the crown, more of it on one side; a doubled, frayed edge round the face; a patch on the crown."""
    rnd = random.Random(seed)

    def shell(g):
        a, b, r = F.HOOD_BEAK
        c, e, ra, rb = F.HOOD_PEAK
        n0, n1, rn = F.HOOD_NECK
        return [PD.ball(F.HOOD_C, tuple(2.0 * (x + g) for x in F.HOOD_R), turn=(F.HOOD_TILT, 0.0, 0.0)),
                PD.limb([a, b], 2.0 * (r + g), blend=0.018), PD.limb([c, e], [2.0 * (ra + g), 2.0 * (rb + g)], blend=0.035),
                PD.limb([n0, n1], 2.0 * (rn + g), blend=0.045)]
    out = shell(thick)
    seam = [hood_dir((0.05 * math.sin(q * 2.2), -math.cos(q), math.sin(q)), thick - 0.0005) for q in (0.36, 0.7, 1.05, 1.4, 1.8, 2.3)]
    out.append(PD.limb(seam, [0.006, 0.0095, 0.0105, 0.0105, 0.0095, 0.006], blend=0.006))

    def fall(p0, p1, d, sag, n=6, blend=0.009):
        """A fold from one (degrees round, height) to another, slackest in the middle."""
        pts, ds = [], []
        for k in range(n):
            u = k / (n - 1)
            pts.append(hood_at(p0[0] + (p1[0] - p0[0]) * u + sag * math.sin(u * math.pi), p0[1] + (p1[1] - p0[1]) * u, thick - 0.002))
            ds.append(d * (0.28 + 0.72 * math.sin(min(1.0, u * 1.35 + 0.08) * math.pi * 0.62)))
        return PD.limb(pts, ds, blend=blend)
    for s, k_ in ((-1.0, 0.85), (1.0, 1.15)):
        for th0, z0, th1, z1, d, sag in ((30.0, 0.088, 62.0, -0.03, 0.017, 9.0), (50.0, 0.096, 74.0, -0.16, 0.023, 6.0), (78.0, 0.1, 94.0, -0.17, 0.028, -5.0),
                                         (112.0, 0.092, 118.0, -0.18, 0.03, 7.0), (146.0, 0.07, 148.0, -0.18, 0.03, -6.0)):
            out.append(fall((s * (th0 + rnd.uniform(-5, 5)), z0), (s * (th1 + rnd.uniform(-4, 4)), z1), d * k_, s * sag * rnd.uniform(0.7, 1.3)))
        for z0, dz, w in ((-0.035, 0.022, 0.014), (-0.075, 0.03, 0.018), (-0.118, 0.028, 0.02)):       # slung round behind the jaw
            pts = [hood_at(s * th, z0 - dz * math.sin(math.radians((th - 58.0) * 1.7)) + rnd.uniform(-0.005, 0.005), thick - 0.002) for th in (58.0, 76.0, 96.0, 122.0, 150.0)]
            out.append(PD.limb(pts, [w * 0.5, w * k_, w * k_, w * 0.8, w * 0.35], blend=0.009))
    for x0, q0, x1, q1, w in ((-0.62, 1.2, -0.42, 0.42, 0.012), (0.55, 1.35, 0.52, 0.55, 0.014), (0.2, 1.0, 0.34, 0.42, 0.009), (-0.25, 0.9, -0.14, 0.4, 0.009)):
        pts = [hood_dir((x0 + (x1 - x0) * u, -math.cos(q0 + (q1 - q0) * u), math.sin(q0 + (q1 - q0) * u)), thick - 0.0015) for u in (0.0, 0.33, 0.66, 1.0)]
        out.append(PD.limb(pts, [w * 0.5, w * 1.15, w * 1.15, w * 0.5], blend=0.008))        # drawn from the crown to the brow
    for s, x0, q0, x1, q1, z1, w in ((-1.0, 0.1, 1.5, 0.95, 1.1, 0.12, 0.017), (1.0, 0.12, 1.65, 0.98, 1.25, 0.02, 0.02), (-1.0, 0.1, 2.0, 0.96, 1.8, 0.05, 0.02), (1.0, 0.1, 2.15, 0.96, 1.9, 0.1, 0.018), (1.0, 0.1, 1.15, 0.9, 0.75, 0.2, 0.013), (-1.0, 0.1, 1.0, 0.88, 0.6, 0.25, 0.013)):
        pts = []                                # slack folds slid off the crown to either side
        for u in (0.0, 0.25, 0.5, 0.75, 1.0):
            q, x = q0 + (q1 - q0) * u, x0 + (x1 - x0) * u ** 0.8
            r = math.sqrt(max(0.0, 1.0 - x * x))
            pts.append(hood_dir((s * x, -math.cos(q) * r, math.sin(q) * r * (1 - u) + z1 * u), thick - 0.002))
        out.append(PD.limb(pts, [w * 0.4, w * 1.0, w * 1.25, w * 1.25, w * 0.6], blend=0.009))
    # a square of the same wool sewn over a burn, left of the seam
    c = hood_dir((0.5, -0.62, 0.72), thick)
    out.append(PD.raise_(PD.group([PD.slab([(-0.024, -0.022), (0.022, -0.026), (0.026, 0.02), (-0.02, 0.026)], 0.07, on='xy', corner=0.004)], at=c, turn=(38.0, 26.0, 18.0)),
                         by=0.0042, blend=0.0012))
    out.append(PD.cut(PD.group(shell(0.001) + [PD.limb([(0.0, 0.02, -0.2), (0.0, 0.02, -0.5)], 0.17)]), blend=0.002))
    out.append(PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.3, on='xy', at=(0.0, 0.0, -0.36))))
    # the opening, framed by the hood's own edge
    zs = (-0.42, -0.165, -0.13, -0.08, -0.025, 0.0, 0.008, 0.013)
    ang = np.interp(zs, *F.HOOD_OPEN)
    right = [hood_at(-t, z, thick * 0.5) for t, z in zip(ang, zs)]
    left = [Vector((-p.x, p.y, p.z)) for p in reversed(right)]
    out.append(PD.cut(PD.slab([(p.x, p.z) for p in right] + [(p.x, p.z) for p in left], 0.4, on='xz', corner=0.006, at=(0.0, -0.21, 0.0)), blend=0.003))
    edge = [Vector((right[1].x, right[1].y, -0.2))] + right[1:] + [hood_at(0.0, 0.0165, thick * 0.5)] + left[:-1] + [Vector((left[-2].x, left[-2].y, -0.2))]
    fray = [p + Vector((0.0, rnd.uniform(-0.002, 0.002), rnd.uniform(-0.0025, 0.0025))) for p in edge]
    out.append(PD.limb(fray, [0.0165 + rnd.uniform(-0.002, 0.003) for _ in fray], blend=0.003))
    line = [hood_at(-(t + 10.0), z + 0.004, thick) for t, z in zip(ang[1:5], zs[1:5])]      # the stitched turn behind it
    line += [hood_at(-34.0, 0.031, thick), hood_at(-17.0, 0.043, thick), hood_at(0.0, 0.048, thick)]
    line += [Vector((-p.x, p.y, p.z)) for p in reversed(line[:-1])]
    out.append(PD.limb(line, 0.008, blend=0.0035))
    for th, z in ((-46.0, -0.055), (51.0, -0.095)):                         # nicks in the edge
        p = hood_at(th, z, thick * 0.5)
        out.append(PD.cut(PD.ball(p + Vector((0.0, -0.006, 0.0)), (0.012, 0.02, 0.009)), blend=0.004))
    return out


def hood_stitches(thick=0.011, seed=0):
    """Coarse stitches over the hood's seam and round its patch, in head space."""
    rnd = random.Random(seed + 2)
    out = []
    q = 0.5
    while q < 1.85:
        x = 0.05 * math.sin(q * 2.2)
        dx = 0.055 + rnd.uniform(-0.01, 0.015)
        a, b = hood_dir((x - dx, -math.cos(q), math.sin(q)), thick + 0.0015), hood_dir((x + dx, -math.cos(q + 0.05), math.sin(q + 0.05)), thick + 0.0015)
        m = hood_dir((x, -math.cos(q + 0.025), math.sin(q + 0.025)), thick + 0.0062)
        out.append(PD.limb([a, m, b], 0.0042))
        q += rnd.uniform(0.11, 0.17)
    return out


# ------------------------------------------------------------------------------------------------ cloth on an arm
def wrinkle(z, r, mid, span, d, tilt=0.0, n=8, **kw):
    """A fold part of the way round a limb (its own frame, along Z): fullest at `mid` degrees, gone at both ends."""
    pts, ds = [], []
    for k in range(n):
        u = -1.0 + 2.0 * k / (n - 1)
        q = math.radians(mid + span / 2 * u)
        pts.append((r * math.cos(q), r * math.sin(q), z + tilt * u))
        ds.append(d * (0.35 + 0.65 * math.cos(u * math.pi / 2)))
    return PD.limb(pts, ds, **kw)


def sleeve(a, b, r0, r1, seed=0, back=(0.0, 1.0, 0.0), t0=0.0, t1=1.0, folds=9, **kw):
    """A wool sleeve from a to b, dragged into slanting wrinkles."""
    rnd = random.Random(seed)
    v = Vector(b) - Vector(a)
    L = v.length
    out = [PD.limb([(0, 0, L * (t0 + (t1 - t0) * u)) for u in (0.0, 0.5, 1.0)], [2 * (r0 + (r1 - r0) * u) for u in (0.0, 0.5, 1.0)])]
    for k in range(folds):
        t = t0 + (t1 - t0) * (k + 0.5) / folds
        r = r0 + (r1 - r0) * t
        out.append(wrinkle(L * t, r - 0.002, rnd.uniform(0, 360) if k % 2 else -90.0 + rnd.uniform(-50, 50), rnd.uniform(150, 250), rnd.uniform(0.014, 0.02), rnd.uniform(-0.022, 0.022), blend=0.009))
    return PD.group(out, **FM.seat(a, v, back), **kw)


def torn_sleeve(a, b, r0, r1, cut=0.34, seed=0, n=24, thick=0.011, **kw):
    """What is left of a sleeve torn off t=cut of the way down the arm: columns of wool, each to its own length."""
    rnd = random.Random(seed)
    v = Vector(b) - Vector(a)
    L = v.length
    ph = [rnd.uniform(0, TAU) for _ in range(3)]
    out = []
    for k in range(n):
        q = TAU * k / n
        fold = 0.0055 * math.sin(q * 5.0 + ph[0]) + 0.002 * math.sin(q * 11.0 + ph[1])
        end = L * (cut + 0.07 * math.sin(q * 3.0 + ph[2]) + 0.05 * math.sin(q * 7.0 + ph[1]) + rnd.uniform(-0.03, 0.05) + (0.12 if rnd.random() < 0.16 else 0.0))
        pts, w = [], []
        for u in (0.0, 0.35, 0.7, 1.0):
            z = -0.012 + (end + 0.012) * u
            r = r0 + (r1 - r0) * z / L + fold * (0.2 + 0.8 * u) + 0.007 * u * u
            pts.append((r * math.cos(q), r * math.sin(q), z))
            w.append(TAU * r / n * 1.8 * (1.0 if u < 1 else 0.7))
        out.append(flat(pts, w, thick, math.degrees(q) + 90.0, blend=0.005))
    return PD.group(out, **FM.seat(a, v), **kw)


def tatter(p, length, w, yaw, sway=(0.0, 0.0), t=0.0085, seed=0, split=True, **kw):
    """A rag hanging from p: it narrows, turns a little in the air and ends split."""
    rnd = random.Random(seed)
    p = Vector(p)
    pts = [p + Vector((sway[0] * u * u + 0.005 * math.sin(u * 5.0 + seed), sway[1] * u * u, -length * u)) for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
    out = [flat(pts, [w, w * 1.05, w * 0.95, w * 0.8, w * 0.36], t, yaw), PD.raise_(PD.limb([q + Vector((0.0, -0.004, 0.0)) for q in pts[:4]], (0.006, 0.02, 0.006)), by=-0.003, blend=0.004)]
    if split:
        x = rnd.uniform(-0.2, 0.2) * w
        out.append(PD.cut(PD.limb([pts[4] + Vector((x, 0, -0.01)), pts[3] + Vector((x * 0.6, 0, 0.0)), pts[2] + Vector((x * 0.3, 0, 0))], [(0.013, 0.08, 0.013), (0.005, 0.08, 0.005), (0.0015, 0.08, 0.0015)]), blend=0.001))
    return PD.group(out, **kw)


def wound(a, b, r, w=0.036, t=0.0125, pitch=0.026, side=1.0, seed=0, per=12, back=(0.0, 1.0, 0.0), slack=0.0025, **kw):
    """Bandage wound round a limb from a to b, lapping over itself unevenly: r(t) is its radius t of the way along."""
    rnd = random.Random(seed)
    v = Vector(b) - Vector(a)
    L = v.length
    turns = L / pitch
    n = int(turns * per)
    pts = []
    for k in range(n + 1):
        t_ = k / n
        q = side * TAU * turns * t_
        rr = r(t_) + slack * math.sin(q * 0.37 + seed) + rnd.uniform(-0.0008, 0.0008)
        pts.append((rr * math.cos(q), rr * math.sin(q), L * t_ + 0.006 * math.sin(q * 0.41 + seed * 2.0) + 0.003 * math.sin(q * 1.0 + seed)))
    core = [2 * r(u) - 0.003 for u in (0.0, 0.5, 1.0)]
    return PD.group([PD.limb([(0, 0, 0.0), (0, 0, L * 0.5), (0, 0, L)], core), PD.limb(pts, (t, t, w), blend=0.0012)], **FM.seat(a, v, back), **kw)


# ------------------------------------------------------------------------------------------------ the graft: arm, hand, irons
def cradle(size=1.0, thumb=1.0, gnarl=1.0):
    """An open hand in hand_frame's axes, the palm toward -Y, cupped as if round a warm thing: long fingers with their
    joints swollen, curling up at the tips; the thumb standing off. The graft has drawn it out and knotted it."""
    s, T = size, thumb

    def sc(d):
        return tuple(x * s for x in d) if hasattr(d, '__len__') else d * s

    def ball(at, d, blend=None):
        return PD.ball(Vector(at) * s, sc(d), blend=blend and blend * s)

    def limb(pts, d, blend=None):
        return PD.limb([Vector(p) * s for p in pts], [sc(x) for x in d] if hasattr(d, '__len__') else d * s, blend=blend and blend * s)
    out = [limb([(0, 0.002, -0.012), (0, 0.002, 0.02), (0, 0.004, 0.05), (-0.001 * T, 0.004, 0.083)],
                [(0.05, 0.04, 0.03), (0.062, 0.036, 0.03), (0.08, 0.031, 0.03), (0.086, 0.027, 0.026)]),
           ball((0.027 * T, -0.01, 0.033), (0.036, 0.032, 0.062), 0.01),            # the heel of the thumb
           ball((-0.03 * T, -0.008, 0.038), (0.026, 0.027, 0.066), 0.01),
           limb([(-0.034 * T, -0.007, 0.084), (0.0, -0.005, 0.09), (0.034 * T, -0.007, 0.086)], 0.02, 0.008),
           PD.raise_(ball((-0.001 * T, -0.014, 0.056), (0.044, 0.03, 0.048)), by=-0.006 * s, blend=0.016 * s)]
    for x, L, sp, c in ((-0.034, 0.078, -0.3, 1.25), (-0.0115, 0.094, -0.1, 1.0), (0.0115, 0.1, 0.07, 0.95), (0.0335, 0.088, 0.24, 1.05)):
        x, sp = x * T, sp * T
        P = [Vector((x, 0.0, 0.086)), Vector((x + sp * L * 0.45, -0.007 * c, 0.086 + L * 0.44)), Vector((x + sp * L * 0.78, -0.026 * c, 0.086 + L * 0.77)), Vector((x + sp * L * 0.92, -0.052 * c, 0.086 + L * 0.94))]
        out += [limb([P[0], P[1]], [0.0225, 0.0185], 0.004), limb([P[1], P[2]], [0.0185, 0.0165], 0.002), limb([P[2], P[3]], [0.0165, 0.0115], 0.002)]
        for p, d in ((P[0], 0.0245), (P[1], 0.0215 + 0.001 * gnarl), (P[2], 0.0185 + 0.001 * gnarl)):
            out.append(ball(p + Vector((0, 0.0015, 0)), d, 0.004))
        for i, d in ((1, 0.006), (2, 0.005)):                                        # the creases inside its joints
            out.append(PD.raise_(limb([P[i] + Vector((-0.012, -0.011, 0)), P[i] + Vector((0.012, -0.011, 0))], d), by=-0.0022 * s, blend=0.003 * s))
    t = [Vector((0.03 * T, -0.004, 0.022)), Vector((0.057 * T, -0.017, 0.052)), Vector((0.073 * T, -0.036, 0.078)), Vector((0.074 * T, -0.056, 0.097))]
    out += [limb([t[0], t[1]], [0.032, 0.0225], 0.008), limb([t[1], t[2]], [0.0215, 0.0185], 0.003), limb([t[2], t[3]], [0.0185, 0.0125], 0.002),
            ball(t[1], 0.025, 0.004), ball(t[2], 0.021, 0.004)]
    return out


def link(c, yaw, h=0.017, w=0.0105, d=0.0066, burst=False, turn=0.0):
    """One link of a chain hanging at c, standing in the plane `yaw` degrees round; burst: twisted open."""
    n = 10
    pts = []
    for k in range(n + 1):
        if burst and k > n - 3:
            break
        q = TAU * k / n + 0.9
        pts.append((w * math.cos(q) * (1.0 + (0.5 * k / n if burst else 0.0)), 0.004 * k / n if burst else 0.0, h * math.sin(q)))
    if not burst:
        pts[-1] = pts[0]
    return PD.group([PD.limb(pts, d)], at=tuple(c), turn=(0.0, turn, yaw))


def manacle(wr, axis, r, back=(0.0, 0.0, -1.0), links=9, sway=(-0.018, 0.0), h=0.036, side=(-0.85, 0.0, -0.5)):
    """A broken shackle locked on a wrist: a heavy band with rolled edges, its hinge, its lock with the keyhole hammered
    shut, and the chain it was torn from, hanging, its last link burst. Returns (band shapes, chain shapes)."""
    ax = Vector(axis).normalized()
    seat = FM.seat(wr, ax, back)
    iron = [PD.group([FM.ring(0.0, r + 0.004, r + 0.004, h, 0.0095), FM.ring(h * 0.42, r + 0.0058, r + 0.0058, 0.0085, 0.0105, blend=0.002), FM.ring(-h * 0.42, r + 0.0058, r + 0.0058, 0.0085, 0.0105, blend=0.002),
                      PD.raise_(PD.ball((r * 0.6, -r * 0.8, 0.0), 0.03), by=-0.0025, rough=0.012, blend=0.01),
                      PD.group([PD.slab([(-0.012, -0.019), (0.012, -0.019), (0.012, 0.019), (-0.012, 0.019)], 0.017, on='xz', corner=0.003, round=0.004),
                                PD.ball((0, -0.0085, 0.004), (0.0085, 0.006, 0.0085)), PD.cut(PD.ball((0, -0.012, 0.004), (0.0045, 0.012, 0.0045)))],
                               at=(-(r + 0.011) * math.sin(math.radians(38)), -(r + 0.011) * math.cos(math.radians(38)), 0.0), turn=(0, 0, -38.0), blend=0.001),
                      PD.limb([(r + 0.0125, 0, -h * 0.46), (r + 0.0125, 0, h * 0.46)], 0.0125, blend=0.001)], blend=0.0015, **seat)]
    down = Vector(side)
    down = (down - ax * down.dot(ax)).normalized()
    top = Vector(wr) + down * (r + 0.012)
    chain = [PD.limb([top + ax * 0.009, top + down * 0.012 + ax * 0.007, top + down * 0.016, top + down * 0.012 - ax * 0.007, top - ax * 0.009], 0.0072)]       # the staple
    for k in range(links):
        u = (k + 1) / links
        c = top + Vector((sway[0] * u * u, sway[1] * u * u, -0.024 - 0.0245 * k))
        chain.append(link(c, 8.0 if k % 2 else 82.0, burst=k == links - 1, turn=(12.0 if k == links - 1 else 3.0 * math.sin(k * 2.0))))
    return iron, chain


def fist(size=1.0, thumb=1.0, d=0.0245):
    """A gloved hand shut on nothing, in hand_frame's axes (the palm toward -Y): fingers rolled in, the thumb laid across
    them, a seam down the back of each finger, a buttoned cuff."""
    s, T = size, thumb
    out = [PD.ball((0.0, 0.008 * s, 0.046 * s), (0.094 * s, 0.05 * s, 0.1 * s)), PD.ball((0.0, -0.012 * s, 0.05 * s), (0.078 * s, 0.03 * s, 0.07 * s), blend=0.01),
           PD.limb([(0, 0, -0.045 * s), (0, 0.001 * s, -0.005 * s), (0, 0.003 * s, 0.03 * s)], [(0.074 * s, 0.064 * s, 0.02 * s), (0.064 * s, 0.052 * s, 0.03 * s), (0.076 * s, 0.052 * s, 0.03 * s)]),
           FM.ring(-0.046 * s, 0.0385 * s, 0.0335 * s, 0.011, 0.0125, blend=0.002), FM.ring(-0.012 * s, 0.034 * s, 0.028 * s, 0.016 * s, 0.009, blend=0.0015)]
    for k in range(4):
        x = (-0.033 + 0.022 * k) * s * T
        L = (0.98, 1.05, 1.02, 0.9)[3 - k]
        P = [Vector((x, 0.013 * s, 0.08 * s)), Vector((x, -0.01 * s, 0.107 * s * L)), Vector((x * 0.97, -0.039 * s, 0.093 * s * L)), Vector((x * 0.94, -0.043 * s, 0.063 * s)), Vector((x * 0.92, -0.026 * s, 0.05 * s))]
        out += [PD.limb([P[0], P[1]], [d * 1.06 * s, d * s], blend=0.003), PD.limb([P[1], P[2]], [d * s, d * 0.95 * s], blend=0.002), PD.limb([P[2], P[3], P[4]], [d * 0.95 * s, d * 0.86 * s, d * 0.78 * s], blend=0.0015),
                PD.ball((x, 0.018 * s, 0.084 * s), 0.0265 * s, blend=0.004), PD.limb([(x * 0.8, 0.0325 * s, 0.03 * s), (x, 0.0305 * s, 0.07 * s)], 0.0085, blend=0.005)]
    t = [Vector((0.036 * T, 0.0, 0.02)) * s, Vector((0.05 * T, -0.026, 0.045)) * s, Vector((0.036 * T, -0.05, 0.066)) * s, Vector((0.012 * T, -0.057, 0.074)) * s]
    out += [PD.limb([t[0], t[1]], [0.036 * s, 0.028 * s], blend=0.006), PD.limb([t[1], t[2]], [0.027 * s, 0.024 * s], blend=0.003), PD.limb([t[2], t[3]], [0.024 * s, 0.019 * s], blend=0.002)]
    return out


def rag_end(p, w, length, yaw, tip=0.0, roll=0.0, seed=0, notch=0.35, **kw):
    """The hanging end of a sash: thin cloth gathered at the top, spreading, two or three soft folds, its hem notched."""
    rnd = random.Random(seed)
    n = 13
    ph = rnd.uniform(0, TAU)
    out = []
    for k in range(n):
        u = -1.0 + 2.0 * k / (n - 1)
        L = length * (1.0 - 0.07 * rnd.random() - 0.06 * math.sin(u * 2.0 + ph))
        pts, ws = [], []
        for j in range(6):
            v = j / 5.0
            sp = 0.42 + 0.58 * min(1.0, v * 1.5) ** 0.8
            y = 0.0095 * math.sin(u * 5.2 + ph + 0.7 * v) * (0.5 + 0.5 * v) + 0.006 * math.sin(v * 4.0 + ph)
            pts.append((u * w / 2 * sp + 0.008 * math.sin(v * 3.0 + ph) * v, y, -L * v))
            ws.append(w / (n - 1) * sp * 2.0)
        out.append(PD.limb(pts, [(a, 0.0078, 0.0078) for a in ws], blend=0.0035))
    x = rnd.uniform(-0.15, 0.15) * w
    out.append(PD.cut(PD.limb([(x, 0, -length * 1.06), (x * 0.5, 0, -length * (1.0 - notch * 0.5)), (x * 0.4, 0, -length * (1.0 - notch))], [(w * 0.42, 0.1, 0.02), (w * 0.14, 0.1, 0.01), (0.002, 0.1, 0.002)]), blend=0.0015))
    return PD.group(out, at=tuple(p), turn=(tip, roll, yaw), **kw)


# ------------------------------------------------------------------------------------------------ tall boots
def tall_boot(ankle, knee, s, fl, fb, hf, r_calf, r_ank, z_top, seed=0):
    """A tall strapped boot (s: +1 the left foot): the shaft slouched into the ankle, its cuff turned, a stitched toe cap,
    a welted sole. Returns (upper, sole, straps, [(buckle place, yaw)])."""
    an, kn = Vector(ankle), Vector(knee)
    rnd = random.Random(seed + int(s) + 5)
    yaw = math.radians(8.0 * s)
    cy, sy = math.cos(yaw), math.sin(yaw)
    k, w = fl / 0.27, fb / 0.10

    def P(x, y, z):
        return Vector((an.x + x * cy - y * sy, an.y + x * sy + y * cy, z))
    top = z_top * hf

    def mid(z):
        u = (z - an.z) / (kn.z - an.z)
        return Vector((an.x + (kn.x - an.x) * u, an.y + (kn.y - an.y) * u, z))

    def rad(z):
        u = (z - an.z) / (top - an.z)
        return float(np.interp(u, (0.0, 0.2, 0.62, 1.0), (r_ank + 0.008, r_ank + 0.012, r_calf + 0.011, r_calf + 0.009)))
    zs = [top, top * 0.72, top * 0.48, 0.13, 0.092]
    upper = [PD.limb([mid(z) for z in zs] + [P(0, 0.012, 0.055)], [2 * rad(z) for z in zs] + [(0.09 * w, 0.1 * k, 0.09)]),
             PD.limb([P(0, 0.03 * k, 0.046), P(0.0, -0.05 * k, 0.05), P(s * 0.004, -0.13 * k, 0.036), P(s * -0.006, -0.196 * k, 0.031)],
                     [(0.076 * w, 0.075 * k, 0.074), (0.08 * w, 0.09, 0.084), (0.093 * w, 0.09, 0.056), (0.066 * w, 0.056, 0.043)], blend=0.018),
             PD.limb([P(0, -0.03 * k, 0.108), P(0, -0.08 * k, 0.078), P(s * 0.002, -0.13 * k, 0.06)], [0.05, 0.046, 0.034], blend=0.025)]
    for z, d in ((0.092, 0.016), (0.116, 0.02), (0.143, 0.018), (0.172, 0.014)):                # slouched at the ankle
        ph = rnd.uniform(0, TAU)
        r = rad(z) - 0.002
        m = mid(z)
        upper.append(FM.ring(z, r, r * 1.04, d, d, n=12, wave=lambda q, ph=ph: 0.008 * math.sin(math.radians(q) * 2 + ph), at=(m.x, m.y + 0.002, 0.0), blend=0.007))
    for j in range(5):                                                                             # and dragged down the shaft
        z = top * rnd.uniform(0.52, 0.86)
        m = mid(z)
        upper.append(PD.group([wrinkle(0.0, rad(z) - 0.002, -90 + rnd.uniform(-70, 70), rnd.uniform(110, 190), rnd.uniform(0.009, 0.013), rnd.uniform(-0.03, 0.03))], at=m, blend=0.008))
    cap = [(-0.041, -0.112, 0.05), (-0.03, -0.122, 0.064), (0.0, -0.126, 0.068), (0.03, -0.122, 0.064), (0.041, -0.112, 0.05)]
    upper.append(PD.limb([P((x + s * 0.002) * w, y * k, z + 0.002) for x, y, z in cap], 0.0105, blend=0.0025))
    upper.append(PD.raise_(PD.ball(P(s * 0.01, -0.16 * k, 0.05), 0.07), by=-0.004, rough=0.022, blend=0.02))
    for y, z in ((-0.066, 0.094), (-0.086, 0.081), (-0.106, 0.071)):                              # creased where the toes bend
        j = rnd.uniform(-0.006, 0.006)
        upper.append(PD.raise_(PD.limb([P(-0.034 * w, (y + j) * k, z - 0.012), P(0, (y - 0.005) * k, z), P(0.034 * w, (y - j) * k, z - 0.012)], 0.007), by=-0.0045, blend=0.007))
    m = mid(top)
    r = rad(top)
    wav = lambda q: 0.006 * math.sin(math.radians(q) * 3 + s) + 0.012 * math.sin(math.radians(q))    # noqa: E731  (cut higher in front)
    upper.append(PD.group([FM.ring(-0.016, r + 0.003, r + 0.003, 0.046, 0.013, n=18, wave=lambda q: -wav(q)), FM.ring(-0.037, r + 0.0065, r + 0.0065, 0.011, 0.013, n=18, wave=lambda q: -wav(q), blend=0.002)],
                          at=m, blend=0.002))
    sole = [PD.limb([P(0, 0.034 * k, 0.012), P(0, -0.05 * k, 0.012), P(s * 0.004, -0.13 * k, 0.012), P(s * 0.002, -0.2 * k, 0.014)],
                    [(0.09 * w, 0.087 * k, 0.022), (0.084 * w, 0.09, 0.022), (0.104 * w, 0.09, 0.022), (0.074 * w, 0.064, 0.022)]),
            PD.limb([P(0, 0.032 * k, 0.026), P(0, -0.05 * k, 0.025), P(s * 0.004, -0.13 * k, 0.024), P(s * 0.002, -0.199 * k, 0.024)],
                    [(0.096 * w, 0.093 * k, 0.008), (0.091 * w, 0.09, 0.008), (0.11 * w, 0.09, 0.008), (0.08 * w, 0.07, 0.008)], blend=0.0015)]
    straps, bk = [], []
    for z_, tl in ((0.2, 0.012), (0.315, -0.014)):
        z = z_ * hf + 0.01
        m = mid(z)
        r = rad(z) + 0.004
        straps.append(PD.group([FM.ring(0.0, r, r, 0.024, 0.0105, n=16, wave=lambda q, tl=tl: tl * math.cos(math.radians(q))),
                                PD.limb([(r * math.cos(q) * 1.03, r * math.sin(q) * 1.03, tl * math.cos(q) - 0.012 * j) for j, q in enumerate([math.radians(-90 + s * a) for a in (30, 50, 68)])], (0.01, 0.01, 0.02), blend=0.001)],
                               at=m, blend=0.001))
        q = math.radians(-90 + s * 22)
        bk.append((m + Vector(((r + 0.008) * math.cos(q), (r + 0.008) * math.sin(q), tl * math.cos(q))), s * 22.0))
    straps.append(PD.limb([P(-0.044 * w, -0.045 * k, 0.055), P(-0.03 * w, -0.058 * k, 0.098), P(0.0, -0.062 * k, 0.108), P(0.03 * w, -0.058 * k, 0.098), P(0.044 * w, -0.045 * k, 0.055)], (0.013, 0.022, 0.013)))
    return upper, sole, straps, bk


# ------------------------------------------------------------------------------------------------ the ashfire
def flame(seed=0):
    """The ashfire's flame about its own heart: a knot of tongues, narrow and close within, broader and curling without,
    all licking up; embers rising off it; flakes of ash turning round it. Returns lists for (heart, inner, outer, embers,
    flakes)."""
    rnd = random.Random(seed)

    def tongue(a, r0, h, d, twist, reach):
        ph = rnd.uniform(0, TAU)
        pts, ds = [], []
        for k in range(9):
            u = k / 8.0
            q = a + twist * u * u
            r = r0 * (1.0 + 0.8 * math.sin(u * 2.4)) * (1.0 - 0.75 * u) + reach * u ** 3
            wv = 0.007 * u * math.sin(u * 7.0 + ph)
            pts.append((r * math.cos(q) - wv * math.sin(q), r * math.sin(q) + wv * math.cos(q), -0.024 + h * u))
            ds.append(max(0.0026, d * (0.55 + 0.8 * math.sin(min(1.0, u * 2.1 + 0.1) * math.pi * 0.52)) * (1.0 - u ** 1.25) + 0.0026))
        return PD.limb(pts, ds)
    heart = [PD.ball((0, 0, 0.0), 0.026), PD.limb([(0, 0, 0.004), (0.002, 0, 0.022), (-0.001, 0, 0.046)], [0.021, 0.012, 0.003], blend=0.006)]
    inner = [tongue(TAU * k / 5 + rnd.uniform(-0.3, 0.3), 0.011, rnd.uniform(0.085, 0.12), 0.015, rnd.uniform(0.6, 1.4), 0.004) for k in range(5)]
    outer = [tongue(TAU * k / 8 + 0.4 + rnd.uniform(-0.3, 0.3), 0.023, rnd.uniform(0.07, 0.16), 0.0165, rnd.uniform(0.7, 1.8), rnd.uniform(0.004, 0.024)) for k in range(8)]
    embers = []
    for k in range(22):
        a, r, d = rnd.uniform(0, TAU), rnd.uniform(0.02, 0.075), rnd.uniform(0.0028, 0.0048)
        z = rnd.uniform(-0.01, 0.19)
        embers.append(PD.ball((r * math.cos(a) * (1 - z * 2), r * math.sin(a) * (1 - z * 2), z), (d, d, d * rnd.uniform(1.0, 2.2))))
    flakes = []
    for k in range(16):
        a, r = rnd.uniform(0, TAU), rnd.uniform(0.045, 0.1)
        flakes.append(PD.slab([(-0.007, -0.004), (0.003, -0.006), (0.008, 0.001), (0.001, 0.006), (-0.006, 0.004)], 0.0026, on='xy',
                              at=(r * math.cos(a), r * math.sin(a), rnd.uniform(-0.03, 0.12)), turn=(rnd.uniform(-70, 70), rnd.uniform(-70, 70), rnd.uniform(0, 180))))
    return heart, inner, outer, embers, flakes
