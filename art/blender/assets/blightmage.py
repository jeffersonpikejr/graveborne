"""BLIGHT-MAGE. Wave 2, asset #17: the Conclave's caster. Modelled in Claude 3D Builds.

Brief: the Conclave's habit, the cowl deep over a mask of bone, and both sleeves torn away at the shoulder: both arms
grafted, ash-grey and bruised violet, split by veins of violet light from the palms up. A staff of bone taller than its
bearer, planted upright in the right fist, a claw of ribs at its head cradling an ashfire; the left hand raised open
before the body, a broken shackle on its wrist. On the breast a disc of bone with the Conclave's mark, hung on a chain;
the same mark in pale thread on a dark stole. At 26 px a Mage is the grey hooded robe and a pale staff crowned with
violet fire.

The staff is not modelled: it is the flat picture art/weapons keeps, and the right fist stands where its grip is. The
ashfire at its head is light, and burns here.

Built on the Conclave's forms (gb/forms_conclave.py). Both forms, two looks: 1 an ash-grey robe and an oval mask, 2 a
cinder-dark robe under a paler mantle and a long mask.
"""
import math

from mathutils import Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_acolyte as FA
from gb import forms_conclave as FC
from gb import grit as G
from gb import kit as K
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'blightmage'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_blightmage_{_n}_{_f}'] = dict(sex=_sex, n=_n)

UPRIGHT = (-0.05, -0.02, 1.0)           # the line the right fist closes round


def pose(sex):
    """The right fist held high round an upright line; the left forearm raised, the palm open and turned up."""
    fr = BD.Frame(sex)
    hf, f = fr.hf, fr.f
    fr.reach('r', (-(f['shoulder'] + 0.12), -0.22 * hf, 1.24 * hf), pole=(-0.5, 0.45, -1.0), grip=UPRIGHT)
    fr.reach('l', (f['shoulder'] + 0.2, -0.24 * hf, 1.16 * hf), pole=(0.4, 0.45, -1.0))
    fr.open_hand('l', (0.45, -1.0, 0.1), (0.0, 0.0, 1.0))
    return fr


def fire_at(fr):
    """Where the ashfire burns: over the head of what the right fist carries, on the line it closes round."""
    u = Vector(UPRIGHT).normalized()
    g = Vector(fr.fist('r'))
    foot = g - u * ((g.z - 0.03) / u.z)
    return foot + u * (2.14 * (0.4 + 0.6 * fr.hf) + 0.13)


def head_frame(sex, portrait=False):
    return BD.Frame(sex).head_frame(portrait)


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
    W = FC.wear(fr, H, FAMILY, form, n, mt, parts, seed=seed, low=1.3, hem=0.075, tier=2, throat=False)

    def S(name, blend=0.004, detail=0.0024, color='#6a5c68'):
        return PD.Sculpt(FAMILY, f'{name}_{form}', blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- both arms grafted
    linen, sleeves = S('bandage', blend=0.0015, detail=0.0026, color='#8a7f6a'), S('tornsleeves', blend=0.005, detail=0.0028, color='#8f8a82')
    for side in 'lr':
        arm = FC.Arm(fr, side)
        gm = G.graft(f'cl_graft_{side}', '#8a7a76', tuple(arm.wr + Vector(fr.hand_dir(side)) * fr.f['hand'][0] * 0.38), reach=0.62 * hf, glow=1.0, light=FC.LIGHT)
        fl = S(f'graft_{side}')
        fl.add(*arm.flesh(seed + ord(side)), arm.palm_up() if side == 'l' else arm.closed())
        parts.append(fl.mesh(gm, wear=0.004))
        W['bones'].append(arm.knobs(seed=seed))
        sleeves.add(*arm.sleeve(0.24, seed=seed + (3 if side == 'l' else 4)))
        if side == 'l':                 # the shackle it broke, still locked on, and what is left of its chain
            band, links = FA.manacle(arm.el + arm.fa * 0.86, arm.fa, arm.rf(0.86) + 0.005, back=arm.fback, links=7, sway=(0.01, -0.01), side=(0.35, 0.1, -1.0))
            W['irons'] += band + links
        else:                           # a rag bound on, high up
            linen.add(arm.bound(0.36, 0.7, seed=seed + 1))
            p, _ = arm.on(0.5, 60.0, 0.006)
            linen.add(FA.tatter(p, 0.12 * hf, 0.034, 40.0, sway=(arm.s * 0.02, 0.0), seed=3, blend=0.002))
    parts += [linen.mesh(mt['linen']), sleeves.mesh(mt['robe'])]

    # ---------------------------------------------------------------- the disc of bone on its chain
    m = W['mantle']
    top = [m.at(a, t, 0.012, env=True) for a, t in ((-136.0, 0.2), (-124.0, 0.36), (-111.0, 0.5), (-98.0, 0.6))]
    low = m.at(-90.0, 0.68, 0.016, env=True)
    chain = top + [low + Vector((0.0, 0.0, 0.045))] + [m.at(a, t, 0.012, env=True) for a, t in ((-82.0, 0.6), (-69.0, 0.5), (-56.0, 0.36), (-44.0, 0.2))]
    W['irons'].append(FC.chain(chain, link=0.027, d=0.0066))
    W['bones'].append(PD.group(FC.pendant(0.043), at=tuple(low), turn=(-14.0, 3.0, 0.0), blend=0.002))
    FC.trinkets(W, FAMILY, form, n, mt, parts)

    parts += FC.ashfire(fire_at(fr), energy=1.4, spin=40.0 * n)
    FC.head(H, n, mt, parts, face=head)

    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
