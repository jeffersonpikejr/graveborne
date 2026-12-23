"""Country clothes as 3D Builds shapes: what the Villagers wear and carry.

The road's figures (gb/forms_brigands.py) wear quilting, tabards and raw leather, stiff and close. A villager wears
loose homespun: one piece from the neck to the hem, blown out over a rope, dragged into folds by its own weight, one
layer over the next. Folk is a posed body (forms_brigands.Wearer) that knows how to do that:

    robe = W.robe(neck=1.47, hem=0.55, ...)        # a Shell: columns of cloth round the body, remembering its surface
    s.add(*robe.shapes)
    p, out = robe.at(-90, 0.9, lift=0.01)          # a point on it, and which way is out: what lies over it is laid there
    apron = W.robe(..., under=[robe])              # the next layer rests on the last

Everything is in the figure's own space (metres). Heights called u are on the male anchor's scale and go down with the
hips when the knees bend: W.z(u). Angles round the body: -90 the front, 0 the figure's left (+X), 90 the back, 180 its
right. Lists of shapes come back, for Sculpt.add().
"""
import math
import random

import numpy as np
from mathutils import Vector

from . import forms as FM
from . import forms_brigands as FB
from . import pd as PD

TAU = 2.0 * math.pi
lerp, limb = FB.lerp, FB.limb


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def turn_from(a, b):
    """Degrees from angle b to angle a, -180 to 180."""
    return (a - b + 180.0) % 360.0 - 180.0


class Shell:
    """One layer of cloth round the body: its columns as shapes, and its surface for the next layer to lie on."""

    def __init__(self, axis, deg, Z, R, thick, closed, shapes):
        self.axis, self.deg, self.Z, self.R, self.thick, self.closed, self.shapes = axis, deg, Z, R, thick, closed, shapes

    def radius(self, a, z):
        """How far from the axis its outside is at angle a and height z (0 where it has no cloth)."""
        deg, R, Z = self.deg, self.R, self.Z
        if self.closed:
            a = (a - deg[0]) % 360.0 + deg[0]
            deg = np.append(deg, deg[0] + 360.0)
            R, Z = np.concatenate((R, R[:, :1]), 1), np.concatenate((Z, Z[:, :1]), 1)
        else:
            a = deg[0] + (a - deg[0]) % 360.0
            if a > deg[-1] + 0.01:
                return 0.0
        i = int(np.clip(np.searchsorted(deg, a) - 1, 0, len(deg) - 2))
        t = float(np.clip((a - deg[i]) / (deg[i + 1] - deg[i]), 0.0, 1.0))
        cr, cz = R[:, i] * (1 - t) + R[:, i + 1] * t, Z[:, i] * (1 - t) + Z[:, i + 1] * t
        if z > cz[0] + 0.03 or z < cz[-1] - 0.03:
            return 0.0
        return float(np.interp(-z, -cz, cr)) + self.thick * 0.5

    def at(self, a, z, lift=0.0):
        """The point on it at angle a and height z, and the level way out from there."""
        r = self.radius(a, z) + lift
        t = math.radians(a)
        d = Vector((math.cos(t), math.sin(t), 0.0))
        return Vector((0.0, self.axis(z), z)) + d * r, d

    def over(self, a, r):
        """How high its outside lies over the shoulders at angle a, r from the axis (-1 where it doesn't reach)."""
        i = int(np.argmin([abs(turn_from(a, q)) for q in self.deg]))
        cr, cz = self.R[:, i], self.Z[:, i]
        m = int(np.argmax(cr[:7]))
        if r < cr[0] - 0.01 or r > cr[m] or m == 0:
            return -1.0
        return float(np.interp(r, np.maximum.accumulate(cr[:m + 1]), cz[:m + 1])) + self.thick * 0.6

    def hem(self, a):
        """The height of its hem at angle a."""
        i = int(np.argmin([abs(turn_from(a, q)) for q in self.deg]))
        return float(self.Z[-1, i])

    def top(self, a):
        i = int(np.argmin([abs(turn_from(a, q)) for q in self.deg]))
        return float(self.Z[0, i])


class Folk(FB.Wearer):
    """A posed villager to dress."""

    def __init__(self, fr):
        super().__init__(fr)
        self.bend = math.tan(math.radians(fr.spine[0])) if fr.spine is not None else 0.0

    def z(self, u):
        return u * self.hf - self.drop

    def axis(self, z):
        """Where the middle of the body is (its y) at a height: the stoop carries it forward above the hips."""
        return 0.005 - self.bend * max(0.0, z + self.drop - self.hf)

    # ------------------------------------------------------------------------------------------ cloth
    def robe(self, top, hem, us, clear=0.016, n=48, a0=0.0, a1=None, rope=None, blouse=0.018, under=(), lift=0.007, cling=(0.12, 0.75), bunch=8,
             flare=0.05, folds=11, depth=0.016, first=0.25, thick=0.013, tatter=0.05, seed=0, arms=False, over=1.5, wide=0.3, sway=9.0,
             bridge=0, rag=1.0, neck=None):
        """A garment as columns of cloth melted side by side, from `top` to `hem` (heights on the male scale; each a
        number or a function of the angle), through the heights us between them.

        rope=(u, clear): drawn in there, bloused `blouse` over it, falling free below. cling: how much nearer the body
        the cloth may come per metre it falls, before and at the sides. under: the shells it lies on, `lift` off them.
        folds, depth, first: how many ridges it hangs in, how deep at the hem, and what share of that at the top; wide:
        a ridge's width as a share of the gap; bunch: columns to a group; sway: how far (degrees) each wanders. bridge: passes that stretch it over hollows.
        neck=(half width, before, behind): it begins at an opening that size round the neck and lies over the shoulders
        down to `top`; without it, it begins at `top`."""
        rnd = random.Random(seed)
        deg = [a0 + 360.0 * k / n for k in range(n)] if a1 is None else [a0 + (a1 - a0) * k / (n - 1) for k in range(n)]
        closed = a1 is None
        ft, fh = (f if callable(f) else (lambda a, f=f: f) for f in (top, hem))
        torn = FB.ragged(n, rnd, closed)
        rows = len(us) + 2
        Z = np.zeros((rows, n), np.float32)
        for k, a in enumerate(deg):
            zt, zh = self.z(ft(a)), self.z(fh(a))
            zh += (self.z(1.0) - self.z(0.0)) * tatter * (rag * torn[k] + 0.25 * rnd.random())
            mid = [self.z(u) for u in us]
            col = [zt] + mid + [zh]
            for j in range(1, rows):            # keep each column's heights falling, however short it is torn
                col[j] = min(col[j], col[j - 1] - 0.004)
            low = zh
            for j in range(rows - 1, 0, -1):
                col[j] = max(col[j], low + 0.004 * (rows - 1 - j))
            Z[:, k] = col
        A_ = np.radians(np.array(deg, np.float32))
        ax = np.array([[self.axis(float(z)) for z in row] for row in Z], np.float32)
        dirs = np.column_stack((np.cos(A_), np.sin(A_), np.zeros(n))).astype(np.float32)
        O = np.column_stack((np.zeros(rows * n), ax.ravel(), Z.ravel()))
        raw = self.cast(O, np.tile(dirs, (rows, 1)), clear, 'world', arms).reshape(rows, n)
        if under:
            for j in range(rows):
                for k in range(n):
                    raw[j, k] = max([raw[j, k]] + [s.radius(deg[k], float(Z[j, k])) + lift for s in under])
        give = np.array([lerp(cling[0], cling[1], abs(math.cos(t)) ** 1.5) for t in A_], np.float32)
        zb = self.z(rope[0]) if rope else None

        def blur(R, times):
            for _ in range(times):
                if closed:
                    R = 0.25 * np.roll(R, 1, 1) + 0.5 * R + 0.25 * np.roll(R, -1, 1)
                else:
                    R[:, 1:-1] = 0.25 * R[:, :-2] + 0.5 * R[:, 1:-1] + 0.25 * R[:, 2:]
            return R
        for _ in range(bridge):                 # stretched from ridge to ridge, as wool bridges an arm and a side
            L, Q = (np.roll(raw, 3, 1), np.roll(raw, -3, 1)) if closed else (np.concatenate((raw[:, :3], raw[:, :-3]), 1), np.concatenate((raw[:, 3:], raw[:, -3:]), 1))
            raw = np.maximum(raw, 0.5 * (L + Q) - 0.004)
        R = raw.copy()
        rb = np.zeros(n)
        if rope:
            rb = self.cast(np.column_stack((np.zeros(n), np.full(n, self.axis(zb)), np.full(n, zb))), dirs, rope[1], 'world', False)
            if under:
                rb = np.maximum(rb, [max([0.0] + [s.radius(a, zb) + lift for s in under]) for a in deg])
        for j in range(1, rows):
            dz = Z[j - 1] - Z[j]
            fresh = (Z[j] < zb) & (Z[j - 1] >= zb) if rope else np.zeros(n, bool)
            R[j] = np.maximum(raw[j], np.where(fresh, rb + 0.008, R[j - 1] - give * dz * (1.0 if not rope else np.where(Z[j] > zb, 1.0, 0.0))))
        R = np.maximum(blur(R, 2), raw - 0.003)
        v = np.clip((Z[0] - Z) / np.maximum(Z[0] - Z[-1], 1e-4), 0.0, 1.0)
        if rope:
            above = Z >= zb
            t = np.clip((Z - zb) / (0.085 * self.hf), 0.0, 1.0)
            t = t * t * (3 - 2 * t)
            R = np.where(above, rb[None] * (1 - t) + R * t + blouse * np.exp(-((Z - zb - 0.052 * self.hf) / 0.03) ** 2), R)
            g = np.clip((zb - Z) / np.maximum(zb - Z[-1], 1e-3), 0.0, 1.0)
            soft = np.clip((zb - Z) / 0.05, 0.0, 1.0)
            R = np.where(above, R, rb[None] * (1 - soft) + R * soft + flare * g ** 1.1)
            grow = np.where(above, first * np.clip((Z - zb) / 0.07, 0.0, 1.0), 0.22 * soft + 0.78 * g)
        else:
            R = R + flare * v ** 1.2
            grow = first + (1.0 - first) * v
        span = (deg[-1] - deg[0]) + (360.0 / n if closed else 0.0)
        F = np.zeros((rows, n), np.float32)
        for i in range(folds):                  # each fold a ridge of its own: where, how wide, how deep, how it wanders
            c = deg[0] + span * (i + 0.5 + rnd.uniform(-0.3, 0.3)) / folds
            w, d = span / folds * wide * rnd.uniform(0.75, 1.3), rnd.uniform(0.6, 1.25)
            s, p = rnd.uniform(-sway, sway), rnd.uniform(0, TAU)
            for j in range(rows):
                q = c + s * float(v[j].mean()) + 2.0 * math.sin(p + 3.0 * float(v[j].mean()))
                e = np.array([abs(turn_from(a, q)) for a in deg], np.float32) / w
                F[j] += d * np.exp(-e ** 1.7)
        R = R + depth * grow * (F - 0.35)
        if neck:
            Rn, Zn = self._yoke(deg, [neck[0] * neck[1 + (math.sin(q) > 0)] / math.hypot(neck[1 + (math.sin(q) > 0)] * math.cos(q), neck[0] * math.sin(q)) for q in A_], R[0], clear, under, lift, Z[0])
            G = depth * first * (F[0] - 0.35)
            for j, f in enumerate((0.0, 0.3, 0.6, 0.85)):
                Zn[j] += f * G
            R, Z = np.concatenate((Rn, R)), np.concatenate((Zn, Z))
            for _ in range(3):                  # the bend over the shoulder and the breast eased, as cloth takes a corner
                for X in (R, Z):
                    X[2:7] = 0.25 * X[1:6] + 0.5 * X[2:7] + 0.25 * X[3:8]
        return self._lay(deg, R, Z, thick, closed, over, bunch)

    def _yoke(self, deg, inner, outer, clear, under, lift, floor):
        """Cloth lying over the shoulders, from an opening round the neck out to `outer`: radii and heights, four rows."""
        n, zc = len(deg), self.z(1.47)
        Rn, Zn = np.zeros((4, n), np.float32), np.zeros((4, n), np.float32)
        A_ = np.radians(np.array(deg, np.float32))
        for j, f in enumerate((0.0, 0.3, 0.6, 0.85)):
            r = np.array(inner) * (1 - f) + np.maximum(outer, np.array(inner) + 0.004) * f
            O = np.column_stack((r * np.cos(A_), self.axis(zc) + r * np.sin(A_), np.full(n, self.z(1.2))))
            z = self.z(1.2) + self.cast(O, [(0.0, 0.0, 1.0)] * n, clear, 'world', False)
            for s in under:
                z = np.maximum(z, [s.over(a, float(q)) + lift for a, q in zip(deg, r)])
            z = np.array(z, np.float32)
            ring = abs(turn_from(deg[-1] + deg[1] - deg[0], deg[0])) < 1
            for _ in range(2 if ring else 5):
                q = np.pad(z, 1, mode='wrap' if ring else 'edge')
                z = 0.25 * q[:-2] + 0.5 * z + 0.25 * q[2:]
            Rn[j], Zn[j] = r, z
        low = np.array(floor, np.float32)
        for j in range(3, -1, -1):
            low = Zn[j] = np.maximum(Zn[j], low + 0.003)
        return Rn, Zn

    def _lay(self, deg, R, Z, thick, closed, over, bunch):
        """The columns of a shell: flat rolls side by side, each thickened inward where the next stands off from it."""
        rows, n = R.shape
        step = math.radians(abs(deg[1] - deg[0]))
        A_ = np.radians(np.array(deg, np.float32))
        nb = np.maximum(R - np.roll(R, 1, 1), R - np.roll(R, -1, 1))
        if not closed:
            nb[:, 0], nb[:, -1] = np.maximum(0, R[:, 0] - R[:, 1]), np.maximum(0, R[:, -1] - R[:, -2])
        nb = np.clip(nb, 0.0, 0.03)
        zb = np.maximum(Z - np.roll(Z, 1, 1), Z - np.roll(Z, -1, 1))
        if not closed:
            zb[:, 0], zb[:, -1] = np.maximum(0, Z[:, 0] - Z[:, 1]), np.maximum(0, Z[:, -1] - Z[:, -2])
        lie = np.zeros((rows, n), np.float32)   # 1 where the cloth lies flat over the shoulder, 0 where it hangs
        dr, dz = np.abs(np.diff(R, axis=0)), np.abs(np.diff(Z, axis=0))
        lie[:-1] = dr / np.maximum(dr + dz, 1e-5)
        zb = np.clip(zb, 0.0, 0.03) * lie
        out = []
        for k in range(n):
            pts, ds = [], []
            t = A_[k] + math.pi / 2
            for j in range(rows):
                oy = self.axis(float(Z[j, k]))  # the axis' own shift, in the column's turned frame
                r, q, h = float(R[j, k]), float(nb[j, k]) * 0.9, float(zb[j, k]) * 0.95
                pts.append((oy * math.sin(t), -(r - q * 0.5) + oy * math.cos(t), float(Z[j, k]) - h * 0.5))
                last = j == rows - 1
                ds.append((max(r * step * over, 0.012) * (0.85 if last else 1.0), (thick + q) * (0.8 if last else 1.0), thick * 1.25 + h))
            out.append(limb(pts, ds, turn=(0.0, 0.0, deg[k] + 90.0), blend=max(0.009, thick * 0.8)))
        out = [PD.group(out[k:k + bunch], blend=max(0.009, thick * 0.8)) for k in range(0, n, bunch)]     # (the time a list takes grows with its square)
        return Shell(self.axis, np.array(deg, np.float32), Z, R, thick, closed, out)

    def pleats(self, sh, spots, d=0.013, lift=-0.002, blend=0.009):
        """Gathers on a shell: at each (angle, height above, height below) a short ridge, fattest in the middle."""
        out = []
        for a, z0, z1 in spots:
            P = [sh.at(a + q, lerp(z0, z1, t), lift)[0] for t, q in ((0.0, 0.0), (0.35, 0.6), (0.7, -0.6), (1.0, 0.4))]
            out.append(limb(P, [d * 0.45, d, d * 0.9, d * 0.35], blend=blend))
        return out

    def gathers(self, sh, u, n=24, up=0.055, down=0.1, d=0.014, seed=0, a0=-180.0, a1=180.0):
        """The cloth bunched above and below the cord that ties it at height u."""
        rnd = random.Random(seed)
        z = self.z(u)
        sp = []
        for k in range(n):
            a = lerp(a0, a1, (k + rnd.uniform(0.2, 0.8)) / n)
            sp.append((a, z + up * rnd.uniform(0.6, 1.2), z + 0.008))
            sp.append((a + rnd.uniform(-1.5, 1.5), z - 0.008, z - down * rnd.uniform(0.5, 1.3)))
        return self.pleats(sh, sp, d)

    def pipes(self, sh, u, n=11, d=0.026, seed=0, a0=-180.0, a1=180.0, stop=0.02, clear=()):
        """The deep round folds a full skirt falls in from its tie at height u: each starts and ends where it will.
        clear: (angle, half width) of what is sewn on, which they pass by."""
        rnd = random.Random(seed)
        out = []
        for k in range(n):
            a = lerp(a0, a1, (k + rnd.uniform(0.15, 0.85)) / n)
            for c, half in clear:
                if abs(turn_from(a, c)) < half:
                    a = c + half * (1 if turn_from(a, c) >= 0 else -1)
            z0, z1 = self.z(u) - rnd.uniform(0.02, 0.12), sh.hem(a) + rnd.uniform(0.3, 1.6) * stop
            lean, q = rnd.uniform(-4, 4), d * rnd.uniform(0.75, 1.25)
            P = [sh.at(a + lean * t, lerp(z0, z1, t), -q * 0.2)[0] for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            out.append(limb(P, [q * 0.35, q * 0.8, q, q * 1.1, q * 0.95], blend=0.012))
        return out

    def creases(self, sh, spots, by=-0.004, d=0.014, blend=0.012):
        """Drag lines pulled across a shell: from (a, z) to (a, z), sagging between."""
        out = []
        for a0, z0, a1, z1 in spots:
            P = [sh.at(lerp(a0, a1, t), lerp(z0, z1, t) - 0.012 * math.sin(math.pi * t))[0] for t in (0.0, 0.33, 0.67, 1.0)]
            out.append(PD.raise_(limb(P, [d * 0.6, d, d, d * 0.5]), by=by, blend=blend))
        return out

    def tear(self, sh, a, height, width=0.02, lean=0.0):
        """A rent running up from a shell's hem."""
        z = sh.hem(a)
        p, o = sh.at(a, z + 0.004)
        q, _ = sh.at(a + lean, z + height)
        return PD.cut(limb([p - Vector((0, 0, 0.05)), p.lerp(q, 0.5) + Vector((0.003, 0, 0)), q], [width * 1.2, width * 0.7, 0.003]), blend=0.002)

    def edge(self, sh, side='hem', d=0.012, lift=-0.004, a0=None, a1=None, n=44, up=0.006, blend=0.003, seed=0):
        """The rolled edge of a shell: a hem turned under, or a neckline's band."""
        rnd = random.Random(seed)
        lo, hi = (float(sh.deg[0]), float(sh.deg[-1])) if a0 is None else (a0, a1)
        P = []
        for k in range(n):
            a = lerp(lo, hi, k / (n if sh.closed and a0 is None else n - 1))
            z = sh.hem(a) + up if side == 'hem' else sh.top(a) - up
            P.append(sh.at(a, z, lift)[0])
        for _ in range(2 if side == 'top' else 0):
            Q = P[:]
            for k in range(len(P)):
                if sh.closed and a0 is None or 0 < k < len(P) - 1:
                    P[k] = (Q[k - 1] + Q[k] * 2 + Q[(k + 1) % len(Q)]) / 4
        if sh.closed and a0 is None:
            P.append(P[0])
        ds = [d * rnd.uniform(0.86, 1.14) for _ in P]
        if sh.closed and a0 is None:
            ds[-1] = ds[0]
        return limb(P, ds, blend=blend)

    def patch(self, at, w, h, roll=0.0, seed=0, thick=0.008, n=7, stitch=0.017, L=0.013):
        """A square of other cloth sewn on. at(x, y, lift): the surface, x across and y up from the patch's middle (m).
        Returns (the patch, its stitches): two materials."""
        rnd = random.Random(seed)
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        corner = [(-w / 2 * rnd.uniform(0.85, 1.1), -h / 2 * rnd.uniform(0.85, 1.1)), (w / 2 * rnd.uniform(0.85, 1.1), -h / 2 * rnd.uniform(0.85, 1.1)),
                  (w / 2 * rnd.uniform(0.85, 1.1), h / 2 * rnd.uniform(0.85, 1.1)), (-w / 2 * rnd.uniform(0.85, 1.1), h / 2 * rnd.uniform(0.85, 1.1))]

        def pt(x, y, lift):
            return at(x * c - y * s, x * s + y * c, lift)

        def quad(u, v):
            (ax_, ay), (bx, by), (cx, cy), (dx, dy) = corner
            return (lerp(lerp(ax_, bx, u), lerp(dx, cx, u), v), lerp(lerp(ay, by, u), lerp(dy, cy, u), v))
        cloth = []
        for k in range(n):
            u = (k + 0.5) / n
            P = [pt(*quad(u, v), 0.003 + 0.0015 * math.sin(5 * v + k)) for v in (0.0, 0.25, 0.5, 0.75, 1.0)]
            q = w / n * 1.7
            cloth.append(limb(P, [(q, thick * 1.6, thick)] * 5, blend=0.003))
        rim = [pt(*quad(u, v), 0.0055) for u, v in ((0, 0), (0.5, 0), (1, 0), (1, 0.5), (1, 1), (0.5, 1), (0, 1), (0, 0.5))]
        for i in range(0, 8, 2):                # its turned edge
            cloth.append(limb([rim[i], rim[i + 1], rim[(i + 2) % 8]], 0.008, blend=0.002))
        sew = []
        for i in range(4):
            a, b = Vector((*corner[i], 0)), Vector((*corner[(i + 1) % 4], 0))
            e = b - a
            nrm = Vector((-e.y, e.x, 0)).normalized()
            m = max(2, int(e.length / stitch))
            for k in range(m):
                q = a + e * ((k + 0.5) / m) + e.normalized() * rnd.uniform(-0.002, 0.002)
                g = nrm * L * 0.5 * rnd.uniform(0.8, 1.35)
                j = e.normalized() * rnd.uniform(-0.003, 0.003)
                sew.append(limb([pt((q - g + j).x, (q - g + j).y, 0.002), pt(q.x, q.y, 0.011), pt((q + g - j).x, (q + g - j).y, 0.004)], 0.0052, blend=0.0008))
        return cloth, sew

    def on_shell(self, sh, a, z):
        """A patch's `at` on a shell, its middle at angle a and height z."""
        r = max(0.05, sh.radius(a, z))

        def at(x, y, lift):                     # stretched over the hollows, resting on the ridges
            b = a + math.degrees(x / r)
            near = [sh.radius(b + q, z + y) for q in (-5.0, -2.5, 0.0, 2.5, 5.0)]
            return sh.at(b, z + y, lift + 0.6 * (max(near) - near[2]))[0]
        return at

    # ------------------------------------------------------------------------------------------ sleeves
    def loose_sleeve(self, side, r=(0.074, 0.078, 0.07, 0.05), end=0.92, seed=0, sag=0.012, wrinkles=(3, 5, 5), cuff='band', deep=1.0):
        """A wide sleeve down a posed arm: hung a little below it, dragged into slanting wrinkles from the shoulder, at
        the crook of the elbow and above the cuff. r: its radius at the shoulder, over the elbow, below it and at the cuff.
        Returns (shapes, at): at(t, a) the surface point t of the way along (0 shoulder, 1 elbow, 2 wrist), a degrees
        round from the arm's outer side."""
        rnd = random.Random(seed + (1 if side == 'l' else 0))
        sh, el, wr = self.arm(side)
        s = 1.0 if side == 'l' else -1.0
        tip = el.lerp(wr, end)
        path = [sh, sh.lerp(el, 0.5) + Vector((0, 0.003, -0.2 * sag)), el + Vector((0, 0.004, -0.5 * sag)), el.lerp(tip, 0.45) + Vector((0, 0, -sag)), tip]
        rad = [r[0], lerp(r[0], r[1], 0.5), r[1], r[2], r[3]]
        core = [limb(path, [2 * q - 0.006 for q in rad], blend=0.004)]
        ts = [0.0, 0.5, 1.0, 1.45, 1.0 + end]

        def mid(t):
            p = Vector([float(np.interp(t, ts, [q[i] for q in path])) for i in range(3)])
            return p, float(np.interp(t, ts, rad))

        def axes(t):
            u = (mid(min(t + 0.12, 1.0 + end))[0] - mid(max(t - 0.12, 0.0))[0]).normalized()
            e1 = Vector((s, 0.0, 0.0)) - u * u.x * s
            e1.normalize()
            return u, e1, u.cross(e1) * s

        def at(t, a, lift=0.0):
            c, q = mid(t)
            u, e1, e2 = axes(t)
            g = math.radians(a)
            d = e1 * math.cos(g) + e2 * math.sin(g)
            return c + d * (q + lift)

        def arc(t, a, sweep, slant, d, k=6):
            P = []
            for i in range(k):
                x = i / (k - 1)
                P.append(at(t + slant * (x - 0.5), a + sweep * (x - 0.5), -0.003 * deep))
            return limb(P, [d * f for f in [0.35, 0.85] + [1.0] * (k - 4) + [0.8, 0.3]], blend=0.008)
        for k in range(wrinkles[0]):            # from the shoulder, dragged down and forward
            core.append(arc(0.24 + 0.17 * k, rnd.uniform(-60, 60) + 180 * (k % 2), rnd.uniform(120, 170), rnd.uniform(0.18, 0.34) * rnd.choice((1, -1)), 0.02 * deep))
        for k in range(wrinkles[1]):            # heaped in the crook of the elbow
            core.append(arc(0.76 + 0.115 * k, 180 + rnd.uniform(-30, 30) - 60 * (k % 2), rnd.uniform(150, 230), rnd.uniform(-0.12, 0.12), (0.019 + 0.003 * (k % 2)) * deep))
        for k in range(wrinkles[2]):            # pushed up over the cuff
            t = 1.0 + end - 0.07 - 0.095 * k
            core.append(arc(t, rnd.uniform(0, 360), rnd.uniform(220, 330), rnd.uniform(-0.07, 0.07), (0.019 - 0.0015 * k) * deep, 9))
        fa = tip - el
        q = r[3]
        seat = FM.seat(tip, fa)
        if cuff == 'band':
            core.append(PD.group([FM.ring(-0.004, q - 0.002, q - 0.002, 0.026, 0.012, n=16), FM.ring(0.008, q, q, 0.007, 0.012, n=16, blend=0.001)], blend=0.003, **seat))
        elif cuff == 'torn':
            sh_ = []
            for k in range(14):
                g = TAU * k / 14
                L = rnd.uniform(0.004, 0.032)
                sh_.append(limb([(q * 0.96 * math.cos(g), q * 0.96 * math.sin(g), -0.02), (q * math.cos(g), q * math.sin(g), L)], [(0.026, 0.026, 0.012), 0.009], blend=0.005))
            core.append(PD.group(sh_, blend=0.005, **seat))
        return core, at

    def rolled_cuff(self, side, t=0.5, r=0.056, h=0.05, seed=0):
        """A sleeve rolled back up the forearm: thick turns of cloth, one over the next."""
        rnd = random.Random(seed)
        sh, el, wr = self.arm(side)
        c = el.lerp(wr, t)
        out = []
        for k in range(3):
            ph = rnd.uniform(0, 360)
            q = r + 0.0035 * (k % 2)
            out.append(FM.ring(-h / 2 + h * k / 2, q, q, h * 0.52, 0.019, n=16, blend=0.0022, wave=lambda a, ph=ph: 0.005 * math.sin(math.radians(a + ph)) + 0.003 * math.sin(math.radians(3 * a + ph))))
        return PD.group(out, blend=0.003, **FM.seat(c, wr - el))

    # ------------------------------------------------------------------------------------------ cords
    def cord_belt(self, sh, u, d=0.02, lift=0.004, seed=0, wave=0.006, n=40, ends=(0.24, 0.17), a_knot=-72.0):
        """A rope tied round a shell at height u: two strands laid together, knotted off the front, its ends hanging frayed."""
        z = self.z(u)
        P = [sh.at(360.0 * k / n - 90.0, z + wave * math.sin(math.radians(360.0 * k / n * 1.0 + 30.0)), lift)[0] for k in range(n)]
        for _ in range(3):
            Q = P[:]
            P = [(Q[k - 1] + 2 * Q[k] + Q[(k + 1) % n]) / 4 for k in range(n)]
        out = FB.rope(P + [P[0]], d, seed, twist=d * 1.5)
        k0, o = sh.at(a_knot, z, lift + d * 0.5)
        t = Vector((-o.y, o.x, 0.0))
        out += [limb([k0 - t * d * 0.8 + Vector((0, 0, d * 0.5)), k0 + o * d * 0.45, k0 + t * d * 0.8 - Vector((0, 0, d * 0.5))], [d * 0.9, d * 1.15, d * 0.9], blend=0.0015),
                limb([k0 - t * d * 0.7 - Vector((0, 0, d * 0.6)), k0 + o * d * 0.7, k0 + t * d * 0.7 + Vector((0, 0, d * 0.6))], [d * 0.8, d * 0.95, d * 0.8], blend=0.0015)]
        rnd = random.Random(seed + 3)
        for i, L in enumerate(ends):
            e = 1.0 if i else -1.0
            pts = []
            for j in range(6):
                v = j / 5
                zz = z - 0.012 - L * v
                a = a_knot + e * (2.0 + 5.0 * v) + 1.5 * math.sin(4 * v + i)
                pts.append(sh.at(a, zz, lift + d * 0.55)[0])
            out += FB.rope(pts, d * 0.86, seed + i, twist=d * 1.3)
            tip = pts[-1]
            out.append(PD.ball(tip, d * 1.35, blend=0.002))
            for j in range(6):                  # frayed below its last knot
                g = Vector((rnd.uniform(-0.012, 0.012), rnd.uniform(-0.008, 0.008), -0.034 * rnd.uniform(0.7, 1.3)))
                out.append(limb([tip, tip + g * 0.5 + Vector((g.x * 0.3, 0, 0)), tip + g], [0.007, 0.0055, 0.003], blend=0.001))
        return out

    # ------------------------------------------------------------------------------------------ the legs
    def stockings(self, r=0.012, seed=0, t0=0.0, t1=1.02, sink=5):
        """Knitted hose gone slack: slid down the calf and heaped in rolls above the shoe."""
        rnd = random.Random(seed)
        lg, out = self.f['leg'], []
        for side in 'lr':
            kn, an = self.J['kn_' + side], self.J['an_' + side]
            d = an - kn
            L = d.length

            def rad(t):
                return float(np.interp(t, (0.0, 0.3, 0.75, 1.02), (lg[2], lg[3] + 0.002, lg[4] + 0.008, lg[4] + 0.007))) + r
            sh = [limb([(0, 0, L * t0), (0, 0.01, L * 0.3), (0, 0.003, L * 0.75), (0, 0, L * t1)], [2 * rad(t) for t in (t0, 0.3, 0.75, t1)])]
            for k in range(sink + 4):           # soft rolls, closer together the lower they are
                t = 0.96 - 0.055 * k - 0.004 * k * k
                e, ph, tl = rad(t) + 0.001, rnd.uniform(0, 360), rnd.uniform(0.004, 0.012)
                sweep = rnd.uniform(200, 330) if k > 1 else 360
                y0 = 0.01 * math.sin(math.pi * min(1.0, t * 1.6))
                ring = [(e * math.cos(math.radians(ph + q)), y0 + e * math.sin(math.radians(ph + q)), L * t + tl * math.sin(math.radians(2 * q + ph))) for q in [sweep * i / 11 for i in range(12)]]
                th = 0.017 - 0.0008 * k
                sh.append(limb(ring, [th * (0.4 if i in (0, 11) and sweep < 360 else 1.0) for i in range(12)], blend=0.007))
            for k in range(5):                  # and long slack folds on the calf
                a = rnd.uniform(0, TAU)
                P = [((rad(t) - 0.003) * math.cos(a + 0.5 * t), 0.008 + (rad(t) - 0.003) * math.sin(a + 0.5 * t), L * t) for t in (0.06, 0.25, 0.45, 0.6)]
                sh.append(limb(P, [0.008, 0.016, 0.017, 0.007], blend=0.009))
            out.append(PD.group(sh, blend=0.006, **FM.seat(kn, d)))
        return out

    def garter(self, side, t=0.1, w=0.026, grow=0.02):
        """A strip of rag tied under the knee."""
        lg = self.f['leg']
        kn, an = self.J['kn_' + side], self.J['an_' + side]
        L, s = (an - kn).length, 1.0 if side == 'l' else -1.0
        e = lg[2] + grow
        k = Vector((s * e * 0.55, -e * 0.86, L * t))
        return PD.group([FM.ring(L * t, e, e, w, 0.011, n=16, wave=lambda a: 0.005 * math.sin(math.radians(2 * a))), FM.ring(L * t + w * 0.3, e + 0.002, e + 0.002, 0.007, 0.01, n=16, blend=0.001),
                         PD.ball(k, (0.028, 0.022, 0.026), blend=0.002),
                         limb([k, k + Vector((s * 0.014, -0.012, 0.03)), k + Vector((s * 0.012, -0.006, 0.072))], [(0.018, 0.009, 0.014), (0.023, 0.008, 0.016), (0.018, 0.006, 0.012)], blend=0.002),
                         limb([k, k + Vector((-s * 0.016, -0.01, 0.026)), k + Vector((-s * 0.024, -0.004, 0.056))], [(0.018, 0.009, 0.014), (0.022, 0.008, 0.016), (0.016, 0.006, 0.012)], blend=0.002)],
                        blend=0.0025, **FM.seat(kn, an - kn))

    def clogs(self, seed=0):
        """Wooden clogs, hewn from one block: a heel, a hollow under the arch, a blunt toe turned up, the mouth worn round."""
        rnd = random.Random(seed)
        fl, fb = self.f['foot']
        k, w = fl / 0.27, fb / 0.10
        out = []
        for side, s in (('l', 1.0), ('r', -1.0)):
            an = self.J['an_' + side]

            def P(x, y, z):
                return (x * w, y * k, z)
            sh = [limb([P(0, 0.048, 0.052), P(0, -0.02, 0.052), P(s * 0.003, -0.095, 0.05), P(s * 0.002, -0.165, 0.043), P(-s * 0.004, -0.215, 0.05), P(-s * 0.006, -0.252, 0.078)],
                       [(0.104 * w, 0.085 * k, 0.094), (0.11 * w, 0.09 * k, 0.104), (0.134 * w, 0.1 * k, 0.094), (0.118 * w, 0.08 * k, 0.074), (0.066 * w, 0.045 * k, 0.05), (0.022, 0.022, 0.024)]),
                  PD.slab([(x * w, y * k) for x, y in ((-0.047, 0.08), (0.047, 0.08), (0.051, 0.02), (0.046, -0.03), (0.063, -0.1), (0.058, -0.165), (0.03, -0.212), (-0.03, -0.212), (-0.058, -0.165), (-0.063, -0.1), (-0.046, -0.03), (-0.051, 0.02))],
                          0.034, on='xy', corner=0.008, round=0.004, at=(0, 0, 0.017), blend=0.002),
                  PD.cut(limb([P(-0.2, -0.018, 0.0), P(0.2, -0.018, 0.0)], (0.05, 0.05 * k, 0.034)), blend=0.002),         # between heel and tread
                  limb([P(0, -0.085, 0.1), P(0, -0.14, 0.083), P(0, -0.2, 0.073), P(-s * 0.005, -0.25, 0.084)], [0.014, 0.018, 0.016, 0.01], blend=0.012)]   # the keel along the toe
            lip = [P(0.049 * math.cos(a), -0.002 + 0.072 * math.sin(a), 0.1 + 0.008 * math.sin(a) ** 2 - 0.004 * math.sin(a)) for a in [TAU * i / 18 for i in range(18)]]
            sh.append(limb(lip + [lip[0]], (0.02, 0.02, 0.018), blend=0.003))
            sh.append(PD.cut(limb([P(0, 0.026, 0.108), P(0, -0.03, 0.108)], (0.08 * w, 0.08 * k, 0.07)), blend=0.003))
            for i in range(7):                  # hewn, not turned: flats down its sides
                x, y = rnd.choice((-1, 1)) * rnd.uniform(0.045, 0.062), rnd.uniform(-0.18, 0.03)
                sh.append(PD.raise_(PD.ball(P(x, y, rnd.uniform(0.05, 0.08)), (0.03, 0.05, 0.035)), by=-0.0035, blend=0.01))
            if s > 0:                           # one has split along the grain
                sh.append(PD.raise_(limb([P(0.034, -0.1, 0.06), P(0.03, -0.14, 0.06), P(0.034, -0.19, 0.06)], [(0.0055, 0.02, 0.08), (0.004, 0.02, 0.08), (0.002, 0.02, 0.08)]), by=-0.007, blend=0.002))
            out.append(PD.group(sh, blend=0.006, at=(an.x, an.y, 0.0), turn=(0.0, 0.0, 9.0 * s)))
        return out

    def foot_rags(self, seed=0):
        """Feet bound in strips of old blanket: turn over turn from the toes to the ankle, the ends tucked. Returns
        (the rags, the hide soles, the thongs that hold them): three materials."""
        rnd = random.Random(seed)
        fl, fb = self.f['foot']
        k, w = fl / 0.27, fb / 0.10
        lg = self.f['leg']
        rag, sole, thong = [], [], []
        for side, s in (('l', 1.0), ('r', -1.0)):
            an = self.J['an_' + side]
            seat = dict(at=(an.x, an.y, 0.0), turn=(0.0, 0.0, 8.0 * s))

            def top(y):                     # the bound foot's height and half width along its length (y toward the toe is -)
                return float(np.interp(-y / k, (-0.05, 0.03, 0.08, 0.14, 0.2), (0.1, 0.112, 0.092, 0.07, 0.056))), float(np.interp(-y / k, (-0.05, 0.03, 0.1, 0.15, 0.2), (0.046, 0.05, 0.06, 0.06, 0.046))) * w
            sh = [limb([(0, 0.03 * k, 0.05), (0, -0.04 * k, 0.056), (0, -0.12 * k, 0.045), (0, -0.182 * k, 0.038)],
                       [(0.092 * w, 0.085 * k, 0.084), (0.1 * w, 0.09 * k, 0.096), (0.118 * w, 0.09 * k, 0.066), (0.1 * w, 0.062 * k, 0.05)])]
            m = 6
            for i in range(m):              # each turn slants over the instep, thick at its leading edge
                y = lerp(-0.185, 0.0, i / (m - 1)) * k
                sl = (0.02 + 0.006 * i) * (1 if i % 2 else -1) * rnd.uniform(0.7, 1.2)
                P = []
                for j in range(9):
                    a = math.pi * (-0.12 + 1.24 * j / 8)
                    h, hw = top(y + sl * math.cos(a) * 0.5)
                    P.append(((hw + 0.004) * math.cos(a), y + sl * math.cos(a) - 0.012 * math.sin(a), 0.016 + (h - 0.012) * max(0.0, math.sin(a)) ** 0.8))
                q = rnd.uniform(0.036, 0.046)
                sh.append(limb(P, (0.014, q * k, 0.014), blend=0.0025))
                sh.append(limb([(x * 1.02, yy - q * k * 0.45, z + 0.003) for x, yy, z in P], 0.009, blend=0.002))
            up = (self.J['kn_' + side] - an).normalized()
            rag.append(PD.group(sh, blend=0.003, **seat))
            r = lg[4] + 0.021               # and round the ankle, over the ends of the leg's own bands
            ring = []
            for i in range(3):
                ph = rnd.uniform(0, 360)
                wv = (lambda a, ph=ph: 0.01 * math.sin(math.radians(a + ph)))
                ring += [FM.ring(-0.01 + 0.03 * i, r + 0.004 - 0.002 * i, r + 0.007 - 0.002 * i, 0.04, 0.014, n=16, blend=0.002, wave=wv), FM.ring(0.005 + 0.03 * i, r + 0.007 - 0.002 * i, r + 0.01 - 0.002 * i, 0.009, 0.01, n=16, blend=0.0015, wave=wv)]
            rag.append(PD.group(ring + [limb([(0, 0, -0.03), (0, 0, 0.08)], 2 * r)], blend=0.003, **FM.seat(an, up)))
            e = Vector((s * (r + 0.006), -0.02, 0.02))
            rag.append(PD.group([limb([e, e + Vector((s * 0.018, -0.006, -0.02)), e + Vector((s * 0.02, -0.004, -0.06))], [(0.012, 0.026, 0.02), (0.01, 0.03, 0.02), (0.007, 0.022, 0.014)], blend=0.002)], **FM.seat(an, up)))     # an end worked loose
            sl_ = [(x * w, y * k) for x, y in ((-0.045, 0.07), (0.045, 0.07), (0.05, 0.0), (0.064, -0.11), (0.06, -0.17), (0.036, -0.216), (-0.036, -0.216), (-0.06, -0.17), (-0.064, -0.11), (-0.05, 0.0))]
            sole.append(PD.group([PD.slab(sl_, 0.02, on='xy', corner=0.02, round=0.01, at=(0, 0, 0.011)),
                                  *[PD.cut(limb([(x * 1.08, y, 0.0), (x * 0.86, y * 0.99, 0.0)], [(0.014, 0.014, 0.06), (0.004, 0.004, 0.06)]), blend=0.002) for x, y in sl_[1:5] + sl_[7:]]], blend=0.003, **seat))
            tp = []
            for y0, y1 in ((-0.16, -0.085), (-0.085, -0.16), (-0.095, -0.01), (-0.01, -0.095)):     # crossed over the instep
                P = []
                for j in range(7):
                    a = math.pi * (0.02 + 0.96 * j / 6)
                    y = lerp(y0, y1, j / 6) * k
                    h, hw = top(y)
                    P.append(((hw + 0.013) * math.cos(a), y - 0.012 * math.sin(a), 0.02 + (h + 0.002) * max(0.0, math.sin(a)) ** 0.8))
                tp.append(limb(P, 0.0085))
            thong.append(PD.group(tp, blend=0.001, **seat))
            q = r + 0.016
            thong.append(PD.group([FM.ring(0.036, q, q + 0.003, 0.009, 0.009, n=16, wave=lambda a: 0.01 * math.sin(math.radians(a + 60))), FM.ring(0.018, q + 0.002, q + 0.005, 0.009, 0.009, n=16, wave=lambda a: -0.008 * math.sin(math.radians(a))),
                                   PD.ball((s * 0.02, -q - 0.004, 0.028), 0.018), limb([(s * 0.02, -q - 0.004, 0.028), (s * 0.036, -q - 0.012, 0.01), (s * 0.04, -q - 0.012, -0.022)], [0.008, 0.008, 0.006]),
                                   limb([(s * 0.02, -q - 0.004, 0.028), (s * 0.004, -q - 0.012, 0.012), (s * 0.0, -q - 0.012, -0.014)], [0.008, 0.008, 0.006])], blend=0.0015, **FM.seat(an, up)))
        return rag, sole, thong

    # ------------------------------------------------------------------------------------------ hands
    def open_palm(self, side, direction=None, palm=None, curl=0.35, spread=1.0, size=1.0, wrist=None):
        """An empty hand: the palm with the heel of the thumb, four fingers of three joints each, a thumb. direction: where
        the fingers point (the forearm's way if None); palm: what it faces; curl: 0 flat, 1 closed."""
        wr, el = self.J['wr_' + side], self.J['el_' + side]
        s = 1.0 if side == 'l' else -1.0
        d = Vector(direction).normalized() if direction is not None else (wr - el).normalized()
        p = Vector(palm) if palm is not None else Vector((-s, 0.25, 0.0))
        k, th = self.hs * size, -s          # in hand_frame's axes: Z along the hand, the palm toward -Y

        def V(x, y, z):
            return Vector((x * th, y, z)) * k

        def D(*q):
            return tuple(c * k for c in q)
        out = [PD.ball(V(0.002, 0.004, 0.05), D(0.084, 0.034, 0.104)), limb([V(0, 0, -0.025), V(0, 0.001, 0.028)], D(0.056, 0.042, 0.03)),
               PD.ball(V(0.026, -0.012, 0.034), D(0.036, 0.03, 0.062), blend=0.008), PD.ball(V(-0.028, -0.009, 0.04), D(0.028, 0.024, 0.07), blend=0.008)]
        for x0, L, sp in ((-0.0325, 0.066, -0.16), (-0.011, 0.079, -0.05), (0.011, 0.083, 0.05), (0.0325, 0.075, 0.15)):
            i = (x0 + 0.0325) / 0.065
            b = Vector((x0, 0.003, 0.092 + 0.006 * math.sin(math.pi * i)))
            P, a = [b - Vector((0, 0, 0.012)), b], 0.0
            for f, g in ((0.42, 0.5), (0.32, 0.8), (0.26, 0.7)):
                a += curl * g * (1.35 - 0.35 * i)
                b = b + Vector((sp * spread * f * L, -math.sin(a) * f * L, math.cos(a) * f * L))
                P.append(b)
            out.append(limb([V(*q) for q in P], [c * k for c in (0.021, 0.0215, 0.0195, 0.0175, 0.0135)], blend=0.0025))
            out.append(PD.ball(V(x0, 0.009, 0.09), 0.02 * k, blend=0.005))      # the knuckle
        c = 0.4 + 0.6 * curl
        out.append(limb([V(0.03, -0.004, 0.018), V(0.053, -0.014 * c, 0.05), V(0.06, -0.034 * c, 0.078), V(0.056, -0.05 * c, 0.1)], [q * k for q in (0.03, 0.025, 0.021, 0.0155)], blend=0.005))
        return PD.group(out, blend=0.005, at=tuple(wrist if wrist is not None else wr), turn=FM.hand_frame((0, 0, 0), d, None, p)['turn'])

    # ------------------------------------------------------------------------------------------ over the shoulders
    def fringe(self, sh, a0, a1, step=0.022, L=0.05, d=0.0075, seed=0, lift=-0.003):
        """The knotted fringe along a shawl's hem."""
        rnd = random.Random(seed)
        out, a = [], a0
        while a < a1:
            z = sh.hem(a)
            p, o = sh.at(a, z + 0.006, lift)
            ln = L * rnd.uniform(0.65, 1.2)
            t = Vector((-o.y, o.x, 0.0)) * rnd.uniform(-0.007, 0.007)
            out.append(limb([p, p + Vector((0, 0, -0.012)) + o * 0.003], [d * 1.25, d * 1.5], blend=0.002))
            for e in (-1.0, 1.0):
                g = Vector((-o.y, o.x, 0.0)) * 0.004 * e
                out.append(limb([p + Vector((0, 0, -0.012)), p + Vector((0, 0, -0.5 * ln)) + t * 0.5 + g + o * 0.003, p + Vector((0, 0, -ln)) + t + g * 1.6], [d, d * 0.8, d * 0.45], blend=0.001))
            a += math.degrees(step / max(0.1, sh.radius(a, z))) * rnd.uniform(0.85, 1.2)
        return out

    def cowl(self, z, rx, ry, seed=0, d=0.05, y=0.0, turns=3, bag=True):
        """A hood pushed back: its opening lying in heavy rolls round the neck, its bag slumped behind."""
        rnd = random.Random(seed)
        cy = self.axis(z) + y
        out = []
        for k in range(turns):
            g = 1.0 - 0.16 * k
            ph = rnd.uniform(0, TAU)
            P, ds = [], []
            for i in range(20):
                a = TAU * i / 20
                back = 0.5 + 0.5 * math.sin(a)          # 1 behind, 0 before
                q = d * (0.72 + 0.4 * back) * (1.0 + 0.12 * math.sin(3 * a + ph))
                P.append((rx * g * math.cos(a), cy + ry * g * math.sin(a) + 0.012 * back, z + 0.021 * k + 0.034 * back - 0.014 * (1 - back) + 0.005 * math.sin(2 * a + ph)))
                ds.append((q, q, q * 0.95))
            out.append(limb(P + [P[0]], ds + [ds[0]], blend=0.004))
            for off in (-0.18, 0.26):                   # creases along each roll
                C = [(x * (1 + 0.42 * s_[0] / rx), cy + (yy - cy) * (1 + 0.42 * s_[1] / ry), zz + off * s_[2]) for (x, yy, zz), s_ in zip(P, ds)]
                i0 = rnd.randrange(20)
                out.append(PD.raise_(limb([C[(i0 + i) % 20] for i in range(13)], 0.008), by=-0.004, blend=0.006))
        if bag:
            b = Vector((0.0, cy + ry, z + 0.02))
            out += [limb([b + Vector((0.012, -0.01, 0.045)), b + Vector((0.015, 0.045, 0.02)), b + Vector((0.02, 0.066, -0.05)), b + Vector((0.026, 0.06, -0.12))], [(0.17, 0.06, 0.05), (0.17, 0.07, 0.07), (0.13, 0.06, 0.08), (0.05, 0.036, 0.05)], blend=0.012),
                    *[limb([b + Vector((x, 0.0, 0.06)), b + Vector((x * 1.05, 0.082, 0.02)), b + Vector((x * 0.7 + 0.01, 0.098, -0.06))], [0.012, 0.024, 0.014], blend=0.01) for x in (-0.055, -0.01, 0.05)]]
        return out

    # ------------------------------------------------------------------------------------------ on the head
    def head_cloth(self, H, look, kind='kerchief', clear=0.012, seed=0):
        """What a villager ties over the hair, laid on that very head: 'kerchief' (knotted under the chin) or
        'coif' (a close linen cap, its strings hanging). Returns shapes in the figure."""
        from . import face as F
        from . import looks as LK
        rnd = random.Random(seed)
        L = F.Layout(LK.settings(look), look['crooked'])
        seat, s = self.head(H)
        y0 = 0.012

        def ray(th, z):
            t = math.radians(th)
            r = np.linspace(0.17, 0.0, 341)
            P = np.column_stack((r * math.sin(t), y0 - r * math.cos(t), np.full(341, z))).astype(np.float32)
            v = np.nonzero(F.field(P, L) < 0.0)[0]
            return float(r[v[0]]) if len(v) else 0.0
        zs = (-0.125, -0.1, -0.08, -0.055, -0.03, 0.0, 0.02, 0.04, 0.06, 0.08, 0.095)
        rows = []
        for z in zs:
            sd = max(ray(90, z), ray(75, z) * 0.98, ray(105, z) * 0.98)
            f = min(ray(0, z), 0.104 if z > -0.04 else 0.1)
            rows.append([z, sd, f, ray(180, z)])
        for r in rows:                          # over the ears, not into the hollow of the neck behind them
            if -0.09 < r[0] < 0.03:
                r[1] = max(r[1], 0.96 * max(q[1] for q in rows if -0.05 < q[0] < 0.01))
        if kind != 'kerchief':
            rows = [r for r in rows if r[0] > -0.09]
        col = np.linspace(0.14, 0.05, 181)
        cap = float(col[np.nonzero(F.field(np.column_stack((np.zeros(181), np.full(181, 0.02), col)).astype(np.float32), L) < 0.0)[0][0]])
        if kind == 'kerchief':                  # over the hair, which is fitted under a helm's bowl (looks.build_head helm)
            (_, cy, cz), (bx, by, bz) = F.HELM_C, F.HELM_R
            cap = max(cap, cz + bz - clear * 0.5)
            for r in rows:
                q = math.sqrt(max(0.0, 1.0 - ((r[0] - cz) / bz) ** 2)) if r[0] > -0.03 else 0.0
                r[1:] = [max(r[1], bx * q - clear * 0.6), max(r[2], (by * q - cy + y0) - clear * 0.6), max(r[3], (by * q + cy - y0) - clear * 0.6)]

        def at(x, z, lift=0.0, back=False):
            """On the cloth before (or behind) x at height z."""
            sd, f, b = (float(np.interp(z, [r[0] for r in rows], [r[i] for r in rows])) + clear + lift for i in (1, 2, 3))
            ry, oy = (f + b) / 2, (b - f) / 2
            q = math.sqrt(max(0.0, 1.0 - min(1.0, abs(x) / sd) ** 2))
            return Vector((x, y0 + oy + (ry * q if back else -ry * q), z))

        def side(th, z, lift=0.0):
            sd, f, b = (float(np.interp(z, [r[0] for r in rows], [r[i] for r in rows])) + clear + lift for i in (1, 2, 3))
            t = math.radians(th)
            return Vector((sd * math.sin(t), y0 + (b - f) / 2 - (f + b) / 2 * math.cos(t), z))

        def crown(x, y, lift=0.0):
            """On top of the cloth over (x, y)."""
            tab = [(r[0], r[1] + clear, (r[2] + r[3]) / 2 + clear, y0 + (r[3] - r[2]) / 2) for r in rows] + [(cap + clear, 0.03, 0.036, y0 + 0.004)]
            for z in np.linspace(cap + clear, 0.0, 60):
                rx, ry, oy = (float(np.interp(z, [q[0] for q in tab], [q[i] for q in tab])) for i in (1, 2, 3))
                if (x / rx) ** 2 + ((y - oy) / ry) ** 2 <= 1.0:
                    return Vector((x, y, float(z) + lift))
            return Vector((x, y, 0.0))

        def S(p):
            return tuple(float(c) * s for c in p)
        body = [limb([S((0, y0 + (r[3] - r[2]) / 2, r[0])) for r in rows] + [S((0, y0 + 0.004, cap + clear - 0.012))],
                     [tuple(q * s for q in (2 * (r[1] + clear), r[2] + r[3] + 2 * clear, 0.024)) for r in rows] + [tuple(q * s for q in (0.062, 0.076, 0.024))])]
        out = []

        def curve(P, d, **kw):
            def big(q):
                return tuple(c * s for c in q) if isinstance(q, tuple) else q * s
            return limb([S(p) for p in P], [big(q) for q in d] if isinstance(d, list) else d * s, **kw)
        if kind == 'kerchief':
            opening = [(0.0, 0.05), (0.03, 0.048), (0.052, 0.032), (0.06, 0.004), (0.059, -0.03), (0.051, -0.06), (0.036, -0.085), (0.018, -0.099), (0.0, -0.103)]
        else:
            opening = [(0.0, 0.062), (0.034, 0.058), (0.058, 0.038), (0.068, 0.004), (0.069, -0.03), (0.062, -0.062), (0.05, -0.12), (0.0, -0.13)]
        poly = [(x * s, z * s) for x, z in opening] + [(-x * s, z * s) for x, z in reversed(opening[1:-1])]
        mass = body + [PD.cut(PD.slab(poly, 0.4 * s, on='xz', at=S((0, -0.2 + 0.004, 0))), blend=0.002)]
        rim = [at(x, z, 0.0) for x, z in opening]
        rim = rim + [Vector((-p.x, p.y, p.z)) for p in reversed(rim[1:-1])] + [rim[0]] if kind == 'kerchief' else [Vector((-p.x, p.y, p.z)) for p in reversed(rim[1:6])] + rim[:6]
        if kind == 'kerchief':
            for sd in (-1.0, 1.0):              # drawn tight from the crown to the knot: folds down past the ears
                for k in range(5):
                    th = 62.0 + 20.0 * k
                    P = [side(sd * th * f, z, 0.0) for f, z in ((1.05, 0.075), (1.0, 0.04), (0.98, -0.01), (0.94, -0.055), (0.78, -0.095))]
                    mass.append(curve(P, [0.005, 0.011, 0.014, 0.014, 0.008], blend=0.008 * s))
            for x in (-0.034, 0.004, 0.04):     # and drawn back over the crown
                mass.append(curve([crown(x * q, y, -0.0025) for q, y in ((0.7, -0.08), (0.9, -0.055), (1.15, -0.015), (1.35, 0.03), (1.4, 0.07))], [0.004, 0.0095, 0.012, 0.011, 0.005], blend=0.008))
            mass.append(curve(rim, 0.0115, blend=0.003))
            k0 = at(0.0, -0.11, 0.006)
            mass += [PD.ball(S(k0), 0.034 * s, blend=0.004), curve([k0 + Vector((-0.017, 0.0, 0.01)), k0 + Vector((0, -0.013, 0)), k0 + Vector((0.016, -0.002, -0.009))], [0.018, 0.025, 0.018], blend=0.0015)]
            for e, ln in ((-1.0, 0.075), (1.0, 0.095)):     # its two ends
                for j in range(2):
                    mass.append(curve([k0 + Vector((e * 0.006, -0.004, -0.006)), k0 + Vector((e * (0.026 + 0.012 * j), -0.016 + 0.006 * j, -0.45 * ln)), k0 + Vector((e * (0.03 + 0.022 * j), -0.018 + 0.01 * j, -ln * (1 - 0.14 * j)))],
                                      [(0.018, 0.012, 0.016), (0.03, 0.011, 0.024), (0.022, 0.007, 0.016)], blend=0.003))
            b = at(0.0, -0.06, -0.004, back=True)
            mass += [curve([b, b + Vector((0.004, 0.02, -0.05)), b + Vector((0.01, 0.03, -0.115)), b + Vector((0.014, 0.036, -0.16))], [(0.12, 0.03, 0.06), (0.13, 0.026, 0.06), (0.08, 0.022, 0.05), (0.02, 0.014, 0.03)], blend=0.012)]
        else:
            z1 = -0.062
            mass.append(PD.cut(PD.slab([(-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3)], 0.2, on='xy', at=(0, 0, z1 * s - 0.1), turn=(-10, 0, 0)), blend=0.002))
            mass.append(curve(rim, 0.009, blend=0.002))
            nape = [side(th, z1 + 0.002 - 0.17 * (side(th, z1).y), 0.0005) for th in (66, 90, 115, 140, 165, 180, 195, 220, 245, 270, 294)]
            mass.append(curve(nape, 0.009, blend=0.002))
            for x, y in ((-0.045, -0.02), (0.0, 0.015), (0.04, -0.035), (0.01, -0.058)):     # slack over the crown
                mass.append(curve([crown(x - 0.024, y - 0.006, -0.004), crown(x, y, -0.0035), crown(x + 0.026, y + 0.005, -0.004)], [0.006, 0.012, 0.006], blend=0.012))
            for k in range(7):                  # crumpled where it is drawn in at the nape and the temple
                th = rnd.choice((1, -1)) * rnd.uniform(75, 170)
                P = [side(th, -0.045), side(th + rnd.uniform(-6, 6), -0.015), side(th + rnd.uniform(-10, 10), 0.03)]
                mass.append(curve(P, [0.009, 0.011, 0.004], blend=0.007))
            for e in (-1.0, 1.0):               # its strings, untied
                q = Vector((e * 0.061, at(0.061, -0.055).y, -0.058))
                out.append(PD.group([curve([q, q + Vector((e * 0.004, -0.012, -0.03)), q + Vector((-e * 0.006, -0.02, -0.075)), q + Vector((e * 0.004, -0.028, -0.125 - 0.02 * e))], [0.009, 0.0075, 0.007, 0.006]),
                                     PD.ball(S(q + Vector((e * 0.004, -0.028, -0.127 - 0.02 * e))), 0.011 * s)], blend=0.001))
        out.insert(0, PD.group(mass + [PD.raise_(PD.ball(S((0, 0.01, 0.03)), 0.5 * s), by=0.0012, rough=0.03, blend=0.03)], blend=0.006 * s))
        return [PD.group(out, blend=0.002, **seat)]


# ------------------------------------------------------------------------------------------------ what they carry
def sack(c, a=0.145, b=0.108, h=0.118, seed=0, tilt=(-6.0, 0.0, 6.0)):
    """What could be carried, knotted up in a cloth: a sagging bundle, every fold run up into the knot. Returns (the
    cloth, a loaf in it): two materials; `at` lies on its front for a patch."""
    rnd = random.Random(seed)

    def E(ph, ps, g=0.0):
        """On the bundle at azimuth ph, ps degrees down from the top."""
        p, q = math.radians(ph), math.radians(ps)
        sag = 1.0 + 0.1 * smooth(60, 120, ps)
        return Vector(((a + g) * math.sin(q) * math.cos(p) * sag, (b + g) * math.sin(q) * math.sin(p) * sag, (h + g) * math.cos(q) - 0.008))
    sh = [PD.ball((0, 0, -0.008), (2 * a, 2 * b, 2 * h)), PD.ball((-0.055, -0.012, -0.045), (0.18, 0.18, 0.15), blend=0.03), PD.ball((0.062, -0.006, -0.03), (0.17, 0.19, 0.17), blend=0.03),
          PD.ball((0.02, -0.03, 0.03), (0.16, 0.16, 0.12), blend=0.03)]
    kx, ky, kz = 0.006, -0.022, h + 0.012
    for k in range(17):                         # the folds
        ph = 360.0 * (k + rnd.uniform(-0.25, 0.25)) / 17
        end = rnd.uniform(62, 112)
        P = [Vector((kx + 0.012 * math.cos(math.radians(ph)), ky + 0.01 * math.sin(math.radians(ph)), kz - 0.012))] + [E(ph + rnd.uniform(-4, 4), q, 0.002) for q in (24, lerp(24, end, 0.45), end)]
        d = rnd.uniform(0.017, 0.026)
        sh.append(limb(P, [0.016, d * 0.9, d, 0.006], blend=0.011))
    sh.append(limb([(kx, ky, kz - 0.04), (kx, ky, kz)], [0.075, 0.04], blend=0.02))
    sh += [limb([(kx - 0.024, ky, kz + 0.01), (kx, ky - 0.02, kz + 0.006), (kx + 0.024, ky, kz - 0.002)], [0.024, 0.034, 0.024], blend=0.003),
           limb([(kx - 0.016, ky + 0.01, kz - 0.006), (kx + 0.004, ky - 0.006, kz + 0.022), (kx + 0.02, ky + 0.012, kz + 0.008)], [0.022, 0.03, 0.022], blend=0.002)]
    for sx, dx, dy, dz in ((-1.0, 0.105, -0.03, 0.012), (1.0, 0.095, -0.05, -0.004), (-1.0, 0.05, 0.04, 0.05), (1.0, 0.055, 0.035, 0.045)):       # its four corners
        m = Vector((kx, ky, kz + 0.006))
        for j in (0, 1):
            q = Vector((sx * dx, dy + 0.02 * j, dz + 0.014 * j))
            sh.append(limb([m, m + q * 0.45 + Vector((0, 0, 0.022)), m + q * (1.0 - 0.16 * j)], [(0.024, 0.024, 0.02), (0.044, 0.034, 0.014), (0.022, 0.016, 0.008)], blend=0.004))
    for ph0, ps0, ph1, ps1 in ((-120, 84, -60, 100), (-150, 100, -95, 116), (-70, 72, -30, 92)):       # the weight dragging across it
        sh.append(PD.raise_(limb([E(ph0, ps0), E((ph0 + ph1) / 2, (ps0 + ps1) / 2 + 9), E(ph1, ps1)], [0.01, 0.018, 0.01]), by=-0.005, blend=0.014))
    seat = dict(at=tuple(c), turn=tilt)
    from mathutils import Euler
    M = Euler([math.radians(q) for q in tilt]).to_matrix()

    def at(x, y, lift):
        ph = -90.0 + math.degrees(x / a) - 12.0
        return Vector(c) + M @ E(ph, 88.0 - math.degrees(y / h), lift + 0.004)
    return [PD.group(sh, blend=0.006, **seat)], at


def loaf(at, size=(0.15, 0.1, 0.072), turn=(0, 0, 0), seed=0):
    """A coarse round loaf, slashed and cracked."""
    a, b, c = size
    sh = [PD.ball((0, 0, 0), size), PD.raise_(PD.ball((0, 0, 0), (a * 1.4, b * 1.4, c * 1.4)), by=0.002, rough=0.018, blend=0.01)]
    for k in (-1, 0, 1):
        x = k * a * 0.24
        sh.append(PD.raise_(limb([(x - 0.012, -b * 0.34, c * 0.42), (x, 0, c * 0.5), (x + 0.012, b * 0.34, c * 0.42)], [(0.006, 0.012, 0.02), (0.011, 0.012, 0.02), (0.006, 0.012, 0.02)]), by=-0.006, blend=0.005))
    return PD.group(sh, blend=0.004, at=tuple(at), turn=turn)


def basket(c, rx=0.15, ry=0.115, z0=-0.1, z1=0.055, seed=0, tilt=(-7.0, 0.0, 4.0), ribs=20, rows=9):
    """A willow basket: weavers in and out of its ribs, a plaited rim. Returns (the willow, seat): what lies in it is
    seated with the same `seat`."""
    rnd = random.Random(seed)
    seat = dict(at=tuple(c), turn=tilt)

    def g(z):
        t = (z - z0) / (z1 - z0)
        return 0.8 + 0.2 * t + 0.045 * math.sin(math.pi * t)
    sh = [PD.group([FM.tube([(z0 + 0.006, rx * 0.79, ry * 0.79), (0.5 * (z0 + z1), rx * g(0.5 * (z0 + z1)) - 0.007, ry * g(0.5 * (z0 + z1)) - 0.007), (z1 - 0.004, rx - 0.007, ry - 0.007)], 0.01),
                    PD.cut(FM.tube([(z1 - 0.035, rx * 0.88, ry * 0.86), (z1 + 0.05, rx * 0.93, ry * 0.92)], 0.01))], blend=0.001)]
    m = ribs * 4
    for r in range(rows):
        z = lerp(z0 + 0.008, z1 - 0.012, r / (rows - 1))
        P = []
        j = [rnd.uniform(-0.0012, 0.0012) for _ in range(m)]
        for k in range(m):
            t = TAU * k / m
            o = 0.0048 * math.cos(ribs * t / 2 + math.pi * r)
            P.append(((rx * g(z) + o) * math.cos(t), (ry * g(z) + o) * math.sin(t), z + j[k]))
        sh.append(limb(P + [P[0]], (0.0125, 0.0125, 0.0165), blend=0.0008))
    for k in range(ribs):
        t = TAU * (k + 0.5) / ribs
        sh.append(limb([(rx * g(z) * math.cos(t), ry * g(z) * math.sin(t), z) for z in (z0, 0.5 * (z0 + z1), z1)], 0.0125, blend=0.001))
    for h in range(3):                          # the rim: three rods laid over one another
        P = []
        for k in range(48):
            t = TAU * k / 48
            q = 9 * t + h * TAU / 3
            P.append(((rx + 0.007 * math.cos(q)) * math.cos(t), (ry + 0.007 * math.cos(q)) * math.sin(t), z1 + 0.008 * math.sin(q)))
        sh.append(limb(P + [P[0]], 0.0135, blend=0.0008))
    return [PD.group(sh, blend=0.001, **seat)], seat


def lining(seat, rx=0.15, ry=0.115, z1=0.055, a0=262.0, a1=432.0, n=34, seed=0):
    """A cloth lining a basket, turned out over one side of its rim and hanging there in a few limp folds."""
    rnd = random.Random(seed)
    p = rnd.uniform(0, TAU)
    out = []
    for k in range(n):
        f = k / (n - 1)
        a = math.radians(lerp(a0, a1, f))
        c, s = math.cos(a), math.sin(a)
        w = 0.0085 * math.sin(p + 17.0 * f + 1.5 * math.sin(7.0 * f)) + 0.003 * math.sin(37.0 * f)       # its folds, in and out
        drop = 0.06 + 0.045 * math.sin(math.pi * f) ** 2 - 0.02 * abs(math.sin(8.0 * f + 1.0)) - 0.6 * w       # its corner hangs lowest
        e = math.hypot(rx * c, ry * s)
        th = math.degrees(math.atan2(ry * s, rx * c))
        P = [(0, -(e - 0.06), z1 + 0.002), (0, -(e - 0.025), z1 + 0.009 + w * 0.3), (0, -(e + 0.007), z1 + 0.015 + w * 0.4), (0, -(e + 0.018 + w * 0.4), z1 - 0.008),
             (0, -(e + 0.013 + w), z1 - drop * 0.55), (0, -(e + 0.002 + w * 1.7), z1 - drop)]
        q = (rx + 0.015) * math.radians((a1 - a0) / (n - 1)) * 1.8
        out.append(limb(P, [(q * 0.6, 0.02, 0.008), (q, 0.02, 0.008), (q, 0.012, 0.009), (q, 0.008, 0.012), (q, 0.0075, 0.012), (q * 0.9, 0.006, 0.008)], turn=(0.0, 0.0, th + 90.0), blend=0.004))
    return PD.group(out, blend=0.004, **seat)
