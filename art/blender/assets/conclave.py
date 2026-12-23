"""CONCLAVE ACOLYTE (game key `acolyte`). Wave 2, asset #12: the Conclave's bow. Modelled in Claude 3D Builds.

Brief: the robe the company's runaway threw off, still worn: ash-grey wool, patched, open over a dark under-robe; a
mantle, the hood deep over a bone mask, no face. One arm grafted (the bow arm, bare from mid upper arm, veined in violet
light), the other in its sleeve, the hand in a dark glove; a leather belt slung low at the right hip. At 26 px: a grey
hooded robe, a pale mask, a violet arm held out.

The bow, what is on its string and what hangs at the hip are not modelled: they are the flat pictures art/weapons keeps,
and both fists are shut on nothing where those are held. The spark of ashfire at the far end is light, and burns here.

Built on the Conclave's forms (gb/forms_conclave.py). Both forms, two looks: 1 an ash-grey robe and an oval mask, 2 a
cinder-dark robe under a paler mantle and a long mask.
"""
import math

import numpy as np
from mathutils import Vector

from gb import body as BD
from gb import forms_acolyte as FA
from gb import forms_conclave as FC
from gb import grit as G
from gb import kit as K
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'conclaveacolyte'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_acolyte_{_n}_{_f}'] = dict(sex=_sex, n=_n)

CANT = (0.3, -0.12, 0.94)       # the line the left fist closes round: it leans out to the left and a little toward the camera


def pose(sex):
    """The half-draw (as the Brigand Archer's): the left arm out to the side, the right hand back before the chest."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=4.0, pivot=1.0, drop=0.02 * hf, stride=0.12 * hf, spread=0.06)
    sh_l = fr.joints['sh_l']
    up = np.array(CANT, np.float32) / np.linalg.norm(CANT)
    out = np.array((sh_l[0] + 0.42, sh_l[1] - 0.26 * hf, sh_l[2] - 0.03), np.float32)
    back = out + np.array((-0.45, 0.07, -0.03), np.float32)
    fr.reach('l', out, pole=(0.1, 0.6, -1.0), grip=up)
    fr.reach('r', back, pole=(-1.0, 0.4, 0.15), grip=np.array((0.05, 0.1, 1.0), np.float32))
    fr.bow_up = up
    return fr


def spark_at(fr):
    """Where the ashfire burns: past the left fist, on the line from the right hand through it."""
    a, b, up = Vector(fr.fist('l')), Vector(fr.fist('r')), Vector(fr.bow_up)
    b = b + (a - b).normalized() * 0.03
    side = b - a
    side = (side - up * side.dot(up)).normalized()
    d = (a - side * 0.012 + up.cross(side).normalized() * 0.018 - b).normalized()
    return b + d * 0.72


def head_frame(sex, portrait=False):
    return pose(sex).head_frame(portrait)


def build(v, seed=7, turn=-4.0, look=None, head=True):
    sex = v.get('sex', 'male')
    n = v.get('n', 1)
    form = sex[0]
    M.set_mode(revenant=False)
    fr = pose(sex)
    hf = fr.hf
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    mt = FC.materials(n)
    fig = K.root('figure')
    parts = []
    W = FC.wear(fr, H, FAMILY, form, n, mt, parts, seed=seed, low=1.36, hem=0.075, tier=1, stole='plain', gape=0.15)

    def S(name, blend=0.004, detail=0.0024, color='#6a5c68'):
        return PD.Sculpt(FAMILY, f'{name}_{form}', blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- the left arm, grafted
    arm = FC.Arm(fr, 'l')
    gm = G.graft('cl_graft_l', '#8a7a76', tuple(arm.wr + Vector(fr.hand_dir('l')) * fr.f['hand'][0] * 0.38), reach=0.62 * hf, glow=1.2, light=FC.LIGHT)
    fl = S('graft')
    fl.add(*arm.flesh(seed), arm.closed())
    parts.append(fl.mesh(gm, wear=0.004))
    W['bones'].append(arm.knobs(seed=seed))
    sl = S('tornsleeve', blend=0.005, detail=0.0028, color='#8f8a82')
    sl.add(*arm.sleeve(0.38, seed=seed + 3))
    parts.append(sl.mesh(mt['robe']))
    ln = S('bandage', blend=0.0015, detail=0.0024, color='#75695a')
    ln.add(arm.bound(0.6, 0.88, seed=seed))
    p, _ = arm.on(0.72, 60.0, 0.006)
    ln.add(FA.tatter(p, 0.12 * hf, 0.032, 60.0, sway=(0.02, 0.0), seed=3, blend=0.002))
    parts.append(ln.mesh(mt['linen']))

    # ---------------------------------------------------------------- the right arm in its sleeve, the hand gloved
    right = FC.Arm(fr, 'r')
    sl = S('sleeve', blend=0.006, detail=0.003, color='#8f8a82')
    sl.add(*FC.bell(right.sh, right.el, right.wr, right.a, seed=seed))
    parts.append(sl.mesh(mt['robe']))
    gl = S('glove', color='#3f352f')
    gl.add(right.closed(FA.fist))
    parts.append(gl.mesh(G.leather('cl_glove', color='#4a3c33', seed=85, crackle=0.1, cells=130.0)))

    # ---------------------------------------------------------------- the belt slung over the robe
    st, bk = FC.hipbelt(W)
    s = S('hipbelt', blend=0.002, color='#3a2a1f')
    s.add(*st)
    parts.append(s.mesh(mt['leather']))
    W['irons'] += bk
    FC.trinkets(W, FAMILY, form, n, mt, parts)

    parts += FC.ember(spark_at(fr), energy=0.25)
    FC.head(H, n, mt, parts, face=head)

    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
