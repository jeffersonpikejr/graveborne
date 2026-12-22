"""SHIELDMAN: the Karsk deserters' anchor, the Shieldwall. Modelled in Claude 3D Builds.

Brief: one of the Crown's levies who walked off with the kit and kept the drill. A mail hauberk under the slate tabard;
plate on the arms and the shins; a mail coif and mantle under a kettle hat (bare iron, or painted slate); a tall slate
heater, the Crown's device scraped off it back to the iron, set before the body on the left arm; the right fist cocked
beside the head. At 45 px a Shieldman is the tall slate shield under the brim of a kettle hat.

Built on the Crown's kit (gb/forms_karsk.py) and the road's body and clothes (gb/forms_brigands.py), written into
art/builds/shieldman, one part per material. Both forms, two looks each: (1) the hat bare iron, the shield whole; (2) the
hat painted, combed and riveted up in halves, the shield split and patched with hide.

No weapon is modelled: what the right fist raises is the 2D layer art/weapons keeps, and the fist is closed on nothing
where that layer's grip is (pose()).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import forms_karsk as FK
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

import brigand as BR

FIG_SCALE = BR.FIG_SCALE
FAMILY = 'shieldman'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_shieldman_{_n}_{_f}'] = dict(sex=_sex, n=_n)

GRIP_DIR = (-0.1, -0.22, 0.97)      # how the raised right fist is turned: what it holds stands up, a little forward
SHIELD = (0.62, 1.06)               # the heater's width and height (m)


def pose(sex):
    """The shield set: the knees bent, the left foot forward, the body braced; the left fist before the body at the
    waist (behind the heater), the right fist cocked beside the head."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=6.0, pivot=1.0, drop=0.04 * hf, stride=0.14 * hf, spread=0.12)
    J = fr.joints
    sh_l, sh_r = J['sh_l'], J['sh_r']
    fr.reach('l', (sh_l[0] - 0.05, sh_l[1] - 0.31 * hf, sh_l[2] - 0.33 * hf), pole=(0.6, 0.2, -1.0),
             grip=np.array((1.0, 0.0, 0.0), np.float32))
    fr.reach('r', (sh_r[0] - 0.13, sh_r[1] - 0.08 * hf, sh_r[2] + 0.2 * hf), pole=(-1.0, 0.15, -0.9),
             grip=np.array(GRIP_DIR, np.float32) / np.linalg.norm(GRIP_DIR))
    return fr


def head_frame(sex, portrait=False):
    return pose(sex).head_frame(portrait)


def coifed(look):
    """A look as it is worn under a coif: the hair cut close, a full beard clipped."""
    return dict(look, style='buzz', recede=0.0, beard='stubble' if look['beard'] == 'full' else look['beard'])


def headgear(W, H, S, mt, n, quilted, seed=0):
    """What both of the Crown's soldiers wear on the head: the coif, and the kettle hat over it (n 1 bare, 2 painted)."""
    at, s = W.head(H)
    out = [S('coif', 0.003, 0.0022, '#74777b').add(PD.group([FK.coif(s, quilted=quilted, seed=seed)], **at)).mesh(mt['padded'] if quilted else mt['mail'], wear=0.005)]
    iron, nails = FK.kettle_hat(n)
    hm = FB.hat_on(H)
    for nm, sh_, d, m in ((f'hat_{n}', iron, 0.0024, mt['hat_iron'] if n == 1 else mt['hat_paint']), (f'hat_rivets_{n}', [nails], 0.0014, mt['brass'] if n == 1 else mt['dark'])):
        ob = PD.Sculpt('shieldman', nm, blend=0.002, detail=d, color='#85888b').add(*sh_).mesh(m, wear=0.005)
        ob.matrix_world = hm
        out.append(ob)
    return out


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
        look = BR.look_for(form, 30 + n)
    look = coifed(look)
    mt = FK.materials()
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#56626b', by_form=True):
        return PD.Sculpt(FAMILY, f'{name}_{form}' if by_form else name, blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- from the belt down: breeches, wraps, shoes, iron shins
    parts.append(S('breeches', 0.008, 0.0032, '#2f2c28').add(*W.breeches(seed=21)).mesh(mt['breeches']))
    parts.append(S('wraps', 0.003, 0.0028, '#5a5546').add(*W.leg_wraps(seed=22)).mesh(mt['wraps']))
    parts.append(S('shoes', 0.004, 0.0026, '#33261b').add(*W.turnshoes(seed=23, height=0.14)).mesh(mt['shoes']))
    pl = S('plate', 0.002, 0.0026, '#84878a')
    lt = S('leather', 0.0025, 0.0024, '#4a3626')
    riv = []
    gr = S('shins', 0.002, 0.0026, '#606366')
    for side in 'lr':
        p, st, rv = FK.shin(W, side)
        gr.add(p)
        lt.add(st)
        riv += rv
    parts.append(gr.mesh(mt['knee']))

    # ---------------------------------------------------------------- the hauberk: skirt, body, sleeves
    ml = S('hauberk', 0.008, 0.0032, '#74777b')
    ml.add(W.core(0.016), *W.hang([10.0 * k for k in range(36)], 1.06 * hf, 0.62 * hf, 0.016, space='lower', closed=True, flare=0.035, fold=0.007, thick=0.014, seed=9, over=2.6, blend=0.014, jag=0.013)[0])
    for side in 'lr':
        ml.add(*FK.mail_sleeve(W, side))
    parts.append(ml.mesh(mt['mail']))

    # ---------------------------------------------------------------- the tabard, belted
    wdef = 0.0 if sex == 'male' else 0.02
    zb = (1.04 + 1.3 * wdef) * hf
    fronts, backs, at = W.tabard(0.18 * hf, 0.7, 0.023, belt=(zb, 0.022), tatter=0.1, seed=5)
    for nm, sh_ in (('tabard_front', fronts), ('tabard_back', backs)):
        parts.append(S(nm, 0.006, 0.0034, '#5b6f80').add(PD.group(sh_, blend=0.006, **W.seat('lower'))).mesh(mt['tabard']))
    bl, front = W.belt(zb, 0.038, 0.05)
    lt.add(*bl)
    p, _n = W.on(-150.0, zb - 0.08 * hf, 0.08)
    lt.add(FM.pouch(p, -60.0, 0.09, 0.1, 0.05, blend=0.002))

    # ---------------------------------------------------------------- the mantle, and the guige: the strap the shield hangs by
    mn, on = FK.mantle(W, z_hem=1.36, clear=0.037, seed=3, side_lift=0.21)
    parts.append(S('mantle', 0.004, 0.0028, '#74777b').add(*mn).mesh(mt['mail']))
    path = FK.along(on, [(a, z * hf) for a, z in ((-200, 1.56), (-168, 1.555), (-140, 1.52), (-118, 1.468), (-100, 1.42), (-86, 1.385))], 0.006)
    path += [W.world(at(x * hf, z * hf, -1.0, 0.01), 'lower') for x, z in ((0.045, 1.3), (0.09, 1.22), (0.13, 1.13))]
    lt.add(FB.limb(path, [(0.036, 0.026, 0.026)] * 3 + [(0.034, 0.018, 0.034)] * 3 + [(0.034, 0.013, 0.034)] * 3, blend=0.001))

    # ---------------------------------------------------------------- plate on the arms
    for side in 'lr':
        p, st, rv = FK.plate_arm(W, side, haute=side == 'l')
        pl.add(*p)
        lt.add(*st)
        riv += rv
    parts.append(pl.mesh(mt['plate']))
    parts.append(lt.mesh(mt['leather']))
    br = S('brass', 0.001, 0.0016, '#6b5426')
    br.add(FM.rivets(riv, 0.0125), FB.buckle(path[4] + Vector((0.0, -0.01, 0.004)), -8.0, 0.054, 0.05, pitch=-14.0), FB.buckle(front + Vector((-0.012, -0.009, 0.0)), 0.0, 0.056, 0.06))
    parts.append(br.mesh(mt['brass']))

    # ---------------------------------------------------------------- the coif, the kettle hat, the head
    parts += headgear(W, H, S, mt, n, False, seed=6)
    if head:
        hroot, _ = LK.build_head(look, tag=f'shld_{look["id"]}', helm=True)
        hroot.matrix_world = H
        parts.append(hroot)

    # ---------------------------------------------------------------- the heater on the left arm
    w, h = SHIELD
    hk = 0.5 + 0.5 * hf                     # hers is cut a little shorter
    sh = FK.heater(w, h, 0.9, n)
    sroot = K.root('shield_root')
    for nm, d, m in (('face', 0.0028, 'heater'), ('scrape', 0.002, 'scraped'), ('iron', 0.0024, 'strapping'), ('rim', 0.0026, 'rim'), ('hide', 0.0026, 'hide'), ('nails', 0.0016, 'strapping')):
        if nm in sh:
            ob = S(f'shield_{nm}_{n}', 0.0015, d, '#5d7284', False).add(*sh[nm]).mesh(mt[m], wear=0.004 if nm == 'scrape' else 0.006)
            ob.parent = sroot
    zc = h * 0.5 - 0.4 * h                  # its grip
    fist = Vector([float(c) for c in fr.fist('l')])
    sroot.matrix_world = (Matrix.Translation(fist + Vector((-0.02, -0.02, -0.07))) @ Matrix.Rotation(math.radians(13.0), 4, 'Z')
                          @ Matrix.Rotation(math.radians(-7.0), 4, 'X') @ Matrix.Translation((0.0, -0.05, -zc * hk)) @ Matrix.Diagonal((1.0, 1.0, hk, 1.0)))
    parts.append(sroot)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
