"""BLIGHT-SORCERER. Wave 2, asset #18: the Conclave's highest rank in the field. Modelled in Claude 3D Builds.

Brief: the Conclave robe grown long, its hem trailing behind over the ground; the hood deep over a bone mask and
crowned with bone horns, the two at the temples sweeping out past the shoulders, a ring of old backbones at their roots;
bones hung along the mantle's hem; both arms grafted to the shoulder, bangled in bone, and raised open at the sides, and
three ashfires turning about the figure on a tilted ring, embers trailing behind each. At 26 px a Sorcerer is the horned
hood and three violet fires round a long grey robe.

Built on the Conclave's forms (gb/forms_conclave.py). Both forms, two looks: 1 an ash-grey robe and an oval mask, 2 a
cinder-dark robe under a paler mantle and a long mask, the ring of fires turned the other way.
"""
import math

from mathutils import Vector

from gb import body as BD
from gb import forms_conclave as FC
from gb import grit as G
from gb import kit as K
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'blightsorc'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_blightsorc_{_n}_{_f}'] = dict(sex=_sex, n=_n)

# where the three fires hang (x, y, z on the male anchor's scale): low by the left hand, high by the right shoulder,
# over and behind the crown
FIRES = ((0.56, -0.14, 1.0), (-0.5, -0.1, 1.5), (0.1, 0.32, 1.9))
TRAIN = {1: dict(a0=-25.0, a1=140.0, peak=50.0), 2: dict(a0=40.0, a1=205.0, peak=130.0)}


def pose(sex):
    """Both forearms raised out at the sides, the palms open and turned up."""
    fr = BD.Frame(sex)
    hf, f = fr.hf, fr.f
    fr.reach('l', (f['shoulder'] + 0.22, -0.2 * hf, 1.14 * hf), pole=(0.5, 0.45, -1.0))
    fr.open_hand('l', (0.6, -0.8, 0.12), (0.0, 0.0, 1.0))
    fr.reach('r', (-(f['shoulder'] + 0.22), -0.2 * hf, 1.2 * hf), pole=(-0.5, 0.45, -1.0))
    fr.open_hand('r', (-0.6, -0.8, 0.12), (0.0, 0.0, 1.0))
    return fr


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
    W = FC.wear(fr, H, FAMILY, form, n, mt, parts, seed=seed, low=1.24, hem=0.035, flare=0.13, under_hem=0.06, tier=3, throat=False)

    def S(name, blend=0.004, detail=0.0024, color='#6a5c68'):
        return PD.Sculpt(FAMILY, f'{name}_{form}', blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- the train
    s = S(f'train{n}', blend=0.008, detail=0.0036, color='#8f8a82')
    s.add(*FC.train(W, 0.16 * hf, 0.43, seed=seed + n, **TRAIN[n]))
    parts.append(s.mesh(mt['tail']))

    # ---------------------------------------------------------------- both arms grafted, bangled in bone
    sleeves, bangles = S('tornsleeves', blend=0.005, detail=0.0028, color='#8f8a82'), S('bangles', blend=0.002, detail=0.002, color='#d3c9b0')
    for side in 'lr':
        arm = FC.Arm(fr, side)
        gm = G.graft(f'cl_graft_{side}', '#8a7a76', tuple(arm.wr + Vector(fr.hand_dir(side)) * fr.f['hand'][0] * 0.38), reach=0.66 * hf, glow=1.15, light=FC.LIGHT)
        fl = S(f'graft_{side}')
        fl.add(*arm.flesh(seed + ord(side), swell=1.15), arm.palm_up())
        parts.append(fl.mesh(gm, wear=0.004))
        W['bones'].append(arm.knobs(d=0.03, seed=seed))
        sleeves.add(*arm.sleeve(0.12, seed=seed + (3 if side == 'l' else 4)))
        for k, (t, h, tilt) in enumerate(((0.6, 0.013, 0.004), (0.75, 0.017, -0.006), (0.86, 0.012, 0.005))):
            bangles.add(arm.bangle(t, h, tilt, seed=k))
    parts += [sleeves.mesh(mt['robe']), bangles.mesh(mt['bone'], wear=0.004)]

    # ---------------------------------------------------------------- bones along the mantle's hem, the disc on the breast
    FC.fringe(W, [-160.0 + 11.7 * k for k in range(13)], seed=seed + n)
    m = W['mantle']
    low = m.at(-90.0, 0.62, 0.018, env=True)
    run = [m.at(a, t, 0.012, env=True) for a, t in ((-140.0, 0.16), (-128.0, 0.3), (-114.0, 0.43), (-100.0, 0.53))]
    run += [low + Vector((0.0, 0.0, 0.052))] + [m.at(a, t, 0.012, env=True) for a, t in ((-80.0, 0.53), (-66.0, 0.43), (-52.0, 0.3), (-40.0, 0.16))]
    W['irons'].append(FC.chain(run, link=0.027, d=0.0066))
    W['bones'].append(PD.group(FC.pendant(0.05), at=tuple(low), turn=(-14.0, 3.0, 0.0), blend=0.002))
    FC.trinkets(W, FAMILY, form, n, mt, parts)

    s_ = -1.0 if n == 2 else 1.0
    parts += FC.orbit(FAMILY, f'embers{n}_{form}', [Vector((x * s_, y, z * hf)) for x, y, z in FIRES], seed=seed)
    FC.head(H, n, mt, parts, crown=True, face=head)

    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
