"""CUTTHROAT: the Warband's fast one, that comes round the flank. Modelled in Claude 3D Builds.

Brief (in the Line-Breaker's register): the brigand who doesn't stand in the line. Low in a crouch, the weight forward,
the head up and the eyes on you, both fists low before the knees. A black wrap over the nose and mouth, wound on round
the neck, its two torn ends streaming a forearm's length behind the right shoulder; a close soot-dark jerkin crossed by
straps, its skirt cut in tongues, over a shirt with the sleeves pushed up; the forearms bound in pale linen; dark
breeches, calf wraps, soft boots. At 45 px a Cutthroat is the lowest living silhouette on the board, dark, with two
pale forearms before it and a black tail behind; beside the Husk's pale slump it is coiled, not slumped.

Built on the brigand kit (brigand.py's palette, gb/forms_brigands.py's shapes), written into art/builds/cutthroat. Both
forms, two looks each (black or soot-brown wraps); no tier looks.

No weapon is modelled: the pair it fights with is the 2D layer art/weapons keeps, and the fists are closed where its
grips are (pose()). Its belt carries no sheaths either.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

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
FAMILY = 'cutthroat'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_cutthroat_{_n}_{_f}'] = dict(sex=_sex, n=_n)

LIFT = -20.0                        # degrees the head is raised against the crouch, about the base of its neck
LIFT_AT = (0.0, 0.03, -0.17)        # (head space)
WRAPS = {1: BR.PAL['black'], 2: '#3a2e25'}      # the face-wrap: black, or soot-brown


def _reversed(fr, side, target, pole):
    """Reach a fist to target with its grip reversed: what the hand holds lies back along the forearm, a little out from
    it (the pair in art/weapons is drawn that way)."""
    fr.reach(side, target, pole=pole)
    J = fr.joints
    back = J['el_' + side] - J['wr_' + side]
    back = back / np.linalg.norm(back)
    out = np.array((1.0 if side == 'l' else -1.0, -0.3, -0.35), np.float32)
    d = back + 0.35 * (out - back * float(out @ back))
    d = (d / np.linalg.norm(d)).astype(np.float32)
    fr.reach(side, target, pole=pole, grip=d)
    return d


def pose(sex):
    """The crouch: hips sunk, knees deep, the feet wide and the left one forward, the back bent over them; both fists
    forward and low, their grips reversed; the head raised against the bend."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=24.0, pivot=1.0, drop=0.13 * hf, stride=0.2 * hf, spread=0.18)
    J = fr.joints
    sh_l, sh_r = J['sh_l'], J['sh_r']
    fr.grips = {'l': _reversed(fr, 'l', (sh_l[0] + 0.05, sh_l[1] - 0.3 * hf, 0.86 * hf), (0.7, 0.3, -1.0)),
                'r': _reversed(fr, 'r', (sh_r[0] - 0.03, sh_r[1] - 0.2 * hf, 0.76 * hf), (-0.7, 0.4, -1.0))}
    return fr


def _lift(H):
    return (H @ Matrix.Translation(Vector(LIFT_AT)) @ Matrix.Rotation(math.radians(LIFT), 4, 'X')
            @ Matrix.Translation(-Vector(LIFT_AT)))


def head_frame(sex, portrait=False):
    return _lift(pose(sex).head_frame(portrait))


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: the head's look; by default the variant's own, from the enemy pool."""
    sex = v.get('sex', 'male')
    n = v.get('n', 1)
    form = 'm' if sex == 'male' else 'f'
    M.set_mode(revenant=False)
    fr = pose(sex)
    hf = fr.hf
    W = FB.Wearer(fr)
    H = _lift(fr.head_frame(v.get('portrait') or v.get('level')))
    if look is None:
        look = BR.look_for(form, 10 + n)
    mt = BR.materials()
    skin = G.skin(f'cut_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    wrap = G.cloth(f'cut_wrap{n}', color=WRAPS[n], blood=0.25, mud=0.3, grime=0.5, seed=8)
    jerkin = G.leather('cut_jerkin', color='#3a312a', scuff_c='#6d5d4e', blood=0.3, mud=1.0, seed=9)
    shirt = G.cloth('cut_shirt', color='#4a4037', blood=0.3, mud=1.2, grime=0.8, seed=10)
    linen = G.cloth('cut_linen', color='#978a70', blood=0.5, mud=0.6, grime=0.8, seed=11)
    boots = G.leather('cut_boots', color='#33281f', mud=2.2, seed=12)
    breeches = G.cloth('cut_breeches', color='#433d34', blood=0.15, mud=1.8, grime=0.7, seed=14)
    legwraps = G.cloth('cut_legwraps', color='#575042', blood=0.05, mud=2.4, grime=0.8, seed=15)
    dark = G.leather('cut_straps', color='#4a3322', scuff_c='#80613f', blood=0.2, mud=0.8, seed=16)
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#3b3029', by_form=True):
        return PD.Sculpt(FAMILY, f'{name}_{form}' if by_form else name, blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- from the belt down
    parts.append(S('breeches', 0.008, 0.003, '#39342c').add(*W.breeches(bag=0.012, seed=13)).mesh(breeches))
    parts.append(S('legwraps', 0.003, 0.0026, '#575042').add(*W.leg_wraps(0.14, 0.98, seed=15)).mesh(legwraps))
    parts.append(S('boots', 0.004, 0.0026, '#33281f').add(*W.turnshoes(0.17, seed=12)).mesh(boots))

    # ---------------------------------------------------------------- the shirt, its sleeves pushed up; bare elbows; linen
    sh = S('shirt', 0.006, 0.0028, '#4b4034').add(W.core(0.004))
    for side in 'rl':
        sh.add(*W.sleeve(side, (0.012, 0.018, 0.0, 0.0), quilt=False, upper_end=0.84, seed=6))
        a, b, _ = W.arm(side)
        q = fr.f['arm'][1] + 0.016
        L = (b - a).length
        sh.add(PD.group([FM.ring(L * t, q + e, q + e, 0.027, 0.027, n=16, blend=0.008, wave=lambda w, t=t: 0.006 * math.sin(math.radians(w + 500 * t))) for t, e in ((0.725, 0.001), (0.79, 0.005), (0.86, 0.002))],
                        blend=0.008, **FM.seat(a, b - a)))       # rolled above the elbow
    parts.append(sh.mesh(shirt))
    sk = S('skin', 0.006, 0.0022, '#94796a')
    ln = S('linen', 0.003, 0.0024, '#8d8066')
    for side in 'rl':
        a, b, c = W.arm(side)
        ar = fr.f['arm']
        sk.add(FB.limb([b + (a - b) * 0.35, b, b + (c - b) * 0.3], [2 * ar[1] + 0.002, 2 * ar[1] + 0.004, 2 * ar[2] - 0.004], blend=0.01), W.wrist(side, 0.2), W.hand(side))
        ln.add(*W.limb_wraps(side, 0.16, 0.95, seed=5))
    parts += [sk.mesh(skin), ln.mesh(linen)]

    # ---------------------------------------------------------------- the jerkin: drawn close, its skirt cut in tongues
    zb = 1.02 * hf
    jk = S('jerkin', 0.003, 0.0026, '#3b3029')
    jk.add(W.leather_trunk(0.017, 0.98, 1.49, seed=4))
    for side in 'rl':                       # shoulder wings, two layers of cut leather
        a, b, _ = W.arm(side)
        s = 1.0 if side == 'l' else -1.0
        q = fr.f['deltoid'] + 0.022
        up = -(b - a).normalized() + Vector((s * 0.25, 0.0, 0.2))
        jk.add(PD.group([PD.group([PD.ball((0, 0, 0), (2 * q, 2.06 * q, 2.1 * q)), PD.cut(PD.ball((0, 0, -0.004), (2 * q - 0.024, 2.06 * q - 0.024, 2.1 * q - 0.024))),
                                   PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.3, on='xy', at=(0, 0, -0.15 - 0.012)))], blend=0.002),
                         FM.ring(-0.008, q - 0.003, 1.03 * q - 0.003, 0.012, 0.014, n=18, blend=0.003),
                         *[FM.ring(-0.05, q - 0.008, 1.03 * q - 0.008, 0.075, 0.011, a0, a0 + 52, n=5, blend=0.002) for a0 in range(0, 360, 60)]], blend=0.002, **FM.seat(a, up)))
    jk.add(*W.skirt(0.86, ((-116, -64), (-58, -14), (-8, 38), (44, 90), (96, 142), (148, 194), (200, 238)), clear=0.013, n=32, flare=0.035, thick=0.015, tatter=0.0, fold=0.0, over=2.0,
                    seed=8, bind=0.013))
    parts.append(jk.mesh(jerkin))

    # ---------------------------------------------------------------- raw leather: the belt, straps crossed on the chest
    lt = S('leather', 0.0025, 0.0024, '#7a5a3a')
    ir = S('iron', 0.002, 0.0018, '#4b4642')
    bl, front = W.belt(zb, 0.028, 0.044)
    lt.add(*bl)
    ir.add(FB.buckle(front + Vector((-0.02, -0.009, 0.0)), 0.0, 0.05, 0.054))
    lt.add(FB.limb([front + Vector((0.012, -0.008, 0.0)), front + Vector((0.045, -0.014, -0.02)), front + Vector((0.056, -0.022, -0.08)), front + Vector((0.05, -0.024, -0.13))],
                   [(0.032, 0.01, 0.032), (0.03, 0.01, 0.032), (0.028, 0.009, 0.03), (0.022, 0.008, 0.02)]))
    riv = []
    sr = S('straps', 0.0025, 0.0024, '#4a3322')
    for side, c, x0 in (('l', 0.03, 0.088), ('r', 0.037, 0.088)):
        st, path = W.strap_over(side, 72.0, c, 0.036, x0=x0)
        sr.add(*st)
        riv += [q + Vector((0.0, -0.007, 0.0)) for q in path[2:6]]
    x = W.world(W.face(0.0, 1.295 * hf, 0.045), 'upper')
    ir.add(FM.ring(0.0, 0.021, 0.021, 0.009, 0.009, n=12, at=tuple(x), turn=(90.0 - 24.0, 0.0, 0.0)), FM.rivets(riv, 0.012))
    for a, w in ((-150.0, 0.9), (-28.0, 0.8), (160.0, 1.1)):
        p, _n = W.on(a, zb - 0.09 * hf, 0.045)
        sr.add(FM.pouch(p, a + 90.0, 0.08 * w, 0.085 * w, 0.042, blend=0.002))
    parts += [lt.mesh(mt['raw']), ir.mesh(mt['iron']), sr.mesh(dark)]

    # ---------------------------------------------------------------- the wrap: wound on round the neck, two ends behind
    sc = S('scarf', 0.005, 0.0026, '#1d1b19')
    q = fr.f['neck'] + 0.042
    sc.add(PD.group([*FM.wrap((0.0, -0.004, 1.5 * hf), q + 0.016, q + 0.01, 0.052, turns=3, rise=0.026, seed=12)], **W.seat('upper')))
    k0 = W.face(-0.02, 1.47 * hf, 0.04)     # its fall on the breast
    sc.add(PD.group([FM.cloth(0.17, 0.11 * hf, folds=3, depth=0.01, tatter=0.45, bulge=0.018, flare=0.72, seed=4, rips=0, at=k0 + Vector((0.02, 0.004, 0.0)), turn=(-10, 0, 3))], **W.seat('upper')))
    parts.append(sc.mesh(wrap))
    if head:
        hroot, info = LK.build_head(look, tag=f'cut_{look["id"]}', mask=('wrap', wrap))
        hroot.matrix_world = H
        parts.append(hroot)
        # streaming behind and out past the right shoulder, where the battle camera sees it (straight back, it would
        # stand over the head like a plume)
        tail = [(0.0, 0.0, 0.0), (-0.045, 0.05, -0.012), (-0.11, 0.085, -0.045), (-0.18, 0.1, -0.052), (-0.25, 0.13, -0.045), (-0.32, 0.15, -0.075), (-0.385, 0.15, -0.13)]
        second = [(-0.004, 0.004, -0.01), (-0.04, 0.045, -0.045), (-0.09, 0.07, -0.105), (-0.15, 0.085, -0.135), (-0.215, 0.1, -0.16), (-0.27, 0.105, -0.215)]
        tl = S('tail', 0.004, 0.0026, '#1d1b19', False)
        tl.add(PD.ball((0, 0.004, 0), (0.044, 0.036, 0.042)), *FB.rag_end(tail, 0.055, 0.1, 0.01, folds=2, flat=(0.25, 0.1, 0.95), seed=3, over=1.95),
               *FB.rag_end(second, 0.045, 0.07, 0.01, folds=2, flat=(0.4, 0.1, 0.85), seed=6, over=1.9))
        ob = tl.mesh(wrap)
        ob.matrix_world = Matrix.Translation(H @ Vector(info['knot']))
        parts.append(ob)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
