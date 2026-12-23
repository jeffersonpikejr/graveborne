"""The road's clothes as 3D Builds shapes: what the Brigand, the Cutthroat, the Archer and the Deserter wear.

forms.py is drawn for the Fighter's upright plate; these four are bent, crouched and turned, in cloth and raw leather.
A Wearer is one posed body (body.Frame after hunch() and reach()): it finds where that body's skin is (cast) and lays
on it quilted trunks, hanging skirts, tabards, capes and cloaks (hang), sleeves, breeches, wound wraps, turnshoes, belts
and straps, hands. Everything it returns is a list of shapes in metres for Sculpt.add().

Three spaces, joined at the belt: 'upper' (the trunk upright, before the hunch: its shapes go in a group placed by
W.seat('upper')), 'lower' (the hips and skirts, lowered with the pelvis) and 'world' (the figure as it stands). Angles
round the body: -90 the front, 0 the figure's left (+X), 90 the back, 180 its right.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from . import armor as A
from . import body as BD
from . import forms as FM
from . import pd as PD

TAU = 2.0 * math.pi


def lerp(a, b, t):
    return a + (b - a) * t


def ragged(n, rnd, closed=False):
    """How torn each of n neighbouring threads is, 0 to 1: a slow drift along the hem, and here and there a rent."""
    m = max(2, n // 5)
    key = [rnd.random() ** 1.4 * 0.55 for _ in range(m + 1)]
    if closed:
        key[-1] = key[0]
    out = [float(np.interp(k / max(1, n - 1) * m, range(m + 1), key)) for k in range(n)]
    for _ in range(max(1, n // 11)):
        i, w = rnd.randrange(n), rnd.choice((1, 1, 2))
        for j in range(i, i + w):
            if j < n:
                out[j] = rnd.uniform(0.75, 1.0)
    return out


def limb(points, d, **kw):
    """pd.limb, where a tuple is always one section all the way and a list a size for each point."""
    return PD.limb(points, [d] * len(points) if isinstance(d, tuple) else d, **kw)


class Wearer:
    """A posed body to dress."""

    def __init__(self, fr):
        self.fr, self.f, self.hf = fr, fr.f, fr.hf
        self.J = {k: Vector([float(c) for c in v]) for k, v in fr.joints.items()}
        self.drop = float(fr.spine[2]) if fr.spine is not None else 0.0
        self.hs = 0.5 * (fr.ratio('hand', 0) + fr.ratio('hand', 1))
        self.fs = fr.ratio('foot', 0)
        self.fem = fr.f['bust'] > 0.5

    # ------------------------------------------------------------------------------------------ the three spaces
    def seat(self, space):
        """The at/turn that carry a group drawn in a space into the figure."""
        if space == 'upper' and self.fr.spine is not None:
            return dict(at=tuple(float(c) for c in self.fr.from_upper(np.zeros(3, np.float32))), turn=(self.fr.spine[0], 0.0, 0.0))
        return dict(at=(0.0, 0.0, 0.0 if space == 'world' else -self.drop))

    def world(self, p, space):
        """A point of a space in the figure."""
        if space == 'upper' and self.fr.spine is not None:
            return Vector([float(c) for c in self.fr.from_upper(np.array(p, np.float32))])
        return Vector(p) - Vector((0.0, 0.0, 0.0 if space == 'world' else self.drop))

    # ------------------------------------------------------------------------------------------ where the skin is
    def cast(self, O, dirs, clear, space='world', arms=False):
        """How far from each origin O along dirs the skin, thickened by `clear`, was last crossed (from outside in)."""
        O, dirs = np.asarray(O, np.float32).reshape(-1, 3), np.asarray(dirs, np.float32).reshape(-1, 3)
        if space == 'upper' and self.fr.spine is not None:
            O, dirs = self.fr.from_upper(O), dirs @ self.fr._spine_R().T
        elif space == 'lower':
            O = O - np.array((0.0, 0.0, self.drop), np.float32)
        clear = np.broadcast_to(np.asarray(clear, np.float32), (len(O),))
        r = np.full(len(O), 0.62, np.float32)
        hit, live = np.zeros(len(O), bool), np.ones(len(O), bool)
        for _ in range(160):
            i = np.nonzero(live)[0]
            if not len(i):
                break
            d = BD.field(O[i] + dirs[i] * r[i, None], self.fr, arms=arms) - clear[i]
            h = d < 7e-4
            hit[i[h]] = True
            q = r[i] - np.maximum(d * 0.85, 0.002)
            r[i] = np.where(h, r[i], q)
            live[i[h | (q <= 0.0)]] = False
        return np.where(hit, r, 0.0)

    def on(self, a, z, clear, space='lower', oy=0.0, arms=False):
        """The point `clear` off the skin at angle a (degrees) and height z of a space, in the figure, and which way is out."""
        t = math.radians(a)
        d = (math.cos(t), math.sin(t), 0.0)
        r = float(self.cast([(0.0, oy, z)], [d], clear, space, arms)[0])
        p = self.world((d[0] * r, oy + d[1] * r, z), space)
        return p, (self.world((d[0] * (r + 1), oy + d[1] * (r + 1), z), space) - p)

    def face(self, x, z, clear, space='upper', side=-1.0):
        """The point `clear` off the skin straight before (side -1) or behind (+1) x at height z of a space (that space)."""
        r = float(self.cast([(x, 0.0, z)], [(0.0, side, 0.0)], clear, space)[0])
        return Vector((x, side * r, z))

    def over(self, x, y, clear, space='upper'):
        """The point `clear` over the shoulder at x, y (that space)."""
        z0 = 1.2 * self.hf
        return Vector((x, y, z0 + float(self.cast([(x, y, z0)], [(0.0, 0.0, 1.0)], clear, space)[0])))

    def loop(self, z, clear, n=28, space='lower', wave=None, oy=0.0, smooth=2):
        """A closed path round the trunk (that space): where a belt lies. wave(angle): how far it rides up there."""
        a = [360.0 * k / n for k in range(n)]
        zs = [z + (wave(q) if wave else 0.0) for q in a]
        d = [(math.cos(math.radians(q)), math.sin(math.radians(q)), 0.0) for q in a]
        r = self.cast([(0.0, oy, h) for h in zs], d, clear, space)
        for _ in range(smooth):
            r = np.maximum(r, 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)) if _ % 2 == 0 else 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)
        p = [Vector((d[k][0] * float(r[k]), oy + d[k][1] * float(r[k]), zs[k])) for k in range(n)]
        return p + [p[0]]

    # ------------------------------------------------------------------------------------------ cloth that hangs
    def hang(self, angles, z_top, z_hem, clear, space='upper', rows=8, rest=True, belt=None, collar=None, flare=0.0,
             fold=0.012, fold0=0.25, thick=0.012, over=1.6, tatter=0.0, jag=0.0, seed=0, hem=None, top=None, closed=False,
             blend=None, oy=0.01, arms=False, even=False, group=True, jitter=0.0, per=6.0, swell=None):
        """Cloth round the body as columns melted side by side, from z_top to a torn hem at z_hem.

        Each column rests on what stands out above it (rest) and hangs on, `clear` off the skin. belt=(z, clear): pulled
        in there. collar=(r, spread): never nearer the axis than r, widening as it falls. fold: how deep its folds stand
        out at the hem (fold0 of that at the top), one to `per` columns; even: none (quilting), but for jitter (m) of
        crumpling. swell=(z, out, height): bloused there. tatter: how much of its length the cloth may lose; jag: a steady zigzag (m). hem(a), top(a): how much higher the edge is there. Returns
        (shapes, sampler): sampler(a, z, lift) -> a point on the cloth, and which way is out, in the figure."""
        rnd = random.Random(seed)
        hf, n = self.hf, len(angles)
        A_ = np.radians(np.asarray(angles, np.float32))
        zt = np.array([z_top + (top(float(a)) if top else 0.0) for a in angles], np.float32)
        ln = 1.0 - tatter * np.array(ragged(n, rnd, closed), np.float32)
        zh = np.array([z_hem + (hem(float(a)) if hem else 0.0) for a in angles], np.float32)
        zh = zt + (zh - zt) * ln + jag * np.array([1.0 if k % 2 else 0.0 for k in range(n)], np.float32)
        v = np.linspace(0.0, 1.0, rows).astype(np.float32)[:, None]
        Z = zt[None, :] + (zh - zt)[None, :] * v
        dirs = np.column_stack((np.cos(A_), np.sin(A_), np.zeros(n))).astype(np.float32)
        O = np.column_stack((np.zeros(rows * n), np.full(rows * n, oy), Z.ravel()))
        R = self.cast(O, np.tile(dirs, (rows, 1)), clear, space, arms).reshape(rows, n)
        if collar:
            R = np.maximum(R, collar[0] + collar[1] * (zt[None, :] - Z))
        raw = R.copy()
        if rest:
            R = np.maximum.accumulate(R, axis=0)
        if belt:
            bz, bc = belt
            Rb = self.cast(np.column_stack((np.zeros(n), np.full(n, oy), np.full(n, bz))), dirs, bc, space, arms)
            w = np.exp(-((Z - bz) / 0.05) ** 2)
            R = R * (1.0 - w) + Rb[None, :] * w
        for _ in range(1 if rest else 0):
            if closed:
                R = 0.25 * np.roll(R, 1, 1) + 0.5 * R + 0.25 * np.roll(R, -1, 1)
            elif n > 2:
                R[:, 1:-1] = 0.25 * R[:, :-2] + 0.5 * R[:, 1:-1] + 0.25 * R[:, 2:]
        if rest and not belt:
            R = np.maximum(R, raw)
        R = R + flare * v ** 1.25
        if swell:
            R = R + swell[1] * np.exp(-((Z - swell[0]) / swell[2]) ** 2)
        m = max(1, round(n / per)) if closed else max(1.0, (n - 1) / per)
        amp = [rnd.uniform(0.6, 1.15) for _ in range(int(m) + 3)]
        q = np.array([(k / n if closed else k / max(1, n - 1)) * m for k in range(n)])
        sign = np.array([math.cos(TAU * x) * amp[int(round(x)) % (int(m) if closed else len(amp))] for x in q], np.float32)
        ph = rnd.uniform(0.0, TAU)
        crumple = np.array([[rnd.uniform(-1.0, 1.0) for _ in range(n)] for _ in range(rows)], np.float32)
        R2 = R + jitter * crumple if even else R + fold * sign[None, :] * (fold0 + (1.0 - fold0) * v)
        step = np.abs(np.diff(A_)).mean() if n > 1 else 0.2
        out = []
        for k in range(n):
            pts, ds = [], []
            for j in range(rows):
                sway = 0.0 if even else 0.35 * fold * math.sin(ph + 2.4 * float(v[j, 0]) + 1.7 * k)
                w = float(R[j, k]) * step * (over * (1.0 + 9.0 * jitter * float(crumple[j, k])) if even else over)
                last = j == rows - 1
                pts.append((sway, -float(R2[j, k]), float(Z[j, k])))
                ds.append((w * (0.9 if last and not even else 1.0), thick * (0.8 if last and not even else 1.0), thick * 1.3))
            out.append(limb(pts, ds, at=(0.0, oy, 0.0), turn=(0.0, 0.0, float(angles[k]) + 90.0),
                               blend=blend if blend is not None else max(0.006, thick * 0.6)))
        deg = np.asarray(angles, np.float32)

        def sampler(a, z, lift=0.0):
            aa, RR, ZZ = deg, R + (0.0 if even else fold * 0.5), Z
            if closed:
                a = (a - deg[0]) % 360.0 + deg[0]
                aa = np.append(deg, deg[0] + 360.0)
                RR, ZZ = np.concatenate((RR, RR[:, :1]), 1), np.concatenate((ZZ, ZZ[:, :1]), 1)
            cr = np.array([np.interp(a, aa, q) for q in RR])
            cz = np.array([np.interp(a, aa, q) for q in ZZ])
            r = float(np.interp(-z, -cz, cr)) + thick * 0.5 + lift
            t = math.radians(a)
            p = self.world((math.cos(t) * r, oy + math.sin(t) * r, z), space)
            return p, (self.world((math.cos(t) * (r + 1), oy + math.sin(t) * (r + 1), z), space) - p)
        return ([PD.group(out, blend=0.006, **self.seat(space))] if group else out), sampler

    def tabard(self, half=0.185, z_hem=0.72, clear=0.034, belt=None, n=27, thick=0.014, neck=(0.074, 1.43), flare=0.05, fold=0.014, per=5.5,
               tatter=0.08, seed=0, over=1.8, spread=0.1):
        """A tabard: one length of cloth with a hole for the head, hung over both shoulders to a torn hem before and
        behind, belted. belt=(z, clear); neck=(half its width, how low it is cut in front). Heights in hf of the lower
        space, but belt's z in metres. Returns (shapes of the front, of the back, sampler(x, z, side, lift))."""
        rnd = random.Random(seed)
        hf, drop = self.hf, self.drop
        X = np.linspace(-half, half, n).astype(np.float32)
        step = float(X[1] - X[0])
        rows = 12
        top = 1.405 * hf
        amp = [rnd.uniform(0.6, 1.15) for _ in range(12)]
        out, surf = [], {}
        over_z = {}

        def breast(x, z):               # above its first row the cloth climbs the breastbone to the neck's edge
            return max(float(self.cast([(x, 0.0, z)], [(0.0, -1.0, 0.0)], clear * 0.9, 'lower')[0]), 0.03)
        for y in (-0.055, -0.01, 0.04):     # the ridge of the shoulders
            r = self.cast([(x, y, 1.15 * hf) for x in X], [(0, 0, 1)] * n, clear * 0.85, 'lower')
            over_z[y] = 1.15 * hf + r
        for side in (-1.0, 1.0):
            v = np.linspace(0.0, 1.0, rows).astype(np.float32)[:, None]
            torn = 1.0 - tatter * np.array(ragged(n, rnd), np.float32)
            zh = top + (z_hem * hf - top) * torn
            Z = top + (zh - top)[None, :] * v
            XX = np.tile(X, (rows, 1))
            O = np.column_stack((XX.ravel(), np.zeros(rows * n), Z.ravel()))
            R = self.cast(O, [(0.0, side, 0.0)] * len(O), clear, 'lower').reshape(rows, n)
            R = np.maximum.accumulate(R, axis=0)
            for _ in range(2):              # stiff cloth: bridged from side to side
                R[:, 1:-1] = np.maximum(R[:, 1:-1], 0.5 * (R[:, :-2] + R[:, 2:]) - 0.002)
                R[:, 0], R[:, -1] = np.maximum(R[:, 0], R[:, 1] - 0.022), np.maximum(R[:, -1], R[:, -2] - 0.022)
            below = np.zeros_like(R)
            if belt:
                bz, bc = belt
                b = self.cast([(x * 0.86, 0.0, bz) for x in X], [(0.0, side, 0.0)] * n, bc, 'lower')
                b = np.maximum(b, 0.5 * b.max())
                w = np.exp(-((Z - bz) / 0.055) ** 2)
                R = R * (1.0 - w) + b[None, :] * w
                XX = XX * (1.0 - 0.13 * w)
                below = np.clip((bz - Z) / max(0.05, bz - z_hem * hf), 0.0, 1.0)
            k = np.arange(n) / per
            wav = np.array([math.cos(TAU * q + side) * amp[int(round(q)) + (0 if side < 0 else 5)] for q in k], np.float32)
            R = R + flare * below ** 1.2 + fold * wav[None, :] * (0.12 + 0.88 * below)
            XX = XX * (1.0 + spread * below)
            surf[side] = (R, Z, XX)
        w = step * over
        for i in range(n):
            x = float(X[i])
            sec = (w, thick, thick * 1.3)
            ends = {}
            for side in (-1.0, 1.0):
                R, Z, XX = surf[side]
                pts = [Vector((float(XX[j, i]), side * float(R[j, i]), float(Z[j, i]))) for j in range(rows)]
                ends[side] = pts
            cut = neck[1] * hf + 0.05 * hf * (abs(x) / neck[0]) ** 2.0
            if abs(x) < neck[0]:            # the neck hole: each length starts below it
                fr_ = [p for p in ends[-1.0] if p.z < cut - 0.012]
                up_ = [Vector((x, -breast(x, h), h)) for h in ((cut, (cut + top) / 2) if cut > top + 0.03 else (cut,) if cut > top + 0.008 else ())]
                out.append((-1.0, limb(up_ + fr_, [sec] * (len(up_) + len(fr_)), blend=thick * 0.6)))
                out.append((1.0, limb(ends[1.0], [sec] * rows, blend=thick * 0.6)))
            else:
                ridge = [Vector((x, y, float(over_z[y][i]))) for y in (-0.055, -0.01, 0.04)]
                sq = (w, thick * 1.05, thick * 1.05)
                out.append((-1.0, limb([ridge[1], ridge[0]] + ends[-1.0], [sq, sq] + [sec] * rows, blend=thick * 0.6)))
                out.append((1.0, limb([ridge[0] + Vector((0, 0.02, 0)), ridge[1], ridge[2]] + ends[1.0], [sq, sq, sq] + [sec] * rows, blend=thick * 0.6)))

        def sampler(x, z, side=-1.0, lift=0.0):
            if side < 0 and z > top + 0.004:
                return Vector((x, -(breast(x, z) + thick * 0.5 + lift), z))
            R, Z, XX = surf[side]
            r = [float(np.interp(x, X, R[j])) for j in range(rows)]
            h = [float(np.interp(x, X, Z[j])) for j in range(rows)]
            return Vector((x, side * (float(np.interp(-z, [-q for q in h], r)) + thick * 0.5 + lift), z))
        return [q for d, q in out if d < 0], [q for d, q in out if d > 0], sampler

    # ------------------------------------------------------------------------------------------ the trunk and the arms
    def core(self, grow=0.0, u0=0.98, u1=1.5):
        """The trunk itself, filling whatever is worn over it."""
        us = [u0 + (u1 - u0) * k / 6 for k in range(7)]
        sec = []
        for u in us:
            w, tf, tb = (float(c) for c in self.fr.torso(u))
            sec.append((u * self.hf, w + grow, (tf + tb) / 2 + grow, (tb - tf) / 2))
        return PD.group([FM.tube(sec, 0.05)], **self.seat('upper'))

    def quilted_trunk(self, clear=0.012, n=30, thick=0.03, u0=0.985, u1=1.53, jitter=0.0014, seed=1, **kw):
        """A quilted jack's body: stuffed channels side by side from the collar to the waist, crumpled where it bends."""
        opt = dict(rows=11, rest=False, even=True, thick=thick, over=1.24, blend=0.003, closed=True, jitter=jitter, seed=seed)
        opt.update(kw)
        opt.setdefault('swell', (1.1 * self.hf, 0.0 if self.fem else 0.007, 0.055))
        sh = self.hang([360.0 * k / n for k in range(n)], u1 * self.hf, u0 * self.hf, clear - thick * 0.5 + 0.004, group=False, **opt)[0]
        rnd = random.Random(seed)
        for k in range(3):              # soft creases across the belly, where the belt gathers it and the body bends
            u, x = 1.09 + 0.055 * k + rnd.uniform(-0.01, 0.01), rnd.uniform(-0.08, 0.08)
            w = rnd.uniform(0.09, 0.15)
            sh.append(PD.raise_(limb([(x - w, -0.12, (u + rnd.uniform(-0.02, 0.02)) * self.hf), (x, -0.14, u * self.hf), (x + w, -0.12, (u + rnd.uniform(-0.02, 0.02)) * self.hf)],
                                     [(0.01, 0.18, 0.01), (0.018, 0.18, 0.018), (0.01, 0.18, 0.01)]), by=-0.0045, blend=0.022))
        sh.append(PD.raise_(PD.ball((0, 0, 1.28 * self.hf), (0.7, 0.6, 0.7)), by=0.0025, rough=0.035, blend=0.05))
        return [PD.group(sh, blend=0.003, **self.seat('upper'))]

    def skirt(self, z_hem, arcs, clear=0.016, n=42, flare=0.045, thick=0.022, z_top=1.05, tatter=0.1, seed=0, fold=0.005,
              over=1.5, bind=0.0, **kw):
        """A skirt below the belt in panels: each arc (from, to) hangs by itself, so the slits between them open. bind: the
        width of the binding sewn along each panel's hem and up its sides (0: none)."""
        out, st = [], 360.0 / n
        for i, (a0, a1) in enumerate(arcs):
            m = max(2, int(round((a1 - a0) / st)) + 1)
            sh, at = self.hang([a0 + (a1 - a0) * k / (m - 1) for k in range(m)], z_top * self.hf, z_hem * self.hf, clear, space='lower',
                               rows=7, flare=flare, thick=thick, over=over, tatter=tatter, fold=fold, seed=seed + i, blend=0.0035, **kw)
            out += sh
            if bind:
                rnd = random.Random(seed + 40 + i)
                q = [at(lerp(a0, a1, k / 7), (z_hem + 0.012) * self.hf + rnd.uniform(-0.005, 0.006), -thick * 0.45)[0] for k in range(8)]
                out.append(limb(q, (thick * 1.05, thick * 1.05, bind), blend=0.002))
                for a in (a0, a1):          # up the slit
                    out.append(limb([at(a, lerp(z_hem + 0.012, z_top - 0.06, t) * self.hf, -thick * 0.45)[0] for t in (0.0, 0.5, 1.0)], thick * 0.9, blend=0.003))
        return out

    def arm(self, side):
        return self.J['sh_' + side], self.J['el_' + side], self.J['wr_' + side]

    def sleeve(self, side, grow=(0.02, 0.02, 0.018, 0.014), end=1.0, quilt=True, seed=0, start=0.0, upper_end=None, n=11):
        """A sleeve down a posed arm to `end` of the forearm (or, with upper_end, only that far down the upper arm):
        quilted in channels lengthwise, or loose, in slanting folds that gather at the elbow and the cuff."""
        rnd = random.Random(seed + (1 if side == 'l' else 0))
        sh, el, wr = self.arm(side)
        s = 1.0 if side == 'l' else -1.0
        r = [self.f['arm'][k] + grow[k] for k in range(4)]
        dl = self.f['deltoid'] + grow[0]
        out = []
        ua, fa = el - sh, wr - el
        Lu, Lf = ua.length, fa.length
        stop = Lu * (upper_end if upper_end else 1.0)

        def seg(L0, L1, L, ra, rb, frame, cap):
            """One length of sleeve in the limb's own frame, its radius ra to rb over the whole limb."""
            def rad(z):
                return lerp(ra, rb, z / L) + (0.006 * math.sin(math.pi * z / L))
            core = [limb([(0, 0, L0), (0, 0, (L0 + L1) / 2), (0, 0, L1)], [2 * rad(L0) - 0.012, 2 * rad((L0 + L1) / 2) - 0.012, (2 * rad(L1) - 0.012,) * 2 + (0.03,)])]
            if quilt:
                for k in range(n):
                    t = TAU * (k + 0.5) / n
                    q = TAU * rad(L / 2) / n * 1.3
                    pts, ds = [], []
                    if cap:         # the sleeve's head, gathered into the shoulder seam
                        pts += [(0.42 * dl * math.cos(t), 0.42 * dl * math.sin(t), -dl * 0.78), (0.84 * dl * math.cos(t), 0.86 * dl * math.sin(t), -dl * 0.36)]
                        ds += [q * 0.6, q * 0.9]
                    z0 = max(L0, 0.03)
                    for j in range(5):
                        z = z0 + (L1 - z0) * j / 4
                        e = rad(z) - q * 0.28 + rnd.uniform(-0.0014, 0.0014)
                        pts.append((e * math.cos(t), e * math.sin(t), z))
                        ds.append(q * rnd.uniform(0.95, 1.05))
                    core.append(limb(pts, ds, blend=0.0025))
                for k in range(2):          # creased where it bends
                    z = (L1 - 0.03 - 0.055 * k) if cap else (L0 + 0.035 + 0.06 * k)
                    core.append(PD.raise_(FM.ring(z, rad(z), rad(z), 0.016, 0.05, n=12, wave=lambda a, h=rnd.uniform(0, 360): 0.018 * math.sin(math.radians(a + h))), by=-0.004, blend=0.02))
            else:
                for k in range(6):          # slanting folds
                    t = TAU * k / 6 + rnd.uniform(-0.3, 0.3)
                    tw = rnd.uniform(0.5, 1.2) * s
                    pts = []
                    for j in range(5):
                        z = L0 + (L1 - L0) * (0.02 + 0.96 * j / 4)
                        e = rad(z) - 0.005
                        pts.append((e * math.cos(t + tw * j / 4), e * math.sin(t + tw * j / 4), z))
                    core.append(limb(pts, [0.012, 0.026, 0.03, 0.026, 0.014], blend=0.012))
                for k in range(3):          # gathered toward the far end
                    z = L1 - (0.012 + 0.036 * k)
                    ph = rnd.uniform(0, 360)
                    core.append(FM.ring(z, rad(z) - 0.0015, rad(z) - 0.0015, 0.024, 0.02, n=14, blend=0.013,
                                        wave=lambda a, ph=ph: 0.014 * math.sin(math.radians(a + ph))))
            out.append(PD.group(core, blend=0.006, **frame))
        seg(start * Lu, stop, Lu, r[0], r[1], FM.seat(sh, ua), True)
        out.append(PD.ball(tuple(sh), 1.8 * dl, blend=0.02))
        if not upper_end:
            seg(0.0, Lf * end, Lf, r[1] + 0.002, r[3], FM.seat(el, fa), False)
            out.append(PD.ball(tuple(el), 2 * r[1] + 0.006, blend=0.012))
        return out

    def armhole(self, side, grow=0.016, d=0.016):
        """The rolled seam where a sleeve is set into its trunk."""
        s = 1.0 if side == 'l' else -1.0
        sh = self.J['sh_' + side]
        q = self.f['deltoid'] + grow
        return PD.group([FM.ring(0.0, q, q * 1.08, d, d, n=18)], blend=0.003, **FM.seat(sh + Vector((-s * 0.026, 0.0, 0.006)), (s, 0.0, -0.42)))

    def bands(self, a, b, r0, r1, t0, t1, pitch=0.034, thick=0.012, tilt=0.012, seed=0, wide=1.35, ry=1.0, **kw):
        """Cloth wound round a limb from a to b: turns laid one over the next, each a little askew."""
        rnd = random.Random(seed)
        L = (b - a).length
        n = max(1, int(round((t1 - t0) * L / pitch)))
        out = []
        for k in range(n):
            z = L * t0 + pitch * (k + 0.5)
            e = lerp(r0, r1, z / L) + rnd.uniform(-0.001, 0.0025) + (0.007 * math.sin(math.pi * min(1.0, z / L * 1.7)) if ry != 1.0 else 0.0)
            ph, tl = rnd.uniform(0, 360) * 0.25, tilt * rnd.uniform(0.7, 1.25)
            wv = (lambda q, ph=ph, tl=tl: tl * math.sin(math.radians(q + ph)))
            out.append(FM.ring(z, e, e * ry, pitch * wide, thick, n=14, blend=0.0014, wave=wv))
            out.append(FM.ring(z + pitch * 0.46, e + 0.0035, (e + 0.0035) * ry, 0.009, thick * 0.8, n=14, blend=0.0014, wave=wv))
        return PD.group(out, **FM.seat(a, b - a), **kw)

    # ------------------------------------------------------------------------------------------ from the belt down
    def breeches(self, bag=0.016, seed=0, knee=0.02):
        """Breeches: the hips, thighs hung in long folds, bunched over the wraps at the knee."""
        rnd = random.Random(seed)
        lg, out = self.f['leg'], []
        sec = []
        for u in (0.88, 0.95, 1.02, 1.07):
            w, tf, tb = (float(c) for c in self.fr.torso(u))
            sec.append((u * self.hf, (max(w, self.fr.hips()) if u < 1.0 else w) + 0.008, (tf + tb) / 2 + 0.01, (tb - tf) / 2))
        out.append(PD.group([FM.tube(sec, 0.06)], **self.seat('lower')))
        for side, s in (('l', 1.0), ('r', -1.0)):
            hp, kn, an = (self.J[k + side] for k in ('hp_', 'kn_', 'an_'))
            d = kn - hp
            L = d.length
            r = (lg[0] + bag * 0.5, lg[1] + bag * 1.3, lg[2] + knee)

            def rad(z):
                t = z / L
                return lerp(r[0], r[1], t / 0.55) if t < 0.55 else lerp(r[1], r[2], (t - 0.55) / 0.45)
            sh = [limb([(0, 0, -0.02), (0, 0, L * 0.3), (0, -0.004, L * 0.62), (0, 0, L)], [2 * rad(0), 2 * rad(L * 0.3), 2 * rad(L * 0.62), 2 * rad(L)])]
            for k in range(8):              # long folds from the hip
                t = math.radians(-180.0 + 45.0 * k + rnd.uniform(-12, 12))
                tw = rnd.uniform(-0.5, 0.5)
                pts = []
                for j in range(5):
                    z = L * (0.04 + 0.9 * j / 4)
                    e = rad(z) - 0.004
                    pts.append((e * math.cos(t + tw * j / 4), e * math.sin(t + tw * j / 4), z))
                sh.append(limb(pts, [0.012, 0.024, 0.03, 0.03, 0.02], blend=0.012))
            for k in range(4):              # and the bunching over the knee
                z = L - 0.05 + 0.03 * k
                ph = rnd.uniform(0, 360)
                e = rad(min(z, L)) + 0.003 - 0.002 * k
                sh.append(FM.ring(z, e, e, 0.028, 0.026, n=12, blend=0.009, wave=lambda a, ph=ph: 0.013 * math.sin(math.radians(a + ph))))
            out.append(PD.group(sh, blend=0.01, **FM.seat(hp, d)))
        return out

    def leg_wraps(self, t0=0.12, t1=0.98, thick=0.013, seed=0, pitch=0.036):
        """Bands wound up each calf over the breeches' feet, the loose end tucked and hanging."""
        lg, out = self.f['leg'], []
        for side, s in (('l', 1.0), ('r', -1.0)):
            kn, an = self.J['kn_' + side], self.J['an_' + side]
            d = an - kn
            L = d.length
            out.append(PD.group([limb([(0, 0, 0.0), (0, 0.012, L * 0.3), (0, 0.002, L * 0.75), (0, 0, L)],
                                         [2 * lg[2], 2 * lg[3] + 0.008, 2 * lg[4] + 0.026, 2 * lg[4] + 0.02])], **FM.seat(kn, d)))
            out.append(self.bands(kn, an, lg[2] + 0.012, lg[4] + 0.017, t0, t1, pitch, thick, seed=seed + (3 if s > 0 else 8), ry=1.06))
            e = lg[2] + 0.02
            out.append(PD.group([limb([(s * e * 0.6, -e * 0.82, L * t0 + 0.02), (s * e * 0.74, -e * 0.9, L * t0 + 0.06), (s * e * 0.66, -e * 0.96, L * t0 + 0.12)],
                                         [(0.026, 0.009, 0.02), (0.03, 0.008, 0.02), (0.02, 0.007, 0.014)])], blend=0.0015, **FM.seat(kn, d)))
        return out

    def garters(self, turns=2.2, d=0.0085, t0=0.14, t1=0.95, seed=0):
        """Thongs crossed up the wraps, both ways, knotted under the knee."""
        lg, out = self.f['leg'], []
        for side, s in (('l', 1.0), ('r', -1.0)):
            kn, an = self.J['kn_' + side], self.J['an_' + side]
            q = an - kn
            L = q.length
            sh = []
            for w in (1.0, -1.0):
                pts = []
                m = int(turns * 9)
                for k in range(m + 1):
                    t = k / m
                    z = L * lerp(t0, t1, t)
                    e = lerp(lg[2] + 0.019, lg[4] + 0.024, z / L) + 0.007 * math.sin(math.pi * min(1.0, z / L * 1.7))
                    a = -math.pi / 2 + w * TAU * turns * t
                    pts.append((e * math.cos(a), e * 1.06 * math.sin(a), z))
                sh.append(limb(pts, d))
            e = lg[2] + 0.024
            sh += [PD.ball((0, -e, L * t0), 0.02), limb([(0, -e, L * t0), (0.016, -e - 0.008, L * t0 + 0.03), (0.02, -e - 0.004, L * t0 + 0.065)], [0.008, 0.008, 0.006]),
                   limb([(0, -e, L * t0), (-0.014, -e - 0.008, L * t0 + 0.025), (-0.022, -e - 0.004, L * t0 + 0.05)], [0.008, 0.008, 0.006])]
            out.append(PD.group(sh, blend=0.002, **FM.seat(kn, q)))
        return out

    def turnshoes(self, height=0.12, seed=0, fat=1.0):
        """Turnshoes: a sole with its welt standing out, a creased upper, a cuff folded down and tied at the ankle."""
        rnd = random.Random(seed)
        fl, fb = self.f['foot']
        k_ = fl / 0.27
        w = fb / 0.10 * fat
        lg, out = self.f['leg'], []
        for side, s in (('l', 1.0), ('r', -1.0)):
            an, kn = self.J['an_' + side], self.J['kn_' + side]
            up = (kn - an).normalized()
            sole = [(-0.036 * w, 0.045 * k_), (0.0, 0.06 * k_), (0.036 * w, 0.045 * k_), (0.04 * w, -0.02 * k_), (0.056 * w + s * 0.002, -0.12 * k_), (0.051 * w, -0.17 * k_), (0.034 * w - s * 0.006, -0.207 * k_),
                    (-0.034 * w - s * 0.006, -0.207 * k_), (-0.051 * w, -0.17 * k_), (-0.056 * w + s * 0.002, -0.12 * k_), (-0.04 * w, -0.02 * k_)]
            sh = [PD.slab(sole, 0.022, on='xy', corner=0.02, round=0.012, at=(0, 0, 0.012)),
                  limb([(0, 0.016 * k_, 0.05), (0, -0.045 * k_, 0.056), (0, -0.115 * k_, 0.042), (0, -0.172 * k_, 0.034)],
                          [(0.078 * w, 0.09 * k_, 0.085), (0.086 * w, 0.09 * k_, 0.086), (0.102 * w, 0.09 * k_, 0.064), (0.088 * w, 0.066 * k_, 0.05)], blend=0.003),
                  limb([(0, -0.07 * k_, 0.092), (0, -0.13 * k_, 0.071), (0, -0.19 * k_, 0.05)], [0.012, 0.012, 0.01], blend=0.006)]     # the vamp's seam
            for j in range(4):          # creases where the foot bends
                y = (-0.052 - 0.021 * j) * k_ + rnd.uniform(-0.003, 0.003)
                sh.append(PD.raise_(limb([(-0.06 * w, y - 0.012, 0.04), (0, y, 0.11), (0.06 * w, y - 0.008, 0.04)], [(0.006, 0.007, 0.05)] * 3), by=-0.0045, blend=0.005))
            out.append(PD.group(sh, blend=0.004, at=(an.x, an.y, 0.0), turn=(0.0, 0.0, 8.0 * s)))
            r = lg[4] + 0.022
            H = height * self.hf
            top = an + up * max(0.02, (H - an.z) / max(up.z, 0.3))
            out.append(limb([Vector((an.x, an.y + 0.006, 0.05)), an, top], [2 * r - 0.004, 2 * r, 2 * r + 0.006], blend=0.01))
            L = (top - an).length
            out.append(PD.group([FM.ring(L, r + 0.004, r + 0.006, 0.026, 0.016, n=14, wave=lambda a: 0.008 * math.sin(math.radians(a * 2 + 40))),
                                 FM.ring(L * 0.35, r + 0.003, r + 0.005, 0.011, 0.011, n=14, wave=lambda a: 0.006 * math.sin(math.radians(a))),
                                 PD.ball((s * (r + 0.006), -0.012, L * 0.35), 0.018)], blend=0.002, **FM.seat(an, up)))
        return out

    # ------------------------------------------------------------------------------------------ hands
    def hand(self, side, size=None, d=0.024):
        """A hand closed on nothing, as body.Frame set it (reach's grip): the hollow of the fist is where its weapon's
        picture lies. An open one, a little curled, if it grips nothing."""
        fr = self.fr
        wr, el = self.J['wr_' + side], self.J['el_' + side]
        hd = (wr - el).normalized()
        z = self.hs * (size or 1.0)
        th = 1.0 if side == 'r' else -1.0
        if side in fr.grip:
            g = Vector([float(c) for c in fr.grip[side]])
            p = Vector([float(c) for c in fr._palm(side, np.array(hd, np.float32))])
            return PD.group(FM.fist(z, th, d), blend=0.004, **FM.hand_frame(wr, hd, g, p))
        p = Vector((1.0 if side == 'r' else -1.0, 0.0, 0.0))
        return PD.group(FM.open_hand(z, th), blend=0.005, **FM.hand_frame(wr, hd, (0, 0, 1), p))

    def wrist(self, side, back=0.3):
        """The bare forearm behind a hand, where a sleeve ends short."""
        sh, el, wr = self.arm(side)
        a = self.f['arm']
        return limb([wr + (el - wr) * back, wr + (el - wr) * back * 0.45, wr], [2 * lerp(a[3], a[2], back), 2 * lerp(a[3], a[2], back * 0.4), 2 * a[3]], blend=0.01)

    # ------------------------------------------------------------------------------------------ leather
    def belt(self, z, clear, w=0.044, t=0.012, space='lower', wave=None, stitched=True):
        """A belt round the waist at height z of a space, its edges rolled. Returns (shapes, front point in the figure)."""
        p = self.loop(z, clear, 28, space, wave)
        sh = [limb(p, (t, t, w))]
        if stitched:
            for q in (-1.0, 1.0):
                sh.append(limb([x * 1.0 + Vector((x.x, x.y, 0.0)).normalized() * 0.0025 + Vector((0, 0, q * w * 0.4)) for x in p], (t * 0.9, t * 0.9, 0.007), blend=0.001))
        f = min(p, key=lambda q: q.y + abs(q.x) * 0.2)
        return [PD.group(sh, **self.seat(space))], self.world(f, space)

    def strap_over(self, side, hip, clear, w=0.04, t=0.011, x0=0.1, z_hip=1.02, n=6):
        """A strap from over one shoulder ('l' or 'r') down across the chest to the other hip at angle `hip` (degrees off
        the front), and back up behind. Returns (shapes, the front path in the figure)."""
        s = 1.0 if side == 'l' else -1.0
        hf = self.hf
        xt = s * x0
        xh = -s * abs(math.sin(math.radians(hip))) * float(self.fr.torso(z_hip)[0]) * 0.98
        front, back = [], []
        for k in range(n + 1):
            u = k / n
            x, zz = lerp(xt, xh, u), lerp(1.455, z_hip, u ** 0.92) * hf
            front.append(self.face(x, zz, clear, 'upper', -1.0))
            back.append(self.face(x, zz, clear, 'upper', 1.0))
        top = self.over(xt, 0.004, clear, 'upper')
        flat, over = (w * 0.74, t, w * 0.74), (w * 0.86, w * 0.7, t)
        pts = [top] + front
        sh = [limb([top + Vector((0, 0.05, -0.012)), top, front[0] + Vector((0, 0.012, 0.012)), *front[1:]], [over, over, (w * 0.8, w * 0.34, w * 0.42)] + [flat] * n),
              limb([top + Vector((0, -0.02, 0.0)), top + Vector((0, 0.03, -0.002)), back[0] + Vector((0, -0.012, 0.012)), *back[1:]], [over, over, (w * 0.8, w * 0.34, w * 0.42)] + [flat] * n)]
        return [PD.group(sh, blend=0.002, **self.seat('upper'))], [self.world(p, 'upper') for p in pts]

    def sewn(self, outline, clear, space='upper', side=-1.0, every=0.024, L=0.013, d=0.005, seed=0):
        """The stitches round a patch cut to `outline` (x, z of a space) on the front (side -1) or the back."""
        st = stitches(outline, every, L, seed)
        Q = [p for pr in st for p in (pr[0], (pr[0] + pr[1]) / 2, pr[1])]
        r = self.cast([(p.x, 0.0, p.z) for p in Q], [(0.0, side, 0.0)] * len(Q), clear, space)
        P = [Vector((p.x, side * (float(r[i]) + (0.002 if i % 3 == 1 else -0.004)), p.z)) for i, p in enumerate(Q)]
        return PD.group([limb(P[i:i + 3], d) for i in range(0, len(P), 3)], blend=0.001, **self.seat(space))

    def trunk_patch(self, outline, clear=0.018, n=30, thick=0.03, space='upper', side=-1.0, **kw):
        """A piece of other cloth lying on a quilted trunk: its own channels again, a little proud, kept inside `outline`
        (x, z of the space)."""
        zs = [z for _, z in outline]
        ang = [360.0 * k / n for k in range(n) if (math.sin(TAU * k / n) * side > 0.05)]
        sh, _ = self.hang(ang, max(zs) + 0.05, min(zs) - 0.05, clear - thick * 0.5 + 0.004, space=space, rows=6, rest=False, even=True, thick=thick,
                          over=1.28, blend=0.0035, group=False, **kw)
        return PD.group(sh + [PD.keep(PD.slab(outline, 0.6, on='xz', corner=0.006, at=(0.0, 0.3 * side, 0.0)), blend=0.002)], blend=0.0035, **self.seat(space))

    def bracer(self, side, t0=0.42, t1=0.95, grow=0.021, laced=True):
        """A stiff leather sleeve round a forearm, its edges rolled, laced up its outer side. Returns (leather, lacing)."""
        sh, el, wr = self.arm(side)
        a, L = self.f['arm'], (wr - el).length
        s = 1.0 if side == 'l' else -1.0

        def r(t):
            return lerp(a[2], a[3], t) + grow + 0.004 * math.sin(math.pi * t)
        z0, z1 = L * t0, L * t1
        hide = [FM.tube([(z, r(z / L), r(z / L)) for z in (z0, (z0 + z1) / 2, z1)], 0.012), FM.ring(z0, r(t0) + 0.0005, r(t0) + 0.0005, 0.013, 0.013, n=16, blend=0.002),
                FM.ring(z1, r(t1) + 0.0005, r(t1) + 0.0005, 0.013, 0.013, n=16, blend=0.002)]
        lace = []
        m = 6
        for k in range(m):
            z = lerp(z0 + 0.012, z1 - 0.012, k / (m - 1))
            e = r(z / L) + 0.006
            for w in (-1.0, 1.0):
                q0, q1 = -math.pi / 2 + s * 0.35 - 0.24 * w, -math.pi / 2 + s * 0.35 + 0.24 * w
                lace.append(limb([(e * math.cos(q0), e * math.sin(q0), z), ((e + 0.003) * math.cos((q0 + q1) / 2), (e + 0.003) * math.sin((q0 + q1) / 2), z + 0.008),
                                  (e * math.cos(q1), e * math.sin(q1), z + 0.016)], [0.0072] * 3))
        seat = FM.seat(el, wr - el)
        return PD.group(hide, blend=0.004, **seat), PD.group(lace, blend=0.001, **seat)

    def spaulder(self, side, size=1.0, edges=(50.0, 76.0, 100.0, 122.0), step=0.0055, lip=0.011, grow=0.026, high=0.9, scallop=0.0, crest=True):
        """A shoulder piece: lames from the top of the shoulder down over the arm, each lying over the next with a turned
        lip and the dark gap under it. edges: how far down from the crown (degrees) each lame ends; scallop (m): its edge
        cut in tongues, for hide. Returns (plates, rivet points in the figure)."""
        s = 1.0 if side == 'l' else -1.0
        sh, el, _ = self.arm(side)
        q = (self.f['deltoid'] + grow) * size
        up = -(el - sh).normalized() + Vector((s * 0.12, -0.12, 0.18))
        P = sh + Vector((s * 0.01, -0.003, -0.002))
        big = [(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)]
        F = A.frame(up)
        n = len(edges)
        plates, riv = [], []
        for k in reversed(range(n)):        # the lowest first, so that each blends only with what lies under it
            R = q + step * (n - 1 - k)
            t = math.radians(edges[k])
            z, r = high * R * math.cos(t), R * math.sin(t)
            plates.append(PD.group([PD.ball((0, 0, 0), (2 * R, 2.08 * R, 2 * high * R)), PD.cut(PD.slab(big, 0.5, on='xy', at=(0, 0, z - 0.25)), blend=0.001),
                                    FM.ring(z + 0.001, r - 0.001, 1.04 * r - 0.001, lip, lip * 0.95, n=24, blend=0.002, wave=(lambda a: scallop * abs(math.sin(math.radians(a * 5)))) if scallop else None)],
                                   blend=0.0015))
            for a in ((-158.0, -128.0, -52.0, -22.0) if s < 0 else (-158.0, -128.0, -52.0, -22.0)):
                h = math.radians(a)
                tz = t - 0.17
                zz, rr = high * (R + 0.001) * math.cos(tz), (R + 0.001) * math.sin(tz)
                riv.append(P + (F @ Vector((rr * math.cos(h), rr * 1.04 * math.sin(h), zz)).to_4d()).to_3d())
        if crest:                           # a raised rib over the crown, front to back
            R = q + step * (n - 1)
            plates.append(limb([(0.0, -1.03 * R * math.sin(math.radians(w)), high * R * math.cos(math.radians(w))) for w in (-46, -25, 0, 25, 46)], [0.008, 0.012, 0.014, 0.012, 0.008], blend=0.006))
        R = q + step * (n - 1)
        plates += [PD.raise_(PD.ball((s * 0.45 * R, -0.62 * R, 0.55 * R), 0.62 * R), by=-0.006, blend=0.026), PD.raise_(PD.ball((-s * 0.3 * R, -0.85 * R, 0.1 * R), 0.5 * R), by=-0.004, blend=0.02),
                   PD.raise_(limb([(s * 0.1 * R, -0.75 * R, 0.75 * R), (s * 0.5 * R, -0.9 * R, 0.3 * R)], [(0.005, 0.03, 0.02), (0.005, 0.03, 0.02)]), by=-0.0045, blend=0.003)]
        return PD.group(plates, blend=0.0015, **FM.seat(P, up)), riv

    def leather_trunk(self, clear=0.015, u0=0.98, u1=1.5, thick=0.02, seed=0, space='upper', extra=(), seams=(-42.0, -138.0, 90.0)):
        """A jerkin's body: heavy leather drawn close, creased across the belly, its panels joined in raised seams.
        extra: shapes in the space's own frame (a slot to cut, a yoke)."""
        rnd = random.Random(seed)
        hf = self.hf
        sh, at = self.hang([12.0 * k for k in range(30)], u1 * hf, u0 * hf, clear - thick * 0.5, space=space, rows=10, rest=False, even=True, thick=thick, over=2.1,
                           blend=0.012, closed=True, group=False, swell=(1.1 * hf, 0.012, 0.05))
        for a in seams:
            P = []
            for j in range(7):
                z = lerp(u1 - 0.03, u0 + 0.01, j / 6) * hf
                r = self.cast([(0.0, 0.01, z)], [(math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0)], clear, space)[0]
                P.append((r * math.cos(math.radians(a)), 0.01 + r * math.sin(math.radians(a)), z))
            sh.append(limb(P, 0.012, blend=0.004))
        for k in range(6):                  # creases at the waist and under the arms
            x, u = rnd.uniform(-0.13, 0.13), rnd.uniform(1.04, 1.24)
            w, d = rnd.uniform(0.05, 0.1), rnd.uniform(-0.05, 0.05)
            sh.append(PD.raise_(limb([(x - w, -0.12, (u - d) * hf), (x, -0.13, u * hf), (x + w, -0.12, (u + d * 0.4) * hf)], [(0.008, 0.2, 0.008), (0.014, 0.2, 0.014), (0.008, 0.2, 0.008)]),
                                by=-0.005, blend=0.014))
        return PD.group(sh + list(extra), blend=0.004, **self.seat(space))

    def limb_wraps(self, side, t0=0.1, t1=0.98, grow=0.008, pitch=0.026, seed=0):
        """Linen bound round a forearm from near the elbow to the wrist, its end tucked and hanging."""
        sh, el, wr = self.arm(side)
        a = self.f['arm']
        d = wr - el
        L = d.length
        r0, r1 = a[2] + grow, a[3] + grow
        e = lerp(r0, r1, t0) + 0.008
        out = [PD.group([limb([(0, 0, L * t0), (0, 0, L * (t0 + t1) / 2), (0, 0, L * t1)], [2 * lerp(r0, r1, t) - 0.004 for t in (t0, (t0 + t1) / 2, t1)])], **FM.seat(el, d)),
               self.bands(el, wr, r0, r1, t0, t1, pitch, 0.01, tilt=0.01, seed=seed + (4 if side == 'l' else 0)),
               PD.group([limb([(e * 0.4, -e * 0.9, L * t0 + 0.01), (e * 0.55, -e * 1.05, L * t0 + 0.045), (e * 0.5, -e * 1.0, L * t0 + 0.085)], [(0.024, 0.008, 0.02), (0.026, 0.008, 0.02), (0.016, 0.007, 0.014)])],
                        blend=0.0015, **FM.seat(el, d))]
        return out

    def head(self, H):
        """The at/turn of head space (an unscaled head's metres, z = 0 at the eyes), and its scale: multiply by it."""
        s = float(np.cbrt(abs(H.to_3x3().determinant())))
        R = H.to_3x3() * (1.0 / s)
        return dict(at=tuple(H.translation), turn=tuple(math.degrees(a) for a in R.to_euler('XYZ'))), s


# ------------------------------------------------------------------------------------------------ small things
def buckle(at, yaw, w=0.05, h=0.054, t=0.012, pitch=0.0):
    """An iron buckle, its tongue across it."""
    a, b, k = w / 2, h / 2, 0.011
    return PD.group([PD.slab([(-a, -b), (a, -b), (a, b), (-a, b)], t, on='xz', corner=0.008, round=0.006),
                     PD.cut(PD.slab([(-a + k, -b + k), (a - k, -b + k), (a - k, b - k), (-a + k, b - k)], 0.06, on='xz', corner=0.003)),
                     limb([(-a + 0.003, -t * 0.5, 0.0), (a - 0.002, -t * 0.65, 0.0)], 0.0085)], blend=0.0015, at=tuple(at), turn=(pitch, 0.0, yaw))


def stitches(outline, every=0.026, L=0.014, seed=0):
    """Coarse stitches over the edge of a patch: `outline` in the xz plane. Returns each stitch's two ends."""
    rnd = random.Random(seed)
    out = []
    n = len(outline)
    for i in range(n):
        a, b = Vector((outline[i][0], 0, outline[i][1])), Vector((outline[(i + 1) % n][0], 0, outline[(i + 1) % n][1]))
        e = b - a
        nrm = Vector((-e.z, 0, e.x)).normalized()
        m = max(1, int(e.length / every))
        for k in range(m):
            c = a + e * ((k + 0.5) / m)
            j = nrm * (L * rnd.uniform(0.8, 1.3) / 2) + e.normalized() * rnd.uniform(-0.003, 0.003)
            out.append((c - j, c + j))
    return out


def rag_end(path, w0=0.05, w1=0.03, t=0.008, folds=2, flat=(1.0, 0.0, 0.0), seed=0, tear=True, over=1.55):
    """A strip of torn cloth streaming along `path` (points): `folds` rolls side by side, their ends torn uneven."""
    rnd = random.Random(seed)
    P = [Vector(p) for p in path]
    n = len(P)
    out = []
    ax = Vector(flat).normalized()
    for k in range(folds):
        u = (k + 0.5) / folds - 0.5
        cut = n if not tear else max(3, n - rnd.randint(0, max(1, n // 4)))
        pts, ds = [], []
        for i in range(cut):
            v = i / (n - 1)
            w = lerp(w0, w1, v)
            wig = 0.004 * math.sin(3.0 * v + 2.1 * k + seed)
            pts.append(P[i] + ax * (u * w) + Vector((0, (-1) ** k * t * 0.45 + wig, wig)))
            q = w / folds * over
            e = Vector((abs(ax.x) * q + t, abs(ax.y) * q + t, abs(ax.z) * q + t)) * (1.0 if i < cut - 1 else 0.55)
            ds.append(tuple(e))
        out.append(limb(pts, ds, blend=0.004))
    return out


def rope(points, d=0.012, seed=0, twist=0.02):
    """A laid rope: two strands turning round each other along the points."""
    P = [Vector(p) for p in points]
    out = []
    dense = []
    for a, b in zip(P[:-1], P[1:]):
        m = max(2, int((b - a).length / (twist * 0.5)))
        dense += [a + (b - a) * (k / m) for k in range(m)]
    dense.append(P[-1])
    for h in (0.0, math.pi):
        pts = []
        run = 0.0
        for i, p in enumerate(dense):
            if i:
                run += (p - dense[i - 1]).length
            t = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]).normalized()
            u = t.cross(Vector((0.3, 0.9, 0.3))).normalized()
            v = t.cross(u)
            q = TAU * run / (twist * 2) + h
            pts.append(p + (u * math.cos(q) + v * math.sin(q)) * d * 0.27)
        out.append(limb(pts, d * 0.62, blend=0.001))
    return out


def tufts(points, L=0.07, d=0.026, seed=0, curl=0.25, down=0.75, blend=0.004):
    """Locks of a pelt: from each (point, way out), a fat lock tapering outward and down, no two alike."""
    rnd = random.Random(seed)
    out = []
    for p, n in points:
        p, n = Vector(p), Vector(n).normalized()
        side = n.cross(Vector((0, 0, 1))).normalized() * rnd.uniform(-curl, curl)
        g = (n * (1.0 - 0.5 * down) + side + Vector((0, 0, -down * rnd.uniform(0.7, 1.2)))).normalized()
        ln, q = L * rnd.uniform(0.75, 1.3), d * rnd.uniform(0.8, 1.2)
        a = p - n * q * 0.25
        out.append(limb([a, a + g * ln * 0.5 + n * 0.008, a + g * ln], [q, q * 0.85, q * 0.24], blend=blend))
    return out


# ------------------------------------------------------------------------------------------------ what heads wear
# Head space, an unscaled head. The heads are built elsewhere (looks.build_head) with their hair fitted under these: the
# hood's inside and opening, and the bowl a helm or a kettle hat is raised on. Keep them as gb/face.py has them.
HOOD_BALL = ((0.0, 0.009, 0.014), (0.093, 0.116, 0.112), 10.0)
HOOD_BEAK = ((0.0, -0.035, 0.117), (0.0, -0.106, 0.034), 0.008)
HOOD_PEAK = ((0.0, 0.07, 0.06), (0.0, 0.15, 0.0), 0.04, 0.013)
HOOD_NECK = ((0.0, 0.03, -0.06), (0.0, 0.026, -0.3), 0.097)
HOOD_AXIS = 0.012
HOOD_OPEN = ((-0.4, -0.14, -0.08, -0.025, 0.0, 0.01, 0.016), (50.0, 52.0, 55.0, 50.0, 40.0, 26.0, 0.0))
HELM_C, HELM_R = (0.0, 0.014, 0.022), (0.08, 0.108, 0.092)
HELM_RIM = (0.03, 0.006, -0.02)


def _hood_mass(s, g, blend, neck_to=-0.2):
    """The hood's inside grown by g (m, head space), at scale s."""
    c, r, tilt = HOOD_BALL
    (a, b, q), (pa, pb, qa, qb), (na, nb, nr) = HOOD_BEAK, HOOD_PEAK, HOOD_NECK

    def S(p):
        return tuple(x * s for x in p)
    return [PD.ball(S(c), tuple(2 * (x + g) * s for x in r), turn=(tilt, 0, 0)),
            limb([S(a), S([(x + y) / 2 for x, y in zip(a, b)]), S(b)], 2 * (q + g) * s, blend=blend * s * 0.6),
            limb([S(pa), S([(x + y) / 2 for x, y in zip(pa, pb)]), S(pb)], [2 * (qa + g) * s, (qa + qb + 2 * g) * s, 2 * (qb + g) * s], blend=blend * s),
            limb([S(na), S((0.0, 0.028, (na[2] + neck_to) / 2)), S((0.0, 0.026, neck_to))], 2 * (nr + g) * s, blend=blend * s * 1.3)]


def _hood_rho(z, th):
    """How far from the hood's axis its inside is at height z, angle th off straight ahead (radians)."""
    c, r, tilt = HOOD_BALL
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    na, nr = HOOD_NECK[0], HOOD_NECK[2]
    x, y = math.sin(th), -math.cos(th)
    best = 0.02
    for k in range(120):
        q = 0.02 + 0.0012 * k
        px, py = q * x, HOOD_AXIS + q * y
        dy, dz = py - c[1], z - c[2]
        ly, lz = dy * ct + dz * st, -dy * st + dz * ct
        inside = (px / r[0]) ** 2 + (ly / r[1]) ** 2 + (lz / r[2]) ** 2 < 1.0
        inside |= z < na[2] and px * px + (py - 0.029) ** 2 < nr * nr
        if inside:
            best = q
    return best


def hood(s, thick=0.013, neck_to=-0.17, seed=0, lip=0.017):
    """A hood worn low, in head space times s: a shell of heavy cloth over the skull, its peak out over the brow, folds
    hanging from the crown, a rolled lip round the face, open to the jaw."""
    rnd = random.Random(seed)

    def S(p):
        return tuple(x * s for x in p)
    sh = _hood_mass(s, thick, 0.03, neck_to)
    for sd in (-1.0, 1.0):              # folds falling from the crown behind the opening
        for k in range(4):
            th = math.radians(74.0 + 24.0 * k + rnd.uniform(-5, 5))
            pts, ds = [], []
            for j, z in enumerate((0.085, 0.045, 0.0, -0.06, -0.12, neck_to)):
                q = _hood_rho(max(z, -0.4), th) + thick * 0.75 + 0.002 * math.sin(k * 2 + j)
                a = th + 0.1 * math.sin(j * 0.9 + k)
                pts.append(S((sd * q * math.sin(a), HOOD_AXIS - q * math.cos(a), z)))
                ds.append((0.01, 0.018, 0.022, 0.026, 0.026, 0.02)[j] * s)
            sh.append(limb(pts, ds, blend=0.01 * s))
    sh.append(PD.cut(PD.group(_hood_mass(s, 0.0, 0.03, neck_to - 0.06), blend=0.02 * s), blend=0.002))
    zs = (-0.24, -0.14, -0.08, -0.025, 0.0, 0.01, 0.0165)
    half = [(max(0.0, _hood_rho(z, math.radians(np.interp(z, *HOOD_OPEN))) * math.sin(math.radians(np.interp(z, *HOOD_OPEN)))), z) for z in zs]
    poly = [(x * s, z * s) for x, z in half] + [(-x * s, z * s) for x, z in reversed(half[:-1])]
    sh.append(PD.cut(PD.slab(poly, 0.3 * s, on='xz', at=S((0.0, HOOD_AXIS - 0.15, 0.0))), blend=0.003))
    edge = []
    for z in (-0.16, -0.12, -0.08, -0.04, -0.01, 0.006, 0.014):
        th = math.radians(np.interp(z, *HOOD_OPEN))
        q = _hood_rho(z, th) + thick * 0.5
        edge.append((q * math.sin(th), HOOD_AXIS - q * math.cos(th), z))
    for sd in (-1.0, 1.0):              # creases drawn back from the brow
        for z0, y0, d in ((0.05, -0.085, 0.0), (0.09, -0.06, 0.004), (0.015, -0.06, 0.006)):
            sh.append(PD.raise_(limb([S((sd * 0.07, y0, z0)), S((sd * (0.1 + d), y0 + 0.05, z0 + 0.012)), S((sd * 0.1, y0 + 0.11, z0 - 0.012))], [0.01 * s, 0.018 * s, 0.01 * s]), by=0.005, blend=0.014))
    top_ = [(0.0, -0.118, 0.062), (0.0, -0.088, 0.115), (0.0, -0.04, 0.145), (0.0, 0.03, 0.15), (0.0, 0.1, 0.11), (0.0, 0.165, 0.02), (0.0, 0.14, -0.05)]
    sh.append(limb([S(p) for p in top_], 0.0075 * s, on_surface=0.0, blend=0.004))      # the seam over its crown
    for x, z in ((-0.03, 0.105), (0.035, 0.1), (-0.055, 0.075), (0.02, 0.13)):          # and the cloth sagging from it
        sh.append(PD.raise_(limb([S((x, -0.1, z)), S((x * 1.7, -0.06, z - 0.004)), S((x * 2.2, 0.0, z - 0.02))], [0.01 * s, 0.018 * s, 0.01 * s]), by=0.0045, blend=0.014))
    sh.append(PD.raise_(PD.ball(S((0.0, 0.0, 0.05)), 0.4 * s), by=0.0018, rough=0.045, blend=0.03))
    q = _hood_rho(0.018, 0.0) + thick * 0.6
    loop = [S(p) for p in edge] + [S((0.0, HOOD_AXIS - q - 0.004, 0.02))] + [S((-x, y, z)) for x, y, z in reversed(edge)]
    sh.append(limb(loop, lip * s, blend=0.004))
    return PD.group(sh, blend=0.012 * s)


def nasal_helm(seed=0):
    """An iron skullcap in head space: a dented bowl, riveted straps crossed over it, a band round its rim, a nasal.
    Returns (iron, rivets)."""
    (cx, cy, cz), (rx, ry, rz) = HELM_C, HELM_R
    f, sd, b = HELM_RIM
    tilt = math.degrees(math.atan2(f - b, 2 * ry))
    g = 0.0055
    ex, ey, ez = rx + g, ry + g, rz + g

    def rim(a, lift=0.0, up=0.0):
        t = math.radians(a)
        z = sd + (f - b) / 2 * -math.sin(t) + up
        q = math.sqrt(max(0.05, 1.0 - ((z - cz) / ez) ** 2))
        return ((ex + lift) * q * math.cos(t) + cx, (ey + lift) * q * math.sin(t) + cy, z)
    ring = [rim(20.0 * k, 0.002) for k in range(18)]
    iron = [PD.group([PD.ball(HELM_C, (2 * ex, 2 * ey, 2 * ez)),
                      PD.cut(PD.slab([(-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3)], 0.2, on='xy', at=(cx, cy, sd - 0.1), turn=(-tilt, 0, 0)))], blend=0.001),
            PD.raise_(PD.ball((0.05, -0.055, 0.09), 0.05), by=-0.007, blend=0.022),
            PD.raise_(PD.ball((-0.06, 0.03, 0.075), 0.045), by=-0.006, blend=0.02),
            limb(ring + [ring[0]], (0.008, 0.008, 0.022), blend=0.001)]
    over = [(0.0, cy - ey * math.cos(t), cz + ez * math.sin(t)) for t in [math.pi * (0.06 + 0.88 * k / 10) for k in range(11)]]
    side = [(ex * math.cos(t), cy, cz + ez * math.sin(t)) for t in [math.pi * (0.02 + 0.96 * k / 10) for k in range(11)]]
    iron += [limb(over, (0.026, 0.008, 0.008), blend=0.001), limb(side, (0.008, 0.026, 0.008), blend=0.001),
             PD.ball((0.0, cy, cz + ez + 0.002), (0.036, 0.036, 0.014), blend=0.002),
             limb([(0, -0.1055, 0.036), (0, -0.1115, 0.012), (0, -0.1165, -0.014), (0, -0.117, -0.03)], [(0.03, 0.007, 0.02), (0.02, 0.008, 0.02), (0.021, 0.008, 0.02), (0.027, 0.007, 0.014)], blend=0.002)]
    riv = [rim(20.0 * k + 10.0, 0.007) for k in range(18)]
    riv += [(0.0, cy - (ey + 0.004) * math.cos(t), cz + (ez + 0.004) * math.sin(t)) for t in [math.pi * q for q in (0.2, 0.34, 0.66, 0.8)]]
    riv += [((ex + 0.004) * math.cos(t), cy, cz + (ez + 0.004) * math.sin(t)) for t in [math.pi * q for q in (0.17, 0.32, 0.68, 0.83)]]
    return iron, FM.rivets(riv, 0.0082)


HAT_TILT, HAT_RIM = 13.0, -0.012        # as the Karsk kettle hat sits: higher at the brow than at the nape


def kettle_hat(brim=0.056, drop=0.026, seed=0):
    """A kettle hat in its own frame (the bowl's centre the origin): a bashed bowl under crossed straps, a wide brim
    sloping down all round with a turned edge. Hollow. Returns (iron, rivets)."""
    rx, ry, rz = HELM_R[0] + 0.006, HELM_R[1] + 0.006, HELM_R[2] + 0.014
    zr = HAT_RIM

    def cone(z, t):
        return limb([(0, 0, zr - drop + z), (0, 0, zr + 0.004 + z)], [(2 * (rx + brim), 2 * (ry + brim), t), (2 * (rx - 0.002), 2 * (ry - 0.002), t)])
    big = [(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)]
    wav = [(rx + brim + 0.001) * 1.0, (ry + brim + 0.001) * 1.0]
    edge = [(wav[0] * math.cos(TAU * k / 24), wav[1] * math.sin(TAU * k / 24), zr - drop + 0.004 * math.sin(TAU * k / 12 + 1.0)) for k in range(24)]
    iron = [PD.group([cone(0.0, 0.007), PD.cut(cone(-0.0075, 0.007), blend=0.001), PD.cut(PD.slab(big, 0.2, on='xy', at=(0, 0, zr - drop - 0.1055)), blend=0.001)], blend=0.001),
            PD.group([PD.ball((0, 0, 0), (2 * rx, 2 * ry, 2 * rz)), PD.cut(PD.slab(big, 0.3, on='xy', at=(0, 0, zr - 0.152)), blend=0.001)], blend=0.001)]
    iron = [PD.group([PD.group(iron, blend=0.004), PD.cut(PD.ball((0, 0, -0.004), (2 * rx - 0.028, 2 * ry - 0.028, 2 * rz - 0.036)), blend=0.001)], blend=0.001)]
    iron += [limb(edge + [edge[0]], 0.0095, blend=0.002),
             PD.raise_(PD.ball((-0.045, -0.06, 0.062), 0.05), by=-0.0055, blend=0.034),
             PD.raise_(PD.ball((0.07, 0.03, 0.05), 0.04), by=-0.005, blend=0.024),
             PD.raise_(PD.ball((0.1, -0.1, zr - drop), 0.09), by=-0.0015, rough=0.05, blend=0.03)]
    e = 0.0015
    over = [(0.0, -(ry + e) * math.cos(t), (rz + e) * math.sin(t)) for t in [math.pi * (0.02 + 0.96 * k / 10) for k in range(11)]]
    side = [((rx + e) * math.cos(t), 0.0, (rz + e) * math.sin(t)) for t in [math.pi * (0.02 + 0.96 * k / 10) for k in range(11)]]
    band = [((rx + 0.003) * math.cos(TAU * k / 18), (ry + 0.003) * math.sin(TAU * k / 18), zr + 0.012) for k in range(18)]
    iron += [limb(over, (0.024, 0.007, 0.007), blend=0.001), limb(side, (0.007, 0.024, 0.007), blend=0.001),
             limb(band + [band[0]], (0.008, 0.008, 0.02), blend=0.001), PD.ball((0, 0, rz + 0.002), (0.034, 0.034, 0.014), blend=0.002)]
    riv = [((rx + 0.008) * math.cos(TAU * (k + 0.5) / 16), (ry + 0.008) * math.sin(TAU * (k + 0.5) / 16), zr + 0.012) for k in range(16)]
    riv += [(0.0, -(ry + 0.005) * math.cos(t), (rz + 0.005) * math.sin(t)) for t in [math.pi * q for q in (0.16, 0.3, 0.7, 0.84)]]
    riv += [((rx + 0.005) * math.cos(t), 0.0, (rz + 0.005) * math.sin(t)) for t in [math.pi * q for q in (0.16, 0.3, 0.7, 0.84)]]
    riv += [((rx + brim * 0.84) * math.cos(TAU * k / 14), (ry + brim * 0.84) * math.sin(TAU * k / 14), zr - drop * 0.78 + 0.005) for k in range(14)]
    return iron, FM.rivets(riv, 0.0082)


def hat_on(H):
    """The matrix that sets a kettle hat on a head placed by H."""
    return H @ Matrix.Translation(HELM_C) @ Matrix.Rotation(math.radians(-HAT_TILT), 4, 'X')


def hat_slung(at, crown=(0.0, 1.0, 0.25), scale=1.08):
    """The matrix of a kettle hat hung at `at`, its crown turned along `crown`."""
    return Matrix.Translation(Vector(at)) @ A.frame(crown, back=(0.0, 0.0, -1.0)) @ Matrix.Scale(scale, 4)


# ------------------------------------------------------------------------------------------------ a round shield
def round_shield(r=0.29, dish=0.03, boss=0.068, plank=0.1, seed=0):
    """A round shield of boards in its own frame: its face along +Z, the boards along Y (grit.planks' seams fall between
    them), its boss at the origin's front. Returns shape lists: boards, rawhide, iron, nails."""
    rnd = random.Random(seed)

    def z(x):
        return dish * (1.0 - (x / r) ** 2)
    boards = []
    for i in range(-3, 4):
        x = i * plank
        half = math.sqrt(max(0.0, r * r - (abs(x) - plank / 2) ** 2)) if abs(x) > plank / 2 else r
        if half <= 0.02:
            continue
        yaw = -math.degrees(math.atan(-2 * dish * x / (r * r)))
        a, b = half + 0.03, half + 0.03
        lift = rnd.uniform(-0.0022, 0.0022)
        boards.append(PD.group([PD.slab([(-plank / 2 + 0.0012, -a), (plank / 2 - 0.0012, -a), (plank / 2 - 0.0012, b), (-plank / 2 + 0.0012, b)], 0.018, on='xy', corner=0.003, round=0.006)],
                               at=(x, 0, z(x) - 0.009 + lift), turn=(0.0, yaw, 0.0), blend=0.0008))
    disc = [(r * math.cos(TAU * k / 48), r * math.sin(TAU * k / 48)) for k in range(48)]
    boards.append(PD.keep(PD.slab(disc, 0.4, on='xy'), blend=0.001))
    for x0, y0, x1, y1, dp in ((-0.19, 0.1, -0.05, 0.19, 5), (0.08, 0.2, 0.2, 0.05, 4), (-0.21, -0.08, -0.11, -0.19, 5), (0.09, -0.12, 0.17, -0.2, 5), (0.03, 0.13, 0.12, 0.09, 4)):
        boards.append(PD.raise_(limb([(x0, y0, z(x0)), (x1, y1, z(x1))], [(0.005, 0.005, 0.03), (0.009, 0.009, 0.03)]), by=-dp / 1000.0, blend=0.005))
    boards.append(PD.cut(limb([(0.235, 0.215, 0.02), (0.15, 0.17, 0.02)], [(0.036, 0.036, 0.1), (0.004, 0.004, 0.1)]), blend=0.002))     # hacked at the edge
    boards.append(PD.cut(limb([(-0.06, 0.32, 0.02), (-0.035, 0.225, 0.02)], [(0.03, 0.03, 0.1), (0.004, 0.004, 0.1)]), blend=0.002))
    hide, m = [], 40
    pts, ds = [], []
    for k in range(m):
        t = TAU * k / m
        q = r + rnd.uniform(-0.002, 0.002)
        pts.append((q * math.cos(t), q * math.sin(t), z(q * math.cos(t)) - 0.007))
        e = 0.027 * rnd.uniform(0.9, 1.14)
        ds.append((e, e, e * 1.05))
    hide.append(limb(pts + [pts[0]], ds + [ds[0]]))
    for k in range(26):                 # the thong that lashes the hide round the edge
        t = TAU * (k + rnd.uniform(-0.15, 0.15)) / 26
        q, s = r - 0.026, 0.05
        c0 = (q * math.cos(t), q * math.sin(t), z(q * math.cos(t)) + 0.0035)
        c1 = ((r + 0.004) * math.cos(t + s * 0.5), (r + 0.004) * math.sin(t + s * 0.5), z(r * math.cos(t)) + 0.0085)
        c2 = ((r + 0.014) * math.cos(t + s), (r + 0.014) * math.sin(t + s), z(r * math.cos(t)) - 0.01)
        hide.append(limb([c0, c1, c2], 0.0085, blend=0.001))
    zb = dish + 0.002
    iron = [PD.ball((0, 0, zb), (2 * boss + 0.05, 2 * boss + 0.05, 0.016)), PD.ball((0, 0, zb + 0.004), (2 * boss - 0.004, 2 * boss - 0.004, 0.118), blend=0.006),
            FM.ring(zb + 0.004, boss * 0.98, boss * 0.98, 0.009, 0.01, blend=0.002), PD.ball((0, 0, zb + 0.062), (0.03, 0.03, 0.018), blend=0.004),
            PD.raise_(PD.ball((0.03, 0.02, zb + 0.05), 0.05), by=-0.008, blend=0.02), PD.raise_(PD.ball((-0.03, -0.03, zb + 0.04), 0.04), by=-0.006, blend=0.02)]
    nails = [((boss + 0.016) * math.cos(TAU * (k + 0.5) / 8), (boss + 0.016) * math.sin(TAU * (k + 0.5) / 8), zb + 0.007) for k in range(8)]
    for k in range(14):
        t = TAU * (k + rnd.uniform(-0.2, 0.2)) / 14
        nails.append(((r - 0.05) * math.cos(t), (r - 0.05) * math.sin(t), z((r - 0.05) * math.cos(t)) + 0.002))
    return boards, hide, iron, FM.rivets(nails, 0.0135)
