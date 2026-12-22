"""The walking dead as 3D Builds shapes: what the Husk is made of, and the Graveguard's ruined plate.

A Dead is a posed body (forms_brigands.Wearer) with the flesh gone off it: ribs, collarbones, a sunk belly, limbs that
are cord and bone, bare feet. Its rags are cloth round a limb or a trunk whose far end is torn to threads (rag_tube, and
Wearer.hang). Below it: the grave-iron the Graveguard wears. Everything returned is a list of shapes in metres for
Sculpt.add(). No weapon is modelled: the fists are closed on nothing.
"""
import math
import random

import numpy as np
from mathutils import Vector

from . import armor as A
from . import forms as FM
from . import forms_brigands as FB
from . import grit as G
from . import pd as PD

TAU = 2.0 * math.pi
BIG = [(-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)]
limb, lerp = FB.limb, FB.lerp

# the flesh gone: offsets on either anchor (body.form). Widths only, so every joint stays where the old figure had it.
GAUNT = {
    'male': dict(tw=[-0.006, -0.012, -0.022, -0.034, -0.034, -0.02, -0.008, -0.004, -0.004, -0.004, 0.0],
                 tf=[0.0, -0.014, -0.026, -0.034, -0.032, -0.018, -0.006, 0.0, 0.0, 0.0, 0.0],
                 tb=[-0.01, -0.012, -0.012, -0.014, -0.014, -0.01, -0.004, 0.0, 0.0, 0.0, 0.0],
                 arm=[-0.014, -0.006, -0.013, -0.004], leg=[-0.012, -0.014, -0.004, -0.014, -0.004], deltoid=-0.012, neck=-0.006, pecs=-0.5, back=-0.5),
    'female': dict(tw=[-0.006, -0.014, -0.02, -0.024, -0.016, -0.01, -0.004, -0.002, -0.002, -0.002, 0.0],
                   tf=[0.0, -0.014, -0.03, -0.036, -0.028, -0.012, -0.004, 0.0, 0.0, 0.0, 0.0],
                   tb=[-0.012, -0.014, -0.012, -0.01, -0.01, -0.006, -0.002, 0.0, 0.0, 0.0, 0.0],
                   arm=[-0.009, -0.003, -0.009, -0.002], leg=[-0.014, -0.014, -0.003, -0.013, -0.003], deltoid=-0.007, neck=-0.003, bust=-0.4,
                   seat=-0.5, hipmass=-0.4),
}


def curve(x, table):
    """A value read off a table of (x, value) pairs, straight between them."""
    return float(np.interp(x, [q[0] for q in table], [q[1] for q in table]))


# ------------------------------------------------------------------------------------------------ rotten cloth
def torn(seed, x0, x1, depth, pitch, slits=0.3):
    """A torn hem as a function of the place along it: how much higher it is there (m, 0 to `depth`). Tongues about
    `pitch` wide hang between the tears, no two of a length; `slits` of the tears run up twice as far."""
    rnd = random.Random(seed * 7 + 3)
    X, Y, x, up = [x0 - pitch], [rnd.random() * depth], x0 - pitch, False
    while x < x1 + pitch:
        x += pitch * rnd.uniform(0.25, 0.8)
        up = not up
        h = rnd.uniform(0.45, 0.8) * (1.9 if rnd.random() < slits else 1.0) if up else rnd.random() ** 1.6 * 0.4
        if up and rnd.random() < 0.5:           # a tear has one steep side
            X.append(x - pitch * 0.06)
            Y.append(rnd.random() * 0.3 * depth)
        X.append(x)
        Y.append(min(h, 1.3) * depth)
    return lambda q: float(np.interp(q, X, Y))


def threads(G, thick=0.0085, closed=False, over=1.6, blend=None):
    """A thin sheet through a grid of points G[k][j] (k across it, j down it; the fall is mostly along Z): a flat ribbon
    down each column, turned to lie along the fold it is part of, so that few of them melt into one folded cloth."""
    n = len(G)
    out = []
    for k in range(n):
        rows = len(G[k])
        a = G[(k - 1) % n] if closed or k > 0 else G[k]
        b = G[(k + 1) % n] if closed or k < n - 1 else G[k]
        span = 2.0 if closed or 0 < k < n - 1 else 1.0
        j = min(rows - 1, int(rows * 0.66))
        t = b[j] - a[j]
        yaw = math.atan2(t.y, t.x)
        c, s = math.cos(-yaw), math.sin(-yaw)
        P, D = [], []
        for j, p in enumerate(G[k]):
            w = max(Vector((b[j].x - a[j].x, b[j].y - a[j].y)).length / span * over, thick)
            e = (0.5, 0.8) if j == rows - 1 else (1.0, 1.0)
            P.append((p.x * c - p.y * s, p.x * s + p.y * c, p.z))
            D.append((max(w * e[0], thick * 0.8), thick * e[1], thick * 1.3))
        out.append(limb(P, D, turn=(0.0, 0.0, math.degrees(yaw)), blend=blend or thick * 0.75))
    return out


def fold_wave(seed, m):
    """An uneven run of folds, `m` of them from 0 to 1, whole at both ends: -1 to 1."""
    rnd = random.Random(seed * 13 + 1)
    a, b, c = (rnd.uniform(0, TAU) for _ in range(3))
    m = max(1, round(m))
    return lambda t: 0.6 * math.cos(TAU * m * t + a) + 0.28 * math.cos(TAU * (m + max(1, m // 3)) * t + b) + 0.12 * math.cos(TAU * (2 * m + 1) * t + c)


def sheet(width, length, folds=3.0, depth=0.012, thick=0.0085, seed=0, tear=0.06, pitch=0.05, slits=0.3, bulge=0.015, flare=1.1, lean=0.0, arc=0.0, pinch=0.0, per=6.0, rents=(), **kw):
    """A hanging rag in FM.cloth's frame (-Y outward, its top edge centred on the origin), thin, folded unevenly, its hem
    torn to tongues. pinch: how far its top is gathered in (0 to 1). rents: (place across it 0 to 1, how far up it runs 0 to
    1, width at the hem) of the big tears."""
    rnd = random.Random(seed)
    n = max(5, int(folds * per) + 1)
    hem, f = torn(seed, 0.0, width, tear, pitch, slits), fold_wave(seed, folds)
    ph = [rnd.uniform(0, TAU) for _ in range(2)]
    G = []
    for k in range(n):
        t = k / (n - 1)
        u = 2 * t - 1
        up = max([hem(t * width)] + [length * h * (1.0 - (abs(t - x0) * width / (w0 / 2)) ** 1.4) for x0, h, w0 in rents if abs(t - x0) * width < w0 / 2])
        L = length - up
        col = []
        for j in range(6):
            v = j / 5.0
            w = width * (1.0 - pinch * (1 - v) ** 2) * (1.0 + (flare - 1.0) * v)
            col.append(Vector((u * w / 2 + lean * v * v + 0.005 * math.sin(ph[0] + 3.0 * v),
                               arc * u * u - bulge * math.sin(math.pi * min(v, 0.62) / 1.24) - f(t) * depth * (0.35 + 0.65 * v) - 0.006 * math.sin(ph[1] + 4.0 * v + 1.5 * u), -L * v)))
        G.append(col)
    return PD.group(threads(G, thick), blend=thick * 0.7, **kw)


def claw(z=1.0, th=1.0, curl=0.62, seed=0):
    """An open dead hand in forms.hand_frame's axes, z its size, th the end of X its thumb is on: long fingers of three
    bones, bent like a dead spider's legs."""
    rnd = random.Random(seed)
    sh = [PD.ball((0.0, 0.003 * z, 0.046 * z), (0.08 * z, 0.03 * z, 0.1 * z)), limb([(0, 0, -0.02 * z), (0, 0.0, 0.02 * z)], (0.05 * z, 0.038 * z, 0.03 * z)),
          PD.raise_(PD.ball((0, -0.02 * z, 0.05 * z), (0.03 * z, 0.03 * z, 0.05 * z)), by=-0.006, blend=0.012)]
    for k, (x, L, sp) in enumerate(((-0.034, 0.84, -0.17), (-0.012, 0.97, -0.05), (0.011, 1.04, 0.05), (0.033, 0.95, 0.17))):
        x, sp = x * th * z, sp * th
        p = Vector((x, 0.004 * z, 0.09 * z))
        sh.append(limb([(x * 0.35, 0.017 * z, 0.004), (x * 0.8, 0.02 * z, 0.05 * z), (x, 0.013 * z, 0.088 * z)], [0.006, 0.008, 0.008], blend=0.004))
        sh.append(PD.ball(tuple(p + Vector((0, 0.004, 0))), 0.0215 * z, blend=0.004))
        ang = curl * (0.35 + rnd.uniform(-0.12, 0.12))
        for j, (ln, d0, d1) in enumerate(((0.05, 0.0155, 0.014), (0.033, 0.0145, 0.013), (0.027, 0.013, 0.0085))):
            v = Vector((math.sin(sp) * math.cos(ang), -math.sin(ang), math.cos(ang)))
            q = p + v * ln * L * z
            sh.append(limb([p, q], [d0 * z, d1 * z], blend=0.0015))
            if j < 2:
                sh.append(PD.ball(tuple(q), (0.0175 - 0.002 * j) * z, blend=0.0015))
            p = q
            ang += curl * (0.75 + rnd.uniform(-0.15, 0.2))
    a, b, c = (0.026 * th * z, -0.004 * z, 0.018 * z), (0.052 * th * z, -0.02 * z, 0.052 * z), (0.054 * th * z, -0.042 * z, 0.086 * z)
    sh += [limb([a, b], [0.027 * z, 0.019 * z], blend=0.005), PD.ball(b, 0.021 * z, blend=0.002), limb([b, c], [0.0165 * z, 0.0105 * z], blend=0.002)]
    return sh


class Dead(FB.Wearer):
    """A posed corpse."""

    def __init__(self, fr, bloat=False):
        super().__init__(fr)
        self.bloat = bloat

    def sec(self, u, c=0.0):
        """The trunk's oval at height u, `c` off the skin: z, half-width, half-depth, its y."""
        w, tf, tb = (float(x) for x in self.fr.torso(u))
        return u * self.hf, w + c, (tf + tb) / 2 + c, (tb - tf) / 2

    def at(self, a, u, c=0.0):
        """A point of the trunk's oval in the upper space, a degrees round from its left (-90: the front)."""
        z, w, d, y = self.sec(u, c)
        q = math.radians(a)
        return Vector((w * math.cos(q), y + d * math.sin(q), z))

    # ------------------------------------------------------------------------------------------ the flesh
    def trunk(self, seed=0):
        """The trunk in the upper space: a rib cage with the skin sunk between its ribs, a belly gone hollow under it, the
        collarbones and the breastbone; or, bloated, a belly blown tight."""
        rnd = random.Random(seed)
        f, hf = self.f, self.hf
        S = f['shoulder']
        us = (0.96, 1.02, 1.08, 1.14, 1.2, 1.27, 1.34, 1.41, 1.455, 1.485)
        sh = [FM.tube([self.sec(u) for u in us], 0.05)]
        dl = f['deltoid']
        tr = 0.02 + 0.012 * f['traps']
        sh += [limb([(s * 0.03, 0.03, 1.525 * hf), (s * S * 0.55, 0.022, 1.492 * hf), (s * (S - 0.012), 0.012, 1.462 * hf)], [2 * tr, 1.75 * tr, 1.6 * tr], blend=0.02) for s in (-1, 1)]
        sh.append(limb([(0, 0.012, 1.44 * hf), (0, 0.004, 1.535 * hf)], [2.2 * f['neck'], 1.96 * f['neck']], blend=0.02))
        sh.append(PD.ball((S + 0.004, 0.0, 1.432 * hf), (1.8 * dl, 1.9 * dl, 2.3 * dl), pair=True, blend=0.022))
        if self.bloat:
            z, w, d, y = self.sec(1.1)
            sh.append(PD.ball((0.0, y - d * 0.42, 1.085 * hf), (1.72 * w, 1.3 * d, 0.3 * hf), blend=0.05))
            if f['bust'] < 0.3:             # his breast gone slack; hers is under the shirt, and is the shirt's
                sh.append(PD.ball((0.066, y - d * 0.52, 1.36 * hf), (0.14, 0.09, 0.11), pair=True, blend=0.05))
            for k in range(8):              # the skin sagging in rolls at the flanks, stretched to creases over the front
                q = 1.0 if k % 2 else -1.0
                u = 1.02 + 0.05 * (k // 2) + rnd.uniform(-0.01, 0.01)
                sh.append(PD.raise_(limb([self.at(-90 + q * a, u + du, 0.03) for a, du in ((50, 0.03), (72, 0.0), (100, 0.012))], [0.016, 0.03, 0.016]), by=-0.012, blend=0.018))
            for q in (-1.0, 1.0):           # the fold under each breast, the hollow over each collarbone
                sh.append(PD.raise_(limb([self.at(-90 + q * a, u, 0.035) for a, u in ((14, 1.315), (30, 1.292), (50, 1.3), (66, 1.34))], [0.012, 0.024, 0.024, 0.012]), by=-0.008, blend=0.024))
                sh.append(limb([self.at(-90 + 8 * q, 1.445, -0.004), (q * S * 0.45, -0.07, 1.468 * hf), (q * S * 0.85, -0.03, 1.476 * hf)], [0.022, 0.02, 0.024], blend=0.01))
            for _ in range(12):             # pits and sores
                a, u, e = -90 + rnd.choice((-1, 1)) * rnd.uniform(18, 75), rnd.uniform(1.27, 1.44), rnd.uniform(0.014, 0.03)
                sh.append(PD.raise_(PD.ball(self.at(a, u, 0.02), (e, 0.09, e * 0.8)), by=-0.007, blend=0.007))
            sh.append(PD.raise_(PD.ball((0, 0, 1.25 * hf), (0.9, 0.9, 0.9)), by=-0.0018, rough=0.03, blend=0.02))
            return [PD.group(sh, blend=0.02, **self.seat('upper'))]
        if f['bust'] > 0.3:                 # withered breasts under the shirt
            sh.append(PD.ball((0.056, -float(self.fr.torso(1.29)[1]) + 0.012, 1.29 * hf), (0.09, 0.07, 0.1), pair=True, blend=0.03))
        else:
            sh.append(PD.ball((0.078, -float(self.fr.torso(1.36)[1]) + 0.024, 1.375 * hf), (0.12, 0.036, 0.06), turn=(0.0, -16.0, 0.0), pair=True, blend=0.02))
        # the belly drawn in under the ribs, and the hollows over the collarbones and in the armpits
        sh += [PD.raise_(PD.ball(self.at(-90, 1.12), (0.2, 0.16, 0.12 * hf)), by=-0.012, blend=0.04),
               PD.raise_(PD.ball((S * 0.5, -0.05, 1.49 * hf), (0.09, 0.06, 0.03)), by=-0.012, blend=0.014), PD.raise_(PD.ball((-S * 0.5, -0.05, 1.49 * hf), (0.09, 0.06, 0.03)), by=-0.012, blend=0.014)]
        ribs, gaps = [], []
        for s in (-1.0, 1.0):
            for k in range(7):
                u0 = 1.45 - 0.042 * k      # where it leaves the spine; it falls as it comes round, and climbs to the breastbone
                end = (-86.0, -84.0, -82.0, -78.0, -66.0, -48.0, -28.0)[k]
                P, ds, G_ = [], [], []
                for j in range(8):
                    t = j / 7.0
                    a = lerp(82.0, end, t)
                    u = u0 - 0.074 * math.sin(math.pi * min(1.0, t * 0.92) * 0.62) + 0.034 * max(0.0, t - 0.75) / 0.25 * (k > 2) + rnd.uniform(-0.002, 0.002)
                    a = a if s > 0 else 180.0 - a
                    P.append(self.at(a, u, 0.004))
                    G_.append(self.at(a, u - 0.021, 0.004))
                    ds.append((0.019 + 0.004 * math.sin(math.pi * t)) * (0.94 + 0.06 * hf))
                ribs.append(limb(P, ds, blend=0.005))
                if k < 6:
                    gaps.append(PD.raise_(limb(G_[1:], [0.015] * 7), by=-0.014, blend=0.007))
        sh += gaps + ribs
        for s in (-1.0, 1.0):               # the arch the last ribs hang from
            sh.append(limb([self.at(-90.0 + s * a, u, 0.0) for a, u in ((6, 1.29), (16, 1.255), (32, 1.215), (52, 1.18))], [0.012, 0.017, 0.016, 0.01], blend=0.01))
        front = -float(self.fr.torso(1.38)[1])
        sh.append(limb([self.at(-90, u, -0.003) for u in (1.43, 1.38, 1.31)], [(0.028, 0.018, 0.02), (0.024, 0.018, 0.03), (0.014, 0.012, 0.014)], blend=0.012))     # the breastbone
        for s in (-1.0, 1.0):               # the collarbones
            sh.append(limb([self.at(-90 + 7 * s, 1.44, -0.002), (s * S * 0.42, front * 0.72 - 0.004, 1.462 * hf), (s * S * 0.78, -0.034, 1.474 * hf), (s * (S + 0.004), -0.008, 1.478 * hf)], [0.022, 0.017, 0.017, 0.024], blend=0.006))
            sh.append(limb([self.at(-90 + 9 * s, 1.445, -0.006), (s * 0.04, front * 0.45, 1.49 * hf), (s * 0.044, 0.0, 1.55 * hf)], [0.013, 0.017, 0.016], blend=0.007))         # the cords of the neck
        for k in range(9):                  # the spine's knuckles, and the shoulder blades standing out like plates
            sh.append(PD.ball(self.at(90, 1.46 - 0.05 * k, 0.004), (0.026, 0.024, 0.03), blend=0.01))
        for s in (-1.0, 1.0):
            sh.append(limb([(s * 0.062, float(self.fr.torso(1.38)[2]) - 0.004, 1.44 * hf), (s * 0.075, float(self.fr.torso(1.34)[2]) + 0.006, 1.36 * hf), (s * 0.095, float(self.fr.torso(1.3)[2]) - 0.004, 1.29 * hf)],
                           [0.03, 0.034, 0.024], blend=0.014))
        sh.append(PD.raise_(PD.ball((0, 0, 1.25 * hf), (0.8, 0.8, 0.9)), by=-0.0022, rough=0.022, blend=0.02))        # shrivelled
        for a, u, d in ((-122, 1.33, 0.03), (-146, 1.27, 0.022), (-58, 1.3, 0.026), (-160, 1.4, 0.024), (-30, 1.36, 0.022), (-104, 1.15, 0.03)):
            a += rnd.uniform(-6, 6)
            sh.append(PD.raise_(PD.ball(self.at(a, u), (d, d, d * 0.8)), by=-0.008, blend=0.007))      # sores rotted to pits
        return [PD.group(sh, blend=0.02, **self.seat('upper'))]

    def arm_flesh(self, side, to=1.0, bare=False, seed=0):
        """An arm of cord and bone in the figure. to: how much of the forearm still has its flesh (the bones run on)."""
        rnd = random.Random(seed + (3 if side == 'l' else 0))
        sh, el, wr = self.arm(side)
        a = self.f['arm']
        s = 1.0 if side == 'l' else -1.0
        dl = self.f['deltoid']
        fat = self.bloat
        u, w = el - sh, wr - el
        L, Lf = u.length, w.length
        out = []
        r0, r1 = a[0], a[1]
        ua = [limb([(0, 0, -0.005), (0, 0, L * 0.4), (0, 0, L)], [1.9 * r0, 1.72 * r0, 1.7 * r1]),
              limb([(0.0, -r0 * 0.5, L * 0.16), (0.004, -r0 * 0.62, L * 0.46), (0, -r0 * 0.3, L * 0.86)], [r0 * 0.7, r0 * 1.0, r0 * 0.42], blend=0.012),      # the biceps, a rope
              limb([(0.006, r0 * 0.5, L * 0.12), (0.0, r0 * 0.62, L * 0.42), (0, r0 * 0.4, L * 0.92)], [r0 * 0.8, r0 * 0.95, r0 * 0.4], blend=0.012)]
        if not fat:
            for q in (1.0, -1.0):           # the groove between them
                ua.append(PD.raise_(limb([(q * r0 * 0.95, 0.0, L * 0.28), (q * r0 * 0.9, 0.0, L * 0.6), (q * r1, 0.0, L * 0.86)], [0.012, 0.016, 0.01]), by=-0.006, blend=0.01))
        out.append(PD.group(ua, blend=0.012, **FM.seat(sh, u)))
        cap = [PD.ball((0, 0, dl * 0.35), (1.66 * dl, 1.76 * dl, 2.9 * dl))]
        if not fat:                         # strung in three cords from the shoulder's point
            cap += [limb([(0.3 * dl * q, -0.5 * dl, -0.55 * dl), (0.62 * dl * q, -0.8 * dl, 0.5 * dl), (0.2 * dl * q, -0.72 * dl, 1.9 * dl)], [0.012, 0.022, 0.01], blend=0.01) for q in (-1.0, 0.1, 1.0)]
        out.append(PD.group(cap, blend=0.02, **FM.seat(sh + Vector((s * 0.008, 0.0, 0.0)), u)))
        if not fat:
            out.append(PD.ball(tuple(sh + Vector((s * 0.012, -0.004, dl * 0.86))), (0.05, 0.05, 0.026), blend=0.012))         # the point of the shoulder
        bis = (u.normalized() - w.normalized()).normalized()
        out.append(PD.group([PD.ball((0, 0, 0), (2 * r1 + 0.006, 2 * r1 + 0.004, 2 * r1 + 0.004)), PD.ball((0, 0, r1 * 0.72), (0.032, 0.036, 0.03), blend=0.01),
                             PD.ball((r1 * 0.86, 0, 0.004), 0.026, pair=True, blend=0.008)], blend=0.008, **FM.seat(el, bis)))
        r2, r3 = a[2], a[3]
        z1 = Lf * to
        fa = []
        if fat:
            fa.append(limb([(0, 0, 0), (0, 0, Lf * 0.3), (0, 0, Lf)], [2 * r1, 2 * r2 + 0.006, 2 * r3 + 0.004]))
        else:
            fa += [limb([(0, 0, 0), (0, -0.002, z1 * 0.24), (0, 0, z1 * 0.62), (0, 0, z1)], [1.8 * r1, 1.86 * r2, 1.35 * r2, 1.55 * r3 if to >= 1.0 else 0.022])]
            if to >= 1.0:
                for q, r_ in ((1.0, 0.021), (-1.0, 0.019)):     # radius and ulna under the skin, a hollow between
                    fa.append(limb([(q * r2 * 0.5, 0.004, Lf * 0.3), (q * r2 * 0.52, 0.003, Lf * 0.66), (q * r3 * 0.62, 0.002, Lf * 0.98)], [r_ * 0.8, r_, r_ * 1.15], blend=0.008))
                for y in (-1.0, 1.0):
                    fa.append(PD.raise_(limb([(0, y * r2 * 0.7, Lf * 0.42), (0, y * r2 * 0.6, Lf * 0.7), (0, y * r3 * 0.8, Lf * 0.94)], [0.01, 0.014, 0.009]), by=-0.006, blend=0.009))
                for x in (-0.012, 0.0, 0.011):                    # tendons
                    fa.append(limb([(x * 0.6, -r2 * 0.72, Lf * 0.5), (x, -r3 * 1.0, Lf * 0.82), (x * 1.1, -r3 * 0.95, Lf * 1.02)], [0.005, 0.0075, 0.007], blend=0.004))
        out.append(PD.group(fa, blend=0.01, **FM.seat(el, w)))
        return out

    def bones(self, side, t0=0.42, t1=1.02):
        """The two bones of a forearm where the flesh has gone, and the shreds of tendon still strung along them."""
        _, el, wr = self.arm(side)
        w = wr - el
        L = w.length
        r2, r3 = self.f['arm'][2], self.f['arm'][3]
        sh = [limb([(r2 * 0.42, 0.0, L * t0), (r2 * 0.66, 0.004, L * 0.62), (r2 * 0.6, 0.002, L * 0.84), (r3 * 0.64, 0.0, L * t1)], [0.019, 0.0175, 0.017, 0.026]),
              limb([(-r2 * 0.42, 0.004, L * t0), (-r2 * 0.6, -0.002, L * 0.64), (-r2 * 0.52, 0.0, L * 0.86), (-r3 * 0.6, 0.0, L * t1)], [0.018, 0.0155, 0.015, 0.023])]
        return [PD.group(sh, blend=0.003, **FM.seat(el, w))]

    def hand_bent(self, side):
        """hand_frame's options for this hand, as body.Frame set it, and which end of X its thumb is on."""
        fr = self.fr
        _, el, wr = self.arm(side)
        hd = (wr - el).normalized()
        th = 1.0 if side == 'r' else -1.0
        if side in fr.grip:
            g = Vector([float(c) for c in fr.grip[side]])
            p = Vector([float(c) for c in fr._palm(side, np.array(hd, np.float32))])
            return FM.hand_frame(wr, hd, g, p), th
        return FM.hand_frame(wr, hd, (0, 0, 1), Vector((1.0 if side == 'r' else -1.0, 0.25, 0.0))), th

    def dead_fist(self, side):
        """A corpse's hand closed on nothing: the bones of its back, its knuckles standing out."""
        seat, th = self.hand_bent(side)
        z = self.hs
        sh = FM.fist(z, th, 0.0225) + [PD.ball((0.0, -0.024 * z, 0.074 * z), (0.074 * z, 0.05 * z, 0.05 * z), blend=0.003)]
        for k in range(4):
            x = (-0.0325 + 0.0215 * k) * z * th
            sh += [limb([(x * 0.4, 0.024 * z, 0.0), (x * 0.8, 0.03 * z, 0.04 * z), (x, 0.026 * z, 0.08 * z)], [0.007, 0.0085, 0.008], blend=0.004),
                   PD.ball((x, 0.02 * z, 0.09 * z), (0.021 * z, 0.022 * z, 0.022 * z), blend=0.003)]
        return [PD.group(sh, blend=0.004, **seat)]

    def dead_hand(self, side, curl=0.62, seed=0):
        """An open hand hanging (claw)."""
        seat, th = self.hand_bent(side)
        return [PD.group(claw(self.hs, th, curl, seed), blend=0.005, **seat)]

    def leg_flesh(self, side, t0=-0.3, bare=False):
        """A leg from above the knee to the ankle: the kneecap and its cords, the shin's edge, the calf shrunk against it.
        bare: the shin gone to the bone (bones of the leg are drawn by shin_bones)."""
        hp, kn, an = (self.J[k + side] for k in ('hp_', 'kn_', 'an_'))
        lg = self.f['leg']
        s = 1.0 if side == 'l' else -1.0
        d, th = an - kn, kn - hp
        L, Lt = d.length, th.length
        l1, l2, l3, l4 = lg[1], lg[2], lg[3], lg[4]
        fat = self.bloat
        up = PD.group([limb([(0, 0, Lt * (1.0 + t0 * 1.6)), (0, 0, Lt * 0.86), (0, 0, Lt)], [2.0 * l1, 1.9 * l2 + 0.012, 1.9 * l2]),
                       *([] if fat else [limb([(x, -l2 * 0.72, Lt * 0.62), (x * 0.8, -l2 * 0.9, Lt * 0.86), (x * 0.5, -l2 * 1.0, Lt * 0.99)], [0.014, 0.016, 0.012], blend=0.008) for x in (-0.03, 0.03)])], blend=0.012, **FM.seat(hp, th))
        sh = [PD.ball((0, 0, 0), (2 * l2, 2 * l2, 2 * l2 + 0.01)), PD.ball((0, -l2 * 0.86, 0.004), (0.054, 0.034, 0.058), blend=0.01)]
        if fat:
            sh += [limb([(0, 0, 0.02), (0, 0.012, L * 0.28), (0, 0.006, L * 0.7), (0, 0.004, L)], [2 * l2, 2.1 * l3, 1.8 * l4 + 0.02, 2 * l4 + 0.008]),
                   *[PD.raise_(FM.ring(L * t, l4 + 0.02, l4 + 0.02, 0.01, 0.05, n=12), by=-0.007, blend=0.014) for t in (0.78, 0.88)]]
        elif not bare:
            sh += [limb([(0, 0, 0.0), (0, 0.004, L * 0.22), (0, 0.003, L * 0.55), (0, 0, L)], [1.75 * l2, 1.72 * l3, 1.42 * l3, 1.8 * l4]),
                   limb([(0, l3 * 0.4, L * 0.06), (s * 0.004, l3 * 0.66, L * 0.26), (0, l3 * 0.46, L * 0.52), (0, l4 * 0.8, L * 0.92)], [0.034, 0.05, 0.03, 0.017], blend=0.014),       # the calf, and its cord to the heel
                   limb([(0, -l2 * 0.9, L * 0.09), (-s * 0.003, -l3 * 0.86, L * 0.3), (-s * 0.002, -l3 * 0.66, L * 0.66), (0, -l4 * 0.8, L * 0.96)], [0.024, 0.0175, 0.016, 0.017], blend=0.007),    # the shin's edge
                   *[PD.raise_(limb([(q * l3 * 0.72, -l3 * 0.42, L * 0.2), (q * l3 * 0.62, -l3 * 0.36, L * 0.5), (q * l4 * 0.8, -l4 * 0.4, L * 0.84)], [0.012, 0.02, 0.01]), by=-0.007, blend=0.012) for q in (-1.0, 1.0)]]
        else:
            sh += [limb([(0, 0.0, 0.0), (0, 0.006, L * 0.16), (0, 0.012, L * 0.26)], [1.7 * l2, 1.5 * l3, 0.024], blend=0.01), limb([(0, 0, L * 0.86), (0, 0, L)], [0.034, 1.8 * l4], blend=0.01),
                   limb([(0, l3 * 0.5, L * 0.2), (0.004, l3 * 0.42, L * 0.5), (0, l4 * 0.8, L * 0.92)], [0.02, 0.011, 0.016], blend=0.008)]
        sh += [PD.ball((l4 * 0.98, 0.004, L - 0.004), (0.028, 0.034, 0.034), blend=0.009), PD.ball((-l4 * 0.98, 0.0, L + 0.004), (0.028, 0.034, 0.034), blend=0.009)]
        return [up, PD.group(sh, blend=0.012, **FM.seat(kn, d))]

    def shin_bones(self, side):
        """Shin and splint bone, bare."""
        kn, an = self.J['kn_' + side], self.J['an_' + side]
        d = an - kn
        L = d.length
        s = 1.0 if side == 'l' else -1.0
        return [PD.group([limb([(0.003, -0.012, L * 0.1), (0.0, -0.016, L * 0.34), (0.0, -0.013, L * 0.66), (0.0, -0.006, L * 0.95)], [0.044, 0.029, 0.026, 0.036]),
                          limb([(-s * 0.026, 0.012, L * 0.12), (-s * 0.027, 0.013, L * 0.5), (-s * 0.022, 0.004, L * 0.94)], [0.018, 0.0125, 0.018])], blend=0.004, **FM.seat(kn, d))]

    def foot(self, side, seed=0):
        """A bare foot on the ground: a heel, the bones of the instep fanning to five splayed toes."""
        rnd = random.Random(seed + (5 if side == 'l' else 0))
        an = self.J['an_' + side]
        s = 1.0 if side == 'l' else -1.0
        fl, fb = self.f['foot']
        k, w = fl / 0.27, fb / 0.10
        l4 = self.f['leg'][4]
        fat = 1.12 if self.bloat else 1.0
        sh = [PD.ball((0, 0.03 * k, 0.031), (0.058 * w * fat, 0.07 * k, 0.064)),
              limb([(0, 0.004, 0.09), (0, -0.022 * k, 0.062), (-s * 0.004, -0.085 * k, 0.04), (-s * 0.002, -0.135 * k, 0.027)],
                   [(1.9 * l4, 2.0 * l4, 0.06), (0.066 * w * fat, 0.07 * k, 0.07), (0.08 * w * fat, 0.07 * k, 0.05), (0.09 * w * fat, 0.05 * k, 0.036)], blend=0.012)]
        xs = [(-0.034, 0.0265, 0.058), (-0.0125, 0.0195, 0.058), (0.0055, 0.0185, 0.05), (0.0225, 0.0175, 0.041), (0.038, 0.017, 0.032)]      # from the great toe out: x, thickness, length
        for i, (x, d, L) in enumerate(xs):
            x = x * s * w
            y0 = -(0.142 - 0.006 * i - 0.0035 * i * i * 0.6) * k
            sp = s * (-0.08 + 0.09 * i) + rnd.uniform(-0.05, 0.05)
            bump = 0.0 if fat > 1 else 1.0
            sh.append(limb([(x * 0.35, -0.03 * k, 0.074), (x * 0.75, -0.09 * k, 0.05), (x, y0, 0.03)], [0.009, 0.0105, 0.012], blend=0.005 + 0.006 * (1 - bump)))
            sh += [limb([(x, y0 + 0.004, 0.02), (x + sp * L * 0.5, y0 - L * 0.55 * k, 0.0215 + 0.003 * bump), (x + sp * L, y0 - L * k, 0.011)], [d * fat, d * 0.96 * fat, d * 0.84 * fat], blend=0.0025),
                   PD.ball((x + sp * L * 0.5, y0 - L * 0.5 * k, 0.024), d * 0.92 * fat, blend=0.002)]
        sh.append(PD.keep(PD.slab(BIG, 0.4, on='xy', at=(0, 0, 0.2)), blend=0.002))
        return [PD.group(sh, blend=0.009, at=(an.x, an.y, 0.0), turn=(0.0, 0.0, 9.0 * s))]

    # ------------------------------------------------------------------------------------------ rags
    def rag_tube(self, a, b, rad, z0, z1, folds=5, thick=0.009, fold=0.007, tear=0.06, pitch=60.0, flare=0.0, seed=0, rows=6, per=5.0):
        """Cloth round a limb from a to b, z0 to z1 along it, its far end torn to tongues. rad(z): the radius it hangs at."""
        n = int(folds * per)
        rip, f = torn(seed, 0.0, 360.0, tear, pitch), fold_wave(seed, folds)
        G = []
        for k in range(n):
            t = k / n
            q = min(1.0, 8.0 * min(t, 1.0 - t))                  # the tear's two ends meet
            end = z1 - (rip(360.0 * t) * q + rip(0.0) * (1 - q))
            col = []
            for j in range(rows):
                v = j / (rows - 1)
                z = lerp(z0, end, v)
                r = rad(z) + flare * v * v + fold * f(t) * (0.35 + 0.65 * v)
                col.append(Vector((r * math.cos(TAU * t), r * math.sin(TAU * t), z)))
            G.append(col)
        return PD.group(threads(G, thick, True), blend=thick * 0.7, **FM.seat(a, b - a))

    def rags(self, a0, a1, z_top, z_hem, clear, space, seed=0, folds=8, per=5.6, rows=9, thick=0.009, fold=0.012, fold0=0.35, tear=0.05, pitch=15.0, slits=0.3, creases=8, top=None, hem=None,
             rest=True, belt=None, collar=None, flare=0.0, oy=0.01, arms=False):
        """Old thin cloth round the trunk from angle a0 to a1 (degrees; closed if they are a turn apart), z_top to z_hem of a
        space: it rests on what stands out above it (rest) and hangs on, `clear` off the skin, in soft uneven folds, dragged
        creases over them, its hem torn to tongues `pitch` degrees wide and `tear` deep. belt=(z, clear): pulled in there.
        collar=(r, spread): never nearer the axis. Returns (shapes in the figure, sampler(a, z, lift))."""
        rnd = random.Random(seed + 71)
        full = a1 - a0 >= 359.0
        n = int(folds * per) + (0 if full else 1)
        ang = np.array([a0 + (a1 - a0) * k / (n if full else n - 1) for k in range(n)], np.float32)
        rip, f = torn(seed, a0, a1, tear, pitch, slits), fold_wave(seed, folds)
        zt = np.array([z_top + (top(float(a)) if top else 0.0) for a in ang], np.float32)
        zh = np.array([z_hem + (hem(float(a)) if hem else 0.0) + rip(float(a)) for a in ang], np.float32)
        zh = np.minimum(zh, zt - 0.05)
        v = np.linspace(0.0, 1.0, rows).astype(np.float32)[:, None]
        Z = zt[None, :] + (zh - zt)[None, :] * v
        A_ = np.radians(ang)
        dirs = np.column_stack((np.cos(A_), np.sin(A_), np.zeros(n))).astype(np.float32)
        O = np.column_stack((np.zeros(rows * n), np.full(rows * n, oy), Z.ravel()))
        R = self.cast(O, np.tile(dirs, (rows, 1)), clear, space, arms).reshape(rows, n)
        if collar:
            R = np.maximum(R, collar[0] + collar[1] * (zt[None, :] - Z))
        if rest:
            R = np.maximum.accumulate(R, axis=0)
        if belt:
            Rb = self.cast(np.column_stack((np.zeros(n), np.full(n, oy), np.full(n, belt[0]))), dirs, belt[1], space, arms)
            w = np.exp(-((Z - belt[0]) / 0.05) ** 2)
            R = R * (1.0 - w) + Rb[None, :] * w
        for _ in range(2):
            if full:
                R = 0.25 * np.roll(R, 1, 1) + 0.5 * R + 0.25 * np.roll(R, -1, 1)
            else:
                R[:, 1:-1] = 0.25 * R[:, :-2] + 0.5 * R[:, 1:-1] + 0.25 * R[:, 2:]
        wave = np.array([f((float(a) - a0) / (a1 - a0)) for a in ang], np.float32)
        R = R + flare * v ** 1.25 + fold * wave[None, :] * (fold0 + (1.0 - fold0) * v)
        G = [[Vector((float(R[j, k] * dirs[k, 0]), oy + float(R[j, k] * dirs[k, 1]), float(Z[j, k]))) for j in range(rows)] for k in range(n)]
        out = [PD.group(threads(G, thick, full), blend=thick * 0.7, **self.seat(space))]

        def at(a, z, lift=0.0):
            aa, RR, ZZ = ang, R, Z
            if full:
                a = (a - ang[0]) % 360.0 + ang[0]
                aa = np.append(ang, ang[0] + 360.0)
                RR, ZZ = np.concatenate((R, R[:, :1]), 1), np.concatenate((Z, Z[:, :1]), 1)
            cr, cz = (np.array([np.interp(a, aa, q) for q in X]) for X in (RR, ZZ))
            r = float(np.interp(-z, -cz, cr)) + thick * 0.5 + lift
            t = math.radians(a)
            p = self.world((math.cos(t) * r, oy + math.sin(t) * r, z), space)
            return p, (self.world((math.cos(t) * (r + 1), oy + math.sin(t) * (r + 1), z), space) - p)
        for _ in range(creases):
            a, z = rnd.uniform(a0 + 6, a1 - 6), lerp(z_top, z_hem, rnd.uniform(0.15, 0.7))
            da, dz = rnd.uniform(9, 22) * rnd.choice((-1, 1)), rnd.uniform(-0.05, 0.05)
            P = [at(min(max(a + da * t, a0 + 2), a1 - 2), min(max(z + dz * t + 0.012 * math.sin(2.5 * t), z_hem + tear + 0.01), z_top - 0.01), -0.004)[0] for t in (-1.0, -0.4, 0.3, 1.0)]
            out.append(limb(P, [0.006, 0.013, 0.012, 0.006], blend=0.01))
        return out, at

    def torn_breeches(self, ends, bag=0.012, seed=0, tear=0.09):
        """Breeches torn off at a height for each leg: ends = {'l': z, 'r': z} (figure space)."""
        rnd = random.Random(seed)
        lg, out = self.f['leg'], []
        sec = []
        for u in (0.86, 0.94, 1.0, 1.05):
            w, tf, tb = (float(c) for c in self.fr.torso(u))
            sec.append((u * self.hf, (max(w, self.fr.hips() - 0.008) if u < 0.98 else w) + 0.007, (tf + tb) / 2 + 0.009, (tb - tf) / 2))
        out.append(PD.group([FM.tube(sec, 0.06)], **self.seat('lower')))
        for side, s in (('l', 1.0), ('r', -1.0)):
            hp, kn, an = (self.J[k + side] for k in ('hp_', 'kn_', 'an_'))
            d = kn - hp
            L = d.length
            r = (lg[0] + bag * 0.6, lg[1] + bag * 1.4, lg[2] + 0.02)

            def rad(z):
                t = z / L
                return lerp(r[0], r[1], t / 0.55) if t < 0.55 else lerp(r[1], r[2], min(1.2, (t - 0.55) / 0.45))
            low = ends[side]
            past = low < kn.z                       # torn below the knee: a second length of cloth down the shin
            zend = L if past else L * (hp.z - low) / max(hp.z - kn.z, 1e-3)
            core = zend - (0.0 if past else 0.09)
            sh = [limb([(0, 0, -0.02), (0, 0, core * 0.4), (0, -0.003, core * 0.75), (0, 0, core)], [2 * rad(0) - 0.006, 2 * rad(core * 0.4) - 0.006, 2 * rad(core * 0.75) - 0.006, 2 * rad(core) - 0.012])]
            for k in range(9):                      # long folds from the hip
                t = math.radians(-180.0 + 40.0 * k + rnd.uniform(-12, 12))
                tw = rnd.uniform(-0.6, 0.6)
                P = []
                for j in range(5):
                    z = core * (0.04 + 0.95 * j / 4)
                    e = rad(z) - 0.003
                    P.append((e * math.cos(t + tw * j / 4), e * math.sin(t + tw * j / 4), z))
                sh.append(limb(P, [0.012, 0.022, 0.026, 0.024, 0.014], blend=0.01))
            for k in range(3):                      # creased across the groin, where the leg swings
                z = 0.05 + 0.034 * k
                ph = rnd.uniform(0, 360)
                sh.append(PD.raise_(FM.ring(z, rad(z), rad(z), 0.012, 0.05, n=12, wave=lambda a_, ph=ph: 0.03 * math.sin(math.radians(a_ + ph))), by=-0.005, blend=0.014))
            if past:
                for k in range(3):              # bunched over the bent knee
                    z = L - 0.05 + 0.034 * k
                    ph = rnd.uniform(0, 360)
                    e = rad(min(z, L)) - 0.001
                    sh.append(FM.ring(z, e, e, 0.022, 0.018, n=12, blend=0.014, wave=lambda a_, ph=ph: 0.017 * math.sin(math.radians(a_ + ph))))
            out.append(PD.group(sh, blend=0.009, **FM.seat(hp, d)))
            if past:
                q = an - kn
                Lq = q.length
                ze = Lq * (kn.z - low) / max(kn.z - an.z, 1e-3)
                out.append(self.rag_tube(kn, an, lambda z: lg[2] + 0.017 - 0.004 * min(1.0, z / max(ze, 1e-3)), 0.0, ze, fold=0.007, tear=tear * 0.8, flare=0.008, seed=seed + 4))
            else:
                out.append(self.rag_tube(hp, kn, lambda z: rad(z) - 0.002, core - 0.05, zend + 0.02, fold=0.006, tear=tear, flare=0.006, seed=seed + 9))
        return out

    def torn_sleeve(self, side, end, grow=0.012, tear=0.07, seed=0):
        """A shirt sleeve hanging loose from the shoulder: to `end` of the upper arm (below 1), or 1 + that much of the forearm."""
        sh, el, wr = self.arm(side)
        a = self.f['arm']
        u, w = el - sh, wr - el
        L, Lf = u.length, w.length
        dl = self.f['deltoid']
        s = 1.0 if side == 'l' else -1.0
        rnd = random.Random(seed + 40)
        R = Vector((0.86 * dl + grow, 0.92 * dl + grow, 1.0 * dl + grow))
        cap = [PD.ball((0, 0, 0), (2 * R.x, 2 * R.y, 2 * R.z))]
        for k in range(7):                          # creases dragged from the shoulder's point
            t = TAU * k / 7 + rnd.uniform(-0.35, 0.35)
            tw = rnd.uniform(-0.6, 0.6)
            P = [(R.x * math.cos(e) * math.cos(t + tw * j), R.y * math.cos(e) * math.sin(t + tw * j), R.z * math.sin(e)) for j, e in ((0.0, 1.05), (0.35, 0.62), (0.7, 0.15), (1.0, -0.4))]
            cap.append(limb(P, [0.007, rnd.uniform(0.013, 0.019), rnd.uniform(0.014, 0.021), 0.008], blend=0.009))
        out = [PD.group(cap, blend=0.012, at=tuple(sh + Vector((s * 0.01, 0.0, -0.004))))]

        def ru(z):
            return lerp(max(a[0], dl * 0.78), a[1], min(1.0, z / L)) + grow + 0.003
        if end <= 1.0:
            out.append(self.rag_tube(sh, el, ru, 0.0, L * end, fold=0.007, tear=tear, flare=0.012, seed=seed))
            return out
        rnd = random.Random(seed)
        core = [limb([(0, 0, 0), (0, 0, L * 0.5), (0, 0, L)], [2 * ru(0) - 0.004, 2 * ru(L * 0.5) - 0.006, 2 * ru(L)])]
        for k in range(7):
            t = TAU * k / 7 + rnd.uniform(-0.3, 0.3)
            tw = rnd.uniform(0.5, 1.1) * s
            P = [((ru(z) - 0.004) * math.cos(t + tw * z / L), (ru(z) - 0.004) * math.sin(t + tw * z / L), z) for z in (L * 0.05, L * 0.3, L * 0.6, L * 0.97)]
            core.append(limb(P, [0.012, 0.022, 0.024, 0.014], blend=0.01))
        for k in range(3):                          # bagged over the crook
            ph = rnd.uniform(0, 360)
            z = L - 0.012 - 0.03 * k
            core.append(FM.ring(z, ru(z) + 0.001, ru(z) + 0.001, 0.022, 0.02, n=14, blend=0.01, wave=lambda q, ph=ph: 0.012 * math.sin(math.radians(q + ph))))
        out.append(PD.group(core, blend=0.007, **FM.seat(sh, u)))
        out.append(PD.ball(tuple(el), 2 * (a[1] + grow) + 0.008, blend=0.012))
        ze = Lf * (end - 1.0)
        out.append(self.rag_tube(el, wr, lambda z: max(a[1], a[2]) + grow + 0.002, 0.0, ze, fold=0.007, tear=tear, flare=0.012, seed=seed + 3))
        return out

    def windings(self, a, b, r0, r1, t0, t1, seed=0, pitch=0.03, gaps=0.2, thick=0.0085, ry=1.0):
        """Grave linen round a limb, slack and slipping: some turns gone, the skin showing where they were."""
        rnd = random.Random(seed)
        L = (b - a).length
        n = max(2, int(round((t1 - t0) * L / pitch)))
        lay = rnd.uniform(-180, 180)
        out = []
        for k in range(n):
            if 0 < k < n - 1 and rnd.random() < gaps:
                continue
            z = L * t0 + pitch * (k + 0.5)
            e = lerp(r0, r1, (z / L - t0) / max(t1 - t0, 1e-3)) + rnd.uniform(0.0, 0.003)
            ph, tl = lay + rnd.uniform(-35, 35), pitch * rnd.uniform(0.3, 0.75)
            wv = (lambda q, ph=ph, tl=tl: tl * math.sin(math.radians(q + ph)))
            h = pitch * rnd.uniform(0.86, 1.12)
            tk = thick * rnd.uniform(0.85, 1.35)
            out += [FM.ring(z, e, e * ry, h, tk, n=14, blend=0.0015, wave=wv), FM.ring(z + h * 0.38, e + 0.0026, (e + 0.0026) * ry, 0.0065, tk * 0.8, n=14, blend=0.002, wave=wv),
                    FM.ring(z - h * 0.12, e + 0.0018, (e + 0.0018) * ry, 0.005, tk * 0.8, n=14, blend=0.004, wave=lambda q, wv=wv: 1.35 * wv(q))]
        return PD.group(out, blend=0.002, **FM.seat(a, b - a))

    # ------------------------------------------------------------------------------------------ the shroud
    def shroud(self, z_hem, lo=18.0, hi=164.0, seed=0, clear=0.03, flare=0.07, fold=0.022, tear=0.16, rents=3, wound='over'):
        """The burial sheet, caught over the hunched shoulders and hanging behind to a hem gone to ribbons; its
        trailing corner is bound in with the linen of the right forearm and falls past the fist, over it or behind it
        (wound: 'over', 'behind' or None). Returns the shapes."""
        rnd = random.Random(seed)
        hf = self.hf
        oy = (self.J['sh_l'].y + self.J['sh_r'].y) / 2.0
        top = float(self.fr.from_upper(np.array((0.0, 0.07, 1.5 * hf), np.float32))[2])
        cuts = []
        sh, at = self.rags(lo, hi, top, z_hem, clear, 'world', seed=seed, folds=7, creases=10, tear=tear, pitch=17.0, oy=oy, rows=11, collar=(0.085, 0.0), flare=flare, fold=fold, fold0=0.2)
        for i in range(rents):              # torn up from the hem, and rotted through
            a = lerp(lo + 8, hi - 8, (i + rnd.uniform(0.2, 0.8)) / rents)
            z0, z1 = z_hem - 0.05, z_hem + rnd.uniform(0.16, 0.34) * hf
            P = [at(a + da, z)[0] for da, z in ((0.0, z0), (rnd.uniform(-3, 3), (z0 + z1) / 2), (rnd.uniform(-4, 4), z1))]
            cuts.append(PD.cut(limb(P, [0.045, 0.02, 0.005]), blend=0.002))
            p, _n = at(lerp(lo + 6, hi - 6, rnd.random()), rnd.uniform(z_hem + 0.2, top - 0.3))
            r = rnd.uniform(0.016, 0.03)
            cuts.append(PD.cut(PD.ball(tuple(p), (r, 0.07, r * rnd.uniform(1.2, 2.0)), turn=(0, rnd.uniform(-40, 40), 0)), blend=0.002))
        out = [PD.group(sh + cuts, blend=0.004)]
        for j, (q, z, d, a0, a1) in enumerate(((self.f['neck'] + 0.066, 1.464, 0.034, 8.0, 172.0),)):       # its slack edge, crumpled behind the neck
            P, ds = [], []
            for k in range(9):
                a = lerp(a0, a1, k / 8.0)
                t = math.radians(a)
                P.append((q * 1.25 * math.cos(t), 0.012 + q * math.sin(t), z * hf + 0.012 * math.sin(t) + 0.006 * math.sin(a * 0.13 + j)))
                e = d * (1.0 + 0.12 * math.sin(a * 0.12 + 2 * j)) * (0.45 if k in (0, 8) else 1.0)
                ds.append((e * 1.3, e * 1.3, e * 0.8))
            out.append(PD.group([limb(P, ds)], blend=0.006, **self.seat('upper')))
        if wound:
            _, el, wr = self.arm('r')
            c = Vector([float(x) for x in self.fr.fist('r')])
            p = wr.lerp(el, 0.42)
            r2 = self.f['arm'][2]
            opt = dict(folds=2.3, depth=0.014, seed=seed + 3, tear=0.09, pitch=0.05, flare=1.12, pinch=0.3)
            if wound == 'over':
                out.append(sheet(0.135, p.z - c.z + 0.2 * hf, bulge=0.034, arc=0.04, lean=-0.012, at=(p.x - 0.008, p.y - r2 * 0.9, p.z), turn=(-5.0, 0.0, -20.0), **opt))
            else:
                out.append(sheet(0.15, p.z - c.z + 0.17 * hf, bulge=-0.012, arc=0.03, lean=-0.02, at=(p.x - 0.012, p.y + r2 * 0.75, p.z + 0.02), turn=(3.0, 0.0, -14.0), **opt))
        return out


# ------------------------------------------------------------------------------------------------ grave iron
VIOLET = '#b98cf0'


def iron(n=1):
    """What the Graveguard was buried in, as Blender materials (look 2 rustier): plate, lames, helm, maille, rivets."""
    r = 0.25 * (n - 1)
    return dict(
        plate=G.steel(f'grave_plate{n}', color='#686b6e', rough=0.48, rust=0.85 + r, blood=0.12, seed=1 + n, edge=1.6, dents=1.0, dirt=0.5, pits=1.5),
        lames=G.steel(f'grave_lames{n}', color='#55575a', rough=0.5, rust=1.0 + r, blood=0.12, seed=2 + n, edge=1.6, dents=0.9, dirt=0.5, pits=1.5),
        helm=G.steel(f'grave_helm{n}', color='#73767a', rough=0.45, rust=0.75 + r, blood=0.05, seed=5 + n, edge=1.7, dents=0.8, dirt=0.45, pits=1.3),
        mail=G.maille('grave_maille', color='#484a4c', rust=0.8),
        rivet=G.steel('grave_rivet', color='#75604c', rough=0.55, rust=1.2, blood=0.0, seed=14, edge=1.2))


def rust_hole(p, w, h, seed=0, deep=0.05):
    """A ragged hole rusted through a plate at p, facing the camera: to be added after the plate it goes through."""
    rnd = random.Random(seed)
    out = [PD.ball(tuple(p), (w * 0.62, deep, h * 0.62))]
    for k in range(7):
        t = TAU * k / 7 + rnd.uniform(-0.35, 0.35)
        e = rnd.uniform(0.24, 0.42)
        r = rnd.uniform(0.2, 0.36) * min(w, h)
        out.append(PD.ball((p[0] + math.cos(t) * w * e, p[1], p[2] + math.sin(t) * h * e), (r, deep, r)))
    return PD.cut(PD.group(out, blend=0.003), blend=0.0015)


def round_rag(rx, ratio, z0, z1, folds=9, per=5.0, thick=0.012, fold=0.012, tear=0.08, pitch=22.0, flare=0.0, seed=0, rows=6):
    """Cloth or maille hanging round the figure's axis from z0 down to z1. rx(z): its half-width, ratio: depth to width."""
    n = int(folds * per)
    rip, f = torn(seed, 0.0, 360.0, tear, pitch), fold_wave(seed, folds)
    Q = []
    for k in range(n):
        t = k / n
        q = min(1.0, 8.0 * min(t, 1.0 - t))
        end = z1 + rip(360.0 * t) * q + rip(0.0) * (1 - q)
        col = []
        for j in range(rows):
            v = j / (rows - 1)
            z = lerp(z0, end, v)
            r = rx(z) + flare * v * v + fold * f(t) * (0.2 + 0.8 * v)
            col.append(Vector((r * math.cos(TAU * t), r * ratio * math.sin(TAU * t), z)))
        Q.append(col)
    return PD.group(threads(Q, thick, True), blend=thick * 0.8)


def limb_rag(a, b, r, z0, z1, seed=0, tear=0.05, folds=5, thick=0.011):
    """A torn sleeve of maille or cloth round the line a to b, of radius r, from z0 to z1 along it."""
    n = folds * 5
    rip, f = torn(seed, 0.0, 360.0, tear, 60.0), fold_wave(seed, folds)
    Q = [[Vector(((r + 0.006 * f(k / n) * v) * math.cos(TAU * k / n), (r + 0.006 * f(k / n) * v) * math.sin(TAU * k / n), lerp(z0, z1 - rip(360.0 * k / n), v))) for v in (0.0, 0.25, 0.5, 0.75, 1.0)] for k in range(n)]
    return PD.group(threads(Q, thick, True), blend=thick * 0.8, **FM.seat(a, b - a))


def pauldron(q, s, n=3, seed=0, hole=False):
    """A ruined pauldron in the shoulder's frame (local Z up out of the shoulder, s the side it is on, q its size): a dome
    with its wings, a guard at the neck, n lames under it. Returns (shapes, rivet points)."""
    dome = [PD.ball((0, 0, 0.0), (0.25 * q, 0.262 * q, 0.172 * q)),
            PD.ball((-s * 0.052 * q, -0.082 * q, -0.012 * q), (0.17 * q, 0.13 * q, 0.17 * q), blend=0.03), PD.ball((-s * 0.052 * q, 0.082 * q, -0.012 * q), (0.17 * q, 0.13 * q, 0.17 * q), blend=0.03),
            PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.2, on='xy', at=(0, 0, -0.118 * q)), blend=0.002),
            FM.ring(-0.02 * q, 0.131 * q, 0.131 * q, 0.013, 0.014, blend=0.003),
            limb([(0, -0.132 * q, 0.012 * q), (0, -0.08 * q, 0.074 * q), (0, 0.0, 0.096 * q), (0, 0.09 * q, 0.068 * q)], 0.018, blend=0.016),
            limb([(-s * 0.055 * q, -0.1 * q, 0.056 * q), (-s * 0.084 * q, -0.038 * q, 0.1 * q), (-s * 0.086 * q, 0.03 * q, 0.104 * q), (-s * 0.06 * q, 0.09 * q, 0.066 * q)], (0.014, 0.03, 0.05), blend=0.006)]
    for k in range(n):
        z, r = (-0.05 - 0.042 * k) * q, (0.13 - 0.007 * k) * q
        wv = (lambda t: -0.01 * math.exp(-((t + 90) / 30.0) ** 2) if t < 180 else 0.0)
        dome.append(PD.group([FM.ring(z, r, r, 0.056 * q, 0.013, wave=wv), FM.ring(z - 0.022 * q, r + 0.003, r + 0.003, 0.009, 0.013, blend=0.002, wave=wv)], blend=0.0015))
    dome += FM.dents([((s * 0.06 * q, -0.09 * q, 0.05 * q), 0.1 * q), ((-s * 0.03 * q, -0.1 * q, 0.03 * q), 0.06 * q)], by=-0.008, rough=0.05, blend=0.035)
    dome.append(PD.raise_(limb([(s * 0.09 * q, -0.08 * q, 0.06 * q), (s * 0.03 * q, -0.12 * q, 0.03 * q), (-s * 0.01 * q, -0.14 * q, -0.01 * q)], [0.006, 0.014, 0.006]), by=-0.007, blend=0.004))
    if hole:
        dome.append(rust_hole((0.03 * q, -0.128 * q, -0.07 * q), 0.05, 0.05, seed + 11, 0.05))
    return dome, [Vector((0.139 * q * math.cos(math.radians(a)), 0.139 * q * math.sin(math.radians(a)), 0.004 * q)) for a in (-140, -90, -40)]


def great_helm(kind='sugarloaf', seed=0):
    """A great helm closed over the whole head, in the head's own space. Returns (plate shapes, darker iron shapes, rivet
    points, the shapes that glow in its eye slit, where the slit's two points of light are)."""
    cy, RX, RY = 0.012, 0.103, 0.1236
    low = [(-0.15, 0.1, 0.12, cy), (-0.09, 0.102, 0.1225, cy), (0.02, 0.103, 0.1236, cy)]
    if kind == 'barrel':
        top = [(0.065, 0.102, 0.122, cy), (0.106, 0.1, 0.12, cy), (0.15, 0.097, 0.117, cy)]
        crown = [PD.cut(PD.slab(BIG, 0.3, on='xy', at=(0, 0, 0.128 + 0.15)), blend=0.006)]
    else:
        top = [(0.065, 0.1, 0.12, cy), (0.106, 0.089, 0.107, cy), (0.142, 0.066, 0.08, cy), (0.165, 0.036, 0.044, cy)]
        crown = []

    def on(a, z, lift=0.0):
        secs = low + top
        rx, ry = (float(np.interp(z, [q[0] for q in secs], [q[i] for q in secs])) for i in (1, 2))
        t = math.radians(a)
        pr = 0.012 * max(0.0, -math.sin(t)) ** 8
        return Vector(((rx + lift + pr) * math.cos(t), cy + (ry + lift + pr) * math.sin(t), z))
    F = -90.0
    pl = [FM.tube(low + top, 0.024), PD.cut(PD.slab(BIG, 0.3, on='xy', at=(0, 0, -0.168 - 0.15)), blend=0.002), *crown,
          limb([on(F, z) for z in ((-0.155, -0.08, 0.0, 0.07, 0.112) if kind == 'barrel' else (-0.155, -0.08, 0.0, 0.07, 0.115, 0.15))], [0.018] * (5 if kind == 'barrel' else 6), blend=0.026)]    # the prow
    pl += [PD.raise_(PD.ball(tuple(on(a, z)), d), by=by, rough=0.05, blend=0.024) for a, z, d, by in ((-38, 0.085, 0.09, -0.008), (-132, -0.07, 0.07, -0.006), (-60, -0.11, 0.05, -0.005), (150, 0.05, 0.1, -0.008))]
    pl += [PD.raise_(limb([on(a, z, 0.002), on((a + b) / 2, (z + w) / 2, 0.002), on(b, w, 0.002)], [0.004, 0.009, 0.004]), by=-0.005, blend=0.003) for (a, z), (b, w) in (((-120, 0.095), (-98, 0.05)), ((-52, -0.03), (-34, -0.075)))]      # hacked
    slit = PD.cut(FM.ring(0.006, RX + 0.004, RY + 0.008, 0.026, 0.036, -160.0, -20.0, n=15, at=(0, cy, 0)), blend=0.0015)
    glow = [FM.ring(0.006, RX - 0.0085, RY - 0.0045, 0.034, 0.01, -162.0, -18.0, n=15, at=(0, cy, 0))]
    dark = [FM.ring(0.027, RX + 0.0005, RY + 0.0035, 0.015, 0.009, -172.0, -8.0, n=17, at=(0, cy, 0), blend=0.002), FM.ring(-0.0145, RX + 0.002, RY + 0.006, 0.014, 0.011, -172.0, -8.0, n=17, at=(0, cy, 0), blend=0.002)]     # the lips of the slit
    dark.append(limb([on(F, z, 0.004) for z in ((-0.13, -0.08, -0.03, 0.005, 0.05, 0.1) if kind == 'barrel' else (-0.13, -0.08, -0.03, 0.005, 0.05, 0.1, 0.14))], [(0.024, 0.011, 0.02)] * (6 if kind == 'barrel' else 7), blend=0.002))      # the bar down its face
    dark.append(FM.ring(-0.158, 0.103, 0.124, 0.017, 0.012, at=(0, cy, 0), wave=lambda a: 0.0))
    if kind == 'barrel':
        dark.append(FM.ring(0.072, 0.1035, 0.124, 0.012, 0.0085, at=(0, cy, 0)))
    for a in (0.0, 180.0):              # the seams down its sides
        dark.append(limb([on(a, z, 0.002) for z in (-0.15, -0.06, 0.03, 0.072)], [(0.009, 0.022, 0.02)] * 4))
    cuts = [slit]
    for s in (-1.0, 1.0):               # breaths, in a cross on one side and rows on the other
        for i in range(3):
            for j in range(3):
                if s > 0 and (i, j) in ((0, 0), (2, 0), (0, 2), (2, 2)):
                    continue
                q = on(F + s * (17 + 9.5 * j), -0.047 - 0.022 * i)
                cuts.append(PD.cut(PD.ball(tuple(q), (0.0085, 0.05, 0.0085)), blend=0.001))
    c = on(-28.0, -0.168)               # its hem eaten away at one corner
    cuts.append(PD.cut(PD.group([PD.ball(tuple(c), (0.05, 0.07, 0.036)), PD.ball(tuple(c + Vector((-0.024, -0.01, -0.004))), (0.034, 0.06, 0.03)), PD.ball(tuple(c + Vector((0.006, 0.0, 0.02))), (0.022, 0.06, 0.02))], blend=0.003), blend=0.0015))
    riv = [on(a, z, l) for z, l in ((0.0725 if kind == 'barrel' else 0.03, 0.007), (-0.158, 0.007)) for a in range(-168, 0, 24) if not (z < 0 and a > -60)]
    riv += [on(a, z, 0.008) for a in (0.0, 180.0) for z in (-0.11, -0.05)]
    if kind == 'barrel':                # a cross of iron over the flat crown, a rim round it
        dark += [PD.slab([(-0.098, -0.012), (0.098, -0.012), (0.098, 0.012), (-0.098, 0.012)], 0.009, on='xy', at=(0, cy, 0.129)), PD.slab([(-0.012, -0.117), (0.012, -0.117), (0.012, 0.117), (-0.012, 0.117)], 0.009, on='xy', at=(0, cy, 0.129)),
                 FM.ring(0.122, 0.0985, 0.1185, 0.017, 0.01, at=(0, cy, 0), blend=0.002)]
        riv += [Vector((x, cy + y, 0.1345)) for x, y in ((0, 0), (0.07, 0), (-0.07, 0), (0, -0.085), (0, 0.085))]
        cuts.append(rust_hole(on(-46.0, 0.098), 0.036, 0.03, seed + 1, 0.05))
    else:                               # riveted over the point of the loaf
        dark.append(limb([on(0.0, z, 0.002) for z in (0.075, 0.11, 0.14, 0.158)] + [Vector((0, cy, 0.174))] + [on(180.0, z, 0.002) for z in (0.158, 0.14, 0.11, 0.075)], [(0.022, 0.022, 0.009)] * 9))
        riv += [on(a, 0.112, 0.006) for a in (0.0, 180.0)] + [on(F, z, 0.013) for z in (0.1, 0.135)]
    eyes = [(q * 0.036, cy - RY - 0.004, 0.009) for q in (-1.0, 1.0)]
    return [PD.group(pl + cuts, blend=0.002)], [PD.group(dark + cuts, blend=0.0015)], riv, glow, eyes
