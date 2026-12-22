"""The Conclave's own forms as 3D Builds shapes (gb/pd.py), shared by its Acolytes, Blight-Mages and Blight-Sorcerers.

The uniform is the robe the company's runaway threw off: undyed wool gone ash-grey, open down the front over a soot-dark
under-robe, a rope girdle hung with bone charms, two mantles over the shoulders, a deep cowl, and in the cowl's shadow a
mask of bone where a face should be. Rank is worn in the flesh and in bone: one grafted arm, then both, then a crown of
horns and fires turning about it.

wear() dresses a posed body in all of that and returns the surfaces it hung the cloth on, so that whatever an asset adds
(a pendant, a train, a fringe) lies on the same cloth. The mask, the hood, the crown and the ashfire's flame are made in
the head's own space, or the flame's, and shared by every one of them (art/builds/conclave). Metres, figure space, unless
a function says otherwise. Nobody here holds anything: a bow or a staff is a picture (art/weapons), and the fists that
carry one are closed on nothing.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from . import body as BD
from . import face as F
from . import forms as FM
from . import forms_acolyte as FA
from . import garb as GB
from . import grit as G
from . import kit as K
from . import mat as M
from . import pd as PD

TAU = 2.0 * math.pi
SHARED = 'conclave'         # the family of the parts every rank shares
LIGHT = GB.ASHFIRE[False][4]


def rad(a):
    return math.radians(a)


# ------------------------------------------------------------------------------------------------ materials
def materials(n=1):
    """The Conclave's cloth, bone and iron (look n: 1 an ash-grey robe under a darker mantle, 2 a cinder-dark robe under a
    paler one)."""
    robe, mantle, low = {1: ('#8f8a82', '#6b6a69', '#3d3a3b'), 2: ('#625e5b', '#8b867e', '#343133')}[n]
    return dict(
        robe=G.cloth(f'cl_robe{n}', color=robe, blood=0.12, mud=0.9, grime=0.75, seed=71 + n, ash=0.3, char=(0.13, 0.9)),
        tail=G.cloth(f'cl_tail{n}', color={1: '#5a5652', 2: '#45413f'}[n], blood=0.1, mud=0.5, grime=0.8, seed=72 + n, ash=0.1, char=(0.03, 0.5)),
        mantle=G.cloth(f'cl_mantle{n}', color=mantle, blood=0.06, mud=0.3, grime=0.75, seed=73 + n, ash=0.5),
        hood=G.cloth(f'cl_hood{n}', color=mantle, blood=0.03, mud=0.0, grime=0.8, seed=75 + n, ash=0.4),
        low=G.cloth(f'cl_low{n}', color=low, blood=0.1, mud=0.5, grime=0.6, seed=77 + n, ash=0.15),
        under=G.cloth('cl_under', color='#2c2829', blood=0.1, mud=1.1, grime=0.5, seed=79),
        stole=G.cloth('cl_stole', color='#4b4050', blood=0.2, mud=0.7, grime=0.7, seed=82, ash=0.3),
        coarse=G.cloth(f'cl_coarse{n}', color={1: '#5d5057', 2: '#7a7069'}[n], blood=0.3, mud=0.9, grime=0.8, seed=84, ash=0.3),
        mark=G.cloth('cl_mark', color='#b9ad92', blood=0.15, mud=0.4, grime=0.8, seed=80),
        linen=G.cloth('cl_linen', color='#75695a', blood=0.4, mud=0.0, grime=0.9, seed=78),
        rope=G.cloth('cl_rope', color='#a0977f', blood=0.05, mud=0.3, grime=0.9, seed=81),
        cord=G.leather('cl_cord', color='#4a3a2c', seed=44, crackle=0.1),
        boots=G.leather('cl_boots', color='#40332a', mud=1.8, seed=12, scuff_c='#6d5945', crackle=0.1, cells=110.0),
        leather=G.leather('cl_leather', color='#3a2a1f', mud=1.0, seed=83, crackle=0.1, cells=110.0),
        iron=G.steel('cl_iron', color='#4b4c4f', rough=0.6, rust=0.65, blood=0.15, seed=6, edge=0.7, scratch=0.4, dirt=0.6),
        bone=G.cloth('cl_bone', color='#d3c9b0', blood=0.0, mud=0.0, grime=0.95, seed=58, kind='bone'),
        old_bone=G.cloth('cl_old_bone', color='#a89c80', blood=0.05, mud=0.0, grime=0.95, seed=59, kind='bone'),
        void=G.flat('cl_void', '#0b090c'))


# ------------------------------------------------------------------------------------------------ cloth
class Sheet:
    """A drape (what Folds needs of a garb.Drape) whose radii are given, or worked out by `lay`."""

    def __init__(self, A, Zg, R, oy, closed=True):
        self.A, self.Zg, self.R, self.oy, self.closed = np.asarray(A, np.float32), Zg.astype(np.float32), R.astype(np.float32), oy, closed
        self.Z = self.Zg[:, 0]


def lay(D, z0, z1, clear, rows=12, oy=0.01, step=6.0):
    """Cloth lying close on the trunk from height z0 down to z1, `clear` off it."""
    A = np.arange(0.0, 360.0, step, dtype=np.float32)
    Zg = np.repeat((z0 + (z1 - z0) * np.linspace(0.0, 1.0, rows))[:, None], len(A), 1)
    a = np.radians(A)
    dirs = np.column_stack((np.cos(a), np.sin(a), np.zeros(len(a)))).astype(np.float32)
    R = []
    for j in range(rows):
        O = np.column_stack((np.zeros(len(a)), np.full(len(a), oy), Zg[j])).astype(np.float32)
        r = D.outer(O, dirs, clear, arms=False)
        for _ in range(3):
            r = 0.25 * np.roll(r, 1) + 0.5 * r + 0.25 * np.roll(r, -1)
        R.append(r)
    R = np.array(R)
    R[1:-1] = 0.25 * R[:-2] + 0.5 * R[1:-1] + 0.25 * R[2:]
    return Sheet(A, Zg, R, oy)


class Folds:
    """Heavy cloth hanging on a drape (garb.Drape: how far out it must stand), as a sculptor would model it: a round core,
    and over it one long swelling ridge for every fold, thin at the top and full at the hem, some of them forked. A shell of
    it, cut hollow, is a robe or a mantle; a solid one goes underneath.

    n: how many folds round it; depth: how far a ridge stands out at the hem (m), start: how much of that it has at the top;
    drift: how far folds wander round as they fall (degrees); full: how much of its share of the cloth a ridge takes; ragged:
    how deep the hem is torn (m). Angles are degrees round from the figure's left (-90: the front); t runs down it, 0 to 1."""

    def __init__(self, drape, n=13, depth=0.03, start=0.15, power=0.8, seed=0, drift=6.0, full=0.98, ragged=0.03, lo=0.018, forks=0.5, cap=0.075, vary=0.3):
        self.d, self.depth, self.start, self.power, self.ragged, self.lo, self.cap = drape, depth, start, power, ragged, lo, cap
        rnd = random.Random(seed)
        A_ = drape.A
        self.A = np.append(A_, A_[0] + 360.0)
        self.R = np.concatenate((drape.R, drape.R[:, :1]), 1)
        self.Zg = np.concatenate((drape.Zg, drape.Zg[:, :1]), 1)
        self.L = float(abs(self.Zg[-1].mean() - self.Zg[0].mean()))
        w = [rnd.uniform(1.0 - vary, 1.0 + 1.3 * vary) for _ in range(n)]
        at_, self.ridges = -90.0 - 180.0 * w[0] / sum(w), []
        for k, x in enumerate(w):
            sp = x / sum(w) * 360.0
            ph = rnd.uniform(0, TAU)
            self.ridges.append(dict(a=at_ + sp / 2, w=sp * full, amp=rnd.uniform(0.6, 1.0), ph=ph, dr=drift * rnd.uniform(-1, 1), t0=0.0))
            if rnd.random() < forks:            # a lesser fold rises beside it, part of the way down
                self.ridges.append(dict(a=at_ + sp * rnd.choice((0.04, 0.96)), w=sp * 0.5, amp=rnd.uniform(0.45, 0.8), ph=ph + 1.0, dr=drift * rnd.uniform(-1, 1), t0=rnd.uniform(0.25, 0.55)))
            at_ += sp
        self.ph = [rnd.uniform(0, TAU) for _ in range(4)]
        self.rnd = rnd

    def _grid(self, G, a, t):
        a = (a - self.A[0]) % 360.0 + self.A[0]
        n = G.shape[0] - 1
        u = min(max(t, 0.0), 1.0) * n
        k = min(int(u), n - 1)
        r0, r1 = np.interp(a, self.A, G[k]), np.interp(a, self.A, G[k + 1])
        return float(r0 + (r1 - r0) * (u - k))

    def _swell(self, t):
        return self.depth * (self.start + (1.0 - self.start) * max(t, 0.0) ** self.power)

    def _ridge(self, r, t):
        """A ridge's place at t: its angle, the radius of its middle and its own radius."""
        a = r['a'] + r['dr'] * math.sin(1.7 * t + r['ph']) * t
        R = self._grid(self.R, a, t)
        up = 1.0 if r['t0'] == 0.0 else min(1.0, max(0.0, (t - r['t0']) / 0.3))
        q = max(self.lo / 2, rad(r['w']) * R * 0.5)
        q = min(q, self.cap)
        top = R + self._swell(t) * r['amp'] * (0.25 + 0.75 * up) - (0.012 * (1.0 - up))
        return a, top - q, q

    def _core(self, t):
        return -0.45 * self._swell(t) - 0.003

    def at(self, a, t, lift=0.0, env=False):
        """A place on the cloth at angle a, t of the way down; env: over the tops of its folds."""
        R, z = self._grid(self.R, a, t), self._grid(self.Zg, a, t)
        r = R + self._core(t)
        if env:
            r = R + self._swell(t) * 0.72
        else:
            for rg in self.ridges:
                if t < rg['t0']:
                    continue
                b, rc, q = self._ridge(rg, t)
                x = rc * math.sin(rad(b - a))
                if math.cos(rad(b - a)) > 0 and abs(x) < q:
                    r = max(r, rc * math.cos(rad(b - a)) + math.sqrt(q * q - x * x))
        r += lift
        return Vector((r * math.cos(rad(a)), self.d.oy + r * math.sin(rad(a)), z))

    def out(self, a, t):
        """The way out of the cloth there, with its fall."""
        q = rad(a)
        d = self.at(a, min(1.0, t + 0.05), env=True) - self.at(a, max(0.0, t - 0.05), env=True)
        side = Vector((-math.sin(q), math.cos(q), 0.0))
        n = d.cross(side)
        return (n if n.x * math.cos(q) + n.y * math.sin(q) > 0 else -n).normalized()

    def _z(self, a, t):
        return self._grid(self.Zg, a, t) - max(0.0, t - 1.0) * self.L

    def t_at(self, z):
        """How far down the cloth height z is, at its back."""
        return float(np.interp(-z, [-self._grid(self.Zg, 90.0, t) for t in np.linspace(0, 1, 41)], np.linspace(0, 1, 41)))

    def solid(self, inset=0.0, t0=0.0, t1=1.0, rows=8, blend=0.012, past=0.0):
        """The core and its ridges, `inset` inside the face of the cloth, run on `past` metres below its hem."""
        secs, down = [], Vector((0.0, 0.0, -past))
        for t in np.linspace(t0, t1, 10):
            z = self._z(90.0, t)
            E = [self.at_z(a, z) + self._core(t) - inset for a in (0.0, 90.0, 180.0, 270.0)]
            secs.append((Vector(((E[0] - E[2]) / 2, self.d.oy + (E[1] - E[3]) / 2, z - inset)), (E[0] + E[2], E[1] + E[3], 0.03)))      # inset downward too: over the shoulders it lies flat
        out = [PD.limb([c for c, _ in secs], [d for _, d in secs])]
        if past:                        # a piece of its own: a limb is a smooth curve, and one more point would bend it
            c, d = secs[-1]
            out.append(PD.limb([c, c + down], [d, d], blend=blend))
        for b in self._gaps(t0, t1):    # where the body is squarer than the core, the valleys between ridges need a floor
            pts, q = [], 0.05
            for t in np.linspace(t0, t1, rows):
                r = self._grid(self.R, b, t) + 1.7 * self._core(t) - q
                pts.append(Vector((r * math.cos(rad(b)), self.d.oy + r * math.sin(rad(b)), self._z(b, t))))
            out.append(PD.limb(pts, 2.0 * (q - inset), blend=blend))
            if past:
                out.append(PD.limb([pts[-1], pts[-1] + down], 2.0 * (q - inset), blend=blend))
        for rg in self.ridges:
            pts, ds = [], []
            for t in np.linspace(max(t0, rg['t0']), t1, rows if rg['t0'] == 0.0 else max(4, rows - 3)):
                b, rc, q = self._ridge(rg, t)
                pts.append(Vector((rc * math.cos(rad(b)), self.d.oy + rc * math.sin(rad(b)), self._z(b, t))))
                ds.append(max(0.004, 2.0 * (q - inset)))
            out.append(PD.limb(pts, ds, blend=blend))
            if past:
                out.append(PD.limb([pts[-1], pts[-1] + down], ds[-1], blend=blend))
        return out

    def _gaps(self, t0, t1):
        """The angles at which the round core falls short of the cloth: the shoulders' corners, over the feet."""
        out = []
        for c in range(0, 360, 12):
            q, bad = rad(c), 0.0
            for t in np.linspace(t0, t1, 7):
                z = self._z(c, t)
                e = [self.at_z(x, z) for x in (0.0, 90.0, 180.0, 270.0)]
                rx, ry, ox, oy = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2, (e[0] - e[2]) / 2, (e[1] - e[3]) / 2
                r = self._grid(self.R, c, t)
                bad = max(bad, r * (1.0 - 1.0 / math.hypot((r * math.cos(q) - ox) / rx, (r * math.sin(q) - oy) / ry)))
            if bad > 0.022:
                out.append(float(c))
        return out

    def creases(self, n, t0=(0.02, 0.12), t1=(0.35, 0.8), w=(0.012, 0.022), seed=0, blend=0.006, sink=0.0, span=(0.0, 360.0)):
        """Smaller sharp folds between and over the big ones, from the gathers at the top."""
        rnd = random.Random(seed)
        out = []
        for k in range(n):
            a = span[0] + (span[1] - span[0]) * (k + rnd.uniform(0.15, 0.85)) / n
            u0, u1, d = rnd.uniform(*t0), rnd.uniform(*t1), rnd.uniform(*w)
            dr, ph = rnd.uniform(-9, 9), rnd.uniform(0, TAU)
            out.append(PD.limb([self.at(a + dr * v * v + 1.6 * math.sin(4 * v + ph), u0 + (u1 - u0) * v, -sink * d) for v in (0.0, 0.2, 0.45, 0.7, 1.0)], [0.5 * d, 0.95 * d, d, 0.75 * d, 0.3 * d], blend=blend))
        return out

    def at_z(self, a, z):
        """The drape's radius at angle a and height z."""
        a = (a - self.A[0]) % 360.0 + self.A[0]
        r = [np.interp(a, self.A, row) for row in self.R]
        h = [np.interp(a, self.A, row) for row in self.Zg]
        return float(np.interp(-z, [-x for x in h], r))

    def torn(self, m=26, wide=(0.02, 0.05), scoops=5, seed=0, skip=None):
        """What the hem has lost: long shallow scoops, and rents running up from it. Cutters, for one cut."""
        rnd = random.Random(seed)
        out = []
        for k in range(scoops):
            a = 360.0 * (k + rnd.uniform(0.2, 0.8)) / scoops
            p = self.at(a, 1.0, env=True)
            out.append(PD.group([PD.ball((0, 0, 0), (rnd.uniform(0.16, 0.3), 0.26, self.ragged * rnd.uniform(1.0, 1.9)))], at=p, turn=(0, 0, a + 90.0)))
        for k in range(m):
            a = 360.0 * (k + rnd.uniform(0.1, 0.9)) / m
            if skip and skip(a):
                continue
            deep = self.ragged * (rnd.uniform(0.5, 1.3) if rnd.random() < 0.8 else rnd.uniform(1.8, 3.2))
            w = rnd.uniform(*wide)
            p = self.at(a, 1.0, env=True)
            lean = rnd.uniform(-0.3, 0.3)
            out.append(PD.group([PD.limb([(-lean * 0.02, 0, -0.03), (0, 0, deep * 0.35), (lean * deep, 0, deep)], [(w, 0.22, 0.02), (w * 0.62, 0.22, 0.012), (0.004, 0.22, 0.004)])], at=p, turn=(0, 0, a + 90.0)))
        return out

    def shell(self, thick=0.012, t0=0.0, rows=8, cuts=(), over=(), seed=0, m=26, scoops=5, wide=(0.02, 0.05), rough=0.0028, skip=None, blend=0.012, flat_hem=True):
        """The cloth itself: solid, hollowed to `thick`, its hem cut and torn; cuts: more cutters."""
        z1 = float(self.Zg[-1].min())
        big = float(self.R.max()) + 0.2
        mid = Vector((0, self.d.oy, float(self.Zg.mean())))
        out = self.solid(0.0, t0, 1.0, rows, blend) + list(over)
        out.append(PD.raise_(PD.ball(mid, (3 * big, 3 * big, 4 * self.L)), by=rough, rough=0.045, blend=0.03))
        out.append(PD.cut(PD.group(self.solid(thick, t0, 1.0, rows, blend, past=0.16), blend=blend), blend=0.002))
        if flat_hem:
            out.append(PD.cut(PD.slab([(-big, -big), (big, -big), (big, big), (-big, big)], 0.3, on='xy', at=(0, 0, z1 - 0.15))))
        out.append(PD.cut(PD.group(self.torn(m, wide, scoops, seed, skip) + list(cuts), blend=0.0015), blend=0.002))
        return out

    def seam(self, a0, a1, m, up=0.03, d=0.009, lift=0.0015, seed=0, gap=0.05):
        """A line of stitching `up` metres over the hem, broken here and there."""
        rnd = random.Random(seed)
        out, run = [], []
        for k in range(m + 1):
            a = a0 + (a1 - a0) * k / m
            run.append(self.at(a, 1.0 - (up + 0.004 * math.sin(k * 1.7)) / self.L, lift))
            if rnd.random() < gap and len(run) > 5:
                out.append(PD.limb(run, d, blend=0.003))
                run = []
        if len(run) > 2:
            out.append(PD.limb(run, d, blend=0.003))
        return out

    def patch(self, a, t, w, h, spin=0.0, seed=0):
        """A square of cloth sewn over a hole: the surface lifted in its shape, and its stitches."""
        rnd = random.Random(seed)
        n = self.out(a, t)
        p = self.at(a, t)
        yaw = math.degrees(math.atan2(n.x, -n.y))
        R = Matrix.Rotation(rad(yaw), 3, 'Z') @ Matrix.Rotation(-math.asin(n.z), 3, 'X') @ Matrix.Rotation(rad(spin), 3, 'Y')
        e = tuple(math.degrees(x) for x in R.to_euler('XYZ'))
        x, z = w / 2, h / 2
        cs = [(-x, -z * 0.92), (x * 0.94, -z), (x, z * 0.95), (-x * 0.93, z)]
        out = [PD.raise_(PD.group([PD.slab(cs, 0.09, on='xz', corner=0.006)], at=p, turn=e), by=0.005, blend=0.0015)]
        st = []
        for (x0, z0), (x1, z1) in zip(cs, cs[1:] + cs[:1]):
            L = math.hypot(x1 - x0, z1 - z0)
            m = max(2, round(L / 0.021))
            ox, oz = (z1 - z0) / L, -(x1 - x0) / L
            for k in range(m):
                u = (k + 0.5 + rnd.uniform(-0.15, 0.15)) / m
                q = []
                for f in (-0.0085, 0.0085):
                    c = p + R @ Vector((x0 + (x1 - x0) * u + ox * f, 0.0, z0 + (z1 - z0) * u + oz * f))
                    b = math.degrees(math.atan2(c.y - self.d.oy, c.x))
                    tt = min(1.0, max(0.0, t - (c.z - p.z) / self.L))
                    q.append(self.at(b, tt, 0.0035))
                st.append(PD.limb(q, 0.0052))
        return out, st


def opening(surf, a, wide, t0=0.0, t1=1.05, m=8, gather=0.4):
    """Where cloth lies open down its front, about angle a, `wide` (m) at the hem and `gather` of the way to closed at the
    top: (a cutter, its two edges as places on the cloth)."""
    rows = []
    for j in range(m):
        t = t0 + (t1 - t0) * j / (m - 1)
        h = wide * 0.5 * max(0.0, (t - t0) / (t1 - t0)) ** gather + 0.001
        r = max(0.05, surf.at(a, min(t, 1.0), env=True).xy.length)
        rows.append((math.degrees(h / r), t))
    L = [surf.at(a - g, min(t, 1.0), env=False) for g, t in rows]
    R = [surf.at(a + g, min(t, 1.0), env=False) for g, t in rows]
    drop = surf.L * (t1 - 1.0)
    poly = [(p.x, p.z - (drop if j == m - 1 else 0.0)) for j, p in enumerate(L)] + [(p.x, p.z - (drop if j == 0 else 0.0)) for j, p in enumerate(reversed(R))]
    return PD.slab(poly, 0.5, on='xz', at=(0.0, -0.25 - 0.06, 0.0)), L, R


def panel(surf, a, width, t0, tear, n=11, lift=0.012, thick=0.012, folds=0.006, seed=0, rows=8, jag=0.05, waves=2.2, **kw):
    """A strip of cloth hanging down the front of another at angle a, lying over the tops of its folds. Returns (shape,
    where(x, t): a place on its face)."""
    rnd = random.Random(seed)
    ph = rnd.uniform(0, TAU)

    def where(x, t, up=0.0):
        r = max(0.05, (surf.at(a, t, env=True).xy - Vector((0.0, surf.d.oy))).length)
        p = surf.at(a + math.degrees(x / r), t, lift + up, env=True)
        q = rad(a)
        return p + Vector((math.cos(q), math.sin(q), 0.0)) * folds * math.sin(x / width * TAU * waves + ph) * (0.35 + 0.65 * t)
    out = []
    for k in range(n):
        x = (k / (n - 1) - 0.5) * width
        tb = tear - jag * (0.5 + 0.5 * math.sin(k * 0.9 + ph)) - jag * rnd.random() ** 2
        ts = [t0 + (tb - t0) * j / (rows - 1) for j in range(rows)]
        out.append(FA.flat([where(x, t) for t in ts], [width / (n - 1) * 1.9 * (1.0 if j < rows - 1 else 0.65) for j in range(rows)], thick, a + 90.0, blend=0.005))
    for s in (-0.5, 0.5):                       # its turned edges
        out.append(PD.limb([where(s * width, t0 + (tear - jag * 0.9 - t0) * u, 0.001) for u in np.linspace(0.0, 1.0, 7)], thick * 1.15, blend=0.003))
    return PD.group(out, **kw), where


# ------------------------------------------------------------------------------------------------ rope, chain, charms
def even(points, step, closed=False):
    """A path resampled evenly and eased."""
    P = np.array([tuple(p) for p in points], np.float64)
    if closed:
        P = np.concatenate((P, P[:1]))
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    n = max(3, int(round(s[-1] / step)))
    u = np.linspace(0.0, s[-1], n + 1)
    Q = np.stack([np.interp(u, s, P[:, k]) for k in range(3)], 1)
    for _ in range(3):
        if closed:
            R = np.concatenate((Q[-2:-1], Q, Q[1:2]))
            Q = 0.25 * R[:-2] + 0.5 * R[1:-1] + 0.25 * R[2:]
        else:
            Q[1:-1] = 0.25 * Q[:-2] + 0.5 * Q[1:-1] + 0.25 * Q[2:]
    return [Vector(q) for q in Q]


def rope(points, d=0.024, pitch=0.055, strands=3, closed=False, per=6, **kw):
    """Laid rope along a path, its strands standing out."""
    Q = even(points, pitch / per, closed)
    n = len(Q)
    prev, fr = Vector((0.0, 0.0, 1.0)), []
    for i in range(n):
        T = (Q[(i + 1) % (n - 1)] - Q[(i - 1) % (n - 1)] if closed else Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]).normalized()
        if abs(T.dot(prev)) > 0.97:
            prev = Vector((1.0, 0.0, 0.0))
        prev = (prev - T * prev.dot(T)).normalized()
        fr.append((prev.copy(), T.cross(prev)))
    turns = max(1, round((n - 1) / per)) if closed else (n - 1) / per
    out = []
    for s in range(strands):
        pts = []
        for i in range(n):
            q = TAU * (turns * i / (n - 1) + s / strands)
            pts.append(Q[i] + (fr[i][0] * math.cos(q) + fr[i][1] * math.sin(q)) * d * 0.24)
        if closed:
            pts[-1] = pts[0]
        out.append(PD.limb(pts, d * 0.55, blend=0.0012))
    return PD.group(out, **kw)


def rope_tail(path, d, seed=0, knots=(0.62, 0.95)):
    """The girdle's hanging end: rope along `path`, knotted, its last strands frayed."""
    rnd = random.Random(seed)
    Q = even(path, 0.012)
    out = [rope(path, d, pitch=0.046)]
    for k in knots:
        p = Q[min(int(k * (len(Q) - 1)), len(Q) - 1)]
        out.append(PD.group([PD.limb([(-d * 0.65, 0, -d * 0.35), (0, -d * 0.6, 0), (d * 0.65, 0, d * 0.35), (0, d * 0.6, 0), (-d * 0.65, 0, -d * 0.35)], d * 0.66),
                             PD.limb([(-d * 0.5, -d * 0.4, d * 0.55), (0, -d * 0.8, 0), (d * 0.5, -d * 0.4, -d * 0.55)], d * 0.58, blend=0.001), PD.ball((0, 0, 0), d * 1.2, blend=0.002)],
                            at=tuple(p), turn=(0, 0, rnd.uniform(-40, 40)), blend=0.0015))
    e = Q[-1]
    for i in range(7):
        a, r = TAU * i / 7, 0.012
        out.append(PD.limb([e, e + Vector((r * 0.6 * math.cos(a), r * 0.6 * math.sin(a), -0.018)), e + Vector((r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), -0.036 - 0.012 * rnd.random()))], [0.0095, 0.008, 0.005], blend=0.001))
    return out


def chain(points, link=0.026, d=0.0058, wide=0.6, **kw):
    """A chain along a path: oval links, each turned a quarter from the last."""
    pitch = link * 0.68
    Q = even(points, pitch)
    out = []
    for i in range(len(Q) - 1):
        a, b = Q[i], Q[i + 1]
        T = (b - a).normalized()
        u = Vector((0.0, 1.0, 0.0)) if abs(T.y) < 0.8 else Vector((1.0, 0.0, 0.0))
        s = (u - T * u.dot(T)).normalized()
        s = (T.cross(s) * (0.92 if i % 2 else 0.38) + s * (0.38 if i % 2 else -0.92)).normalized()
        c, h, w = (a + b) / 2, link / 2, link / 2 * wide
        pts = [c + T * h * math.sin(q) + s * w * math.cos(q) for q in [TAU * k / 9 for k in range(9)]]
        out.append(PD.limb(pts + [pts[0]], d))
    return PD.group(out, blend=0.0004, **kw)


def knuckle(p, d, L, r, seed=0):
    """A finger bone from p along d: a shaft drawn in at its middle, a double knob at each end."""
    p, d = Vector(p), Vector(d).normalized()
    s = d.cross(Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.8 else Vector((1.0, 0.0, 0.0))).normalized()
    out = [PD.limb([p, p + d * L * 0.5, p + d * L], [r * 1.5, r * 1.05, r * 1.35])]
    for e, k in ((p, 1.0), (p + d * L, 0.86)):
        out += [PD.ball(e + s * r * 0.55 * x, r * 1.55 * k, blend=0.002) for x in (-1.0, 1.0)]
    return PD.group(out, blend=0.003)


def bird_skull(at, yaw=0.0, size=1.0, tip=62.0):
    """A crow's skull hung by its crown, its bill down: a thin round brain-case, great eye holes, the bill's ridge."""
    s = size
    return PD.group([PD.ball((0, 0.004 * s, 0.0), (0.036 * s, 0.044 * s, 0.034 * s)), PD.limb([(0, -0.014 * s, -0.002 * s), (0, -0.034 * s, -0.005 * s), (0, -0.056 * s, -0.008 * s), (0, -0.074 * s, -0.014 * s)],
                     [(0.024 * s, 0.022 * s, 0.022 * s), (0.017 * s, 0.018 * s, 0.018 * s), (0.011 * s, 0.013 * s, 0.013 * s), 0.005 * s], blend=0.007),
                     PD.cut(PD.ball((0.0165 * s, -0.012 * s, 0.002 * s), 0.0195 * s), blend=0.002), PD.cut(PD.ball((-0.0165 * s, -0.012 * s, 0.002 * s), 0.0195 * s), blend=0.002),
                     PD.cut(PD.limb([(-0.02 * s, -0.04 * s, -0.001 * s), (0.02 * s, -0.04 * s, -0.001 * s)], (0.006 * s, 0.012 * s, 0.006 * s)), blend=0.001)],
                    at=tuple(at), turn=(tip, 0.0, yaw), blend=0.004)


def tooth(p, d, L=0.034, r=0.0075):
    """A tooth on a cord, root up, a little hooked."""
    p, d = Vector(p), Vector(d).normalized()
    s = d.cross(Vector((0.0, 1.0, 0.0))).normalized()
    return PD.limb([p, p + d * L * 0.45 + s * L * 0.06, p + d * L * 0.8 + s * L * 0.2], [2 * r, 1.7 * r, 0.9 * r])


def charms(run, seed=0, kinds=('bone', 'ring', 'bone', 'skull')):
    """What hangs down a cord from the girdle along `run` (places from the top down, and the way out at the top): finger
    bones, an iron ring, a crow's skull. Returns (cord shapes, bone shapes, iron shapes)."""
    pts, out = run
    rnd = random.Random(seed)
    Q = even(pts, 0.004)
    o = Vector(out)
    yaw = math.degrees(math.atan2(o.x, -o.y))
    cords, bones, irons = [PD.limb(even(pts, 0.03), 0.0075)], [], []
    m = len(kinds)
    for i, k in enumerate(kinds):
        p = Q[int((i + 0.85) / (m + 0.0) * (len(Q) - 1))] + o * 0.008
        side = Vector((-o.y, o.x, 0.0))
        cords.append(PD.ball(p, 0.014, blend=0.002))
        if k == 'bone':
            for s in (-1.0, 1.0):
                bones.append(knuckle(p + side * 0.007 * s + Vector((0, 0, -0.004)) + o * 0.003, Vector((0, 0, -1)) + side * s * rnd.uniform(0.04, 0.3) + o * 0.1, rnd.uniform(0.045, 0.06), 0.0068))
        elif k == 'ring':
            c = p + Vector((0, 0, -0.018)) + o * 0.004
            irons.append(PD.group([PD.limb([(0.017 * math.cos(q), 0, 0.017 * math.sin(q)) for q in [TAU * j / 12 for j in range(12)]] + [(0.017, 0, 0)], 0.0075)], at=tuple(c), turn=(0, rnd.uniform(-10, 10), yaw + rnd.uniform(-20, 20))))
        elif k == 'tooth':
            bones += [tooth(p + side * x * 0.012 + o * 0.003, Vector((x * 0.25, 0, -1))) for x in (-1, 0, 1)]
        elif k == 'skull':
            bones.append(bird_skull(p + Vector((0, 0, -0.02)) + o * 0.012, yaw, 1.15))
    return cords, bones, irons


def mark(r=1.0, d=0.0085, at=None):
    """The Conclave's mark, a mask in outline: a long egg, two eyes slanting down and out, a mouth of three slits; drawn
    through at(x, z), x and z in -1..1. (Eyes and mouth stand apart and nothing joins them: it must read as a face, and
    never as a rune.)"""
    at = at or (lambda x, z: Vector((x * r, 0.0, z * r)))
    egg = [at((0.66 + 0.1 * math.sin(q)) * math.cos(q), math.sin(q)) for q in [TAU * k / 20 for k in range(20)]]
    out = [PD.limb(egg + [egg[0]], d)]
    for s in (-1.0, 1.0):
        out.append(PD.limb([at(s * 0.13, 0.3), at(s * 0.27, 0.25), at(s * 0.45, 0.1)], [d * 1.0, d * 1.75, d * 0.8], blend=0.001))
    for x, z0, z1 in ((-0.2, -0.32, -0.56), (0.0, -0.32, -0.66), (0.2, -0.32, -0.56)):
        out.append(PD.limb([at(x, z0), at(x, z1)], [d * 0.95, d * 0.75], blend=0.001))
    return out


def pendant(r=0.042):
    """A disc of bone the size of a palm, facing -Y, the mark cut in it, hung by an ear at its top. Returns shapes."""
    out = [PD.ball((0, 0, 0), (1.7 * r, 0.016, 2.0 * r)), PD.limb([(0.86 * r * math.cos(q), -0.002, 1.0 * r * math.sin(q)) for q in [TAU * k / 20 for k in range(20)]] + [(0.86 * r, -0.002, 0)], 0.011, blend=0.002),
           PD.limb([(0, 0, 1.0 * r), (0, 0, 1.24 * r)], 0.014, blend=0.002)]
    for q in mark(d=0.0056, at=lambda x, z: Vector((x * r * 0.98, -0.0085, z * r * 0.76))):
        out.append(PD.raise_(q, by=-0.005, blend=0.0015))
    return out


# ------------------------------------------------------------------------------------------------ the hood (head space)
HC, HR, HT = (0.0, 0.012, 0.016), (0.095, 0.118, 0.112), 10.0
BROW = (((0.0, -0.02, 0.112), 0.022), ((0.0, -0.085, 0.082), 0.027), ((0.0, -0.121, 0.052), 0.017))
NECK = ((0.0, 0.03, -0.06), (0.0, 0.027, -0.3), 0.098)
POINT = {1: (((0.0, 0.075, 0.07), 0.042), ((0.012, 0.148, 0.026), 0.015)), 2: (((0.0, 0.05, 0.1), 0.042), ((-0.028, 0.142, 0.092), 0.013))}
FOOT = {1: ((0.0, -0.158), (0.036, -0.148), (0.063, -0.118)), 2: ((0.0, -0.222), (0.032, -0.208), (0.058, -0.16))}
ARCH = ((0.0765, -0.072), (0.0755, -0.03), (0.064, 0.006), (0.041, 0.035), (0.0, 0.05))     # the opening, from the front, over its foot (by kind)


def _hood_d(P, g, kind):
    A32 = lambda v: np.array(v, np.float32)      # noqa: E731
    d = F._ell(P, A32(HC), A32(HR) + g, M=F._R(rx=HT))
    for (a, ra), (b, rb) in zip(BROW, BROW[1:]):
        d = F._smin(d, F._cap(P, A32(a), A32(b), ra + g, rb + g), 0.02)
    (a, ra), (b, rb) = POINT[kind]
    d = F._smin(d, F._cap(P, A32(a), A32(b), ra + g, rb + g), 0.03)
    return F._smin(d, F._cap(P, A32(NECK[0]), A32(NECK[1]), NECK[2] + g), 0.04)


def hood_on(P0, d, g=0.012, kind=1):
    """From P0 inside the hood out along d to its surface."""
    P0, d = np.array(P0, np.float64), np.array(d, np.float64)
    d /= np.linalg.norm(d)
    r = np.linspace(0.0, 0.26, 521)
    s = _hood_d((P0 + r[:, None] * d).astype(np.float32), g, kind)
    k = np.nonzero(s < 0)[0]
    return Vector(P0 + d * float(r[k[-1]] if len(k) else 0.0))


def hood_shell(g, kind):
    a, b, rn = NECK
    (p, rp), (q, rq) = POINT[kind]
    return [PD.ball(HC, tuple(2.0 * (x + g) for x in HR), turn=(HT, 0.0, 0.0)),
            PD.limb([x for x, _ in BROW], [2.0 * (r + g) for _, r in BROW], blend=0.024),
            PD.limb([p, q], [2.0 * (rp + g), 2.0 * (rq + g)], blend=0.032), PD.limb([a, b], 2.0 * (rn + g), blend=0.045)]


def hood(kind=1, thick=0.012, seed=0):
    """The Conclave's cowl in head space: heavy wool, its brow drawn out over the mask, slack folds dragged from the crown
    down behind the jaw, a turned edge round the opening, a seam over the top. kind 1: its point falls behind; 2: it
    stands, slumped to one side. Returns (shapes, stitches)."""
    rnd = random.Random(seed + kind)
    on = lambda P0, d, g=thick: hood_on(P0, d, g, kind)            # noqa: E731
    out = hood_shell(thick, kind)
    folds = []

    def side(th, z):            # round the head: th degrees from straight ahead
        q = rad(th)
        return on((0.0, 0.02, z), (math.sin(q), -math.cos(q), 0.0))

    def crown(x, q):            # over the head: q 0 straight ahead, 90 up, x to the side
        c = math.sqrt(max(0.0, 1.0 - x * x))
        return on((0.0, 0.01, 0.0), (x, -math.cos(rad(q)) * c, math.sin(rad(q)) * c))

    def limb(pts, w, blend=0.01):
        n = len(pts)
        folds.append(PD.limb(pts, [w * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.12 + 0.95 * k / (n - 1)) ** 0.9)) for k in range(n)], blend=blend))
    for s in (-1.0, 1.0):
        j = lambda v: v + rnd.uniform(-1, 1)                        # noqa: E731
        for th0, z0, th1, z1, w, sag in ((40, 0.075, 66, -0.05, 0.02, 9), (58, 0.085, 82, -0.17, 0.027, 8), (84, 0.09, 104, -0.2, 0.032, -6), (116, 0.085, 126, -0.2, 0.034, 8), (150, 0.06, 154, -0.2, 0.034, -6)):
            limb([side(s * (th0 + (th1 - th0) * u + sag * math.sin(u * math.pi) + rnd.uniform(-2, 2)), z0 + (z1 - z0) * u) for u in np.linspace(0, 1, 6)], w * rnd.uniform(0.85, 1.15), 0.011)
        for z0, dz, w in ((-0.05, 0.028, 0.02), (-0.095, 0.034, 0.024), (-0.145, 0.03, 0.026)):       # swagged behind the jaw
            limb([side(s * th, z0 - dz * math.sin(rad((th - 52.0) * 1.8)) + rnd.uniform(-0.004, 0.004)) for th in (52, 70, 92, 118, 146)], w, 0.01)
        for x0, q0, x1, q1, w in ((0.1, 62, 0.3, 30, 0.013), (0.12, 84, 0.62, 42, 0.017), (0.14, 104, 0.85, 62, 0.021), (0.12, 128, 0.93, 88, 0.024)):   # from the seam to the temples
            x0, x1 = x0 * s, x1 * s
            limb([crown(x0 + (x1 - x0) * u ** 0.85 + 0.03 * math.sin(u * 6 + j(0)), q0 + (q1 - q0) * u + rnd.uniform(-2, 2)) for u in np.linspace(0, 1, 6)], w * rnd.uniform(0.85, 1.2), 0.009)
    out += folds
    seam = [crown(0.05 * math.sin(q * 0.05), q) for q in (30, 44, 60, 78, 98, 120, 142)]
    out.append(PD.limb(seam, [0.008, 0.011, 0.012, 0.012, 0.012, 0.01, 0.006], blend=0.005))
    st = []
    q = 34.0
    while q < 118.0:
        a, b, m = crown(-0.085 + rnd.uniform(-0.01, 0.01), q), crown(0.085 + rnd.uniform(-0.01, 0.01), q + 2.5), crown(0.0, q + 1.2)
        st.append(PD.limb([a, m + (m - Vector((0, 0.01, 0))).normalized() * 0.006, b], 0.0048))
        q += rnd.uniform(8.0, 12.0)
    if kind == 1:                       # a burn patched, right of the seam
        c = crown(-0.52, 58)
        n = (c - Vector((0, 0.01, 0))).normalized()
        e = tuple(math.degrees(x) for x in Vector((0, 0, 1)).rotation_difference(n).to_euler('XYZ'))
        out.append(PD.raise_(PD.group([PD.slab([(-0.03, -0.024), (0.026, -0.03), (0.031, 0.024), (-0.025, 0.029)], 0.08, on='xy', corner=0.005)], at=c, turn=e), by=0.0048, blend=0.0014))
    out.append(PD.cut(PD.group(hood_shell(0.0005, kind) + [PD.limb([(0.0, 0.02, -0.2), (0.0, 0.02, -0.5)], 0.18)]), blend=0.002))
    out.append(PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.3, on='xy', at=(0.0, 0.0, -0.37))))
    half = list(FOOT[kind]) + list(ARCH)
    arch = half + [(-x, z) for x, z in reversed(half[1:-1])]
    out.append(PD.cut(PD.slab(arch, 0.42, on='xz', corner=0.004, at=(0.0, -0.225, 0.0)), blend=0.003))
    rim = []                            # the turned edge
    for x, z in arch:
        y = min((p.y for p in [on((0.0, 0.02, z), (x, -yy, 0.0)) for yy in np.linspace(0.02, 0.4, 60)] if abs(p.x - x) < 0.006), default=None)
        rim.append(Vector((x, y if y is not None else -0.1, z)))
    rim[len(half) - 1] = on((0.0, 0.0, 0.05), (0, -1, 0))
    fine = even(rim, 0.012, closed=True)[:-1]
    fine = [p + Vector((0, rnd.uniform(-0.0015, 0.0015), rnd.uniform(-0.002, 0.002))) for p in fine]
    ds = [0.0185 + rnd.uniform(-0.002, 0.003) for _ in fine]
    out.append(PD.limb(fine + fine[:1], ds + ds[:1], blend=0.004))
    back = []
    for p in fine:                      # and the stitching behind it
        w = Vector((p.x, 0.0, p.z + 0.06)).normalized()
        back.append(p + w * 0.015 + Vector((0, 0.018, 0)))
    out.append(PD.group([PD.limb(back + back[:1], 0.0085)], on_surface=0.0, blend=0.0035))
    return out, st


def void():
    """What the hood holds behind the mask, in head space: dark."""
    return [PD.ball((0.0, 0.016, 0.01), (0.166, 0.2, 0.2)), PD.limb([(0.0, 0.03, -0.045), (0.0, 0.03, -0.28)], 0.15, blend=0.02)]


# ------------------------------------------------------------------------------------------------ the bone mask (head space)
MC, MR = (0.0, -0.008, -0.038), (0.077, 0.106, 0.114)


def mask(kind='oval', thick=0.0085, seed=0):
    """A mask of bone, facing -Y. 'oval': a plain human death's-face, its teeth filed square; 'long': drawn down past the jaw
    to a blunt end, its mouth three slits. Eye holes slant down and out; it is cracked and worn, and tied on at the
    temples. Returns (bone shapes, the thongs)."""
    c, r = Vector(MC), MR
    long_ = kind == 'long'

    def face(x, z, lift=0.0):
        """The mask's face at (x, z)."""
        if long_ and z < -0.085:
            u = min(1.0, (-0.085 - z) / 0.115)
            w, y0 = 0.071 * (1.0 - 0.62 * u ** 1.25), c.y - 0.097 * (1 - 0.06 * u)
            q = min(0.96, abs(x) / w)
            return Vector((x, y0 + 0.045 * (1 - math.sqrt(1 - q * q)) - lift, z))
        q = min(0.97, (x / r[0]) ** 2 + ((z - c.z) / r[2]) ** 2)
        return Vector((x, c.y - r[1] * math.sqrt(1.0 - q) - lift, z))
    out = [PD.ball(c, tuple(2 * v for v in r))]
    if long_:
        out.append(PD.limb([(0, c.y + 0.0, -0.075), (0, c.y - 0.022, -0.12), (0, c.y - 0.05, -0.168), (0, c.y - 0.069, -0.196)],
                           [(0.142, 0.2, 0.08), (0.118, 0.15, 0.06), (0.076, 0.09, 0.05), (0.046, 0.05, 0.034)], blend=0.016))
    b = 0.012
    out.append(PD.limb([face(-0.062, -0.004), face(-0.036, 0.009, 0.003), face(-0.011, 0.002, 0.005), face(0.011, 0.002, 0.005), face(0.036, 0.009, 0.003), face(0.062, -0.004)],
                       [0.014, 0.021, 0.018, 0.018, 0.021, 0.014], blend=b))                                                                 # the brow
    out.append(PD.limb([face(0, 0.004, 0.003), face(0, -0.022, 0.007), face(0, -0.036 if not long_ else -0.05, 0.006)], [0.014, 0.0135, 0.01], blend=0.008))      # the bridge of the nose
    for s in (-1.0, 1.0):
        out.append(PD.limb([face(s * 0.064, -0.034, 0.001), face(s * 0.045, -0.047, 0.005), face(s * 0.026, -0.056, 0.003)], [0.016, 0.022, 0.013], blend=0.01))    # cheekbones
        if long_:
            out.append(PD.limb([face(s * 0.03, -0.062, 0.002), face(s * 0.034, -0.105, 0.003), face(s * 0.02, -0.16, 0.003)], [0.008, 0.0125, 0.007], blend=0.008))
    if not long_:                       # the jaw's muzzle, and its teeth
        out.append(PD.ball(face(0, -0.1, -0.012), (0.074, 0.05, 0.062), blend=0.014))
    out.append(PD.cut(PD.ball(c + Vector((0, thick * 1.0, 0)), tuple(2 * (v - thick) for v in r)), blend=0.002))
    if long_:
        out.append(PD.cut(PD.limb([(0, c.y + 0.012, -0.075), (0, c.y - 0.01, -0.12), (0, c.y - 0.034, -0.165)], [(0.122, 0.19, 0.08), (0.098, 0.135, 0.05), (0.056, 0.075, 0.04)]), blend=0.002))
    out.append(PD.cut(PD.slab([(-0.3, -0.036), (0.3, -0.036), (0.3, 0.4), (-0.3, 0.4)], 0.8, on='xy'), blend=0.002))        # only its front
    out.append(PD.cut(PD.slab([(-0.3, 0.05), (0.3, 0.05), (0.3, 0.3), (-0.3, 0.3)], 0.8, on='xz')))
    for s in (-1.0, 1.0):
        p = face(s * 0.0315, -0.0165)
        out.append(PD.raise_(PD.ball(p, (0.05, 0.06, 0.036)), by=-0.0045, blend=0.01))
        out.append(PD.cut(PD.limb([face(s * 0.0215, -0.0125) + Vector((0, 0.0, 0)), face(s * 0.043, -0.022)], [(0.019, 0.08, 0.021), (0.018, 0.08, 0.017)]), blend=0.0025))
        out.append(PD.cut(PD.limb([face(s * 0.0035, -0.052), face(s * 0.0085, -0.07)], [(0.007, 0.07, 0.01), (0.0085, 0.07, 0.0105)]), blend=0.0015))      # the nose
    if long_:
        for x, z0, ln in ((0.0, -0.1, 0.062), (-0.0175, -0.096, 0.042), (0.0175, -0.096, 0.042)):
            out.append(PD.cut(PD.limb([face(x, z0), face(x * 0.85, z0 - ln)], [(0.0068, 0.06, 0.008), (0.005, 0.06, 0.006)]), blend=0.0015))
    else:
        out.append(PD.cut(PD.limb([face(x, -0.1035 + 6.0 * x * x) for x in (-0.033, -0.017, 0.0, 0.017, 0.033)], (0.005, 0.045, 0.0052)), blend=0.0015))
        for k in range(8):
            x = -0.0305 + 0.0087 * k
            for z0, z1 in ((-0.101, -0.0875), (-0.106, -0.1185)):
                if (k, z0 < -0.103) != (5, False):
                    out.append(PD.cut(PD.limb([face(x, z0 + 6 * x * x, 0.0), face(x * 0.97, z1 + 6 * x * x, 0.0)], (0.0032, 0.036, 0.004)), blend=0.001))
        out.append(PD.cut(PD.limb([face(0.0175, -0.091), face(0.018, -0.1)], (0.0085, 0.05, 0.008)), blend=0.0012))                          # a tooth gone
    crack = [(0.05, 0.03), (0.041, 0.012), (0.047, -0.002)] if not long_ else [(-0.052, 0.02), (-0.046, 0.004)]
    crack2 = [(-0.05, -0.034), (-0.047, -0.058), (-0.053, -0.074), (-0.045, -0.1)] if not long_ else [(0.052, -0.03), (0.044, -0.056), (0.05, -0.08), (0.036, -0.118)]
    for path in (crack, crack2):
        out.append(PD.raise_(PD.limb([face(*p) for p in path], [(0.0045, 0.02, 0.0045)] * (len(path) - 1) + [(0.0025, 0.02, 0.0025)]), by=-0.006, blend=0.0025))
    out.append(PD.raise_(PD.ball(c, tuple(2 * v + 0.05 for v in r)), by=0.0012, rough=0.011, blend=0.004))              # old bone
    tie = []
    for s in (-1.0, 1.0):
        p = face(s * 0.0655, -0.03)
        out.append(PD.cut(PD.ball(p, (0.008, 0.03, 0.0085)), blend=0.001))
        tie += [PD.limb([p + Vector((-s * 0.002, 0.006, 0.0)), p + Vector((s * 0.003, -0.006, 0.0)), p + Vector((s * 0.014, 0.012, 0.003)), p + Vector((s * 0.02, 0.05, 0.01))], 0.0065),
                PD.ball(p + Vector((s * 0.002, -0.005, 0)), 0.0105, blend=0.001)]
    return out, tie


# ------------------------------------------------------------------------------------------------ the crown (head space)
def horns(seed=0):
    """A Sorcerer's crown over the hood, in head space: a ring of old backbones threaded on a cord round the brow, and seven
    horns of bone rising from it, the two at the temples sweeping out and up, the rest shorter, ranked round the back.
    Returns (horns, band, cords)."""
    rnd = random.Random(seed)
    c = Vector((0.0, 0.009, 0.056))
    T = Matrix.Rotation(rad(HT), 3, 'X')

    def P(v):
        return c + T @ (Vector(v) - c)
    hs, bd, cd = [], [], []
    rx, ry = 0.112, 0.138
    m = 20
    for k in range(m):                  # the vertebrae
        q = TAU * (k + 0.5) / m
        o = Vector((math.cos(q), math.sin(q), 0.0))
        p = c + Vector((rx * math.cos(q), ry * math.sin(q), 0.004 * math.sin(k * 2.3)))
        e = (T @ Matrix.Rotation(math.atan2(o.x / rx, -o.y / ry), 3, 'Z')).to_euler('XYZ')
        j = rnd.uniform(0.9, 1.12)
        bd.append(PD.group([PD.ball((0, 0, 0), (0.031 * j, 0.024, 0.03 * j)), PD.ball((0, -0.011, 0.004), (0.015, 0.02, 0.024 * j), blend=0.004), PD.limb([(-0.012, -0.004, 0.015), (0, -0.012, 0.019), (0.012, -0.004, 0.015)], 0.0085, blend=0.003),
                            PD.limb([(-0.012, -0.004, -0.014), (0, -0.01, -0.017), (0.012, -0.004, -0.014)], 0.0075, blend=0.003)], at=P(p), turn=tuple(math.degrees(a) for a in e), blend=0.004))
    loop = [P(c + Vector(((rx + 0.002) * math.cos(TAU * k / 28), (ry + 0.002) * math.sin(TAU * k / 28), 0.0))) for k in range(28)]
    cd.append(PD.limb(loop + [loop[0]], 0.013))
    #        angle, length, base radius, curl, how far it leans out
    plan = [(0.0, 0.31, 0.023, 1.25, 1.0), (180.0, 0.31, 0.023, 1.25, 1.0), (48.0, 0.2, 0.0185, 1.0, 0.75), (132.0, 0.2, 0.0185, 1.0, 0.75),
            (90.0, 0.25, 0.0195, 0.8, 0.5), (-52.0, 0.13, 0.0155, 0.9, 0.8), (232.0, 0.13, 0.0155, 0.9, 0.8)]
    for k, (a, ln, r0, curl, lean) in enumerate(plan):
        o = Vector((math.cos(rad(a)), math.sin(rad(a)), 0.0))
        b0 = c + Vector((o.x * (rx - 0.012), o.y * (ry - 0.014), -0.004))
        d0 = (o * lean + Vector((0, 0, 0.55))).normalized()
        bd_ = Vector((0, 0, 1)) - o * 0.15
        bd_ = (bd_ - d0 * bd_.dot(d0)).normalized()
        ln *= rnd.uniform(0.96, 1.05)
        n = max(12, int(ln / 0.0095))
        R = ln / curl
        pts, ds = [], []
        for i in range(n):
            t = i / (n - 1)
            f = curl * t
            pts.append(P(b0 + d0 * (R * math.sin(f)) + bd_ * (R * (1 - math.cos(f)))))
            ridge = 1.0 + 0.085 * (1 if i % 2 else -1) * max(0.0, 1.0 - 1.35 * t)          # ringed at the root, smooth at the end
            ds.append(2.0 * (r0 + (0.0045 - r0) * t ** 0.9) * ridge)
        g = [PD.limb(pts, ds), PD.ball(pts[0], 2.5 * r0, blend=0.008)]
        s = (pts[1] - pts[0]).cross(pts[n // 2] - pts[0]).normalized()
        for x in (-0.55, 0.5):            # split along the grain
            g.append(PD.raise_(PD.limb([p + (s * x - bd_ * 0.0).normalized() * ds[i] * 0.42 for i, p in enumerate(pts) if 0.08 < i / n < 0.7][::3], 0.005), by=-0.0025, blend=0.003))
        hs.append(PD.group(g, blend=0.003))
        for dz in (0.0, 0.011):           # lashed to the band
            q = pts[1] + (pts[2] - pts[1]).normalized() * dz
            t_ = (pts[2] - pts[0]).normalized()
            u = t_.cross(Vector((0.0, 0.0, 1.0)) if abs(t_.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
            w = t_.cross(u)
            rr = r0 * 1.12
            cd.append(PD.limb([q + (u * math.cos(TAU * j / 10) + w * math.sin(TAU * j / 10)) * rr for j in range(10)] + [q + u * rr], 0.0085, blend=0.001))
    return hs, bd, cd


# ------------------------------------------------------------------------------------------------ the graft
class Arm:
    """One of a posed body's arms, and what lies on it: the bare flesh of the graft, and places on it for what binds it."""

    def __init__(self, fr, side):
        self.fr, self.side, self.s = fr, side, (1.0 if side == 'l' else -1.0)
        J = {k: Vector(p) for k, p in fr.joints.items()}
        self.sh, self.el, self.wr = J['sh_' + side], J['el_' + side], J['wr_' + side]
        self.a = fr.f['arm']
        self.ua, self.fa = self.el - self.sh, self.wr - self.el
        self.Lu, self.Lf = self.ua.length, self.fa.length
        self.fwd = abs(self.fa.normalized().y) > 0.55
        self.fback = (0.0, 0.0, -1.0) if self.fwd else (0.0, 1.0, 0.0)
        self.size = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2

    def rf(self, t):
        a = self.a
        return float(np.interp(t, (0, 0.24, 0.62, 1.0), (a[1] + 0.006, a[2] + 0.008, a[2] * 0.86 + 0.003, a[3] + 0.004)))

    def ru(self, t):
        a = self.a
        return float(np.interp(t, (0, 0.5, 1.0), (a[0] + 0.004, a[0] + 0.002, a[1] + 0.005)))

    def upper(self):
        return FM.seat(self.sh, self.ua, (0.0, 1.0, 0.0))

    def fore(self):
        return FM.seat(self.el, self.fa, self.fback)

    def flesh(self, seed=0, swell=1.0):
        """The graft, bare: long hard muscle, cords at the wrist, veins swollen under the skin and branching up from the hand,
        dull knobs of bone come up through it at the elbow and down the outer forearm."""
        a, Lu, Lf = self.a, self.Lu, self.Lf
        rnd = random.Random(seed)
        up = [PD.limb([(0, 0, Lu * t) for t in (0.08, 0.5, 1.0)], [2 * self.ru(t) for t in (0.08, 0.5, 1.0)]),
              PD.limb([(-0.004, -a[0] * 0.42, Lu * 0.24), (0, -a[0] * 0.52, Lu * 0.52), (0, -a[0] * 0.26, Lu * 0.86)], [a[0] * 0.8, a[0] * 1.26, a[0] * 0.66], blend=0.012),
              PD.limb([(0, a[0] * 0.42, Lu * 0.2), (0.004, a[0] * 0.48, Lu * 0.45), (0, a[0] * 0.3, Lu * 0.78)], [a[0] * 0.9, a[0] * 1.2, a[0] * 0.66], blend=0.012)]
        fo = [PD.limb([(0, 0, Lf * t) for t in (0.0, 0.24, 0.62, 1.0)], [2 * self.rf(t) for t in (0.0, 0.24, 0.62, 1.0)]), PD.ball((0, 0.007, 0), 2 * a[1] + 0.014)]
        for q0, q1, t0, t1, d in ((-150, -112, 0.05, 0.62, 0.034), (-62, -82, 0.08, 0.7, 0.031), (-8, -42, 0.1, 0.72, 0.028), (150, 120, 0.08, 0.6, 0.03)):
            fo.append(PD.limb([(self.rf(t) * 0.64 * math.cos(rad(q0 + (q1 - q0) * u)), self.rf(t) * 0.64 * math.sin(rad(q0 + (q1 - q0) * u)), Lf * t)
                               for u, t in ((u, t0 + (t1 - t0) * u) for u in (0.0, 0.35, 0.7, 1.0))], [d * 0.7, d * 1.12, d * 0.85, d * 0.4], blend=0.009))
        for q in (-110, -88, -64):
            fo.append(PD.limb([(self.rf(t) * 0.94 * math.cos(rad(q)), self.rf(t) * 0.94 * math.sin(rad(q)), Lf * t) for t in (0.58, 0.8, 1.02)], [0.006, 0.01, 0.009], blend=0.005))
        for k in range(8):                      # veins
            q, pts = -170 + 34 * k + rnd.uniform(-8, 8), []
            for i in range(9):
                t = 1.0 - 0.115 * i
                q += rnd.uniform(-15, 15)
                pts.append(((self.rf(t) + 0.0025) * math.cos(rad(q)), (self.rf(t) + 0.0025) * math.sin(rad(q)), Lf * t))
            fo.append(PD.group([PD.limb(pts, [0.0088 * swell, 0.0094 * swell, 0.0088 * swell, 0.009 * swell, 0.0084 * swell, 0.0084 * swell, 0.0074, 0.0066, 0.004])], blend=0.004))
        for k in range(4):
            q, pts = -150 + 40 * k, []
            for i in range(5):
                t = 0.98 - 0.16 * i
                q += rnd.uniform(-14, 14)
                pts.append(((self.ru(t) * 1.03 + 0.002) * math.cos(rad(q)), (self.ru(t) * 1.03 + 0.002) * math.sin(rad(q)), Lu * t))
            up.append(PD.group([PD.limb(pts, [0.0085, 0.0088, 0.008, 0.007, 0.004])], blend=0.004))
        return [PD.group(up, blend=0.008, **self.upper()), PD.group(fo, blend=0.008, **self.fore())]

    def knobs(self, places=((0.03, 40), (0.14, 28), (0.26, 24), (0.38, 26)), d=0.026, seed=0):
        """Dull knuckles of bone come up through the skin down the outer forearm: (how far down, degrees round)."""
        rnd = random.Random(seed)
        out = []
        for k, (t, q) in enumerate(places):
            q = q if self.s > 0 else 180.0 - q
            e = d * (1.0 - 0.13 * k) * rnd.uniform(0.9, 1.1)
            r = self.rf(t) + 0.002
            out.append(PD.group([PD.ball((0, 0, 0), (e, e * 0.75, e * 1.3)), PD.ball((e * 0.1, -e * 0.26, e * 0.24), (e * 0.62, e * 0.5, e * 0.7), blend=0.004), PD.raise_(PD.ball((0, -e * 0.2, 0), e * 1.2), by=-0.002, rough=0.008, blend=0.004)],
                                at=(r * math.cos(rad(q)), r * math.sin(rad(q)), self.Lf * t), turn=(rnd.uniform(-12, 12), rnd.uniform(-25, 25), q + 90.0), blend=0.003))
        return PD.group(out, blend=0.003, **self.fore())

    def palm_up(self):
        """The open hand, cupped under a fire."""
        d, n = self.fr.open[self.side]
        return PD.group(FA.cradle(self.size * 1.05, thumb=-self.s), blend=0.005, **FM.hand_frame(self.wr, d, None, Vector(n)))

    def closed(self, make=None):
        """The hand shut on nothing, where whatever it carries is laid over it: bare unless `make` (another hand) is given."""
        g = Vector(self.fr.grip[self.side])
        z = self.fa.normalized()
        pal = Vector(self.fr._palm(self.side, np.array(z)))
        y = -(pal - z * pal.dot(z)).normalized()
        th = 1.0 if y.cross(z).dot(g) > 0 else -1.0
        if make is None:
            s = self.size
            sh = FM.fist(s * 1.04, th, d=0.0212)
            for k in range(4):              # knuckles, the cords behind them, the nails
                x = (-0.0325 + 0.0215 * k) * s * th
                sh += [PD.ball((x, 0.02 * s, 0.086 * s), 0.021 * s, blend=0.004), PD.limb([(x * 0.55, 0.027 * s, 0.022 * s), (x * 0.8, 0.0295 * s, 0.05 * s), (x, 0.025 * s, 0.08 * s)], [0.006, 0.0085, 0.008], blend=0.004)]
            hand = PD.group(sh, blend=0.003, **FM.hand_frame(self.wr, z, g, pal))
        else:
            hand = PD.group(make(self.size, th), blend=0.003, **FM.hand_frame(self.wr, z, g, pal))
        return hand

    def sleeve(self, cut, seed=0, grow=0.016):
        """What is left of the sleeve, torn away `cut` of the way down the upper arm, and the rags that hang from it."""
        out = [FA.torn_sleeve(self.sh, self.el, self.a[0] + grow, self.a[1] + grow + 0.004, cut=cut, seed=seed, n=26, thick=0.012)]
        for k, (dt, x, y, ln, yaw) in enumerate(((0.05, 0.034, -0.036, 0.12, 40.0), (0.12, 0.052, 0.01, 0.095, 80.0), (0.0, 0.0, -0.06, 0.085, 0.0))):
            out.append(FA.tatter(self.sh + self.ua * (cut + dt) + Vector((self.s * x, y, 0.014)), ln * self.fr.hf, 0.038, self.s * yaw, sway=(self.s * 0.014, -0.004), seed=seed + k, blend=0.003))
        return out

    def bangle(self, t, h=0.013, tilt=0.0, seed=0):
        """A ring cut from a long bone, loose on the forearm: thick and thin, a little askew."""
        r, ph = self.rf(t) + 0.007, seed * 1.9
        P = [Vector((r * math.cos(q), r * math.sin(q), self.Lf * t + tilt * math.sin(q + ph))) for q in [TAU * k / 18 for k in range(18)]]
        ds = [(0.0125 + 0.003 * math.sin(k * 0.7 + ph), 0.0125 + 0.003 * math.sin(k * 0.7 + ph), h * (1.0 + 0.2 * math.sin(k * 0.9 + ph))) for k in range(18)]
        return PD.group([PD.limb(P + P[:1], ds + ds[:1])], blend=0.001, **self.fore())

    def bound(self, t0, t1, w=0.037, pitch=0.025, seed=0, grow=0.003):
        """Bandage wound round the forearm from t0 to t1."""
        return FA.wound(self.el + self.fa * t0, self.el + self.fa * t1, lambda u: self.rf(t0 + (t1 - t0) * u) + grow, w=w, t=0.006, pitch=pitch, side=self.s, seed=seed, back=self.fback)

    def on(self, t, ang, lift=0.0):
        """A place on the forearm (figure space): t of the way down, ang degrees round (-90: its front), and the way out."""
        from . import armor as A
        R = A.frame(self.fa, self.fback).to_3x3()
        r = self.rf(t) + lift
        o = Vector((math.cos(rad(ang)), math.sin(rad(ang)), 0.0))
        return self.el + R @ (o * r + Vector((0, 0, self.Lf * t))), (R @ o).normalized()


def bell(sh, el, wr, a, seed=0, reach=0.93, mouth=0.05, droop=0.085, n=30):
    """A whole sleeve: close over the upper arm in dragged wrinkles, then widening down the forearm to a bell that hangs open
    under the wrist. Returns shapes."""
    rnd = random.Random(seed)
    sh, el, wr = Vector(sh), Vector(el), Vector(wr)
    out = [FA.sleeve(sh, el, a[0] + 0.015, a[1] + 0.019, seed=seed, folds=9), PD.ball(el, 2 * a[1] + 0.044, blend=0.012)]
    v = wr - el
    L, u = v.length, v.normalized()
    o1 = Vector((0, 0, 1)) - u * u.z
    o1.normalize()
    o2 = u.cross(o1)
    ph = [rnd.uniform(0, TAU) for _ in range(3)]
    cols = []
    for k in range(n):
        q = TAU * k / n
        d = o1 * math.cos(q) + o2 * math.sin(q)
        low = max(0.0, -d.z) ** 1.3
        fold = 0.007 * math.sin(q * 5 + ph[0]) + 0.003 * math.sin(q * 9 + ph[1])
        end = reach + 0.03 * math.sin(q * 3 + ph[2]) + rnd.uniform(-0.02, 0.03)
        pts, ds = [], []
        for j in range(7):
            t = end * j / 6.0
            r = (a[1] + 0.017) * (1 - t) + (a[3] + 0.019) * t + mouth * max(0.0, t - 0.25) ** 1.5 + fold * (0.25 + t)
            p = el + u * (L * t) + d * r + Vector((0, 0, -droop * low * t ** 1.8)) - u * (0.02 * low * t)
            pts.append(p)
            ds.append(max(0.0135, TAU * (r + droop * 0.4 * low * t) / n * 1.55))
        cols.append(PD.limb(pts, ds, blend=0.006))
    out.append(PD.group(cols, blend=0.008))
    lip = []
    for k in range(n):
        q = TAU * k / n
        d = o1 * math.cos(q) + o2 * math.sin(q)
        low = max(0.0, -d.z) ** 1.3
        t = reach - 0.045
        r = (a[1] + 0.017) * (1 - t) + (a[3] + 0.019) * t + mouth * max(0.0, t - 0.25) ** 1.5 + (0.007 * math.sin(q * 5 + ph[0]) + 0.003 * math.sin(q * 9 + ph[1])) * (0.25 + t)
        lip.append(el + u * (L * t) + d * (r + 0.007) + Vector((0, 0, -droop * low * t ** 1.8)) - u * (0.02 * low * t))
    out.append(PD.limb(lip + [lip[0]], 0.0095, blend=0.003))
    return out


# ------------------------------------------------------------------------------------------------ the whole habit
def head(H, n, mt, parts, crown=False, face=True):
    """The hood, seated by the head's frame H, and over it the Sorcerer's crown; face: in it the mask and the dark."""
    def made(root, *specs):
        got = []
        for name, shapes, m, blend, detail, col, wr in specs:
            s = PD.Sculpt(SHARED, name, blend=blend, detail=detail, color=col)
            s.add(*shapes)
            got.append(s.mesh(m, wear=wr))
        root = K.root(root)
        K.parent(got, root)
        root.matrix_world = H
        parts.append(root)
    hs, st = hood(n, seed=5)
    made('hood_root', (f'hood{n}', hs, mt['hood'], 0.005, 0.0026, '#6b6a69', 0.006), (f'hoodstitches{n}', st, mt['cord'], 0.0005, 0.0018, '#4a3a2c', 0.006))
    if crown:
        hn, bd, cd = horns(3)
        made('crown_root', ('horns', hn, mt['bone'], 0.002, 0.0021, '#d3c9b0', 0.004), ('crownband', bd, mt['old_bone'], 0.002, 0.002, '#a89c80', 0.004), ('crowncords', cd, mt['cord'], 0.002, 0.002, '#4a3a2c', 0.006))
    if face:
        bone, tie = mask(('oval', 'long')[n - 1])
        made('head_root', (f'mask{n}', bone, mt['bone'], 0.004, 0.0015, '#d3c9b0', 0.004), (f'thongs{n}', tie, mt['cord'], 0.001, 0.0018, '#4a3a2c', 0.006), ('void', void(), mt['void'], 0.006, 0.004, '#0b090c', 0.006))


def wear(fr, H, family, form, n, mt, parts, seed=7, low=1.3, hem=0.075, flare=0.09, under_hem=0.1, ragged=0.034, stole=True, gape=0.2, tier=1, throat=True):
    """Dress a posed body in the habit: boots, the under-robe, the robe open down the front, its bodice, the girdle and its
    charms, the two mantles and the cowl's roll. low: the mantle's hem, on the male anchor's scale; tier: 1 to 3, how much
    bone hangs on it. Returns dict(skirt, bodice, mantle, low, zb, S)."""
    hf, f, J = fr.hf, fr.f, {k: Vector(p) for k, p in fr.joints.items()}
    M0 = BD.Frame('male')
    D = FA.Body(fr)
    wdef = (fr.hips() - float(fr.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    drop = fr.spine[2] if fr.spine is not None else 0.0
    zb = (1.05 + 1.5 * wdef) * hf - drop
    f_ = f'{n}_{form}'

    def S(name, look=False, blend=0.006, detail=0.003, color='#8f8a82', **k):
        return PD.Sculpt(family, f'{name}{f_ if look else "_" + form}', blend=blend, detail=detail, color=color, **k)

    # ---------------------------------------------------------------- boots
    up, so = S('boots', blend=0.006, detail=0.0028, color='#2b2119'), S('soles', blend=0.002, detail=0.0028, color='#3a2a1f')
    for side, s in (('l', 1.0), ('r', -1.0)):
        u, w, st, _ = FA.tall_boot(J['an_' + side], J['kn_' + side], s, *f['foot'], hf, f['leg'][3], f['leg'][4], 0.3, seed)
        up.add(PD.group(u, blend=0.006))
        so.add(PD.group(w, blend=0.002), PD.group(st[-1:], blend=0.001))
    parts += [up.mesh(mt['boots']), so.mesh(mt['leather'])]

    # ---------------------------------------------------------------- the under-robe, seen down the front and at the hem
    ring72 = [a * 5.0 for a in range(72)]
    ud = GB.Drape(D, zb + 0.01, under_hem * hf, ring72, 0.006, rows=18, oy=0.01, flare=flare * 0.45, seed=seed + 2, arms=False, closed=True)
    un = Folds(ud, n=19, depth=0.016, start=0.25, seed=seed + 3, ragged=0.02, forks=0.2)
    s = S('underrobe', blend=0.01, detail=0.0036, color='#2c2829')
    s.add(*un.solid(0.0, rows=6, blend=0.009), *un.creases(12, t0=(0.3, 0.5), t1=(0.8, 1.0), seed=seed, span=(-150.0, -30.0)))
    s.add(PD.cut(PD.group(un.torn(24, scoops=3, seed=seed), blend=0.002), blend=0.002))
    s.add(*un.seam(-160.0, -20.0, 40, seed=seed))
    parts.append(s.mesh(mt['under']))

    # ---------------------------------------------------------------- the robe's skirt, open down the front
    mid = -93.0
    sd = GB.Drape(D, zb + 0.022 * hf, hem * hf, ring72, 0.02, rows=22, oy=0.01, flare=flare, seed=seed, arms=False, closed=True, cinch=(zb, 0.016))
    skirt = Folds(sd, n=12, depth=0.034, start=0.12, power=0.7, seed=seed + 1 + n, ragged=ragged)
    wedge, eL, eR = opening(skirt, mid, gape, gather=0.75)
    s = S('skirt', True, blend=0.012, detail=0.0034)
    s.add(*skirt.shell(0.0125, seed=seed + n, cuts=[wedge], over=skirt.creases(34, t1=(0.25, 0.75), seed=seed + n), m=30, wide=(0.012, 0.04)))
    s.add(*[PD.limb(e, 0.0145, blend=0.004) for e in (eL, eR)])
    half = math.degrees(gape / 2 / 0.32)
    s.add(*skirt.seam(mid + half + 5.0, mid + 355.0 - half, 100, seed=seed + n))
    sts = []
    for a, t, w, h, sp in {1: ((-40.0, 0.6, 0.1, 0.12, 6.0), (-134.0, 0.78, 0.085, 0.09, -9.0)), 2: ((-139.0, 0.55, 0.095, 0.11, -7.0), (-46.0, 0.82, 0.09, 0.085, 5.0))}[n]:
        sh, st = skirt.patch(a, t, w, h, sp, seed=int(a))
        s.add(*sh)
        sts += st
    parts.append(s.mesh(mt['robe']))

    # ---------------------------------------------------------------- its bodice, bloused over the girdle
    ztop = 1.5 * hf - drop
    bd = lay(D, ztop, zb - 0.002, 0.015, rows=14, oy=0.01)
    zz = bd.Zg - zb
    bd.R += (0.024 * np.exp(-((zz - 0.05 * hf) / (0.034 * hf)) ** 2) - 0.012 * np.exp(-(zz / (0.018 * hf)) ** 2)).astype(np.float32)
    bodice = Folds(bd, n=17, depth=0.013, start=0.3, power=1.0, seed=seed + 8, drift=4.0, forks=0.3)
    s2 = S('bodice', blend=0.01, detail=0.0032)
    s2.add(*bodice.solid(0.0, t0=0.1, t1=1.0, blend=0.008))
    lap = [bodice.at(-101.0 + 16.0 * v, v, 0.004, env=True) for v in np.linspace(0.12, 0.98, 8)]         # it wraps right over left
    s2.add(PD.limb(lap, 0.0175, blend=0.004))
    for k in range(7):                  # dragged toward the girdle
        a = -155.0 + 22.0 * k
        s2.add(PD.limb([bodice.at(a + 12.0 * math.sin(k * 2.0) * v, 0.45 + 0.48 * v, 0.001) for v in (0.0, 0.35, 0.7, 1.0)], [0.006, 0.013, 0.014, 0.008], blend=0.008))
    parts.append(s2.mesh(mt['robe']))

    # ---------------------------------------------------------------- the stole
    if stole:                           # 'plain': an Acolyte's strip of coarse cloth, unmarked
        plain = stole == 'plain'
        w = (0.17 if form == 'm' else 0.15) * (0.86 if plain else 1.0)
        g, where = panel(skirt, mid, w, 0.0, 0.8 if plain else 0.93, n=13, lift=0.019, seed=seed + 11, folds=0.0105, jag=0.1 if plain else 0.075, waves=1.7)
        s = S('stole', True, blend=0.005, detail=0.0028, color='#4b4050')
        s.add(g)
        r = w * 0.36
        L = skirt.L
        if plain:
            for k in range(9):          # darned across with cord
                x = (-0.36 + 0.09 * k) * w
                sts.append(PD.limb([where(x, 0.505 + 0.012 * math.sin(k * 2.1), 0.005), where(x + 0.012, 0.545 + 0.01 * math.sin(k * 1.3), 0.005)], 0.0052))
        parts.append(s.mesh(mt['coarse' if plain else 'stole']))
        if not plain:
            s = S('stolemark', True, blend=0.0015, detail=0.002, color='#b9ad92')
            s.add(*mark(d=0.0125, at=lambda x, z: where(x * r * 1.25, 0.56 - z * r * 1.45 / L, 0.0075)))
            for t in (0.74, 0.352):     # two bars of the same thread
                s.add(PD.limb([where(x * w * 0.5, t, 0.007) for x in (-0.86, -0.4, 0.0, 0.4, 0.86)], 0.0105))
            parts.append(s.mesh(mt['mark']))

    # ---------------------------------------------------------------- the girdle: rope twice round, a knot, its two ends
    gd = S('girdle', blend=0.0015, detail=0.0024, color='#a0977f')
    P = {}
    for k, (dz, lift) in enumerate(((0.012, 0.004), (-0.013, 0.004))):
        r_, _ = D.ring(zb + dz, 0.026 + lift, n=48, oy=0.01)
        r_ = [(r_[i - 1] + r_[i] * 2 + r_[(i + 1) % 48]) / 4 for i in range(48)]
        r_ = [p + Vector((0, 0, 0.006 * math.sin(TAU * i / 48 * 2 + k * 1.4))) for i, p in enumerate(r_)]
        P[k] = r_
        gd.add(rope(r_, 0.026, pitch=0.054, closed=True))
    ka = -112.0
    kp = P[0][int((ka % 360.0) / 7.5)].lerp(P[1][int((ka % 360.0) / 7.5)], 0.5)
    o = Vector((math.cos(rad(ka)), math.sin(rad(ka)), 0.0))
    tn = Vector((-o.y, o.x, 0.0))
    k0 = kp + o * 0.016
    gd.add(PD.group([PD.limb([k0 - tn * 0.03 + Vector((0, 0, 0.016)), k0 + o * 0.016, k0 + tn * 0.032 - Vector((0, 0, 0.018))], [0.019, 0.022, 0.019]), PD.limb([k0 + tn * 0.028 + Vector((0, 0, 0.017)), k0 + o * 0.02 + Vector((0, 0, 0.002)), k0 - tn * 0.026 - Vector((0, 0, 0.018))], [0.018, 0.021, 0.018], blend=0.0015),
                     PD.limb([k0 + Vector((0, 0, 0.022)) + o * 0.01, k0 + o * 0.031, k0 - Vector((0, 0, 0.022)) + o * 0.012], 0.018, blend=0.0015)], blend=0.002))
    for k, (da, ln, sw) in enumerate(((-4.0, 0.4, -6.0), (5.0, 0.31, 3.0))):
        L = abs(sd.Zg[-1].mean() - sd.Zg[0].mean())
        t1 = ln * hf / L
        path = [k0 + o * 0.012 - Vector((0, 0, 0.01))] + [skirt.at(ka + da + sw * v * v, 0.04 + (t1 - 0.04) * v, 0.022 + 0.006 * k + (0.012 if v < 0.2 else 0.0), env=True) for v in (0.05, 0.25, 0.5, 0.75, 1.0)]
        gd.add(*rope_tail(path, 0.018, seed=seed + k))
    parts.append(gd.mesh(mt['rope']))

    # ---------------------------------------------------------------- the charms on it
    cords, bones, irons = list(sts), [], []
    hang = {1: ((-61.0, 0.24, ('ring', 'skull')), (-45.0, 0.15, ('bone',))), 2: ((-62.0, 0.24, ('ring', 'bone', 'skull')), (-46.0, 0.2, ('bone', 'tooth')), (-26.0, 0.26, ('tooth', 'bone', 'bone'))),
            3: ((-62.0, 0.3, ('bone', 'ring', 'bone', 'skull')), (-46.0, 0.22, ('tooth', 'bone')), (-30.0, 0.28, ('ring', 'bone', 'bone')), (-138.0, 0.24, ('bone', 'skull')))}[tier]
    L = abs(sd.Zg[-1].mean() - sd.Zg[0].mean())
    for k, (a, ln, kinds) in enumerate(hang):
        top = P[1][int(round((a % 360.0) / 7.5)) % 48] + Vector((math.cos(rad(a)), math.sin(rad(a)), 0)) * 0.012
        run = [top + Vector((0, 0, 0.02)), top - Vector((0, 0, 0.02))] + [skirt.at(a + 2.0 * v, 0.07 + (ln * hf / L - 0.07) * v, 0.014, env=True) for v in (0.0, 0.33, 0.66, 1.0)]
        c_, b_, i_ = charms((run, (math.cos(rad(a)), math.sin(rad(a)), 0.0)), seed=seed + k, kinds=kinds)
        cords += c_
        bones += b_
        irons += i_

    # ---------------------------------------------------------------- the two mantles
    oy, ref = 0.02, None
    zm = 1.58 * hf - drop
    if fr.spine is not None:
        oy = float(fr.from_upper(np.array((0.0, 0.02, 1.53 * hf), np.float32))[1])
    cr = 0.1 * fr.head_scale + 0.012
    lift_front = lambda a: 0.055 * hf * max(0.0, -math.sin(rad(a))) ** 1.5         # noqa: E731
    ld = GB.Drape(D, zm - 0.02, (low - 0.055) * hf, ring72, 0.028, rows=16, oy=oy, collar=(cr, 0.5), flare=0.018, seed=seed + 4, closed=True, arms=False, hem=lift_front)
    lowm = Folds(ld, n=19, depth=0.024, start=0.05, power=0.8, seed=seed + 6, ragged=0.045, forks=0.3)
    s = S('undermantle', blend=0.01, detail=0.0034, color='#3b3736')
    s.add(*lowm.shell(0.0115, t0=0.5, rows=5, seed=seed + 6, m=34, scoops=0, wide=(0.012, 0.034), blend=0.01, flat_hem=False))
    parts.append(s.mesh(mt['low']))
    md = GB.Drape(D, zm, low * hf, ring72, 0.044, rows=18, oy=oy, collar=(cr, 0.55), flare=0.028, seed=seed, closed=True, arms=False, hem=lift_front)
    mantle = Folds(md, n=15, depth=0.038, start=0.12, power=0.7, seed=seed + 5 + n, ragged=0.03, forks=0.65, drift=13.0, cap=0.06, vary=0.5)
    wedge, eL, eR = opening(mantle, -87.0, 0.1, gather=0.8)
    s = S('mantle', True, blend=0.01, detail=0.0032, color='#6f6a66')
    s.add(*mantle.shell(0.013, rows=7, seed=seed + 5, m=24, scoops=0, wide=(0.01, 0.034), cuts=[wedge], over=mantle.creases(30, t0=(0.1, 0.25), t1=(0.45, 0.95), w=(0.014, 0.026), seed=seed), flat_hem=False))
    s.add(*[PD.limb(e, 0.0145, blend=0.004) for e in (eL, eR)])
    s.add(*mantle.seam(-70.0, 256.0, 84, up=0.03, d=0.0075, seed=seed))
    for a in (-142.0, -38.0):           # the seam over each shoulder
        s.add(PD.limb([mantle.at(a, t, 0.001) for t in (0.12, 0.3, 0.5, 0.72, 0.88)], [0.008, 0.012, 0.012, 0.011, 0.007], blend=0.004))
    sh, st = mantle.patch(*{1: (-33.0, 0.66, 0.085, 0.075, 12.0), 2: (-146.0, 0.62, 0.08, 0.08, -10.0)}[n], seed=3)
    s.add(*sh)
    cords += st
    if throat:                          # shut at the breast with a finger bone through a loop of cord
        c = mantle.at(-87.0, 0.46, 0.014, env=True)
        o_ = mantle.out(-87.0, 0.46)
        bones.append(knuckle(c + Vector((-0.034, 0.0, 0.006)) + o_ * 0.004, (1.0, 0.0, -0.16), 0.068, 0.0085))
        for x in (-0.013, 0.013):
            cords.append(PD.limb([c + Vector((x * 2.6, 0.012, 0.012)), c + Vector((x, 0, 0.004)) + o_ * 0.018, c + Vector((x * 0.9, 0.0, -0.012)) + o_ * 0.01, c + Vector((x * 2.4, 0.012, -0.02))], 0.0075))
    # the cowl's slack, rolled round the neck between hood and mantle
    hz = H.inverted()
    nc = (H @ Vector((0.0, 0.018, -0.17)))
    for k, (dr, dz, d, tilt) in enumerate(((0.016, 0.0, 0.056, 0.034), (0.042, -0.034, 0.054, 0.05))):
        rnd = random.Random(seed + 60 + k)
        ph = rnd.uniform(0, TAU)
        pts, ds = [], []
        for i in range(20):
            q = TAU * i / 20
            rr = cr - 0.008 + dr
            pts.append(Vector((nc.x + rr * (1 + 0.03 * math.sin(3 * q + ph)) * math.cos(q), nc.y + rr * 1.05 * math.sin(q), nc.z + dz + tilt * math.sin(q) + 0.007 * math.sin(2 * q + ph))))
            w = d * (1.0 + 0.16 * math.sin(4 * q + ph) + rnd.uniform(-0.08, 0.08))
            ds.append((w * 0.8, w * 0.8, w))
        s.add(PD.limb(pts + [pts[0]], ds + [ds[0]], blend=0.006))
        for off in (-0.2, 0.22):
            cz = [p + Vector(((p.x - nc.x), (p.y - nc.y), 0)).normalized() * d * 0.38 + Vector((0, 0, off * d + 0.004 * math.sin(i * 1.3))) for i, p in enumerate(pts)]
            s.add(PD.raise_(PD.limb(cz + [cz[0]], 0.0075), by=-0.004, blend=0.006))
    parts.append(s.mesh(mt['mantle']))

    return dict(D=D, skirt=skirt, bodice=bodice, mantle=mantle, lowm=lowm, zb=zb, S=S, cords=cords, bones=bones, irons=irons, girdle=P)


def fringe(W, angles, seed=0):
    """Bones hung on short cords from the mantle's hem: finger bones and teeth by turns."""
    rnd = random.Random(seed)
    m = W['mantle']
    for k, a in enumerate(angles):
        a += rnd.uniform(-2.0, 2.0)
        o = Vector((math.cos(rad(a)), math.sin(rad(a)), 0.0))
        p = m.at(a, 0.95, 0.006)
        q = m.at(a, 1.0, 0.008, env=True) + Vector((0, 0, -0.012 - 0.018 * rnd.random()))
        W['cords'] += [PD.limb([p, p.lerp(q, 0.5) + o * 0.004, q], 0.0065), PD.ball(q, 0.0125, blend=0.002)]
        if k % 3 == 2:
            W['bones'] += [tooth(q + Vector((-o.y, o.x, 0)) * 0.008 * x, Vector((-o.y * x * 0.2, o.x * x * 0.2, -1.0)), 0.04, 0.0085) for x in (-1.0, 1.0)]
        else:
            W['bones'].append(knuckle(q + Vector((0, 0, -0.004)), Vector((rnd.uniform(-0.12, 0.12), 0, -1.0)) + o * 0.08, rnd.uniform(0.048, 0.068), 0.0078))


def hipbelt(W, low=180.0, d=0.042):
    """A leather belt slung over the robe, riding high on one hip and low at angle `low`. Returns (strap shapes, buckle
    shapes)."""
    sk = W['skirt']
    t = lambda a: 0.035 + 0.085 * (0.5 + 0.5 * math.cos(rad(a - low)))        # noqa: E731
    m = 40
    up = lambda a: 0.006 + 0.026 * math.exp(-(((a + 93.0 + 180.0) % 360.0 - 180.0) / 21.0) ** 2)      # over what hangs down the front  # noqa: E731
    P = [sk.at(360.0 * k / m, t(360.0 * k / m), up(360.0 * k / m), env=True) for k in range(m)]
    P = [(P[k - 1] + 2 * P[k] + P[(k + 1) % m]) / 4 for k in range(m)]
    out = [PD.limb(P + [P[0]], (0.013, 0.013, d))]
    for e in (-0.36, 0.36):
        out.append(PD.raise_(PD.limb([p * 1.0 + Vector((p.x, p.y, 0)).normalized() * 0.006 + Vector((0, 0, e * d)) for p in P + [P[0]]], 0.005), by=-0.002, blend=0.002))
    a = -84.0
    c = sk.at(a, t(a), up(a) + 0.009, env=True)
    n = Vector((math.cos(rad(a)), math.sin(rad(a)), 0.0))
    return out, [FA.buckle(0.042, 0.054, 0.0085, **FM.upright(tuple(c), math.degrees(math.atan2(n.x, -n.y))))]


def train(W, z_top, length, a0, a1, peak, seed=0, n=44):
    """The robe's tail, dragged behind over the ground: it leaves the skirt at height z_top between angles a0 and a1,
    longest at `peak`; a few long folds run out along it, no two alike, it is rucked across where it drags, and its end is
    torn."""
    sk = W['skirt']
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, TAU) for _ in range(6)]
    C = Vector((0.0, sk.d.oy, 0.0))

    def reach(a):
        u = 0.5 * (a - a0) / (peak - a0) if a < peak else 0.5 + 0.5 * (a - peak) / (a1 - peak)
        u = math.sin(math.pi * min(1.0, max(0.0, u)))
        return length * max(0.0, u) ** 0.75 * (1.0 + 0.05 * math.sin(a * 0.11 + ph[0]) + 0.025 * math.sin(a * 0.27 + ph[1]))
    folds, a = [], a0 - 5.0             # (angle, half width in degrees, height, how far out it starts and ends, drift)
    while a < a1:
        a += rnd.uniform(16.0, 40.0)
        folds.append((a, rnd.uniform(5.0, 11.0), rnd.uniform(0.025, 0.065), rnd.uniform(-0.3, 0.25), rnd.uniform(0.7, 1.5), rnd.uniform(-9.0, 9.0)))

    def height(a, v):
        z = 0.011 + 0.05 * (1 - v) ** 4 + 0.006 * (0.5 + 0.5 * math.sin(a * 0.21 + 4 * v + ph[2]))
        for b, w, h, v0, v1, dr in folds:
            x = (a - b - dr * v) / (w * (1.2 - 0.35 * v))
            z += h * math.exp(-x * x) * min(1.0, max(0.0, (v - v0) / 0.25)) * min(1.0, max(0.0, (v1 - v) / 0.45))
        ruck = math.sin(v * 15.0 + 1.6 * math.sin(a * 0.07 + ph[3]) + ph[4])
        return z + 0.026 * max(0.0, ruck) ** 2 * math.exp(-((v - 0.28) / 0.25) ** 2) * (0.5 + 0.5 * math.sin(a * 0.09 + ph[5]))
    t1 = sk.t_at(z_top)
    cols, tips = [], []
    da = (a1 - a0) / (n - 1)
    for k in range(n):
        a = a0 + da * k
        o = Vector((math.cos(rad(a)), math.sin(rad(a)), 0.0))
        L = max(0.0, reach(a))
        b = sk.at(a, 1.0, 0.0, env=True) - C
        r0 = math.hypot(b.x, b.y)
        m = sk.at(a, 0.5 * (t1 + 1.0), 0.0)
        pts, ds = [sk.at(a, t1, -0.006), Vector((m.x, m.y, z_top * 0.55)) + o * 0.004], [0.026, 0.032]
        for v in np.linspace(0.0, 1.0, 10):
            r = r0 - 0.005 + L * v
            w = max(0.03, r * rad(da) * 2.3)
            pts.append(C + o * r + Vector((0, 0, height(a, v))))
            ds.append((w, w, 0.017))
        cols.append(PD.limb(pts, ds, blend=0.012))
        tips.append(C + o * (r0 + L))
    out, cut = list(cols), []
    for k in range(9):                  # bitten away and torn at its end
        i = rnd.randrange(3, n - 3)
        p = tips[i]
        o = (p - C).normalized()
        s = Vector((-o.y, o.x, 0.0))
        d, w = rnd.uniform(0.02, 0.12), rnd.uniform(0.016, 0.05)
        cut.append(PD.limb([p + o * 0.05, p + o * 0.01, p - o * d + s * rnd.uniform(-0.3, 0.3) * d], [(w, w, 0.3), (w * 0.8, w * 0.8, 0.3), (0.004, 0.004, 0.3)]))
    out.append(PD.cut(PD.group(cut), blend=0.002))
    out.append(PD.cut(PD.slab([(-2, -2), (2, -2), (2, 2), (-2, 2)], 0.2, on='xy', at=(0, 0, -0.099))))
    return out


def trinkets(W, family, form, n, mt, parts):
    """The small things gathered while dressing: cords and stitches, bone, iron."""
    for name, key, mat, col, d in (('cords', 'cords', 'cord', '#4a3a2c', 0.0019), ('charms', 'bones', 'bone', '#d3c9b0', 0.0019), ('irons', 'irons', 'iron', '#4b4c4f', 0.0019)):
        if W[key]:
            s = PD.Sculpt(family, f'{name}{n}_{form}', blend=0.001, detail=d, color=col)
            s.add(*W[key])
            parts.append(s.mesh(mt[mat]))


# ------------------------------------------------------------------------------------------------ ashfire
def _burning(name, core, rim, strength, body):
    """Flame: bright where it is seen through its thickness, deeper in colour and clear toward its edges and its tips."""
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.remove(N['Principled BSDF'])
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    thick = M._math(nt, 'SUBTRACT', 1.0, lw.outputs['Facing'])
    em = N.new('ShaderNodeEmission')
    L.new(M._mix(nt, 'MIX', tuple(M.hexlin(rim)[:3]), tuple(M.hexlin(core)[:3]), M._math(nt, 'POWER', thick, 2.2)), em.inputs['Color'])
    em.inputs['Strength'].default_value = strength
    mix = N.new('ShaderNodeMixShader')
    L.new(M._maprange(nt, thick, 0.0, 0.4, 0.35, body), mix.inputs['Fac'])
    L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N['Material Output'].inputs['Surface'])
    return m


def ashfire(at, energy=1.4, spin=0.0, scale=1.0, halo=1.0):
    """An ashfire burning at `at`: a white heart in a knot of violet flame, embers and flakes of ash turning about it, the
    bloom of its light and the light it throws. Nothing of it casts a shadow."""
    core_c, inner_c, outer_c, halo_c, light_c = GB.ASHFIRE[False]
    C = Vector(at)
    mats = (M.emissive('ashfire_heart', core_c, 5.0), _burning('ashfire_inner', core_c, inner_c, 2.6, 1.0), _burning('ashfire_outer', inner_c, outer_c, 1.6, 0.92),
            M.emissive('ashfire_ember', inner_c, 2.4), G.flat('ash_flake', '#3a3634'))
    parts = []
    for name, shapes, mat in zip(('heart', 'inner', 'outer', 'embers', 'flakes'), FA.flame(11), mats):
        s = PD.Sculpt(SHARED, 'ashfire_' + name, blend=0.004 if name in ('inner', 'outer') else 0.0008, detail=0.0015, color='#8a45e0' if name != 'flakes' else '#3a3634')
        s.add(*shapes)
        ob = s.mesh(mat)
        ob.location = C
        ob.rotation_euler.z = rad(spin)
        ob.scale = (scale,) * 3
        parts.append(ob)
    for r, op, st, hollow in ((0.06, 0.85, 1.4, True), (0.11, 0.38, 1.1, False)):     # its bloom: light, not a thing
        parts.append(K.sphere('ashfire_halo', tuple(C + Vector((0.0, 0.0, 0.006))), r * halo, M.halo(f'ashfire_halo{r}', halo_c, st, op, hollow=hollow), seg=24, rings=14))
    for ob in parts:
        ob.visible_shadow = False
    parts.append(K.glow('ashfire_light', C, light_c, energy, radius=0.03))
    return parts


def ember(at, energy=0.25, r=0.012):
    """A small ashfire: a white heart, one lick of flame, its bloom and its light."""
    core_c, inner_c, outer_c, halo_c, light_c = GB.ASHFIRE[False]
    C = Vector(at)
    parts = []
    for name, shapes, mat in (('ember_heart', [PD.ball((0, 0, 0), 0.0145)], M.emissive('ashfire_heart', core_c, 5.0)),
                              ('ember_lick', [PD.limb([(0, 0, -0.006), (0.004, 0, 0.012), (-0.003, 0.002, 0.032), (0.003, 0, 0.052)], [0.024, 0.023, 0.012, 0.003]), PD.limb([(-0.008, 0, 0.0), (-0.013, 0, 0.016), (-0.009, 0, 0.032)], [0.013, 0.009, 0.003], blend=0.004),
                                              PD.limb([(0.009, 0, 0.0), (0.014, 0, 0.012), (0.011, 0, 0.026)], [0.012, 0.008, 0.003], blend=0.004)], M.emissive('ashfire_inner_small', inner_c, 1.6))):
        s = PD.Sculpt(SHARED, name, blend=0.002, detail=0.0012, color='#b77ef7')
        s.add(*shapes)
        ob = s.mesh(mat)
        ob.location = C
        parts.append(ob)
    parts.append(K.sphere('ember_halo', tuple(C), r * 3.6, M.halo('ember_halo', halo_c, 1.4, 0.8, hollow=True), seg=18, rings=10))
    for ob in parts:
        ob.visible_shadow = False
    parts.append(K.glow('ember_light', C, light_c, energy, radius=0.02))
    return parts


def orbit(family, name, points, tail=70.0, n=10, energy=0.55, seed=0):
    """Ashfires turning about their bearer: one at each of three `points`, which fix the ring they turn on, each trailing
    embers back along it over `tail` degrees."""
    P = [Vector(p) for p in points]
    a, b, c = P
    ab, ac = b - a, c - a
    nrm = ab.cross(ac)
    centre = a + (ac.length_squared * nrm.cross(ab) + ab.length_squared * ac.cross(nrm)) / (2.0 * nrm.length_squared)
    nrm.normalize()
    rnd = random.Random(seed)
    parts, tails = [], []
    for k, p in enumerate(P):
        parts += ashfire(p, energy=energy, spin=120.0 * k, scale=0.92, halo=1.0)
        arm = p - centre
        for j in range(1, 2 * n + 1):
            t = min(1.0, (j + rnd.uniform(-0.3, 0.3)) / (2 * n))
            q = centre + Matrix.Rotation(-rad(tail) * t, 3, nrm) @ arm
            d = 2.0 * (0.0112 * (1.0 - t) ** 0.8 + 0.0022) * (1.0 if j % 2 else 0.42)
            e = Matrix.Rotation(-rad(tail) * (t + 0.03), 3, nrm) @ arm - Matrix.Rotation(-rad(tail) * t, 3, nrm) @ arm
            q += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * (0.004 if j % 2 else 0.016)
            tails.append(PD.limb([q, q + e * 0.35], [d, d * 0.45]))
    s = PD.Sculpt(family, name, blend=0.0004, detail=0.0018, color='#b77ef7')
    s.add(*tails)
    ob = s.mesh(M.emissive('ashfire_tail', GB.ASHFIRE[False][1], 1.35))
    ob.visible_shadow = False
    return parts + [ob]
