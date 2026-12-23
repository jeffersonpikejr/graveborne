"""Court clothes as 3D Builds shapes: what the story's own characters wear (Princess Maren of Karsk).

Court is a posed body that wears country cloth (forms_villagers.Folk) and knows the few things a village does not have:

    fur(edge, ...)        a fur edging along the open edge of a mantle, lock by lock (edge = open_edge(shell))
    collar(...)           a standing collar round the neck, its edge a column of cloth at a time
    circlet(sk, ...)      a plain band laid on that very head, over the hair and under the plait
    loose(sk, ...)        strands come away from pinned hair, hanging free before the ears
    letter(...)           a folded letter, its wax seal broken across
    fine_chain(...)       round links along a path, each turned a quarter from the last

Everything is in metres in the figure's own space (what sits on the head is in head space and is seated by Court.head).
Lists of shapes come back, for Sculpt.add(). No weapon is modelled, nor anything like one.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from . import forms_brigands as FB
from . import forms_villagers as FV
from . import pd as PD

TAU = 2.0 * math.pi
lerp, limb = FB.lerp, FB.limb
DOWN = Vector((0.0, 0.0, -1.0))


def resample(P, step):
    """Points evenly along a polyline of Vectors, about `step` apart, with the share of the way along each."""
    s = np.concatenate(([0.0], np.cumsum([(b - a).length for a, b in zip(P, P[1:])])))
    n = max(2, int(round(s[-1] / step)) + 1)
    q = np.linspace(0.0, s[-1], n)
    A = np.array([tuple(p) for p in P])
    return [Vector([float(np.interp(x, s, A[:, c])) for c in range(3)]) for x in q]


def turn_of(x, y, z):
    """The Euler turn that lays local X, Y, Z along three square directions."""
    return tuple(math.degrees(a) for a in Matrix((x, y, z)).transposed().to_euler('XYZ'))


class Court(FV.Folk):
    # ------------------------------------------------------------------------------------------ the mantle's edge
    def open_edge(self, sh, step=0.006):
        """The free edge of an open shell: up one front, round the neck, down the other. A list of (point, out of the
        cloth, off its edge, which stretch: -1 and 1 the fronts, 0 the neck)."""
        def column(k, off):
            a = math.radians(float(sh.deg[k]))
            rad, tan = Vector((math.cos(a), math.sin(a), 0.0)), Vector((-math.sin(a), math.cos(a), 0.0))
            R, Z = sh.R[:, k], sh.Z[:, k]
            P = resample([Vector((float(r), 0.0, float(z))) for r, z in zip(R, Z)], step)
            out = []
            for i, p in enumerate(P):
                t = P[min(i + 2, len(P) - 1)] - P[max(i - 2, 0)]
                n = (rad * -t.z + Vector((0, 0, t.x))).normalized()
                out.append((Vector((0.0, sh.axis(p.z), p.z)) + rad * p.x, n, tan * off))
            return out
        first, last = column(0, -1.0), column(len(sh.deg) - 1, 1.0)
        neck = []
        for k in range(len(sh.deg)):
            q = column(k, 0.0)[0]
            a = math.radians(float(sh.deg[k]))
            neck.append((q[0], q[1], Vector((-math.cos(a), -math.sin(a), 0.0))))
        rows = [(*q, -1) for q in reversed(first)] + [(*q, 0) for q in neck[1:-1]] + [(*q, 1) for q in last]
        s = np.concatenate(([0.0], np.cumsum([(b[0] - a[0]).length for a, b in zip(rows, rows[1:])])))
        A = np.array([[*r[0], *r[1], *r[2], r[3]] for r in rows], np.float64)
        q = np.linspace(0.0, s[-1], int(s[-1] / step) + 1)
        A = np.stack([np.interp(q, s, A[:, c]) for c in range(10)], 1)
        for _ in range(14):                     # the corner at the collarbone eased: a pelt does not turn square
            A[1:-1] = 0.25 * A[:-2] + 0.5 * A[1:-1] + 0.25 * A[2:]
        out = []
        for r in A:
            o = Vector(r[3:6]).normalized()
            e = Vector(r[6:9])
            out.append((Vector(r[0:3]), o, (e - o * e.dot(o)).normalized(), float(r[9])))
        return out

    def fur(self, edge, w=0.046, every=0.0085, L=0.034, d=0.0078, across=7, z_fine=0.9, seed=0, neck=1.2, step=0.006):
        """A fur edging sewn over that edge: a soft roll, and close on it a coat of fine locks, one over the next, lying
        down the fronts and outward from the neck, their tips lifting. Coarser below z_fine. Returns (the coat, the paler
        guard hair), each {stretch: shapes}: -1 and 1 the fronts, 0 the neck, -2 and 2 the fronts below z_fine."""
        rnd = random.Random(seed)
        names = (-2, -1, 0, 1, 2)
        coat, guard = {k: [] for k in names}, {k: [] for k in names}
        C, N, E, G, Q = [], [], [], [], []
        for p, o, e, g in edge:
            b = 1.0 - min(1.0, abs(g))          # 1 at the neck, 0 on the fronts
            k = lerp(1.0, neck, b)
            C.append(p + o * 0.006 * k - e * w * 0.2 * k)
            N.append(o), E.append(e), G.append(g), Q.append(k)

        def stretch(i):
            g = int(round(G[i]))
            return g * 2 if g and C[i].z < z_fine else g
        n = len(C)
        roll = list(range(0, n, 3))
        for j in range(0, len(roll) - 1, 10):
            idx = roll[j:j + 12]
            if len(idx) > 1:
                coat[stretch(idx[len(idx) // 2])].append(limb([C[i] for i in idx], [w * Q[i] * (0.86 + 0.07 * math.sin(i * 0.9)) for i in idx], blend=0.004))
        u, tuft = 0.0, 0
        while u < n - 1:
            i = int(u)
            fine = C[i].z >= z_fine
            t = (C[min(i + 1, n - 1)] - C[max(i - 1, 0)]).normalized()
            s = stretch(i)
            b = 1.0 - min(1.0, abs(G[i]))
            m, big = (across, 1.0) if fine else (across - 2, 1.45)
            tuft += 1
            for j in range(m):
                f = math.radians(lerp(-92.0, 108.0, (j + 0.5 * (tuft % 2) + rnd.uniform(0.1, 0.65)) / m))
                q = (N[i] * math.cos(f) - E[i] * math.sin(f)).normalized()
                k = Q[i] * rnd.uniform(0.85, 1.15)
                c = C[i] + t * rnd.uniform(-0.5, 0.5) * every
                side = -E[i] * math.sin(f)      # away from the crest, whichever side of it
                way = DOWN * lerp(1.0, 0.5, b) + side * lerp(0.42, 0.9, b) + t * rnd.uniform(-0.22, 0.22) + side * rnd.uniform(-0.1, 0.2)
                way = (way - q * way.dot(q) * 0.75).normalized()        # along the pelt, not out of it
                ln, h = L * k * big * rnd.uniform(0.8, 1.3), d * k * big * rnd.uniform(0.85, 1.15)
                r = w * 0.43 * k
                a = c + q * (r - h * 0.35)
                z = a + way * ln + q * rnd.uniform(0.0, 0.007) * big - (q * 0.16 * ln if abs(f) < 1.0 else q * 0.05 * ln)
                mid = a.lerp(z, 0.45) + q * 0.0035 * big
                for x in range(3):              # a lock is three fine strands that part toward its tip
                    v = (way.cross(q)).normalized() * (x - 1) * h
                    to = guard if rnd.random() < 0.26 else coat
                    e_ = 1.0 - 0.2 * abs(x - 1) * rnd.random()
                    to[s].append(limb([a + v * 0.35, mid + v * 0.6, a.lerp(z, e_) + v * rnd.uniform(0.7, 1.3)], [h * 0.8, h * 0.72, h * 0.2], blend=0.0012))
            u += every / step * big * rnd.uniform(0.9, 1.1)

        def pack(D):
            return {g: [PD.group(v[i:i + 8], blend=0.0012) for i in range(0, len(v), 8)] for g, v in D.items()}
        return pack(coat), pack(guard)

    # ------------------------------------------------------------------------------------------ at the neck
    def collar(self, H, sk, robe, top, gap=9.0, clear=0.0095, flare=0.016, n=46, thick=0.0058, reach=0.05, seed=0, notch=30.0):
        """A standing collar on that very neck: a yoke lying over the shoulders as far as `reach` more, and from it a wall up to
        top(a), open `gap` degrees each side of the front, where its two corners fall apart. Returns (cloth, the wall's
        edge as a path, front): front(f, lift) a point down the middle of the yoke's breast and the way out of it."""
        rnd = random.Random(seed)
        inv = np.array(H.inverted(), np.float32)
        s = float(np.cbrt(abs(H.to_3x3().determinant())))

        def march(P, d, lift, fn):              # along d from outside until the head's own neck or shoulders (and lift) are met
            P = np.array(P, np.float32)
            for _ in range(120):
                q = fn(P @ inv[:3, :3].T + inv[:3, 3]) * s - lift
                P = P + d * np.clip(q * 0.8, 0.0, 0.02)[:, None]
            return P
        zm = float(top(-90.0)) - 0.016
        front = march([(0.0, -0.4, zm)], np.array([(0.0, 1.0, 0.0)], np.float32), 0.0, sk.scalp)[0]
        back = march([(0.0, 0.3, zm)], np.array([(0.0, -1.0, 0.0)], np.float32), 0.0, sk.scalp)[0]
        cy = 0.5 * float(front[1] + back[1])

        def round_(deg, z, lift):
            g = np.radians(np.array(deg, np.float32))
            d = np.column_stack((np.cos(g), np.sin(g), np.zeros(len(g)))).astype(np.float32)
            P = march(d * 0.3 + np.array((0.0, cy, z), np.float32), -d, lift, sk.scalp)
            return np.linalg.norm(P - np.array((0.0, cy, z), np.float32), axis=1)
        full = [360.0 * k / 48 - 90.0 for k in range(48)]
        r = np.maximum(round_(full, zm, clear), round_(full, zm - 0.02, clear))
        r = np.minimum(r, float(np.median(r)) * 1.25)
        for _ in range(4):
            r = 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)

        def rad(a):
            return float(np.interp((a + 90.0) % 360.0, [360.0 * k / 48 for k in range(49)], np.append(r, r[0])))
        # the yoke: over the shoulders' skin and the gown's own neck, never out past the gown's breast
        far = []
        for a in full:
            g, q = math.radians(a), rad(a) + reach
            while q > rad(a) + 0.012:
                x, y = q * math.cos(g), cy + q * math.sin(g) - self.axis(1.35)
                if math.hypot(x, y) < robe.radius(math.degrees(math.atan2(y, x)), 1.335) - 0.001:
                    break
                q -= 0.003
            far.append(q)
        for _ in range(3):
            far = [min(far[k], (far[k - 1] + 2 * far[k] + far[(k + 1) % 48]) / 4) for k in range(48)]
        rows = []
        for f in (0.0, 0.3, 0.62, 1.0):
            rr = np.array([lerp(rad(a), q, f) for a, q in zip(full, far)], np.float32)
            g = np.radians(np.array(full, np.float32))
            P = np.column_stack((rr * np.cos(g), cy + rr * np.sin(g), np.full(48, zm + 0.01))).astype(np.float32)
            z = march(P, np.tile(np.array((0.0, 0.0, -1.0), np.float32), (48, 1)), 0.006, sk.face)[:, 2]
            for k in range(48):                 # below the wall before, and never under the gown
                x, y, fr = float(P[k, 0]), float(P[k, 1]) - self.axis(1.35), max(0.0, -math.sin(math.radians(full[k])))
                z[k] = max(min(float(z[k]), zm + 0.03 - 0.06 * fr), robe.over(math.degrees(math.atan2(y, x)), math.hypot(x, y)) + 0.004)
            for _ in range(3):
                z = 0.25 * np.roll(z, 1) + 0.5 * z + 0.25 * np.roll(z, -1)
            rows.append(np.column_stack((P[:, 0], P[:, 1], z)))
        low = rows[-1].copy()                   # and down on to the breast before, where its edge is sewn to the gown
        for k in range(48):
            w = FV.smooth(0.35, 0.8, -math.sin(math.radians(full[k])))
            q, _ = robe.at(math.degrees(math.atan2(low[k, 1] - self.axis(1.33), low[k, 0])), 1.326, 0.004)
            low[k] = low[k] * (1.0 - w) + np.array(tuple(q)) * w
        rows.append(low)
        z0 = rows[0][:, 2]

        def foot(a):
            return float(np.interp((a + 90.0) % 360.0, [360.0 * k / 48 for k in range(49)], np.append(z0, z0[0])))
        cols = []
        for k in range(96):
            i, j = k // 2, (k + 1) // 2 % 48
            P, ds = [], []
            for r_, d in zip(reversed(rows), (0.0105, 0.0115, 0.011, 0.0105, 0.01)):
                q = Vector((r_[i] + r_[j]) / 2)
                if not P or (q - P[-1]).length > 0.003:
                    P.append(q), ds.append(d)
            cols.append(limb(P, ds, blend=0.006))
        rim = [Vector(q) for q in low]
        cols.append(limb(rim + [rim[0]], 0.0115, blend=0.002))
        lo, hi = -90.0 + gap, 270.0 - gap
        deg = [lerp(lo, hi, k / (n - 1)) for k in range(n)]

        def at(a, t, lift=0.0):
            a = min(hi, max(lo, a))
            e = max(0.0, 1.0 - min(abs(a - lo), abs(a - hi)) / notch)      # how near the opening
            q = rad(a) + lift + flare * t ** 1.5 * (1.0 + 0.9 * e) + 0.0016 * math.sin(math.radians(a * 5.0 + 40.0)) * t
            g = math.radians(a + (1.0 if a - lo < hi - a else -1.0) * 10.0 * e * t ** 1.5)
            z = lerp(foot(a) - 0.004, top(a) - 0.008 * e ** 1.6, t)
            return Vector((q * math.cos(g), cy + q * math.sin(g), z))
        for a in deg:
            cols.append(limb([at(a, t) for t in (0.0, 0.3, 0.6, 0.85, 1.0)], thick * rnd.uniform(1.45, 1.6), blend=0.003))
        for a, b in zip(deg, deg[1:]):          # the columns are round: one more between each pair, so the wall is even
            cols.append(limb([at(lerp(a, b, 0.5), t) for t in (0.0, 0.5, 1.0)], thick * 1.5, blend=0.003))
        cloth = [PD.group(cols[i:i + 8], blend=0.003) for i in range(0, len(cols), 8)]
        up = Vector((0.0, 0.0, 0.0025))
        edge = [at(lo, t, 0.001) for t in (0.0, 0.25, 0.5, 0.75)] + [at(a, 1.0, 0.0005) + up for a in deg] + [at(hi, t, 0.001) for t in (0.75, 0.5, 0.25, 0.0)]

        def front(f, lift=0.0):
            P = [Vector(r_[0]) for r_ in rows]
            P = resample(P, 0.004)
            i = min(int(f * (len(P) - 1)), len(P) - 2)
            d = (P[min(i + 2, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            n_ = Vector((0.0, d.z, -d.y)).normalized()
            return P[i] + n_ * lift, n_
        return cloth, edge, front

    # ------------------------------------------------------------------------------------------ on the head
    def circlet(self, H, sk, z=(0.0525, 0.0525, 0.041), lift=(0.0034, 0.0095), w=0.0132, n=60, seed=0):
        """A plain band round the brow: over the bare forehead before, over the pinned hair at the sides and behind.
        z: its middle's height at the front, the sides and the back (head space); lift: off the skin, and off the scalp
        where there is hair. Returns (the silver, its one small stone)."""
        seat, s = self.head(H)
        rnd = random.Random(seed)
        th = np.linspace(-180.0, 180.0, n + 1)
        ab = np.abs(th)
        zc = np.interp(ab, (0.0, 90.0, 180.0), z)
        lf = np.interp(ab, (0.0, 24.0, 52.0, 180.0), (lift[0], lift[0] + 0.0008, lift[1], lift[1]))
        dent = np.array([rnd.uniform(-0.0004, 0.0004) for _ in th])
        dent[-1] = dent[0]
        out = []
        for q, d, up in ((-0.5, 0.0046, 0.0004), (-0.25, 0.0042, 0.0), (0.0, 0.0042, 0.0), (0.25, 0.0042, 0.0), (0.5, 0.0046, 0.0004)):
            P = sk.at(ab, zc + q * w * 0.72, lift=lf + dent + up, side=np.where(th < 0, -1.0, 1.0))
            P[-1] = P[0]
            out.append(limb([Vector(p) * s for p in P], d * s, blend=0.0022 if abs(q) < 0.4 else 0.0009))
        p = Vector(sk.at(np.array([0.0]), np.array([z[0]]), lift=lift[0])[0])
        q = Vector(sk.at(np.array([0.0]), np.array([z[0] + 0.012]), lift=lift[0])[0])
        up = (q - p).normalized()
        x = Vector((1.0, 0.0, 0.0))
        y = up.cross(x).normalized()            # into the brow
        t = turn_of(x, y, up)
        c = p - y * 0.0016
        rx, rz, k = 0.0072 * s, 0.0086 * s, s
        o = dict(at=tuple(c * s), turn=t)
        bezel = PD.group([PD.group([PD.ball((0, 0, 0), (2 * rx + 0.004 * k, 0.0075 * k, 2 * rz + 0.004 * k)),
                                    limb([(rx * math.cos(TAU * i / 16), -0.0026 * k, rz * math.sin(TAU * i / 16)) for i in range(16)] + [(rx, -0.0026 * k, 0.0)], 0.0036 * k, blend=0.0008)], blend=0.001, **o)], **seat)
        stone = PD.group([PD.group([PD.ball((0, -0.0028 * k, 0), (2 * rx - 0.002 * k, 0.0074 * k, 2 * rz - 0.002 * k))], **o)], **seat)
        return [PD.group(out, **seat), bezel], [stone]

    def loose(self, H, sk, locks, seed=0):
        """Hair come loose: each lock (side, angle, height it starts at, its length, how far it swings out and forward) a
        few strands that leave the scalp and hang free."""
        seat, s = self.head(H)
        rnd = random.Random(seed)
        out = []
        for side, th, z0, ln, sw, fwd in locks:
            root = Vector(sk.at(np.array([th]), np.array([z0]), lift=0.003, side=side)[0])
            a = math.radians(th) * side
            o = Vector((math.sin(a), -math.cos(a), 0.0))
            f = Vector((-side * 0.35, -1.0, 0.0)).normalized()
            for k in range(3):
                q = ln * (1.0, 0.86, 0.7)[k] * rnd.uniform(0.95, 1.05)
                v = (k - 1) * 0.0045
                ph = rnd.uniform(-0.6, 0.6)
                P = [root - o * 0.003 + Vector((0, 0.006, 0.006))]
                for u in (0.0, 0.2, 0.42, 0.64, 0.84, 1.0):
                    bow = math.sin(math.pi * min(1.0, u * 1.15))
                    P.append(root + o * (0.004 + sw * bow + 0.002 * math.sin(6 * u + ph)) + f * (fwd * u + v * (0.4 + u) + 0.003 * math.sin(5 * u + ph + 1.0)) + Vector((0, 0, -q * u)))
                d = (0.0042, 0.0034, 0.003)[k]
                out.append(limb([p * s for p in P], [d * s * c for c in (0.8, 1.0, 1.05, 1.0, 0.85, 0.65, 0.32)], blend=0.0008))
        return [PD.group(out, **seat)]


# ------------------------------------------------------------------------------------------------ small things
def fine_chain(points, normals, d=0.0036, link=0.013):
    """A narrow chain: oval links end to end along a path, flat and on edge by turns."""
    P = resample([Vector(p) for p in points], link * 0.36)
    N = [Vector(n) for n in normals]
    s = [0.0]
    for a, b in zip(P, P[1:]):
        s.append(s[-1] + (b - a).length)
    n = max(2, int(s[-1] / (link * 0.72)))
    out = []
    for i in range(n):
        u = s[-1] * (i + 0.5) / n
        k = min(range(len(s)), key=lambda j: abs(s[j] - u))
        t = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        nr = N[min(int(len(N) * i / n), len(N) - 1)]
        nr = (nr - t * nr.dot(t)).normalized()
        y = nr if i % 2 == 0 else (nr + t.cross(nr) * 1.3).normalized()
        a, b = link * 0.5, link * 0.33
        out.append(PD.group([PD.limb([(a * math.cos(TAU * j / 10), 0.0, b * math.sin(TAU * j / 10)) for j in range(10)] + [(a, 0.0, 0.0)], d)],
                            at=tuple(P[k] + nr * d * 0.3), turn=turn_of(t, y, t.cross(y))))
    return [PD.group(out[i:i + 8]) for i in range(0, len(out), 8)]


def letter(at, x, up, w=0.12, h=0.08, seed=0):
    """A letter folded to a packet and opened again: the sheet's back, its two side folds, the lower fold turned up and the
    upper one, lifting, that the seal once held shut. x: along its width, up: its height; it faces x cross up.
    Returns (paper, wax)."""
    rnd = random.Random(seed)
    x, up = Vector(x).normalized(), Vector(up)
    up = (up - x * up.dot(x)).normalized()
    y = up.cross(x).normalized()                # away from who looks at it
    seat = dict(at=tuple(at), turn=turn_of(x, y, up))
    a, b, t = w / 2, h / 2, 0.0021

    def J(v):
        return v + rnd.uniform(-0.0012, 0.0012)
    back = PD.slab([(-a, -b), (J(0), -b - 0.0008), (a, -b), (a + 0.0006, J(0)), (a, b), (J(0), b + 0.0006), (-a, b), (-a - 0.0005, J(0))], 0.0045, on='xz', corner=0.0015, round=0.001)
    left = PD.slab([(-a, -b), (-a * 0.3, -b * 0.98), (-a * 0.26, b * 0.97), (-a, b)], t, on='xz', at=(0, -0.0032, 0), turn=(0, 0, -1.2), corner=0.001)
    right = PD.slab([(a, -b), (a * 0.22, -b * 0.98), (a * 0.27, b * 0.97), (a, b)], t, on='xz', at=(0, -0.0034, 0), turn=(0, 0, 1.2), corner=0.001)
    low = PD.slab([(-a, -b), (a, -b), (a * 0.98, b * 0.12), (a * 0.3, b * 0.26), (-a * 0.3, b * 0.22), (-a * 0.985, b * 0.08)], t, on='xz', at=(0, -0.0056, 0), turn=(-1.5, 0, 0), corner=0.0012)
    # the upper fold, lifting: hinged along the top edge, its free edge standing off, a crease across it
    ph = 17.0
    hi = PD.group([PD.slab([(-a, 0.0), (a, 0.0), (a * 0.985, -h * 0.4), (a * 0.32, -h * 0.5), (-a * 0.3, -h * 0.48), (-a * 0.98, -h * 0.38)], t, on='xz', corner=0.0012)],
                  at=(0, -0.0062, b), turn=(-ph, 0, 0))
    fold = limb([(-a, -0.002, b - 0.0006), (0.0, -0.002, b), (a, -0.002, b - 0.0006)], 0.0072, blend=0.0008)
    paper = [PD.group([PD.group([back, left, right], blend=0.0006), low, hi, fold], blend=0.0006, **seat)]

    # the wax, broken across: half on the lower fold, half gone up with the upper one
    def wax(sign, c, tilt):
        r = 0.0125
        P = []
        for i in range(9):
            q = math.pi * i / 8 * (1 if sign > 0 else -1)
            k = r * (1.0 + 0.09 * math.sin(3 * q + 1.0) + rnd.uniform(-0.03, 0.03))
            P.append((k * math.cos(q), k * math.sin(q)))
        jag = [(-0.6 * r, 0.12 * r), (-0.25 * r, -0.14 * r), (0.1 * r, 0.16 * r), (0.5 * r, -0.08 * r)]
        pts = P + (jag if sign > 0 else jag)
        rim = [limb([(p[0] * 0.86, -0.0024, p[1] * 0.86) for p in P[1:-1]], 0.0036, blend=0.001)]
        return PD.group([PD.slab(pts, 0.005, on='xz', corner=0.0008, round=0.001), *rim, PD.ball((0.0035 * (1 if sign > 0 else -1), -0.0024, 0.0042 * sign), (0.007, 0.003, 0.004), blend=0.001)],
                        blend=0.0008, at=c, turn=(tilt, 0.0, 6.0 * sign))
    sr, cr = math.sin(math.radians(ph)), math.cos(math.radians(ph))
    q = h * 0.42
    seal = [wax(-1, (0.002, -0.0092, b * 0.1), -1.5), wax(1, (0.0035, -0.0062 - q * sr - 0.0028, b - q * cr), -ph)]
    return paper, [PD.group(seal, **seat)]
