"""LEVY PIKEMAN: the Karsk deserters' reach, behind the Shieldwall. Modelled in Claude 3D Builds.

Brief: a levy who kept the drill and little else. A quilted levy jack worn through (slate, or undyed under a slate sash),
a dark scar on its breast where the badge was torn off; a padded coif and a quilted mantle under a kettle hat; breeches,
leg wraps, turnshoes; one iron knee off somebody better paid. Set against a charge: the feet wide, both fists before the
body, one low, one high. At 45 px a Pikeman is the long slant of what he holds across the pale mantle and the slate.

Built on the Crown's kit (gb/forms_karsk.py) and the road's body and clothes (gb/forms_brigands.py), written into
art/builds/pikeman, one part per material. Both forms, two looks each: (1) the slate jack, the hat bare iron; (2) the
undyed jack and the slate sash, the hat painted.

No weapon is modelled: what the two fists hold, and the belt knife, are the 2D layer art/weapons keeps, and the fists
are closed on nothing along that layer's line (pose()).
"""
import math

import numpy as np
from mathutils import Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import forms_karsk as FK
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

import brigand as BR
import shieldman as SM

FIG_SCALE = BR.FIG_SCALE
FAMILY = 'pikeman'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_pikeman_{_n}_{_f}'] = dict(sex=_sex, n=_n)

LINE_DIR = (0.33, -0.25, 0.91)      # the line both fists lie on: up to the figure's left, leaning toward the camera
LINE_X = -0.4                       # where that line meets the ground, out by the right foot


def pose(sex):
    """Set: the feet wide, the left one forward, the knees bent; the right fist low before the hip, the left high
    before the chest, both on one line (LINE_DIR)."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=7.0, pivot=1.0, drop=0.04 * hf, stride=0.2 * hf, spread=0.3)
    d = np.array(LINE_DIR, np.float32)
    d /= np.linalg.norm(d)
    foot = np.array((LINE_X, 0.0, 0.0), np.float32)

    def on_line(z):
        return foot + d * (z / d[2])
    for side, z, pole in (('r', 0.9 * hf, (-0.7, 0.5, -0.6)), ('l', 1.36 * hf, (0.8, 0.2, -0.8))):
        wrist = on_line(z).copy()
        for _ in range(4):      # bring the fist (not the wrist) onto the line
            fr.reach(side, wrist, pole=pole, grip=d)
            f = fr.fist(side)
            near = foot + d * float((f - foot) @ d)
            wrist = wrist + (near - f)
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
    fem = W.fem
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    if look is None:
        look = BR.look_for(form, 40 + n)
    look = SM.coifed(look)
    mt = FK.materials()
    skin = G.skin(f'pike_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    thread = G.leather('karsk_thread', color='#241f1b', scuff_c='#4a4038', mud=0.4, seed=96)
    quilt = mt['jack'] if n == 1 else mt['undyed']
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#56626b', by_form=True):
        return PD.Sculpt(FAMILY, f'{name}_{form}' if by_form else name, blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- from the belt down
    parts.append(S('breeches', 0.008, 0.003, '#2f2c28').add(*W.breeches(seed=41)).mesh(mt['breeches']))
    parts.append(S('wraps', 0.003, 0.0026, '#5a5546').add(*W.leg_wraps(seed=42)).mesh(mt['wraps']))
    parts.append(S('shoes', 0.004, 0.0026, '#33261b').add(*W.turnshoes(seed=43)).mesh(mt['shoes']))
    parts.append(S('garters', 0.002, 0.002, '#2a2119').add(*W.garters(turns=1.7, seed=44)).mesh(thread))

    # ---------------------------------------------------------------- the levy jack: quilted, split at the skirt
    slim = sex == 'female'
    jk = S('jack', 0.004, 0.003, '#5a7084')
    jk.add(W.core(), *W.quilted_trunk(0.01 if slim else 0.013, thick=0.026 if slim else 0.03, seed=8))
    for side in 'rl':
        jk.add(*W.sleeve(side, (0.014, 0.016, 0.015, 0.014) if slim else (0.018, 0.02, 0.018, 0.016), end=0.86, seed=14), W.armhole(side))
        a, b, c = W.arm(side)
        q = fr.f['arm'][3] + 0.02
        L = (c - b).length
        jk.add(PD.group([FM.ring(L * 0.86, q, q, 0.026, 0.02, n=14, blend=0.004)], **FM.seat(b, c - b)))
    parts.append(jk.mesh(quilt))
    sk_ = S('skirt', 0.004, 0.003, '#5a7084')
    sk_.add(*W.skirt(0.77, ((-81.0, -5.0), (5.0, 84.0), (96.0, 175.0), (185.0, 261.0)), clear=0.01 if slim else 0.014, flare=0.018 if slim else 0.028, thick=0.02 if slim else 0.024, n=36, tatter=0.15, bind=0.018, seed=16))
    parts.append(sk_.mesh(quilt))

    # ---------------------------------------------------------------- the torn badge, an elbow patch, their coarse thread
    u = (lambda x, z: (x * (0.9 if slim else 1.0), z * hf))
    badge = [u(-0.14, 1.15), u(-0.05, 1.135), u(-0.036, 1.3), u(-0.085, 1.27), u(-0.145, 1.3)]
    th = S('thread', 0.001, 0.0018, '#241f1b')
    tn = S('torn', 0.003, 0.0028, '#333d46').add(W.trunk_patch(badge, 0.017 if slim else 0.02))
    parts.append(tn.mesh(mt['ghost']))
    th.add(W.sewn(badge, 0.018 if slim else 0.021, seed=3))
    pt = S('patch', 0.003, 0.0028, '#80714f')
    sh, el, wr = W.arm('l')
    e = fr.f['arm'][1] + (0.02 if slim else 0.0235)
    out = ((el - sh).normalized() - (wr - el).normalized()).normalized() + Vector((0.3, -0.5, 0.2))
    pt.add(PD.group([PD.ball(tuple(el), 2 * e + 0.012), PD.keep(PD.ball(tuple(el + out * 0.055), (0.15, 0.15, 0.13)), blend=0.004)], blend=0.003))
    parts.append(pt.mesh(mt['undyed'] if n == 1 else mt['jack']))
    parts.append(th.mesh(thread))

    # ---------------------------------------------------------------- leather and iron: the belt, a pouch, a flask, one iron knee
    wdef = 0.0 if sex == 'male' else 0.02
    zb = (1.03 + 1.2 * wdef) * hf
    lt = S('leather', 0.0025, 0.0024, '#4a3626')
    ir = S('iron', 0.002, 0.002, '#55585b')
    bl, front = W.belt(zb, 0.03, 0.05)
    lt.add(*bl)
    ir.add(FB.buckle(front + Vector((-0.012, -0.009, 0.0)), 0.0, 0.056, 0.06))
    lt.add(FB.limb([front + Vector((0.024, -0.008, 0.0)), front + Vector((0.055, -0.012, -0.02)), front + Vector((0.066, -0.02, -0.09)), front + Vector((0.06, -0.024, -0.15))],
                   [(0.034, 0.011, 0.034), (0.033, 0.011, 0.034), (0.03, 0.01, 0.03), (0.024, 0.009, 0.02)]))
    p, _n = W.on(-38.0, zb - 0.075 * hf, 0.06)
    lt.add(FM.pouch(p, 52.0, 0.09, 0.1, 0.05, blend=0.002))
    p, _n = W.on(2.0, zb - 0.115 * hf, 0.075)
    lt.add(PD.group([FB.limb([(0, 0, 0.075), (0, 0, 0.03), (0.004, 0, -0.03), (0.006, 0, -0.065)], [(0.03, 0.028, 0.03), (0.075, 0.05, 0.05), (0.108, 0.066, 0.07), (0.08, 0.055, 0.05)], blend=0.01),
                     PD.ball((0, 0, 0.09), (0.034, 0.034, 0.022), blend=0.003), FM.ring(-0.002, 0.053, 0.033, 0.016, 0.009, n=14, blend=0.002),
                     FB.limb([(-0.03, -0.02, 0.05), (-0.03, 0.0, 0.09), (-0.01, 0.0, 0.14)], 0.011)], blend=0.003, **FM.upright(p, 92.0)))
    kn, st, rv = FK.knee_cop(W, 'l')
    parts.append(S('knee', 0.002, 0.0024, '#84878a').add(kn).mesh(mt['knee']))
    lt.add(st)
    ir.add(FM.rivets(rv, 0.0125))
    parts += [lt.mesh(mt['leather']), ir.mesh(mt['strapping'])]

    # ---------------------------------------------------------------- hands
    sk = S('skin', 0.005, 0.0022, '#94796a')
    for side in 'rl':
        sk.add(W.wrist(side, 0.3), *FK.fist_on(W, side))
    parts.append(sk.mesh(skin))

    # ---------------------------------------------------------------- the sash (2), the quilted mantle
    if n == 2:                              # slate, from the right shoulder to the left hip, wound twice and knotted
        ss = S('sash', 0.004, 0.0026, '#5b6f80')
        for off, w in ((0.0, 0.056), (0.042, 0.05), (-0.04, 0.046)):
            ss.add(PD.group([FB.limb(W.loop(0.0, 0.034 - abs(off) * 0.2, 28, 'lower', wave=lambda a: (1.21 + off + 0.2 * math.cos(math.radians(a - 190.0))) * hf, smooth=3), (0.02, 0.02, w * 1.15))], **W.seat('lower')))
        k0, _n = W.on(-28.0, 1.055 * hf, 0.055)
        ss.add(PD.ball(k0, (0.06, 0.05, 0.056), blend=0.006), *FB.rag_end([k0, k0 + Vector((0.02, -0.03, -0.05)), k0 + Vector((0.03, -0.035, -0.13)), k0 + Vector((0.026, -0.03, -0.21))], 0.05, 0.06, seed=3),
               *FB.rag_end([k0, k0 + Vector((-0.02, -0.03, -0.045)), k0 + Vector((-0.035, -0.035, -0.1)), k0 + Vector((-0.045, -0.03, -0.15))], 0.045, 0.05, seed=4))
        parts.append(ss.mesh(mt['tabard']))
    mn, on = FK.mantle(W, z_hem=1.405, clear=0.036, padded=True, seed=5, side_lift=0.02, dag=0.018)
    parts.append(S('mantle', 0.004, 0.0028, '#80714f').add(*mn).mesh(mt['padded']))

    # ---------------------------------------------------------------- the padded coif, the kettle hat, the head
    parts += SM.headgear(W, H, S, mt, n, True, seed=6)
    if head:
        hroot, _ = LK.build_head(look, tag=f'pike_{look["id"]}', helm=True)
        hroot.matrix_world = H
        parts.append(hroot)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
