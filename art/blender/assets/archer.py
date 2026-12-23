"""BRIGAND ARCHER: the Warband's bow. Modelled in Claude 3D Builds.

Brief (in the Line-Breaker's register): the one who shoots first from the treeline. A short ochre cowl, the hood worn
low and a dagged cape to the shoulders, and no cloak (the Ranger's falls to the calves); a raw-leather jerkin laced over
a pale shirt with loose sleeves, a bracer on the bow arm; breeches, calf wraps, turnshoes. At half-draw: the left arm
out, the right hand back at the chest. At 45 px an Archer is the ochre cowl over a body stretched wide, where the
Ranger's stands upright.

Built on the brigand kit (brigand.py's palette, gb/forms_brigands.py's shapes, whose hood is the one the heads fit their
hair under), written into art/builds/archer. Both forms, two looks each; no tier looks.

No weapon is modelled: the bow at half-draw, what is nocked on it, what hangs at the right hip and the knife at the belt
are the 2D layers art/weapons keeps, and the fists are closed where the bow's are (pose()).
"""
import math

import numpy as np
from mathutils import Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

import brigand as BR

FIG_SCALE = BR.FIG_SCALE
FAMILY = 'archer'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_archer_{_n}_{_f}'] = dict(sex=_sex, n=_n)

CANT = (0.34, -0.12, 0.93)      # the lean of what the left fist holds: out to the left, a little toward the camera


def pose(sex):
    """The half-draw: the feet apart, the left arm out at the shoulder's height, its fist closed; the right hand back
    before the chest, the elbow up and out."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=5.0, pivot=1.0, drop=0.025 * hf, stride=0.15 * hf, spread=0.08)
    J = fr.joints
    sh_l, sh_r = J['sh_l'], J['sh_r']
    up = np.array(CANT, np.float32) / np.linalg.norm(CANT)
    bow = np.array((sh_l[0] + 0.42, sh_l[1] - 0.26 * hf, sh_l[2] - 0.03), np.float32)
    draw = bow + np.array((-0.45, 0.07, -0.03), np.float32)
    fr.reach('l', bow, pole=(0.1, 0.6, -1.0), grip=up)
    fr.reach('r', draw, pole=(-1.0, 0.4, 0.15), grip=np.array((0.05, 0.1, 1.0), np.float32))
    fr.bow_up = up
    return fr


def head_frame(sex, portrait=False):
    return pose(sex).head_frame(portrait)


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: the head's look; by default the variant's own, from the enemy pool."""
    sex = v.get('sex', 'male')
    n = v.get('n', 1)
    form = 'm' if sex == 'male' else 'f'
    M.set_mode(revenant=False)
    fr = pose(sex)
    hf = fr.hf
    W = FB.Wearer(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    if look is None:
        look = BR.look_for(form, 20 + n)
    mt = BR.materials()
    skin = G.skin(f'arch_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    cowl = G.cloth(f'archer_cowl{n}', color=('#7f632f', '#6b5530')[n - 1], blood=0.2, mud=0.8, grime=0.8,
                   seed=8)      # the second look's cowl a darker ochre, so a pod isn't four of one hood
    jerk = G.leather('archer_jerkin', color='#6d4f34', scuff_c='#9a7751', blood=0.25, mud=1.2, seed=9)
    shirt = G.cloth('archer_shirt', color='#93845f', blood=0.3, mud=1.2, grime=0.7, seed=32)
    thong = G.leather('archer_thong', color='#33261b', scuff_c='#5a4632', mud=0.4, seed=35)
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#7a5a3a', by_form=True):
        return PD.Sculpt(FAMILY, f'{name}_{form}' if by_form else name, blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- from the belt down
    parts.append(S('breeches', 0.008, 0.003, '#4a3f30').add(*W.breeches(bag=0.009, knee=0.014, seed=23)).mesh(mt['breeches']))
    parts.append(S('wraps', 0.003, 0.0026, '#655c4b').add(*W.leg_wraps(seed=25)).mesh(mt['wraps']))
    parts.append(S('shoes', 0.004, 0.0026, '#5a4230').add(*W.turnshoes(seed=22)).mesh(mt['shoes']))
    parts.append(S('garters', 0.002, 0.002, '#33261b').add(*W.garters(seed=1)).mesh(thong))

    # ---------------------------------------------------------------- the shirt: loose sleeves, its tail below the jerkin
    st = S('shirt', 0.006, 0.0028, '#93845f').add(W.core(0.006))
    st.add(*W.sleeve('l', (0.014, 0.022, 0.018, 0.01), end=0.38, quilt=False, seed=2), *W.sleeve('r', (0.014, 0.022, 0.022, 0.012), end=0.95, quilt=False, seed=3))
    st.add(*W.skirt(0.8, ((-86, 86), (94, 266)), clear=0.008, n=40, flare=0.035, thick=0.013, tatter=0.08, fold=0.009, over=1.8, seed=5))
    parts.append(st.mesh(shirt))

    # ---------------------------------------------------------------- the jerkin, laced down the breast over the shirt
    zb = 1.04 * hf
    slot = PD.cut(PD.slab([(-0.007, 1.13 * hf), (0.007, 1.13 * hf), (0.026, 1.52 * hf), (-0.026, 1.52 * hf)], 0.3, on='xz', at=(0.0, -0.15, 0.0)), blend=0.003)
    jk = S('jerkin', 0.003, 0.0026, '#6d4f34')
    jk.add(W.leather_trunk(0.022, 0.98, 1.5, seed=14, extra=[slot]))
    lace, eye = S('lacing', 0.001, 0.0018, '#33261b'), []
    for k in range(8):                      # crossed thongs over the slot
        z = lerp_u(1.15, 1.43, k / 7) * hf
        x = lerp_u(0.022, 0.036, k / 7)
        a, b = W.face(-x, z, 0.0245), W.face(x, z + 0.03, 0.0245)
        c, d = W.face(x, z, 0.0245), W.face(-x, z + 0.03, 0.0245)
        for p, q in ((a, b), (c, d)):
            lace.add(PD.group([FB.limb([p, (p + q) / 2 + Vector((0, -0.004, 0)), q], 0.0085)], **W.seat('upper')))
        eye += [W.world(a, 'upper'), W.world(c, 'upper')]
    jk.add(PD.group([FB.limb([W.face(s * lerp_u(0.017, 0.036, t), lerp_u(1.12, 1.47, t) * hf, 0.022) for t in (0, 0.33, 0.66, 1)], 0.013) for s in (-1.0, 1.0)], blend=0.003, **W.seat('upper')))
    jk.add(*W.skirt(0.87, ((-88, -42), (-36, 24), (30, 86), (94, 150), (156, 216), (222, 266)), clear=0.014, n=34, flare=0.03, thick=0.016, tatter=0.0, fold=0.0, over=2.0, seed=8, bind=0.014))
    parts.append(jk.mesh(jerk))

    # ---------------------------------------------------------------- raw leather: belt, bracer, garters, a pouch behind
    lt = S('leather', 0.0025, 0.0024, '#7a5a3a')
    ir = S('iron', 0.002, 0.0018, '#4b4642')
    bl, front = W.belt(zb, 0.031, 0.046)
    lt.add(*bl)
    ir.add(FB.buckle(front + Vector((-0.012, -0.009, 0.0)), 0.0, 0.054, 0.058))
    lt.add(FB.limb([front + Vector((-0.03, -0.007, 0.0)), front + Vector((-0.062, -0.01, -0.02)), front + Vector((-0.074, -0.016, -0.08)), front + Vector((-0.066, -0.02, -0.14))],
                   [(0.034, 0.011, 0.034), (0.033, 0.011, 0.034), (0.03, 0.01, 0.03), (0.024, 0.009, 0.02)]))
    hide, thongs = W.bracer('l', 0.36, 0.95, grow=0.021)
    lt.add(hide)
    lace.add(thongs)
    p, _n = W.on(12.0, zb - 0.08 * hf, 0.035)
    lt.add(FM.pouch(p, 102.0, 0.11, 0.12, 0.055, blend=0.002))
    parts += [lt.mesh(mt['raw']), ir.mesh(mt['iron'])]

    # ---------------------------------------------------------------- hands
    sk = S('skin', 0.005, 0.0022, '#94796a')
    for side in 'rl':
        sk.add(W.wrist(side, 0.3), W.hand(side))
    parts.append(sk.mesh(skin))

    # ---------------------------------------------------------------- the cowl: the hood worn low, a dagged cape
    ztop = 1.58 * hf - W.drop
    oy = float(fr.from_upper(np.array((0.0, 0.02, 1.53 * hf), np.float32))[1])
    cw = S('cowl', 0.004, 0.0028, '#7f632f')
    # shorter in front, over the drawn arm; the arms come out from under it
    cape, at = W.hang([6.0 * k for k in range(60)], ztop, 1.355 * hf, 0.034, space='world', oy=oy, rows=8, closed=True, collar=(0.1 * fr.head_scale + 0.014, 0.5), flare=0.035,
                      fold=0.014, fold0=0.3, per=5.0, thick=0.014, over=1.8, tatter=0.0, seed=6, hem=lambda a: (0.05 if sex == 'male' else 0.125) * hf * max(0.0, -math.sin(math.radians(a))) ** 1.5
                      - (0.045 if sex == 'male' else 0.032) * hf * dag(a) + 0.11 * hf * math.exp(-((a - 198.0) / 27.0) ** 2) + 0.085 * hf * math.exp(-((a - 330.0) / 24.0) ** 2))
    cw.add(*cape)
    # a patch of sacking on the cape's shoulder, coarsely sewn
    a0, a1, z0, z1 = -150.0, -116.0, ztop - 0.075 * hf, ztop - 0.155 * hf
    pt = S('patch', 0.003, 0.0026, '#5c4a35')
    m = 7
    pt.add(*[FB.limb([at(lerp_u(a0, a1, k / (m - 1)), lerp_u(z0, z1, j / 3) - 0.008 * math.sin(k), 0.0005)[0] for j in range(4)], (0.026, 0.026, 0.012), blend=0.005) for k in range(m)])
    parts.append(pt.mesh(G.cloth('archer_patch', color='#5c4a35', blood=0.2, mud=0.8, grime=0.8, seed=33)))
    for k in range(6):
        for z, o in ((z0 + 0.012, 0.011), (z1 - 0.012, -0.011)):
            a = lerp_u(a0, a1, (k + 0.5) / 6)
            lace.add(FB.limb([at(a, z + o, 0.004)[0], at(a + 1.0, z, 0.012)[0], at(a + 2.0, z - o, 0.012)[0]], 0.006))
    for k in range(4):
        for a, o in ((a0 - 2.0, -3.0), (a1 + 2.0, 3.0)):
            z = lerp_u(z0, z1, (k + 0.5) / 4)
            lace.add(FB.limb([at(a + o, z, 0.004)[0], at(a, z + 0.002, 0.012)[0], at(a - o, z + 0.004, 0.012)[0]], 0.006))
    seat, s = W.head(H)
    z_bot = (H.inverted() @ Vector((0.0, oy + 0.02, ztop))).z - 0.03
    cw.add(PD.group([FB.hood(s, neck_to=z_bot, seed=4)], **seat))
    q = 0.1 * fr.head_scale + 0.03          # where the hood is gathered on the shoulders
    cw.add(PD.group([FM.ring(0.0, q + 0.012, q + 0.016, 0.03, 0.028, n=20, blend=0.01, wave=lambda a: 0.01 * math.sin(math.radians(3 * a + 40))),
                     FM.ring(0.034, q, q + 0.004, 0.026, 0.024, n=20, blend=0.01, wave=lambda a: 0.01 * math.sin(math.radians(2 * a + 160)))], blend=0.008, at=(0.0, oy, ztop - 0.012)))
    parts += [cw.mesh(cowl), lace.mesh(thong)]

    if head:
        hroot, _ = LK.build_head(look, tag=f'arch_{look["id"]}', hood=True)
        hroot.matrix_world = H
        parts.append(hroot)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig


def lerp_u(a, b, t):
    return a + (b - a) * t


def dag(a, m=12):
    """The cape's hem is cut in m tongues: 1 at the tip of one, 0 between two (a in degrees)."""
    return abs(math.cos(math.radians(a * m / 2.0))) ** 1.3
