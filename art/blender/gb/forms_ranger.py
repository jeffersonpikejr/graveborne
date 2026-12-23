"""The Ranger's own forms as 3D Builds shapes (gb/pd.py): cloth that hangs from the shoulders in deep folds, a hood,
quilting, wound shins, soft boots, hands in half-gloves.

Hang takes a drape measured over the body (garb.Drape: how far out cloth hanging there must stand) and gives it folds;
everything lying on that cloth (a patch, a strap, a roll of the cowl) is laid on the same surface, so nothing floats.
Metres, figure space, unless a function says otherwise.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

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


def band(points, normals, w=0.036, t=0.011, edge=1.0, **kw):
    """A strap through points on a surface of any slope, given the way out at each: strands laid side by side, flat on it,
    the outer two a little fuller (a stitched edge)."""
    P, N = [Vector(p) for p in points], [Vector(n) for n in normals]
    n = max(3, round(w / (t * 0.62)))
    B = []
    for i, p in enumerate(P):
        T = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        B.append(T.cross(N[i]).normalized())
    out = []
    for k in range(n):
        u = (k / (n - 1) - 0.5) * (w - t)
        out.append(PD.limb([p + b * u for p, b in zip(P, B)], t * (1.0 + 0.16 * edge if k in (0, n - 1) else 0.94), blend=t * 0.35))
    return PD.group(out, **kw)


class Hang:
    """Cloth on a drape's surface, folded. n: about how many folds there would be round a full circle; depth: how far a
    fold stands out at the hem (m); start: how much of that it already has at the top; press: lines of points (figure
    space) that hold the folds down, `reach` metres to each side (a strap across the cloth); calm: (from, to), angles
    between which the cloth lies in close and nearly flat (behind a shoulder, where a fold's end would stand up alone
    over the outline)."""

    def __init__(self, drape, n=11, depth=0.02, start=0.15, power=0.8, seed=0, drift=5.0, ragged=0.03, press=(), reach=0.045, calm=None):
        self.calm = calm
        self.d, self.depth, self.start, self.power, self.drift, self.reach = drape, depth, start, power, drift, reach
        rnd = random.Random(seed)
        self.rnd = rnd
        A_ = drape.A
        self.closed = drape.closed
        a0, a1 = (0.0, 360.0) if self.closed else (float(A_[0]), float(A_[-1]))
        self.a0, self.a1 = a0, a1
        m = max(2, round(n * (a1 - a0) / 360.0))
        w = [rnd.uniform(0.62, 1.4) for _ in range(m)]
        s = sum(w)
        self.valleys = [a0]
        for x in w:
            self.valleys.append(self.valleys[-1] + x / s * (a1 - a0))
        self.amp = [rnd.uniform(0.62, 1.0) for _ in range(m)]
        self.ph = [rnd.uniform(0.0, TAU) for _ in range(5)]
        self.ragged = ragged
        self.press = [np.array([tuple(p) for p in line], np.float64) for line in press]
        if self.closed:
            self._A = np.append(A_, A_[0] + 360.0)
            self._R = np.concatenate((drape.R, drape.R[:, :1]), 1)
            self._Z = np.concatenate((drape.Zg, drape.Zg[:, :1]), 1)
        else:
            self._A, self._R, self._Z = A_, drape.R, drape.Zg

    # ---- the surface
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

    def rz(self, a, t, lift=0.0, env=False):
        """The cloth's radius about the drape's axis and its height, at angle a and t of the way down. env: over the tops of
        the folds instead (what lies across them)."""
        r, z = self._grid(self._R, a, t), self._grid(self._Z, a, t)
        g = self.depth * (self.start + (1.0 - self.start) * t ** self.power)
        off = g * (0.55 if env else self.fold(a, t))
        if self.calm:
            b, (c0, c1) = (a + 180.0) % 360.0 - 180.0, self.calm
            k = min(max(min(b - c0, c1 - b) / 8.0, 0.0), 1.0)
            off = off * (1.0 - 0.8 * k) - g * 0.55 * k
        if self.press and not env:
            q = math.radians(a)
            p = np.array((r * math.cos(q), self.d.oy + r * math.sin(q), z))
            k = 1.0
            for L in self.press:
                k = min(k, float(np.sqrt(((L - p) ** 2).sum(1)).min()) / self.reach)
            k = k * k * (3.0 - 2.0 * k) if k < 1.0 else 1.0
            off = off * k + g * 0.42 * (1.0 - k)
        return r + off + lift, z

    def t_of(self, a, z):
        """How far down the cloth height z is, at angle a."""
        lo, hi = 0.0, 1.0
        for _ in range(24):
            m = (lo + hi) / 2.0
            if self._grid(self._Z, a, m) > z:
                lo = m
            else:
                hi = m
        return (lo + hi) / 2.0

    def at(self, a, t, lift=0.0, env=False):
        r, z = self.rz(a, t, lift, env)
        q = math.radians(a)
        return Vector((r * math.cos(q), self.d.oy + r * math.sin(q), z))

    def point(self, a, z, lift=0.0):
        """garb.Drape.point's own call, over the folds' tops: a point at angle a and height z, and the way out."""
        q = math.radians(a)
        return self.at(a, self.t_of(a, z), lift, env=True), Vector((math.cos(q), math.sin(q), 0.0))

    def tear(self, a):
        """How far down the hem still hangs at angle a (1: all of it)."""
        q = math.radians(a)
        s = 0.5 + 0.28 * math.sin(q * 5.0 + self.ph[1]) + 0.14 * math.sin(q * 11.0 + self.ph[2]) + 0.08 * math.sin(q * 23.0 + self.ph[3])
        return 1.0 - self.ragged * min(max(s, 0.0), 1.0)

    # ---- the cloth
    def cloth(self, n, thick=0.012, a0=None, a1=None, t0=0.0, t1=1.0, lift=0.0, rows=9, over=1.7, torn=True, jag=0.0, seed=0,
              blend=0.007, **kw):
        """Columns of cloth melted side by side between two angles (all the way round if none are given) and two places
        down it. jag: each column's own raggedness on top of the hem's."""
        rnd = random.Random(seed)
        full = a0 is None
        a0, a1 = (self.a0, self.a1) if full else (a0, a1)
        ring = full and self.closed
        out = []
        for k in range(n):
            a = a0 + (a1 - a0) * (k / n if ring else k / (n - 1))
            da = math.radians((a1 - a0) / (n if ring else n - 1))
            tb = t1 * (self.tear(a) - jag * rnd.random() ** 2 if torn else 1.0)
            u, w = self.at(a - math.degrees(da) / 2, 0.8 * tb), self.at(a + math.degrees(da) / 2, 0.8 * tb)
            yaw = math.atan2(w.y - u.y, w.x - u.x)              # each column lies along the cloth there, on a fold's side too
            c, s = math.cos(yaw), math.sin(yaw)
            pts, ds = [], []
            for j in range(rows):
                t = t0 + (tb - t0) * j / (rows - 1)
                p = self.at(a, t, lift)
                u, w = self.at(a - math.degrees(da) / 2, t), self.at(a + math.degrees(da) / 2, t)
                pts.append((p.x * c + p.y * s, -p.x * s + p.y * c, p.z))
                ds.append((max((w - u).length, thick) * over, thick, thick))
            out.append(PD.limb(pts, ds, turn=(0.0, 0.0, math.degrees(yaw)), blend=blend))
        return PD.group(out, **kw)

    def line(self, t, d, lift=0.0, a0=None, a1=None, n=72, hem=False, wave=None, **kw):
        """A line round the cloth, t of the way down it (hem: that far down each place's own torn length)."""
        full = a0 is None
        a0, a1 = (self.a0, self.a1) if full else (a0, a1)
        pts = []
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            pts.append(self.at(a, (t * self.tear(a) if hem else t) + (wave(a) if wave else 0.0), lift))
        if full and self.closed:
            pts[-1] = pts[0]
        return PD.limb(pts, d, **kw)

    def normal(self, a, t):
        """The way out of the cloth (over its folds) at a place."""
        p, q = self.at(a - 2.0, t, 0.0, True), self.at(a + 2.0, t, 0.0, True)
        u, v = self.at(a, max(t - 0.04, 0.0), 0.0, True), self.at(a, min(t + 0.04, 1.0), 0.0, True)
        n = (q - p).cross(u - v)
        r = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.3))
        return (n if n.dot(r) > 0 else -n).normalized()

    def rip(self, a, up=0.3, w=0.03, lean=0.02):
        """A tear up from the hem: a wedge of nothing."""
        (r0, z0), (r1, z1) = self.rz(a, 1.0), self.rz(a, 1.0 - up)
        z0 -= (z1 - z0) * 0.12
        return PD.cut(PD.limb([(0.0, -r0, z0), (lean, -r1, z1)], [(w, 0.12, w), (w * 0.14, 0.12, w * 0.14)], turn=(0.0, 0.0, a + 90.0),
                              at=(0.0, self.d.oy, 0.0)), blend=0.002)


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


def hood(thick=0.01, seed=0):
    """A deep wool hood in head space, over exactly the room face.hood_inner leaves the hair: close over the skull, its peak
    out over the brow, a rolled and stitched hem round the face, folds hanging from the crown and bunched at the neck."""
    rnd = random.Random(seed)

    def shell(g):
        a, b, r = F.HOOD_BEAK
        c, e, ra, rb = F.HOOD_PEAK
        n0, n1, rn = F.HOOD_NECK
        return [PD.ball(F.HOOD_C, tuple(2.0 * (x + g) for x in F.HOOD_R), turn=(F.HOOD_TILT, 0.0, 0.0)),
                PD.limb([a, b], 2.0 * (r + g), blend=0.018), PD.limb([c, e], [2.0 * (ra + g), 2.0 * (rb + g)], blend=0.035),
                PD.limb([n0, n1], 2.0 * (rn + g), blend=0.045)]
    out = shell(thick)
    # the seam from the brow over the crown, and the folds that fall from it, deepening to the neck
    out.append(PD.limb([hood_dir((0.0, -math.cos(q), math.sin(q)), thick - 0.001) for q in (0.32, 0.7, 1.1, 1.55, 2.0, 2.4)], 0.009, blend=0.007))
    for s in (-1.0, 1.0):
        for th0, z0, th1, d in ((56.0, 0.082, 80.0, 0.023), (88.0, 0.09, 108.0, 0.03), (124.0, 0.08, 142.0, 0.03), (158.0, 0.05, 166.0, 0.026)):
            j = rnd.uniform(-6.0, 6.0)
            pts = [hood_at(s * (th0 + (th1 - th0) * u + j * math.sin(u * 3.0)), z0 + (-0.18 - z0) * u, thick - 0.002 + 0.002 * u) for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
            out.append(PD.limb(pts, [d * q for q in (0.3, 0.55, 0.8, 1.0, 1.15, 1.2)], blend=0.014))
        for z0, dz, w in ((-0.05, 0.02, 0.017), (-0.095, 0.03, 0.02)):      # creases slung round behind the jaw
            pts = [hood_at(s * th, z0 - dz * math.sin(math.radians((th - 60.0) * 1.6)) + rnd.uniform(-0.004, 0.004), thick - 0.002) for th in (60.0, 80.0, 100.0, 125.0, 150.0)]
            out.append(PD.limb(pts, [w * 0.6, w, w, w * 0.8, w * 0.4], blend=0.01))
        for q0, q1, w in ((1.15, 0.5, 0.013), (1.75, 1.0, 0.015)):          # wool drawn from the seam down to the temples
            j = rnd.uniform(-0.12, 0.12)
            pts = [hood_dir((s * math.sin(1.15 * u) * 0.9, -math.cos(q0 + (q1 - q0) * u + j), math.sin(q0 + (q1 - q0) * u + j) * (1.0 - 0.45 * u)), thick - 0.0015) for u in (0.12, 0.4, 0.7, 1.0)]
            out.append(PD.limb(pts, [w * 0.4, w, w, w * 0.45], blend=0.014))
    out.append(PD.raise_(PD.ball((0.05, -0.05, 0.1), 0.09), by=-0.004, rough=0.05, blend=0.04))
    out.append(PD.cut(PD.group(shell(0.001) + [PD.limb([(0.0, 0.02, -0.2), (0.0, 0.02, -0.5)], 0.17)]), blend=0.002))
    # the opening, framed by the hood's own edge
    zs = (-0.42, -0.165, -0.13, -0.08, -0.025, 0.0, 0.008, 0.013)
    ang = np.interp(zs, *F.HOOD_OPEN)
    right = [hood_at(-t, z, thick * 0.5) for t, z in zip(ang, zs)]
    left = [Vector((-p.x, p.y, p.z)) for p in reversed(right)]
    out.append(PD.cut(PD.slab([(p.x, p.z) for p in right] + [(p.x, p.z) for p in left], 0.4, on='xz', corner=0.006, at=(0.0, -0.21, 0.0)), blend=0.003))
    edge = right[1:] + [hood_at(0.0, 0.0165, thick * 0.5)] + left[:-1]
    out.append(PD.limb(edge, 0.0155, blend=0.003))
    for g, d in ((9.0, 0.0085),):                                          # a second, stitched turn of the hem behind it
        line = [hood_at(-(t + g), z + 0.004, thick) for t, z in zip(ang[1:5], zs[1:5])]
        line += [hood_at(-34.0, 0.032, thick), hood_at(-17.0, 0.036, thick), hood_at(0.0, 0.038, thick)]
        line += [Vector((-p.x, p.y, p.z)) for p in reversed(line[:-1])]
        out.append(PD.limb(line, d, blend=0.004))
    return out


# ------------------------------------------------------------------------------------------------ quilting, winding
def quilted_sleeve(a, b, r0, r1, n, seed=0, thick=0.026, back=(0.0, 1.0, 0.0), start=0.0, end=1.0):
    """A sleeve sewn into fat rings from a to b, each a little out of true, over a plain arm."""
    rnd = random.Random(seed)
    d = Vector(b) - Vector(a)
    L = d.length
    h = L * (end - start) / n
    out = [PD.limb([(0, 0, L * start), (0, 0, L * (start + end) / 2), (0, 0, L * end)], [2 * r0 - 0.008, r0 + r1 - 0.008, 2 * r1 - 0.008])]
    for k in range(n):
        t = start + (end - start) * (k + 0.5) / n
        r = r0 + (r1 - r0) * t - thick * 0.3 + rnd.uniform(-0.002, 0.003)
        ph, tl = rnd.uniform(0, TAU), rnd.uniform(0.002, 0.006)
        out.append(FM.ring(L * t, r, r, h * 1.22, thick, n=14, wave=lambda q, ph=ph, tl=tl: tl * math.sin(math.radians(q) + ph), blend=0.0025))
    return PD.group(out, blend=0.003, **FM.seat(a, d, back))


def wound(a, b, r, d=(0.017, 0.017, 0.04), pitch=0.034, side=1.0, seed=0, per=12):
    """A strip of cloth wound up a limb from a to b, lapping over itself: r(t) is its radius t of the way along."""
    rnd = random.Random(seed)
    v = Vector(b) - Vector(a)
    L = v.length
    turns = L / pitch
    n = int(turns * per)
    pts = []
    for k in range(n + 1):
        t = k / n
        q = side * TAU * turns * t
        rr = r(t) + 0.0016 * math.sin(q * 0.31 + seed) + rnd.uniform(-0.0006, 0.0006)
        pts.append((rr * math.cos(q), rr * math.sin(q), L * t + 0.003 * math.sin(q * 0.23 + seed * 2.0)))
    return PD.group([PD.limb([(0, 0, 0.0), (0, 0, L * 0.5), (0, 0, L)], [2 * r(0.0) - 0.004, 2 * r(0.5) - 0.004, 2 * r(1.0) - 0.004]),
                     PD.limb(pts, d, blend=0.0015)], **FM.seat(a, v))


# ------------------------------------------------------------------------------------------------ hands in half-gloves
def grip(size=1.0, thumb=1.0, d=0.0235):
    """A fist in hand_frame's axes (forms.fist's own pose, round the same gap), in two parts: the half-glove (the back of
    the hand, the first joints, a buttoned cuff) and the bare fingers. Returns (glove, fingers)."""
    s = size
    glove = [PD.ball((0.0, 0.007 * s, 0.045 * s), (0.094 * s, 0.05 * s, 0.1 * s)),
             PD.limb([(0, 0, -0.045 * s), (0, 0.001 * s, -0.005 * s), (0, 0.003 * s, 0.03 * s)], [(0.072 * s, 0.062 * s, 0.02 * s), (0.063 * s, 0.05 * s, 0.03 * s), (0.074 * s, 0.05 * s, 0.03 * s)]),
             FM.ring(-0.047 * s, 0.037 * s, 0.032 * s, 0.013, 0.011, blend=0.002),
             FM.ring(-0.012 * s, 0.0335 * s, 0.0275 * s, 0.016 * s, 0.008, blend=0.0015),
             PD.limb([(-0.03 * s, 0.029 * s, 0.052 * s), (0.0, 0.033 * s, 0.05 * s), (0.03 * s, 0.029 * s, 0.052 * s)], 0.008, blend=0.004)]
    fingers = [PD.ball((0.0, -0.006 * s, 0.05 * s), (0.08 * s, 0.03 * s, 0.07 * s))]
    for k in range(4):
        x = (-0.0325 + 0.0215 * k) * s * thumb
        L = (1.0, 1.06, 1.02, 0.9)[3 - k]
        path = [Vector((x, 0.012, 0.078 / 1.0)), Vector((x, -0.012, 0.108 * L)), Vector((x, -0.044, 0.098 * L)), Vector((x, -0.052, 0.066))]
        path = [Vector((p.x, p.y * s, p.z * s)) for p in path]
        fingers.append(PD.limb(path, [d * s, d * 0.96 * s, d * 0.9 * s, d * 0.8 * s], blend=0.0015))
        glove.append(PD.limb([path[0], path[0].lerp(path[1], 0.75)], [0.029 * s, 0.0275 * s], blend=0.003))
        glove.append(PD.ball((x, 0.02 * s, 0.083 * s), 0.02 * s, blend=0.004))
    t = [Vector((0.036 * thumb, 0.0, 0.022)) * s, Vector((0.054 * thumb, -0.024, 0.05)) * s, Vector((0.03 * thumb, -0.056, 0.082)) * s]
    fingers.append(PD.limb(t, [0.031 * s, 0.026 * s, 0.021 * s], blend=0.003))
    glove.append(PD.limb([t[0], t[0].lerp(t[1], 0.7)], [0.037 * s, 0.033 * s], blend=0.005))
    return glove, fingers


def loose(size=1.0, thumb=1.0, d=0.0235):
    """The half-gloved hand shut loosely at the thigh, in hand_frame's axes: grip's palm, the fingers let down long and
    their tips closed on the thumb's. Returns (glove, fingers)."""
    s = size
    glove, _ = grip(size, thumb, d)
    glove = glove[:5] + [PD.ball((0.0, -0.016 * s, 0.1 * s), (0.074 * s, 0.036 * s, 0.076 * s), blend=0.004)]      # no gap through it
    fingers = [PD.ball((0.0, -0.004 * s, 0.056 * s), (0.08 * s, 0.03 * s, 0.076 * s))]
    for k in range(4):
        x = (-0.0325 + 0.0215 * k) * thumb
        L = (0.97, 1.04, 1.02, 0.91)[3 - k]
        path = [Vector((x, 0.007, 0.086)) * s, Vector((x * 0.96, -0.004, 0.126 * L)) * s, Vector((x * 0.86, -0.024, 0.155 * L)) * s, Vector((x * 0.76, -0.044, 0.163 * L)) * s]
        fingers.append(PD.limb(path, [d * s, d * 0.96 * s, d * 0.88 * s, d * 0.76 * s], blend=0.0015))
        glove.append(PD.limb([path[0], path[0].lerp(path[1], 0.72)], [0.029 * s, 0.0275 * s], blend=0.003))
        glove.append(PD.ball((x * s, 0.017 * s, 0.088 * s), 0.02 * s, blend=0.004))
    t = [Vector((0.036 * thumb, 0.0, 0.024)) * s, Vector((0.053 * thumb, -0.019, 0.066)) * s, Vector((0.043 * thumb, -0.041, 0.108)) * s, Vector((0.027 * thumb, -0.052, 0.137)) * s]
    fingers.append(PD.limb(t, [0.031 * s, 0.027 * s, 0.0235 * s, 0.019 * s], blend=0.003))
    glove.append(PD.limb([t[0], t[0].lerp(t[1], 0.75)], [0.037 * s, 0.032 * s], blend=0.005))
    return glove, fingers


def rest(size=1.0, thumb=1.0):
    """The same half-gloved hand hanging at ease, in hand_frame's axes (the palm toward -Y): fingers together, curled in.
    Returns (glove, fingers)."""
    s = size
    glove = [PD.ball((0.0, 0.004 * s, 0.05 * s), (0.09 * s, 0.038 * s, 0.1 * s)),
             PD.limb([(0, 0, -0.045 * s), (0, 0.001 * s, -0.005 * s), (0, 0.002 * s, 0.03 * s)], [(0.072 * s, 0.062 * s, 0.02 * s), (0.062 * s, 0.046 * s, 0.03 * s), (0.074 * s, 0.042 * s, 0.03 * s)]),
             FM.ring(-0.047 * s, 0.037 * s, 0.032 * s, 0.013, 0.011, blend=0.002),
             FM.ring(-0.012 * s, 0.033 * s, 0.0255 * s, 0.016 * s, 0.008, blend=0.0015)]
    fingers = []
    for k, (x, L, c) in enumerate(((-0.033, 0.064, 1.25), (-0.0115, 0.078, 1.1), (0.0105, 0.082, 0.95), (0.0315, 0.074, 0.8))):
        b = Vector((x * thumb, 0.004, 0.092))
        path = [b * s, (b + Vector((0.0, -0.006 * c, L * 0.42))) * s, (b + Vector((-0.002 * thumb, -0.024 * c, L * 0.78))) * s, (b + Vector((-0.004 * thumb, -0.044 * c, L * 0.96))) * s]
        fingers.append(PD.limb(path, [0.0235 * s, 0.022 * s, 0.0195 * s, 0.016 * s], blend=0.0015))
        glove.append(PD.limb([path[0], path[0].lerp(path[1], 0.8)], [0.029 * s, 0.027 * s], blend=0.003))
    t = [Vector((0.03 * thumb, -0.002, 0.022)) * s, Vector((0.052 * thumb, -0.02, 0.055)) * s, Vector((0.05 * thumb, -0.036, 0.093)) * s]
    fingers.append(PD.limb(t, [0.031 * s, 0.025 * s, 0.018 * s], blend=0.003))
    glove.append(PD.limb([t[0], t[0].lerp(t[1], 0.7)], [0.037 * s, 0.031 * s], blend=0.005))
    return glove, fingers


# ------------------------------------------------------------------------------------------------ boots
def boot(ankle, s, fl, fb, hf, r_top, r_ank, z_top):
    """A soft ankle boot (s: +1 the left foot): a slouched shaft with its top turned down, the foot drawn over a last, a
    welted sole. Returns (upper, sole, straps)."""
    an = Vector(ankle)
    yaw = 8.0 * s
    M = Matrix.Rotation(math.radians(yaw), 4, 'Z')

    def P(x, y, z):
        q = M @ Vector((x, y, 0.0))
        return (an.x + q.x, an.y + q.y, z)
    k = fl / 0.27
    w = fb / 0.10
    top = z_top * hf
    lean = Vector((an.x + s * -0.004, an.y - 0.004))
    upper = [PD.limb([(lean.x, lean.y, top), (lean.x, lean.y + 0.002, top * 0.72), (an.x, an.y + 0.002, 0.095), P(0, 0.012, 0.058)],
                     [2 * r_top, 2 * r_ank + 0.012, 2 * r_ank + 0.01, (0.088 * w, 0.1 * k, 0.09)]),
             PD.limb([P(0, 0.03 * k, 0.046), P(0.0, -0.05 * k, 0.05), P(s * 0.004, -0.13 * k, 0.036), P(s * -0.006, -0.198 * k, 0.03)],
                     [(0.074 * w, 0.075 * k, 0.074), (0.078 * w, 0.09, 0.082), (0.09 * w, 0.09, 0.054), (0.06 * w, 0.056, 0.04)], blend=0.018),
             PD.limb([P(0, -0.03 * k, 0.108), P(0, -0.08 * k, 0.078), P(s * 0.002, -0.13 * k, 0.06)], [0.05, 0.046, 0.034], blend=0.025)]
    rng = random.Random(int(s) + 5)
    for z, r, d in ((0.085, r_ank + 0.004, 0.015), (0.108, r_ank + 0.005, 0.017), (0.133, r_ank + 0.006, 0.015)):       # it slouches in rolls
        ph = rng.uniform(0, TAU)
        upper.append(FM.ring(z, r, r * 1.04, d, d, n=12, wave=lambda q, ph=ph: 0.007 * math.sin(math.radians(q) * 2 + ph), at=(an.x, an.y + 0.002, 0.0), blend=0.007))
    seam = [(-0.037, -0.082, 0.071), (-0.0385, -0.115, 0.0605), (-0.034, -0.15, 0.054), (-0.02, -0.182, 0.0485), (0.0, -0.194, 0.0465),
            (0.02, -0.182, 0.0485), (0.034, -0.15, 0.054), (0.0385, -0.115, 0.0605), (0.037, -0.082, 0.071)]
    seam = [Vector(P((x + s * 0.002) * w, y * k, z)) for x, y, z in seam]
    upper.append(PD.limb(seam, 0.0085, blend=0.004))                                       # the vamp sewn in round the toes,
    mid = Vector(P(0.0, -0.12 * k, 0.05))
    for i in range(1, len(seam) - 1):                                                      # and the wool-greased hide gathered to it
        for f in (0.0, 0.5):
            p = seam[i].lerp(seam[i + 1], f) if i < len(seam) - 1 else seam[i]
            o = Vector((p.x - mid.x, p.y - mid.y, 0.0)).normalized()
            upper.append(PD.raise_(PD.limb([p + o * 0.004, p + o * 0.017 + Vector((0, 0, -0.011))], 0.0045), by=-0.003, blend=0.004))
    for y, z in ((-0.07, 0.092), (-0.088, 0.08), (-0.108, 0.069), (-0.128, 0.063)):       # creased where the toes bend
        j = rng.uniform(-0.006, 0.006)
        upper.append(PD.raise_(PD.limb([P(-0.032 * w, (y + j) * k, z - 0.012), P(0, (y - 0.005) * k, z), P(0.032 * w, (y - j) * k, z - 0.012)], 0.007), by=-0.0045, blend=0.007))
    upper.append(PD.group([FM.ring(top - 0.012, r_top + 0.004, r_top + 0.004, 0.042, 0.013, n=16, wave=lambda q: 0.005 * math.sin(math.radians(q) * 3 + s)),
                           FM.ring(top - 0.032, r_top + 0.007, r_top + 0.007, 0.011, 0.013, n=16, wave=lambda q: 0.005 * math.sin(math.radians(q) * 3 + s), blend=0.002)],
                          at=(lean.x, lean.y, 0.0), blend=0.002))
    sole = [PD.limb([P(0, 0.034 * k, 0.012), P(0, -0.05 * k, 0.012), P(s * 0.004, -0.13 * k, 0.012), P(s * 0.002, -0.2 * k, 0.014)],
                    [(0.088 * w, 0.085 * k, 0.022), (0.082 * w, 0.09, 0.022), (0.1 * w, 0.09, 0.022), (0.07 * w, 0.062, 0.022)]),
            PD.limb([P(0, 0.032 * k, 0.026), P(0, -0.05 * k, 0.025), P(s * 0.004, -0.13 * k, 0.024), P(s * 0.002, -0.199 * k, 0.024)],
                    [(0.093 * w, 0.09 * k, 0.008), (0.088 * w, 0.09, 0.008), (0.106 * w, 0.09, 0.008), (0.076 * w, 0.068, 0.008)], blend=0.0015)]
    straps = [PD.limb([P(sx * 0.054 * w, -0.1 * k, 0.034), P(sx * 0.042 * w, -0.084 * k, 0.074), P(0.0, -0.06 * k, 0.1235), P(-sx * 0.039 * w, -0.022 * k, 0.108), P(-sx * 0.047 * w, 0.014, 0.078)],
                      [(0.013, 0.02, 0.013)] * 5) for sx in (-1.0, 1.0)]
    straps += [FM.ring(0.1, r_ank + 0.0145, r_ank + 0.0155, 0.02, 0.012, n=14, wave=lambda q: 0.008 * math.sin(math.radians(q)), at=(an.x, an.y + 0.002, 0.0)),
               PD.ball(P(s * 0.022 * w, -0.05 * k, 0.116), (0.022, 0.022, 0.018), blend=0.001)]
    return upper, sole, straps
