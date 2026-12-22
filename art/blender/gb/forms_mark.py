"""Forms and materials for the march map's landmarks (assets/mark.py): houses of timber and daub under thatch or shakes,
coursed towers and broken walls, arches, turfed mounds, torn banners, shrouds and crows, as 3D Builds shapes (gb/pd.py).

A landmark is a miniature of a whole place, drawn in tiles as the terrain is (gb/forms_terrain.py): 1 unit is one tile,
+Y north, +Z up. The map shows it 40 to 60 pixels wide, about 28 to 40 pixels to a tile, so everything is stouter than
life: thick roofs, wide doors, few stones.

No weapon is modelled here, nor a part or a stand-in for one. A banner's pole ends in a ball, a palisade's logs and a
gate's bars are cut off flat, a broken wheel's spokes are sawn blunt.
"""
import math
import random
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from mathutils import Euler, Matrix, Vector

from . import b3d
from . import forms as FM
from . import forms_props as FP
from . import forms_terrain as FT
from . import grit as G
from . import pd as PD
from .grit import COL, _G
from .mat import _CACHE, _maprange, _math, _mix

FAMILY = 'mark'
TAU = 2.0 * math.pi


def V(*a):
    return Vector(a)


def at_(x, y, yaw=0.0, z=0.0):
    """The matrix that stands a thing at (x, y), turned yaw degrees."""
    return Matrix.Translation(V(x, y, z)) @ Euler((0, 0, math.radians(yaw)), 'XYZ').to_matrix().to_4x4()


class Kit(FT.Kit):
    """One landmark's parts, in this family's folder. set() stands parts somewhere; two 3D Builds runs at once."""

    def add(self, name, mat, shapes, blend=0.003, detail=0.0042, wear=0.006, smooth=60.0, color='#6b6860', M=None):
        s = PD.Sculpt(FAMILY, name, blend=blend, detail=detail, color=color)
        s.add(*shapes)
        self.q.append((s, mat, wear, smooth))
        self.to = getattr(self, 'to', {})
        self.to[name] = M
        return s

    def build(self):
        for s, *_ in self.q:
            s.write()
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda e: b3d.export(FAMILY, [e[0].name]), self.q))
        for s, mat, wear, smooth in self.q:
            ob = b3d.load(FAMILY, s.name, mat, smooth=smooth, wear=wear)
            FT._tag(ob)
            if self.to.get(s.name) is not None:
                ob.matrix_world = self.to[s.name]
            self.ob[s.name] = ob
        self.q = []
        return self.ob


# ================================================================ materials
def grained(name, color, pale=None, seed=5, stretch=(1.0, 0.07, 0.07), scale=70.0, tone=0.25, edge=0.55, moss=0.0, mud=0.6, mud_h=0.06,
            grey=0.4, grey_c='#8b867b', dark='#120e0a', rough=0.9, bump=2.4):
    """Straw, shakes and boards: a grain that runs the way `stretch` is short, each piece its own shade, silvered by the
    weather, black in its joints, mossed where it faces the sky."""
    hit, key = FT._key('m_grained', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.03)
    nt = g.nt
    vec = g.stretched(*stretch)
    grain = g.noise(scale, detail=6.0, rough=0.65, vec=vec, w=1.0)
    broad = g.noise(scale * 0.22, detail=3.0, vec=vec, w=4.0)
    shade, rn = FT._own(g, tone, copies=False)
    c = g.col(color, 'wood')
    col = _mix(nt, 'MULTIPLY', c, _maprange(nt, grain, 0.3, 0.7, 0.62, 1.3))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, broad, 0.3, 0.7, 0.8, 1.16))
    col = _mix(nt, 'MULTIPLY', col, shade)
    col = _mix(nt, 'MIX', col, _mix(nt, 'MULTIPLY', g.col(grey_c, 'wood'), _maprange(nt, grain, 0.3, 0.7, 0.7, 1.2)), _maprange(nt, g.noise(4.0, detail=5.0, w=3.0), 0.4, 0.68, 0.0, grey))
    col = _mix(nt, 'MIX', col, g.col(pale, 'wood') if pale else tuple(min(1.0, q * 2.2 + 0.02) for q in c), _math(nt, 'MULTIPLY', g.edge, edge))
    if moss > 0:
        drive = _math(nt, 'ADD', FT._up(g), _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', g.noise(6.0, detail=6.0, w=14.0), 0.5), 1.6))
        t = 1.25 - 0.85 * moss
        col = _mix(nt, 'MIX', col, FT._moss_col(g, g.noise(60.0, w=15.0)), _maprange(nt, drive, t, t + 0.2, 0.0, 0.85))
    col = _mix(nt, 'MIX', col, g.col(dark, 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.85))
    if mud > 0:
        col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=mud_h, amount=mud))
    g.bump(grain, bump)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.25
    m = g.finish(col, rough, 0.0)
    _CACHE[key] = m
    return m


def daub(name='daub', color='#a89d86', stain='#5d5342', seed=21, mud_h=0.1):
    """Limewashed daub: washed thin, rain-streaked under the eaves, damp and dirty at its foot, dark in its cracks."""
    hit, key = FT._key('m_daub', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.05)
    nt = g.nt
    blot = g.noise(7.0, detail=7.0, rough=0.65, w=1.0)
    fine = g.noise(60.0, detail=4.0, w=2.0)
    col = _mix(nt, 'MULTIPLY', g.col(color, 'stone'), _maprange(nt, blot, 0.28, 0.72, 0.72, 1.12))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, fine, 0.3, 0.7, 0.88, 1.08))
    streak = _maprange(nt, g.noise(16.0, detail=4.0, vec=g.stretched(1.0, 1.0, 0.12), w=5.0), 0.5, 0.72, 0.0, 0.65)
    col = _mix(nt, 'MIX', col, g.col(stain, 'earth'), streak)
    bare = _maprange(nt, g.noise(9.0, detail=6.0, w=9.0), 0.66, 0.69)              # the wash gone, the clay showing
    col = _mix(nt, 'MIX', col, g.col('#6b5940', 'earth'), _math(nt, 'MULTIPLY', bare, 0.8))
    col = _mix(nt, 'MIX', col, g.col('#15110c', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.75))
    col = _mix(nt, 'MIX', col, g.col(COL['mud'], 'earth'), g.mud(height=mud_h, amount=0.9))
    g.bump(blot, 3.0)
    g.bump(fine, 1.5)
    g.bump(bare, -1.5)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.2
    m = g.finish(col, 0.95, 0.0)
    _CACHE[key] = m
    return m


def turf(name='turf', color='#4a4d26', pale='#7d7a45', bare='#4b3d2b', seed=27, bald=0.35):
    """Rough grazed grass over a mound: tufted, paler where it catches the light, worn to earth in places."""
    hit, key = FT._key('m_turf', name)
    if hit:
        return hit
    g = _G(name, seed, ao_dist=0.05)
    nt = g.nt
    big = g.noise(5.0, detail=5.0, w=1.0)
    nap = g.noise(48.0, detail=5.0, rough=0.7, w=2.0)
    col = _mix(nt, 'MIX', g.col(color, 'cloth'), g.col(pale, 'cloth'), _maprange(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', big, 0.55), _math(nt, 'MULTIPLY', nap, 0.5)), 0.42, 0.66))
    col = _mix(nt, 'MULTIPLY', col, _maprange(nt, nap, 0.3, 0.7, 0.68, 1.2))
    col = _mix(nt, 'MIX', col, g.col(bare, 'earth'), _maprange(nt, g.noise(6.5, detail=7.0, w=7.0), 0.7 - 0.2 * bald, 0.76 - 0.2 * bald, 0.0, 0.9))
    col = _mix(nt, 'MIX', col, g.col('#12110a', 'earth'), _math(nt, 'MULTIPLY', g.cavity, 0.8))
    g.bump(nap, 8.0)
    g.bump(big, 3.0)
    g.bsdf.inputs['Specular IOR Level'].default_value = 0.15
    m = g.finish(col, 0.97, 0.0)
    _CACHE[key] = m
    return m


def soot(name='soot', color='#0b0908'):
    return G.flat(name, color, 0.98)


def pale_stone(name, color='#a39d8e', color2='#6f6a5e', moss=0.2, seed=11, **kw):
    return FT.stone(name, color=color, color2=color2, moss=moss, seed=seed, **{**dict(lichen=0.35, scale=2.2, island=0.3, warm=0.12, mud=0.8, mud_h=0.06, edge=0.4), **kw})


# ================================================================ masonry
def block(r, pts, z0, z1, round_=0.007, chips=1, rough=1.0, tilt=0.5, bite=(0.005, 0.014)):
    """A small squared stone, from its outline seen from above (anticlockwise): worn round, a corner or two gone."""
    n = len(pts)
    c = V(sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, (z0 + z1) / 2)
    h = z1 - z0
    loc = [V(p[0] - c.x, p[1] - c.y, 0) for p in pts]
    edge = min((loc[(i + 1) % n] - loc[i]).length for i in range(n))
    out = [PD.slab([(p.x, p.y) for p in loc], h, on='xy', corner=min(0.006, 0.2 * h, 0.15 * edge), round=min(round_, 0.35 * h))]
    for _ in range(chips):
        k = r.randrange(n)
        a, b = loc[k], loc[(k + 1) % n]
        t = (b - a).normalized()
        m = (V(t.y, -t.x, 0) + V(0, 0, r.choice((1, 1, -1)))).normalized()
        out.append(FT.chip(r, a.lerp(b, r.random()) + V(0, 0, math.copysign(h / 2, m.z)), m, t, r.uniform(*bite), r.uniform(0.012, 0.035), blend=0.002))
    s = 3 * max(p.length for p in loc)
    out.append(PD.raise_(PD.ball((0, 0, 0), s), by=0.0032 * rough, rough=0.035, blend=0.01))
    return PD.group(out, at=c, turn=(r.gauss(0, tilt), r.gauss(0, tilt), 0), blend=0.002)


def _split(r, a, b, w):
    """Cut the length a..b into stones about w long."""
    m = max(1, round((b - a) / w))
    q = [r.uniform(0.7, 1.35) for _ in range(m)]
    s, x, out = sum(q), a, []
    for v in q:
        out.append((x, x + v * (b - a) / s))
        x = out[-1][1]
    return out


def wall(r, x0, x1, y0, y1, top, ch=0.06, sw=0.11, gap=0.006, hole=None, z0=0.0, chips=1, wander=0.004, lost=0.0):
    """A wall along X, a stone thick (y0 to y1), its courses laid up to top(x). hole(z) -> [(xa, xb), ...] left open.
    Returns (stones, core): the core is the dark packing behind the joints."""
    st, co = [], []
    z, c = z0, 0
    hi = max(top(x0 + (x1 - x0) * k / 40) for k in range(41))
    while z < hi:
        h = ch * r.uniform(0.88, 1.12)
        spans = [(x0, x1)]
        for a, b in (hole(z, z + h) if hole else ()):
            spans = [q for s in spans for q in ((s[0], min(s[1], a)), (max(s[0], b), s[1])) if q[1] - q[0] > 0.02]
        laid = []
        for a, b in spans:
            for p, q in _split(r, a, b, sw):
                if top((p + q) / 2) < z + 0.55 * h:
                    continue
                open_ = top((p + q) / 2) < z + 1.6 * h
                if open_ and r.random() < lost:
                    continue
                laid.append((p, q))
                g = gap / 2
                dy0, dy1 = r.uniform(-wander, wander), r.uniform(-wander, wander)
                st.append(block(r, [(p + g, y0 + dy0), (q - g, y0 + dy0), (q - g, y1 + dy1), (p + g, y1 + dy1)], z + g, z + h - g, chips=chips + (2 if open_ else 0), tilt=1.6 if open_ else 0.4))
        for p, q in laid:                               # the packing stops short of every free end and head
            e0 = -0.002 if any(abs(o[1] - p) < 1e-6 for o in laid) else 0.016
            e1 = -0.002 if any(abs(o[0] - q) < 1e-6 for o in laid) else 0.016
            co.append(FT.box(p + e0, q - e1, y0 + 0.014, y1 - 0.014, max(0.0, z - 0.02), z + h - 0.014))
        z += h
        c += 1
    return st, co


def tower(r, w, d, z0, z1, ch=0.065, sw=0.11, t=0.06, gap=0.006, sides='frl', batter=0.0, chips=1, hole=None):
    """A square tower's courses about the origin: its corners bonded, long stones and short by turns. sides: which faces
    are laid (front, right, left, back); the core stands for the rest. hole(z0, z1, side) -> (a, b) along that face."""
    st, co = [], []
    n = max(1, round((z1 - z0) / ch))
    h = (z1 - z0) / n
    for c in range(n):
        z = z0 + c * h
        k = 1.0 + batter * (1.0 - (c + 0.5) / n)
        W, D = w * k / 2, d * k / 2
        g = gap / 2
        co.append(FT.box(-W + 0.014, W - 0.014, -D + 0.014, D - (0.0 if 'b' not in sides else 0.014), z, z + h + (0.002 if c < n - 1 else 0)))
        for s in sides:
            along, out_ = (W, D) if s in 'fb' else (D, W)
            full = (c % 2 == 0) == (s in 'fb')
            a = along if full else along - t
            spans = [(-a, a)]
            if hole and hole(z, z + h, s):
                p, q = hole(z, z + h, s)
                spans = [(-a, p), (q, a)]
            if s in 'rl' and 'b' not in sides:          # no stones behind to bond with: run on to the corner
                spans = [(-a, D)]
            for a0, b0 in spans:
                if b0 - a0 < 0.012:
                    continue
                for p, q in _split(r, a0, b0, sw):
                    o = out_ + r.uniform(-0.003, 0.004)
                    i = out_ - t
                    P = {'f': [(p + g, -o), (q - g, -o), (q - g, -i), (p + g, -i)], 'b': [(p + g, i), (q - g, i), (q - g, o), (p + g, o)],
                         'r': [(i, p + g), (o, p + g), (o, q - g), (i, q - g)], 'l': [(-o, p + g), (-i, p + g), (-i, q - g), (-o, q - g)]}[s]
                    st.append(block(r, P, z + g, z + h - g, chips=chips))
    return st, co


def drum(r, rad, z0, z1, ch=0.065, n=11, t=0.055, gap=0.006, a0=-205.0, a1=25.0, hole=None, chips=1):
    """A round tower's courses: rad(z) its radius; stones laid over the angles a0..a1 (-90 faces the camera)."""
    st, co = [], []
    m = max(1, round((z1 - z0) / ch))
    h = (z1 - z0) / m
    step = 360.0 / n
    for c in range(m):
        z = z0 + c * h
        R = rad(z + h / 2)
        co.append(FT.disc(R - 0.013, z, z + h + (0.002 if c < m - 1 else 0), 0.0))
        a = a0 + (step / 2 if c % 2 else 0.0) + r.uniform(-4, 4)
        while a < a1:
            b = a + step * r.uniform(0.82, 1.2)
            mid = (a + b) / 2
            g = math.degrees(gap / 2 / R)
            q = hole(z, z + h) if hole else None
            if q and q[0] < b and a < q[1]:                 # trimmed to the opening's jambs
                lo, hi_ = (a, min(b, q[0])), (max(a, q[1]), b)
            else:
                lo, hi_ = (a, b), None
            for e in (lo, hi_):
                if not e or e[1] - e[0] < 5:
                    continue
                o = R + r.uniform(-0.003, 0.004)
                k = 4
                u = [math.radians(e[0] + g + (e[1] - e[0] - 2 * g) * j / k) for j in range(k + 1)]
                st.append(block(r, [(o * math.cos(v), o * math.sin(v)) for v in u] + [((R - t) * math.cos(v), (R - t) * math.sin(v)) for v in reversed(u)], z + gap / 2, z + h - gap / 2, chips=chips, tilt=0.3))
            a = b
    return st, co


def merlons(r, pts, w, t, h, z, gone=()):
    """Battlements: a stout block at each (x, y, yaw), its cap stone a little wider."""
    out = []
    for i, (x, y, yaw) in enumerate(pts):
        if i in gone:
            continue
        k = r.uniform(0.92, 1.05)
        g = [PD.slab([(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)], h * k, on='xy', at=(0, 0, h * k / 2), corner=0.004, round=0.008)]
        for _ in range(2):
            sx = r.choice((-1, 1))
            g.append(FT.chip(r, V(sx * w / 2, -t / 2, h * k * r.uniform(0.5, 1.0)), V(sx, -1, 0.6).normalized(), V(0, 0, 1), r.uniform(0.006, 0.016), r.uniform(0.015, 0.03), blend=0.002))
        g.append(PD.raise_(PD.ball((0, 0, 0), 0.6), by=0.003, rough=0.035, blend=0.01))
        out.append(PD.group(g, at=(x, y, z), turn=(r.gauss(0, 0.8), r.gauss(0, 0.8), yaw), blend=0.002))
    return out


def arch(r, xc, zs, ri, ro, y0, y1, n=9, a0=0.0, a1=180.0, gap=0.006, gone=(), pointed=False):
    """An arch's wedge stones in the XZ plane, sprung at zs. pointed: two arcs, each struck from the other's springing."""
    out = []

    def wedge(cx, r0, r1, p, q):
        g = math.degrees(gap / 2 / r1)
        k = 3
        u = [math.radians(p + g + (q - p - 2 * g) * j / k) for j in range(k + 1)]
        o = r1 + r.uniform(-0.004, 0.006)
        s = PD.slab([(cx + o * math.cos(v), zs + o * math.sin(v)) for v in u] + [(cx + r0 * math.cos(v), zs + r0 * math.sin(v)) for v in reversed(u)],
                    y1 - y0 + r.uniform(-0.004, 0.006), on='xz', corner=0.004, round=0.007, at=(0, (y0 + y1) / 2, 0))
        return PD.group([s, PD.raise_(PD.ball((cx, (y0 + y1) / 2, zs), 4 * r1 + 1), by=0.003, rough=0.035, blend=0.01)], blend=0.002)
    if pointed:                 # the half span is ri; each arc's radius is the whole span
        th = ro - ri
        top = math.degrees(math.acos(0.5))
        m = max(2, n // 2)
        for sg in (1, -1):
            for k in range(m):
                if (sg, k) in gone:
                    continue
                p, q = top * k / m, top * (k + 1) / m
                if sg < 0:
                    p, q = 180 - q, 180 - p
                out.append(wedge(xc - sg * ri, 2 * ri, 2 * ri + th, p, q))
        return out
    for k in range(n):
        if k in gone:
            continue
        out.append(wedge(xc, ri, ro, a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n))
    return out


def arch_hole(xc, zs, ri, ro, z0=0.0, pointed=False):
    """For wall(hole=): the opening under an arch, the courses running in behind its wedge stones."""
    def f(a, b):
        if b < z0 + 1e-4:
            return ()
        if b <= zs + 1e-4:
            return ((xc - ri, xc + ri),)
        d = b - zs
        if pointed:
            q = (2 * ri + ro - ri) ** 2 - d * d
            hw = math.sqrt(q) - ri if q > 0 else -1
        else:
            hw = math.sqrt(ro * ro - d * d) if d < ro else -1
        return ((xc - hw, xc + hw),) if hw > 0.01 else ()
    return f


def rubble(kit, mat, n=5, seed=900, detail=0.0036):
    """Broken stones to scatter by copy(): 'rub_1'.. about 0.12 across. Shared by the ruins, the cairn and the barrows."""
    rr = random.Random(seed)
    for i in range(n):
        g = np.random.default_rng(seed + i)
        kit.add(f'rub_{i + 1}', mat, [FT.rock(FT.Hull(g, (0.14, 0.115 + 0.015 * (i % 3), 0.09 + 0.01 * (i % 2)), 12, shrink=1.0), rr, edge=0.006, facets=1, chips=0.3, dish=1, cracks=0, rough=0.7)], blend=0.003, detail=detail)


def strew(kit, r, spots, z=None):
    """Lay the broken stones at (x, y, size[, height])."""
    for i, s in enumerate(spots):
        x, y, q = s[:3]
        kit.copy(f'rub_{r.randint(1, 5)}', (x, y, (s[3] if len(s) > 3 else 0.0) + 0.026 * q), (r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)), q)


def foot(kit, r, tufts=(), stones=()):
    """What fades a landmark's foot into the ground: small tussocks and pebbles, copies of a few."""
    q = random.Random(61)
    mat = FT.green('mark_grass', root='#2a2b17', color='#55552f', tip='#8d8658', dead='#82744f', dead_share=0.35, h=0.09, seed=4, edge=0.3, rough=0.82)
    for i in range(3):
        kit.add(f'tuft_{i + 1}', mat, FT.grass(q, n=(12, 10, 14)[i], h=((0.04, 0.09), (0.03, 0.075), (0.045, 0.1))[i], w=0.012, base=0.02, lean=((0.05, 0.8), (0.1, 0.95), (0.05, 0.65))[i]), blend=0.001, detail=0.0024, wear=0.004, color='#474a24')
    for i in range(2):
        kit.add(f'peb_{i + 1}', FT.stone('mark_pebble', color='#6a655b', moss=0.2, lichen=0.3, seed=3, scale=2.0, copies=True, island=0.3, mud=0.6, mud_h=0.04), FT.pebble(q, 0.08), blend=0.003, detail=0.003)
    kit.build()
    kit.stock('tuft_1', 'tuft_2', 'tuft_3', 'peb_1', 'peb_2')
    for x, y, s, *z in tufts:
        kit.copy(f'tuft_{r.randint(1, 3)}', (x, y, z[0] if z else 0.0), (0, 0, r.uniform(0, 360)), s)
    for x, y, s in stones:
        kit.copy(f'peb_{r.randint(1, 2)}', (x, y, -0.004), (0, 0, r.uniform(0, 360)), s)


def ring_of(r, n, rx, ry, a0=0.0, a1=360.0, size=(0.6, 1.1), c=(0.0, 0.0), wob=0.1):
    """n uneven places round an oval, with a size each: for foot()."""
    out = []
    for k in range(n):
        a = math.radians(a0 + (a1 - a0) * (k + r.uniform(0.1, 0.9)) / n)
        q = r.uniform(1 - wob, 1 + wob)
        out.append((c[0] + math.cos(a) * rx * q, c[1] + math.sin(a) * ry * q, r.uniform(*size)))
    return out


# ================================================================ timber
def beam(r, p, q, w, face, at, proud=0.016, sink=0.02):
    """A squared timber let into a wall, from p to q in the wall's own plane. face: 'xz' (a long wall at y = at) or 'yz'
    (a gable at x = at); it stands `proud` of the wall on the outer side (the sign of at)."""
    a, b = V(p[0], p[1], 0), V(q[0], q[1], 0)
    t = (b - a).normalized()
    n = V(-t.y, t.x, 0) * w / 2
    j = [r.uniform(-0.003, 0.003) for _ in range(4)]
    P = [a - n * (1 + j[0] * 60), b - n * (1 + j[1] * 60), b + n * (1 + j[2] * 60), a + n * (1 + j[3] * 60)]
    sg = math.copysign(1.0, at)
    c = at + sg * (proud - sink) / 2
    return PD.slab([(v.x, v.y) for v in P], proud + sink, on=face, corner=0.003, round=0.005, at=(0, c, 0) if face == 'xz' else (c, 0, 0))


def boards(r, p0, p1, z0, z1, w, face, at, t=0.014, rag=0.012, gap=0.004):
    """Upright boards side by side along a wall, their feet and heads uneven."""
    out = []
    for a, b in _split(r, p0, p1, w):
        zz0, zz1 = z0 + r.uniform(0, rag), z1 - r.uniform(0, rag)
        c = at + r.uniform(-0.002, 0.003)
        out.append(PD.slab([(a + gap / 2, zz0), (b - gap / 2, zz0), (b - gap / 2, zz1), (a + gap / 2, zz1)], t, on=face, corner=0.003, round=0.004, at=(0, c, 0) if face == 'xz' else (c, 0, 0)))
    return out


class Roof:
    """A pitched roof's planes over a house: its ridge along X, W the walls' depth, h their height, rh the gable's rise."""

    def __init__(self, L, W, h, rh, over=0.05, ends=0.05, t=0.04):
        self.L, self.W, self.h, self.rh, self.t = L, W, h, rh, t
        self.a = math.atan2(rh, W / 2)
        self.S = (W / 2 + over) / math.cos(self.a)
        self.X = L / 2 + ends
        self.pitch = math.degrees(self.a)

    def p(self, x, s, side=-1, lift=0.0):
        """The roof's face at x, s of the way from the ridge to the eave, on the front (-1) or the back (+1)."""
        c, n = math.cos(self.a), math.sin(self.a)
        d = s * self.S
        k = self.t + lift
        return V(x, side * (c * d + n * k), self.h + self.rh - n * d + c * k)

    def top(self, lift=0.0):
        """How far above s = 0 (a negative s) the two faces, lifted, meet over the ridge."""
        return -(self.t + lift) * math.tan(self.a) / self.S

    def body(self, thin=0.0):
        """The roof's own thickness, a bent slab over the gables."""
        o = [self.p(0, 1, -1, -thin), V(0, 0, self.h + self.rh + (self.t - thin) / math.cos(self.a)), self.p(0, 1, 1, -thin)]
        i = [self.p(0, 0.985, 1, -self.t + 0.004), V(0, 0, self.h + self.rh + 0.002), self.p(0, 0.985, -1, -self.t + 0.004)]
        return PD.slab([(q.y, q.z) for q in o + i], 2 * self.X, on='yz', corner=min(0.004, 0.12 * self.t), round=min(0.008, 0.3 * self.t))


def thatch(r, rf, tiers=3, w=0.023, back=0.0, sag=0.012):
    """Thatch on a roof: coats of combed bundles, each coat's butts standing out over the next, the eave cut ragged, a
    saddle of straw over the ridge. back: how far in from its ends (m) the far slope is thatched too, where a gable shows
    it. Returns (straw, rods): the rods are the hazel that pins the ridge."""
    st = [rf.body(0.008)]
    X = rf.X
    n = max(4, round(2 * X / w))

    def dip(x):
        return -sag * (1.0 - (x / X) ** 2)
    for side in (-1, 1):
        for k in range(tiers):
            s0, s1 = max(0.02, k / tiers - 0.05), (k + 1) / tiers
            ph = r.uniform(0, TAU)
            for j in range(n + 1):
                x = -X + 2 * X * j / n + r.uniform(-0.004, 0.004)
                x = min(X - 0.004, max(-X + 0.004, x))
                if side > 0 and X - abs(x) > back:
                    continue
                e = s1 + 0.018 * math.sin(ph + x * 23) + r.gauss(0, 0.017) + (0.015 if k == tiers - 1 else 0.0)
                q = r.uniform(0.85, 1.2)
                j_ = r.uniform(-0.003, 0.003)
                st.append(PD.limb([rf.p(x, s0, side, -0.008 + dip(x)), rf.p(x + r.gauss(0, 0.004), (s0 + e) / 2, side, 0.001 + j_ + dip(x) * (1 - s0)), rf.p(x + r.gauss(0, 0.006), e, side, 0.007 + j_ + dip(x) * (1 - e))],
                                  [(w * 2.0 * q, 0.022, 0.022), (w * 1.9 * q, 0.023, 0.023), (w * 1.1 * q, 0.024, 0.014)], blend=0.006))
    m = max(5, round(2 * X / 0.032))
    ph = r.uniform(0, TAU)
    for j in range(m + 1):                              # the saddle over the ridge
        x = min(X - 0.004, max(-X + 0.004, -X + 2 * X * j / m))
        e = 0.26 + 0.02 * math.sin(ph + x * 30) + r.gauss(0, 0.012)
        ap = V(x, 0, rf.h + rf.rh + (rf.t + 0.012) / math.cos(rf.a) - 0.012 + dip(x))
        st.append(PD.limb([rf.p(x, e, -1, 0.017 + dip(x)), rf.p(x, e * 0.45, -1, 0.017 + dip(x)), ap, rf.p(x, e * 0.45, 1, 0.017 + dip(x)), rf.p(x, e, 1, 0.017 + dip(x))],
                          [(0.034, 0.022, 0.016), (0.05, 0.026, 0.026), (0.05, 0.034, 0.032), (0.05, 0.026, 0.026), (0.034, 0.022, 0.016)], blend=0.006))
    st.append(PD.raise_(PD.ball((0, 0, rf.h), 2), by=0.005, rough=0.05, blend=0.02))
    rods = []
    for s in (0.09, 0.2):
        rods.append(PD.limb([rf.p(x, s, -1, 0.03 + dip(x)) for x in np.linspace(-X + 0.01, X - 0.01, 9)], 0.0095))
    k = max(4, round(2 * X / 0.1))
    for j in range(k):
        a, b = -X + 0.02 + (2 * X - 0.04) * j / k, -X + 0.02 + (2 * X - 0.04) * (j + 1) / k
        s = (0.09, 0.2) if j % 2 else (0.2, 0.09)
        rods.append(PD.limb([rf.p(a, s[0], -1, 0.032 + dip(a)), rf.p(b, s[1], -1, 0.032 + dip(b))], 0.0075))
    return st, rods


def shakes(r, rf, rows=5, w=0.055, gone=0.05, back=0.0, warp=1.0):
    """Riven shakes in rows, each lapping the one below, some slipped, a few gone. Returns (shakes, bed): the bed is the
    dark roof under them."""
    st = []
    T = 0.012
    ex = rf.S / rows
    for side in (-1, 1):
        for k in range(rows):
            off = 0.5 * w * (k % 2)
            x = -rf.X - off
            while x < rf.X - 0.008:
                q = w * r.uniform(0.75, 1.3)
                a, b = max(-rf.X, x), min(rf.X, x + q)
                x += q
                if side > 0 and rf.X - max(abs(a), abs(b)) > back:
                    continue
                if b - a < 0.02 or (r.random() < gone and k > 0):
                    continue
                s1 = (k + 1) / rows + r.uniform(-0.02, 0.03)
                LL = ex * 1.45
                c = rf.p((a + b) / 2, s1 - LL / 2 / rf.S, side, 0.006 + T * 0.5 + 0.002 * r.random())
                j = [r.uniform(0, 0.012) for _ in range(3)]
                hw = (b - a) / 2 - 0.0025
                st.append(PD.slab([(-hw, -LL / 2 + j[0]), (0, -LL / 2 + j[1]), (hw, -LL / 2 + j[2]), (hw, LL / 2), (-hw, LL / 2)], T * r.uniform(0.8, 1.25), on='xy', corner=min(0.003, 0.12 * hw), round=0.004,
                                  at=tuple(c), turn=(-side * rf.pitch - side * 4.0, r.gauss(0, 1.2 * warp), r.gauss(0, 1.6 * warp) + (180 if side > 0 else 0))))
    for side in (-1, 1):                                # the ridge boards
        L2 = rf.X + 0.008
        c = rf.p(0, rf.top(0.018) + 0.027 / rf.S, side, 0.018)
        st.append(PD.slab([(-L2, -0.034), (L2, -0.03), (L2, 0.03), (-L2, 0.034)], 0.014, on='xy', corner=0.004, round=0.005, at=tuple(c), turn=(-side * rf.pitch, 0.4 * side, 0)))
    return st, [rf.body(0.004)]


def cone(r, R, z0, H, rows=4, w=0.055, a0=-200.0, a1=20.0):
    """A round cap of shakes: (shakes, bed), its eave R wide at z0."""
    st = []
    sl = math.hypot(R, H)
    al = math.atan2(H, R)
    for k in range(rows):
        s1 = (k + 1) / rows
        rr = R * s1
        n = max(5, round(TAU * rr / w))
        LL = sl / rows * 1.45
        for j in range(n):
            a = a0 + 360.0 * (j + 0.5 * (k % 2)) / n + r.uniform(-2, 2)
            if a > a1:
                break
            d = V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
            up = (-d * math.cos(al) + V(0, 0, math.sin(al))).normalized()
            nn = (d * math.sin(al) + V(0, 0, math.cos(al))).normalized()
            c = V(0, 0, z0 + H) - up * (s1 * sl - LL / 2) + nn * (0.008 + 0.003 * r.random())
            hw = math.pi * rr / n * 0.98
            ht = hw * max(0.25, (s1 - 1.3 / rows) / s1 + 0.12)
            m = Matrix((up.cross(nn), up, nn)).transposed()
            st.append(PD.slab([(-hw, -LL / 2 + r.uniform(0, 0.01)), (hw, -LL / 2 + r.uniform(0, 0.01)), (ht, LL / 2), (-ht, LL / 2)], 0.012, on='xy', corner=0.0015, round=0.004, at=tuple(c), turn=FT.degs(m)))
    return st, [PD.limb([(0, 0, z0 + H * u) for u in (0.0, 0.5, 0.96)], [(2 * R * (1 - u) + 0.004, 2 * R * (1 - u) + 0.004, 0.01) for u in (0.0, 0.5, 0.96)])]


# ================================================================ the house
OAK = dict(color='#46392c', seed=7, grey=0.35, mud=0.8, mud_h=0.07, tone=0.2, edge=0.5)


def oak(name='mark_oak', **kw):
    return grained(name, **{**OAK, 'stretch': (0.5, 0.5, 0.25), 'scale': 60.0, **kw})


def house(kit, key, r, at, yaw, L=0.6, W=0.36, h=0.26, rh=0.27, roof='thatch', end=1, door=('front', 0.0), windows=(), chimney=None, walls='daub', frame=True,
          over=0.035, ends=0.045, back=0.07, daub_c='#b3aa95', straw_c='#857d6b', shake_c='#635d54', rows=5, tiers=3, moss=0.12, bays=3):
    """A march house: walls of daub in an oak frame (or boards, or stone) on a stone footing, under a steep roof. Its ridge
    runs along X before it is turned. end: which gable is seen (+1, -1). door: ('front', x) or ('end', y);
    windows: [('front', x, z), ('end', y, z)]; chimney: ('ridge', x) or ('gable',)."""
    M = at_(*at, yaw)
    rf = Roof(L, W, h, rh, over, ends, t=0.044 if roof == 'thatch' else 0.022)
    yf, xe = -W / 2, end * L / 2
    P = f'{key}_'
    # ---- the walls: one prism, gable to gable
    prof = [(-W / 2, 0.0), (W / 2, 0.0), (W / 2, h), (0, h + rh), (-W / 2, h)]
    body = [PD.slab(prof, L, on='yz', corner=0.004, round=0.006), PD.raise_(PD.ball((0, 0, h / 2), 2), by=0.004, rough=0.09, blend=0.03), PD.raise_(PD.ball((0, 0, h / 2), 2), by=0.0016, rough=0.025, blend=0.02)]
    tim, dark, stone, brd = [], [], [], []
    if walls == 'boards':
        kit.add(P + 'wall', soot('mark_shade', '#16110d'), body, detail=0.006, M=M)
        brd += boards(r, -L / 2, L / 2, 0.02, h + 0.01, 0.055, 'xz', yf - 0.004)
        for a, b in _split(r, -W / 2, W / 2, 0.055):
            m = (a + b) / 2
            brd.append(PD.slab([(a + 0.002, 0.02 + r.uniform(0, 0.01)), (b - 0.002, 0.02 + r.uniform(0, 0.01)), (b - 0.002, h + rh * (1 - 2 * abs(b) / W) - 0.005), (a + 0.002, h + rh * (1 - 2 * abs(a) / W) - 0.005)], 0.014, on='yz', corner=0.003, round=0.004, at=(xe + end * 0.004, 0, 0)))
    else:
        kit.add(P + 'wall', daub(f'daub_{daub_c[1:]}', daub_c), body, detail=0.005, M=M, color='#b0a58d')
    # ---- the footing
    for a, b in _split(r, -L / 2 - 0.012, L / 2 + 0.012, 0.09):
        stone.append(block(r, [(a + 0.003, yf - 0.02), (b - 0.003, yf - 0.02), (b - 0.003, yf + 0.03), (a + 0.003, yf + 0.03)], -0.01, r.uniform(0.028, 0.042)))
    for a, b in _split(r, -W / 2 + 0.03, W / 2, 0.09):
        p, q = sorted((xe - end * 0.03, xe + end * 0.02))
        stone.append(block(r, [(p, a + 0.003), (q, a + 0.003), (q, b - 0.003), (p, b - 0.003)], -0.01, r.uniform(0.028, 0.042)))
    # ---- the frame
    B = 0.034
    if frame:
        zs = 0.045
        for j in range(bays + 1):
            x = -L / 2 + B / 2 + (L - B) * j / bays
            tim.append(beam(r, (x, zs), (x, h), B * (1.15 if j in (0, bays) else 0.9), 'xz', yf))
        tim += [beam(r, (-L / 2, zs), (L / 2, zs), B, 'xz', yf, 0.018), beam(r, (-L / 2, h - 0.012), (L / 2, h - 0.012), B * 1.1, 'xz', yf, 0.02)]
        bw = (L - B) / bays
        for sg, x in ((1, -L / 2 + B / 2), (-1, L / 2 - B / 2)):       # a brace in each end bay
            tim.append(beam(r, (x, h * 0.42), (x + sg * bw * 0.55, h - 0.02), B * 0.75, 'xz', yf, 0.012))
        for y in (-W / 2 + B / 2, W / 2 - B / 2):
            tim.append(beam(r, (y, zs), (y, h), B * 1.15, 'yz', xe))
        tim += [beam(r, (-W / 2, zs), (W / 2, zs), B, 'yz', xe, 0.018), beam(r, (-W / 2, h - 0.005), (W / 2, h - 0.005), B * 1.1, 'yz', xe, 0.02),
                beam(r, (0, h), (0, h + rh * 0.9), B * 0.95, 'yz', xe), beam(r, (-W * 0.25, h + rh * 0.47), (W * 0.25, h + rh * 0.47), B * 0.85, 'yz', xe, 0.013)]
        for sg in (-1, 1):
            tim.append(beam(r, (sg * W * 0.4, h + 0.01), (sg * W * 0.1, h + rh * 0.45), B * 0.7, 'yz', xe, 0.011))
    for sg in (-1, 1):                  # the barge boards under the roof's end
        a, b = rf.p(0, 0.02, sg, -0.012), rf.p(0, 0.97, sg, -0.012)
        tim.append(PD.slab([(a.y, a.z - 0.022), (b.y, b.z - 0.014), (b.y, b.z + 0.012), (a.y, a.z + 0.012)] if sg > 0 else [(b.y, b.z - 0.014), (a.y, a.z - 0.022), (a.y, a.z + 0.012), (b.y, b.z + 0.012)], 0.018, on='yz', corner=0.003, round=0.005, at=(end * (rf.X - 0.004), 0, 0)))
    # ---- openings: dark, framed
    dw, dh = 0.105, min(0.185, h - 0.05) if door and door[0] == 'front' else 0.19

    def opening(face, u, z, w, hh, sill=True, leaf=True):
        f, a = ('xz', yf) if face == 'front' else ('yz', xe)
        sg = math.copysign(1.0, a)
        c = a + sg * 0.004
        dark.append(PD.slab([(u - w / 2, z), (u + w / 2, z), (u + w / 2, z + hh), (u - w / 2, z + hh)], 0.02, on=f, at=(0, c, 0) if f == 'xz' else (c, 0, 0)))
        for e in (-1, 1):
            tim.append(beam(r, (u + e * (w / 2 + 0.01), z), (u + e * (w / 2 + 0.01), z + hh + 0.01), 0.024, f, a, 0.026))
        tim.append(beam(r, (u - w / 2 - 0.03, z + hh + 0.01), (u + w / 2 + 0.03, z + hh + 0.01), 0.028, f, a, 0.03))
        if sill:
            tim.append(beam(r, (u - w / 2 - 0.026, z), (u + w / 2 + 0.026, z), 0.02, f, a, 0.03))
        if leaf:                        # its shutter hangs open beside it
            tim.append(beam(r, (u + w / 2 + 0.022 + w * 0.32, z + 0.004), (u + w / 2 + 0.024 + w * 0.32, z + hh), w * 0.6, f, a, 0.02))
    if door:
        opening(door[0], door[1], 0.02, dw, dh, sill=False, leaf=False)
        f, u = door
        q = [(u - 0.08, yf - 0.075), (u + 0.08, yf - 0.075), (u + 0.08, yf - 0.02), (u - 0.08, yf - 0.02)] if f == 'front' else None
        if q is None:
            a, b = sorted((xe + end * 0.02, xe + end * 0.08))
            q = [(a, u - 0.08), (b, u - 0.08), (b, u + 0.08), (a, u + 0.08)]
        stone.append(block(r, q, -0.01, 0.022, chips=2))
    for f, u, z in windows:
        opening(f, u, z, 0.07, 0.07)
    # ---- the roof
    if roof == 'thatch':
        st, rods = thatch(r, rf, tiers=tiers, back=back)
        kit.add(P + 'thatch', grained(f'thatch_{straw_c[1:]}', straw_c, pale='#c0b7a0', seed=9, stretch=(1.0, 0.07, 0.07), scale=120.0, tone=0.0, edge=0.45, grey=0.75, grey_c='#96907f', moss=moss, mud=0.0, bump=5.0), st, blend=0.004, detail=0.0046, wear=0.01, M=M, color='#94835c')
        kit.add(P + 'rods', grained('mark_hazel', '#4b3a28', seed=12, stretch=(0.2, 1, 1), mud=0), rods, detail=0.003, wear=0.004, M=M, color='#4b3a28')
    else:
        sh, bed = shakes(r, rf, rows=rows, back=back)
        kit.add(P + 'shakes', grained(f'shakes_{shake_c[1:]}', shake_c, seed=13, stretch=(1.0, 0.09, 0.09), scale=80.0, tone=0.42, edge=0.6, grey=0.5, grey_c='#8f8a80', moss=moss, mud=0.0), sh, blend=0.0, detail=0.004, M=M, color='#6c655a')
        kit.add(P + 'bed', soot('mark_shade', '#16110d'), bed, detail=0.006, M=M)
    if tim:
        kit.add(P + 'frame', oak(), tim, blend=0.0015, detail=0.004, M=M, color='#46392c')
    if brd:
        kit.add(P + 'boards', grained('mark_boards', '#7a6c58', seed=17, stretch=(1.0, 1.0, 0.07), scale=70.0, tone=0.35, edge=0.6, grey=0.7, grey_c='#8f887b', mud=1.0, mud_h=0.07), brd, blend=0.0, detail=0.004, M=M, color='#7a6c58')
    if chimney:
        s2, c2, hole = [], [], []
        cw, cd = 0.125, 0.115
        if chimney[0] == 'ridge':
            cx, cy, z0 = chimney[1], 0.0, h + rh * 0.62
        else:
            cx, cy, z0 = xe + end * 0.05, 0.03, 0.0
        z1 = h + rh + 0.15
        s2, c2 = tower(r, cw, cd, z0, z1, ch=0.048, sw=0.065, t=0.036, sides='frlb')
        for a, b in _split(r, -cw / 2 - 0.014, cw / 2 + 0.014, 0.08):
            s2.append(block(r, [(a + 0.002, -cd / 2 - 0.014), (b - 0.002, -cd / 2 - 0.014), (b - 0.002, cd / 2 + 0.014), (a + 0.002, cd / 2 + 0.014)], z1 + 0.001, z1 + 0.026))
        s2 = [PD.group(s2, at=(cx, cy, 0), blend=0.0)]
        c2 = [PD.group(c2, at=(cx, cy, 0), blend=0.0)]
        dark.append(PD.slab([(-0.034, -0.03), (0.034, -0.03), (0.034, 0.03), (-0.034, 0.03)], 0.01, on='xy', at=(cx, cy, z1 + 0.024)))
        stone += s2
        kit.add(P + 'flue', FT.earth('mark_core', color='#2b261f', seed=50), c2, detail=0.006, M=M)
    kit.add(P + 'stone', pale_stone('house_stone', '#8c867a', '#5f5b52', moss=0.2, seed=19), stone, blend=0.0, detail=0.0042, M=M, color='#8c867a')
    if dark:
        kit.add(P + 'dark', soot(), dark, detail=0.005, M=M, color='#0b0908')
    return rf, M


def passage(x, y, yaw, w, h, back=0.13):
    """Cut a way into a mound at a doorway standing at (x, y): put it in the mound's own group."""
    return PD.cut(PD.slab([(-w / 2, -0.1), (w / 2, -0.1), (w / 2, h), (-w / 2, h)], 0.6 + back, on='xz', turn=(0, 0, yaw),
                          at=(x + math.sin(math.radians(yaw)) * (0.3 - back / 2), y - math.cos(math.radians(yaw)) * (0.3 - back / 2), 0)), blend=0.006)


# ================================================================ cloth, birds, the dead
def banner(r, w, h, tatter=0.6, folds=3, seed=0, sway=0.03, thick=0.011):
    """A torn banner hung from its top edge (centred on the origin, facing -Y): forms.cloth, sized for the map."""
    g = [FM.cloth(w, h, folds=folds, depth=0.02, thick=thick, tatter=tatter, bulge=0.02, flare=1.06, seed=seed, rips=2, lean=sway)]
    for u, v, a in ((-0.27, 0.45, 20), (0.2, 0.3, -15), (0.33, 0.62, 10), (-0.08, 0.7, -8)):     # worn through, and a strip gone from one side
        g.append(PD.cut(PD.ball((u * w, 0, -v * h), (r.uniform(0.02, 0.034), 0.3, r.uniform(0.05, 0.1)), turn=(0, a, 0)), blend=0.004))
    e = r.choice((-1, 1))
    g.append(PD.cut(PD.limb([(e * w * 0.56, 0, -h * 1.1), (e * w * 0.44, 0, -h * 0.82), (e * w * 0.52, 0, -h * 0.55)], [(0.13, 0.3, 0.1), (0.09, 0.3, 0.08), (0.02, 0.3, 0.05)]), blend=0.004))
    return [PD.group(g, blend=0.003)]


def pennant(r, L, w, seed=0, droop=0.35, wave=0.03, split=True, thick=0.012):
    """A long pennant flying along +X from its hoist at the origin, sagging, its fly cut in two rounded tails."""
    out = []
    n = 9
    rows = 5
    ph = r.uniform(0, TAU)
    for j in range(rows):
        v = (j + 0.5) / rows - 0.5
        pts, ds = [], []
        end = 1.0 - (0.24 * (1.0 - abs(v) * 2) if split else 0.0) - r.uniform(0, 0.05)
        for k in range(n):
            u = end * k / (n - 1)
            taper = 1.0 - 0.45 * u
            pts.append((L * u, wave * math.sin(ph + u * 7.0) * u ** 0.6, v * w * taper - droop * L * u * u * 0.6 + 0.012 * math.sin(ph + u * 6)))
            ds.append((L / n * 1.5, thick, w / rows * 1.9 * taper))
        out.append(PD.limb(pts, ds, blend=0.006))
    return out


def pole(p, q, d=0.026, ball=1.9):
    """A plain pole from p to q, its top a turned ball."""
    p, q = Vector(p), Vector(q)
    m = p.lerp(q, 0.5) + V(0.006, 0, 0)
    return [PD.limb([p, m, q], [d * 1.1, d, d * 0.92]), PD.ball(q + (q - p).normalized() * d * 0.5, d * ball, blend=0.004)]


def crow(r, peck=0.0):
    """A crow standing on the origin, looking along -Y: a deep chest, a big flat head and heavy bill, the wings folded
    down a sloping back to the tail. About 0.14 long. peck: 1 bends it to the ground."""
    def bend(y, z):                     # the forepart let down about the hips
        a = math.radians(58 * peck)
        dy, dz = y - 0.012, z - 0.062
        return (y, z) if y > 0.012 else (0.012 + dy * math.cos(a) - dz * math.sin(a) * -1.0, 0.062 + dz * math.cos(a) + dy * math.sin(a))

    def P(x, y, z):
        return (x, *bend(y, z))
    b = [PD.limb([P(0, 0.05, 0.052), P(0, 0.012, 0.062), P(0, -0.02, 0.078), P(0, -0.034, 0.1)], [(0.036, 0.036, 0.032), (0.058, 0.056, 0.056), (0.054, 0.05, 0.052), (0.038, 0.036, 0.036)]),
         PD.ball(P(0, -0.04, 0.115), (0.042, 0.046, 0.038), blend=0.008),
         PD.limb([P(0, -0.056, 0.115), P(0, -0.074, 0.112), P(0, -0.092, 0.104)], [(0.024, 0.024, 0.024), (0.017, 0.017, 0.018), (0.0095, 0.0095, 0.0095)], blend=0.005),
         PD.limb([(0, 0.045, 0.052), (0, 0.08, 0.038), (0, 0.108, 0.026)], [(0.036, 0.03, 0.022), (0.036, 0.03, 0.013), (0.046, 0.022, 0.01)], blend=0.01)]
    for s in (-1, 1):
        b.append(PD.limb([P(s * 0.026, -0.012, 0.076), (s * 0.03, 0.022, 0.062), (s * 0.018, 0.07, 0.044)], [(0.02, 0.034, 0.04), (0.018, 0.042, 0.038), (0.014, 0.034, 0.012)], blend=0.009))
        b.append(PD.limb([(s * 0.014, 0.012, 0.04), (s * 0.016, 0.006, 0.0)], 0.01, blend=0.004))
        b.append(PD.limb([(s * 0.016, 0.018, 0.003), (s * 0.018, -0.018, 0.003)], 0.009, blend=0.002))
    b.append(PD.raise_(PD.ball((0, 0.02, 0.06), 0.3), by=0.0022, rough=0.014, blend=0.008))
    return b


def crows(kit, r, spots):
    """Set crows at (x, y, z, yaw, size, pecking)."""
    m = FT.soft('mark_crow', color='#101013', pale='#2c2d35', seed=3, speck=90.0, bump=1.5, edge=0.22, rough=0.6, cav='#050506')
    for i in range(2):
        kit.add(f'crow_{i + 1}', m, crow(r, float(i)), blend=0.004, detail=0.003, wear=0.004, color='#17171b')
    kit.build()
    kit.stock('crow_1', 'crow_2')
    for x, y, z, yaw, s, pk in spots:
        kit.copy(f'crow_{2 if pk else 1}', (x, y, z), (0, 0, yaw), s)


def shroud(r, L=0.42, w=0.13, seed=0):
    """One of the dead, wound head to foot and corded, lying along X on the ground: (linen, cords)."""
    q = random.Random(seed)
    secs = [(-0.5, 0.05, 0.06), (-0.46, 0.09, 0.09), (-0.38, 0.095, 0.092), (-0.31, 0.075, 0.075), (-0.22, 0.135, 0.095), (-0.08, 0.14, 0.1), (0.08, 0.12, 0.088), (0.25, 0.095, 0.078), (0.38, 0.08, 0.07), (0.45, 0.085, 0.092), (0.5, 0.06, 0.07)]
    k = w / 0.14
    li = [PD.limb([(x * L, 0.004 * math.sin(x * 9 + seed), h * k * 0.46) for x, _, h in secs], [(0.03, b * k, h * k) for _, b, h in secs], blend=0.01)]
    wr = []
    for i in range(9):                                  # the winding
        x = (-0.4 + 0.8 * i / 8) * L
        s = 0.022 * (1 if i % 2 else -1)
        e = 0.36 * k * min(float(np.interp((x + d) / L, [q_[0] for q_ in secs], [q_[1] for q_ in secs])) for d in (-0.024, 0, 0.024))
        wr.append(PD.limb([(x - s, -e, 0.2), (x, 0, 0.2), (x + s, e, 0.2)], 0.013, blend=0.005))
    li.append(PD.group(wr, on_surface=0.0, toward=(0, 0, -1), blend=0.005))
    li.append(PD.raise_(PD.ball((0, 0, 0), 2), by=0.003, rough=0.04, blend=0.02))
    li.append(FT.ground(-0.003))
    co = []
    for x in (-0.31, -0.02, 0.3):
        i = min(range(len(secs)), key=lambda j: abs(secs[j][0] - x))
        b, h = secs[i][1] * k, secs[i][2] * k
        co.append(PD.limb([(x * L + 0.004 * math.sin(a * 2), (b / 2 + 0.003) * math.cos(a), h * 0.46 + (h / 2 + 0.003) * math.sin(a)) for a in np.linspace(-0.6, math.pi + 0.6, 11)], 0.012))
    co.append(FT.ground(-0.003))
    return li, co


def mound(r, rx, ry, h, at=(0, 0), yaw=0.0, lump=0.012, n=9, power=1.0):
    """A heap of earth: a low dome with a soft foot, trodden and slumped."""
    x, y = at
    g = [PD.ball((0, 0, 0), (2 * rx * 0.86, 2 * ry * 0.86, 2 * h)), PD.ball((0, 0, -0.004), (2 * rx, 2 * ry, h * 0.55), blend=0.05 * power)]
    for k in range(n):
        a = TAU * k / n + r.uniform(-0.3, 0.3)
        q = r.uniform(0.6, 0.95)
        g.append(PD.ball((rx * q * math.cos(a), ry * q * math.sin(a), 0.0), (rx * r.uniform(0.3, 0.6), ry * r.uniform(0.3, 0.6), h * r.uniform(0.3, 0.7)), blend=0.04 * power))
    g += [PD.raise_(PD.ball((0, 0, 0), 3), by=lump, rough=0.09, blend=0.03), PD.raise_(PD.ball((0, 0, 0), 3), by=lump * 0.35, rough=0.03, blend=0.02)]
    return PD.group(g, at=(x, y, 0), turn=(0, 0, yaw), blend=0.03 * power)
