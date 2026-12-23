"""PROPS. The objective props and the scatter kit (ASSETS.md #20-#23, #32), on the house stage, modelled in Claude 3D
Builds (gb/pd.py, gb/forms_props.py; part files in art/builds/props and art/builds/deco):

  prop_menhir_1..2   a Blight-menhir: a cracked standing stone, the Blight's violet light in its fissures
  prop_nest_1        a Blight-nest: a pod of flesh split with light, rooted in tendrils, bones at its foot
  prop_wagon_1       the escort wagon: a two-wheeled covered cart resting on its shafts
  prop_cache_1       a supply cache: an iron-bound chest, sacks and a keg
  prop_corpse_1..3   a fallen soldier: under a cloak, one arm flung out; shrouded and corded with a shield beside;
                     cloaked, on his face
  deco_*             ground clutter at the tile centre: rocks, bones, a skull, a barrel, a crate, a broken wheel, a
                     stump, a log, planks, reeds, a fern

Man-made things are modelled in metres under a root scaled by FIG (the figures' own scale), so they sit at a
soldier's size and the grit materials' grain is the size it is on the soldiers' kit. The dead man's sword is not
modelled: it is the 2D layer art/weapons keeps, and his hand lies where it did.
"""
import math
import random

import numpy as np
from mathutils import Euler, Matrix, Vector

from gb import forms as FM
from gb import forms_props as FP
from gb import grit as G
from gb import forms_terrain as FT
from gb import kit as K
from gb import mat as M
from gb import pd as PD
from gb import terrain as T
from gb.forms_props import V

FIG = 0.6
TAU = 2.0 * math.pi

VARIANTS = {'prop_menhir_1': dict(kind='menhir', n=1), 'prop_menhir_2': dict(kind='menhir', n=2),
            'prop_nest_1': dict(kind='nest'), 'prop_wagon_1': dict(kind='wagon'), 'prop_cache_1': dict(kind='cache'),
            'prop_corpse_1': dict(kind='corpse', n=1), 'prop_corpse_2': dict(kind='corpse', n=2),
            'prop_corpse_3': dict(kind='corpse', n=3),
            'deco_rock_1': dict(kind='rock', n=1), 'deco_rock_2': dict(kind='rock', n=2),
            'deco_bones_1': dict(kind='bones'), 'deco_skull_1': dict(kind='skull'), 'deco_barrel_1': dict(kind='barrel'),
            'deco_crate_1': dict(kind='crate'), 'deco_wheel_1': dict(kind='wheel'), 'deco_stump_1': dict(kind='stump'),
            'deco_log_1': dict(kind='log'), 'deco_plank_1': dict(kind='plank'), 'deco_reeds_1': dict(kind='reeds'),
            'deco_fern_1': dict(kind='fern'), 'deco_tuft_1': dict(kind='tuft', n=1), 'deco_tuft_2': dict(kind='tuft', n=2),
            'deco_bramble_1': dict(kind='bramble'), 'deco_puddle_1': dict(kind='puddle'), 'deco_blood_1': dict(kind='blood'),
            'deco_ash_1': dict(kind='ash')}


def S(name, family='deco', blend=0.003, detail=0.003, color='#8a8f98'):
    return PD.Sculpt(family, name, blend=blend, detail=detail, color=color)


def _scaled(parts, scale=FIG, turn=0.0, at=(0.0, 0.0)):
    r = T.root('prop')
    T.parent([p for p in parts if p is not None], r)
    r.scale = (scale,) * 3
    r.rotation_euler.z = math.radians(turn)
    r.location = (at[0], at[1], 0.0)
    return r


def _mat4(at, rot):
    return Matrix.Translation(Vector(at)) @ Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()


# ================================================================ grass at a thing's foot
def tufts(rnd, places, size=(0.8, 1.2), mat=None):
    """Tussocks set down at places (x, y): copies of three modelled ones, each turned and sized its own way."""
    mat = mat or FP.sward('foot_grass', root='#1a1c0e', color='#33351b', tip='#625c34', dead='#736440', dead_share=0.35, h=0.17)
    kinds = []
    for k in range(3):
        s = S(f'tuft_{k + 1}', blend=0.001, detail=0.0021, color='#4a4c28')
        s.add(*FP.tuft(random.Random(40 + k), n=(17, 13, 21)[k], h=((0.07, 0.19), (0.05, 0.15), (0.06, 0.23))[k], w=0.0145, base=0.026))
        kinds.append(s)
    out, loaded = [], {}
    for i, (x, y) in enumerate(places):
        k = rnd.randrange(3)
        if k not in loaded:
            loaded[k] = kinds[k].mesh(mat, wear=0.004)
            ob = loaded[k]
        else:
            ob = FP.copy(loaded[k])
        FP.place(ob, (x, y, 0), (0, 0, rnd.uniform(0, 360)), rnd.uniform(*size))
        out.append(ob)
    return out


def around(rnd, n, rx, ry, a0=0.0, a1=360.0, wob=0.15):
    """n places round an oval, unevenly."""
    out = []
    for k in range(n):
        a = math.radians(a0 + (a1 - a0) * (k + rnd.uniform(0.15, 0.85)) / n)
        q = rnd.uniform(1 - wob, 1 + wob)
        out.append((math.cos(a) * rx * q, math.sin(a) * ry * q))
    return out


# ================================================================ Blight-menhir
def _bolt(rnd, pts, w, front, jag=0.02, deep=0.17):
    """A jagged crack through (x, z) points of the stone's face (front(x, z) -> y): short runs, thinning to its end."""
    out, P = [], []
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, z1 - z0) / 0.055))
        for k in range(n):
            u = k / n
            j = jag * rnd.uniform(-1, 1) * (k > 0)
            P.append((x0 + (x1 - x0) * u + j * 0.8, z0 + (z1 - z0) * u + j))
    P.append(pts[-1])
    P = [(x, front(x, z), z) for x, z in P]
    m = len(P) - 1
    for k in range(m):
        a, b = (w * (1.0 - 0.72 * (k + e) / m) for e in (0, 1))
        a, b = a * rnd.uniform(0.75, 1.3), b * rnd.uniform(0.8, 1.2)
        out.append(PD.limb([P[k], P[k + 1]], [(a, deep, a), (b, deep, b)]))
    return out


def _monolith(rnd, secs, planes, nicks, skin=0.032):
    """A standing stone up local Z: (its shapes, its heart: the same stone `skin` smaller all round, alight). secs:
    (z, half-width, half-depth, x); planes: (normal, point) faces sawn off it."""
    big = 2.0
    sq = [(-big, -big), (big, -big), (big, big), (-big, big)]

    def body(t):
        return PD.limb([(x, 0, z) for z, _, _, x in secs], [(2 * (a - t), 2 * (b - t), 0.05) for _, a, b, _ in secs])
    cuts = [(Vector(n).normalized(), Vector(p), 0.005) for n, p in planes]
    zs = [s[0] for s in secs]

    def around_(z):                 # its outline at a height, as the faces left it
        a, b, xc = (float(np.interp(z, zs, [s[i] for s in secs])) for i in (1, 2, 3))
        P = []
        for t in np.linspace(0, TAU, 73)[:-1]:
            q, d = V(xc, 0, z), V(math.cos(t), math.sin(t), 0)
            r = 1.0 / math.sqrt((d.x / a) ** 2 + (d.y / b) ** 2)
            for n, p, _ in cuts:
                f = n.dot(d)
                if f > 1e-3:
                    r = min(r, n.dot(p - q) / f)
            P.append(q + d * max(r, 0.0))
        return P
    chips = []
    for k in range(nicks):          # spalls: the arrises knocked off all the way up, scales fallen from the faces
        z = zs[0] + 0.06 + (zs[-1] - zs[0] - 0.12) * (k + rnd.random()) / nicks
        a = rnd.uniform(0, TAU) if k % 3 == 0 else rnd.uniform(math.pi * 0.85, TAU * 1.1)
        n = V(math.cos(a), math.sin(a), rnd.gauss(0.05, 0.22)).normalized()
        q = max(around_(z), key=lambda p: p.dot(n))
        w, h = rnd.uniform(0.06, 0.13), rnd.uniform(0.05, 0.12)
        chips.append((n, q - n * rnd.uniform(0.006, 0.02), w, h))
    out, core = [body(0.0)], [body(skin)]
    for n, p, bl in cuts:
        t = FP.turn_to(n, rnd.uniform(0, 3))
        out.append(PD.cut(PD.slab(sq, big, on='xy', at=p + n * big / 2, turn=t), blend=bl))
        core.append(PD.cut(PD.slab(sq, big, on='xy', at=p + n * (big / 2 - skin), turn=t), blend=bl))
    for n, p, w, h in chips:
        g = [(-w, -h * 0.6), (-w * 0.2, -h), (w, -h * 0.5), (w * 0.8, h * 0.7), (0.1 * w, h), (-w * 0.9, h * 0.5)]
        out.append(PD.cut(PD.slab(g, 0.2, on='xy', at=p + n * 0.1, turn=FP.turn_to(n, rnd.uniform(0, 6))), blend=0.004))

    def front(x, z):                # where its face is, for what is cut into it
        a, b, xc = (float(np.interp(z, zs, [s[i] for s in secs])) for i in (1, 2, 3))
        y = -b * math.sqrt(max(0.0, 1.0 - ((x - xc) / a) ** 2))
        for n, p, _ in cuts:
            if n.y < -0.08:
                y = max(y, p.y - (n.x * (x - p.x) + n.z * (z - p.z)) / n.y)
        return min(y, 0.0)
    return out, core, front


def _weathered(z, s=1.0):
    """A big stone's surface: broad swells, ledges, pits."""
    b = PD.ball((0, 0, z), (2.0, 2.0, 3.0))
    return [PD.raise_(b, by=0.01 * s, rough=0.13 * s, blend=0.06), PD.raise_(b, by=0.0035 * s, rough=0.034 * s, blend=0.02), PD.raise_(b, by=0.0018, rough=0.014, blend=0.008)]


def menhir(n):
    rnd = random.Random(700 + n)
    st, ht = S(f'menhir_{n}', 'props', blend=0.005, detail=0.0036, color='#4d4a55'), S(f'menhir_heart_{n}', 'props', blend=0.005, detail=0.007, color='#a070e8')
    if n == 1:      # one tall stone, its head broken off aslant
        secs = [(-0.08, 0.215, 0.18, 0.0), (0.12, 0.225, 0.19, 0.0), (0.45, 0.235, 0.185, 0.0), (0.75, 0.205, 0.16, 0.012), (1.05, 0.165, 0.13, 0.03), (1.26, 0.12, 0.1, 0.05)]
        faces = [((-0.12, -1, 0.05), (0, -0.165, 0.4)), ((0.72, -0.7, 0.06), (0.13, -0.13, 0.4)), ((-0.85, -0.55, 0.08), (-0.18, -0.08, 0.5)), ((1, 0.12, 0.02), (0.205, 0, 0.5)), ((-1, 0.2, 0.05), (-0.2, 0, 0.4)),
                 ((0, 1, 0.1), (0, 0.17, 0.6)), ((-0.7, -0.3, 0.6), (0.045, -0.02, 1.07)), ((-0.85, -0.4, 0.34), (-0.12, -0.08, 0.88)), ((0.35, -0.85, 0.25), (0.11, -0.12, 0.98)), ((0.9, -0.2, 0.3), (0.165, 0, 1.0)), ((0.7, 0.1, 0.7), (0.1, 0, 1.2)), ((0.1, -0.95, -0.28), (0.02, -0.176, 0.16))]
        out, core, front = _monolith(rnd, secs, faces, 30)
        bolts = [([(-0.11, 0.73), (-0.16, 0.71), (-0.18, 0.8)], 0.013), ([(0.04, 0.47), (0.1, 0.53), (0.15, 0.62)], 0.015), ([(-0.04, 0.4), (0.01, 0.31), (-0.01, 0.21), (0.05, 0.14)], 0.017), ([(-0.13, 0.0), (-0.08, 0.13), (-0.13, 0.25), (-0.04, 0.4), (0.04, 0.47), (0.0, 0.61), (0.08, 0.74), (0.05, 0.86), (0.09, 0.96)], 0.027), ([(-0.04, 0.4), (-0.13, 0.49), (-0.16, 0.62), (-0.11, 0.73), (-0.14, 0.84)], 0.018),
                 ([(0.04, 0.47), (0.12, 0.42), (0.16, 0.3), (0.13, 0.19), (0.17, 0.08)], 0.02), ([(0.08, 0.74), (0.155, 0.69), (0.19, 0.57), (0.17, 0.48)], 0.016), ([(-0.08, 0.13), (0.03, 0.11), (0.09, 0.03)], 0.019), ([(0.0, 0.61), (-0.055, 0.69), (-0.04, 0.8), (-0.075, 0.9)], 0.013),
                 ([(-0.13, 0.25), (-0.19, 0.2), (-0.2, 0.1)], 0.015), ([(0.05, 0.88), (-0.01, 0.94), (-0.01, 0.98)], 0.013)]
        out += [PD.cut('[' + ', '.join(q for p, w in bolts for q in _bolt(rnd, p, w, front)) + ']', blend=0.003)]
        st.add(PD.group(out + _weathered(0.6), turn=(-2.3, 3.4, 0), blend=0.005))
        ht.add(PD.group(core, turn=(-2.3, 3.4, 0), blend=0.005))
        light_at = (0.0, -0.3, 0.55)
    else:           # split down the middle, the halves leaning apart, light in the cleft
        for sx, lean, top, x0 in ((-1, -12.0, 1.08, -0.15), (1, 15.0, 0.84, 0.15)):
            k = top / 1.08
            secs = [(-0.1, 0.17, 0.18, 0.0), (0.12, 0.18, 0.185, 0.0), (0.45 * k, 0.165, 0.175, 0.0), (0.8 * k, 0.14, 0.145, 0.01 * sx), (top, 0.11, 0.115, 0.02 * sx)]
            faces = [((-sx, -0.12, 0.05), (-sx * 0.095, 0, 0.4)), ((-sx, -0.5, -0.12), (-sx * 0.12, -0.05, 0.2)), ((sx * 0.2, -1, 0.06), (0, -0.15, 0.4)), ((sx, -0.6, 0.05), (sx * 0.12, -0.08, 0.4)), ((sx, 0.2, 0.06), (sx * 0.145, 0, 0.4)), ((0, 1, 0.1), (0, 0.15, 0.5)),
                     ((-sx * 0.55, -0.3, 0.75), (sx * 0.02, 0, 0.98 * k)), ((sx * 0.5, -0.5, 0.6), (sx * 0.09, -0.03, 1.0 * k)), ((-sx * 0.8, -0.35, 0.4), (-sx * 0.07, 0, 0.8 * k))]
            out, core, front = _monolith(rnd, secs, faces, 22)
            q = sx
            bolts = [([(-0.09 * q, 0.02), (-0.03 * q, 0.12), (-0.05 * q, 0.24), (0.03 * q, 0.34), (0.0, 0.48 * k), (0.05 * q, 0.62 * k), (0.03 * q, 0.76 * k), (0.06 * q, 0.92 * k)], 0.025), ([(0.03 * q, 0.34), (0.1 * q, 0.31), (0.12 * q, 0.2), (0.09 * q, 0.1)], 0.018),
                     ([(-0.03 * q, 0.12), (0.05 * q, 0.1), (0.08 * q, 0.02)], 0.017), ([(0.0, 0.48 * k), (-0.06 * q, 0.56 * k), (-0.05 * q, 0.7 * k)], 0.018), ([(0.05 * q, 0.62 * k), (0.11 * q, 0.6 * k), (0.12 * q, 0.5 * k)], 0.014), ([(-0.05 * q, 0.24), (-0.1 * q, 0.31), (-0.09 * q, 0.42 * k)], 0.018)]
            out += [PD.cut('[' + ', '.join(b for p, w in bolts for b in _bolt(rnd, p, w, front, 0.016)) + ']', blend=0.003)]
            kw = dict(at=(x0, 0.01 * (sx + 1), 0.0), turn=(0, lean, 4 * sx), blend=0.005)
            st.add(PD.group(out + _weathered(0.5, 0.85), **kw))
            ht.add(PD.group(core, **kw))
        for _ in range(13):         # what burns between them: a seam of slivers
            y, h = rnd.uniform(-0.13, 0.1), rnd.uniform(0.18, 0.5)
            x = rnd.uniform(-0.016, 0.016)
            ht.add(PD.limb([(x, y, -0.02), (x + rnd.uniform(-0.014, 0.014), y + rnd.uniform(-0.02, 0.02), h * 0.55), (x + rnd.uniform(-0.03, 0.03), y * 0.7, h)], [(0.034, 0.05, 0.04), (0.024, 0.034, 0.04), (0.007, 0.007, 0.02)], blend=0.008))
        light_at = (0.0, -0.22, 0.4)
    spots = []
    for k in range(13):             # shards fallen from it, and the rubble it stands in
        near = k >= 6
        a = rnd.uniform(0, TAU) if not near else rnd.uniform(math.pi * 0.95, TAU * 1.02)
        rr = rnd.uniform(0.3, 0.42) if not near else rnd.uniform(0.17, 0.27)
        s = rnd.uniform(0.045, 0.1) if not near else rnd.uniform(0.04, 0.085)
        p = (math.cos(a) * rr * (1.12 if n == 2 else 1.0), math.sin(a) * rr * (1.1 if not near else 0.9), s * 0.17)
        st.add(FP.rock(rnd, (s * 1.15, s * 0.85, s * 0.72), at=p, yaw=rnd.uniform(0, 3), tilt=rnd.uniform(-20, 20), planes=8, nicks=6, edge=0.003, cracks=0, flat=0.74, chip=0.15))
        spots.append(p)
    st.add(FP.ground())
    ht.add(FP.ground(0.0))
    parts = [st.mesh(T.stone(f'menhir_{n}', color='#5d5966', color2='#33303a', moss=0.0, lichen=0.3, cracks=0.35, seed=80 + n, scale=1.3, mud_h=0.08, soot=0.35, veins=dict(glow=2.2, scale=2.0, width=0.013, z0=0.02, z1=1.2, fade=0.5, spread=0.5)), wear=0.008)]
    h = ht.mesh(M.emissive('menhir_heart', '#8f55ea', 2.0))
    h.visible_shadow = False
    parts.append(h)
    grass = FP.sward('blight_grass', root='#17131a', color='#2b2530', tip='#5a4c58', dead='#4f463c', dead_share=0.3, h=0.17, seed=4)
    tf = tufts(rnd, around(rnd, 8, 0.39, 0.4), size=(0.3, 0.5), mat=grass)
    parts += tf
    parts.append(K.glow('menhir_light', light_at, T.BLIGHT, 1.0, radius=0.05))
    parts.append(K.glow('menhir_light2', (light_at[0] + 0.25, 0.1, light_at[2] + 0.4), T.BLIGHT, 0.5, radius=0.05))
    hz = K.sphere('menhir_bloom', (0.0, 0.0, 0.55), 0.4, M.halo('menhir_bloom', '#a070e8', 0.5, 0.07, falloff=2.4), seg=24, rings=14)
    hz.scale = (0.8, 0.8, 1.3)
    hz.visible_shadow = False
    parts.append(hz)
    return T.parent(parts, T.root('menhir'))


# ================================================================ Blight-nest
def nest(n=1):
    rnd = random.Random(801)
    H, R_ = 0.74, 0.3
    th0 = 0.18                      # where it has split, a little to the right of straight at us
    prof = ((0.0, 0.88), (0.1, 0.97), (0.28, 1.0), (0.46, 0.93), (0.62, 0.72), (0.74, 0.42), (0.8, 0.16))

    def at(a, z, k=1.0):            # a: 0 faces the camera; z up to 0.8
        w = float(np.interp(z, [p[0] for p in prof], [p[1] for p in prof])) * R_ * k
        return (w * math.sin(a) + 0.07 * (z / H) ** 2, -w * math.cos(a), z)
    pod = S('nest_pod', 'props', blend=0.02, detail=0.0036, color='#4a343c')
    pod.add(PD.limb([(0.07 * (z / H) ** 2, 0, z) for z, _ in prof[:-1]], [(2 * R_ * w * 0.96, 2 * R_ * w * 0.96, 0.06) for _, w in prof[:-1]]))
    for k in range(9):              # its lobes: swags of flesh from the crown down into the roots
        a = th0 + TAU * (k + 0.5) / 9 + rnd.uniform(-0.12, 0.12)
        b = a + rnd.uniform(-0.16, 0.16)
        f = rnd.uniform(0.8, 1.2)
        pod.add(PD.limb([at(a, 0.71, 0.75), at(a, 0.56, 0.86), at((a + b) / 2, rnd.uniform(0.28, 0.42), 0.89), at(b, 0.14, 0.92), at(b, 0.02, 1.12)], [0.06, 0.13 * f, 0.18 * f, 0.14, 0.1], blend=0.03))
    # the slit and its lips
    def slit(u, off):               # u 0..1 up it, off: how far to a side (radians)
        z = 0.1 + 0.52 * u
        return th0 + 0.05 * math.sin(u * 5.0) + off * math.sin(math.pi * min(1, max(0, u))) ** 0.75, z
    hole = [at(*slit(u, 0.0), 0.95) for u in np.linspace(0, 1, 8)]
    wid = [0.012, 0.055, 0.092, 0.112, 0.108, 0.085, 0.05, 0.01]
    for sg in (-1, 1):
        lip = [at(*slit(u, sg * 0.3), 1.03) for u in np.linspace(-0.04, 1.04, 9)]
        pod.add(PD.limb(lip, [0.03, 0.055, 0.066, 0.07, 0.068, 0.066, 0.058, 0.045, 0.024], blend=0.022))
    pod.add(PD.cut(PD.limb(hole, [(w * 1.1, 0.34, w * 1.1) for w in wid]), blend=0.014))
    webs = []
    for u, sk in ((0.2, 0.05), (0.33, -0.06), (0.5, 0.08), (0.66, -0.04), (0.8, 0.05)):      # strings of it still holding across
        a, b = at(*slit(u, -0.24), 0.95), at(*slit(u + sk, 0.24), 0.95)
        m_ = [(p + q) / 2 for p, q in zip(a, b)]
        webs.append(PD.limb([a, (m_[0], m_[1] + 0.012, m_[2] - 0.012), b], [0.02, 0.0075, 0.018], blend=0.01))
    pod.add(*webs)
    ridges = []                     # pleats drawn up to the pucker at its crown
    for k in range(24):
        a = TAU * k / 24 + rnd.uniform(-0.07, 0.07)
        z1 = rnd.uniform(0.36, 0.56)
        if abs((a - th0 + math.pi) % TAU - math.pi) < 0.35:
            z1 = 0.66
        ridges.append(PD.limb([at(a, 0.785, 1.0), at(a + 0.03, 0.72, 1.05), at(a + rnd.uniform(-0.1, 0.1), (0.7 + z1) / 2, 1.04), at(a + rnd.uniform(-0.18, 0.18), z1, 1.02)], [0.014, 0.026, 0.024, 0.006], blend=0.01))
    pod.add(PD.group(ridges, on_surface=0.0))
    c = at(0, 0.79, 0.0)
    pod.add(PD.limb([(c[0] + 0.052 * math.cos(q), 0.052 * math.sin(q), 0.745 + 0.008 * math.sin(3 * q)) for q in np.linspace(0, TAU, 12)], 0.034, blend=0.012), PD.cut(PD.ball((c[0], 0, 0.77), (0.06, 0.06, 0.1)), blend=0.012))
    veins = []                      # veins standing in the skin, running from the split
    for k in range(17):
        sg = 1 if k % 2 else -1
        u = 0.08 + 0.84 * (k + 0.5) / 17
        a, z = slit(u, sg * 0.42)
        pts = [at(a, z, 1.03)]
        for j in range(4):
            a += sg * rnd.uniform(0.14, 0.32)
            z = min(0.68, max(0.03, z + rnd.uniform(-0.075, 0.06)))
            pts.append(at(a, z, 1.04))
        veins.append(PD.limb(pts, [0.017, 0.015, 0.0125, 0.01, 0.005], blend=0.007))
        q = pts[2]
        a2, z2 = math.atan2(q[0], -q[1]), q[2]
        veins.append(PD.limb([q, at(a2 + sg * 0.12, min(0.7, max(0.03, z2 + rnd.choice((-1, 1)) * 0.07)), 1.04), at(a2 + sg * 0.3, min(0.7, max(0.03, z2 + rnd.choice((-1, 1)) * 0.12)), 1.04)], [0.012, 0.01, 0.005], blend=0.006))
    pod.add(PD.group(veins, on_surface=0.0))
    for _ in range(16):             # blebs
        a, z = rnd.uniform(-1.6, 1.8), rnd.uniform(0.06, 0.62)
        if abs(a - th0) > 0.42:
            pod.add(PD.ball(at(a, z, 1.04), rnd.uniform(0.02, 0.048), blend=0.012, on_surface=-0.004))
    big = PD.ball((0, 0, 0.35), (1.0, 1.0, 1.2))
    pod.add(PD.raise_(big, by=0.014, rough=0.13, blend=0.06), PD.raise_(big, by=0.004, rough=0.045, blend=0.025), PD.raise_(big, by=0.0011, rough=0.014, blend=0.008), FP.ground())
    src = (R_ * 0.8 * math.sin(th0), -R_ * 0.8 * math.cos(th0), H * 0.45)
    fl = T.flesh('nest_flesh', src, reach=0.4, glow=3.0, color='#57404a', seed=90)
    # tendrils: rooting it, two of them reared up and feeling at the air
    tn = S('nest_tendrils', 'props', blend=0.012, detail=0.0034, color='#4a343c')
    for j in range(11):
        a = TAU * j / 11 + rnd.uniform(-0.2, 0.2)
        L = rnd.uniform(0.2, 0.36) * (0.72 if math.sin(a) > 0.5 else 0.72 if math.sin(a) < -0.6 else 1.0)
        w = rnd.uniform(0.075, 0.1)
        f, ph = rnd.uniform(3.0, 6.0), rnd.uniform(0, 3)
        rear = {5: 0.2, 10: 0.13}.get(j, 0.0)
        s_ = np.linspace(0.0, 1.0, 9)
        rr, aa = R_ * 0.72 + L * s_, a + 0.5 * np.sin(s_ * f + ph) * s_
        pts = [(math.cos(q) * r, math.sin(q) * r * 1.1, 0.08 * (1 - s) ** 2 + 0.018 + 0.016 * math.sin(s * 9) ** 2 * (1 - s) + rear * s ** 1.6) for q, r, s in zip(aa, rr, s_)]
        ds = [w * (1.0 - 0.86 * s) * (1.0 + 0.1 * math.sin(s * 26)) for s in s_]
        tn.add(PD.limb(pts, ds, blend=0.02))
        for s in np.linspace(0.12, 0.86, 9):        # rings and suckers down it
            p = [float(np.interp(s, s_, [q[i] for q in pts])) for i in range(3)]
            d = float(np.interp(s, s_, ds))
            tn.add(PD.ball((p[0] + d * 0.12 * math.sin(s * 40), p[1], p[2] + d * 0.22), (d * 0.82, d * 0.82, d * 0.78), blend=0.004))
        k = 4
        q = Vector(pts[k])          # each forks
        d_ = (Vector(pts[k + 1]) - q).normalized()
        o = V(-d_.y, d_.x, 0) * rnd.choice((-1, 1))
        tn.add(PD.limb([q, q + d_ * 0.05 + o * 0.035, q + d_ * 0.09 + o * 0.1 + V(0, 0, -q.z * 0.5)], [ds[k] * 0.62, ds[k] * 0.42, 0.007], blend=0.012))
    tn.add(PD.raise_(big, by=0.0025, rough=0.018, blend=0.01), FP.ground())
    # young pods at its foot, two of them already opening
    yg = S('nest_young', 'props', blend=0.01, detail=0.0032, color='#4a343c')
    core = S('nest_core', 'props', blend=0.01, detail=0.006, color='#a070e8')
    core.add(PD.limb([at(th0, z, 0.52) for z in (0.12, 0.25, 0.38, 0.5, 0.6)], [(0.06, 0.1, 0.1), (0.15, 0.14, 0.14), (0.17, 0.15, 0.15), (0.12, 0.12, 0.12), (0.04, 0.06, 0.08)]))
    for _ in range(9):
        a, z = slit(rnd.uniform(0.15, 0.85), rnd.uniform(-0.1, 0.1))
        core.add(PD.ball(at(a, z, 0.72), rnd.uniform(0.03, 0.055), blend=0.012))
    for x, y, s, face in ((-0.3, -0.22, 0.1, -0.25), (0.33, -0.12, 0.08, 0.2), (0.22, 0.26, 0.11, None), (-0.4, 0.06, 0.06, None), (0.4, 0.02, 0.05, None)):
        g = [PD.limb([(0, 0, -0.1 * s), (0, 0, 0.6 * s), (0, 0, 1.3 * s), (0.1 * s, 0, 1.95 * s)], [(1.5 * s,) * 2 + (0.5 * s,), (2 * s,) * 2 + (0.6 * s,), (1.72 * s,) * 2 + (0.6 * s,), (0.5 * s,) * 2 + (0.3 * s,)], blend=0.01)]
        rd = []
        for k in range(11):
            q = TAU * k / 11 + rnd.uniform(-0.1, 0.1)
            rd.append(PD.limb([(0.1 * s + 0.12 * s * math.cos(q), 0.12 * s * math.sin(q), 2.1 * s), (0.8 * s * math.cos(q), 0.8 * s * math.sin(q), 1.6 * s), (1.08 * s * math.cos(q + 0.1), 1.08 * s * math.sin(q + 0.1), 0.8 * s), (0.9 * s * math.cos(q + 0.1), 0.9 * s * math.sin(q + 0.1), 0.05 * s)], [0.1 * s, 0.24 * s, 0.22 * s, 0.06 * s], blend=0.008))
        g.append(PD.group(rd, on_surface=0.0))
        g.append(PD.ball((0.1 * s, 0, 2.05 * s), (0.34 * s, 0.34 * s, 0.3 * s), blend=0.01))
        if face is not None:
            g += [PD.limb([(sg * 0.12 * s, -0.7 * s, 0.35 * s), (sg * 0.36 * s, -1.0 * s, 0.9 * s), (sg * 0.12 * s, -0.8 * s, 1.55 * s)], [0.16 * s, 0.26 * s, 0.16 * s], blend=0.01) for sg in (-1, 1)]
            g.append(PD.cut(PD.limb([(0, -1.0 * s, 0.35 * s), (0, -1.0 * s, 0.95 * s), (0, -0.9 * s, 1.6 * s)], [(0.03 * s, 0.9 * s, 0.04 * s), (0.36 * s, 0.9 * s, 0.4 * s), (0.03 * s, 0.9 * s, 0.04 * s)]), blend=0.006))
            core.add(PD.group([PD.ball((0, -0.42 * s, 0.95 * s), (0.62 * s, 0.6 * s, 1.0 * s))], at=(x, y, 0), turn=(0, 0, math.degrees(face))))
        yg.add(PD.group(g, at=(x, y, 0), turn=(rnd.uniform(-5, 5), rnd.uniform(-7, 7), math.degrees(face or rnd.uniform(-1, 1))), blend=0.008))
    yg.add(PD.raise_(big, by=0.0025, rough=0.018, blend=0.01), FP.ground())
    cm = M.emissive('nest_core', '#8f55ea', 1.7)
    cr = core.mesh(cm)
    cr.visible_shadow = False
    parts = [pod.mesh(fl, wear=0.009), tn.mesh(fl, wear=0.008), yg.mesh(fl, wear=0.007), cr]
    # bones at its foot (metres)
    bn, dk = S('nest_bones', 'props', detail=0.0028, color='#bdb39a'), S('nest_sockets', 'props', detail=0.005, color='#0b0908')
    sk, sd = FP.skull(rnd)
    ht = dict(at=(-0.2, -0.57, 0.0), turn=(-28, -6, math.degrees(0.5)))
    bn.add(PD.group([sk], **ht), FP.long_bone((0.12, -0.6, 0.024), (0.5, -0.5, 0.024), 0.021, spin=1.0), FP.long_bone((0.44, -0.36, 0.05), (0.63, -0.62, 0.022), 0.018, snapped=True, spin=3.0),
           FP.long_bone((-0.62, -0.3, 0.022), (-0.42, -0.52, 0.05), 0.019, spin=2.0))
    for j in range(5):              # a few ribs still in their row, and the bones they hung from
        bn.add(FP.rib(rnd, 0.1 - 0.004 * j, 0.13, 0.017, (0.92, 0.8, 0.95, 0.6, 0.85)[j], at=(0.29 + 0.05 * j, -0.74, 0.0), turn=(0, 0, 82 + rnd.uniform(-5, 5)), blend=0.002),
               FP.vertebra(1.1, at=(0.29 + 0.05 * j, -0.635, 0.012), turn=(0, 0, 90 + rnd.uniform(-8, 8))))
    bn.add(FP.ground())
    dk.add(PD.group([sd], **ht))
    for o in (bn.mesh(T.bone('nest_bone', seed=3), wear=0.005), dk.mesh(G.flat('socket', '#0b0908'))):
        o.scale = (FIG,) * 3
        parts.append(o)
    parts.append(K.glow('nest_light', (src[0] * 1.6, src[1] * 1.6, src[2]), T.BLIGHT, 0.8, radius=0.05))
    hz = K.sphere('nest_bloom', (src[0] * 0.9, src[1] * 0.9, src[2]), 0.3, M.halo('nest_bloom', '#a070e8', 0.5, 0.08, falloff=2.4), seg=24, rings=14)
    hz.scale = (0.8, 0.8, 1.3)
    hz.visible_shadow = False
    parts.append(hz)
    r = T.parent(parts, T.root('nest'))
    r.location.y = 0.04
    return r


# ================================================================ the escort wagon
def wagon(n=1):
    rnd = random.Random(901)
    wood = dict(color='#5a4632', mud=1.2, mud_h=0.16, wear=0.6, tone=0.32)
    mx, my, mz = FP.lumber('wagon_x', seed=5, axis='x', **wood), FP.lumber('wagon_y', seed=6, axis='y', **wood), FP.lumber('wagon_z', seed=7, axis='z', **wood)
    iron = G.steel('wagon_iron', color='#57534d', rust=1.2, blood=0.0, seed=7, edge=0.6, scratch=0.5, dirt=0.7)
    Rw, z0 = 0.55, 0.72
    parts = []
    # ---- the wheels: one, set twice
    rim, sp, ir = FP.wheel(rnd, Rw, 10, 5)
    a, b, c = S('wagon_rim', 'props', blend=0.002, detail=0.004), S('wagon_spokes', 'props', blend=0.002, detail=0.004), S('wagon_tyre', 'props', blend=0.0015, detail=0.0036, color='#45423e')
    a.add(*rim)
    b.add(*sp)
    c.add(*ir)
    ww = dict(color='#4d3c2b', mud=1.5, mud_h=0.22, wear=0.5, tone=0.25)
    w1 = [a.mesh(FP.lumber('wagon_rim', seed=34, axis='rim', **ww)), b.mesh(FP.lumber('wagon_spoke', seed=37, axis='spoke', **ww)), c.mesh(G.steel('wagon_tyre', color='#55514b', rust=1.4, blood=0.0, seed=8, edge=0.4, dirt=0.8))]
    w2 = [FP.copy(o) for o in w1]
    for obs, sy, q in ((w1, -1, 11.0), (w2, 1, 40.0)):
        for o in obs:
            FP.place(o, (0, sy * 0.64, Rw + 0.016), (0, q, 0))
    parts += w1 + w2
    # ---- the body: boards by the way they run
    bx, by, bz, nl = (S(f'wagon_{k}', 'props', blend=0.002, detail=0.0042) for k in ('sides', 'ends', 'posts', 'nails'))
    pins, dirs = [], []
    for k in range(5):
        bx.add(FP.board(rnd, 1.52, 0.19, 0.045, ends=(0.03, 0.03), splits=2, grain=2, knots=1, at=(rnd.uniform(-0.015, 0.015), -0.4 + 0.2 * k, z0)))
    for sy in (-1, 1):
        for k in range(3):
            y = sy * (0.5 + rnd.uniform(-0.004, 0.004))
            bx.add(FP.board(rnd, 1.53, 0.13, 0.034, ends=(0.03, 0.03), splits=3 if sy < 0 else 1, grain=3 if sy < 0 else 1, knots=2, bites=2, at=(rnd.uniform(-0.012, 0.012), y, z0 + 0.1 + 0.142 * k), turn=(90 + rnd.uniform(-2, 2), 0, 0)))
            for x in (-0.72, -0.24, 0.24, 0.72):
                for e in (-0.03, 0.03):
                    pins.append((x + rnd.uniform(-0.008, 0.008), sy * 0.575, z0 + 0.1 + 0.142 * k + e))
                    dirs.append((0, sy, 0))
        for x in (-0.72, -0.24, 0.24, 0.72):
            bz.add(FP.board(rnd, 0.56, 0.066, 0.05, ends=(0.008, 0.012), splits=1, grain=1, knots=0, at=(x, sy * 0.546, z0 + 0.21), turn=(90, -90, 0)))
    for k in range(3):
        by.add(FP.board(rnd, 0.97, 0.13, 0.034, splits=1, grain=1, at=(0.752, 0, z0 + 0.1 + 0.142 * k), turn=(90, 0, 90)))
    for k in range(2):              # the tailboard, low
        by.add(FP.board(rnd, 0.97, 0.1, 0.036, splits=2, grain=2, at=(-0.757, 0, z0 + 0.085 + 0.108 * k), turn=(90 + rnd.uniform(-2, 2), 0, 90)))
        for y in (-0.44, -0.4, 0.4, 0.44):
            pins.append((-0.779, y, z0 + 0.085 + 0.108 * k + rnd.uniform(-0.01, 0.01)))
            dirs.append((-1, 0, 0))
    by.add(PD.group([PD.slab([(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)], 1.24, on='xz', corner=0.012), PD.raise_(PD.ball((0, 0, 0), 3), by=0.003, rough=0.03, blend=0.02)], at=(0, 0, Rw + 0.016)))      # the axle tree
    for y in (-0.4, 0.4):
        bx.add(FP.board(rnd, 0.34, 0.09, 0.12, splits=1, grain=0, at=(0, y, z0 - 0.075), turn=(0, 0, 0)))
        bx.add(FP.board(rnd, 1.4, 0.07, 0.06, splits=1, grain=1, at=(0, y, z0 - 0.052)))
    # ---- the shafts, resting on the ground, and their bar
    sf = S('wagon_shafts', 'props', blend=0.004, detail=0.0042)
    for sy in (-1, 1):
        P = [(0.25, sy * 0.42, z0 - 0.05), (0.78, sy * 0.4, z0 - 0.06), (1.15, sy * 0.36, 0.34), (1.45, sy * 0.33, 0.04)]
        sf.add(PD.group([PD.limb(P, [(0.07, 0.074, 0.074), (0.07, 0.078, 0.078), (0.066, 0.07, 0.07), (0.05, 0.056, 0.056)]), PD.ball((0.95, sy * 0.38, 0.52), 0.088, blend=0.02), PD.ball((1.27, sy * 0.345, 0.2), 0.068, blend=0.02)]
                        + [PD.raise_(PD.limb([(p[0], p[1] - 0.04 + 0.02 * k, p[2] + 0.03) for p in P], 0.008), by=-0.003, blend=0.004) for k in range(3)] + [PD.raise_(PD.ball((1, 0, 0.4), 3), by=0.003, rough=0.03, blend=0.02)]))
    sf.add(PD.limb([(1.19, -0.45, 0.31), (1.2, 0, 0.3), (1.2, 0.45, 0.31)], [0.05, 0.055, 0.05]), FP.ground())
    # ---- iron: straps down the posts, bolts, the tail's chains, staples for the cover's ties
    fe = S('wagon_iron', 'props', blend=0.0015, detail=0.0034, color='#4a4743')
    fe.add(*FP.nails(pins, dirs, d=0.02))
    for sy in (-1, 1):
        for x in (-0.72, 0.72):
            fe.add(PD.slab([(-0.028, -0.09), (0.028, -0.09), (0.028, 0.045), (-0.028, 0.045)], 0.012, on='xz', at=(x, sy * 0.578, z0), round=0.004, corner=0.004), PD.limb([(x - sy * 0, sy * 0.56, z0 + 0.36), (x, sy * 0.585, z0 + 0.38), (x, sy * 0.56, z0 + 0.4)], 0.014))
            fe.add(*FP.nails([(x, sy * 0.586, z0 - 0.065), (x, sy * 0.586, z0 + 0.02)], (0, sy, 0), d=0.026))
        q = [V(-0.78, sy * 0.455, z0 + 0.235), V(-0.8, sy * 0.475, z0 + 0.12), V(-0.775, sy * 0.5, z0 + 0.03)]        # a chain at each corner of the tail
        L = FP.smooth_path(q, 0.026)
        for i, p in enumerate(L):
            g = [(0.012 * math.cos(t), 0, 0.019 * math.sin(t)) for t in np.linspace(0, TAU, 9)]
            fe.add(PD.limb(g, 0.0075, at=tuple(p), turn=(0, 0, 90 * (i % 2) + 30), blend=0.0006))
    parts += [bx.mesh(mx), by.mesh(my), bz.mesh(mz), sf.mesh(mx), fe.mesh(iron, wear=0.005)]

    # ---- the tilt: canvas over four hoops, sagging between them, laced down along its hems
    ties = (-0.66, -0.33, 0.0, 0.33, 0.66)
    HY, HZ = 0.6, 0.68

    def skin_(x, v, lift=0.0):
        """The canvas at x along the wagon and v round it: 0 at the near eave, pi at the far one, past them the skirts."""
        s_, c_ = math.sin(v), math.cos(v)
        bay = math.sin(math.pi * (x + 0.8) / (1.6 / 3.0)) ** 2 if abs(x) < 0.8 else 0.0
        over = max(0.0, s_)
        fall = 0.055 * bay * over ** 0.7 * (1.0 + 0.3 * math.sin(x * 7 + v * 2))
        side = 1.0 - over ** 2
        pl = 0.015 * math.cos(TAU * x / 0.17 + 1.6 * math.sin(v * 2.0) + 0.9 * math.sin(x * 9)) * side ** 1.1 + 0.007 * math.sin(TAU * x / 0.31 + v * 3.0)
        strain = 0.016 * math.sin(TAU * (x * 1.3 + v * 0.55)) * bay * over        # slack drawn aslant across each bay
        r = 1.0
        y = -HY * c_ if s_ >= 0 else -(HY + 0.028 * min(1.0, -s_ * 3.5)) * (1.0 if c_ > 0 else -1.0)
        z = z0 + 0.45 + (HZ * over ** 0.8 if s_ >= 0 else HZ * s_ * 1.05)
        n_ = Vector((0, -c_ / HY, max(s_, 0.0) / HZ + 1e-4)).normalized()
        return V(x, y, z) * r + n_ * (lift + pl + strain - fall)

    def cloth_(sc, x0, x1, v0, v1, w=0.027, lift=0.0, rag=0.03, hem=True, thick=0.013, m=17, sd=0):
        r2 = random.Random(sd)
        k = max(2, int(round((x1 - x0) / w)))
        rg = [r2.random() for _ in range(k + 4)]
        for i in range(k + 1):
            x = x0 + (x1 - x0) * i / k
            sw = 0.35 * (rg[i] + rg[i + 1] + rg[i + 2]) / 3 * 3 * rag + rag * 0.5 * r2.random()
            up = 0.07 * max(0.0, 1.0 - min(abs(x - t) for t in ties) / 0.1) if hem else 0.0         # drawn up at each tie
            vv = np.linspace(v0 + sw + up, v1 - sw - up, m)
            sc.add(PD.limb([skin_(x, v, lift) for v in vv], [(w * 2.5, thick * 1.5, thick * 1.5)] * m, blend=0.014))
    canvas = G.cloth('wagon_tilt', color='#7a7059', blood=0.0, mud=0.9, grime=0.8, seed=8)
    for i, (x0, x1) in enumerate(((-0.84, -0.25), (-0.28, 0.28), (0.25, 0.84))):      # three widths of it, lapped and sewn at the hoops
        cv = S(f'wagon_tilt_{i + 1}', 'props', blend=0.012, detail=0.0056, color='#8d8369')
        cloth_(cv, x0, x1, -0.33, math.pi + 0.33, w=0.021, lift=0.006 * (i % 2), sd=3 + i)
        for x in ((-0.845,), (), (0.845,))[i]:      # a rope sewn into each end
            cv.add(PD.limb([skin_(x, v, 0.002) for v in np.linspace(-0.2, math.pi + 0.2, 15)], 0.026, blend=0.008))
        if i == 2:                  # a rent
            cv.add(PD.cut(PD.limb([skin_(0.44, 1.02), skin_(0.49, 1.12), skin_(0.55, 1.26)], [(0.006, 0.12, 0.12), (0.036, 0.12, 0.12), (0.006, 0.12, 0.12)]), blend=0.002))
        parts.append(cv.mesh(canvas, wear=0.01))
    pt = S('wagon_patches', 'props', blend=0.004, detail=0.0045, color='#6b634f')
    sr = S('wagon_stitches', 'props', blend=0.001, detail=0.003, color='#c0b394')
    for i, (x0, x1, v0, v1) in enumerate(((0.02, 0.2, 0.62, 0.98), (-0.62, -0.46, 0.35, 0.6), (0.3, 0.44, 0.22, 0.42))):
        cloth_(pt, x0, x1, v0, v1, w=0.024, lift=0.0125, rag=0.012, hem=False, thick=0.011, m=6, sd=20 + i)
        for u in np.linspace(0.06, 0.94, 7):
            for v in (v0 + 0.01, v1 - 0.01):
                x = x0 + (x1 - x0) * u
                sr.add(PD.limb([skin_(x - 0.004, v - 0.028, 0.012), skin_(x, v, 0.022), skin_(x + 0.004, v + 0.028, 0.012)], 0.007))
            for x in (x0, x1):
                v = v0 + (v1 - v0) * u
                sr.add(PD.limb([skin_(x - 0.017, v, 0.012), skin_(x, v + 0.006, 0.022), skin_(x + 0.017, v, 0.012)], 0.007))
    parts += [pt.mesh(G.cloth('wagon_patch', color='#66604c', blood=0.0, mud=0.6, grime=0.9, seed=18)), sr.mesh(G.cloth('wagon_thread', color='#b5a98a', blood=0.0, mud=0.3, grime=0.6, seed=19))]
    hp = S('wagon_hoops', 'props', blend=0.003, detail=0.0042)
    for x in (-0.8, -0.265, 0.265, 0.8):
        hp.add(PD.limb([(x, -0.572 * math.cos(v), z0 + 0.45 + (0.64 * max(0, math.sin(v)) ** 0.8 if math.sin(v) >= 0 else 0.6 * math.sin(v))) for v in np.linspace(-0.3, math.pi + 0.3, 15)], (0.042, 0.03, 0.03)))
    hp.add(PD.limb([(-0.86, 0.0, z0 + 1.045), (0, 0, z0 + 1.02), (0.85, 0, z0 + 1.045)], 0.034))        # the ridge pole
    parts.append(hp.mesh(mx))
    rp = S('wagon_ropes', 'props', blend=0.0012, detail=0.003, color='#8a7a5a')
    for t in ties:                  # each tie: from the hem down to its staple and round
        p = skin_(t, -0.21, 0.012)
        q = V(t + 0.02, -0.592, z0 + 0.05)
        rp.add(*FP.rope([p, (p + q) / 2 + V(0.006, -0.012, 0), q], 0.0095), PD.ball(p, 0.03, blend=0.004), PD.ball(q, 0.032, blend=0.004))
        rp.add(*FP.rope([q, q + V(0.02, -0.014, -0.05), q + V(0.012, 0.0, -0.12)], 0.008))
    rp.add(*FP.rope([skin_(-0.86, v, 0.012) for v in np.linspace(-0.12, math.pi + 0.12, 14)], 0.012))
    for sy in (-1, 1):              # the bar's lashings
        rp.add(*[s_ for k in range(3) for s_ in FP.rope([(1.195 + 0.022 * (k - 1) + 0.04 * math.cos(q) * 0.5, sy * 0.36 + 0.052 * math.sin(q), 0.31 + 0.052 * math.cos(q)) for q in np.linspace(0, TAU, 9)], 0.0085)])
    # ---- the load: sacks and a keg in the tail, a bucket under it
    ld, lc = S('wagon_sacks', 'props', blend=0.006, detail=0.0045, color='#75684f'), rp
    for (x, y, rx, ry, h, yaw) in ((-0.55, -0.22, 0.2, 0.19, 0.44, 23), (-0.47, 0.2, 0.22, 0.2, 0.48, 80), (-0.12, 0.0, 0.23, 0.22, 0.52, 115)):
        a_, b_ = FP.sack(rnd, rx, ry, h)
        kw = dict(at=(x, y, z0 + 0.02), turn=(rnd.uniform(-5, 5), rnd.uniform(-8, 4), yaw))
        ld.add(PD.group([a_], **kw))
        lc.add(PD.group([b_], blend=0.0012, **kw))
    parts += [ld.mesh(G.cloth('sack', color='#7d7058', blood=0.0, mud=0.6, grime=0.8, seed=9), wear=0.008), rp.mesh(G.cloth('hemp', color='#7d6d4c', blood=0.0, mud=0.8, grime=0.8, seed=61), wear=0.004)]
    bk = S('wagon_bucket', 'props', blend=0.0015, detail=0.003)
    bi = S('wagon_bucket_iron', 'props', blend=0.0015, detail=0.0034, color='#4a4743')
    at_ = (-0.62, -0.26, z0 - 0.36)
    g = [PD.group([PD.limb([(0, -0.095, 0), (0, -0.122, 0.2 + rnd.uniform(-0.004, 0.004))], [(0.062, 0.018, 0.012), (0.078, 0.018, 0.012)])], turn=(0, 0, 36.0 * k), blend=0.001) for k in range(10)]
    bk.add(PD.group(g + [PD.ball((0, 0, 0.012), (0.19, 0.19, 0.03))], at=at_, turn=(4, 6, 0), blend=0.001))
    bi.add(PD.group([FM.ring(0.045, 0.111, 0.111, 0.018, 0.009), FM.ring(0.165, 0.127, 0.127, 0.018, 0.009), PD.limb([(-0.125, 0, 0.19), (-0.1, 0, 0.29), (0, 0, 0.34), (0.1, 0, 0.29), (0.125, 0, 0.19)], 0.011)], at=at_, turn=(4, 6, 0), blend=0.001))
    parts += [bk.mesh(mz), bi.mesh(iron, wear=0.005)]
    return _scaled(parts, 0.52, turn=14.0, at=(-0.15, -0.02))


# ================================================================ a supply cache
def cache(n=1):
    rnd = random.Random(1001)
    wood = dict(color='#5e4730', mud=1.0, mud_h=0.06, wear=0.4, tone=0.3)
    mx, my = FP.lumber('chest_x', seed=11, axis='x', **wood), FP.lumber('chest_y', seed=12, axis='y', **wood)
    iron = G.steel('chest_iron', color='#5a5650', rust=1.0, blood=0.0, seed=12, edge=0.8, scratch=0.6, dirt=0.6)
    brass = G.brass('chest_brass', color='#7d6633', tarnish=0.9, blood=0.0, seed=13)
    W, D, Hh = 0.84, 0.52, 0.4
    cx, cy, fe, nl, dk = S('chest_x', 'props', blend=0.002, detail=0.0028), S('chest_y', 'props', blend=0.002, detail=0.0028), S('chest_iron', 'props', blend=0.002, detail=0.0026, color='#4a4743'), S('chest_nails', 'props', blend=0.0006, detail=0.002), S('chest_dark', 'props', detail=0.007, color='#0d0b09')
    h = Hh / 3
    for k in range(3):
        for sy in (-1, 1):
            cx.add(FP.board(rnd, W, h - 0.005, 0.034, ends=(0.003, 0.003), splits=2, grain=3, knots=1, bites=1, at=(0, sy * D / 2, 0.02 + h * (k + 0.5)), turn=(90, 0, 0)))
        for sx in (-1, 1):
            cy.add(FP.board(rnd, D - 0.04, h - 0.005, 0.034, ends=(0.002, 0.002), splits=1, grain=2, knots=1, at=(sx * W / 2, 0, 0.02 + h * (k + 0.5)), turn=(90, 0, 90)))
    for x in (-0.32, 0.32):         # runners under it
        cy.add(FP.board(rnd, D + 0.05, 0.075, 0.034, splits=1, grain=1, knots=0, at=(x, 0, 0.013), turn=(0, 0, 90)))
    nst, zl = 7, Hh + 0.032
    for k in range(nst):            # the lid, a barrel top of staves
        am = math.pi * (k + 0.5) / nst
        y, z = -(D / 2 - 0.004) * math.cos(am), zl + 0.185 * math.sin(am)
        t = math.degrees(math.atan2(0.185 * math.cos(am), (D / 2) * math.sin(am)))
        wd = math.pi * math.hypot((D / 2) * math.sin(am), 0.185 * math.cos(am)) / nst
        cx.add(FP.board(rnd, W + 0.024, wd - 0.003, 0.032, ends=(0.005, 0.005), splits=2, grain=2, knots=k % 2, bites=1, at=(0, y, z), turn=(t, 0, 0)))
    ell = [(-(D / 2 - 0.02) * math.cos(q), zl - 0.012 + 0.178 * math.sin(q)) for q in np.linspace(0, math.pi, 15)]
    for sx in (-1, 1):              # its ends
        cy.add(PD.group([PD.slab(ell, 0.03, on='yz', at=(sx * (W / 2 - 0.006), 0, 0), round=0.006)] + [PD.raise_(PD.limb([(sx * W / 2, -0.26, z), (sx * W / 2, 0, z + 0.004), (sx * W / 2, 0.26, z)], (0.08, 0.007, 0.007)), by=-0.0035, blend=0.003) for z in (zl + 0.055, zl + 0.115)]))
    dk.add(PD.slab([(-W / 2 + 0.02, -D / 2 + 0.02), (W / 2 - 0.02, -D / 2 + 0.02), (W / 2 - 0.02, D / 2 - 0.02), (-W / 2 + 0.02, D / 2 - 0.02)], Hh + 0.03, on='xy', at=(0, 0, 0.02 + (Hh + 0.03) / 2)))
    dk.add(PD.limb([(-W / 2 + 0.02, 0, zl), (W / 2 - 0.02, 0, zl)], (0.02, D - 0.05, 0.34)))
    pins, dirs = [], []
    for x in (-0.3, 0.0, 0.3):      # iron bands up the front, over the lid and down the back
        yy = D / 2 + 0.0215
        fe.add(PD.limb([(x, -yy, 0.03), (x, -yy, 0.2), (x, -yy, Hh + 0.006)], (0.062, 0.012, 0.014)), PD.limb([(x, yy, 0.03), (x, yy, Hh)], (0.062, 0.012, 0.014)))
        arc = [(x, -(D / 2 + 0.017) * math.cos(q), zl - 0.004 + 0.206 * math.sin(q)) for q in np.linspace(-0.02, math.pi + 0.02, 15)]
        fe.add(PD.limb(arc, (0.062, 0.0125, 0.0125)))
        for z in (0.06, 0.15, 0.24, 0.33):
            pins.append((x + rnd.uniform(-0.006, 0.006), -yy - 0.006, z))
            dirs.append((0, -1, 0))
        for q in np.linspace(0.25, 2.6, 7):
            pins.append((x + rnd.uniform(-0.006, 0.006), -(D / 2 + 0.024) * math.cos(q), zl - 0.004 + 0.213 * math.sin(q)))
            dirs.append((0, -math.cos(q), math.sin(q) * 1.3))
    for sx in (-1, 1):              # the corners shod
        for sy in (-1, 1):
            X, Y = sx * (W / 2 + 0.017), sy * (D / 2 + 0.017)
            for z0_, z1_ in ((0.02, 0.12), (Hh - 0.08, Hh + 0.018)):
                zc = (z0_ + z1_) / 2
                fe.add(PD.slab([(-0.045, -(z1_ - z0_) / 2), (0.045, -(z1_ - z0_) / 2), (0.045, (z1_ - z0_) / 2), (-0.045, (z1_ - z0_) / 2)], 0.01, on='xz', at=(X - sx * 0.045, Y, zc), round=0.004, corner=0.005),
                       PD.slab([(-0.045, -(z1_ - z0_) / 2), (0.045, -(z1_ - z0_) / 2), (0.045, (z1_ - z0_) / 2), (-0.045, (z1_ - z0_) / 2)], 0.01, on='xz', at=(X, Y - sy * 0.045, zc), turn=(0, 0, 90), round=0.004, corner=0.005))
                if sy < 0:
                    pins += [(X - sx * 0.068, Y - 0.006, zc + e) for e in (-0.028, 0.028)]
                    dirs += [(0, -1, 0)] * 2
                if sx < 0:
                    pins += [(X - 0.006, Y - sy * 0.068, zc + e) for e in (-0.028, 0.028)]
                    dirs += [(-1, 0, 0)] * 2
        X = sx * (W / 2 + 0.022)    # a drop handle
        fe.add(PD.ball((X, -0.075, 0.27), (0.02, 0.032, 0.032)), PD.ball((X, 0.075, 0.27), (0.02, 0.032, 0.032)), PD.limb([(X + sx * 0.008, -0.075, 0.27), (X + sx * 0.016, -0.07, 0.215), (X + sx * 0.018, 0, 0.195), (X + sx * 0.016, 0.07, 0.215), (X + sx * 0.008, 0.075, 0.27)], [0.013, 0.014, 0.017, 0.014, 0.013]))
    nl.add(*FP.nails(pins, dirs, d=0.02))
    lk = S('chest_lock', 'props', blend=0.0015, detail=0.002, color='#6f5a2d')
    Y = -D / 2 - 0.032
    lk.add(PD.group([PD.slab([(-0.058, -0.075), (0.0, -0.09), (0.058, -0.075), (0.062, 0.05), (-0.062, 0.05)], 0.018, on='xz', corner=0.01, round=0.007), PD.limb([(0, -0.004, 0.115), (0, -0.012, 0.03), (0, -0.014, -0.012)], (0.036, 0.016, 0.02), blend=0.002), PD.ball((0, -0.015, -0.012), (0.044, 0.018, 0.05), blend=0.002),
                     PD.cut(PD.group([PD.ball((0, -0.024, -0.006), (0.014, 0.03, 0.014)), PD.limb([(0, -0.024, -0.01), (0, -0.024, -0.027)], (0.006, 0.03, 0.006))]))] + [PD.ball((x, -0.01, z), 0.013, blend=0.0008) for x in (-0.046, 0.046) for z in (-0.06, 0.036)], at=(0, Y, Hh - 0.035)))
    parts = [cx.mesh(mx), cy.mesh(my), fe.mesh(iron, wear=0.005), nl.mesh(iron, wear=0.004), dk.mesh(G.flat('chest_dark', '#0d0b09')), lk.mesh(brass, wear=0.004)]
    # ---- sacks, a keg, a coil of rope
    sk, rp = S('cache_sacks', 'props', blend=0.006, detail=0.0032, color='#6b5e48'), S('cache_cords', 'props', blend=0.0012, detail=0.0024, color='#8a7a5a')
    for at, size, turn in (((-0.66, 0.05, 0.0), (0.225, 0.205, 0.56), (3, -4, 17)), ((-0.5, -0.36, 0.0), (0.185, 0.175, 0.46), (-4, 5, 105))):
        a_, b_ = FP.sack(rnd, *size)
        sk.add(PD.group([a_], at=at, turn=turn))
        rp.add(PD.group([b_], at=at, turn=turn, blend=0.0012))
    a_, b_ = FP.sack(rnd, 0.2, 0.165, 0.62, slump=0.06)     # the one that fell over
    kw = dict(at=(0.27, -0.5, 0.135), turn=(90, 8, 118))
    kw = dict(at=(0.27, -0.52, 0.14), turn=(4, 90, 14))
    sk.add(PD.group([a_], **kw), PD.ball((0.45, -0.47, 0.06), (0.42, 0.38, 0.14), blend=0.05), FP.ground())
    rp.add(PD.group([b_], blend=0.0012, **kw))
    coil = []
    for t, (r, z) in enumerate(((0.115, 0.014), (0.092, 0.013), (0.118, 0.037), (0.1, 0.058), (0.113, 0.078))):
        ph = t * 1.3
        coil += FP.rope([(-0.06 + r * math.cos(q + ph) * (1 + 0.04 * math.sin(2 * q)), -0.47 + r * 0.95 * math.sin(q + ph), z + 0.006 * math.sin(q + ph * 2)) for q in np.linspace(0, TAU, 13)], 0.013)
    coil += FP.rope([(-0.06 + 0.113, -0.47, 0.08), (0.075, -0.52, 0.05), (0.09, -0.6, 0.014), (0.03, -0.66, 0.012), (-0.06, -0.67, 0.012)], 0.013)
    coil += FP.fray((-0.06, -0.67, 0.012), (-1, -0.1, 0.0), rnd, 0.011, 0.05)
    rp.add(*coil)
    parts += [sk.mesh(G.cloth('sack', color='#7a6c53', blood=0.0, mud=1.0, grime=0.8, seed=9), wear=0.008), rp.mesh(G.cloth('hemp', color='#84734f', blood=0.0, mud=0.6, grime=0.8, seed=61), wear=0.004)]
    st, hd, ir, dk2 = FP.cask(rnd, 0.15, 0.42, 12, 'whole', belly=0.2)
    keg = []
    for name, sh, mat in (('keg_staves', st, FP.lumber('keg_wood', color='#64492f', seed=14, axis='z', mud=1.0, mud_h=0.06, wear=0.4, tone=0.32)), ('keg_head', hd, FP.lumber('keg_head', color='#6a5236', seed=15, axis='y', mud=0.0, wear=0.45)), ('keg_hoops', ir, iron), ('keg_dark', dk2, G.flat('chest_dark', '#0d0b09'))):
        s_ = S(name, 'props', blend=0.0015, detail=0.0026 if name != 'keg_dark' else 0.006)
        s_.add(*sh)
        if name == 'keg_head':      # its bung
            s_.add(PD.limb([(0.03, -0.05, 0.38), (0.03, -0.05, 0.408)], [0.036, 0.03], blend=0.001))
        keg.append(FP.place(s_.mesh(mat, wear=0.005), (0.68, 0.1, 0.0), (0, 0, 35)))
    parts += keg + tufts(rnd, [(-0.86, -0.12), (0.84, -0.12), (-0.3, -0.58), (0.72, -0.4)], size=(0.6, 0.9))
    return _scaled(parts, FIG, turn=-9.0, at=(0.0, 0.02))


# ================================================================ the fallen
def _pool(name, spots, mat=None, family='props', color='#3a0806', t=0.009):
    """Blood (or, by mat, whatever else) lying on the ground: flat pools with crept edges, run together, a few drops
    flung clear."""
    rnd = random.Random(len(name) * 7 + len(spots))
    s = S(name, family, blend=0.002, detail=0.0036, color=color)
    for x, y, a, b in spots:
        big = a > 0.05 and b > 0.056            # (a drop, or a thin smear, is cut with fewer, rounder corners)
        m = 40 if big else 12
        f = [rnd.uniform(0, TAU) for _ in range(4)]
        w = 1.0 if big else 0.4
        s.add(PD.slab([((1 + w * (0.07 * math.sin(2 * t + f[0]) + 0.06 * math.sin(3 * t + f[1]) + 0.045 * math.sin(5 * t + f[2]) + 0.03 * math.sin(9 * t + f[3]))) * a * math.cos(t),
                        (1 + w * (0.07 * math.sin(2 * t + f[1]) + 0.05 * math.sin(4 * t + f[0]) + 0.04 * math.sin(7 * t + f[3]))) * b * math.sin(t)) for t in [TAU * k / m for k in range(m)]],
                      t, on='xy', corner=0.01 if big else 0.003, at=(x, y, 0.0), round=0.003))
    s.add(PD.cut(PD.slab([(-3, -3), (3, -3), (3, 3), (-3, 3)], 1.0, on='xy', at=(0, 0, -0.4995)), blend=0.0005))
    ob = s.mesh(mat or T.gore())
    ob.visible_shadow = False
    return ob


def _boot(rnd, at, yaw, roll, tilt=0.0, s=1.0):
    """A dead man's boot, toe down and its sole turned to the sky: (leather, sole, hobnails). The foot runs out along
    its own -Y from the heel at the origin, the sole on +Z."""
    up = [PD.limb([(0, 0.1, 0.004), (0, 0.03, 0.0), (0, 0.0, 0.008)], [(0.115, 0.1, 0.11), (0.1, 0.09, 0.1), (0.082, 0.08, 0.082)], blend=0.012),
          PD.limb([(0, -0.0, 0.002), (0.002, -0.07, -0.004), (0.003, -0.135, -0.004), (0.0, -0.185, 0.0)], [(0.088, 0.08, 0.084), (0.094, 0.07, 0.08), (0.116, 0.07, 0.074), (0.09, 0.05, 0.056)], blend=0.012)]
    for k in range(5):              # creased at the ankle
        y = 0.075 - 0.022 * k
        up.append(PD.limb([(-0.052, y, 0.0), (-0.03, y - 0.004, 0.044), (0.02, y + 0.004, 0.05), (0.052, y, 0.01)], [0.008, 0.015, 0.013, 0.007], blend=0.007))
    foot = [(-0.036, 0.034), (0.036, 0.034), (0.043, -0.02), (0.04, -0.075), (0.058, -0.13), (0.05, -0.185), (0.016, -0.215), (-0.028, -0.205), (-0.052, -0.15), (-0.04, -0.075), (-0.043, -0.02)]
    so = [PD.slab(foot, 0.022, on='xy', corner=0.022, at=(0, 0, 0.036), round=0.006), PD.slab(foot[:3] + [(0.04, -0.045), (-0.04, -0.045)] + foot[-1:], 0.02, on='xy', corner=0.012, at=(0, 0, 0.053), round=0.005, blend=0.001),
          PD.raise_(PD.ball((0.004, -0.14, 0.047), (0.07, 0.07, 0.05)), by=-0.004, blend=0.02)]
    nl = [PD.ball((x, y, z), 0.015) for x, y, z in ((-0.022, 0.012, 0.063), (0.022, 0.012, 0.063), (-0.024, -0.026, 0.063), (0.024, -0.026, 0.063), (0.004, -0.11, 0.047), (-0.026, -0.14, 0.047), (0.034, -0.135, 0.047), (0.004, -0.165, 0.047), (-0.018, -0.185, 0.047), (0.028, -0.182, 0.047))]
    kw = dict(at=at, turn=(tilt, roll, yaw))
    return PD.group(up, blend=0.006, **kw), PD.group(so, blend=0.002, **kw), PD.group(nl, **kw)


def _hand(wrist, fore, thumb):
    """The hand he reached out with: palm down, the fingers slack."""
    return PD.group(FM.open_hand(1.0, thumb=thumb), blend=0.004, **FM.hand_frame(wrist, fore, (1, 0, 0), (0, 0, -1)))


def _eased(P, n=3):
    """A strap or cord drawn tight: it spans the hollows it lies over."""
    z = [p.z for p in P]
    for _ in range(n):
        z = [max(z[i], (z[max(0, i - 1)] + z[min(len(z) - 1, i + 1)]) / 2) for i in range(len(z))]
    return [V(p.x, p.y, q) for p, q in zip(P, z)]


def _cloak(rnd, hem_y, arm_side, tight=1.0):
    """A hooded cloak over a man lying on his face, head to +Y: his bulk under it, the skirts spread and torn, folds
    drawn from the shoulders to the hem and pooled along the ground."""
    out = [PD.ball((0, 0.36, 0.1), (0.46, 0.46, 0.25)), PD.ball((0, 0.06, 0.1), (0.4, 0.44, 0.23), blend=0.06),
           PD.limb([(-0.23, 0.5, 0.09), (0, 0.55, 0.13), (0.23, 0.5, 0.09)], [0.2, 0.25, 0.2], blend=0.05),
           PD.ball((0.0, 0.8, 0.09), (0.255, 0.28, 0.25), blend=0.035), PD.limb([(-0.01, 0.86, 0.1), (0.02, 0.955, 0.07), (0.05, 1.01, 0.035)], [0.2, 0.13, 0.055], blend=0.04), PD.ball((0, 0.655, 0.09), (0.28, 0.18, 0.17), blend=0.05),
           PD.limb([(-0.13, 0.7, 0.02), (-0.165, 0.81, 0.02), (-0.12, 0.92, 0.018), (0.0, 0.985, 0.016), (0.12, 0.92, 0.018), (0.165, 0.81, 0.02), (0.13, 0.7, 0.02)], (0.075, 0.075, 0.034), blend=0.03)]
    for x0, y0, x1, y1 in ((-0.1, -0.05, -0.17, -0.5), (0.1, -0.05, 0.2, -0.46)):
        out.append(PD.limb([(x0, y0, 0.08), ((x0 + x1) / 2, (y0 + max(y1, hem_y)) / 2, 0.085), (x1, max(y1, hem_y + 0.01), 0.075)], [0.2, 0.195, 0.175], blend=0.05))
    out.append(PD.limb([(-0.13, hem_y + 0.1, 0.045), (0.015, hem_y + 0.09, 0.05), (0.15, hem_y + 0.1, 0.045)], (0.2, 0.24, 0.085), blend=0.05))
    a = arm_side                    # his other arm is under him
    out.append(PD.limb([(-a * 0.25, 0.5, 0.06), (-a * 0.33, 0.3, 0.05), (-a * 0.27, 0.12, 0.05)], [0.15, 0.13, 0.1], blend=0.05))
    # the skirts on the ground
    n = 46
    ol = []

    def on(x, y):                   # kept inside the skirts' outline
        y = max(y, hem_y + 0.045)
        w = max((max(abs(p[0]), abs(q[0])) for p, q in zip(ol, ol[1:] + ol[:1]) if min(p[1], q[1]) <= y <= max(p[1], q[1])), default=0.05)
        w = min((abs(p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])) for p, q in zip(ol, ol[1:] + ol[:1]) if min(p[1], q[1]) <= y <= max(p[1], q[1]) and abs(q[1] - p[1]) > 1e-6), default=w)
        return (min(max(x, -w * 0.88), w * 0.88), y, 0.5)
    for k in range(n):
        t = TAU * k / n
        c_, s_ = math.cos(t), math.sin(t)
        y = 0.24 + s_ * (0.5 if s_ > 0 else (0.24 - hem_y) * 1.02)
        w = 0.36 + 0.1 * math.sin((0.55 - y) * 2.6) if y < 0.55 else 0.36 - 0.6 * (y - 0.55)
        q = 1.0 + 0.035 * math.sin(t * 9 + 1) + rnd.uniform(-0.04, 0.035) + (0.06 * rnd.uniform(-1, 1) if s_ < -0.6 else 0)
        ol.append((math.copysign(abs(c_) ** 0.62, c_) * max(w, 0.16) * q, 0.24 + (y - 0.24) * (1.0 + (q - 1.0) * 0.8)))
    out.append(PD.slab(ol, 0.022, on='xy', corner=0.006, at=(0, 0, 0.009), round=0.01, blend=0.055))
    ridges = []
    for k in range(9):              # from the shoulders to the hem, some of them short
        u = -1 + 2 * (k + rnd.uniform(0.3, 0.7)) / 9
        x0, x1 = u * 0.19, u * 0.36 + rnd.uniform(-0.03, 0.03)
        y0 = (0.58, 0.3, 0.5, 0.16)[k % 4] - 0.08 * abs(u)
        b, w = rnd.uniform(-0.035, 0.035), rnd.uniform(0.036, 0.062)
        ym = (y0 + hem_y) / 2
        ridges.append(PD.limb([on(x0, y0), on(0.6 * x0 + 0.4 * x1 + b, ym), on(x1, hem_y + 0.05 * abs(u) + 0.05)], [0.008, w, w * 0.95], blend=0.022))
        if k % 2:                   # and forked
            ridges.append(PD.limb([on(0.6 * x0 + 0.4 * x1 + b, ym), on(x1 + 0.03, (ym + hem_y) / 2), on(x1 + 0.075, hem_y + 0.06)], [0.008, w * 0.7, w * 0.6], blend=0.018))
    for y, w, d_, r in ((0.47, 0.17, 0.05, 0.036), (0.33, 0.19, 0.07, 0.042), (0.675, 0.11, 0.03, 0.03)):         # slung across the back between the shoulder blades
        ridges.append(PD.limb([(-w, y + 0.03, 0.5), (rnd.uniform(-0.04, 0.04), y - d_, 0.5), (w, y + 0.035, 0.5)], [0.008, r, 0.008], blend=0.02))
    for x in (-0.06, 0.02, 0.08):   # the hood's
        ridges.append(PD.limb([(x * 0.4 + 0.02, 0.95, 0.5), (x * 1.25, 0.83, 0.5), (x * 1.1, 0.68, 0.5)], [0.008, 0.032, 0.014], blend=0.014))
    out.append(PD.group(ridges, on_surface=-0.004, toward=(0, 0, -1)))
    side = []
    for sg in (-1, 1):              # pooled along the ground at either side
        for k in range(6):
            y = 0.52 - (0.5 - hem_y) * (k + rnd.uniform(0.2, 0.8)) / 6
            x0, x1 = sg * rnd.uniform(0.2, 0.25), sg * (0.35 + 0.05 * math.sin(k * 2.0))
            side.append(PD.limb([on(x0, y + 0.05), on((x0 + x1) / 2, y + 0.015), on(x1, y - 0.03)], [0.012, 0.04, 0.026], blend=0.016))
    out.append(PD.group(side, on_surface=-0.003, toward=(0, 0, -1)))
    for _ in range(5):              # the hem in rags
        x = rnd.uniform(-0.32, 0.32)
        out.append(PD.cut(PD.limb([(x, hem_y - 0.08, 0.05), (x + rnd.uniform(-0.03, 0.03), hem_y + rnd.uniform(0.06, 0.17), 0.05)], [(0.06, 0.06, 0.5), (0.004, 0.004, 0.5)]), blend=0.003))
    out.append(PD.raise_(PD.ball((0, 0.2, 0.1), (2, 3, 1)), by=0.006, rough=0.11, blend=0.06))
    return out


def corpse(n):
    rnd = random.Random(1100 + n)
    if n == 2:
        return _shrouded(rnd)
    parts = []
    side = 1 if n == 1 else -1
    arm = [(0.24, 0.55, 0.075), (0.5, 0.6, 0.06), (0.62, 0.88, 0.045)] if n == 1 else [(-0.24, 0.55, 0.075), (-0.5, 0.42, 0.06), (-0.56, 0.12, 0.045)]
    hem_y = -0.42 if n == 1 else -0.56
    shins = [((-0.17, -0.55), (-0.2, -0.98)), ((0.2, -0.5), (0.36, -0.88))]
    ck = S(f'corpse_cloak_{n}', 'props', blend=0.02, detail=0.0036, color='#3f3a34')
    ck.add(*_cloak(rnd, hem_y, side))
    A, B, C = (Vector(p) for p in arm)
    ck.add(PD.limb([A - V(side * 0.08, 0, 0), A, A * 0.45 + B * 0.55], [0.2, 0.19, 0.17], blend=0.04))      # the cloak dragged out along the arm
    ck.add(PD.group([PD.limb([A * (1 - u) + B * u + V(0, -0.07, 0.12), A * (1 - u) + B * u + V(0.01, 0, 0.12), A * (1 - u) + B * u + V(0, 0.07, 0.12)], [0.012, 0.026, 0.012], blend=0.01) for u in (0.0, 0.16, 0.32, 0.47)], on_surface=0.0, toward=(0, 0, -1)))
    rents = ((0.06, 0.42), (-0.08, 0.2), (0.12, 0.05)) if n == 3 else ((0.05, 0.36),)
    for x, y in rents:              # where he was struck
        ck.add(PD.cut(PD.limb([(x - 0.03, y - 0.03, 0.3), (x, y, 0.3), (x + 0.03, y + 0.034, 0.3)], [(0.004, 0.004, 0.26), (0.02, 0.018, 0.27), (0.004, 0.004, 0.26)]), blend=0.004))
    ck.add(FP.ground())
    parts.append(ck.mesh(G.cloth(f'cloak_{n}', color=('#4a443c', '', '#451f1a')[n - 1], blood=0.7, mud=0.45, grime=0.8, seed=20 + n), wear=0.012))
    # ---- sleeve, breeches and the wrappings on his shins
    wl, wr = S(f'corpse_wool_{n}', 'props', blend=0.008, detail=0.003, color='#2d2a26'), S(f'corpse_wraps_{n}', 'props', blend=0.003, detail=0.0028, color='#6a5f4a')
    f = (C - B).normalized()
    wl.add(PD.limb([A * 0.5 + B * 0.5, B, B * 0.45 + C * 0.55], [0.12, 0.115, 0.1]))
    lf = (C - B).length
    for k in range(6):              # the sleeve in wrinkles
        wl.add(PD.group([FM.ring(0.018 + 0.026 * k, 0.054 - 0.002 * k, 0.05 - 0.002 * k, 0.013, 0.015, wave=lambda a, k=k: 0.008 * math.sin(math.radians(a * 2 + k * 90)))], blend=0.006, **FM.seat(B, f)))
    wr.add(PD.group([PD.limb([(0, 0, lf * 0.5), (0, 0, lf - 0.02)], [0.094, 0.076])] + [FM.ring(lf * 0.52 + 0.021 * k, 0.047 - 0.0018 * k, 0.047 - 0.0018 * k, 0.017, 0.011, wave=lambda a, k=k: 0.006 * math.sin(math.radians(a + k * 40)), blend=0.002) for k in range(6)], **FM.seat(B, f)))
    bt, so, nl = S(f'corpse_boots_{n}', 'props', blend=0.006, detail=0.0028, color='#2a1f17'), S(f'corpse_soles_{n}', 'props', blend=0.002, detail=0.0026, color='#4a3a28'), S(f'corpse_hobs_{n}', 'props', blend=0.0008, detail=0.002)
    for (p, q), roll in zip(shins, (-22, 26)):
        p, q = V(*p, 0.075), V(*q, 0.068)
        d = (q - p).normalized()
        hip = V(math.copysign(0.1, p.x) * 0.4 + p.x * 0.6, hem_y + 0.1, 0.06)
        wl.add(PD.limb([hip, p, p * 0.6 + q * 0.4], [0.12, 0.138, 0.12]))
        L = (q - p).length
        for k in range(3):
            wl.add(PD.group([FM.ring(-0.06 + 0.036 * k, 0.07, 0.066, 0.016, 0.02, wave=lambda a, k=k: 0.012 * math.sin(math.radians(a + k * 110)))], blend=0.008, **FM.seat(p, d)))
        wr.add(PD.group([PD.limb([(0, 0, 0.09), (0, 0, L * 0.45), (0, 0, L - 0.09)], [0.128, 0.13, 0.1])] + [FM.ring(0.1 + 0.033 * k, 0.0655 - 0.0016 * k, 0.0655 - 0.0016 * k, 0.027, 0.012, wave=lambda a, k=k: 0.011 * math.sin(math.radians(a + 30 * (k % 2))), blend=0.002) for k in range(int((L - 0.19) / 0.033))], **FM.seat(p, d)))
        yaw = math.degrees(math.atan2(d.x, -d.y))
        a_, b_, c_ = _boot(rnd, q + d * 0.035 + V(0, 0, 0.004), yaw + math.copysign(14, q.x), roll, 4)
        bt.add(a_, PD.group([FM.ring(L - 0.085, 0.06, 0.06, 0.03, 0.02), PD.limb([(0, 0, L - 0.08), (0, 0, L - 0.02)], [0.116, 0.108])], blend=0.006, **FM.seat(p, d)))
        so.add(b_)
        nl.add(c_)
    for s_ in (wl, wr, bt, so):
        s_.add(FP.ground())
    hd = S(f'corpse_hand_{n}', 'props', blend=0.004, detail=0.002, color='#7d7263')
    q = math.radians(34 if n == 1 else -8)      # n=1: bent at the wrist, the fingers to what he dropped
    g = V(f.x * math.cos(q) - f.y * math.sin(q), f.x * math.sin(q) + f.y * math.cos(q), -0.1).normalized()
    hd.add(_hand(C - f * (0.045 if n == 1 else 0.0) + V(0, 0, -0.004), g, side), PD.limb([C - f * 0.09, C - f * (0.03 if n == 1 else 0.0)], 0.058, blend=0.012))
    parts += [wl.mesh(G.cloth('corpse_wool', color='#37332e', blood=0.4, mud=0.7, grime=0.8, seed=25), wear=0.007), wr.mesh(G.cloth('corpse_wrap', color='#6e6350', blood=0.5, mud=0.8, grime=0.9, seed=28), wear=0.005),
              bt.mesh(G.leather('corpse_boots', color='#3a2a1d', mud=0.6, seed=26), wear=0.006), so.mesh(G.leather('corpse_soles', color='#5a452e', mud=0.8, seed=27), wear=0.005),
              nl.mesh(G.steel('corpse_hobs', color='#77736d', rust=0.8, blood=0.0, seed=29, edge=0.6)), hd.mesh(G.skin('dead_hand', '#766e60', windburn=0.0, dirt=0.9, seed=33), wear=0.004)]
    lt = S(f'corpse_leather_{n}', 'props', blend=0.003, detail=0.0026, color='#4a3524')
    br = S(f'corpse_brass_{n}', 'props', blend=0.001, detail=0.0018, color='#6b5426')
    sk = FP.Skin(parts[0])

    def over(pts, lift=0.004):      # a strap lying over the cloak
        o = []
        for x, y in pts:
            h = sk.down(x, y)
            o.append(V(x, y, (h[0].z if h else 0.0) + lift))
        return o

    if n == 3:                      # a satchel slung on his back, its strap dragged round
        st = _eased(over([(0.13 - 0.03 * k, 0.59 - 0.05 * k) for k in range(12)], 0.004), 1)
        lt.add(PD.limb([st[0] + V(0.02, 0.075, -0.09), st[0] + V(0.014, 0.035, -0.02)] + st, (0.038, 0.038, 0.011)))      # up under his hood
        c = st[-1] + V(-0.03, -0.075, 0.0)
        h = sk.down(-0.17, 0.0)
        g = [PD.slab([(-0.115, -0.085), (0.115, -0.085), (0.11, 0.085), (-0.11, 0.085)], 0.075, on='xy', corner=0.02, round=0.05), PD.slab([(-0.122, -0.03), (-0.07, -0.05), (0.0, -0.055), (0.075, -0.045), (0.122, -0.025), (0.12, 0.095), (-0.12, 0.095)], 0.02, on='xy', corner=0.012, round=0.008, at=(0, 0, 0.034), blend=0.0015),
             PD.limb([(-0.055, 0.02, 0.046), (-0.055, -0.07, 0.044)], (0.024, 0.024, 0.01), blend=0.0015), PD.limb([(0.055, 0.02, 0.046), (0.055, -0.07, 0.044)], (0.024, 0.024, 0.01), blend=0.0015), PD.raise_(PD.ball((0, 0, 0), 0.5), by=0.0025, rough=0.03, blend=0.02)]
        kw = dict(at=(-0.2, -0.02, h[0].z - 0.002 if h else 0.16), turn=(3, -20, -24))
        lt.add(PD.group(g, **kw))
        br.add(PD.group([PD.limb([(x + 0.017 * math.cos(q), -0.052 + 0.014 * math.sin(q), 0.052) for q in np.linspace(0, TAU, 9)], 0.006) for x in (-0.055, 0.055)], **kw))
    bl = _eased(over([(x, 0.13 + 0.02 * math.sin(x * 6)) for x in np.linspace(-0.24, 0.235, 13)], 0.005))         # his belt, buckled over all
    lt.add(PD.limb(bl, (0.03, 0.044, 0.012)))
    p = bl[8]
    br.add(PD.group([PD.slab([(-0.028, -0.032), (0.028, -0.032), (0.028, 0.032), (-0.028, 0.032)], 0.01, on='xy', corner=0.008, round=0.004), PD.cut(PD.slab([(-0.016, -0.02), (0.016, -0.02), (0.016, 0.02), (-0.016, 0.02)], 0.05, on='xy', corner=0.004)), PD.limb([(-0.024, 0, 0.004), (0.026, 0, 0.004)], 0.007)], at=p + V(0, 0, 0.008), turn=(0, 9, 4)))
    lt.add(FP.ground())
    parts += [lt.mesh(G.leather('corpse_leather', color='#49341f', mud=0.5, seed=31), wear=0.005), br.mesh(G.brass('corpse_brass', tarnish=0.8, blood=0.0, seed=32), wear=0.004)]
    if n == 1:
        spots = [(0.34, 0.2, 0.21, 0.24), (0.5, 0.03, 0.12, 0.13), (0.42, -0.1, 0.09, 0.1), (0.57, 0.2, 0.06, 0.07), (0.63, -0.08, 0.035, 0.04), (0.69, 0.05, 0.02, 0.024), (0.52, -0.2, 0.022, 0.028)]
    else:
        spots = [(-0.3, 0.28, 0.24, 0.27), (-0.46, 0.05, 0.12, 0.14), (-0.42, 0.36, 0.15, 0.14), (-0.62, 0.16, 0.045, 0.05), (-0.6, -0.04, 0.03, 0.034), (-0.67, 0.3, 0.02, 0.025)]
    parts.append(_pool(f'corpse_blood_{n}', spots))
    return _scaled(parts, 0.56, turn=(-24.0, 18.0, 30.0)[n - 1], at=((0.02, 0.13), (-0.06, 0.2), (0.02, 0.13))[n - 1])


def _shrouded(rnd):
    """The one they had time to wrap: linen wound head to foot and corded, his shield laid by him."""
    ties = (0.66, 0.36, -0.1, -0.52, -0.9)
    secs = [(1.0, 0.07, 0.09), (0.95, 0.17, 0.17), (0.86, 0.245, 0.225), (0.76, 0.24, 0.215), (0.66, 0.165, 0.145), (0.57, 0.38, 0.2), (0.46, 0.51, 0.245), (0.36, 0.46, 0.225), (0.24, 0.49, 0.26), (0.08, 0.44, 0.235), (-0.1, 0.355, 0.19), (-0.26, 0.37, 0.205),
            (-0.4, 0.33, 0.19), (-0.52, 0.27, 0.155), (-0.66, 0.29, 0.175), (-0.8, 0.255, 0.16), (-0.9, 0.2, 0.135), (-0.99, 0.23, 0.19), (-1.07, 0.21, 0.235), (-1.12, 0.12, 0.15)]
    X = [(-0.02 + 0.05 * max(0.0, 0.2 - y) + 0.012 * math.sin(y * 5)) for y, _, _ in secs]
    sh = S('shroud', 'props', blend=0.02, detail=0.0036, color='#a69c84')
    sh.add(PD.limb([(x, y, h * 0.45) for x, (y, _, h) in zip(X, secs)], [(w, 0.05, h) for _, w, h in secs]))

    def cx(y):
        return float(np.interp(y, [s[0] for s in secs][::-1], X[::-1]))

    def wd(y):
        return float(np.interp(y, [s[0] for s in secs][::-1], [s[1] for s in secs][::-1]))
    sh.add(PD.limb([(-0.21, 0.44, 0.17), (-0.06, 0.27, 0.225), (0.08, 0.2, 0.225)], [0.1, 0.1, 0.09], blend=0.05), PD.limb([(0.2, 0.44, 0.17), (0.06, 0.22, 0.23), (-0.06, 0.16, 0.22)], [0.1, 0.1, 0.09], blend=0.05))       # his arms crossed under it
    sh.add(PD.ball((0.0, 0.88, 0.175), (0.05, 0.06, 0.07), blend=0.03), PD.ball((cx(-1.08) - 0.05, -1.08, 0.2), (0.08, 0.08, 0.11), blend=0.02), PD.ball((cx(-1.08) + 0.05, -1.07, 0.19), (0.08, 0.08, 0.11), blend=0.02))         # nose, toes
    sh.add(PD.raise_(PD.limb([(cx(y), y, 0.2) for y in (-0.2, -0.45, -0.7, -0.88)], [(0.03, 0.03, 0.2)] * 4), by=-0.02, blend=0.05))         # the hollow between his legs
    bands = []                      # the winding: the edge of each turn, aslant round him
    for k, y in enumerate(np.linspace(0.88, -0.99, 19)):
        s_ = 0.06 * (1 if k % 2 else -1) * rnd.uniform(0.6, 1.4)
        bands.append(PD.limb([(cx(y + u * s_) + u * 0.43 * min(wd(y + u * s_), wd(y + u * s_ * 1.25)), y + u * s_ + rnd.uniform(-0.006, 0.006), 0.4) for u in np.linspace(-1, 1, 6)], [0.014, 0.026, 0.03, 0.026, 0.028, 0.014], blend=0.008))
    sh.add(PD.group(bands, on_surface=0.0, toward=(0, 0, -1)))
    pull = []                       # and puckers drawn to every cord
    for y in ties:
        for k in range(9):
            u = -0.92 + 1.84 * k / 8 + rnd.uniform(-0.06, 0.06)
            a, b = rnd.uniform(0.05, 0.13), rnd.uniform(0.05, 0.13)
            pull.append(PD.limb([(cx(y + a) + u * wd(y + a) * 0.41 + rnd.uniform(-0.01, 0.01), y + a, 0.4), (cx(y) + u * wd(y) * 0.45, y + 0.012, 0.4), (cx(y) + u * wd(y) * 0.45, y - 0.012, 0.4), (cx(y - b) + u * wd(y - b) * 0.41 + rnd.uniform(-0.01, 0.01), y - b, 0.4)], [0.005, 0.02, 0.02, 0.005], blend=0.008))
    sh.add(PD.group(pull, on_surface=0.0, toward=(0, 0, -1)))
    sh.add(PD.slab([(-0.1, 0.1), (-0.32, 0.16), (-0.35, 0.02), (-0.3, -0.12), (-0.2, -0.2), (-0.08, -0.12)], 0.016, on='xy', corner=0.02, at=(0, 0, 0.009), round=0.008, blend=0.04), PD.slab([(0.1, 0.5), (0.29, 0.52), (0.33, 0.4), (0.3, 0.25), (0.25, 0.08), (0.1, 0.05)], 0.016, on='xy', corner=0.02, at=(0, 0, 0.009), round=0.008, blend=0.04))        # a loose end on the ground
    sh.add(PD.raise_(PD.ball((0, 0, 0.1), (2, 3, 1)), by=0.003, rough=0.07, blend=0.04), FP.ground())
    lin = sh.mesh(G.cloth('shroud', color='#8f8670', blood=1.0, mud=0.6, grime=0.9, seed=22), wear=0.01)
    skin_ = FP.Skin(lin)
    rp = S('shroud_cords', 'props', blend=0.0012, detail=0.0026, color='#5f5443')
    for i, y in enumerate(ties):
        for e in (0.0, 0.021):
            P = []
            for u in np.linspace(-1, 1, 15):
                x = cx(y) + u * wd(y) * 0.475
                yy = y + e + 0.012 * math.sin(u * 3 + i)
                h = skin_.down(x, yy)
                P.append(V(x, yy, max(0.008, (h[0].z if h else 0.0) + 0.005)))
            P = _eased(P, 5)
            P[0].z = P[-1].z = 0.004
            rp.add(*FP.rope(P, 0.0115))
        x = cx(y) + (0.03, -0.05, 0.04, -0.02, 0.02)[i]
        h = skin_.down(x, y)
        k = h[0] + V(0, 0.01, 0.012)
        rp.add(PD.ball(k, (0.042, 0.036, 0.034), blend=0.006), PD.limb([k + V(-0.02, 0.012, 0.004), k + V(0.004, -0.004, 0.018), k + V(0.022, -0.014, 0.002)], 0.018, blend=0.003))
        for sg in (-1, 1):
            q = k + V(sg * 0.055, -0.05, 0)
            h2 = skin_.down(q.x, q.y)
            q.z = (h2[0].z if h2 else 0.0) + 0.008
            r_ = q + V(sg * 0.02, -0.045, 0)
            h3 = skin_.down(r_.x, r_.y)
            r_.z = (h3[0].z if h3 else 0.0) + 0.008
            rp.add(*FP.rope([k, (k + q) / 2 + V(0, 0, 0.012), q, r_], 0.0088))
    parts = [lin, rp.mesh(G.cloth('hemp', color='#6a5c43', blood=0.1, mud=0.6, grime=0.7, seed=61), wear=0.004)]
    # ---- the shield, face up on the ground
    w, h, cv = 0.5, 0.82, 1.2
    at, rot = (0.68, -0.1, 0.06), (-82, 0, 24)
    Mw = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(24), 4, 'Z') @ Matrix.Rotation(math.radians(-82), 4, 'X')
    cut = FP.ground_in(Mw)
    fc, ri, bs, nl = S('fallen_shield', 'props', blend=0.001, detail=0.0028, color='#5d2a22'), S('fallen_shield_rim', 'props', blend=0.003, detail=0.0026, color='#4f4d4a'), S('fallen_shield_boss', 'props', blend=0.003, detail=0.0024), S('fallen_shield_nails', 'props', blend=0.0006, detail=0.0018)
    fc.add(*FM.heater(w, h, cv, planks=7, thick=0.022, seed=5, gaps=0.003))
    for x0, z0, x1, z1 in ((-0.16, 0.26, 0.05, 0.1), (0.02, 0.32, 0.18, 0.18), (-0.14, -0.02, 0.06, -0.14), (0.03, 0.02, 0.16, 0.06)):       # hacked
        fc.add(PD.raise_(PD.limb([(x0, cv * x0 * x0 - 0.011, z0), (x1, cv * x1 * x1 - 0.011, z1)], [(0.005, 0.03, 0.005), (0.01, 0.03, 0.01)]), by=-0.006, blend=0.004))
    fc.add(PD.cut(PD.limb([(0.17, 0.0, 0.46), (0.13, 0.0, 0.3)], [(0.05, 0.2, 0.05), (0.004, 0.2, 0.004)])), PD.cut(PD.limb([(-0.3, 0.05, -0.02), (-0.17, 0.03, -0.05)], [(0.05, 0.2, 0.05), (0.004, 0.2, 0.004)])), cut)
    ol = FM.heater_outline(w, h, cv, 0.005)
    ri.add(PD.limb([(x, y - 0.002, z) for x, y, z in ol], 0.027), PD.raise_(PD.ball((-0.22, 0.05, 0.1), 0.1), by=-0.007, rough=0.02, blend=0.02), PD.cut(PD.limb([(0.17, 0.0, 0.46), (0.14, 0.0, 0.34)], [(0.06, 0.2, 0.05), (0.02, 0.2, 0.004)])), cut)
    zc = 0.1
    bs.add(PD.ball((0, -0.02, zc), (0.17, 0.03, 0.17)), PD.ball((0, -0.03, zc), (0.115, 0.085, 0.115), blend=0.006), PD.raise_(PD.ball((-0.02, -0.07, zc + 0.02), 0.06), by=-0.009, rough=0.03, blend=0.02))
    nl.add(FM.rivets([(math.cos(q) * 0.071, -0.036, zc + math.sin(q) * 0.071) for q in np.linspace(0, TAU, 9)[:-1]] + [(x * 0.95, y - 0.016, z) for x, y, z in ol[2::4]], 0.0145))
    iron = G.steel('shield_rim', color='#75716b', rust=0.8, blood=0.2, seed=24, edge=1.0, dirt=0.4)
    obs = [fc.mesh(G.planks('corpse_shield', paint='#6a2d24', wood='#5e4934', plank=w / 7, chip=0.55, blood=0.4, mud=0.9, seed=23), wear=0.005), ri.mesh(iron, wear=0.005), bs.mesh(iron, wear=0.006), nl.mesh(G.brass('pommel', color='#6f5a2d', seed=14), wear=0.004)]
    for o in obs:
        o.matrix_world = Mw
    parts += obs
    parts.append(_pool('corpse_blood_2', [(-0.42, 0.3, 0.2, 0.22), (-0.3, 0.42, 0.16, 0.16), (-0.56, 0.16, 0.1, 0.1), (-0.32, 0.12, 0.12, 0.13), (-0.68, 0.3, 0.05, 0.05), (-0.7, 0.05, 0.03, 0.03), (-0.62, 0.48, 0.022, 0.026)]))
    return _scaled(parts, 0.56, turn=18.0, at=(-0.06, 0.2))


# ================================================================ the scatter kit
def rocks(n):
    rnd = random.Random(130 + n)
    st = S(f'rocks_{n}', blend=0.004, detail=0.0032, color='#66635b')
    if n == 1:
        spots = [(-0.1, 0.05, 0.54, 0.8, 0.66), (0.28, -0.14, 0.31, 0.85, 0.7), (0.0, -0.31, 0.2, 0.9, 0.7), (-0.36, -0.2, 0.15, 0.9, 0.7), (0.17, -0.3, 0.075, 0.9, 0.7), (-0.24, -0.29, 0.06, 0.9, 0.7), (0.4, 0.07, 0.09, 0.9, 0.7)]
    else:
        spots = [(-0.06, 0.03, 0.27, 0.8, 0.7), (0.13, 0.08, 0.31, 0.75, 0.6), (0.05, -0.12, 0.24, 0.85, 0.7), (0.28, -0.19, 0.25, 0.7, 0.65), (-0.07, 0.24, 0.19, 0.9, 0.7), (0.02, 0.36, 0.17, 0.8, 0.7),
                 (-0.08, -0.35, 0.13, 0.9, 0.75), (-0.2, -0.08, 0.1, 0.9, 0.7), (0.3, 0.02, 0.09, 0.9, 0.7), (0.17, -0.3, 0.07, 0.9, 0.7), (-0.21, 0.13, 0.08, 0.9, 0.7), (0.21, 0.24, 0.1, 0.9, 0.7)]
    for x, y, s, ry, rz in spots:
        s *= 1.0 if n == 1 else 0.86
        big = s > 0.15
        st.add(FP.rock(rnd, (s, s * ry, s * rz), at=(x, y, s * 0.19), yaw=rnd.uniform(0, 3), tilt=rnd.uniform(-14, 14), planes=11 if big else 8, nicks=18 if big else 6,
                       edge=0.005 if big else 0.003, cracks=2 if s > 0.25 else int(big), flat=0.76))
    st.add(FP.ground())
    ob = st.mesh(T.stone(f'deco_rock_{n}', color='#726e65', color2='#464540', moss=0.3, lichen=0.6, cracks=0.35, seed=95 + n, scale=1.6, mud_h=0.05), wear=0.009)
    ms = S(f'rocks_moss_{n}', blend=0.006, detail=0.0032, color='#4b5326')
    ms.add(*FP.moss_on(FP.Skin(ob), rnd, 15 if n == 1 else 13, (-0.45, 0.45, -0.4, 0.45), up=0.6, size=(0.04, 0.1) if n == 1 else (0.03, 0.07), z0=0.05, thick=0.24))
    places = around(rnd, 7, 0.4, 0.4) if n == 1 else [(-0.33, -0.05), (-0.29, 0.08), (0.36, -0.29), (0.42, -0.2), (0.3, -0.33), (-0.14, -0.02), (0.13, -0.05)]
    return [ob, ms.mesh(FP.moss(), wear=0.004)] + tufts(rnd, places)


def bones():
    rnd = random.Random(61)
    bn, dk = S('bones', detail=0.0024, color='#bdb39a'), S('bones_dark', detail=0.004, color='#0b0908')
    cage = []                       # a ribcage sunk in the ground: its spine along X, its ribs standing open to the sky
    for j in range(7):
        x = -0.2 + 0.066 * j
        g = 1.0 - 0.055 * abs(j - 2.6)
        for sg in (-1, 1):
            m = {(1, -1): 0.5, (3, -1): 0.68, (4, 1): 0.6, (5, -1): 0.5}.get((j, sg), 1.0 if sg > 0 else 0.6)     # the near side broken low
            arch = [(0.0, 0.025), (0.07, 0.022), (0.135, 0.06), (0.15, 0.125), (0.12, 0.19), (0.06, 0.225)]
            k = max(3, round(len(arch) * m))
            pts = [(x + 0.05 * u + rnd.uniform(-0.004, 0.004), sg * y * g, z * g) for u, (y, z) in zip(np.linspace(0, 1, 6), arch)][:k]
            q = np.linspace(1.0, 0.6, 6)[:k]
            cage.append(PD.limb(pts, [(0.024 * u, 0.0165 * u, 0.0165 * u) for u in q], blend=0.003))
    for j in range(11):
        cage.append(FP.vertebra(1.0, at=(-0.3 + 0.058 * j, 0.004 * math.sin(j * 2.0), 0.014), turn=(0, 0, 90 + rnd.uniform(-9, 9)), blend=0.002))
    bn.add(PD.group(cage, at=(0.02, -0.02, 0.0), turn=(5, 0, 27), blend=0.002))
    bn.add(FP.long_bone((-0.5, 0.2, 0.02), (-0.1, 0.42, 0.024), 0.022, spin=1.2), FP.long_bone((0.25, -0.42, 0.02), (0.55, -0.2, 0.022), 0.0195, spin=4.0),
           FP.long_bone((-0.45, -0.3, 0.018), (-0.2, -0.45, 0.018), 0.017, snapped=True, spin=2.0))
    for x, y, a, L in ((-0.05, -0.36, 20, 0.06), (0.02, -0.4, 75, 0.05), (0.42, 0.06, 140, 0.07), (-0.36, 0.05, 60, 0.05), (0.1, 0.36, 10, 0.055)):    # small bones of a hand
        c, s_ = math.cos(math.radians(a)) * L / 2, math.sin(math.radians(a)) * L / 2
        bn.add(PD.limb([(x - c, y - s_, 0.008), (x - c * 0.6, y - s_ * 0.6, 0.009), (x + c * 0.6, y + s_ * 0.6, 0.009), (x + c, y + s_, 0.008)], [0.018, 0.011, 0.011, 0.017], blend=0.002))
    sk, sd = FP.skull(rnd, hole=False)
    ht = dict(at=(0.42, 0.3, 0.0), turn=(-30, 7, math.degrees(-0.6)))
    bn.add(PD.group([sk], **ht), FP.ground())
    dk.add(PD.group([sd], **ht))
    return [bn.mesh(T.bone('deco_bone', seed=5), wear=0.005), dk.mesh(G.flat('socket', '#0b0908'))] + \
        tufts(rnd, [(-0.3, -0.2), (-0.2, -0.32), (0.04, 0.33), (0.27, -0.16)], size=(0.6, 0.9))


def skull_():
    rnd = random.Random(62)
    bn, dk = S('skull', blend=0.003, detail=0.0026, color='#bdb39a'), S('skull_dark', detail=0.004, color='#0b0908')
    sk, sd = FP.skull(rnd)
    k = 1.5
    bn.add(sk)
    dk.add(sd)
    at, rot = (0.0, -0.03, 0.012), (-31, 5, math.degrees(0.35))
    Mw = _mat4(at, rot) @ Matrix.Scale(k, 4)
    bn.add(FP.ground_in(Mw))
    mat = T.bone('deco_bone', seed=5)
    a, b = bn.mesh(mat, wear=0.004), dk.mesh(G.flat('socket', '#0b0908'))
    for o in (a, b):
        FP.place(o, at, rot, k)
    jw = S('jaw', blend=0.003, detail=0.0024, color='#bdb39a')
    jw.add(FP.jawbone())
    j = jw.mesh(mat, wear=0.004)
    FP.place(j, (-0.27, -0.2, 0.0), (0, 0, math.degrees(-0.5)), k)
    lb = S('skull_bones', detail=0.0026, color='#bdb39a')
    lb.add(FP.long_bone((0.16, -0.28, 0.02), (0.47, -0.12, 0.022), 0.0215, spin=4.0), FP.long_bone((-0.38, 0.12, 0.018), (-0.2, 0.35, 0.018), 0.0175, snapped=True, spin=1.0), FP.ground())
    for i in range(4):              # and a few of his neck
        lb.add(FP.vertebra(1.1, at=(0.08 + 0.055 * i, 0.27 + 0.03 * math.sin(i * 2), 0.014), turn=(rnd.uniform(-30, 30), 0, 80 + rnd.uniform(-30, 30))))
    return [a, b, j, lb.mesh(mat, wear=0.005)] + tufts(rnd, [(0.3, 0.2), (0.36, 0.12), (-0.2, -0.26), (0.18, -0.29)], size=(0.65, 0.95))


def barrel():
    rnd = random.Random(63)
    st, hd, ir, dk = FP.cask(rnd, 0.21, 0.72, 14, 'broken')
    a, b, c, d = S('barrel_staves', blend=0.002, detail=0.0028, color='#5a4630'), S('barrel_head', blend=0.002, detail=0.0028, color='#5a4630'), \
        S('barrel_hoops', blend=0.0015, detail=0.0026, color='#45423e'), S('barrel_in', detail=0.006, color='#0d0b09')
    a.add(*st)
    b.add(*hd)
    c.add(*ir)
    d.add(*dk)
    return [a.mesh(FP.lumber('barrel_wood', color='#5e4830', seed=31, axis='z', mud=1.1, mud_h=0.08, wear=0.45, tone=0.34), wear=0.006),
            b.mesh(FP.lumber('barrel_head', color='#66503a', seed=30, axis='y', mud=0.0, wear=0.5, tone=0.3), wear=0.006),
            c.mesh(G.steel('barrel_iron', color='#57534d', rust=1.1, blood=0.0, seed=32, edge=0.9, dirt=0.6, mud=0.5), wear=0.005),
            d.mesh(G.flat('barrel_dark', '#0d0b09'))] + tufts(rnd, [(-0.26, -0.13), (0.14, -0.27), (0.28, 0.0)], size=(0.5, 0.75))


def crate():
    rnd = random.Random(64)
    W, D, H = 0.62, 0.5, 0.44
    wx, wy, wz = (S(f'crate_{a}', blend=0.002, detail=0.0028, color='#66523a') for a in 'xyz')
    nl, dk = S('crate_nails', blend=0.0006, detail=0.0018, color='#4a4743'), S('crate_in', detail=0.006, color='#0d0b09')
    pins, dirs = [], []
    n = 4
    h = H / n
    for k in range(n):              # the sides: four boards each
        z = h * (k + 0.5) + 0.004
        for sy in (-1, 1):
            wx.add(FP.board(rnd, W + 0.01, h - 0.008, 0.026, ends=(0.007, 0.007), splits=2, grain=2, knots=k % 2, at=(rnd.uniform(-0.004, 0.004), sy * D / 2, z), turn=(90 + rnd.uniform(-1.5, 1.5), 0, 0)))
        for sx in (-1, 1):
            wy.add(FP.board(rnd, D - 0.04, h - 0.008, 0.026, ends=(0.003, 0.003), splits=1, grain=2, knots=(k + 1) % 2, at=(sx * W / 2, 0, z), turn=(90, 0, 90)))
        for sx in (-1, 1):
            pins.append((sx * (W / 2 - 0.022) + rnd.uniform(-0.008, 0.008), -D / 2 - 0.032, z + rnd.uniform(-0.014, 0.014)))
            dirs.append((0, -1, 0))
            pins.append((-W / 2 - 0.0305, sx * (D / 2 - 0.045), z + rnd.uniform(-0.014, 0.014)))
            dirs.append((-1, 0, 0))
    for sx in (-1, 1):              # the corner battens
        for sy in (-1, 1):
            wz.add(FP.board(rnd, H + 0.03, 0.074, 0.024, ends=(0.008, 0.004), splits=0, grain=1, knots=0, bites=1, at=(sx * (W / 2 - 0.02), sy * (D / 2 + 0.0255), H / 2 + 0.01), turn=(90, -90, 0)))
            wz.add(FP.board(rnd, H + 0.02, 0.07, 0.022, ends=(0.008, 0.004), splits=0, grain=1, knots=0, bites=1, at=(sx * (W / 2 + 0.0245), sy * (D / 2 - 0.03), H / 2 + 0.008), turn=(0, -90, 0)))
    w = D / 4
    for k in (0, 1, 3):             # the lid, one board gone
        y = -D / 2 + w * (k + 0.5)
        wx.add(FP.board(rnd, W + 0.05, w - 0.01, 0.026, ends=(0.012, 0.012), splits=3, grain=2, knots=1, at=(0.0, y, H + 0.026), turn=(rnd.uniform(-1.5, 1.5), 0, rnd.uniform(-1.4, 1.4) - (3.5 if k == 3 else 0))))
        for sx in (-1, 1):
            for e in (-0.028, 0.026):
                pins.append((sx * (W / 2 - 0.02), y + e, H + 0.042))
                dirs.append((0, 0, 1))
    dk.add(PD.slab([(-W / 2 + 0.02, -D / 2 + 0.02), (W / 2 - 0.02, -D / 2 + 0.02), (W / 2 - 0.02, D / 2 - 0.02), (-W / 2 + 0.02, D / 2 - 0.02)], H - 0.15, on='xy', at=(0, 0, H / 2 - 0.06)))
    sr = S('crate_straw', blend=0.001, detail=0.0022, color='#8a7a4a')      # packing straw, dragged out with whatever was taken
    for _ in range(46):
        x, y = rnd.uniform(-0.27, 0.27), rnd.uniform(0.015, 0.11)
        a, L = rnd.uniform(0, TAU), rnd.uniform(0.05, 0.13)
        z = H - 0.1 + rnd.uniform(0, 0.03)
        sr.add(PD.limb([(x, y, z), (x + math.cos(a) * L * 0.5, y + math.sin(a) * L * 0.35, z + rnd.uniform(0.0, 0.03)), (x + math.cos(a) * L, min(0.12, max(0.0, y + math.sin(a) * L * 0.6)), z + rnd.uniform(-0.01, 0.045))], [0.0055, 0.006, 0.004], blend=0.0008))
    for (x, y, z), a in (((0.2, -0.3, 0.004), 0.4), ((0.12, -0.36, 0.004), 2.0), ((0.36, -0.2, 0.004), 1.1), ((0.05, -0.33, 0.004), -0.4)):
        sr.add(PD.limb([(x, y, z), (x + math.cos(a) * 0.05, y + math.sin(a) * 0.05, z + 0.006), (x + math.cos(a) * 0.1, y + math.sin(a) * 0.1, z)], [0.005, 0.006, 0.004]))
    pr = S('crate_prised', blend=0.002, detail=0.0028, color='#66523a')     # the prised board, leaning where it was thrown
    pr.add(FP.board(rnd, W * 0.97, 0.112, 0.026, ends=(0.02, 0.05), splits=4, grain=3, knots=1, bites=2))
    nl.add(*FP.nails(pins, dirs, d=0.017))
    wood = dict(color='#6a5439', mud=1.1, mud_h=0.08, wear=0.55, tone=0.3)
    mx, my, mz = FP.lumber('crate_x', seed=33, axis='x', **wood), FP.lumber('crate_y', seed=34, axis='y', **wood), FP.lumber('crate_z', seed=35, axis='z', **wood)
    p = pr.mesh(mx)
    FP.place(p, (0.31, -0.43, 0.085), (0, math.degrees(-0.25), math.degrees(0.5)))
    pn = S('crate_bent_nails', blend=0.0008, detail=0.0018, color='#4a4743')
    pn.add(*[PD.limb([(x, y, -0.02), (x, y, 0.03), (x + 0.012, y, 0.05)], [0.008, 0.007, 0.004]) for x, y in ((-0.27, 0.02), (-0.268, -0.025), (0.24, 0.02))])
    iron = G.steel('crate_iron', color='#57534d', rust=1.2, blood=0.0, seed=36, edge=0.8, dirt=0.6)
    q = pn.mesh(iron)
    FP.place(q, (0.31, -0.43, 0.085), (0, math.degrees(-0.25), math.degrees(0.5)))
    return [wx.mesh(mx), wy.mesh(my), wz.mesh(mz), nl.mesh(iron, wear=0.004), dk.mesh(G.flat('crate_dark', '#0d0b09')), p, q,
            sr.mesh(FP.sward('straw', root='#4a3d22', color='#75653c', tip='#94814f', dead_share=0.0, h=0.5), wear=0.003)]


def wheel_():
    rnd = random.Random(65)
    at, rot = (0.0, 0.0, 0.1), (90 - math.degrees(0.1), math.degrees(0.12), 0)
    cut = FP.ground_in(_mat4(at, rot))
    rim, sp, iron = FP.wheel(rnd, 0.52, 10, 5, gone=(2, 7), arc=(math.degrees(0.9), math.degrees(5.6)), snapped=(0, 3, 9))
    a, b, c = S('wheel_rim', blend=0.002, detail=0.003, color='#52432f'), S('wheel_spokes', blend=0.002, detail=0.003, color='#52432f'), S('wheel_iron', blend=0.0015, detail=0.0028, color='#45423e')
    a.add(*rim, cut)
    b.add(*sp, cut)
    c.add(*iron, cut)
    wood = dict(color='#57452f', mud=1.4, mud_h=0.03, moss=0.3, wear=0.6, tone=0.28)
    obs = [a.mesh(FP.lumber('wheel_rim', seed=34, axis='rim', **wood)), b.mesh(FP.lumber('wheel_spoke', seed=37, axis='spoke', **wood)),
           c.mesh(G.steel('wheel_iron', color='#5a554f', rust=1.5, blood=0.0, seed=35, edge=0.5, dirt=0.7))]
    for o in obs:
        FP.place(o, at, rot)
    sh = S('wheel_shards', blend=0.002, detail=0.0026, color='#52432f')      # what broke off it
    sh.add(FP.board(rnd, 0.24, 0.05, 0.034, ends=(0.05, 0.03), splits=2, grain=1, knots=0, bites=1, at=(0.47, 0.05, 0.02), turn=(6, 4, 62)),
           FP.board(rnd, 0.15, 0.034, 0.03, ends=(0.05, 0.05), splits=1, grain=1, knots=0, bites=0, at=(0.42, -0.18, 0.016), turn=(0, 0, -20)))
    return obs + [sh.mesh(FP.lumber('wheel_shard', seed=39, axis='y', **wood))] + \
        tufts(rnd, [(0.1, 0.22), (-0.12, 0.2), (0.26, 0.05), (-0.24, -0.1), (0.05, -0.24), (0.31, 0.28), (-0.5, 0.18), (0.02, -0.52), (0.52, -0.05)], size=(0.8, 1.15))


def stump():
    rnd = random.Random(66)
    bk = S('stump_bark', blend=0.01, detail=0.0036, color='#3d3229')
    core = S('stump_wood', blend=0.003, detail=0.003, color='#7a6547')

    def R(a, z):                    # the trunk's radius: lobed, flaring to its roots
        lobes = 1.0 + 0.06 * math.cos(3 * a + 1.0) + 0.05 * math.cos(5 * a + 0.4)
        return (0.232 + 0.115 * max(0.0, 1 - z / 0.2) ** 2) * lobes
    zs = (0.0, 0.06, 0.13, 0.22, 0.32, 0.425)
    bk.add(PD.limb([(0, 0, z) for z in zs], [(2 * R(0.5, z) * 1.12,) * 2 + (0.03,) for z in zs], blend=0.02))
    roots = []
    for j, a in enumerate((-1.75, -0.75, 0.1, 1.2, 2.3, 3.5)):
        L = (0.3, 0.36, 0.3, 0.28, 0.34, 0.32)[j]
        w = rnd.uniform(-0.35, 0.35)
        pts = [(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.17), (math.cos(a) * 0.26, math.sin(a) * 0.26, 0.075), (math.cos(a + w * 0.3) * (0.26 + L * 0.45), math.sin(a + w * 0.3) * (0.26 + L * 0.45), 0.025),
               (math.cos(a + w) * (0.26 + L), math.sin(a + w) * (0.26 + L), -0.02)]
        roots.append(PD.limb(pts, [0.2, 0.13, 0.08, 0.03], blend=0.035))
        if j % 2 == 0:              # forks
            q = Vector(pts[2])
            roots.append(PD.limb([q, q + V(math.cos(a - 0.7) * 0.1, math.sin(a - 0.7) * 0.1, -0.012), q + V(math.cos(a - 0.9) * 0.2, math.sin(a - 0.9) * 0.2, -0.04)], [0.06, 0.042, 0.02], blend=0.02))
    bk.add(*roots)
    plates = []                     # the bark's plates: ropes of it running down and out over the roots, broken across
    for k in range(34):
        a = TAU * k / 34 + rnd.uniform(-0.04, 0.04)
        z = rnd.uniform(0.4, 0.455)
        while z > 0.03:
            h = rnd.uniform(0.07, 0.16)
            z1 = max(0.012, z - h)
            aa = [a + 0.07 * math.sin(3 * a + q * 14) for q in (z, (z + z1) / 2, z1)]
            w = rnd.uniform(0.026, 0.04)
            pts = [(math.cos(q) * R(q, u) * 1.03, math.sin(q) * R(q, u) * 1.03, u) for q, u in zip(aa, (z, (z + z1) / 2, z1))]
            plates.append(PD.limb(pts, [w * 0.6, w, w * 0.7], blend=0.006))
            z = z1 - rnd.uniform(0.0, 0.012)
    bk.add(PD.group(plates, on_surface=-0.004, blend=0.006))
    bk.add(PD.raise_(PD.ball((0, 0, 0.1), 1.6), by=0.006, rough=0.024, blend=0.02))
    bk.add(PD.cut(PD.limb([(0, 0, 0.37), (0, 0, 0.7)], (0.405, 0.39, 0.02)), blend=0.004))          # hollow where the wood shows
    # the standing rim: torn, one side higher
    for a, h in ((0.7, 0.13), (1.0, 0.2), (1.3, 0.11), (1.75, 0.06), (0.35, 0.05), (3.3, 0.045), (3.7, 0.03)):
        b = V(math.cos(a) * 0.22, math.sin(a) * 0.22, 0.36)
        bk.add(PD.limb([b, b + V(0.0, 0.0, 0.05 + h * 0.4), b + V(math.cos(a) * 0.016, math.sin(a) * 0.016, 0.05 + h)], [(0.085, 0.085, 0.04), (0.06, 0.06, 0.05), (0.008, 0.008, 0.02)], blend=0.01))
    bk.add(FP.ground())
    core.add(PD.limb([(0, 0, 0.34), (0, 0, 0.392)], (0.415, 0.4, 0.03)))
    for k in range(6):              # its rings, standing where the soft wood between has rotted
        r = 0.03 + 0.031 * k
        core.add(PD.raise_(PD.limb([(math.cos(q) * r * (1 + 0.05 * math.cos(2 * q)), math.sin(q) * r * (1 + 0.05 * math.sin(3 * q)), 0.41) for q in np.linspace(0, TAU, 17)[:-1]] + [(r * 1.05, 0, 0.41)], (0.011, 0.011, 0.09)), by=-0.005, blend=0.006))
    for a, L in ((-1.2, 0.2), (0.3, 0.17), (2.0, 0.19), (3.6, 0.15), (-2.2, 0.12)):               # and checked from the heart
        core.add(PD.cut(PD.limb([(0.012 * math.cos(a), 0.012 * math.sin(a), 0.43), (math.cos(a + 0.08) * L * 0.6, math.sin(a + 0.08) * L * 0.6, 0.43), (math.cos(a) * L, math.sin(a) * L, 0.43)], [(0.012, 0.012, 0.1), (0.009, 0.009, 0.09), (0.003, 0.003, 0.05)]), blend=0.002))
    for _ in range(11):             # the hinge it tore from: splinters
        a, r = rnd.uniform(0.5, 1.7), rnd.uniform(0.1, 0.19)
        b = V(math.cos(a) * r, math.sin(a) * r, 0.38)
        h = rnd.uniform(0.05, 0.16)
        core.add(PD.limb([b, b + V(0.004, 0.004, h * 0.6), b + V(rnd.uniform(-0.01, 0.015), 0.012, h)], [(0.036, 0.022, 0.03), (0.024, 0.014, 0.03), (0.004, 0.004, 0.01)], blend=0.003))
    core.add(PD.raise_(PD.ball((0, 0, 0.4), 0.6), by=0.004, rough=0.018, blend=0.01))
    bark = FP.rind('stump_bark', color='#4a3d31', seed=36, axis='z', moss=0.42, lichen=0.45, mud=0.8)
    b = bk.mesh(bark, wear=0.009)
    c = core.mesh(FP.lumber('stump_cut', color='#6a563b', seed=37, axis='rings', mud=0.0, wear=0.5, moss=0.2, dark=0.6), wear=0.006)
    fg = S('stump_fungus', blend=0.003, detail=0.0026, color='#a08a62')      # brackets
    for a, z, w in ((-1.95, 0.27, 0.1), (-1.72, 0.215, 0.13), (-2.1, 0.165, 0.085), (-1.55, 0.3, 0.07)):
        rr = R(a, z) + 0.008
        fg.add(PD.group([PD.ball((0, 0, 0), (w, w * 0.95, 0.024)), PD.ball((0, 0, 0.008), (w * 0.72, w * 0.7, 0.024), blend=0.004), PD.ball((0, 0, 0.015), (w * 0.4, w * 0.4, 0.022), blend=0.004),
                         PD.raise_(PD.ball((0, 0, 0), 0.2), by=0.0025, rough=0.016, blend=0.01)], at=(math.cos(a) * rr, math.sin(a) * rr, z), turn=(-9, 5, math.degrees(a) + 90)))
    ms = S('stump_moss', blend=0.006, detail=0.0032, color='#4b5326')
    ms.add(*FP.moss_on(FP.Skin(b), rnd, 26, (-0.45, 0.45, -0.45, 0.35), up=0.4, size=(0.04, 0.09), z0=0.03, thick=0.34, near=lambda p: math.hypot(p.x, p.y) > 0.21))
    return [b, c, fg.mesh(FP.soft('bracket', '#5a482e', '#8c7855', seed=8, speck=60.0, bump=1.5, edge=0.7)), ms.mesh(FP.moss(), wear=0.004)] + \
        tufts(rnd, around(rnd, 6, 0.44, 0.4, 170, 400), size=(0.7, 1.0))


def log():
    rnd = random.Random(67)
    bk, core = S('log_bark', blend=0.01, detail=0.0036, color='#3d3229'), S('log_wood', blend=0.003, detail=0.0032, color='#7a6547')
    zc = 0.165

    def ax(x):
        return V(x, 0.03 * math.sin(x * 3.0), zc + 0.006 * math.sin(x * 5))

    def R(x):
        return 0.172 * (1.0 - 0.12 * (x + 0.62)) * (1 + 0.03 * math.sin(x * 9))
    xs = np.linspace(-0.6, 0.6, 9)
    bk.add(PD.limb([ax(x) for x in xs], [(0.03, 2 * R(x) - 0.012, 2 * R(x) - 0.012) for x in xs]))
    plates = []
    for k in range(30):
        a = TAU * k / 30
        if math.sin(a) < -0.8:
            continue                # the underside is never seen
        x = -0.63 + rnd.uniform(0, 0.08)
        while x < 0.6:
            L = rnd.uniform(0.09, 0.2)
            x1 = min(0.62, x + L)
            w = rnd.uniform(0.025, 0.038)
            pts = []
            for q in (x, (x + x1) / 2, x1):
                aa = a + 0.09 * math.sin(q * 11 + k * 1.3)
                c = ax(q)
                pts.append((q, c.y + math.cos(aa) * R(q), c.z + math.sin(aa) * R(q)))
            plates.append(PD.limb(pts, [w * 0.55, w, w * 0.6], blend=0.006))
            x = x1 + rnd.uniform(0.0, 0.012)
    bk.add(PD.group(plates, on_surface=-0.004, blend=0.006), PD.raise_(PD.ball((0, 0, zc), 2.0), by=0.006, rough=0.024, blend=0.02))
    # where the bark has sloughed off
    bk.add(PD.cut(PD.group([PD.ball((0.13, -0.17, zc + 0.05), (0.3, 0.12, 0.14)), PD.ball((0.27, -0.16, zc + 0.03), (0.2, 0.1, 0.1)), PD.ball((0.0, -0.18, zc + 0.01), (0.16, 0.1, 0.09))], blend=0.01), blend=0.004))
    for x, a, L, r in ((-0.2, 0.95, 0.2, 0.052), (0.25, 2.2, 0.16, 0.045), (0.42, 0.5, 0.07, 0.05)):       # branch stubs, snapped
        d = V(0.15, math.cos(a), math.sin(a)).normalized()
        o = ax(x)
        bk.add(PD.limb([o + d * 0.1, o + d * 0.18, o + d * (0.16 + L)], [2.9 * r, 2.1 * r, 1.7 * r], blend=0.02))
        e = o + d * (0.16 + L)
        core.add(*[PD.limb([e - d * 0.03, e + d * rnd.uniform(0.02, 0.06) + V(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)) * r * 0.5], [r * 0.9, 0.006], blend=0.003) for _ in range(6)])
    bk.add(FP.ground())
    r0, r1 = R(-0.62) - 0.014, R(0.62) - 0.014
    core.add(PD.limb([ax(-0.63), ax(0.0), ax(0.63)], [(0.012, 2 * r0, 2 * r0), (0.012, 2 * R(0) - 0.026, 2 * R(0) - 0.026), (0.012, 2 * r1, 2 * r1)], blend=0.002))
    e = ax(-0.636)
    for k in range(5):              # the sawn end: its rings, its checks
        r = 0.022 + 0.027 * k
        core.add(PD.raise_(PD.limb([(e.x, e.y + math.cos(q) * r, e.z + math.sin(q) * r) for q in np.linspace(0, TAU, 15)], (0.05, 0.009, 0.009)), by=-0.004, blend=0.005))
    for a, L in ((0.6, 0.15), (2.4, 0.13), (-0.9, 0.14), (3.6, 0.1), (-2.0, 0.09)):
        core.add(PD.cut(PD.limb([(e.x, e.y, e.z), (e.x, e.y + math.cos(a) * L * 0.6, e.z + math.sin(a) * L * 0.6), (e.x, e.y + math.cos(a + 0.05) * L, e.z + math.sin(a + 0.05) * L)], [(0.07, 0.012, 0.012), (0.07, 0.009, 0.009), (0.05, 0.002, 0.002)]), blend=0.002))
    e = ax(0.63)
    for _ in range(26):             # the other end tore as it fell
        a, r = rnd.uniform(0, TAU), rnd.uniform(0.02, r1 - 0.016)
        b = V(0.6, e.y + math.cos(a) * r, e.z + math.sin(a) * r)
        core.add(PD.limb([b, b + V(rnd.uniform(0.05, 0.13) * (1.3 - r / r1 * 0.6), rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01))], [(0.03, 0.04, 0.03), (0.006, 0.004, 0.004)], blend=0.004))
    core.add(PD.raise_(PD.ball((0, 0, zc), 2.0), by=0.002, rough=0.016, blend=0.01), FP.ground())
    b = bk.mesh(FP.rind('log_bark', color='#47392d', seed=36, axis='x', moss=0.62, lichen=0.5, mud=0.8), wear=0.009)
    c = core.mesh(FP.lumber('log_cut', color='#665334', seed=38, axis='rings_x', mud=0.5, mud_h=0.04, wear=0.5, dark=0.5), wear=0.006)
    ms = S('log_moss', blend=0.006, detail=0.0034, color='#4b5326')
    ms.add(*FP.moss_on(FP.Skin(b), rnd, 44, (-0.6, 0.6, -0.14, 0.14), up=0.62, size=(0.045, 0.1), z0=0.2, thick=0.3))
    fg = S('log_fungus', blend=0.003, detail=0.0026, color='#a08a62')
    for x, a, w in ((-0.36, -0.42, 0.1), (-0.27, -0.62, 0.085), (-0.44, -0.72, 0.07), (0.46, -0.35, 0.08)):
        c_ = ax(x)
        fg.add(PD.group([PD.ball((0, 0, 0), (w, w, 0.022)), PD.ball((0, 0, 0.008), (w * 0.7, w * 0.7, 0.022), blend=0.004), PD.ball((0, 0, 0.014), (w * 0.38, w * 0.38, 0.02), blend=0.004),
                         PD.raise_(PD.ball((0, 0, 0), 0.2), by=0.0025, rough=0.016, blend=0.01)], at=(x, c_.y - math.cos(a) * (R(x) + 0.012), c_.z + math.sin(a) * R(x)), turn=(8, rnd.uniform(-8, 8), rnd.uniform(-20, 20))))
    obs = [b, c, ms.mesh(FP.moss(), wear=0.004), fg.mesh(FP.soft('bracket', '#5a482e', '#8c7855', seed=8, speck=60.0, bump=1.5, edge=0.7))]
    for o in obs:
        o.rotation_euler.z = 0.35
    return obs + tufts(rnd, [(-0.42, -0.4), (-0.1, -0.28), (0.3, -0.12), (-0.62, -0.02), (0.6, 0.42)], size=(0.8, 1.1))


def planks():
    rnd = random.Random(68)
    mat = FP.lumber('plank_wood', color='#5c4a34', seed=38, axis='x', mud=1.2, mud_h=0.016, wear=0.6, tone=0.3, moss=0.12)
    iron = G.steel('plank_iron', color='#57534d', rust=1.3, blood=0.0, seed=36, edge=0.8, dirt=0.6)
    obs = []
    for i, (x, y, L, yaw, tilt, z, w) in enumerate(((0.0, 0.05, 0.97, 0.3, 0.0, 0.018, 0.155), (-0.1, -0.18, 0.72, -0.5, 0.05, 0.047, 0.15), (0.2, 0.22, 0.52, 1.2, -0.04, 0.05, 0.145), (0.3, -0.3, 0.38, 0.1, 0.0, 0.018, 0.14))):
        s = S(f'plank_{i + 1}', blend=0.002, detail=0.0026, color='#66523a')
        s.add(FP.board(rnd, L, w, 0.031, ends=((0.06, 0.02), (0.035, 0.07), (0.015, 0.05), (0.04, 0.03))[i], splits=2, grain=4, knots=2, bites=2, deep=0.0026))
        for sg in (-1, 1):          # the broken ends stand in splinters
            for _ in range(2):
                yy = rnd.uniform(-0.42, 0.42) * w
                q = sg * (L / 2 - 0.05)
                s.add(PD.limb([(q, yy, 0), (q + sg * rnd.uniform(0.05, 0.09), yy + rnd.uniform(-0.008, 0.008), rnd.uniform(-0.004, 0.012))], [(0.04, 0.02, 0.02), (0.006, 0.003, 0.003)], blend=0.003))
        ob = s.mesh(mat, wear=0.006)
        at, rot = (x, y, z), (0, math.degrees(tilt), math.degrees(yaw))
        FP.place(ob, at, rot)
        obs.append(ob)
        n = S(f'plank_nails_{i + 1}', blend=0.0008, detail=0.0018, color='#4a4743')
        n.add(*FP.nails([(e * (L / 2 - 0.09), yy, 0.017) for e in (-1, 1) for yy in (-0.04, 0.038)][: 3 + i % 2], d=0.018))
        if i < 2:                   # one drawn half out and bent
            n.add(PD.limb([(0.06, 0.03, 0.0), (0.06, 0.03, 0.045), (0.085, 0.036, 0.062)], [0.009, 0.008, 0.007]), PD.ball((0.09, 0.037, 0.064), (0.008, 0.019, 0.019)))
        nb = n.mesh(iron, wear=0.004)
        FP.place(nb, at, rot)
        obs.append(nb)
    return obs + tufts(rnd, [(-0.42, 0.0), (-0.3, 0.12), (0.12, -0.1), (0.42, 0.02), (0.04, -0.34)], size=(0.6, 0.95))


def reeds():
    rnd = random.Random(69)
    mat = FP.sward('reed', root='#22230f', color='#484722', tip='#857849', dead='#7d6a3c', dead_share=0.35, h=0.75)
    kinds = []
    for k in range(4):
        s = S(f'reed_clump_{k + 1}', blend=0.0015, detail=0.0026, color='#6a6236')
        r2 = random.Random(70 + k)
        n = (9, 10, 8, 11)[k]
        for j in range(n):
            az = TAU * j / n * 1.7 + r2.uniform(-0.5, 0.5)
            b = 0.03 * math.sqrt(r2.random())
            u = j / (n - 1)
            s.add(FP.leaf(r2, (math.cos(az) * b, math.sin(az) * b, 0), az, (0.82 - 0.45 * u) * r2.uniform(0.85, 1.08), 0.024 * r2.uniform(0.8, 1.1), 0.03 + 0.16 * u, r2.uniform(0.15, 0.55) + 0.9 * u * r2.random(), t=0.0058, n=6))
        kinds.append(s.mesh(mat, wear=0.004))
    obs = []
    st = S('reed_stems', blend=0.001, detail=0.0024, color='#6a6236')
    hd = S('reed_heads', blend=0.003, detail=0.0026, color='#5a4028')
    sp = S('reed_spikes', blend=0.001, detail=0.0024, color='#8a7a4a')
    spots = [(0.0, 0.0)] + [(math.cos(a) * r, math.sin(a) * r) for a, r in ((k * 2.4, 0.075 + 0.014 * k) for k in range(11))]
    used = set()
    for i, (x, y) in enumerate(spots):
        k = i % 4
        ob = kinds[k] if k not in used else FP.copy(kinds[k])
        used.add(k)
        obs.append(FP.place(ob, (x, y, 0), (0, 0, rnd.uniform(0, 360)), rnd.uniform(0.78, 1.08)))
        if i in (3, 8):
            continue
        for _ in range(1 + (i % 4 == 0)):
            o = V(x + rnd.uniform(-0.03, 0.03), y + rnd.uniform(-0.03, 0.03), 0)
            tip = o + V(rnd.gauss(0, 0.05), rnd.gauss(0, 0.05), rnd.uniform(0.6, 0.94))
            m_ = (o + tip) / 2 + V(rnd.gauss(0, 0.012), rnd.gauss(0, 0.012), 0)
            st.add(PD.limb([o, m_, tip], [0.0125, 0.011, 0.009]))
            d = (tip - m_).normalized()
            L = rnd.uniform(0.11, 0.15)
            hd.add(PD.group([PD.limb([tip, tip + d * L * 0.5, tip + d * L], [0.04, 0.045, 0.04]), PD.raise_(PD.ball(tip + d * L / 2, 0.2), by=0.0018, rough=0.009, blend=0.006)]))
            if i % 3 == 0:          # gone to fluff
                hd.add(*[PD.ball(tip + d * L * rnd.uniform(0.3, 1.0) + V(rnd.uniform(-1, 1), rnd.uniform(-1, 0.4), 0) * 0.02, rnd.uniform(0.02, 0.034), blend=0.006) for _ in range(7)])
            sp.add(PD.limb([tip + d * L, tip + d * (L + 0.035), tip + d * (L + 0.075)], [0.0095, 0.0075, 0.004]))
    return obs + [st.mesh(FP.sward('reed_stem', root='#3a3719', color='#6e6535', tip='#9a8c52', dead_share=0.2, h=0.7), wear=0.004),
                  hd.mesh(FP.soft('reed_head', '#2c1e15', '#563f2b', seed=42, speck=170.0, bump=4.0, edge=0.5), wear=0.004),
                  sp.mesh(FP.sward('reed_spike', root='#7d6a3c', color='#8d7a48', tip='#a8935a', dead_share=0.0, h=1.2))]


def fern():
    rnd = random.Random(70)
    kinds = []
    for k in range(4):
        r2 = random.Random(80 + k)
        s = S(f'frond_{k + 1}', blend=0.001, detail=0.0023, color='#3a4a26')
        s.add(*FP.frond(r2, 0.6, (0.3, 0.26, 0.34, 0.22)[k], pairs=(12, 11, 13, 10)[k], wide=(0.33, 0.36, 0.3, 0.34)[k], droop=(0.62, 0.72, 0.56, 0.8)[k], turn=(0.12, -0.16, 0.05, 0.24)[k]))
        kinds.append(s)
    mats = [FP.sward('fern', root='#1b2614', color='#26361a', tip='#465628', dead='#5e5230', dead_share=0.1, h=0.6, seed=43, flat=True),
            FP.sward('fern_old', root='#2a2716', color='#473d22', tip='#6b5a35', dead='#6b5530', dead_share=0.4, h=0.6, seed=44, flat=True)]
    obs, used = [], {}
    n = 17
    for j in range(n):
        inner = j >= 11
        b = 360.0 * j / 11 + rnd.uniform(-9, 9) if not inner else 360.0 * (j - 11) / 6 + 24 + rnd.uniform(-12, 12)
        k = rnd.randrange(4)
        old = j in (2, 8)
        if (k, old) not in used:
            used[k, old] = kinds[k].mesh(mats[old], wear=0.004)
            ob = used[k, old]
        else:
            ob = FP.copy(used[k, old])
        c = rnd.uniform(0.74, 1.0) * (0.72 if inner else 1.0) * (0.86 if old else 1.0)
        FP.place(ob, (0, 0, 0.0 if not inner else 0.01), (rnd.uniform(22, 34) if inner else (-6 if old else rnd.uniform(-1, 9)), 0, b), c)
        obs.append(ob)
    cr = S('fern_crown', blend=0.003, detail=0.0026, color='#5a4428')         # the crown, and this year's croziers
    cr.add(PD.ball((0, 0, 0.0), (0.11, 0.11, 0.07)))
    for i in range(26):
        a, r = rnd.uniform(0, TAU), rnd.uniform(0.0, 0.055)
        cr.add(PD.limb([(math.cos(a) * r, math.sin(a) * r, 0.0), (math.cos(a) * (r + 0.014), math.sin(a) * (r + 0.014), rnd.uniform(0.035, 0.06))], [0.013, 0.005], blend=0.002))
    for a, h in ((-1.4, 0.17), (-2.3, 0.13), (-0.5, 0.15)):
        o = V(math.cos(a) * 0.03, math.sin(a) * 0.03, 0.02)
        d = V(math.cos(a), math.sin(a), 0)
        pts = [o, o + V(0, 0, h * 0.6) + d * 0.012, o + V(0, 0, h) + d * 0.02]
        c = pts[-1] + d * 0.021
        pts += [c + (d * -math.cos(q) + V(0, 0, 1) * math.sin(q)) * (0.021 - 0.0028 * i) for i, q in enumerate((0.9, 1.9, 2.9, 3.9, 4.9, 5.9))]
        cr.add(PD.limb(pts, [0.013, 0.012, 0.012, 0.013, 0.013, 0.013, 0.012, 0.011, 0.01], blend=0.001))
    obs.append(cr.mesh(FP.soft('fern_crown', '#3a2c18', '#7a6a38', seed=45, speck=130.0, bump=3.0, edge=0.5), wear=0.004))
    return obs + tufts(rnd, [(0.12, -0.3), (-0.22, -0.26), (0.3, 0.05)], size=(0.5, 0.8))


def tussock(n):
    """Rough grass standing alone: three or four big tussocks run together, bleached at the tips, gone to seed."""
    rnd = random.Random(150 + n)
    mat = FP.sward('tussock', root='#1c1f0f', color='#3d401f', tip='#7d7443', dead='#8a7647', dead_share=0.4, h=0.34)
    obs, kinds = [], []
    for k in range(3):
        s = S(f'tussock_{k + 1}', blend=0.001, detail=0.0024, color='#5a5a30')
        s.add(*FP.tuft(random.Random(160 + k), n=(34, 26, 30)[k], h=((0.14, 0.4), (0.12, 0.33), (0.16, 0.46))[k], w=0.019, base=0.055, lean=(0.05, 0.85), curl=(0.4, 1.4)))
        kinds.append(s.mesh(mat, wear=0.004))
    spots = (((0.0, 0.02, 1.0), (-0.2, -0.09, 0.8), (0.21, -0.05, 0.86), (0.05, -0.2, 0.62)), ((-0.09, 0.05, 0.92), (0.13, -0.08, 1.0), (-0.24, -0.16, 0.6)))[n - 1]
    for i, (x, y, c) in enumerate(spots):
        ob = kinds[(i + n) % 3] if i < 3 else FP.copy(kinds[(i + n) % 3])
        obs.append(FP.place(ob, (x, y, 0), (0, 0, rnd.uniform(0, 360)), c) or ob)
    sd = S(f'tussock_seed_{n}', blend=0.002, detail=0.0024, color='#8a7a4a')
    for _ in range(9):                  # last summer's seed heads, on bent stalks
        x, y, c = rnd.choice(spots)
        a, h = rnd.uniform(0, TAU), rnd.uniform(0.38, 0.52) * c
        d = V(math.cos(a), math.sin(a), 0)
        o = V(x, y, 0)
        tip = o + d * h * 0.42 + V(0, 0, h)
        sd.add(PD.limb([o, o + d * h * 0.12 + V(0, 0, h * 0.6), tip], [0.009, 0.0075, 0.0055]),
               *[PD.ball(tip + d * 0.016 * j + V(rnd.uniform(-1, 1) * 0.006, rnd.uniform(-1, 1) * 0.006, 0.006 - 0.007 * j * j * 0.3), (0.02, 0.02, 0.024), blend=0.004) for j in range(4)])
    obs.append(sd.mesh(FP.sward('tussock_seed', root='#5b522c', color='#85784a', tip='#a3935c', dead_share=0.2, h=0.5), wear=0.004))
    return obs + tufts(rnd, [(-0.34, 0.03), (0.34, -0.18), (-0.06, -0.33), (0.3, 0.12)], size=(0.7, 1.05))


def bramble():
    """A knot of bramble: long arching canes rooting where they touch down, hooked with thorns, a few leaves held on."""
    rnd = random.Random(171)
    cn, th = S('bramble_canes', blend=0.003, detail=0.0026, color='#4a3528'), S('bramble_thorns', blend=0.001, detail=0.002, color='#6b5140')
    lf = [S(f'bramble_leaf_{k + 1}', blend=0.001, detail=0.0024, color='#3a4224') for k in range(3)]
    for k, s in enumerate(lf):          # three leaflets to a stalk
        s.add(*[FT.leaf(random.Random(180 + k), (0, 0.02, 0), V(math.sin(a), math.cos(a), 0.12), L, w=0.62, lobes=0, t=0.005, curl=0.3) for a, L in ((0.0, 0.1), (1.05, 0.08), (-1.05, 0.08))])
    lm = [FP.sward('bramble_leaf', root='#1c2212', color='#2e3a1d', tip='#4f5a2c', dead='#5e2f1c', dead_share=0.3, h=0.3, seed=61, flat=True),
          FP.sward('bramble_leaf_old', root='#24160e', color='#43231a', tip='#5e3524', dead='#6b5530', dead_share=0.3, h=0.3, seed=62, flat=True)]
    done, obs = {}, []
    for c in range(13):
        a = TAU * c / 13 + rnd.uniform(-0.2, 0.2)
        o = V(rnd.uniform(-0.1, 0.1), rnd.uniform(-0.08, 0.08), -0.01)
        L, H = rnd.uniform(0.32, 0.52), rnd.uniform(0.2, 0.42)
        d, side = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0) * rnd.uniform(-0.12, 0.12)
        P = [o + d * L * u + side * math.sin(u * math.pi) + V(0, 0, H * 4 * u * (1 - u) * (1.25 - 0.5 * u)) for u in np.linspace(0, 1.0, 9)]
        r = rnd.uniform(0.0105, 0.015)
        cn.add(PD.limb(P, [2 * r * (1.15 - 0.55 * i / 8) for i in range(9)], blend=0.002))
        for i in range(8):
            for q in (0.25, 0.75):
                p, t = P[i].lerp(P[i + 1], q), (P[i + 1] - P[i]).normalized()
                n_ = t.cross(V(rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
                th.add(PD.limb([p + n_ * r * 0.6, p + n_ * (r + 0.011) - t * 0.002, p + n_ * (r + 0.02) - t * 0.009], [0.0095, 0.006, 0.003]))
                if i > 1 and rnd.random() < 0.17:
                    k, old = rnd.randrange(3), rnd.random() < 0.25
                    if (k, old) not in done:
                        done[k, old] = ob = lf[k].mesh(lm[old], wear=0.004)
                    else:
                        ob = FP.copy(done[k, old])
                    FP.place(ob, p + V(0, 0, 0.004), (rnd.uniform(-35, 25), rnd.uniform(-25, 25), rnd.uniform(0, 360)), rnd.uniform(0.6, 0.95))
                    obs.append(ob)
    m = FP.rind('bramble_cane', color='#4a3a34', seed=63, axis='x', moss=0.1, lichen=0.15, mud=0.6)
    return obs + [cn.mesh(m, wear=0.004), th.mesh(FP.soft('bramble_thorn', '#33231d', '#6b5647', seed=64, speck=90.0, bump=1.0, edge=0.4), wear=0.003)] + \
        tufts(rnd, [(-0.2, -0.2), (0.16, -0.24), (0.36, 0.0), (-0.36, 0.06), (0.0, -0.1)], size=(0.8, 1.2))


def puddle():
    """Standing water in a rut: a dark still sheet in a rim of churned mud, a few stones and tussocks at its edge."""
    rnd = random.Random(172)
    mud = S('puddle_mud', blend=0.02, detail=0.0042, color='#3a3024')
    pts = []
    for k in range(26):
        a = TAU * k / 26
        w = 1.0 + 0.09 * math.sin(2 * a + 1.0) + 0.07 * math.sin(3 * a) + 0.04 * math.sin(7 * a)
        pts.append(V(0.47 * w * math.cos(a), 0.36 * w * math.sin(a), 0.0))
        mud.add(PD.ball(pts[-1], (rnd.uniform(0.1, 0.16), rnd.uniform(0.09, 0.14), rnd.uniform(0.028, 0.06))))
    mud.add(PD.raise_(PD.ball((0, 0, 0), 2.0), by=0.006, rough=0.03, blend=0.02), FP.ground())
    water = _pool('puddle_water', [(0.0, 0.0, 0.46, 0.35), (-0.1, 0.05, 0.36, 0.29), (0.12, -0.04, 0.33, 0.28)], mat=T.water(), family='deco', color='#11161a', t=0.016)
    st = S('puddle_stones', blend=0.004, detail=0.003, color='#66635b')
    for x, y, s_ in ((-0.44, -0.16, 0.13), (-0.33, -0.27, 0.08), (0.42, 0.17, 0.11), (0.48, -0.06, 0.07), (0.13, 0.06, 0.09), (-0.12, -0.35, 0.06)):
        st.add(FP.rock(rnd, (s_, s_ * 0.85, s_ * 0.6), at=(x, y, s_ * 0.14), yaw=rnd.uniform(0, 3), tilt=rnd.uniform(-10, 10), planes=8, nicks=6, edge=0.003, cracks=0, flat=0.76))
    st.add(FP.ground())
    return [mud.mesh(T.earth('puddle_mud', color='#2a2118')), water, st.mesh(T.stone('puddle_stone', color='#66625a', color2='#403e39', moss=0.3, lichen=0.3, seed=99, scale=1.6, mud_h=0.05), wear=0.008)] + \
        tufts(rnd, [(-0.5, 0.02), (-0.46, 0.15), (0.45, 0.28), (0.36, 0.33), (0.3, -0.35)], size=(0.75, 1.15))


def blood():
    """Where somebody bled: one pool, the smear of a body dragged off it, drops flung clear."""
    return [_pool('blood_stain', [(-0.06, 0.02, 0.27, 0.21), (0.12, -0.08, 0.17, 0.13), (-0.2, 0.12, 0.13, 0.1), (0.27, -0.13, 0.12, 0.055), (0.41, -0.18, 0.1, 0.035), (0.52, -0.23, 0.05, 0.02),
                                  (-0.34, -0.07, 0.035, 0.03), (-0.28, -0.19, 0.045, 0.035), (-0.12, -0.27, 0.028, 0.025), (0.07, 0.27, 0.035, 0.03), (0.2, 0.2, 0.024, 0.02), (-0.4, 0.09, 0.022, 0.02), (0.05, -0.3, 0.02, 0.018)], mat=T.gore('blood_old', color='#330806', seed=47), family='deco')]


def ash():
    """A dead fire: a bed of grey ash in a broken ring of stones, charred ends lying in it."""
    rnd = random.Random(174)
    bed = S('ash_bed', blend=0.02, detail=0.004, color='#6b6761')
    for _ in range(30):
        a, r = rnd.uniform(0, TAU), 0.27 * math.sqrt(rnd.random())
        bed.add(PD.ball((r * math.cos(a), 0.85 * r * math.sin(a), 0.0), (rnd.uniform(0.09, 0.17), rnd.uniform(0.08, 0.15), rnd.uniform(0.03, 0.075))))
    bed.add(PD.raise_(PD.ball((0, 0, 0), 2.0), by=0.008, rough=0.02, blend=0.015), FP.ground())
    st = S('ash_stones', blend=0.004, detail=0.003, color='#66635b')
    for k in range(10):
        if k in (3, 8):                 # two kicked out of the ring
            continue
        a, s_ = TAU * k / 10 + rnd.uniform(-0.1, 0.1), rnd.uniform(0.11, 0.17)
        st.add(FP.rock(rnd, (s_, s_ * 0.8, s_ * 0.75), at=(0.35 * math.cos(a), 0.3 * math.sin(a), s_ * 0.2), yaw=a, tilt=rnd.uniform(-12, 12), planes=9, nicks=8, edge=0.004, cracks=1, flat=0.76))
    st.add(FP.rock(rnd, (0.13, 0.11, 0.09), at=(0.5, -0.12, 0.025), yaw=0.6, planes=9, nicks=8, edge=0.004, cracks=0, flat=0.76), FP.ground())
    lg = S('ash_brands', blend=0.004, detail=0.003, color='#1c1917')
    for (x0, y0), (x1, y1), z1, d in (((-0.2, -0.12), (0.12, 0.05), 0.075, 0.062), ((0.22, -0.13), (-0.03, 0.06), 0.095, 0.056), ((0.02, 0.23), (0.02, -0.02), 0.085, 0.05), ((-0.25, 0.1), (-0.07, 0.03), 0.05, 0.042)):
        o, e = V(x0, y0, 0.035), V(x1, y1, z1)
        lg.add(PD.limb([o, o.lerp(e, 0.5) + V(0, 0, 0.006), e], [d, d * 0.94, d * 0.5], blend=0.003))
        t = (e - o).normalized()
        for j in range(5):              # charred into squares
            p = o.lerp(e, 0.3 + 0.14 * j)
            lg.add(PD.raise_(PD.limb([p + t.cross(V(0, 0, 1)) * d * 0.7, p + V(0, 0, d * 0.55), p - t.cross(V(0, 0, 1)) * d * 0.7], (0.008, 0.02, 0.02)), by=-0.004, blend=0.003))
    lg.add(FP.ground())
    return [bed.mesh(FP.soft('ash', '#35322f', '#66625c', seed=66, speck=60.0, bump=3.0, edge=0.5)),
            st.mesh(T.stone('ash_stone', color='#5c5851', color2='#2b2927', moss=0.0, lichen=0.15, seed=101, scale=1.6, mud_h=0.05), wear=0.008),
            lg.mesh(FP.soft('char', '#0f0d0c', '#5d5853', seed=67, speck=70.0, bump=3.0, edge=0.7))] + tufts(rnd, [(-0.46, -0.1), (0.42, 0.24), (-0.36, 0.28)], size=(0.6, 0.9))


DECO = dict(bones=bones, skull=skull_, barrel=barrel, crate=crate, wheel=wheel_, stump=stump, log=log, plank=planks, reeds=reeds, fern=fern,
            bramble=bramble, puddle=puddle, blood=blood, ash=ash)


def deco(kind, n=1):
    parts = rocks(n) if kind == 'rock' else tussock(n) if kind == 'tuft' else DECO[kind]()
    return _scaled(parts, FIG, turn=18.0 if kind == 'crate' else 0.0, at=(-0.07, 0.0) if kind == 'crate' else (0.0, 0.0))


BIG = dict(menhir=menhir, nest=nest, wagon=wagon, cache=cache, corpse=corpse)


def build(v):
    M.set_mode(revenant=False)
    kind = v['kind']
    if kind in BIG:
        return BIG[kind](v.get('n', 1))
    return deco(kind, v.get('n', 1))
