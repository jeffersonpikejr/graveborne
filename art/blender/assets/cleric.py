"""CLERIC: the Chirurgeon, modelled in Claude 3D Builds. "Field-surgeon and last rites both; holds the line's soul together."

Brief (in the Line-Breaker's register): the company's chaplain and its surgeon, who sewed soldiers shut through three
wars and buried more than she saved. A mail hauberk to the knee under a long surcoat of the company's bone-white,
soaked at the hem with mud and old blood, a broad oxblood cross sewn on the breast; belted with a rope girdle, its
knotted ends hanging. The mail coif is pushed back into heavy rolls round the neck over a dagged mail mantle, so the
face and the hair show and every soldier stays their own. A chirurgeon's satchel full of linen at the left hip, a
girdle book hung by its knot at the right, a string of beads; in the left hand a chapel lantern, a cross in each of its
lights, its warmth on the surcoat. At 26 px a Cleric is the pale surcoat with its dark cross, and the lantern's point of
light.

Commander (any class; here on the Cleric): the banner strapped to the back, one mark of rank (a tarnished gilt chain of
office with a medallion), the founding scar, fewer loose pieces (the satchel stays behind). Veteran (level 5): dead
men's gear, a blackened steel spaulder on the left shoulder, a tarnished gilt reliquary on a chain, a patched surcoat.
Revenant: the same kit drained to grave-grey, violet light in the cracks, the eyes and the lantern.

What the right hand holds (a mace, or one time in three a spear or a shortsword) is not modelled: it is the 2D layer
art/weapons keeps, and the right glove is shut on nothing exactly where that layer's grip is (pose()).

Every part is written here as 3D Builds shapes (gb/pd.py, gb/forms.py, gb/forms_cleric.py) into art/builds/cleric, one
part per material. Cloth is hung over the wearer's own body (garb.Drape measures it), so his barrel chest and her waist
and hips show through; the surcoat is belted at his hips and at her natural waist.
"""
import math
import random

import numpy as np
from mathutils import Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_cleric as FC
from gb import garb as GB
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'cleric'

VARIANTS = {}
for _w in ('', '_spear', '_shortsword'):
    for _t, _v in (('', {}), ('_commander', {'commander': True}), ('_veteran', {'veteran': True}),
                   ('_revenant', {'revenant': True}), ('_commander_revenant', {'commander': True, 'revenant': True})):
        for _f, _sex in (('m', 'male'), ('f', 'female')):
            VARIANTS[f'cleric{_w}{_t}_{_f}'] = dict(_v, sex=_sex, **({'weapon': _w[1:]} if _w else {}))

MACE_DIR = (-0.12, -0.34, -0.93)        # held low, head down and a little forward
SWORD_DIR = (-0.2, -0.32, -0.93)


def pose(sex, weapon='mace'):
    """The Cleric's body and pose: the lantern held out before the left hip; the mace or shortsword low in the right
    fist, or a spear upright in it (butt on the ground); or (None) the arms at rest."""
    fr = BD.Frame(sex)
    hf, f = fr.hf, fr.f
    if weapon is None:
        return fr
    fr.reach('l', (f['shoulder'] + 0.085, -0.2 * hf, 1.02 * hf), pole=(0.4, 0.35, -1.0), grip=(1.0, 0.0, 0.0))
    if weapon == 'spear':
        fr.reach('r', (-(f['shoulder'] + 0.075), -0.2 * hf, 1.03 * hf), pole=(-0.45, 0.45, -1.0), grip=(0.0, 0.0, 1.0))
    else:
        d = np.array(MACE_DIR if weapon == 'mace' else SWORD_DIR, np.float32)
        fr.reach('r', (-(f['shoulder'] + 0.07), -0.045 * hf, 0.915 * hf), pole=(-0.3, 0.4, -1.0), grip=d)
    return fr


def head_frame(sex, portrait=False):
    return BD.Frame(sex).head_frame(portrait)


def add_head(fig, look, sex, portrait=False):
    """Seat a look's head on a figure built with head=False; returns the head's root."""
    hroot, _ = LK.build_head(look, gaze=16.0 if portrait else 0.0, tag=None if look.get('anchor') else look['id'])
    hroot.matrix_basis = BD.Frame(sex).head_frame(portrait)
    hroot.parent = fig
    return hroot


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: a soldier's own face (gb/looks.py); by default the variant's anchor face.
    head=False leaves the head off, for the look pipeline (render.py --looks) to seat each look's head."""
    sex = v.get('sex', 'male')
    rev, cmd, vet = v.get('revenant', False), v.get('commander', False), v.get('veteran', False)
    weapon = v.get('weapon', 'mace')
    armed = v.get('armed', True)
    M.set_mode(revenant=rev)
    fr = pose(sex, weapon if armed else None)
    hold = weapon if armed else 'rest'                              # the right glove's place
    way = ('up' if weapon == 'spear' else 'low') if armed else 'rest'   # and its arm's
    lway = '' if armed else '_rest'
    hf, f, f_ = fr.hf, fr.f, sex[0]
    D = FC.Body(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    M0 = BD.Frame('male')
    wdef = (fr.hips() - float(fr.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    J = {k: Vector(p) for k, p in fr.joints.items()}
    arm, leg = f['arm'], f['leg']
    hsize = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2
    hs = fr.head_scale
    parts = []

    def V(x, y, z):
        return Vector((x, y, z * hf))

    def S(name, blend=0.004, detail=0.0028, color='#8a8f98', **k):
        return PD.Sculpt(FAMILY, f'{name}_{f_}', blend=blend, detail=detail, color=color, **k)

    # ---------------------------------------------------------------- materials
    surcoat = FC.stain(G.cloth('surcoat', color='#b8ad94', blood=0.0, mud=1.4, grime=0.66, seed=60, kind='bone'),
                       hems=((0.42 * hf, 0.8 * hf, 0.42, '#67533a', 0.5), (0.385 * hf, 0.56 * hf, 0.4, '#2b1f15', 0.86)),
                       blots=((-0.13, 0.78 * hf, 0.03, 0.075 * hf, '#35160f', 0.72), (-0.02, 0.63 * hf, 0.022, 0.03 * hf, '#35160f', 0.6), (0.075, 0.55 * hf, 0.035, 0.04 * hf, '#35160f', 0.68),
                              (0.115, 1.14 * hf, 0.032, 0.03 * hf, '#35160f', 0.62), (-0.1, 1.33 * hf, 0.03, 0.03 * hf, '#5a472f', 0.5)))
    dye = FC.stain(G.cloth('cross', color='#561410', blood=0.0, mud=0.0, grime=0.6, seed=58), blots=((-0.075, 1.22 * hf, 0.045, 0.04, '#1f0906', 0.75), (0.06, 1.24 * hf, 0.04, 0.025, '#1f0906', 0.6), (0.0, 1.32 * hf, 0.04, 0.04, '#7a4030', 0.35)))
    thread = G.cloth('thread', color='#8d7f64', blood=0.1, mud=0.0, grime=0.4, seed=59)
    mail = G.maille('maille', color='#505256', rust=0.35, blood=0.15, seed=5)
    liner = G.cloth('liner', color='#6b5d49', blood=0.2, mud=0.0, grime=0.7, seed=64)
    breech = G.cloth('breeches', color='#332e28', blood=0.1, mud=1.6, seed=37)
    boots = G.leather('boots', color='#3a2a1d', mud=2.0, seed=12, crackle=0.08, cells=130.0)
    soles = G.leather('soles', color='#231a13', mud=2.4, seed=13, crackle=0.05)
    gloves = G.leather('gloves', color='#3c2b1c', seed=41, crackle=0.1, cells=120.0)
    leather = G.leather('leather', color='#4a3421', seed=11, crackle=0.12, cells=110.0)
    strap_m = G.leather('straps', color='#38271a', seed=83, crackle=0.1, cells=120.0)
    rope = G.cloth('rope', color='#8a7a5c', blood=0.08, mud=0.6, grime=0.7, seed=61)
    linen = G.cloth('linen', color='#a89c82', blood=0.5, mud=0.0, grime=0.6, seed=78, kind='bone')
    cover = G.leather('bookcover', color='#43270f', seed=62, crackle=0.12, cells=110.0)
    pages = G.cloth('pages', color='#a3946f', blood=0.0, mud=0.0, grime=0.8, seed=66, kind='bone')
    bead_m = G.wood('beads', color='#3a2417', seed=67)
    mudm = G.cloth('mudcake', color='#2e2419', blood=0.0, mud=2.0, grime=0.5, seed=68)
    brass = G.brass('brass')
    old_gilt = G.brass('old_gilt', color='#6e5629', tarnish=0.8, blood=0.1, seed=14, film=0.38)
    iron = G.steel('iron', color='#36383a', rust=0.55, blood=0.1, seed=6, edge=0.6, scratch=0.6, dirt=0.5)
    clasp = G.steel('clasp', color='#3a3c3e', rust=0.6, blood=0.1, seed=16, edge=0.15, scratch=0.6, dirt=0.5)
    wood = G.wood('wood')

    # ---------------------------------------------------------------- legs: breeches, tall boots
    br_, up_, so_, bs_ = S('breeches', blend=0.008, color='#332e28'), S('boots', detail=0.0027, color='#3a2a1d'), S('soles', detail=0.0026), S('bootstraps', blend=0.002, detail=0.0024)
    bi_, mu_ = S('bootirons', blend=0.001, detail=0.0018), S('bootmud', blend=0.004)
    for side, s in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = J['hp_' + side], J['kn_' + side], J['an_' + side]
        br_.add(PD.limb([hp + Vector((0, 0, -0.05)), hp.lerp(kn, 0.5), kn + Vector((0, 0.004, 0.03)), kn + Vector((0, 0.004, -0.17 * hf))],
                        [2 * leg[0] - 0.01, 2 * leg[1] + 0.01, 2 * leg[2] + 0.02, 2 * leg[3] + 0.02]))
        rnd = random.Random(seed + int(s))
        for k in range(6):                      # bagged over the knee and into the boot
            br_.add(PD.group([FC.wrinkle((0.06 - 0.04 * k) * hf, leg[2] + 0.013, -90 + rnd.uniform(-60, 60), rnd.uniform(150, 230), 0.02, rnd.uniform(-0.025, 0.025))], at=kn, blend=0.012))
        up, so, st, bk, mud = FC.boot(an, kn, s, *f['foot'], hf, leg[3], leg[4], 0.36, seed)
        up_.add(PD.group(up, blend=0.006))
        so_.add(PD.group(so, blend=0.002))
        bs_.add(PD.group(st, blend=0.0015))
        bi_.add(*[FC.buckle(0.024, 0.03, 0.0075, at=p, turn=(0, 0, y)) for p, y in bk])
        mu_.add(*mud)
    parts += [br_.mesh(breech), up_.mesh(boots), so_.mesh(soles), bs_.mesh(strap_m), bi_.mesh(clasp), mu_.mesh(mudm)]

    # ---------------------------------------------------------------- the hauberk: its body, its skirt to the knee
    hb = S('hauberk', blend=0.012, detail=0.0032, color='#5b5e62')
    secs = []
    for u in (0.9, 0.98, 1.06, 1.15, 1.24, 1.33, 1.42, 1.48, 1.52):
        w, tf, tb = (float(x) for x in fr.torso(u))
        secs.append((u * hf, w + 0.01, (tf + tb) / 2 + 0.01, (tb - tf) / 2))
    hb.add(FM.tube(secs, 0.03))
    skirt = FC.Sheet(GB.Drape(D, 1.0 * hf, 0.52 * hf, [5.0 * k for k in range(72)], 0.009, rows=14, oy=0.01, flare=0.006, arms=False, closed=True),
                     18, lambda t: 0.002 + 0.006 * t, seed + 3, ragged=0.02, dag=(24, 0.05))
    parts += [hb.mesh(mail), S('mailskirt', blend=0.007, detail=0.0036, color='#5b5e62').add(skirt.cloth(64, thick=0.012, rows=4, seed=seed, blend=0.007)).mesh(mail)]

    # ---------------------------------------------------------------- the surcoat: belted, deep in folds, torn at the hem
    zb = (1.05 + 1.5 * wdef) * hf               # his at the hips, hers cinched at her natural waist
    z0, z1 = 1.5 * hf, 0.34 * hf
    tb_ = (z0 - zb) / (z0 - z1)

    def amp(t):
        if t < tb_:
            return 0.0025 + 0.0045 * min(1.0, (tb_ - t) / 0.07) * min(1.0, 0.3 + t * 3.0)
        return 0.0025 + 0.0215 * ((t - tb_) / (1.0 - tb_)) ** 0.7
    # two parts a side, the breast and the skirt, lapped under the girdle where nobody sees it (one part took a minute to build)
    ts = [0.0, 0.3 * tb_, 0.55 * tb_, 0.75 * tb_, 0.88 * tb_, 0.955 * tb_, tb_ + 0.01]
    tk = [tb_ - 0.01, tb_ + 0.02, tb_ + 0.06] + [tb_ + (1.0 - tb_) * u for u in (0.22, 0.42, 0.62, 0.82, 1.0)]
    front = FC.Sheet(GB.Drape(D, z0, z1, [-150.0 + 3.0 * k for k in range(41)], 0.022, rows=40, oy=0.01, flare=0.036, arms=False, cinch=(zb, 0.02)),
                     15, amp, seed + 2, drift=5.0, ragged=0.035)
    back = FC.Sheet(GB.Drape(D, z0, z1, [30.0 + 3.0 * k for k in range(41)], 0.022, rows=40, oy=0.01, flare=0.042, arms=False, cinch=(zb, 0.02)),
                    12, amp, seed + 1, drift=5.0, ragged=0.04)

    def over(a, z, lift):
        """A place on whatever is outermost there: the surcoat front or back, the mail at its slits."""
        a = ((a + 180.0) % 360.0) - 180.0
        if -150.0 <= a <= -30.0:
            return front.on(a, z, lift)
        if 30.0 <= a <= 150.0:
            return back.on(a, z, lift)
        return D.on(a, z, 0.016 + lift, oy=0.01)[0]
    rnd = random.Random(seed + 21)
    for nm, sheet, n in (('front', front, 56), ('back', back, 46)):
        top, sk = S(f'surcoat_{nm}', blend=0.006, color='#b8ad94'), S(f'surcoat_{nm}_skirt', blend=0.006, color='#b8ad94')
        top.add(sheet.cloth(n, thick=0.0115, ts=ts, over=2.1, seed=seed, blend=0.006))
        sk.add(sheet.cloth(n, thick=0.0115, ts=tk, over=2.1, jag=0.012, seed=seed, blend=0.006))
        for a in (sheet.a0, sheet.a1):          # the slits' turned edges
            top.add(PD.limb([sheet.at(a, t, 0.001) for t in ts], 0.0145, blend=0.003))
            sk.add(PD.limb([sheet.at(a, t, 0.001) for t in tk[:-1]] + [sheet.at(a, sheet.tear(a) * 0.985)], 0.0145, blend=0.003))
        if sheet is front:
            for k in range(15):                 # gathered into the girdle, above and below
                a = -146.0 + 112.0 * (k + rnd.uniform(0.2, 0.8)) / 15
                h = rnd.uniform(0.05, 0.12) * hf
                top.add(PD.limb([sheet.on(a, zb + 0.008, -0.001, False), sheet.on(a + (a + 90) * 0.04, zb + h * 0.5, -0.002, False), sheet.on(a + (a + 90) * 0.1 + rnd.uniform(-3, 3), zb + h, -0.004, False)],
                                [0.013, 0.0125, 0.005], blend=0.009))
                a = -146.0 + 112.0 * (k + rnd.uniform(0.2, 0.8)) / 15
                h = rnd.uniform(0.07, 0.16) * hf
                sk.add(PD.limb([sheet.on(a, zb - 0.008, -0.001, False), sheet.on(a, zb - h * 0.5, -0.001, False), sheet.on(a + rnd.uniform(-3, 3), zb - h, -0.004, False)], [0.012, 0.0135, 0.005], blend=0.009))
            hem = [sheet.at(a, sheet.tear(a) - 0.036, 0.0035) for a in [sheet.a0 + (sheet.a1 - sheet.a0) * k / 44 for k in range(45)]]
            sk.add(PD.limb(hem, 0.0068, blend=0.003))        # the hem's stitched turn
            sk.add(sheet.rip(-128.0, 0.13, 0.034), sheet.rip(-71.0, 0.2, 0.03, -4.0), sheet.rip(-46.0, 0.09, 0.03))
        parts += [top.mesh(surcoat), sk.mesh(surcoat)]
    cr, st_ = FC.cross(front, 1.235 * hf, 0.125 * hf, 0.07 * hf, seed=seed)
    parts.append(S('cross', blend=0.003, detail=0.0024, color='#5e1712').add(PD.group(cr)).mesh(dye))
    parts.append(S('crossthread', blend=0.0006, detail=0.0017, color='#8d7f64').add(*st_).mesh(thread))
    if vet:                                     # patched, low on the front, in somebody else's cloth
        pc = S('patch', blend=0.003, detail=0.0026, color='#5a4733')
        a0, a1, p0, p1 = -112.0, -80.0, 0.79 * hf, 0.6 * hf
        pc.add(front.patch(a0, a1, p0, p1, n=17, lift=0.0065, thick=0.009, seed=seed))
        parts.append(pc.mesh(G.cloth('patch', color='#5a4733', blood=0.3, seed=55)))
        sx = S('patchthread', blend=0.0006, detail=0.0017, color='#8d7f64')
        for i in range(24):                     # big field stitches round it
            e, u = divmod(i, 6)
            u = (u + 0.5) / 6
            a, z = ((a0 + (a1 - a0) * u, p0), (a1, p0 + (p1 - p0) * u), (a1 - (a1 - a0) * u, p1), (a0, p1 + (p0 - p1) * u))[e]
            da, dz = ((0, 0.011), (2.6, 0), (0, -0.011), (-2.6, 0))[e]
            sx.add(PD.limb([front.on(a - da, z - dz, 0.0125, False), front.on(a, z, 0.0125, False), front.on(a + da, z + dz, 0.004, False)], 0.006))
        parts.append(sx.mesh(thread))

    # ---------------------------------------------------------------- the girdle: rope twice round, knotted, its ends hanging
    gd = S('girdle', blend=0.001, detail=0.0022, color='#8a7a5c')
    for dz, ph in ((0.0105, 0.0), (-0.0115, 1.4)):
        gd.add(FC.rope([over(a, zb + dz + 0.004 * math.sin(math.radians(a) * 2 + ph), 0.008) for a in range(0, 360, 8)], 0.023, closed=True))
    ka = -62.0
    kp = over(ka, zb, 0.02)
    kn_ = Vector((math.cos(math.radians(ka)), math.sin(math.radians(ka)), 0.0))
    gd.add(PD.group([PD.limb([(-0.03, 0.002, 0.012), (-0.008, -0.014, 0.012), (0.012, -0.016, -0.006), (0.004, -0.004, -0.024)], 0.019), PD.limb([(0.028, 0.002, 0.008), (0.006, -0.02, 0.002), (-0.014, -0.014, -0.012), (-0.01, -0.002, -0.026)], 0.019, blend=0.001),
                     PD.limb([(-0.012, -0.004, 0.022), (0.0, -0.026, 0.004), (0.01, -0.012, -0.02)], 0.018, blend=0.001)], **FC.facing(kp, kn_)))
    for dx, ln, sw, sd in ((-0.012, 0.37, (-0.014, -0.02), 1), (0.016, 0.3, (0.012, -0.024), 2)):
        gd.add(*FC.rope_end(kp + Vector((dx, 0, -0.012)) + kn_ * 0.004, kn_, ln * hf, 0.019, sway=sw, seed=sd))
    parts.append(gd.mesh(rope))

    # ---------------------------------------------------------------- the mail mantle, the coif pushed back into rolls
    def hem(a):
        q = math.radians(a)
        return -0.045 * hf * abs(math.cos(q)) ** 1.5 + 0.012 * hf * max(0.0, math.sin(q))
    mant = FC.Sheet(GB.Drape(D, 1.585 * hf, 1.405 * hf, [5.0 * k for k in range(72)], 0.041, rows=16, oy=0.01, collar=(0.1 * hs + 0.012, 0.55), flare=0.012, arms=False, closed=True, hem=hem),
                    14, lambda t: 0.004 + 0.0105 * min(1.0, t * 1.3), seed + 4, drift=8.0, ragged=0.03, dag=(22, 0.19))
    mt = S('mantle', blend=0.007, detail=0.003, color='#5b5e62')
    mt.add(mant.cloth(92, thick=0.0125, rows=7, over=2.1, seed=seed, blend=0.007, even=True))
    parts.append(mt.mesh(mail))
    cf = S('coif', blend=0.007, detail=0.0028, color='#5b5e62')
    R0 = 0.1 * hs + 0.02
    cf.add(PD.group(FM.wrap((0, 0, 0), R0 + 0.008, R0 * 0.95 + 0.008, 0.056, turns=1, rise=0.02, lumpy=0.26, seed=seed + 1)
                    + FM.wrap((0.002, 0.002, 0.026), R0, R0 * 0.95, 0.044, turns=1, rise=0.02, lumpy=0.34, seed=seed + 5)
                    + FM.wrap((-0.002, 0.004, 0.049), R0 - 0.007, R0 * 0.95 - 0.007, 0.034, turns=1, rise=0.02, lumpy=0.3, seed=seed + 9),
                    at=(0.0, 0.01, 1.54 * hf), turn=(6.0, -2.0, 0.0)))
    cf.add(PD.group([PD.ball((0, 0, 0), (0.24, 0.12, 0.12)), PD.ball((0.07, 0.01, -0.02), (0.12, 0.12, 0.13)), PD.ball((-0.075, 0.012, -0.025), (0.12, 0.12, 0.13)),      # the hood itself, slumped behind
                     PD.limb([(-0.1, -0.03, 0.03), (0, -0.05, 0.05), (0.1, -0.03, 0.035)], 0.03, blend=0.01), PD.limb([(-0.09, 0.0, 0.05), (0.0, 0.01, 0.062), (0.09, 0.0, 0.052)], 0.026, blend=0.01)],
                    at=V(0.0, 0.0, 1.525) + Vector((0, R0 + 0.03, 0)), blend=0.02))
    parts.append(cf.mesh(mail))
    ln_ = S('liner', blend=0.003, detail=0.0026, color='#6b5d49')
    ln_.add(PD.group(FM.wrap((0, 0, 0), R0 - 0.022, (R0 - 0.022) * 0.95, 0.03, turns=1, rise=0.02, lumpy=0.3, seed=seed + 31)      # the arming cap's collar, rolled inside it
                     + FM.wrap((0, 0, 0.02), R0 - 0.025, (R0 - 0.025) * 0.95, 0.026, turns=1, rise=0.02, lumpy=0.34, seed=seed + 33) + [FM.ring(-0.02, R0 - 0.022, (R0 - 0.022) * 0.95, 0.05, 0.018)],
                     at=(0.0, 0.01, 1.56 * hf), turn=(7.0, 0, 0)))
    parts.append(ln_.mesh(liner))
    lc = S('lace', blend=0.001, detail=0.002, color='#38271a')          # the thong that drew the coif shut, hanging loose
    p0 = mant.at(270.0, 0.2, 0.006, True)
    for sx, L in ((-1, 0.62), (1, 0.8)):
        lc.add(PD.limb([mant.at(270.0 + sx * 9, 0.05, 0.02, True), mant.at(270.0 + sx * 4, 0.16, 0.012, True), p0 + Vector((0, -0.006, 0)), mant.at(270.0 - sx * 5, 0.36, 0.008, True), mant.at(270.0 - sx * (6 + 2 * L), L, 0.007, True)], 0.0082))
        lc.add(PD.ball(mant.at(270.0 - sx * (6 + 2 * L), L, 0.007, True), 0.0135))
    lc.add(PD.ball(p0 + Vector((0, -0.007, 0)), (0.018, 0.014, 0.014)))
    parts.append(lc.mesh(strap_m))

    # ---------------------------------------------------------------- arms: mail sleeves, the arming coat's cuffs, gauntlet gloves
    rs = (arm[0] + 0.015, arm[1] + 0.017, arm[2] + 0.014, arm[3] + 0.027)
    for side, tag in (('l', lway), ('r', f'_{way}')):
        sh, el, wr = J['sh_' + side], J['el_' + side], J['wr_' + side]
        sm = S(f'sleeve_{side}{tag}', blend=0.01, color='#5b5e62')
        sm.add(*FC.sleeve(sh, el, wr, rs, end=0.64, seed=seed + (side == 'r')))
        parts.append(sm.mesh(mail))
        parts.append(S(f'cuff_{side}{tag}', blend=0.003, color='#6b5d49').add(FC.quilt(el, wr, arm[2] + 0.004, arm[3] + 0.018, 0.55, 0.82)).mesh(liner))
    for side, tag in (('l', lway), ('r', f'_{hold}')):
        if not armed:
            o, th = FC.glove_at(fr, side, hsize, palm=(-1.0 if side == 'l' else 1.0, 0, 0), grip=(0, -1, 0))
        elif side == 'l':                       # over the lantern's ring, knuckles up
            o, th = FC.glove_at(fr, side, hsize, palm=tuple(-Vector(fr._palm('l', fr.hand_dir('l')))))
        else:
            p = Vector(fr._palm('r', fr.hand_dir('r')))
            o, th = FC.glove_at(fr, side, hsize, palm=tuple(p if p.x > 0 else -p))
        gl = S(f'glove_{side}{tag}', blend=0.003, detail=0.0024, color='#46321f')
        gl.add(PD.group(FC.glove(hsize, th, cuff=0.105, seed=seed), **o))
        parts.append(gl.mesh(gloves))

    # ---------------------------------------------------------------- hung from the girdle: the book, the beads, the satchel
    def hang(top, foot, out):
        """The at/turn that stand a group between two points, its -Y toward `out`; its origin at the foot."""
        z = (Vector(top) - Vector(foot)).normalized()
        return FM.seat(foot, z, back=tuple(-Vector(out)))
    ba = -121.0
    tilt = Vector((math.cos(math.radians(ba)), math.sin(math.radians(ba)), 0.0))
    bz = zb - 0.135 * hf
    foot = over(ba, bz - 0.06, 0.036)
    tp = over(ba, zb + 0.02, 0.016)
    hide, leaf, gilt = FC.book(tail=0.086 * hf, seed=seed)
    up = (tp - foot).normalized()
    o = hang(tp, foot, tilt)
    o['at'] = tuple(tp - up * (0.069 + 0.086 * hf + 0.004))
    parts.append(S('book', blend=0.002, detail=0.0022, color='#4a2318').add(PD.group(hide, blend=0.002, **o)).mesh(cover))
    parts.append(S('bookleaves', blend=0.0006, detail=0.0018, color='#a3946f').add(PD.group(leaf, blend=0.0006, **o)).mesh(pages))
    parts.append(S('bookgilt', blend=0.001, detail=0.0017, color='#6b5426').add(PD.group(gilt, blend=0.001, **o)).mesh(old_gilt))
    bd = S('beads', blend=0.0006, detail=0.0018, color='#3a2417')
    loop = [over(-98.0 + 1.6 * k, zb - 0.02 - 0.17 * hf * math.sin(math.pi * k / 11) ** 0.75, 0.013) for k in range(12)]
    Q = FC.smooth(loop, 0.0145)
    bd.add(PD.limb(Q[::2], 0.0042), FM.rivets([q for i, q in enumerate(Q) if i % 11], 0.0128), FM.rivets([q for i, q in enumerate(Q) if i % 11 == 0], 0.0175))
    low = min(Q, key=lambda q: q.z)
    bd.add(PD.limb([low, over(-90.0, low.z - 0.03, 0.013)], 0.0045), FM.rivets([over(-90.0, low.z - 0.012, 0.013), over(-90.0, low.z - 0.026, 0.013)], 0.0125))
    parts.append(bd.mesh(bead_m))
    cx = over(-90.0, low.z - 0.06, 0.014)
    parts.append(S('beadcross', blend=0.001, detail=0.0017, color='#6b5426').add(PD.limb([cx + Vector((0, 0, 0.026)), cx + Vector((0, 0, -0.03))], (0.0095, 0.0075, 0.0095)), PD.limb([cx + Vector((-0.017, 0, 0.007)), cx + Vector((0.017, 0, 0.007))], (0.0095, 0.0075, 0.0095))).mesh(old_gilt))
    if not cmd:     # (the Commander leaves the satchel behind)
        sp_, _ = D.on(-4.0, zb - 0.105 * hf, 0.088, oy=0.01)
        q = math.radians(-30.0)
        o = FC.facing(sp_, (math.cos(q), math.sin(q), 0.12), spin=-4.0)
        hide, st, lin, bk = FC.satchel(0.2 * (0.5 + 0.5 * hf), 0.17 * (0.5 + 0.5 * hf), 0.076, seed)
        parts.append(S('satchel', blend=0.004, detail=0.0026, color='#4a3421').add(PD.group(hide, blend=0.004, **o)).mesh(leather))
        ss = S('satchelstraps', blend=0.002, detail=0.0023, color='#38271a').add(PD.group(st, **o))
        way_ = [(-9.0, zb - 0.02)] + [(a, zb + u * (1.43 * hf - zb)) for a, u in ((-16.0, 0.13), (-26.0, 0.3), (-35.0, 0.45), (-46.0, 0.74), (-54.0, 1.0))]
        ss.add(FC.band([over(a, z, 0.01) for a, z in way_], [Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.1)) for a, _ in way_], w=0.036, t=0.0115))
        parts.append(ss.mesh(strap_m))
        parts.append(S('satchellinen', blend=0.002, detail=0.0024, color='#a89c82').add(PD.group(lin, **o)).mesh(linen))
        bb = S('satchelbrass', blend=0.001, detail=0.0017, color='#6b5426').add(PD.group(bk, blend=0.001, **o))
        a, z = way_[3]
        bb.add(PD.group([FC.buckle(0.036, 0.048, 0.009, turn=(0, 62, 0))], **FC.facing(over(a, z, 0.018), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.1))))
        parts.append(bb.mesh(brass))

    # ---------------------------------------------------------------- rank and relics
    if cmd:      # a tarnished gilt chain of office over the mantle, its medallion on the breast
        path = [mant.on(a, 1.5 * hf - 0.085 * hf * max(0.0, -math.sin(math.radians(a))) ** 2, 0.009) for a in range(0, 361, 10)]
        nr = [mant.normal(a, 0.55) for a in range(0, 361, 10)]
        ch = S('chain', blend=0.0008, detail=0.0018, color='#6b5426')
        ch.add(*FC.links(path, nr, big=0.024, d=0.0068, every=0.0225))
        md = front.on(-90.0, 1.325 * hf, 0.034)
        ch.add(PD.group(FC.medallion(0.05), **FC.facing(md, (0, -1, 0.25))))
        parts.append(ch.mesh(old_gilt))
    if vet:      # a dead man's spaulder, blackened; a reliquary on a chain
        blackened = G.steel('blackened', color='#45474a', rust=0.35, blood=0.2, seed=4, edge=1.2, dirt=0.45)
        q = 1.05 * (f['deltoid'] + 0.025) / (M0.f['deltoid'] + 0.025) + (0.05 if sex == 'female' else 0.0)
        sp = J['sh_l'] + Vector((0.018, -0.002, 0.03 * hf))
        dome, rv = FC.spaulder(q, 1.0)
        o = FM.seat(sp, (0.34, -0.05, 1.0))
        pl = S('spaulder', blend=0.003, detail=0.0026, color='#45474a').add(PD.group(dome, blend=0.003, **o))
        parts.append(pl.mesh(blackened))
        R = FC.frame((0.34, -0.05, 1.0))
        vb = S('spaulderbrass', blend=0.0008, detail=0.0017, color='#6b5426').add(FM.rivets([sp + R @ p for p in rv], 0.014))
        sb = S('spaulderstrap', blend=0.002, detail=0.0024, color='#38271a')      # it is strapped across the mantle to the other side
        kx, ky = (150.0, 180.0, 196.0, 212.0, 228.0, 244.0, 260.0, 276.0, 292.0, 306.0, 330.0), (0.2, 0.22, 0.28, 0.38, 0.5, 0.6, 0.64, 0.63, 0.58, 0.5, 0.36)
        ang = [(332.0 - 4.0 * k, float(np.interp(332.0 - 4.0 * k, kx, ky))) for k in range(45)]
        way_ = [FC.spaulder_skin(sp, R, q, 1.0, mant.at(a, t, 0.0138, True), 0.004) for a, t in ang]
        way_ = [p for p, (a, _) in zip(way_, ang) if a < 325.0]                 # riveted to the front of its dome
        sb.add(FC.band(way_, [mant.normal(a, t) for a, t in ang if a < 325.0], w=0.03, t=0.0085))
        vb.add(FM.rivets([way_[1] + (way_[1] - sp).normalized() * 0.005], 0.013))
        parts.append(sb.mesh(strap_m))
        vb.add(PD.group([FC.buckle(0.036, 0.044, 0.009, turn=(0, 8, 0))], **FC.facing(mant.at(262.0, 0.64, 0.0185, True), mant.normal(262.0, 0.64))))
        parts.append(vb.mesh(brass))
        rp = front.on(-80.0, 1.292 * hf, 0.026)
        gilt, glass = FC.reliquary()
        o = FC.facing(rp, (math.cos(math.radians(-80)), math.sin(math.radians(-80)), 0.12), spin=3.0)
        rg = S('reliquary', blend=0.001, detail=0.0018, color='#6b5426').add(PD.group(gilt, blend=0.001, **o))
        ring = rp + Vector((0, 0.0, 0.062))
        for a, t in ((248.0, 0.18), (300.0, 0.14)):
            pth = [ring, mant.at((a + 278.0) / 2 + (2 if a > 270 else -2), 0.86, 0.012, True), mant.at((a * 2 + 278.0) / 3, 0.52, 0.009, True), mant.at(a, t, 0.012, True)]
            Q = FC.smooth(pth, 0.0085)
            rg.add(PD.limb(Q[::2], 0.0042), FM.rivets(Q, 0.0076))
        parts.append(rg.mesh(old_gilt))
        parts.append(S('reliquaryglass', blend=0.001, detail=0.0018, color='#7a1f16').add(PD.group(glass, **o)).mesh(G.flat('relic_glass', '#6b1a12', rough=0.15)))

    # ---------------------------------------------------------------- the lantern and the light it throws
    if armed:
        bail = Vector(fr.fist('l')) + Vector((0, 0, 0.004))
        lt_iron, panes, fl = FC.lantern(0.057, 0.152)
        o = dict(at=tuple(bail), turn=(0.0, 0.0, 9.0))
        parts.append(S('lantern', blend=0.0015, detail=0.0019, color='#3f4144').add(PD.group(lt_iron, blend=0.0015, **o)).mesh(iron))
        if rev:
            glow_c, hm = '#b98cf0', FC.horn('lantern_horn_rev', bail + fl, '#e6d6ff', '#a374ec', '#56359a')
        else:
            glow_c, hm = '#ffb45a', FC.horn('lantern_horn', bail + fl, '#ffcf7c', '#ee8e32', '#94420f')
        pn = S('lanternpanes', blend=0.001, detail=0.0026, color='#d4914a').add(PD.group(panes, **o)).mesh(hm)
        pn.visible_shadow = False               # the horn lets its light out, the cage bars it
        parts.append(pn)
        parts.append(K.glow('lantern_light', bail + fl, glow_c, 0.6, radius=0.02))

    # ---------------------------------------------------------------- the head
    if head:
        if look is None:
            look = dict(LK.anchor(sex, commander=cmd, veteran=vet), seed=seed)
        hroot, _ = LK.build_head(look, gaze=16.0 if v.get('portrait') else 0.0,
                                 tag=None if look.get('anchor') else look['id'])
        hroot.matrix_world = H
        parts.append(hroot)
    if rev:
        parts.append(K.glow('face_glow', Vector(H.translation) + Vector((0.0, -0.105, 0.012)), '#b98cf0', 0.18, radius=0.012))

    # ---------------------------------------------------------------- the Commander's banner, strapped to the back
    if cmd:
        yb = back.on(90.0, 1.2 * hf, 0.03).y
        pole = S('banner_pole', color='#3b2c1e')
        pole.add(PD.limb([V(0.02, yb, 0.95), V(0.02, yb + 0.02, 1.6), V(0.02, yb + 0.04, 2.3)], [0.038, 0.036, 0.031]),
                 PD.limb([V(-0.29, yb + 0.036, 2.2), V(0.02, yb + 0.032, 2.205), V(0.33, yb + 0.036, 2.195)], [0.024, 0.028, 0.024], blend=0.004))
        parts.append(pole.mesh(wood))
        tip = S('banner_finial', color='#6b5426')       # a plain turned ball on the staff's end
        tip.add(PD.ball(V(0.02, yb + 0.04, 2.325), 0.056), FM.ring(2.3 * hf, 0.02, 0.02, 0.014, 0.012, at=(0.02, yb + 0.04, 0)))
        parts.append(tip.mesh(brass))
        cz = (2.19 - 0.29) * hf
        flag_m = G.cloth('banner', color='#551714', blood=0.25, mud=0.0, seed=23, device=(0.02, cz, 0.12, '#b39a62'))
        fg = S('banner', color='#551714')
        fg.add(FM.cloth(0.6, 0.64 * hf, folds=5, depth=0.016, thick=0.011, tatter=0.3, bulge=-0.02, flare=1.02, seed=seed + 12, rips=2, at=V(0.02, yb + 0.026, 2.2)))
        parts.append(fg.mesh(flag_m))
        ls = S('banner_lash', blend=0.001, detail=0.0022, color='#8a7a5c')
        for z in (2.205, 2.18):
            ls.add(FM.ring(z * hf, 0.024, 0.024, 0.012, 0.01, n=12, at=(0.02, yb + 0.037, 0)))
        parts.append(ls.mesh(rope))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
