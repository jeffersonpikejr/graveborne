"""The Underkingdom Shade's own forms as 3D Builds shapes (gb/pd.py): a close hood drawn back in folds, ragged cloth that hangs from
one shoulder, thin leather cut in panels, quilting sewn in channels, wound shins, soft boots split at the toe, a gloved
hand at ease, flat pouches, a coil of cord, a dented shoulder plate.

Cloth is laid on a drape measured over the body (garb.Drape through forms_ranger.Hang), and what lies on that cloth is
laid on the same surface, so nothing floats. Metres, figure space, unless a function says otherwise. Nothing here is
anything she strikes with, or carries one in: that is a picture (art/weapons).
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from . import face as F
from . import forms as FM
from . import pd as PD
from .forms_acolyte import hood_at, hood_dir
from .forms_ranger import Hang

TAU = 2.0 * math.pi


# ------------------------------------------------------------------------------------------------ cloth and thin leather
class Rag(Hang):
    """Cloth on a drape (forms_ranger.Hang) worn to rags: its hem hangs in tongues, some of them long, some gone."""

    def __init__(self, drape, tongues=0.0, every=13.0, **kw):
        """tongues: how much of its length the gaps between the hem's tongues take; every: degrees from one to the next."""
        super().__init__(drape, **kw)
        self.tongues = tongues
        rnd = random.Random(kw.get('seed', 0) + 77)
        self.cuts, a = [], self.a0 + every * rnd.uniform(0.3, 0.9)
        while a < self.a1 - every * 0.25:
            self.cuts.append((a, every * rnd.uniform(0.18, 0.42), rnd.uniform(0.35, 1.0)))
            a += every * rnd.uniform(0.65, 1.45)

    def tear(self, a):
        k = super().tear(a)
        for c, w, d in self.cuts:
            u = abs(a - c) / w
            if u < 1.0:
                k -= self.tongues * d * (1.0 - u) ** 0.7
        return k

    def swept(self, n, front, a1, thick=0.0115, rows=10, legs=3, over=1.75, jag=0.0, seed=0, blend=0.006, **kw):
        """The cloth between a front edge that swings round as it falls (front(t): its angle t of the way down) and a1:
        columns running with that edge, each in a few overlapping lengths so it can turn with the cloth."""
        rnd = random.Random(seed)
        out = []
        for k in range(n):
            u = k / (n - 1)
            ang = lambda t, u=u: front(t) + (a1 - front(t)) * u           # noqa: E731
            half = lambda t: (a1 - front(t)) / (n - 1) / 2                # noqa: E731
            tb = self.tear(ang(1.0)) - jag * rnd.random() ** 2
            j_ = ((k * 0.618) % 1.0 - 0.5) * 0.7          # where one length laps the next: never in a line
            for g in range(legs):
                ta, tz = tb * max(0.0, g + j_ - 0.15 if g else 0.0) / legs, tb * (g + 1 + (j_ if g < legs - 1 else 0.0)) / legs
                m = max(4, rows // legs + 1)
                tm = (ta + tz) / 2
                e, w = self.at(ang(tm) - half(tm), tm), self.at(ang(tm) + half(tm), tm)
                yaw = math.atan2(w.y - e.y, w.x - e.x)
                c, s = math.cos(yaw), math.sin(yaw)
                pts, ds = [], []
                for j in range(m):
                    t = ta + (tz - ta) * j / (m - 1)
                    p = self.at(ang(t), t)
                    wd = (self.at(ang(t) + half(t), t) - self.at(ang(t) - half(t), t)).length
                    pts.append((p.x * c + p.y * s, -p.x * s + p.y * c, p.z))
                    ds.append((max(wd, thick) * over * (0.7 if g == legs - 1 and j == m - 1 else 1.0), thick, thick))
                out.append(PD.limb(pts, ds, turn=(0.0, 0.0, math.degrees(yaw)), blend=blend))
        return PD.group(out, **kw)


def sheet(h, a0, a1, foot, n=12, t0=0.0, thick=0.0105, lift=0.0, rows=7, rim=0.0125, over=1.75, blend=0.005, **kw):
    """A panel of thin leather lying on a hang between two angles, from t0 down to foot(u) (u 0..1 across it), with a
    turned and stitched edge."""
    out = []
    da = (a1 - a0) / (n - 1)
    for k in range(n):
        a, tb = a0 + da * k, foot(k / (n - 1))
        u, w = h.at(a - da / 2, 0.8 * tb, lift), h.at(a + da / 2, 0.8 * tb, lift)
        yaw = math.atan2(w.y - u.y, w.x - u.x)
        c, s = math.cos(yaw), math.sin(yaw)
        pts, ds = [], []
        for j in range(rows):
            t = t0 + (tb - t0) * j / (rows - 1)
            p = h.at(a, t, lift)
            wd = (h.at(a + da / 2, t, lift) - h.at(a - da / 2, t, lift)).length
            pts.append((p.x * c + p.y * s, -p.x * s + p.y * c, p.z))
            ds.append((max(wd, thick) * over * (0.62 if k in (0, n - 1) else 1.0), thick, thick))
        out.append(PD.limb(pts, ds, turn=(0.0, 0.0, math.degrees(yaw)), blend=blend))
    if rim:
        m = 2 * n
        edge = [h.at(a0, t0 + (foot(0.0) - t0) * j / 5, lift) for j in range(5)]
        edge += [h.at(a0 + (a1 - a0) * k / m, foot(k / m), lift) for k in range(m + 1)]
        edge += [h.at(a1, t0 + (foot(1.0) - t0) * j / 5, lift) for j in range(4, -1, -1)]
        out.append(PD.limb(edge, rim, blend=0.0025))
        q = 4.2 * (1 if a1 > a0 else -1)
        line = [h.at(a0 + q, t0 + (foot(0.0) - t0) * j / 5, lift + thick * 0.42) for j in range(1, 5)]
        line += [h.at(a0 + q + (a1 - a0 - 2 * q) * k / m, foot(k / m) - 0.075, lift + thick * 0.42) for k in range(m + 1)]
        line += [h.at(a1 - q, t0 + (foot(1.0) - t0) * j / 5, lift + thick * 0.42) for j in range(4, 0, -1)]
        out.append(PD.raise_(PD.limb(line, 0.0055), by=-0.0032, blend=0.003))          # the seam sewn just inside it
    return PD.group(out, **kw)


def channels(h, n, thick=0.02, rows=7, seed=0, blend=0.0022, **kw):
    """Quilting sewn in upright channels, hanging on a hang all the way round: fat ribs of wadded cloth, the seams sunk
    between them, a bound hem."""
    rnd = random.Random(seed)
    out = []
    da = 360.0 / n
    for k in range(n):
        a = h.a0 + da * k
        tb = h.tear(a)
        u, w = h.at(a - da / 2, 0.7), h.at(a + da / 2, 0.7)
        yaw = math.atan2(w.y - u.y, w.x - u.x)
        c, s = math.cos(yaw), math.sin(yaw)
        pts, ds = [], []
        for j in range(rows):
            t = tb * j / (rows - 1)
            p = h.at(a, t, rnd.uniform(-0.0012, 0.0012))
            wd = (h.at(a + da / 2, t) - h.at(a - da / 2, t)).length
            pts.append((p.x * c + p.y * s, -p.x * s + p.y * c, p.z))
            ds.append((wd * 1.12, thick * rnd.uniform(0.9, 1.1), thick))
        out.append(PD.limb(pts, ds, turn=(0.0, 0.0, math.degrees(yaw)), blend=blend))
    out.append(h.line(0.985, (thick * 1.02, thick * 1.02, thick * 0.95), hem=True, n=n * 2, blend=0.002))
    return PD.group(out, **kw)


def bundle(points, d, seed=0, strands=3, spread=0.55, blend=0.004, **kw):
    """Cloth gathered into a roll through points: strands of it twisting round one another, slack and uneven."""
    rnd = random.Random(seed)
    P = [Vector(p) for p in points]
    n = len(P)
    D = d if hasattr(d, '__len__') else [d] * n
    out = [PD.limb(P, [x * 0.9 for x in D])]
    for s in range(strands):
        ph = TAU * s / strands + rnd.uniform(-0.4, 0.4)
        pts, ds = [], []
        for k in range(n):
            T = (P[min(k + 1, n - 1)] - P[max(k - 1, 0)]).normalized()
            side = T.cross(Vector((0.0, 0.0, 1.0))).normalized()
            up = side.cross(T)
            q = ph + 2.6 * k / (n - 1) * (1.0 + 0.2 * s) + rnd.uniform(-0.2, 0.2)
            r = D[k] * spread * 0.55
            pts.append(P[k] + side * (r * math.cos(q)) + up * (r * math.sin(q)))
            ds.append(D[k] * rnd.uniform(0.5, 0.68))
        out.append(PD.limb(pts, ds, blend=blend))
    return PD.group(out, blend=blend, **kw)


# ------------------------------------------------------------------------------------------------ the hood (head space)
def hood(thick=0.0092, seed=0):
    """A close black hood in head space, over exactly the room face.hood_inner leaves the hair: thin cloth drawn back
    from the brow in soft folds and gathered at the nape, its doubled brow standing out over the eyes, wound in at the
    neck."""
    rnd = random.Random(seed)

    def shell(g):
        a, b, r = F.HOOD_BEAK
        c, e, ra, rb = F.HOOD_PEAK
        n0, n1, rn = F.HOOD_NECK
        return [PD.ball(F.HOOD_C, tuple(2.0 * (x + g) for x in F.HOOD_R), turn=(F.HOOD_TILT, 0.0, 0.0)),
                PD.limb([a, b], 2.0 * (r + g), blend=0.018), PD.limb([c, e], [2.0 * (ra + g), 2.0 * (rb + g)], blend=0.035),
                PD.limb([n0, n1], 2.0 * (rn + g), blend=0.045)]
    out = shell(thick)

    # its seam, over the crown to the nape
    out.append(PD.limb([hood_dir((0.0, -math.cos(q), math.sin(q)), thick - 0.001) for q in (0.3, 0.6, 0.95, 1.4, 1.9, 2.4)], [0.007, 0.0095, 0.0095, 0.009, 0.009, 0.006], blend=0.006))
    # broad soft folds drawn back from the brow, over the ears, to where it is gathered at the nape
    for s in (-1.0, 1.0):
        for P, d in ((((17.0, 0.052), (42.0, 0.093), (86.0, 0.098), (128.0, 0.062), (152.0, 0.0)), 0.021),
                     (((31.0, 0.028), (58.0, 0.055), (92.0, 0.05), (128.0, 0.008), (152.0, -0.055)), 0.024),
                     (((47.0, -0.008), (68.0, 0.012), (98.0, -0.002), (130.0, -0.05), (154.0, -0.105)), 0.023),
                     (((58.0, -0.06), (76.0, -0.045), (102.0, -0.062), (132.0, -0.105), (154.0, -0.15)), 0.022)):
            j, dz = rnd.uniform(-3.5, 3.5), rnd.uniform(-0.006, 0.006)
            K = np.linspace(0.0, 1.0, len(P))
            U = [k / 9.0 for k in range(10)]
            line = [(float(np.interp(u, K, [q[0] for q in P])) + j, float(np.interp(u, K, [q[1] for q in P])) + dz * math.sin(u * math.pi)) for u in U]
            out.append(PD.limb([hood_at(s * th, z, thick - 0.0072) for th, z in line], [d * q for q in (0.4, 0.7, 0.9, 1.0, 1.0, 1.0, 1.0, 0.95, 0.8, 0.55)], blend=0.015))
            under = [hood_at(s * th, z - 0.0145 - 0.001 * math.sin(4.0 * th), thick) for th, z in line[1:-1]]      # and the hollow under each
            out.append(PD.raise_(PD.limb(under, [0.006, 0.009, 0.0105, 0.011, 0.011, 0.0105, 0.009, 0.006]), by=-0.0022, blend=0.01))
    out.append(PD.cut(PD.group(shell(0.001) + [PD.limb([(0.0, 0.02, -0.2), (0.0, 0.02, -0.5)], 0.17)]), blend=0.002))
    out.append(PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.3, on='xy', at=(0.0, 0.0, -0.36))))
    # the opening, framed by the hood's own edge
    zs = (-0.42, -0.165, -0.13, -0.08, -0.025, 0.0, 0.008, 0.013)
    ang = np.interp(zs, *F.HOOD_OPEN)
    right = [hood_at(-t, z, thick * 0.5) for t, z in zip(ang, zs)]
    left = [Vector((-p.x, p.y, p.z)) for p in reversed(right)]
    out.append(PD.cut(PD.slab([(p.x, p.z) for p in right] + [(p.x, p.z) for p in left], 0.4, on='xz', corner=0.006, at=(0.0, -0.21, 0.0)), blend=0.003))
    edge = [Vector((right[1].x, right[1].y + 0.012, -0.25))] + right[1:] + [hood_at(0.0, 0.0165, thick * 0.5)] + left[:-1] + [Vector((left[-2].x, left[-2].y + 0.012, -0.25))]
    edge = [p + Vector((0.0, rnd.uniform(-0.0015, 0.0015), rnd.uniform(-0.002, 0.002))) for p in edge]
    out.append(PD.limb(edge, [0.0135 + rnd.uniform(-0.0015, 0.002) for _ in edge], blend=0.004))
    # the brow: the cloth doubled back on itself, standing out over the eyes and coming down slack at the temples
    fill = [hood_at(th, z, thick * 0.55) for th, z in ((-55.0, -0.085), (-49.0, -0.042), (-40.0, -0.008), (-26.0, 0.016), (0.0, 0.03), (24.0, 0.017), (39.0, -0.006), (48.0, -0.039), (55.0, -0.08))]
    out.append(PD.limb(fill, 0.0175, blend=0.012))
    brow = [hood_at(th, z, thick * 0.75) + Vector((0.0, -f_, 0.0)) for th, z, f_ in (
        (-56.0, -0.13, 0.0), (-52.5, -0.085, 0.0), (-46.5, -0.041, 0.0), (-35.5, -0.006, 0.001), (-19.0, 0.0185, 0.004), (-2.0, 0.0275, 0.007),
        (15.0, 0.0215, 0.005), (32.0, -0.001, 0.002), (44.5, -0.035, 0.0), (52.0, -0.08, 0.0), (56.0, -0.125, 0.0))]
    out.append(PD.limb(brow, [0.012, 0.015, 0.017, 0.018, 0.0185, 0.019, 0.0185, 0.018, 0.017, 0.015, 0.012], blend=0.011))
    for th, z in ((-48.0, -0.07), (53.0, -0.1)):                                    # nicks in the edge
        p = hood_at(th, z, thick * 0.5)
        out.append(PD.cut(PD.ball(p + Vector((0.0, -0.006, 0.0)), (0.011, 0.02, 0.008)), blend=0.004))
    return out


# ------------------------------------------------------------------------------------------------ the gloved hand at ease
def easy_hand(size=1.0, thumb=1.0, d=0.0215):
    """A close-gloved hand hanging empty, in hand_frame's axes (the palm toward -Y): the fingers together, half closed,
    each a little more than the last, the thumb beside them; a seam down each finger's back, a strap at the wrist."""
    s, T = size, thumb
    out = [PD.ball((0.0, 0.004 * s, 0.05 * s), (0.088 * s, 0.041 * s, 0.108 * s)),
           PD.ball((0.024 * s * T, -0.009 * s, 0.036 * s), (0.036 * s, 0.032 * s, 0.062 * s), blend=0.01),
           PD.limb([(0, 0, -0.05 * s), (0, 0.001 * s, -0.005 * s), (0, 0.002 * s, 0.03 * s)], [(0.066 * s, 0.056 * s, 0.02 * s), (0.056 * s, 0.043 * s, 0.03 * s), (0.072 * s, 0.04 * s, 0.03 * s)]),
           FM.ring(-0.05 * s, 0.0345 * s, 0.0295 * s, 0.01, 0.0115, blend=0.002), FM.ring(-0.01 * s, 0.031 * s, 0.0245 * s, 0.015 * s, 0.0085, blend=0.0015)]
    for k, (x, L, c) in enumerate(((-0.0325, 0.062, 1.5), (-0.0115, 0.077, 1.3), (0.0105, 0.081, 1.1), (0.0315, 0.072, 0.85))):
        b = Vector((x * T, 0.005, 0.09))
        P = [b, b + Vector((0.0, -0.007 * c, L * 0.42)), b + Vector((-0.002 * T, -0.028 * c, L * 0.72)), b + Vector((-0.004 * T, -0.05 * c, L * (0.86 - 0.1 * c)))]
        P = [p * s for p in P]
        out += [PD.limb([P[0], P[1]], [d * 1.05 * s, d * 0.98 * s], blend=0.003), PD.limb([P[1], P[2]], [d * 0.98 * s, d * 0.9 * s], blend=0.0018), PD.limb([P[2], P[3]], [d * 0.9 * s, d * 0.74 * s], blend=0.0018),
                PD.ball(P[0] + Vector((0, 0.006 * s, -0.004 * s)), 0.0245 * s, blend=0.004), PD.ball(P[1] + Vector((0, 0.002 * s, 0)), 0.0225 * s, blend=0.003),
                PD.limb([(x * T * 0.8 * s, 0.0185 * s, 0.045 * s), (x * T * s, 0.0165 * s, 0.085 * s)], 0.0085, blend=0.009)]
    t = [Vector((0.03 * T, -0.002, 0.02)) * s, Vector((0.05 * T, -0.018, 0.05)) * s, Vector((0.05 * T, -0.032, 0.078)) * s, Vector((0.043 * T, -0.043, 0.1)) * s]
    out += [PD.limb([t[0], t[1]], [0.033 * s, 0.026 * s], blend=0.006), PD.limb([t[1], t[2]], [0.0255 * s, 0.0225 * s], blend=0.003), PD.limb([t[2], t[3]], [0.0225 * s, 0.0165 * s], blend=0.002)]
    return out


# ------------------------------------------------------------------------------------------------ soft split boots
def split_boot(ankle, knee, s, fl, fb, hf, r_calf, r_ank, z_top):
    """A soft wrapped boot (s: +1 the left foot): thin hide drawn over the foot like a sock, the great toe parted from the
    rest, a sole of rope and hide bound on under it. Returns (upper, sole, bindings)."""
    an, kn = Vector(ankle), Vector(knee)
    rnd = random.Random(int(s) + 9)
    yaw = math.radians(9.0 * s)
    cy, sy = math.cos(yaw), math.sin(yaw)
    k, w = fl / 0.27, fb / 0.10

    def P(x, y, z):
        """In the foot's own frame: x toward the outer side, y back, from under the ankle."""
        x *= s * w
        y *= k
        return Vector((an.x + x * cy - y * sy, an.y + x * sy + y * cy, z))

    def mid(z):
        u = (z - an.z) / (kn.z - an.z)
        return Vector((an.x + (kn.x - an.x) * u, an.y + (kn.y - an.y) * u, z))
    top = z_top * hf

    def rad(z):
        return float(np.interp((z - an.z) / (kn.z - an.z), (0.0, 0.12, 0.5, 0.8), (r_ank + 0.005, r_ank + 0.007, r_calf + 0.005, r_calf + 0.004)))
    zs = [top, top * 0.72, top * 0.5, 0.115, 0.088]
    up = [PD.limb([mid(z) for z in zs] + [P(0, 0.01, 0.055)], [2 * rad(z) for z in zs] + [(0.078 * w, 0.092 * k, 0.085)]),
          PD.limb([P(0, 0.03, 0.044), P(0.0, -0.045, 0.047), P(0.002, -0.115, 0.034)], [(0.066 * w, 0.07 * k, 0.07), (0.072 * w, 0.085, 0.076), (0.086 * w, 0.075, 0.05)], blend=0.018),
          PD.limb([P(0, -0.025, 0.102), P(0, -0.075, 0.074), P(0.0, -0.12, 0.054)], [0.046, 0.042, 0.032], blend=0.024),
          PD.limb([P(-0.024, -0.112, 0.032), P(-0.028, -0.16, 0.03), P(-0.0275, -0.19, 0.027)], [(0.038 * w, 0.045, 0.044), (0.034 * w, 0.045, 0.038), (0.031 * w, 0.034, 0.031)], blend=0.006),      # the great toe
          PD.limb([P(0.01, -0.108, 0.031), P(0.0115, -0.153, 0.029), P(0.014, -0.187, 0.025)], [(0.07 * w, 0.045, 0.043), (0.067 * w, 0.045, 0.038), (0.057 * w, 0.036, 0.03)], blend=0.006),   # and the rest
          PD.cut(PD.limb([P(-0.0125, -0.215, 0.048), P(-0.012, -0.185, 0.05), P(-0.011, -0.164, 0.06)], [(0.0045, 0.01, 0.075), (0.0035, 0.01, 0.055), (0.0015, 0.006, 0.02)]), blend=0.003)]
    for z, d in ((0.09, 0.013), (0.108, 0.016), (0.13, 0.015), (0.155, 0.012)):              # slack at the ankle
        ph, m, r = rnd.uniform(0, TAU), mid(z), rad(z) - 0.002
        up.append(FM.ring(z, r, r * 1.03, d, d, n=12, wave=lambda q, ph=ph: 0.007 * math.sin(math.radians(q) * 2 + ph), at=(m.x, m.y + 0.002, 0.0), blend=0.006))
    for y, z in ((-0.062, 0.088), (-0.08, 0.076), (-0.098, 0.066)):                          # creased where the toes bend
        j = rnd.uniform(-0.006, 0.006)
        up.append(PD.raise_(PD.limb([P(-0.031, y + j, z - 0.013), P(0, y - 0.005, z), P(0.031, y - j, z - 0.013)], 0.0065), by=-0.004, blend=0.006))
    sole = [PD.limb([P(0, 0.033, 0.0095), P(0, -0.045, 0.0095), P(0.002, -0.12, 0.0095)], [(0.078 * w, 0.078 * k, 0.019), (0.074 * w, 0.085, 0.019), (0.095 * w, 0.075, 0.019)]),
            PD.limb([P(-0.024, -0.12, 0.0095), P(-0.0265, -0.193, 0.0115)], [(0.044 * w, 0.04, 0.019), (0.034 * w, 0.036, 0.018)], blend=0.004),
            PD.limb([P(0.02, -0.12, 0.0095), P(0.027, -0.182, 0.0105)], [(0.058 * w, 0.04, 0.019), (0.045 * w, 0.038, 0.018)], blend=0.004)]
    rim = [P(-0.043, 0.0, 0.017), P(-0.041, -0.05, 0.017), P(-0.048, -0.12, 0.017), P(-0.043, -0.182, 0.018), P(-0.027, -0.2065, 0.018), P(-0.012, -0.184, 0.018), P(-0.004, -0.15, 0.018), P(0.004, -0.178, 0.018), P(0.026, -0.2, 0.018), P(0.048, -0.165, 0.018), P(0.05, -0.115, 0.017), P(0.041, -0.05, 0.017), P(0.043, 0.0, 0.017), P(0.03, 0.055, 0.017), P(0.0, 0.07, 0.017), P(-0.03, 0.055, 0.017)]
    sole.append(PD.limb(rim + [rim[0]], (0.0125, 0.0125, 0.013), blend=0.001))                # the rope sewn round it
    bind = []
    for y0, y1, h, wx in ((-0.05, -0.064, 0.0985, 0.0415), (-0.088, -0.1, 0.08, 0.048), (-0.12, -0.13, 0.0645, 0.05)):   # bound on over the foot
        bind.append(PD.limb([P(-wx - 0.004, y0, 0.016), P(-wx + 0.003, y0 - 0.002, h * 0.62), P(-0.015, (y0 + y1) / 2, h + 0.005), P(0.015, (y0 + y1) / 2, h + 0.005), P(wx - 0.003, y1, h * 0.62), P(wx + 0.004, y1, 0.016)],
                            [(0.01, 0.019, 0.013)] * 6, blend=0.001))
    for sg in (1.0, -1.0):                                                                     # crossed over the ankle, round behind it
        bind.append(PD.limb([P(sg * 0.044, -0.03, 0.017), P(sg * 0.037, -0.042, 0.065), P(0.0, -0.05, 0.119), P(-sg * 0.036, -0.018, 0.124), P(-sg * 0.034, 0.03, 0.128)], [(0.0105, 0.0105, 0.0125)] * 5, blend=0.001))
    m = mid(0.13)
    r = rad(0.13) + 0.0075
    bind.append(FM.ring(0.13, r, r * 1.02, 0.016, 0.0105, n=16, wave=lambda q: 0.003 * math.sin(math.radians(q) * 2), at=(m.x, m.y, 0.0), blend=0.001))
    return up, sole, bind


# ------------------------------------------------------------------------------------------------ small kit
def flat_pouch(at, yaw, w=0.064, h=0.072, d=0.026, seed=0, **kw):
    """A small flat belt pouch: a thin wallet of hide, its flap cut square, folded over and tied with a thong."""
    rnd = random.Random(seed)
    a, b = w / 2, h / 2
    j = rnd.uniform(-0.003, 0.003)
    return PD.group([PD.slab([(-a * 0.94, -b), (a * 0.94, -b), (a, b), (-a, b)], d, on='xz', corner=0.008, round=d * 0.42),
                     PD.slab([(-a * 1.05, -b * 0.18 + j), (a * 1.05, -b * 0.18 - j), (a * 1.04, b * 1.06), (-a * 1.04, b * 1.06)], d * 1.26, on='xz', corner=0.006, round=d * 0.4, blend=0.0012),
                     PD.raise_(PD.limb([(-a * 0.9, -d * 0.63, -b * 0.02), (a * 0.9, -d * 0.63, -b * 0.02)], 0.0045), by=-0.0025, blend=0.0025),
                     PD.limb([(0.0, -d * 0.64, b * 0.4), (0.001, -d * 0.76, -b * 0.1), (0.0, -d * 0.62, -b * 0.42)], (0.0085, 0.0065, 0.0085), blend=0.001),
                     PD.ball((0.0, -d * 0.74, -b * 0.16), (0.014, 0.01, 0.011), blend=0.001),
                     PD.raise_(PD.ball((a * 0.4, -d * 0.6, b * 0.5), 0.035), by=-0.002, rough=0.02, blend=0.012)], **FM.upright(at, yaw), **kw)


def coil(at, yaw, r=0.043, tall=1.28, turns=6, d=0.0078, seed=0, **kw):
    """A coil of thin cord hung from the belt: turns of it lying beside one another, whipped together at the top, its end
    let down."""
    rnd = random.Random(seed)
    out = []
    for k in range(turns):
        rr, off = r * rnd.uniform(0.9, 1.05), 0.0066 * (k - (turns - 1) / 2)
        ph = rnd.uniform(0, TAU)
        loop = [(rr * math.cos(q) * (1.0 + 0.05 * math.sin(3 * q + ph)), off + 0.0028 * math.sin(2 * q + ph), rr * tall * math.sin(q) - 0.004 * k * (math.sin(q) < 0)) for q in [TAU * i / 16 for i in range(16)]]
        out.append(PD.limb(loop + [loop[0]], d, blend=0.0006))
    z = r * tall
    for k in range(5):                          # the whipping
        out.append(PD.limb([(-0.0085 + 0.0042 * k, 0.0, z + 0.008), (-0.0085 + 0.0042 * k, -0.0225, z), (-0.008 + 0.0042 * k, 0.0, z - 0.0085), (-0.0085 + 0.0042 * k, 0.0225, z), (-0.0085 + 0.0042 * k, 0.0, z + 0.008)], 0.0058, blend=0.0006))
    out.append(PD.limb([(0.004, -0.02, z - 0.004), (0.013, -0.026, z - 0.026), (0.01, -0.027, z - 0.062), (0.015, -0.026, z - 0.095)], d * 0.9, blend=0.0006))
    out.append(PD.ball((0.015, -0.026, z - 0.099), (0.011, 0.011, 0.013), blend=0.001))
    return PD.group(out, **FM.upright(at, yaw), **kw)


def toggle(p, n, seed=0):
    """A bone toggle in its loop, lying across a closing edge at p, `n` the way out. Returns (bone, cord)."""
    p, n = Vector(p), Vector(n)
    rnd = random.Random(seed)
    x = Vector((0.0, 0.0, 1.0)).cross(n).normalized()
    z = n.cross(x)
    x = (x + z * rnd.uniform(-0.18, 0.18)).normalized()
    o = p + n * 0.0065
    bone = [PD.limb([o - x * 0.0135, o, o + x * 0.0135], [0.0088, 0.0105, 0.0088])]
    cord = [PD.limb([p + x * 0.027 + n * 0.001, p + x * 0.012 + z * 0.0052 + n * 0.0035, p - x * 0.002 + z * 0.006 + n * 0.0085, p - x * 0.006 + n * 0.0115, p - x * 0.002 - z * 0.006 + n * 0.0085, p + x * 0.012 - z * 0.0052 + n * 0.0035, p + x * 0.027 + n * 0.001], 0.0052),
            PD.limb([p - x * 0.024 + n * 0.001, p - x * 0.008 + n * 0.004, p + n * 0.0125], 0.0052)]
    return bone, cord


def shoulder_plate(q):
    """A dead man's shoulder plate, drawn small and beaten back into shape: a cup with a turned lip and a riveted ridge,
    two lames under it, knocked and split. In its own frame (Z out of the shoulder). Returns (shapes, rivet places)."""
    out = [PD.ball((0, 0, 0), (0.225 * q, 0.24 * q, 0.15 * q)),
           PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.2, on='xy', at=(0, 0, -0.108 * q)), blend=0.002),
           FM.ring(-0.008 * q, 0.1155 * q, 0.1235 * q, 0.012, 0.0135, blend=0.003),
           PD.limb([(0.0, -0.118 * q, 0.004 * q), (0.0, -0.075 * q, 0.06 * q), (0.0, 0.0, 0.077 * q), (0.0, 0.075 * q, 0.06 * q)], 0.0135, blend=0.007),
           PD.raise_(FM.ring(0.011 * q, 0.1165 * q, 0.1245 * q, 0.0045, 0.02), by=-0.003, blend=0.003),
           PD.raise_(PD.ball((-0.06 * q, -0.07 * q, 0.045 * q), 0.085 * q), by=-0.007, blend=0.03),
           PD.raise_(PD.ball((0.05 * q, -0.08 * q, 0.03 * q), 0.06 * q), by=-0.005, blend=0.02),
           PD.raise_(PD.limb([(-0.015 * q, -0.115 * q, 0.035 * q), (-0.085 * q, -0.055 * q, 0.055 * q)], [(0.006, 0.05, 0.03), (0.003, 0.05, 0.03)]), by=-0.005, blend=0.003)]
    riv = [((0.1155 * q + 0.0055) * math.cos(math.radians(a)), (0.1235 * q + 0.0055) * math.sin(math.radians(a)), -0.007 * q) for a in (-165, -128, -90, -52)]
    for k in range(2):
        z, r = (-0.032 - 0.036 * k) * q, (0.1135 - 0.007 * k) * q
        out.append(PD.group([FM.ring(z, r, r * 1.06, 0.05 * q, 0.0125), FM.ring(z - 0.021 * q, r + 0.0032, r * 1.06 + 0.0032, 0.009, 0.013, blend=0.002),
                             PD.raise_(PD.ball((-r * math.cos(0.5 + k), -r * math.sin(0.9 - k * 0.3), z), 0.05), by=-0.0045, blend=0.02)], blend=0.0015))
        riv += [((r + 0.0075) * math.cos(math.radians(a)), (r * 1.06 + 0.0075) * math.sin(math.radians(a)), z + 0.004 * q) for a in (-150, -90)]
    return out, riv


def knee_cop(r, s):
    """A steel knee cop off somebody's harness (r: the knee's radius, s: its outer side), about the knee's middle."""
    return [PD.ball((0, -0.012, 0.0), (2 * r + 0.01, 2 * r + 0.022, 0.118)),
            PD.cut(PD.slab([(-0.3, 0.01), (0.3, 0.01), (0.3, 0.4), (-0.3, 0.4)], 0.6, on='xy')),
            PD.limb([(-r - 0.002, -0.004, 0.012), (-r * 0.72, -r * 0.74, 0.047), (0, -r - 0.006, 0.057), (r * 0.72, -r * 0.74, 0.047), (r + 0.002, -0.004, 0.012)], 0.0105, blend=0.002),
            PD.limb([(-r - 0.002, -0.004, -0.012), (-r * 0.72, -r * 0.74, -0.047), (0, -r - 0.006, -0.057), (r * 0.72, -r * 0.74, -0.047), (r + 0.002, -0.004, -0.012)], 0.0105, blend=0.002),
            PD.ball((s * (r + 0.003), -0.004, 0.0), (0.016, 0.072, 0.082), blend=0.003),
            PD.raise_(PD.ball((-s * 0.02, -r - 0.012, 0.012), 0.05), by=-0.005, blend=0.02),
            PD.raise_(PD.ball((s * 0.024, -r - 0.01, -0.018), 0.036), by=-0.004, blend=0.015)]


def turned(p, n):
    """The at/turn options that lay a group drawn on -Y flat on a surface at p, `n` the way out of it."""
    n = Vector(n).normalized()
    return dict(at=tuple(p), turn=(-math.degrees(math.asin(max(-1.0, min(1.0, n.z)))), 0.0, math.degrees(math.atan2(n.x, -n.y))))


def disc(r, d):
    """The raised rim of a clasp's disc, lying on -Y."""
    return PD.limb([(r * math.cos(q), -0.003, r * math.sin(q)) for q in [TAU * k / 14 for k in range(14)]] + [(r, -0.003, 0.0)], d, blend=0.002)


def rotated(turn):
    """The rotation a group's turn makes (degrees about X, then Y, then Z)."""
    return (Matrix.Rotation(math.radians(turn[2]), 3, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 3, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 3, 'X'))
