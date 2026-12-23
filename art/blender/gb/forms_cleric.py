"""The Cleric's own forms as 3D Builds shapes (gb/pd.py): a belted surcoat in deep folds and the cross sewn on it, a mail
mantle with its dagged hem, mail sleeves, gauntlet gloves, rope, tall boots, a girdle book, a satchel, a chapel lantern,
a spaulder, a reliquary, a chain of office.

Sheet takes a drape measured over the body (garb.Drape: how far out cloth hanging there must stand) and gives it folds
and a torn hem; whatever lies on that cloth is laid on the same surface, so nothing floats. Metres, figure space, unless
a function says otherwise. Nothing here is anything a soldier strikes with: those are pictures (art/weapons).
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import armor as A
from . import forms as FM
from . import grit as G
from . import mat as M
from . import pd as PD
from .garb import Dressed

TAU = 2.0 * math.pi


class Body(Dressed):
    """Where a posed body's surface is, for draping cloth over it: garb's measuring, without a grid or a mesh."""

    def __init__(self, fr):
        self.fr = fr


# ------------------------------------------------------------------------------------------------ flat things on surfaces
def flat(points, w, t, yaw, tall=None, **kw):
    """A limb with a flat section, its width along the direction `yaw` degrees round from X. w, t: one size or one a point."""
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
    """A plain buckle and its tongue, lying on -Y with the strap running along X."""
    a, b = w / 2, h / 2
    c = [(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b), (-a, 0, -b)]
    return PD.group([PD.limb([p, q], d) for p, q in zip(c, c[1:])] + [PD.limb([(-a, -0.001, 0), (0, -0.006, 0), (a * 1.05, -0.003, 0)], d * 0.8)],
                    blend=0.001, **kw)


def frame(z, back=(0.0, 1.0, 0.0)):
    """seat()'s own rotation, for carrying a place in such a group back into the figure."""
    return A.frame(z, back).to_3x3()


def facing(at, normal, spin=0.0):
    """The at/turn options that set a group drawn facing -Y (upright on Z) at a place, facing along `normal`."""
    y = -Vector(normal).normalized()
    z = Vector((0.0, 0.0, 1.0))
    z = (z - y * z.dot(y)).normalized()
    R = Matrix((y.cross(z), y, z)).transposed() @ Matrix.Rotation(math.radians(spin), 3, 'Y')
    return dict(at=tuple(at), turn=tuple(math.degrees(a) for a in R.to_euler('XYZ')))


class Sheet:
    """Cloth on a drape's surface, folded. n: how many folds there would be round a full circle; amp(t): how far a ridge
    stands out of the drape t of the way down (a valley lies that far in); ragged: how much of its length the hem's tears
    take; dag=(n, depth): a hem cut in n points round the circle, that much of its length deep."""

    def __init__(self, drape, n, amp, seed=0, drift=4.0, ragged=0.03, fine=0.18, dag=None):
        self.d, self.amp_, self.drift, self.ragged, self.fine, self.dag = drape, amp, drift, ragged, fine, dag
        rnd = random.Random(seed)
        A_ = drape.A
        self.closed = drape.closed
        self.a0, self.a1 = (0.0, 360.0) if self.closed else (float(A_[0]), float(A_[-1]))
        m = max(2, round(n * (self.a1 - self.a0) / 360.0))
        w = [rnd.uniform(0.6, 1.4) for _ in range(m)]
        self.valleys = [self.a0]
        for x in w:
            self.valleys.append(self.valleys[-1] + x / sum(w) * (self.a1 - self.a0))
        self.amp = [rnd.uniform(0.6, 1.0) for _ in range(m)]
        self.ph = [rnd.uniform(0.0, TAU) for _ in range(6)]
        if self.closed:
            self._A = np.append(A_, A_[0] + 360.0)
            self._R = np.concatenate((drape.R, drape.R[:, :1]), 1)
            self._Z = np.concatenate((drape.Zg, drape.Zg[:, :1]), 1)
        else:
            self._A, self._R, self._Z = A_, drape.R, drape.Zg

    def _grid(self, G_, a, t):
        a = (a - self._A[0]) % 360.0 + self._A[0] if self.closed else min(max(a, float(self._A[0])), float(self._A[-1]))
        n = G_.shape[0] - 1
        u = min(max(t, 0.0), 1.0) * n
        k = min(int(u), n - 1)
        r0, r1 = np.interp(a, self._A, G_[k]), np.interp(a, self._A, G_[k + 1])
        return float(r0 + (r1 - r0) * (u - k))

    def fold(self, a, t):
        """-1 in a valley's floor to +1 on a ridge."""
        q = math.radians(a)
        b = a + self.drift * math.sin(1.9 * t + self.ph[0] + q * 2.0) * t
        b = (b - self.a0) % 360.0 + self.a0 if self.closed else min(max(b, self.a0), self.a1 - 1e-6)
        for i in range(len(self.amp)):
            if b < self.valleys[i + 1] or i == len(self.amp) - 1:
                u = (b - self.valleys[i]) / (self.valleys[i + 1] - self.valleys[i])
                return self.amp[i] * (1.0 - 2.0 * abs(2.0 * u - 1.0) ** 1.7) + self.fine * math.sin(q * 31.0 + self.ph[4] + 2.0 * t)
        return 0.0

    def t_of(self, a, z):
        """How far down the cloth height z is, at angle a."""
        lo, hi = 0.0, 1.0
        for _ in range(20):
            m = (lo + hi) / 2.0
            lo, hi = (m, hi) if self._grid(self._Z, a, m) > z else (lo, m)
        return (lo + hi) / 2.0

    def at(self, a, t, lift=0.0, env=False):
        """A place on the cloth, t of the way down it. env: over the tops of the folds (what lies across them)."""
        r, z = self._grid(self._R, a, t), self._grid(self._Z, a, t)
        r += self.amp_(t) * (0.6 if env else self.fold(a, t)) + lift
        q = math.radians(a)
        return Vector((r * math.cos(q), self.d.oy + r * math.sin(q), z))

    def on(self, a, z, lift=0.0, env=True):
        return self.at(a, self.t_of(a, z), lift, env)

    def front(self, x, z, lift=0.0, env=False):
        """The place on the front of the cloth at figure x and height z."""
        lo, hi = -175.0, -5.0
        t = self.t_of(-90.0, z)
        for _ in range(18):
            m = (lo + hi) / 2.0
            lo, hi = (m, hi) if self.at(m, t, 0.0, env).x < x else (lo, m)
        a = (lo + hi) / 2.0
        return self.at(a, t, 0.0, env) + self.normal(a, t) * lift

    def normal(self, a, t, env=True):
        """The way out of the cloth (over its folds) at a place."""
        p, q = self.at(a - 3.0, t, 0.0, env), self.at(a + 3.0, t, 0.0, env)
        u, v = self.at(a, max(t - 0.04, 0.0), 0.0, env), self.at(a, min(t + 0.04, 1.0), 0.0, env)
        n = (q - p).cross(u - v)
        r = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.3))
        return (n if n.dot(r) > 0 else -n).normalized()

    def tear(self, a):
        """How far down the hem still hangs at angle a (1: all of it)."""
        q = math.radians(a)
        s = 0.5 + 0.3 * math.sin(q * 5.0 + self.ph[1]) + 0.2 * math.sin(q * 11.0 + self.ph[2]) + 0.12 * math.sin(q * 23.0 + self.ph[3])
        k = 1.0 - self.ragged * min(max(s, 0.0), 1.0)
        if self.dag:
            u = (a * self.dag[0] / 360.0) % 1.0
            k -= self.dag[1] * abs(2.0 * u - 1.0) ** 0.9
        return k

    def cloth(self, n, thick=0.012, lift=0.0, ts=None, rows=9, over=2.0, jag=0.0, seed=0, blend=0.006, gone=0.0, even=False, **kw):
        """Columns of cloth melted side by side, each torn to its own length (jag, on top of the hem's tears), a few of
        them ripped away higher (gone: how many). ts: where down the cloth each column's points lie (0..1); even: spaced
        evenly along the cloth instead (over a shoulder)."""
        rnd = random.Random(seed)
        out = []
        da = (self.a1 - self.a0) / (n if self.closed else n - 1)
        ts = ts or [j / (rows - 1) for j in range(rows)]
        for k in range(n):
            a = self.a0 + da * k
            tb = self.tear(a) - jag * rnd.random() ** 2 - (rnd.uniform(0.06, 0.16) if rnd.random() < gone else 0.0)
            T = [t * tb for t in ts]
            if even:
                f = [tb * j / 40.0 for j in range(41)]
                p = [self.at(a, t, 0.0, True) for t in f]
                s = np.concatenate(([0.0], np.cumsum([(q - o).length for o, q in zip(p, p[1:])])))
                T = [float(np.interp(s[-1] * t, s, f)) for t in ts]
            u, w = self.at(a - da / 2, T[-1]), self.at(a + da / 2, T[-1])
            yaw = math.degrees(math.atan2(w.y - u.y, w.x - u.x))
            pts, ws = [], []
            for j, t in enumerate(T):
                pts.append(self.at(a, t, lift))
                ws.append(max((self.at(a + da / 2, t) - self.at(a - da / 2, t)).length, thick * 0.6) * over * (1.0 if j < len(T) - 1 else 0.7))
            out.append(flat(pts, ws, thick, yaw, blend=blend))
        return PD.group(out, **kw)

    def rip(self, a, up=0.12, w=0.03, lean=3.0):
        """A tear up from the hem: a wedge of nothing."""
        t0 = self.tear(a)
        P = [self.at(a, min(1.0, t0), 0.0, True), self.at(a + lean * 0.4, t0 - up * 0.5, 0.0, True), self.at(a + lean, t0 - up, 0.0, True)]
        P[0].z -= 0.03
        q = math.radians(a + 90.0)
        c, s = math.cos(q), math.sin(q)
        return PD.cut(PD.limb([(p.x * c + p.y * s, -p.x * s + p.y * c, p.z) for p in P], [(w, 0.12, w), (w * 0.5, 0.12, w * 0.5), (0.002, 0.12, 0.002)], turn=(0.0, 0.0, a + 90.0)), blend=0.002)

    def patch(self, a0, a1, z0, z1, n=14, lift=0.006, thick=0.008, seed=0, ragged=0.008, rows=5, **kw):
        """A piece of other cloth lying on this one between two angles and two heights, its edges uneven."""
        rnd = random.Random(seed)
        out = []
        da = (a1 - a0) / (n - 1)
        for k in range(n):
            a = a0 + da * k
            t0, t1 = self.t_of(a, z0 + rnd.uniform(-ragged, ragged)), self.t_of(a, z1 + rnd.uniform(-ragged, ragged))
            pts = [self.at(a, t0 + (t1 - t0) * j / (rows - 1), lift) for j in range(rows)]
            w = (self.at(a + da / 2, t1) - self.at(a - da / 2, t1)).length
            u, v = self.at(a - da, (t0 + t1) / 2), self.at(a + da, (t0 + t1) / 2)
            out.append(flat(pts, max(w, 0.004) * 2.1, thick, math.degrees(math.atan2(v.y - u.y, v.x - u.x)), blend=0.004))
        return PD.group(out, **kw)


def cross(sheet, zc, arm, wd, foot=1.7, lift=0.0075, thick=0.0085, step=0.0062, flare=0.24, seed=0):
    """A broad cross of dyed wool sewn on the front of a sheet: its crossing at height zc, the arms `arm` long, widening
    to their ends, the foot `foot` times longer; its cut edges uneven, one corner of it worn away. Returns (cloth shapes,
    stitch shapes)."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, TAU) for _ in range(4)]

    def half(u):        # the half-width of a limb of the cross, u of the way out along it
        return wd / 2 * (1.0 + flare * max(u, 0.0) ** 1.6)
    out = []
    n = int(2 * arm / step)
    for k in range(n + 1):
        x = -arm + 2 * arm * k / n
        ax = abs(x)
        h = half(ax / arm)
        lo, hi = zc - h + 0.0022 * math.sin(x * 90 + ph[0]), zc + h + 0.0022 * math.sin(x * 70 + ph[1])
        if ax <= half(1.0):                       # within the upright: as far up and down as that is still this wide
            u = 0.0 if ax <= wd / 2 else ((ax / (wd / 2) - 1.0) / flare) ** (1 / 1.6)
            if u <= 1.0:
                spans = [(zc - arm * foot + 0.003 * math.sin(x * 130 + ph[2]), zc + arm)] if u <= 0.02 else \
                        [(zc - arm * foot + 0.003 * math.sin(x * 130 + ph[2]), zc - arm * foot * u), (lo, hi), (zc + arm * u, zc + arm)]
            else:
                spans = [(lo, hi)]
        else:
            spans = [(lo, hi)]
        if x > arm * 0.8:                         # the corner that wore away
            spans = [(lo + 0.03 * (x / arm - 0.8) / 0.2, hi)]
        for z0, z1 in spans:
            m = max(3, int(abs(z1 - z0) / 0.028) + 2)
            pts = [sheet.front(x, z1 + (z0 - z1) * j / (m - 1), lift) for j in range(m)]
            u, v = sheet.front(x - step, (z0 + z1) / 2), sheet.front(x + step, (z0 + z1) / 2)
            out.append(flat(pts, step * 2.3, thick, math.degrees(math.atan2(v.y - u.y, v.x - u.x)), blend=0.003))
    # whip stitches over its edge
    stitch = []

    def run(p0, p1, side):
        L = math.dist(p0, p1)
        m = max(2, int(L / 0.0165))
        for i in range(m):
            f = (i + 0.5) / m
            x, z = p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f
            if rnd.random() < 0.12:
                continue
            j = rnd.uniform(-0.002, 0.002)
            a = sheet.front(x - side[0] * 0.0065 + j * side[1], z - side[1] * 0.0065 + j * side[0], lift + 0.0045)
            b = sheet.front(x + side[0] * 0.0065 - j * side[1], z + side[1] * 0.0065, 0.0055)
            stitch.append(PD.limb([a, (a + b) / 2 + Vector((0, -0.0015, 0.0005)), b], 0.0055))
    w0, w1 = wd / 2, half(1.0)
    f_ = arm * foot
    for s in (-1, 1):
        run((s * w0, zc + w0), (s * w1, zc + arm), (s, 0))
        run((s * w0, zc - w0), (s * w1, zc - f_), (s, 0))
        run((s * w0, zc + w0), (s * arm, zc + w1), (0, 1))
        run((s * w0, zc - w0), (s * arm * (0.85 if s > 0 else 1.0), zc - w1), (0, -1))
        run((s * arm, zc - w1 * (0.3 if s > 0 else 1.0)), (s * arm, zc + w1), (s, 0))
    run((-w1, zc + arm), (w1, zc + arm), (0, 1))
    return out, stitch


# ------------------------------------------------------------------------------------------------ rope and chain
def smooth(points, step, closed=False):
    """A path resampled every `step` metres along a smooth curve through the points."""
    P = np.array([tuple(p) for p in points], np.float64)
    if closed:
        P = np.concatenate((P[-3:], P, P[:3]))
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    lo, hi = (s[3], s[-3]) if closed else (0.0, s[-1])
    n = max(3, int((hi - lo) / step))
    u = np.linspace(lo, hi, n + 1)
    Q = np.stack([np.interp(u, s, P[:, k]) for k in range(3)], 1)
    for _ in range(3):
        if closed:
            Q[-1] = Q[0]
            R = np.concatenate((Q[-2:-1], Q, Q[1:2]))
            Q = 0.25 * R[:-2] + 0.5 * R[1:-1] + 0.25 * R[2:]
        else:
            Q[1:-1] = 0.25 * Q[:-2] + 0.5 * Q[1:-1] + 0.25 * Q[2:]
    return [Vector(q) for q in Q]


def rope(points, d=0.024, pitch=0.062, strands=3, closed=False, per=7, **kw):
    """Laid rope along a path: strands wound round one another."""
    Q = smooth(points, pitch / per, closed)
    n = len(Q)
    up = Vector((0.0, 0.0, 1.0))
    frames, prev = [], None
    for i in range(n):
        T = (Q[(i + 1) % (n - 1)] - Q[i - 1 if i else n - 2] if closed else Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]).normalized()
        a = prev if prev is not None else (up if abs(T.z) < 0.8 else Vector((1.0, 0.0, 0.0)))
        a = (a - T * a.dot(T)).normalized()
        prev = a
        frames.append((a, T.cross(a)))
    turns = max(1, round((n - 1) / per)) if closed else (n - 1) / per
    out = []
    for s in range(strands):
        pts = []
        for i in range(n):
            q = TAU * (turns * i / (n - 1) + s / strands)
            pts.append(Q[i] + (frames[i][0] * math.cos(q) + frames[i][1] * math.sin(q)) * d * 0.235)
        if closed:
            pts[-1] = pts[0]
        out.append(PD.limb(pts, d * 0.56, blend=0.0012))
    return PD.group(out, **kw)


def rope_end(top, out, length, d=0.02, knots=(0.45, 0.72, 0.97), sway=(0.0, 0.0), seed=0):
    """An end of the girdle hanging from `top`, with its knots and a frayed tail."""
    rnd = random.Random(seed)
    T, o = Vector(top), Vector(out)
    path = [T + o * (0.004 + 0.012 * math.sin(math.pi * min(1.0, u * 1.2))) + Vector((sway[0] * u * u + 0.004 * math.sin(u * 5 + seed), sway[1] * u * u, -length * u)) for u in (0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)]
    out_ = [rope(path, d, pitch=0.048)]
    Q = smooth(path, length / 60.0)
    for k in knots:
        p = Q[min(int(k * (len(Q) - 1)), len(Q) - 1)]
        out_.append(PD.group([PD.limb([(-d * 0.62, 0, -d * 0.3), (0, -d * 0.55, 0.0), (d * 0.62, 0, d * 0.3), (0, d * 0.55, 0.0), (-d * 0.62, 0, -d * 0.3)], d * 0.62),
                              PD.limb([(-d * 0.5, -d * 0.35, d * 0.5), (0.0, -d * 0.75, 0.0), (d * 0.5, -d * 0.35, -d * 0.5)], d * 0.55, blend=0.001),
                              PD.ball((0, 0, 0), d * 1.15, blend=0.002)], at=tuple(p), turn=(0, 0, rnd.uniform(-30, 30)), blend=0.0015))
    e = Q[-1]
    for i in range(7):
        a = TAU * i / 7
        r = 0.011
        out_.append(PD.limb([e, e + Vector((r * 0.6 * math.cos(a), r * 0.6 * math.sin(a), -0.016)), e + Vector((r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), -0.034 - 0.008 * rnd.random()))], [0.009, 0.0075, 0.005], blend=0.001))
    return out_


# ------------------------------------------------------------------------------------------------ mail and sleeves
def wrinkle(z, r, mid, span, d, tilt=0.0, n=8, **kw):
    """A fold part of the way round a limb (its own frame, along Z): fullest at `mid` degrees, gone at both ends."""
    pts, ds = [], []
    for k in range(n):
        u = -1.0 + 2.0 * k / (n - 1)
        q = math.radians(mid + span / 2 * u)
        pts.append((r * math.cos(q), r * math.sin(q), z + tilt * u))
        ds.append(d * (0.3 + 0.7 * math.cos(u * math.pi / 2)))
    return PD.limb(pts, ds, **kw)


def sleeve(sh, el, wr, r, end=0.72, seed=0, hem=0.013):
    """A mail sleeve over a bent arm: r the arm's radii with room in them (shoulder, elbow, forearm, hem). It drags in
    slanting folds from the shoulder, bunches in the crook and bags over the forearm to a heavy hem."""
    rnd = random.Random(seed)
    A, B, C = Vector(sh), Vector(el), Vector(wr)
    e = B.lerp(C, end)
    out = [PD.limb([A, A.lerp(B, 0.5), B], [2 * r[0], 2 * (r[0] * 0.55 + r[1] * 0.45), 2 * r[1]]), PD.limb([B, B.lerp(C, end * 0.45), e], [2 * r[1], 2 * r[2], 2 * r[3]], blend=0.02)]
    L = (B - A).length
    g = []
    for k in range(6):
        t = 0.2 + 0.72 * k / 5
        rr = r[0] + (r[1] - r[0]) * t
        g.append(wrinkle(L * t, rr - 0.002, (-90 if k % 2 else 0) + rnd.uniform(-60, 60), rnd.uniform(150, 240), rnd.uniform(0.015, 0.022) * (1.0 + 0.25 * (t > 0.75)), rnd.choice((-1, 1)) * rnd.uniform(0.014, 0.036), blend=0.012))
    out.append(PD.group(g, **FM.seat(A, B - A), blend=0.01))
    v = C - B
    Lf = v.length
    g = []
    for k in range(4):
        t = 0.08 + (end - 0.2) * k / 3
        rr = r[1] + (r[2] - r[1]) * min(1.0, t / 0.35) if t < 0.35 else r[2] + (r[3] - r[2]) * (t - 0.35) / (end - 0.35)
        g.append(wrinkle(Lf * t, rr - 0.001, rnd.uniform(-160, 20), rnd.uniform(150, 230), rnd.uniform(0.014, 0.02), rnd.choice((-1, 1)) * rnd.uniform(0.01, 0.026), blend=0.012))
    q0, q1 = rnd.uniform(0, TAU), rnd.uniform(0, TAU)
    g.append(FM.ring(Lf * end, r[3] + 0.002, r[3] + 0.002, 0.018, hem, n=18, wave=lambda a: 0.007 * math.sin(math.radians(a) * 2 + q0) + 0.003 * math.sin(math.radians(a) * 5 + q1), blend=0.003))
    out.append(PD.group(g, **FM.seat(B, v), blend=0.009))
    return out


def quilt(el, wr, r0, r1, t0=0.6, t1=0.86, n=4):
    """The arming coat's quilted cuff between a mail sleeve and a glove."""
    v = Vector(wr) - Vector(el)
    L = v.length
    out = [PD.limb([(0, 0, L * t0), (0, 0, L * t1)], [2 * r0 - 0.006, 2 * r1 - 0.006])]
    for k in range(n):
        t = (k + 0.5) / n
        out.append(FM.ring(L * (t0 + (t1 - t0) * t), r0 + (r1 - r0) * t - 0.003, r0 + (r1 - r0) * t - 0.003, L * (t1 - t0) / n * 1.02, 0.013, n=14, blend=0.0025))
    return PD.group(out, **FM.seat(el, v))


# ------------------------------------------------------------------------------------------------ gloves
def glove(size=1.0, thumb=1.0, d=0.0245, cuff=0.1, seed=0):
    """A gauntlet glove shut on nothing, in hand_frame's axes (the palm toward -Y): fingers rolled in, the thumb over
    them, seams down the back of the hand, a wide stiff cuff with a stitched edge and a strap at the wrist."""
    s, T = size, thumb
    rnd = random.Random(seed)
    ph = rnd.uniform(0, TAU)
    out = [PD.ball((0.0, 0.008 * s, 0.046 * s), (0.094 * s, 0.05 * s, 0.1 * s)), PD.ball((0.0, -0.012 * s, 0.05 * s), (0.078 * s, 0.03 * s, 0.07 * s), blend=0.01),
           PD.limb([(0, 0, -0.02 * s), (0, 0.001 * s, -0.002 * s), (0, 0.003 * s, 0.03 * s)], [(0.07 * s, 0.06 * s, 0.02 * s), (0.064 * s, 0.052 * s, 0.03 * s), (0.076 * s, 0.052 * s, 0.03 * s)])]
    c = cuff * s
    out.append(PD.group([FM.tube([(-c, 0.056 * s, 0.052 * s), (-c * 0.55, 0.047 * s, 0.043 * s), (-0.008 * s, 0.036 * s, 0.031 * s)], 0.014),
                         FM.ring(-c, 0.0575 * s, 0.0535 * s, 0.012, 0.013, n=18, wave=lambda a: 0.004 * math.sin(math.radians(a) * 2 + ph), blend=0.002),
                         FM.ring(-c + 0.017, 0.055 * s, 0.051 * s, 0.006, 0.0125, n=18, wave=lambda a: 0.004 * math.sin(math.radians(a) * 2 + ph), blend=0.0015),
                         PD.raise_(PD.ball((0.02 * s * T, 0.05 * s, -c * 0.6), 0.05), by=-0.004, rough=0.02, blend=0.02)], blend=0.004))
    for z, dd in ((-0.03, 0.011), (-0.018, 0.012)):       # creased at the wrist
        out.append(FM.ring(z * s, 0.039 * s, 0.034 * s, dd, dd, n=14, wave=lambda a, z=z: 0.005 * math.sin(math.radians(a) * 2 + ph + z * 90), blend=0.005))
    out.append(FM.ring(-0.004 * s, 0.0375 * s, 0.032 * s, 0.016 * s, 0.0095, n=16, blend=0.0015))
    for k in range(4):
        x = (-0.033 + 0.022 * k) * s * T
        L = (0.98, 1.05, 1.02, 0.9)[3 - k]
        P = [Vector((x, 0.013 * s, 0.08 * s)), Vector((x, -0.01 * s, 0.107 * s * L)), Vector((x * 0.97, -0.039 * s, 0.093 * s * L)), Vector((x * 0.94, -0.043 * s, 0.063 * s)), Vector((x * 0.92, -0.026 * s, 0.05 * s))]
        out += [PD.limb([P[0], P[1]], [d * 1.06 * s, d * s], blend=0.003), PD.limb([P[1], P[2]], [d * s, d * 0.95 * s], blend=0.002), PD.limb([P[2], P[3], P[4]], [d * 0.95 * s, d * 0.86 * s, d * 0.78 * s], blend=0.0015),
                PD.ball((x, 0.018 * s, 0.084 * s), 0.0265 * s, blend=0.004), PD.limb([(x * 0.8, 0.0325 * s, 0.03 * s), (x, 0.0305 * s, 0.07 * s)], 0.0085, blend=0.005)]
    t = [Vector((0.036 * T, 0.0, 0.02)) * s, Vector((0.05 * T, -0.026, 0.045)) * s, Vector((0.036 * T, -0.05, 0.066)) * s, Vector((0.012 * T, -0.057, 0.074)) * s]
    out += [PD.limb([t[0], t[1]], [0.036 * s, 0.028 * s], blend=0.006), PD.limb([t[1], t[2]], [0.027 * s, 0.024 * s], blend=0.003), PD.limb([t[2], t[3]], [0.024 * s, 0.019 * s], blend=0.002)]
    return out


GAP = (0.0, -0.0225, 0.079)       # the middle of the hole through that glove's fingers, for size 1


def glove_at(fr, side, size, palm=None, grip=None):
    """(at/turn options, thumb) that close glove() round fr.fist(side), where the old picture's grip is."""
    J = fr.joints
    hd = Vector(fr.hand_dir(side))
    p = Vector(palm) if palm else Vector(fr._palm(side, fr.hand_dir(side)))
    g = Vector(grip) if grip else Vector(fr.grip.get(side, (0.0, 0.0, 1.0)))
    o = FM.hand_frame(J['wr_' + side], hd, g, p)
    z = hd.normalized()
    y = -(p - z * p.dot(z)).normalized()
    R = Matrix((y.cross(z), y, z)).transposed()
    o['at'] = tuple(Vector(fr.fist(side)) - R @ (Vector(GAP) * size))
    return o, (1.0 if side == 'r' else -1.0)


# ------------------------------------------------------------------------------------------------ tall boots
def boot(ankle, knee, s, fl, fb, hf, r_calf, r_ank, z_top, seed=0):
    """A tall boot (s: +1 the left foot): the shaft slouched into the ankle and turned down at the top, a stitched toe
    cap, straps, a welted sole caked with mud. Returns (upper, sole, straps, [(buckle place, yaw)], mud)."""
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
        return float(np.interp(u, (0.0, 0.2, 0.62, 1.0), (r_ank + 0.008, r_ank + 0.012, r_calf + 0.011, r_calf + 0.01)))
    zs = [top, top * 0.72, top * 0.48, 0.13, 0.092]
    upper = [PD.limb([mid(z) for z in zs] + [P(0, 0.012, 0.055)], [2 * rad(z) for z in zs] + [(0.09 * w, 0.1 * k, 0.09)]),
             PD.limb([P(0, 0.03 * k, 0.046), P(0.0, -0.05 * k, 0.05), P(s * 0.004, -0.13 * k, 0.036), P(s * -0.006, -0.196 * k, 0.031)],
                     [(0.076 * w, 0.075 * k, 0.074), (0.08 * w, 0.09, 0.084), (0.093 * w, 0.09, 0.056), (0.066 * w, 0.056, 0.043)], blend=0.018),
             PD.limb([P(0, -0.03 * k, 0.108), P(0, -0.08 * k, 0.078), P(s * 0.002, -0.13 * k, 0.06)], [0.05, 0.046, 0.034], blend=0.025)]
    for z, d in ((0.092, 0.018), (0.118, 0.022), (0.147, 0.021), (0.178, 0.016)):                # slouched at the ankle
        ph = rnd.uniform(0, TAU)
        r = rad(z) - 0.002
        m = mid(z)
        upper.append(FM.ring(z, r, r * 1.04, d, d, n=12, wave=lambda q, ph=ph: 0.009 * math.sin(math.radians(q) * 2 + ph), at=(m.x, m.y + 0.002, 0.0), blend=0.007))
    for j in range(5):                                                                             # and dragged down the shaft
        z = top * rnd.uniform(0.56, 0.86)
        m = mid(z)
        upper.append(PD.group([wrinkle(0.0, rad(z) - 0.002, -90 + rnd.uniform(-70, 70), rnd.uniform(110, 190), rnd.uniform(0.01, 0.015), rnd.uniform(-0.03, 0.03))], at=m, blend=0.008))
    seam = [(-0.041, -0.112, 0.05), (-0.03, -0.122, 0.064), (0.0, -0.126, 0.068), (0.03, -0.122, 0.064), (0.041, -0.112, 0.05)]
    upper.append(PD.limb([P((x + s * 0.002) * w, y * k, z + 0.002) for x, y, z in seam], 0.011, blend=0.0025))
    upper.append(PD.raise_(PD.ball(P(s * 0.01, -0.16 * k, 0.05), 0.07), by=-0.003, rough=0.04, blend=0.02))
    for y, z in ((-0.066, 0.094), (-0.086, 0.081), (-0.106, 0.071)):                              # creased where the toes bend
        j = rnd.uniform(-0.006, 0.006)
        upper.append(PD.raise_(PD.limb([P(-0.034 * w, (y + j) * k, z - 0.012), P(0, (y - 0.005) * k, z), P(0.034 * w, (y - j) * k, z - 0.012)], 0.008), by=-0.005, blend=0.007))
    m, r = mid(top), rad(top)
    wav = lambda q: -0.008 * math.sin(math.radians(q) * 3 + s) - 0.012 * math.sin(math.radians(q))    # noqa: E731  (cut higher in front)
    upper.append(PD.group([FM.ring(-0.016, r + 0.004, r + 0.004, 0.05, 0.014, n=18, wave=wav), FM.ring(-0.04, r + 0.0075, r + 0.0075, 0.012, 0.014, n=18, wave=wav, blend=0.002)], at=m, blend=0.002))
    sole = [PD.limb([P(0, 0.034 * k, 0.012), P(0, -0.05 * k, 0.012), P(s * 0.004, -0.13 * k, 0.012), P(s * 0.002, -0.2 * k, 0.014)],
                    [(0.092 * w, 0.089 * k, 0.024), (0.086 * w, 0.09, 0.024), (0.106 * w, 0.09, 0.024), (0.076 * w, 0.066, 0.024)]),
            PD.limb([P(0, 0.032 * k, 0.027), P(0, -0.05 * k, 0.026), P(s * 0.004, -0.13 * k, 0.025), P(s * 0.002, -0.199 * k, 0.025)],
                    [(0.098 * w, 0.095 * k, 0.008), (0.093 * w, 0.09, 0.008), (0.112 * w, 0.09, 0.008), (0.082 * w, 0.072, 0.008)], blend=0.0015)]
    straps, bk = [], []
    for z_, tl in ((0.19, 0.012), (0.285, -0.014)):
        z = z_ * hf + 0.01
        m = mid(z)
        r = rad(z) + 0.005
        straps.append(PD.group([FM.ring(0.0, r, r, 0.024, 0.011, n=16, wave=lambda q, tl=tl: tl * math.cos(math.radians(q))),
                                PD.limb([(r * math.cos(q) * 1.03, r * math.sin(q) * 1.03, tl * math.cos(q) - 0.012 * j) for j, q in enumerate([math.radians(-90 + s * a) for a in (30, 50, 68)])], (0.01, 0.01, 0.02), blend=0.001)],
                               at=m, blend=0.001))
        q = math.radians(-90 + s * 22)
        bk.append((m + Vector(((r + 0.008) * math.cos(q), (r + 0.008) * math.sin(q), tl * math.cos(q))), s * 22.0))
    straps.append(PD.limb([P(-0.044 * w, -0.045 * k, 0.055), P(-0.03 * w, -0.058 * k, 0.098), P(0.0, -0.062 * k, 0.108), P(0.03 * w, -0.058 * k, 0.098), P(0.044 * w, -0.045 * k, 0.055)], (0.013, 0.022, 0.013)))
    mud = []                                                                                       # caked round the welt
    for i in range(26):
        q = TAU * i / 26 + rnd.uniform(-0.1, 0.1)
        y = -0.085 * k + 0.13 * k * math.cos(q)
        x = (0.05 if y < -0.06 * k else 0.043) * w * math.sin(q) * (1.0 if abs(math.cos(q)) < 0.93 else 0.8)
        d = rnd.uniform(0.009, 0.017)
        mud.append(PD.ball(P(x, y, rnd.uniform(0.012, 0.028)), (d * 1.5, d * 1.3, d * rnd.uniform(0.7, 1.5)), blend=0.005))
    return upper, sole, straps, bk, mud


# ------------------------------------------------------------------------------------------------ the girdle book
def book(w=0.104, h=0.138, t=0.044, tail=0.12, seed=0):
    """A girdle book hanging head down, in its own frame (its front board toward -Y, its spine at -X): boards in a loose
    leather jacket whose tail runs up into a knot, the pages swollen between them, gilt corners, a boss and two clasps.
    Returns (leather, pages, gilt); the knot stands `tail` over the book's middle top."""
    a, b, c = w / 2, h / 2, t / 2
    hide, leaf, gilt = [], [], []
    for y in (-c, c):
        hide.append(PD.slab([(-a, -b), (a, -b), (a, b), (-a, b)], 0.012, on='xz', corner=0.008, round=0.006, at=(0, y, 0)))
    hide.append(PD.limb([(-a + 0.002, 0, -b + 0.006), (-a - 0.003, 0, 0), (-a + 0.002, 0, b - 0.006)], (0.018, t + 0.008, 0.016), blend=0.003))
    for z in (-0.6, -0.2, 0.2, 0.6):                      # the cords under the spine
        hide.append(PD.limb([(-a + 0.012, -c - 0.006, z * b), (-a - 0.011, -c * 0.5, z * b), (-a - 0.0145, 0, z * b), (-a - 0.011, c * 0.5, z * b), (-a + 0.012, c + 0.006, z * b)], 0.0095, blend=0.003))
    f = -c - 0.006                                        # the board's face: a tooled frame, scuffed
    fr = [(-a * 0.7, f, -b * 0.76), (a * 0.72, f, -b * 0.76), (a * 0.72, f, b * 0.76), (-a * 0.7, f, b * 0.76), (-a * 0.7, f, -b * 0.76)]
    hide += [PD.limb([p, q], 0.0062, blend=0.002) for p, q in zip(fr, fr[1:])]
    hide.append(PD.raise_(PD.ball((0.01, f, -0.02), 0.07), by=-0.003, rough=0.018, blend=0.02))
    g = []                                                # the jacket's skirt gathered up to the knot
    for i in range(9):
        q = TAU * i / 9
        x, y = a * 0.92 * math.cos(q), c * 1.05 * math.sin(q)
        g.append(PD.limb([(x, y, b - 0.012), (x * 0.72, y * 0.8, b + tail * 0.3), (x * 0.2, y * 0.3, b + tail * 0.72), (0.004 * math.cos(q), 0.004 * math.sin(q), b + tail)], [0.021, 0.018, 0.013, 0.012], blend=0.005))
    hide.append(PD.group(g))
    k = b + tail
    hide += [PD.limb([(-0.02, 0, k - 0.004), (0, -0.018, k + 0.004), (0.02, 0, k + 0.01), (0, 0.018, k + 0.004), (-0.02, 0, k - 0.004)], 0.017, blend=0.002),
             PD.limb([(-0.013, -0.014, k + 0.016), (0.002, -0.021, k + 0.002), (0.015, -0.012, k - 0.012)], 0.015, blend=0.0015), PD.ball((0, 0, k + 0.014), 0.03, blend=0.003)]
    leaf.append(PD.slab([(-a + 0.004, -b + 0.007), (a - 0.006, -b + 0.007), (a - 0.006, b - 0.007), (-a + 0.004, b - 0.007)], t - 0.01, on='xz', corner=0.003, round=0.003))
    for j in range(5):                                    # its gatherings
        y = (-0.5 + (j + 0.5) / 5) * (t - 0.012)
        leaf.append(PD.limb([(a - 0.0065, y, -b + 0.01), (a - 0.0045, y, 0), (a - 0.0065, y, b - 0.01)], (0.007, 0.0072, 0.007), blend=0.001))
        leaf.append(PD.limb([(-a + 0.01, y, b - 0.0075), (a - 0.01, y, b - 0.0075)], (0.007, 0.0072, 0.007), blend=0.001))
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        gilt.append(PD.slab([(x * (a + 0.001), z * (b + 0.001)), (x * (a - 0.03), z * (b + 0.001)), (x * (a - 0.02), z * (b - 0.02)), (x * (a + 0.001), z * (b - 0.03))][::(1 if x * z > 0 else -1)], 0.0085, on='xz', corner=0.002, round=0.003, at=(0, f - 0.0005, 0)))
        gilt.append(PD.ball((x * (a - 0.0105), f - 0.005, z * (b - 0.0105)), (0.0135, 0.01, 0.0135), blend=0.0015))
    gilt += [PD.ball((0.003, f - 0.002, 0), (0.03, 0.013, 0.03)), PD.limb([(0.003 + 0.021 * math.cos(TAU * i / 12), f, 0.021 * math.sin(TAU * i / 12)) for i in range(12)] + [(0.024, f, 0)], 0.0068, blend=0.001)]
    for z in (-0.45, 0.45):                               # clasps over the fore-edge
        gilt.append(PD.limb([(a - 0.024, f - 0.002, z * b), (a + 0.001, f - 0.001, z * b), (a + 0.0045, -c * 0.55, z * b), (a + 0.0045, c * 0.55, z * b), (a, c + 0.006, z * b)], (0.0075, 0.0075, 0.015)))
    return hide, leaf, gilt


# ------------------------------------------------------------------------------------------------ the chirurgeon's satchel
def satchel(w=0.21, h=0.175, d=0.078, seed=0):
    """A chirurgeon's satchel in its own frame (its flap toward -Y): swollen sides, a heavy flap held by two straps, a
    gusset, a stitched edge, rolls of linen standing out of its mouth. Returns (leather, straps, linen, [buckles])."""
    a, b, c = w / 2, h / 2, d / 2
    rnd = random.Random(seed)
    hide = [PD.slab([(-a * 0.95, -b), (a * 0.95, -b), (a * 1.02, b * 0.2), (a * 0.94, b), (-a * 0.94, b), (-a * 1.02, b * 0.2)], d, on='xz', corner=0.016, round=d * 0.3),
            PD.ball((0.01, -c * 0.25, -b * 0.3), (w * 0.84, d * 1.02, h * 0.66), blend=0.02)]
    edge = [(-a * 0.92, 0, b * 0.8), (-a * 1.0, 0, b * 0.1), (-a * 0.93, 0, -b * 0.88), (0, 0, -b * 1.01), (a * 0.93, 0, -b * 0.88), (a * 1.0, 0, b * 0.1), (a * 0.92, 0, b * 0.8)]
    hide += [PD.limb([(x, y, z) for x, _, z in edge], 0.01, blend=0.003) for y in (-c * 0.42, c * 0.5)]
    f = -c - 0.003
    flap = [PD.limb([(x, c * 0.55, b * 0.92), (x, -c * 0.1, b * 1.06), (x, f * 0.92, b * 0.78), (x * 1.0, f - 0.006, b * 0.25), (x * 0.99, f - 0.007, -b * (0.32 - 0.12 * (abs(x) / a) ** 2) + rnd.uniform(-0.002, 0.002))],
                    [(w / 13 * 2.0, 0.012, 0.012)] * 5, blend=0.004) for x in [(-0.5 + i / 13) * w * 1.02 for i in range(14)]]
    hem = [(x, f - 0.008, -b * (0.3 - 0.12 * (abs(x) / a) ** 2)) for x in [(-0.5 + i / 8) * w * 1.02 for i in range(9)]]
    flap.append(PD.limb(hem, 0.0115, blend=0.002))
    flap.append(PD.raise_(PD.ball((-0.03, f - 0.006, b * 0.2), 0.09), by=-0.005, rough=0.026, blend=0.03))
    hide.append(PD.group(flap, blend=0.0015))
    straps, bk = [], []
    for x in (-a * 0.52, a * 0.5):
        P = [(x, f * 0.95, b * 0.84), (x, f - 0.012, b * 0.25), (x, f - 0.0135, -b * 0.18), (x + 0.002, f - 0.008, -b * 0.52), (x + 0.004, f - 0.004, -b * 0.8)]
        straps.append(band(P, [(0, -1, 0.5), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, -0.2)], w=0.024, t=0.0095))
        bk.append(buckle(0.032, 0.036, 0.008, at=(x, f - 0.02, -b * 0.22), turn=(0, 90, 0)))
    linen = []
    for x, r, L, tl in ((-0.055, 0.024, 0.075, -8), (-0.004, 0.028, 0.09, 4), (0.05, 0.022, 0.07, 10)):
        g = [PD.limb([(0, 0, -L * 0.6), (0, 0, L * 0.4)], (2 * r, 2 * r, 0.02))]
        sp = [((r - 0.0022 * i) * math.cos(i * 0.9) * 0.9, (r - 0.0022 * i) * math.sin(i * 0.9) * 0.9, L * 0.4 + 0.008) for i in range(11)]
        g += [PD.raise_(PD.limb(sp, (0.0045, 0.0045, 0.02)), by=-0.004, blend=0.003), FM.ring(L * 0.12, r, r, 0.007, 0.006, n=12)]
        linen.append(PD.group(g, at=(x, c * 0.2, b * 0.98), turn=(12, tl, 0), blend=0.002))
    return hide, straps, linen, bk


# ------------------------------------------------------------------------------------------------ the chapel lantern
def lantern(r=0.056, h=0.155):
    """A chapel lantern hung from the origin (the top of its ring): a six-sided cage of iron, each light barred with a
    cross, a ribbed cap pierced for the smoke, a rimmed foot on three balls. Returns (iron, panes, the flame's place)."""
    top = -0.088
    base = top - h
    C = [Vector((r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k)), 0.0)) for k in range(6)]

    def hexagon(z, g, d):
        return [PD.limb([C[k] * g + Vector((0, 0, z)), C[(k + 1) % 6] * g + Vector((0, 0, z))], d) for k in range(6)]
    iron = [PD.limb([(0.024 * math.sin(TAU * i / 16), 0.0, -0.022 + 0.026 * math.cos(TAU * i / 16)) for i in range(16)] + [(0.0, 0.0, 0.004)], 0.0092),
            PD.limb([(0, 0, -0.047), (0, 0, -0.062)], [0.014, 0.018]), PD.ball((0, 0, -0.058), (0.024, 0.024, 0.014))]
    cap = [PD.limb([(0, 0, -0.06), (0, 0, -0.068), (0, 0, -0.078), (0, 0, top + 0.002)], [(0.03, 0.03, 0.012), (0.066, 0.066, 0.012), (0.096, 0.096, 0.012), (2.14 * r, 2.14 * r, 0.012)])]
    for k in range(6):
        c = C[k]
        cap.append(PD.limb([c * 1.08 + Vector((0, 0, top + 0.003)), c * 0.84 + Vector((0, 0, -0.074)), c * 0.5 + Vector((0, 0, -0.0615)), c * 0.12 + Vector((0, 0, -0.053))], [0.0105, 0.0095, 0.009, 0.009], blend=0.002))
        m, e = (C[k] + C[(k + 1) % 6]) / 2, (C[(k + 1) % 6] - C[k]) / 2
        for u, w in ((-0.36, 0.86), (0.0, 0.66), (0.36, 0.86)):
            p = m * w + e * u
            cap.append(PD.cut(PD.limb([p + Vector((0, 0, -0.03)), p + Vector((0, 0, -0.09))], 0.0072), blend=0.0008))
    iron.append(PD.group(cap, blend=0.002))
    iron += hexagon(top - 0.001, 1.1, (0.013, 0.013, 0.013)) + hexagon(top - 0.012, 1.02, 0.009)
    iron += hexagon(base + 0.01, 1.02, 0.009) + hexagon(base - 0.002, 1.12, 0.0135)
    iron.append(PD.slab([(c.x * 1.08, c.y * 1.08) for c in C], 0.014, on='xy', at=(0, 0, base - 0.007)))
    for k in range(6):
        iron.append(PD.limb([C[k] * 1.03 + Vector((0, 0, base)), C[k] * 1.03 + Vector((0, 0, top))], 0.0098))
        iron.append(PD.ball(C[k] * 1.13 + Vector((0, 0, base - 0.003)), 0.0155, blend=0.001))
        m = (C[k] + C[(k + 1) % 6]) / 2 * 1.045
        e = (C[(k + 1) % 6] - C[k]) / 2
        iron.append(PD.limb([m + Vector((0, 0, base)), m + Vector((0, 0, top))], 0.0062))
        iron.append(PD.limb([m - e + Vector((0, 0, base + h * 0.64)), m + e + Vector((0, 0, base + h * 0.64))], 0.0062))
    for k in range(3):
        a = math.radians(30 + 120 * k)
        iron.append(PD.ball((0.042 * math.cos(a), 0.042 * math.sin(a), base - 0.02), 0.018, blend=0.002))
    iron.append(PD.raise_(PD.ball((0.03, -0.05, base + 0.03), 0.05), by=0.002, rough=0.012, blend=0.01))
    panes = [PD.slab([(c.x * 0.965, c.y * 0.965) for c in C], h - 0.004, on='xy', at=(0, 0, (top + base) / 2))]
    return iron, panes, Vector((0, 0, base + h * 0.4))


def horn(name, at, hot, warm, dim, reach=0.085, strength=1.35):
    """Horn lit from within: brightest over the flame at `at` (the figure's space), sinking to amber at the frame."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    sub = N.new('ShaderNodeVectorMath')
    sub.operation = 'SUBTRACT'
    sub.inputs[1].default_value = tuple(at)
    L.new(tc.outputs['Object'], sub.inputs[0])
    sc = N.new('ShaderNodeVectorMath')
    sc.operation = 'MULTIPLY'
    sc.inputs[1].default_value = (1.0, 1.0, 0.72)
    L.new(sub.outputs[0], sc.inputs[0])
    ln = N.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    L.new(sc.outputs[0], ln.inputs[0])
    nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 38.0
    nz.inputs['Detail'].default_value = 4.0
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = G._maprange(nt, G._math(nt, 'ADD', ln.outputs['Value'], G._math(nt, 'MULTIPLY', G._math(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.03)), 0.046, reach, 0.0, 1.0)
    ramp = N.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*M.hexlin(hot), 1.0)
    e[1].position, e[1].color = 1.0, (*M.hexlin(dim), 1.0)
    e2 = ramp.color_ramp.elements.new(0.42)
    e2.color = (*M.hexlin(warm), 1.0)
    L.new(r, ramp.inputs[0])
    L.new(ramp.outputs[0], b.inputs['Emission Color'])
    L.new(G._maprange(nt, r, 0.0, 1.0, strength, strength * 0.7), b.inputs['Emission Strength'])
    b.inputs['Base Color'].default_value = (*M.hexlin(dim), 1.0)
    b.inputs['Roughness'].default_value = 0.35
    return m


# ------------------------------------------------------------------------------------------------ rank, relics, a dead man's plate
def spaulder(q=1.0, s=1.0):
    """A shoulder's plates in seat()'s frame (Z up out of the shoulder, s: +1 the left): a ridged, dented dome with
    turned edges and three lames under it. Returns (shapes, rivet places)."""
    dome = [PD.ball((0, 0, 0.0), (0.262 * q, 0.272 * q, 0.176 * q)),
            PD.ball((-s * 0.05 * q, -0.08 * q, -0.012 * q), (0.17 * q, 0.13 * q, 0.17 * q), blend=0.03), PD.ball((-s * 0.05 * q, 0.08 * q, -0.012 * q), (0.17 * q, 0.13 * q, 0.17 * q), blend=0.03),
            PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.2, on='xy', at=(0, 0, -0.118 * q)), blend=0.002),
            FM.ring(-0.018 * q, 0.137 * q, 0.137 * q, 0.014, 0.015, blend=0.003)]
    for x, d in ((0.0, 0.016), (-0.05, 0.01), (0.05, 0.01)):       # a keel and two flutes over it
        dome.append(PD.limb([(x * q * 1.2, -0.126 * q, 0.006 * q), (x * q, -0.08 * q, 0.07 * q), (x * q * 0.8, 0.0, 0.092 * q), (x * q, 0.09 * q, 0.064 * q)], d, blend=0.013))
    for k in range(3):
        z, r = (-0.05 - 0.043 * k) * q, (0.133 - 0.008 * k) * q
        dome.append(PD.group([FM.ring(z, r, r, 0.055 * q, 0.013), FM.ring(z - 0.022 * q, r + 0.003, r + 0.003, 0.01, 0.0135, blend=0.002)], blend=0.0015))
    dome += [PD.raise_(PD.ball((s * 0.06 * q, -0.09 * q, 0.05 * q), 0.1 * q), by=-0.006, rough=0.05, blend=0.05),
             PD.raise_(PD.ball((-s * 0.02 * q, -0.115 * q, 0.03 * q), 0.05 * q), by=-0.005, rough=0.04, blend=0.02)]
    rv = [Vector((0.133 * q * math.cos(math.radians(a)), 0.136 * q * math.sin(math.radians(a)), 0.005 * q)) for a in (-165, -128, -90, -52, -15)]
    return dome, rv


def spaulder_skin(sp, R, q, s, p, lift=0.0):
    """Where the line from a spaulder's middle out through p leaves its dome, `lift` off it; p itself if that is outside."""
    v = R.transposed() @ (Vector(p) - Vector(sp))
    n = v.normalized()
    balls = [((0, 0, 0), (0.262, 0.272, 0.176)), ((-s * 0.05, -0.08, -0.012), (0.17, 0.13, 0.17)), ((-s * 0.05, 0.08, -0.012), (0.17, 0.13, 0.17))]
    r = 0.24 * q
    while r > 0.0 and not any(sum(((n[i] * r / q - c[i]) / (d[i] / 2)) ** 2 for i in range(3)) < 1.0 for c, d in balls):
        r -= 0.001
    return Vector(p) if v.length > r + lift else Vector(sp) + R @ (n * (r + lift))


def reliquary(w=0.058, h=0.05, d=0.03):
    """A tarnished house-shaped reliquary, facing -Y, hung from a ring at its ridge: arcaded sides, a pitched roof with a
    ridge comb, a window over what it keeps. Returns (gilt, glass)."""
    a, b = w / 2, h / 2
    gilt = [PD.slab([(-a, -b), (a, -b), (a, b), (-a, b)], d, on='xz', corner=0.002, round=0.003),
            PD.slab([(-a - 0.004, -b - 0.004), (a + 0.004, -b - 0.004), (a + 0.004, -b + 0.003), (-a - 0.004, -b + 0.003)], d + 0.008, on='xz', round=0.003, blend=0.001),
            PD.slab([(-d / 2 - 0.005, b - 0.002), (d / 2 + 0.005, b - 0.002), (0.0, b + 0.026)], w + 0.007, on='yz', corner=0.002, blend=0.001),
            PD.limb([(-a - 0.002, 0, b + 0.025), (a + 0.002, 0, b + 0.025)], 0.0075, blend=0.001), PD.ball((-a - 0.002, 0, b + 0.026), 0.0115), PD.ball((a + 0.002, 0, b + 0.026), 0.0115),
            PD.limb([(0.008 * math.sin(TAU * i / 10), 0, b + 0.036 + 0.008 * math.cos(TAU * i / 10)) for i in range(10)] + [(0, 0, b + 0.044)], 0.005)]
    f = -d / 2
    for x in (-a, -a * 0.36, a * 0.36, a):
        gilt.append(PD.limb([(x * 0.96, f - 0.001, -b + 0.003), (x * 0.96, f - 0.001, b - 0.002)], 0.0065, blend=0.001))
    gilt.append(PD.cut(PD.ball((0, f, 0.0), (0.016, 0.014, 0.03)), blend=0.001))
    gilt.append(PD.raise_(PD.ball((a, f, b), 0.03), by=-0.003, rough=0.01, blend=0.01))
    return gilt, [PD.ball((0, f + 0.002, 0.0), (0.017, 0.011, 0.031))]


def links(points, normals, big=0.02, d=0.0062, every=0.021):
    """A chain of office along a path: flat plaques, each with its boss, and round links between them."""
    P = smooth(points, 0.004)
    s = np.concatenate(([0.0], np.cumsum([(b - a).length for a, b in zip(P, P[1:])])))
    n = max(2, round(s[-1] / every))
    out = []
    for i in range(n + 1):
        u = s[-1] * i / n
        k = min(int(np.searchsorted(s, u)), len(P) - 1)
        t = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        nr = Vector(normals[min(int(len(normals) * i / (n + 1)), len(normals) - 1)])
        nr = (nr - t * nr.dot(t)).normalized()
        R = Matrix((t, -nr, t.cross(-nr))).transposed()
        o = dict(at=tuple(P[k]), turn=tuple(math.degrees(a) for a in R.to_euler('XYZ')))
        if i % 2 == 0:
            q = big / 2
            out.append(PD.group([PD.slab([(-q, 0), (-q * 0.4, -q * 0.85), (q * 0.4, -q * 0.85), (q, 0), (q * 0.4, q * 0.85), (-q * 0.4, q * 0.85)], 0.007, on='xz', corner=0.002, round=0.003),
                                 PD.ball((0, -0.004, 0), (0.0095, 0.007, 0.0095), blend=0.001)], **o))
        else:
            q = every * 0.55
            out.append(PD.group([PD.limb([(q * math.cos(TAU * j / 10), 0, q * 0.62 * math.sin(TAU * j / 10)) for j in range(10)] + [(q, 0, 0)], d)], **o))
    return out


def medallion(r=0.044):
    """The company's roundel as a badge of office, facing -Y: a beaded rim, a ring and a boss."""
    out = [PD.ball((0, 0, 0), (2 * r, 0.014, 2 * r)), PD.limb([(r * math.cos(TAU * i / 20), -0.002, r * math.sin(TAU * i / 20)) for i in range(20)] + [(r, -0.002, 0)], 0.0105, blend=0.001),
           PD.limb([(r * 0.56 * math.cos(TAU * i / 16), -0.007, r * 0.56 * math.sin(TAU * i / 16)) for i in range(16)] + [(r * 0.56, -0.007, 0)], 0.009, blend=0.001),
           PD.ball((0, -0.007, 0), (r * 0.5, 0.012, r * 0.5), blend=0.001), PD.limb([(0, 0, r), (0, 0.002, r + 0.014)], 0.012)]
    return out


# ------------------------------------------------------------------------------------------------ stains
def stain(mat, hems=(), blots=()):
    """Stains worked into a cloth over its own colour, once a material, in the figure's space.
    hems: (z0, z1, wander, colour, most), wet drawn up from the hem: `most` of it at height z0, none by z1, its tide line
    wandering that far; blots: (x, z, half-width, half-height, colour, most), old marks with broken edges."""
    if mat.get('stained'):
        return mat
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    col = b.inputs['Base Color'].links[0].from_socket
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])

    def noise(scale, w):
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.noise_dimensions = '4D'
        for k, x in (('Scale', scale), ('Detail', 8.0), ('Roughness', 0.62), ('W', w)):
            n.inputs[k].default_value = x
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        return G._math(nt, 'SUBTRACT', n.outputs['Fac'], 0.5)

    def paint(col, color, f):
        c = M.hexlin(color)
        return G._mix(nt, 'MIX', col, tuple(G._corrupt(c, 'cloth')) if M.MODE['revenant'] else c, f)
    for i, (z0, z1, wander, color, most) in enumerate(hems):
        z = G._math(nt, 'ADD', sep.outputs['Z'], G._math(nt, 'MULTIPLY', noise(6.0, 3.0 + i * 5.0), wander))
        col = paint(col, color, G._maprange(nt, z, z0, z1, most, 0.0))
    for i, (x, z, rx, rz, color, most) in enumerate(blots):
        dx = G._math(nt, 'DIVIDE', G._math(nt, 'SUBTRACT', sep.outputs['X'], x), rx)
        dz = G._math(nt, 'DIVIDE', G._math(nt, 'SUBTRACT', sep.outputs['Z'], z), rz)
        d = G._math(nt, 'SQRT', G._math(nt, 'ADD', G._math(nt, 'MULTIPLY', dx, dx), G._math(nt, 'MULTIPLY', dz, dz)))
        d = G._math(nt, 'ADD', d, G._math(nt, 'MULTIPLY', noise(21.0, 40.0 + i * 3.0), 2.9))
        col = paint(col, color, G._maprange(nt, d, 0.35, 1.2, most, 0.0))
    nt.links.new(col, b.inputs['Base Color'])
    mat['stained'] = True
    return mat
