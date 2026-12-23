"""HUSK. Wave 2, asset #6: the Blight-risen dead, the most common foe on the board (seven of the eight contract pools,
four doctrines).

Brief (in the Line-Breaker's register): the dead the Blight gets up again before it has made anything of them. A
corpse in what it was buried or killed in, hunched from the small of the back, head hanging, one foot dragged after
the other; a war axe trailing from one hand, its head on the ground behind. Flesh gone the grey-green of rot, livid
where the blood pooled, split to the bone in places; eyes burning blight-violet. Rags of a shirt torn open down the
breast and breeches torn off below the knee, a burial shroud hanging in tatters from the shoulders, bare feet black
with grave dirt. At 26 px a Husk is the hunch, the dragging axe and two violet points.

A foe ships whole sprites (ASSETS.md, the enemy plan): both forms, two looks each (a corpse's look: its head from the
enemy pool, its wounds, its rags), and the tier looks of TIER_UPGRADES: Ironbound (scrap plate lashed on: a rusted
breastplate, a pauldron) and Bloated (swollen on the body dial, the belly split and glowing).

Every part is written here as 3D Builds shapes (gb/forms_risen.py: the flesh, the rags, the shroud) into art/builds/husk,
one part per material, on the company's body posed (Frame.hunch) and starved (FR.GAUNT), in the corpse materials
(mat.set_mode corpse: grave-earth and rot, violet in the flesh's fissures and the eyes). The axe is not modelled: it is
the 2D picture art/weapons keeps, and the right fist trails, closed on nothing, where its haft is.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import forms_risen as FR
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
lerp = FB.lerp
FAMILY = 'husk'

# Corpse mode throughout (build sets it), but no revenant flag: the violet back-light is the company's risen, whose
# ring is violet; a foe's side is its ring (green for the undead), and its Blight is in its eyes and its flesh.
VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_husk_{_n}_{_f}'] = dict(sex=_sex, n=_n)
    for _tag in ('ironbound', 'bloated'):
        VARIANTS[f'foe_husk_{_tag}_1_{_f}'] = dict(sex=_sex, n=1, tag=_tag)

GRIP_DIR = (-0.12, 0.52, -0.85)     # what the trailing fist is closed along: down and back to the ground

BLOAT = dict(tw=[0.02, 0.04, 0.06, 0.08, 0.09, 0.08, 0.05, 0.025, 0.01, 0.0, 0.0],      # body.U levels, m
             tf=[0.03, 0.06, 0.1, 0.14, 0.16, 0.13, 0.07, 0.03, 0.0, 0.0, 0.0],
             tb=[0.01, 0.02, 0.03, 0.03, 0.03, 0.03, 0.02, 0.01, 0.0, 0.0, 0.0],
             arm=[0.014, 0.012, 0.012, 0.007], leg=[0.024, 0.02, 0.014, 0.014, 0.007], neck=0.012)

# (shirt, breeches) per look, dark against the grey-green flesh: brown wool over near-black; peat-dark over grey-black
RAGS = {1: ('#5d4b38', '#37322b'), 2: ('#4e4530', '#353532')}
DROOP = 14.0                        # degrees the head hangs, about the base of its neck
DROOP_AT = (0.0, 0.03, -0.17)       # (head space)
LOOSE = {'m': {'knot': 'crop', 'tail': 'crop'},                     # the dead's hair: whatever tied it has rotted
         'f': {'knot': 'long', 'bun': 'long', 'tail': 'long'}}


def pose(sex, n=1, tag=None):
    """The shamble: hunched from the small of the back, the hips sunk, the left foot dragged ahead; the axe trailing
    from the right fist; the left arm hanging from its shoulder, loose."""
    f = BD.form(0.0 if sex == 'male' else 1.0, BLOAT if tag == 'bloated' else FR.GAUNT[sex])
    fr = BD.Frame(f)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=26.0 + 4.0 * (n - 1), pivot=1.0, drop=0.045 * hf, stride=0.13 * hf)
    J = fr.joints
    sh_r, sh_l = J['sh_r'], J['sh_l']
    fr.reach('r', (sh_r[0] - 0.08, sh_r[1] + 0.1 * hf, 0.66 * hf), pole=(-0.3, 0.6, -1.0),
             grip=np.array(GRIP_DIR, np.float32))
    fr.reach('l', (sh_l[0] + 0.035, sh_l[1] - 0.05 * hf, sh_l[2] - 0.52 * hf), pole=(0.3, 0.8, -1.0))
    return fr


def _droop(H):
    """A head frame with the head hung forward about the base of its neck."""
    return (H @ Matrix.Translation(Vector(DROOP_AT)) @ Matrix.Rotation(math.radians(DROOP), 4, 'X')
            @ Matrix.Translation(-Vector(DROOP_AT)))


def head_frame(sex, portrait=False):
    return _droop(pose(sex).head_frame(portrait))


def corpse_look(look):
    """A look as the dead wear it: hair come loose where it was tied."""
    loose = LOOSE[look['form']].get(look['style'])
    return dict(look, style=loose) if loose else look


def _tear(at, a, z, w, h, seed=0):
    """A hole rotted and torn through cloth: a ragged cut round the point at angle a and height z (a hang's sampler)."""
    rnd = np.random.default_rng(seed)
    out = [PD.ball(tuple(at(a, z)[0]), (w * 0.8, 0.09, h * 0.8))]
    for k in range(7):
        q = 2.0 * math.pi * k / 7 + rnd.uniform(-0.3, 0.3)
        p = at(a, z)[0]
        e = rnd.uniform(0.42, 0.66)
        out.append(FB.limb([p, p + Vector((math.cos(q) * w * e * 0.6, 0.0, math.sin(q) * h * e * 0.7)), p + Vector((math.cos(q) * w * e, 0.0, math.sin(q) * h * e))],
                           [(w * 0.4, 0.1, w * 0.4), (w * 0.26, 0.1, w * 0.26), (0.006, 0.1, 0.006)]))
    return PD.cut(PD.group(out, blend=0.004), blend=0.002)

def _burst(W, seed):
    """The bloated belly split down the front and pitted with boils: (cuts and lips for the flesh, what glows in them)."""
    rnd = np.random.default_rng(seed)
    hf = W.hf
    z1, w1, d1, y1 = W.sec(1.1)
    c, r = np.array((0.0, y1 - d1 * 0.42, 1.085 * hf)), np.array((0.86 * w1, 0.65 * d1, 0.15 * hf))        # the belly's ball (Dead.trunk)

    def on(a, u, lift=0.0):
        """The skin of the belly at angle a and height u, in the figure, and the way out of it."""
        z, w, d, y = W.sec(u)
        q = math.radians(a)
        dv = np.array((math.cos(q), math.sin(q), 0.0))
        t = 1.0 / math.sqrt((dv[0] / w) ** 2 + (dv[1] / d) ** 2)
        o = np.array((0.0, y, z))
        A_, B_, C_ = ((dv / r) ** 2).sum(), 2 * (dv * (o - c) / r ** 2).sum(), (((o - c) / r) ** 2).sum() - 1.0
        disc = B_ * B_ - 4 * A_ * C_
        if disc > 0:
            t = max(t, (-B_ + math.sqrt(disc)) / (2 * A_))
        p = o + dv * (t + lift)
        P, Q = W.world(p, 'upper'), W.world(p + dv, 'upper')
        return P, (Q - P).normalized()
    flesh, glow = [], []
    main = [(-104, 1.335), (-97, 1.305), (-101, 1.27), (-92, 1.235), (-97, 1.195), (-91, 1.16), (-94, 1.12)]
    for path, wd in ((main, 1.0), ([(-98, 1.285), (-88, 1.298), (-79, 1.288), (-70, 1.3)], 0.3), ([(-94, 1.215), (-107, 1.2), (-116, 1.21)], 0.34), ([(-93, 1.225), (-82, 1.205), (-76, 1.18)], 0.3), ([(-100, 1.3), (-112, 1.315), (-119, 1.3)], 0.26)):
        k = len(path)
        ds = [(0.004 + 0.021 * math.sin(math.pi * (i + 0.15) / (k - 0.7))) * wd * (1.0 + 0.25 * (-1) ** i) for i in range(k)]
        for sgn in (-1.0, 1.0):         # the lips of the split, curling back
            flesh.append(FB.limb([on(a + sgn * (2.6 * wd + 60 * ds[i]) if wd == 1.0 else a, u + (0.0 if wd == 1.0 else sgn * (0.006 + 0.4 * ds[i])), -0.001)[0] for i, (a, u) in enumerate(path)], [0.013 * (0.6 + 0.4 * wd)] * k, blend=0.008))
        flesh.append(PD.cut(FB.limb([on(a, u, 0.004)[0] for a, u in path], [max(0.0065, e * 1.3) for e in ds]), blend=0.003))
        glow.append(FB.limb([on(a, u, -0.006)[0] for a, u in path], [max(0.006, e * 1.05) for e in ds]))
    placed = []
    while len(placed) < 11:             # boils, in clusters round it
        a, u = -90.0 + rnd.uniform(-62.0, 62.0), rnd.uniform(1.12, 1.34)
        if abs(a + 95.0) < 11 or any(abs(a - b) * 0.0045 + abs(u - q) < 0.05 for b, q in placed):
            continue
        placed.append((a, u))
        d = rnd.uniform(0.018, 0.034)
        p, nv = on(a, u)
        flesh.append(PD.ball(tuple(p - nv * 0.004), d * 1.75, blend=0.014))
        flesh.append(PD.cut(PD.ball(tuple(p + nv * d * 0.62), d * 1.12), blend=0.002))
        glow.append(PD.ball(tuple(p + nv * d * 0.34), d))
    return flesh, glow


def _scrap(W, S, seed, cloth):
    """Ironbound: scrap plate lashed over the rags: half a breastplate and the lame that hung under it, a pauldron off
    somebody else, an iron knee, rope and a strap to hold them, rags (of the material `cloth`) stuffed under the edge to
    make it fit. Returns the parts."""
    hf = W.hf
    scrap = G.steel('scrap', color='#7b736c', rough=0.5, rust=0.75, blood=0.2, seed=seed + 4, edge=1.35, dents=0.35, dirt=0.55, pits=1.2)
    scrap2 = G.steel('scrap_dark', color='#524d4a', rough=0.55, rust=1.1, blood=0.3, seed=seed + 5, edge=1.0, dents=0.35, dirt=0.6, pits=1.2)
    strap_m = G.leather('scrap_strap', color='#4a3624', mud=1.0, seed=41)
    nail_m = G.steel('scrap_nail', color='#6b5a48', rust=1.0, blood=0.0, seed=14, edge=1.0)
    rope_m = G.cloth('scrap_rope', color='#857758', blood=0.1, mud=0.6, grime=0.8, seed=62)
    pl, dk, st, nl, rp = (S(k, b, d, c, 'ironbound') for k, b, d, c in (('plate', 0.003, 0.0026, '#6a6763'), ('plate_dark', 0.002, 0.0026, '#4b4a49'), ('strap', 0.0025, 0.0024, '#4a3624'),
                                                                        ('nails', 0.001, 0.0016, '#6b5a48'), ('lashing', 0.002, 0.0022, '#857758')))
    nails = []
    # half a breastplate, and the lame that hung under it: shells round the front of him in the trunk's own space
    _z, w0, d0, y0 = W.sec(1.36)
    room = 0.026 if W.f['bust'] > 0.3 else 0.0        # over her shirt, which is not torn open in front

    def shell(k, c, u0, u1, top, bot, extra=(), thick=0.013):
        """A plate over the front between heights u0 and u1, k times the chest's width, c off it; top(t), bot(t): its
        edges' heights at t of its width. Returns (shapes, sampler(t, u, lift) -> a point in 'upper' space)."""
        us = np.linspace(u0 - 0.06, u1 + 0.06, 7)
        girth = lambda u: k * FR.curve(u, ((1.0, 0.8), (1.12, 0.86), (1.2, 0.93), (1.28, 0.985), (1.36, 1.0), (1.42, 0.97), (1.5, 0.84)))

        def tube(c):
            return FM.tube([(u * hf, w0 * girth(u) + c, d0 * girth(u) + c, y0) for u in us], 0.03)

        def on(t, u, lift=0.0):
            w, d = w0 * girth(u) + c, d0 * girth(u) + c
            return Vector((w * t, y0 - d * math.sqrt(max(0.0, 1.0 - t * t)) - lift, u * hf))
        T = np.linspace(-1.0, 1.0, 15)
        hi, lo = [(w0 * 1.3 * t, top(t * 1.3 * w0 / (w0 * k + c)) * hf) for t in T], [(w0 * 1.3 * t, bot(t * 1.3 * w0 / (w0 * k + c)) * hf) for t in T]
        out = [tube(c), PD.cut(tube(c - thick)), PD.cut(PD.slab([(-0.7, y0 - 0.012), (0.7, y0 - 0.012), (0.7, 0.8), (-0.7, 0.8)], 3.0, on='xy', at=(0, 0, 1.2)), blend=0.002),
               PD.cut(PD.slab(hi + [(w0 * 1.3, 2.4), (-w0 * 1.3, 2.4)], 2.0, on='xz'), blend=0.002), PD.cut(PD.slab(lo + [(w0 * 1.3, 0.2), (-w0 * 1.3, 0.2)], 2.0, on='xz'), blend=0.002)]
        E_ = np.linspace(-0.985, 0.985, 17)
        out += [FB.limb([on(t, top(t) - 0.003, -0.004) for t in E_], 0.017, blend=0.002), FB.limb([on(t, bot(t) + 0.004, -0.004) for t in E_], 0.016, blend=0.002)]       # rolled edges
        return [PD.group(out + list(extra(on)), blend=0.003, **W.seat('upper'))], on

    def dress(on):
        out = [FB.limb([on(0.02, u, -0.004) for u in (1.35, 1.29, 1.23, 1.18)], [0.02, 0.028, 0.028, 0.018], blend=0.024)]                # its keel
        out += [PD.raise_(FB.limb([on(-t, u, 0.0) for t, u in q], 0.007), by=-0.004, blend=0.003) for q in ([(0.2, 1.17), (0.32, 1.27), (0.36, 1.35)], [(-0.2, 1.17), (-0.32, 1.27), (-0.36, 1.35)])]   # flutes
        for t, u, depth in ((-0.5, 1.3, 0.0065), (0.46, 1.23, 0.005)):          # beaten in: shallow dishes (a raise() would thin the shell from both faces)
            p, side = on(t, u), (on(t + 0.02, u) - on(t - 0.02, u)).normalized()
            out.append(PD.cut(PD.ball(tuple(p + Vector((side.y, -side.x, 0.0)) * (0.15 - depth)), 0.3), blend=0.01))
        out += [PD.raise_(FB.limb([on(a, u), on((a + b) / 2, (u + w) / 2), on(b, w)], [0.006, 0.014, 0.006]), by=-0.006, blend=0.004) for (a, u), (b, w) in (((-0.62, 1.36), (-0.3, 1.27)), ((0.2, 1.32), (0.5, 1.28)))]        # hacked
        out.append(FR.rust_hole(on(0.6, 1.29), 0.075, 0.06, seed + 2, 0.06))
        out.append(FR.rust_hole(on(-0.24, 1.15), 0.05, 0.06, seed + 6, 0.06))
        return out
    top = lambda t: 1.395 + 0.06 * math.exp(-((abs(t) - 0.56) / 0.2) ** 2) - 0.07 * max(0.0, abs(t) - 0.7) / 0.3
    lame, _o = shell(0.93, 0.03 + room, 1.02, 1.2, lambda t: 1.2, lambda t: 1.075 - 0.02 * math.exp(-(t / 0.4) ** 2) + 0.008 * math.sin(9 * t),
                     lambda on: [FR.rust_hole(on(0.42, 1.09), 0.06, 0.05, seed + 8, 0.06)], thick=0.011)
    dk.add(*lame)
    brs, on = shell(1.0, 0.034 + room, 1.15, 1.46, top, lambda t: 1.16 - 0.018 * math.exp(-(t / 0.45) ** 2) + 0.006 * math.sin(11 * t + 1.0), dress)
    pl.add(*brs)
    up = lambda p: W.world(p, 'upper')
    pad = S('padding', 0.006, 0.0026, '#4d3f30', 'ironbound')
    for lift, e, ph in ((-0.034, 0.05, 0.0), (-0.02, 0.026, 2.0)):
        T = np.linspace(-0.97, 0.97, 19)
        pad.add(PD.group([FB.limb([on(t, top(t) - 0.012 + 0.006 * math.sin(17 * t + ph), lift) for t in T], [e * (1.0 + 0.2 * math.sin(23 * t + ph)) for t in T])], **W.seat('upper')))
    nails += [up(on(t, 1.178, 0.002)) for t in (-0.9, -0.66, -0.4, 0.36, 0.64, 0.88)] + [up(on(t, top(t) - 0.024, 0.002)) for t in (-0.8, -0.52, -0.22, 0.22, 0.52, 0.8)]
    nails += [up(_o(t, 1.1, 0.002)) for t in (-0.8, -0.5, -0.1, 0.72)]
    c = [on(t, u, 0.002) for t, u in ((-0.34, 1.33), (-0.14, 1.335), (-0.13, 1.255), (-0.32, 1.245))]        # a patch of darker iron nailed over a breach
    m = [(c[i] + c[(i + 1) % 4]) / 2 for i in range(4)]
    dk.add(PD.group([FB.limb([m[3] * (1 - t) + m[1] * t + Vector((0, -0.004 * math.sin(math.pi * t), 0)) for t in (0.0, 0.5, 1.0)], [(0.02, 0.012, 0.08), (0.02, 0.012, 0.085), (0.02, 0.012, 0.078)])], blend=0.002, **W.seat('upper')))
    nails += [up(p * 0.82 + sum(c, Vector()) * 0.045 + Vector((0, -0.006, 0))) for p in c]
    # somebody else's pauldron on the left shoulder, and the strap that holds it
    a, b, _c = W.arm('l')
    q = 1.0 * (W.f['deltoid'] + 0.03) / 0.115
    u = (b - a).normalized()
    out = -u + Vector((0.42, -0.1, 0.0))
    P = a + Vector((0.02, 0.0, 0.0)) * q
    dome, pts = FR.pauldron(q, 1.0, 3, seed, hole=True)
    pl.add(PD.group(dome, blend=0.003, **FM.seat(P, out)))
    nails += [P + (FM.A.frame(out) @ p.to_4d()).to_3d() for p in pts]
    st.add(PD.group([FB.limb([on(0.42, top(0.42) - 0.035, 0.01), on(0.44, top(0.44) - 0.004, 0.012), W.at(-50, 1.45, 0.03), Vector((W.f['shoulder'] * 0.52, -0.01, 1.515 * hf)), Vector((W.f['shoulder'] * 0.5, 0.07, 1.48 * hf))], (0.036, 0.016, 0.016))], **W.seat('upper')))
    # the iron knee
    lg = W.f['leg']
    kn, d = W.J['kn_r'], W.J['an_r'] - W.J['hp_r']
    r = lg[2] + 0.024
    dk.add(PD.group([PD.group([PD.ball((0, -0.008, 0), (2 * r + 0.014, 2 * r + 0.03, 0.14)), PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.4, on='xz', at=(0, 0.2 + r * 0.15, 0)), blend=0.002)], blend=0.002),
                     FM.ring(-0.066, r, r + 0.008, 0.044, 0.012, -168.0, -12.0), FM.ring(0.07, r, r + 0.008, 0.05, 0.012, -168.0, -12.0), FM.ring(-0.09, r + 0.003, r + 0.011, 0.01, 0.013, -168.0, -12.0, blend=0.002),
                     FM.ring(0.097, r + 0.003, r + 0.011, 0.01, 0.013, -168.0, -12.0, blend=0.002),
                     FB.limb([(0, -r - 0.014, -0.05), (0, -r - 0.03, 0.0), (0, -r - 0.014, 0.05)], [0.014, 0.02, 0.014], blend=0.016), PD.raise_(PD.ball((0.03, -r - 0.012, 0.02), 0.05), by=-0.008, blend=0.024)], blend=0.002, **FM.seat(kn, d)))
    st.add(PD.group([FM.ring(z, r + 0.004, r + 0.01, 0.024, 0.01, n=18) for z in (-0.064, 0.072)], blend=0.002, **FM.seat(kn, d)))
    # rope lashed round the lot, aslant
    for u, tilt in ((1.225, 0.03),):
        ring = []
        for k in range(26):
            t = 2.0 * math.pi * k / 26
            z = u + tilt * math.cos(t)
            if math.sin(t) < 0.05:
                ring.append(on(math.cos(t) * 0.998, z, 0.008))
            else:
                p = on(math.copysign(0.998, math.cos(t)) * abs(math.cos(t)), z, 0.0)
                ring.append(Vector((p.x, 2 * y0 - p.y - 0.012, p.z)))
        rp.add(PD.group(FB.rope(ring, 0.0165, twist=0.024), **W.seat('upper')))
    nl.add(FM.rivets(nails, 0.0135))
    return [pad.mesh(cloth), pl.mesh(scrap), dk.mesh(scrap2), st.mesh(strap_m), nl.mesh(nail_m), rp.mesh(rope_m)]


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: the head's look; by default the variant's own, from the enemy pool."""
    sex = v.get('sex', 'male')
    n, tag = v.get('n', 1), v.get('tag')
    form = 'm' if sex == 'male' else 'f'
    M.set_mode(revenant=True, corpse=True)
    fr = pose(sex, n, tag)
    hf = fr.hf
    fat, iron = tag == 'bloated', tag == 'ironbound'
    W = FR.Dead(fr, fat)
    H = _droop(fr.head_frame(v.get('portrait') or v.get('level')))
    seed = seed + 17 * n + (5 if form == 'f' else 0)
    if look is None:
        look = LK.foe(form, 3 * n + (1 if tag else 0), rough=False)     # the dead are dealt as rolled
    look = corpse_look(look)
    parts = []
    body = 'bloat' if fat else str(n)

    def S(name, blend=0.004, detail=0.0028, color='#6c7b6b', key=None):
        return PD.Sculpt(FAMILY, f'{name}_{key or body}_{form}', blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- materials
    skin = G.skin(f'husk_skin_{look["id"]}', look['skin_hex'], windburn=0.0, dirt=0.7, rot=1.0, seed=seed)
    shirt_c, breech_c = RAGS[n]
    shirt_m = G.cloth(f'husk_shirt{n}', color=shirt_c, blood=0.5, mud=1.6, grime=0.9, seed=seed + 1)
    breech_m = G.cloth(f'husk_breech{n}', color=breech_c, blood=0.4, mud=2.0, grime=0.9, seed=seed + 6)
    shroud_m = G.cloth('shroud', color='#9c927a', blood=0.35, mud=2.0, grime=1.0, seed=seed + 2)
    linen = G.cloth('grave_linen', color='#8f836a', blood=0.6, mud=1.4, grime=1.0, seed=seed + 8)
    rope_m = G.cloth('rope', color='#857758', blood=0.1, mud=1.0, grime=0.8, seed=61)
    bone = G.cloth('husk_bone', color='#978b70', blood=0.4, mud=1.6, grime=1.1, seed=seed + 9, kind='bone')

    # ---------------------------------------------------------------- the flesh: the trunk and arms, the legs and feet
    bare_arm, bare_shin = (n == 1 and not fat), (n == 2)      # where it is gone to the bone
    fl = S('flesh', 0.006, 0.0026)
    fl.add(*W.trunk(seed))
    fl.add(*W.arm_flesh('r', seed=seed), *W.arm_flesh('l', to=0.5 if bare_arm else 1.0, seed=seed), *W.dead_fist('r'), *W.dead_hand('l', seed=seed))
    lg = S('legs', 0.006, 0.0026)
    for side in 'lr':
        lg.add(*W.leg_flesh(side, bare=bare_shin and side == 'r'), *W.foot(side, seed=seed))
    glow_at = []
    if fat:
        belly_shapes, glow_at = _burst(W, seed)
        fl.add(*belly_shapes)
    parts += [fl.mesh(skin), lg.mesh(skin)]
    if bare_arm or bare_shin:
        bn = S('bone', 0.003, 0.0022, '#b7ab90')
        bn.add(*(W.bones('l') if bare_arm else W.shin_bones('r')))
        parts.append(bn.mesh(bone))

    # ---------------------------------------------------------------- breeches, torn off below one knee and above the other
    br = S('breeches', 0.007, 0.003, '#2b2723')
    br.add(*W.torn_breeches({'l': 0.33 * hf, 'r': 0.53 * hf} if n == 1 else {'l': 0.47 * hf, 'r': 0.36 * hf}, bag=0.004 if fat else 0.012, seed=seed))
    parts.append(br.mesh(breech_m))

    # ---------------------------------------------------------------- the shirt: rotted off one shoulder, the ribs bare under it
    flip = 1.0 if n == 1 else -1.0      # look 1 is bare on the right, look 2 on the left: angles are drawn for look 1

    def own(a):
        return a if flip > 0 else 180.0 - a
    if fat:         # burst open over the belly: his down the whole front, hers under the breast
        arc = (-52.0, 230.0) if form == 'm' else (-88.0, 268.0)
    elif form == 'm':
        arc = (-136.0, 204.0) if n == 1 else (-24.0, 316.0)
    else:
        arc = (-86.0, 266.0)
    rag = FR.torn(seed + 50, -400.0, 400.0, 0.03, 26.0)

    def off(a, b):
        return abs((a - b + 180.0) % 360.0 - 180.0)

    def neck(a):                        # the torn neckline
        a = (own(a) + 160.0) % 360.0 - 160.0
        if form == 'm' and not fat:     # from the one shoulder it still hangs on, slantwise down to the other hip
            z = 0.03 + 0.37 * min(1.0, max(0.0, (-18.0 - a) / 112.0)) ** 0.85 + 0.2 * min(1.0, max(0.0, (a - 105.0) / 80.0))
        else:                           # low at the breast, slipping off one shoulder
            z = 0.1 * math.exp(-(off(a, -90.0) / 30.0) ** 2) + 0.07 * math.exp(-(off(a, 180.0) / 46.0) ** 2)
        return -(z * hf + rag(a))

    def hem(a):                         # and it hangs out raggedly over the rope where it is torn
        e = min(off(a, arc[0]), off(a, arc[1]))
        if fat and form == 'f':
            return 0.3 * hf * math.exp(-(off(a, -90.0) / 44.0) ** 4)
        return 0.05 * math.exp(-(e / 14.0) ** 2) if not fat else 0.12 * hf * math.exp(-(e / 22.0) ** 2)
    sh = S('shirt', 0.005, 0.0028, '#4d3f30')
    def tilt(a):                        # the waist follows the bend: low in front
        return 0.034 * hf * math.sin(math.radians(a))

    top, at = W.rags(arc[0], arc[1], 1.5 * hf, (1.02 if not fat else 1.0) * hf, 0.011, 'upper', seed=seed + 1, folds=(arc[1] - arc[0]) / 28.0, rows=9, fold=0.011, fold0=0.6, tear=0.012 if not fat else 0.05, top=neck, hem=hem,
                     belt=None if fat else (1.03 * hf, 0.01), rest=not fat)
    if form == 'f' and not fat:         # rotted through over the ribs
        top.append(_tear(at, -128.0 if n == 1 else -52.0, 1.2 * hf, 0.13, 0.12 * hf, seed))
    sh.add(PD.group(top, blend=0.003))
    if not fat:
        sk = S('skirt', 0.005, 0.0028, '#4d3f30')
        sk.add(*W.rags(0.0, 360.0, 1.03 * hf, 0.83 * hf, 0.017, 'lower', seed=seed + 2, folds=13, per=5.0, rows=6, fold=0.014, tear=0.09, pitch=16.0, flare=0.016, creases=4, top=tilt)[0])
    if not fat:
        parts.append(sk.mesh(shirt_m))
    dead_side, live = ('r', 'l') if n == 1 else ('l', 'r')
    sh.add(*W.torn_sleeve(live, 0.86 if live == 'r' else 1.14 if n == 1 else 0.8, grow=0.013 if not fat else 0.01, seed=seed + 3))
    if form == 'f' and not fat:
        sh.add(*W.torn_sleeve(dead_side, 0.52, grow=0.012, seed=seed + 4))
    parts.append(sh.mesh(shirt_m))

    # ---------------------------------------------------------------- grave linen, slipping off a forearm and a shin
    ln = S('linen', 0.003, 0.0024, '#8d8066')
    a_, l_ = fr.f['arm'], fr.f['leg']
    _, el, wr = W.arm('r')
    ln.add(W.windings(el, wr, a_[2] + 0.004, a_[3] + 0.006, 0.16, 0.95, seed=seed, pitch=0.027))
    kn, an = W.J['kn_r'], W.J['an_r']
    if not bare_shin:
        ln.add(W.windings(kn, an, l_[3] - 0.008, l_[4] + 0.006, 0.4, 0.98, seed=seed + 2, pitch=0.031, ry=1.04))
    else:
        kn, an = W.J['kn_l'], W.J['an_l']
        ln.add(W.windings(kn, an, l_[3] - 0.017, l_[4] + 0.004, 0.36, 0.98, seed=seed + 2, pitch=0.031, ry=1.04, gaps=0.3))
    parts.append(ln.mesh(linen))

    # ---------------------------------------------------------------- the shroud, and the rope it was tied with
    sr = S('shroud', 0.005, 0.003, '#b0a78e')
    # the men's axe is drawn without its haft, so there the sheet falls over the fist; the women's shows the haft to the hand
    sr.add(*W.shroud(0.5 * hf, seed=seed + 5, wound='over' if form == 'm' else 'behind'))
    parts.append(sr.mesh(shroud_m))
    rp = S('rope', 0.002, 0.0022, '#6e6250')
    zb = 1.0 * hf
    ring = W.loop(zb, 0.034 if not fat else 0.02, 26, 'lower', lambda a: tilt(a) + 0.006 * math.sin(math.radians(2 * a + 40)))
    rp.add(PD.group(FB.rope(ring, 0.019, twist=0.024), **W.seat('lower')))
    f = min((W.world(q, 'lower') for q in ring), key=lambda q: q.y + 0.4 * abs(q.x - 0.03))
    rp.add(PD.ball(tuple(f + Vector((0, -0.01, 0))), (0.036, 0.03, 0.034)))
    for dx, ln_ in ((-0.016, 0.17), (0.02, 0.12)):
        rp.add(*FB.rope([f + Vector((0, -0.012, 0)), f + Vector((dx, -0.03, -0.03)), f + Vector((dx * 1.6, -0.034, -ln_ * 0.6)), f + Vector((dx * 1.3, -0.03, -ln_))], 0.016, twist=0.024))
        rp.add(PD.ball(tuple(f + Vector((dx * 1.3, -0.03, -ln_))), 0.02))
    parts.append(rp.mesh(rope_m))

    # ---------------------------------------------------------------- tier looks
    if iron:
        parts += _scrap(W, S, seed, shirt_m)
    if fat:                         # the Blight glowing in the split and the boils
        gl = S('glow', 0.002, 0.002, '#b98cf0')
        gl.add(*glow_at)
        parts.append(gl.mesh(M.emissive('bloat_glow', '#a873f0', 2.0)))
        p, _n = W.on(-92.0, 1.24 * hf, 0.05, 'upper')
        parts.append(K.glow('belly_light', p, '#b98cf0', 0.35, radius=0.02))

    # ---------------------------------------------------------------- the head
    if head:
        # the neck alone, no yoke: hanging, the head would lift one out of the back
        hroot, info = LK.build_head(look, tag=f'husk_{look["id"]}', yoke=False, rot=1.0)
        hroot.matrix_world = H
        parts.append(hroot)
        bloom = M.halo('husk_eye_bloom', '#c69cf0', 2.2, 0.7, 1.4)
        for e in info['eyes']:      # the two violet points: a bloom round each eye, so they hold at the game's sizes
            ob = K.sphere('eye_bloom', tuple(H @ (e + Vector((0.0, -0.012, 0.0)))), 0.02, bloom, seg=16, rings=10)
            ob.visible_shadow = False
            parts.append(ob)
    parts.append(K.glow('face_glow', H @ Vector((0.0, -0.1, 0.01)), '#b98cf0', 0.22, radius=0.012))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
