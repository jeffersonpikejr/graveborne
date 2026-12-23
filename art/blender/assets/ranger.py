"""RANGER: the Harrier. The company's eyes, and its second silhouette, modelled in Claude 3D Builds.

Brief (in the Line-Breaker's register): a lean, weathered skirmisher who lives out ahead of the column. At 26 px a
Ranger is the hood and a rain-dark cloak. The hood is worn low, its front out over the brow so the eyes sit in its
shadow and the jaw, the mouth and the beard carry the soldier; it comes with a capelet that hangs from the shoulders in
deep folds, a cowl bunched at the throat, and the cloak falls from under it to the calf, moss-dark wool gone black at the
mud-soaked hem. No plate: a square-quilted jack in dirty undyed wool, a scuffed leather jerkin laced over it with a
skirt of lappets, laced leather bracers, two belts, wound shins with their thongs, soft slouched boots, half-gloves.
His barrel chest and her waist and hips show through. Tarnished gold only as buckles.

Commander (any class; here on the Ranger): the banner strapped to the back, one mark of rank (a tarnished gilt cloak
clasp). Veteran (level 5, the double shot): dead men's gear: a mail mantle under the capelet, a blackened steel bracer
with gilt rivets, wool patched with somebody else's cloth. Revenant: the same kit drained to grave-grey, violet light in
the cracks and the eyes.

Every part is written here as 3D Builds shapes (gb/pd.py, gb/forms.py, gb/forms_ranger.py) into art/builds/ranger, one
part per material. What a Ranger is armed with and carries it in is not modelled: art/weapons keeps it as the flat
picture it was. The hands stand exactly where that picture's grips are (pose), and the strap across the chest is here.

Under the hood a head keeps what fits: the crown styles (topknot, bun, braided crown) flatten under it, hair keeps what
fits inside it or falls out through the opening, and a ponytail comes out under the jaw and forward over the shoulder
(add_head).
"""
import math
import random

from mathutils import Vector
import numpy as np

from gb import armor as A
from gb import body as BD
from gb import forms as FM
from gb import forms_ranger as FR
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD
from gb.garb import Drape

FIG_SCALE = 0.6          # 1 m = 0.6 tile, as every humanoid
FAMILY = 'ranger'

VARIANTS = {}
for _w in ('', '_spear'):
    for _t, _v in (('', {}), ('_commander', {'commander': True}), ('_veteran', {'veteran': True}),
                   ('_revenant', {'revenant': True}), ('_commander_revenant', {'commander': True, 'revenant': True})):
        for _f, _sex in (('m', 'male'), ('f', 'female')):
            VARIANTS[f'ranger{_w}{_t}_{_f}'] = dict(_v, sex=_sex, **({'weapon': 'spear'} if _w else {}))

LEAN = 8.0               # what the left hand holds leans out this far from upright at its top (degrees)
_LAST = {}               # sex -> the last build's capelet (add_head lays a ponytail on it)


def pose(sex, weapon='bow'):
    """The Ranger's body and pose: the left fist forward before the hip, round something upright; or the right fist at
    the side, round something that stands on the ground; or (None) the arms at rest, as the reference sheet stands."""
    fr = BD.Frame(sex)
    hf, f = fr.hf, fr.f
    if weapon == 'spear':
        fr.reach('r', (-(f['shoulder'] + 0.075), -0.2 * hf, 1.03 * hf), pole=(-0.45, 0.45, -1.0), grip=(0.0, 0.0, 1.0))
    elif weapon == 'bow':
        t = math.radians(LEAN)
        fr.reach('l', (f['shoulder'] + 0.04, -0.285 * hf, 1.12 * hf), pole=(0.35, 0.3, -1.0),
                 grip=(math.sin(t), -0.05, math.cos(t)))
    return fr


def head_frame(sex, portrait=False):
    return BD.Frame(sex).head_frame(portrait)


def _tail_path(cape, H):
    """A ponytail under the hood, in head space: tied low behind the left ear, brought forward inside the hood along
    the neck and out of its opening under the jaw, then over the capelet on the left shoulder."""
    Hi = H.inverted()
    pts = [Vector((0.058, 0.05, -0.06)), Vector((0.085, 0.005, -0.125)), Vector((0.062, -0.05, -0.18))]
    for a, t, lift in ((-44.0, 0.0, 0.02), (-54.0, 0.28, 0.018), (-63.0, 0.6, 0.016), (-69.0, 0.9, 0.014)):
        pts.append(Hi @ (cape.at(a, t, lift, env=True) + Vector((0.0, 0.0, 0.006 if t == 0.0 else 0.0))))    # over the collar, then down
    return pts


def add_head(fig, look, sex, portrait=False):
    """Seat a look's head, fitted to the hood, on a figure built with head=False; returns the head's root."""
    last = _LAST.get(sex)
    H = BD.Frame(sex).head_frame(portrait)
    hood = {'tail': _tail_path(last['cape'], H)} if (last and look['style'] == 'tail') else True
    hroot, _ = LK.build_head(look, gaze=16.0 if portrait else 0.0, tag=None if look.get('anchor') else look['id'],
                             hood=hood)
    hroot.matrix_basis = H
    hroot.parent = fig
    return hroot


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: a soldier's own face (gb/looks.py); by default the variant's anchor face.
    head=False leaves the head off, for the look pipeline (render.py --looks) to seat each look's head."""
    sex = v.get('sex', 'male')
    rev, cmd, vet = v.get('revenant', False), v.get('commander', False), v.get('veteran', False)
    spear = v.get('weapon') == 'spear'
    armed = v.get('armed', True)
    M.set_mode(revenant=rev)
    way = ('spear' if spear else 'bow') if armed else 'rest'          # the pose, and the parts that are cut to it
    fr = pose(sex, way if armed else None)
    hf, f, f_ = fr.hf, fr.f, sex[0]
    D = FR.Body(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    s_head = fr.head_scale
    M0 = BD.Frame('male')
    wdef = (fr.hips() - float(fr.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    J = {k: Vector(p) for k, p in fr.joints.items()}
    arm, leg = f['arm'], f['leg']
    hsize = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2
    bust = f['bust']
    parts, brass_pts = [], []

    def S(name, blend=0.004, detail=0.0028, color='#6b5d47', **k):
        return PD.Sculpt(FAMILY, f'{name}_{f_}', blend=blend, detail=detail, color=color, **k)

    # ---------------------------------------------------------------- materials
    wool = G.cloth('ranger_wool', color='#3b4532', blood=0.12, mud=1.9, grime=0.7, seed=31)
    cloak_m = G.cloth('ranger_cloak', color='#2f382a', blood=0.1, mud=2.1, grime=0.8, seed=32)
    jackc = G.cloth('jack', color='#7d6e54', blood=0.36, mud=1.3, grime=0.75, seed=33)
    breech = G.cloth('breeches', color='#2f2b26', blood=0.1, mud=1.6, seed=37)
    wrapc = G.cloth('wraps', color='#6b6450', blood=0.08, mud=2.6, seed=39)
    jerk = G.leather('jerkin', color='#2f2117', seed=35, crackle=0.1, cells=120.0)
    boots = G.leather('boots', color='#2c2118', mud=2.8, seed=12, crackle=0.06, cells=140.0)
    gloves = G.leather('gloves', color='#33261b', seed=41, crackle=0.1, cells=120.0)
    bracer_l = G.leather('bracer', color='#553d28', seed=43, crackle=0.1, cells=120.0)
    leather = G.leather('leather', color='#4a3422', seed=11, crackle=0.1, cells=120.0)
    cordm = G.leather('cord', color='#7a6446', seed=44, crackle=0.1)
    brass = G.brass('brass')
    old_gilt = G.brass('old_gilt', color='#4c3b1c', tarnish=1.0, blood=0.25, seed=14, film=0.6)
    clasp_m = G.brass('clasp_gilt', color='#6e5629', tarnish=0.8, blood=0.15, seed=15, film=0.45)
    wood = G.wood('wood')
    skin = G.skin('ranger_skin', '#94796a' if sex == 'male' else '#9e8476', windburn=0.35, dirt=0.6)

    # ---------------------------------------------------------------- the trunk's sections, `c` off the skin
    def sec(u, c, pinch=0.0):
        w, tf, tb = (float(x) for x in fr.torso(u))
        return u * hf, w + c - pinch, (tf + tb) / 2 + c, (tb - tf) / 2

    def on(u, a, c):
        """A place on the trunk's oval at height u, a degrees round from the figure's left (-90: the front), and the way out."""
        z, hw, hd, oy = sec(u, c)
        q = math.radians(a)
        n = Vector((math.cos(q) / hw, math.sin(q) / hd, 0.0)).normalized()
        return Vector((hw * math.cos(q), oy + hd * math.sin(q), z)), n

    def facing(n):
        return math.degrees(math.atan2(n.y, n.x)) + 90.0

    ub = 1.05 + 1.5 * wdef                       # the belt: his at the hips, hers cinched at her waist
    hr = fr.hips() + 0.016
    _, tf95, tb95 = (float(x) for x in fr.torso(0.95))
    sy, oy95 = ((tf95 + tb95) / 2.0 + 0.016) / hr, (tb95 - tf95) / 2.0

    # ---------------------------------------------------------------- legs: breeches, wound shins, thongs, boots
    br_, wr_, th_, up_, so_ = S('breeches', blend=0.008, color='#2f2b26'), S('wraps', detail=0.0026), S('thongs', detail=0.002), S('boots', detail=0.0026), S('soles')
    for side, s in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = J['hp_' + side], J['kn_' + side], J['an_' + side]
        br_.add(PD.limb([hp + Vector((0, 0, -0.02)), hp.lerp(kn, 0.5), kn + Vector((0, 0.004, 0.035)), kn + Vector((0, 0.004, -0.05 * hf))],
                        [2 * leg[0] + 0.006, 2 * leg[1] + 0.014, 2 * leg[2] + 0.02, 2 * leg[2] + 0.014]))
        d = an - kn
        for k, (dz, r, w, a0, a1, tl) in enumerate(((0.115, 0.03, 0.02, -150, 10, 0.03), (0.06, 0.027, 0.026, -190, -30, -0.026), (0.03, 0.025, 0.022, -110, 40, 0.024),
                                                    (-0.03, 0.023, 0.026, -170, -20, 0.014), (-0.052, 0.02, 0.026, -175, 150, 0.0))):     # bagged over the garter
            if s < 0:
                a0, a1, tl = -180 - a1, -180 - a0, -tl * 0.7
            br_.add(PD.group([FM.ring(-dz * hf, leg[2] + r - 0.015, leg[2] + r - 0.009, w, w * 0.82, a0, a1, n=10, wave=lambda q, a0=a0, a1=a1, tl=tl: tl * (q - a0) / (a1 - a0) - tl / 2)],
                             blend=0.014, **FM.seat(kn, d)))
        a, b = kn.lerp(an, 0.1), kn.lerp(an, 0.86)

        def shin(t, ex=0.0):
            u = 0.1 + 0.76 * t
            prof = [(0.0, leg[2] + 0.003), (0.28, leg[3] + 0.002), (0.5, leg[3] - 0.002), (0.8, leg[4] + 0.008), (1.0, leg[4] + 0.004)]
            return float(np.interp(u, [p[0] for p in prof], [p[1] for p in prof])) + ex
        wr_.add(FR.wound(a, b, shin, d=(0.0155, 0.0155, 0.035), pitch=0.03 * hf, side=s, seed=3 + s))
        L = (b - a).length
        for sg in (1.0, -1.0):                      # the thong that holds them, crossed up the shin
            pts = []
            for k in range(49):
                t = k / 48
                q = math.radians(-90.0) + sg * math.tau * 2.5 * (t + 0.05)
                r = shin(t, 0.0085)
                pts.append((r * math.cos(q), r * math.sin(q), L * t))
            th_.add(PD.group([PD.limb(pts, (0.0095, 0.0095, 0.011))], blend=0.001, **FM.seat(a, b - a)))
        r = shin(0.0, 0.0082)
        th_.add(PD.group([FM.ring(0.006, r, r, 0.017, 0.01), FM.ring(0.024, r + 0.001, r + 0.001, 0.012, 0.01),
                          PD.ball((s * 0.012, -r - 0.006, 0.014), (0.026, 0.02, 0.024)),
                          *[PD.limb([(s * (0.012 + sx * 0.004), -r - 0.007, 0.018)] + [(s * (0.012 + sx * (0.008 + 0.16 * z) + 0.004 * math.sin(z * 90)), -shin(z / L, 0.017), z) for z in zs], (0.0115, 0.007, 0.0115))
                            for sx, zs in ((-1.0, (0.036, 0.056, 0.074)), (1.0, (0.036, 0.06, 0.086, 0.102)))]],
                         blend=0.0015, **FM.seat(a, b - a)))
        up, so, st = FR.boot(an, s, *f['foot'], hf, leg[4] + 0.015, leg[4] + 0.007, 0.205)
        up_.add(PD.group(up, blend=0.006))
        so_.add(PD.group(so, blend=0.002))
        th_.add(PD.group(st, blend=0.0015))
    parts += [br_.mesh(breech), wr_.mesh(wrapc), up_.mesh(boots), so_.mesh(leather), th_.mesh(leather)]

    # ---------------------------------------------------------------- the jack: its trunk, its square-quilted skirt
    jk = S('jack', blend=0.004, detail=0.003)
    jk.add(FM.tube([sec(u, 0.018) for u in (0.98, 1.05, 1.12, 1.2, 1.3, 1.4, 1.47)], 0.03))
    jk.add(FM.tube([(1.49 * hf, 0.1 + fr.d('neck'), 0.095, 0.008), (1.53 * hf, 0.082 + fr.d('neck'), 0.08, 0.004), (1.555 * hf, 0.08 + fr.d('neck'), 0.077, 0.0)], 0.02),
           FM.ring(1.558 * hf, 0.08 + fr.d('neck'), 0.077, 0.016, 0.018, blend=0.002))
    prof = [(0.0, hr - 0.022), (0.22, hr - 0.01), (0.55, hr + 0.003 + 0.12 * wdef), (1.0, hr + 0.023 + 0.12 * wdef)]
    z0, z1 = 1.0 * hf, 0.635 * hf

    def skirt(half, u, t, lift=0.0):
        """A place on one half of the jack's skirt (half: +1 the left, -1 the right; u: -1 its front edge to +1 its back)."""
        q = math.radians((86.5 - 9.0 * t) * u) if half > 0 else math.radians(180.0 - (86.5 - 9.0 * t) * u)
        r = float(np.interp(t, [p[0] for p in prof], [p[1] for p in prof])) + 0.012 * t * math.sin(u * 7.5 + half * 1.3)
        drop = (0.008 * math.sin(u * 5.0 + half) - 0.014 * abs(u) ** 3) * t
        n = Vector((math.cos(q), math.sin(q) / sy, 0.0)).normalized() * lift
        return Vector((r * math.cos(q), oy95 + r * sy * math.sin(q), z0 + (z1 - z0) * t - drop)) + n
    for half in (1, -1):                                        # two halves, split before and behind
        nq = 22
        body = []
        for k in range(nq):
            u = -1.0 + 2.0 * k / (nq - 1)
            e, g_ = skirt(half, u - 1.0 / (nq - 1), 0.6), skirt(half, u + 1.0 / (nq - 1), 0.6)
            yaw = math.atan2(g_.y - e.y, g_.x - e.x)
            c, sn__ = math.cos(yaw), math.sin(yaw)
            w = math.hypot(g_.x - e.x, g_.y - e.y)
            pts = [skirt(half, u, t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            body.append(PD.limb([(q_.x * c + q_.y * sn__, -q_.x * sn__ + q_.y * c, q_.z) for q_ in pts], (w * 1.9, 0.024, 0.024), turn=(0.0, 0.0, math.degrees(yaw)), blend=0.006))
        for k in range(-5, 13):                                  # stitched in diamonds, the wool swelling between
            for sg in (1.0, -1.0):
                u0 = -1.0 + 2.0 * (k + 0.5) / 7.5
                ta, tb = max(0.0, (-0.95 - u0) / 0.62), min(0.97, (0.95 - u0) / 0.62)
                if tb - ta > 0.12:
                    line = [ta + (tb - ta) * i / 5 for i in range(6)]
                    body.append(PD.raise_(PD.limb([skirt(half, sg * (u0 + 0.62 * t), t, 0.0125) for t in line], 0.011), by=-0.0085, blend=0.0125))
        jk.add(PD.group(body, blend=0.004))
    parts.append(jk.mesh(jackc, wear=0.009))

    # sleeves, sewn in rings, bagged at the elbow
    sl = S(f'sleeves_{way}', blend=0.004, detail=0.0028)
    for side, s in (('l', 1.0), ('r', -1.0)):
        sh, el, wr = J['sh_' + side], J['el_' + side], J['wr_' + side]
        sl.add(FR.quilted_sleeve(sh, el, arm[0] + 0.012, arm[1] + 0.015, 7, seed=11 + int(s), end=0.96, thick=0.022),
               PD.ball(el, 2 * arm[1] + 0.027, blend=0.008),
               FR.quilted_sleeve(el, wr, arm[2] + 0.015, arm[3] + 0.013, 6, seed=21 + int(s), start=0.08, end=0.9, thick=0.021))
    parts.append(sl.mesh(jackc))

    # ---------------------------------------------------------------- the jerkin: laced up the front, lappets below the belt
    jr = S('jerkin', blend=0.005, detail=0.0027, color='#2f2117')
    body = [FM.tube([sec(u, 0.029) for u in (0.95, 1.0, 1.05, 1.1, 1.17, 1.24, 1.32, 1.4, 1.46)], 0.03)]
    if bust:
        body.append(PD.ball((0.06, -float(fr.torso(1.3)[1]) + 0.01, 1.3 * hf), (0.15, 0.13, 0.135), pair=True, blend=0.03))
    else:
        body.append(PD.ball((0.075, -float(fr.torso(1.34)[1]) + 0.012, 1.34 * hf), (0.17, 0.09, 0.15), pair=True, blend=0.03))

    def front(u, x=0.0, c=0.029):
        """The jerkin's face at height u, x off the middle."""
        z, hw, hd, oy = sec(u, c)
        return oy - hd * math.sqrt(max(0.0, 1.0 - (x / hw) ** 2)) - (0.008 if u > 1.24 else 0.0)
    slit = [(1.085, 0.008), (1.14, 0.011), (1.2, 0.014), (1.27, 0.018), (1.36, 0.024)]
    body.append(PD.cut(PD.limb([(0.0, front(u) - 0.004, u * hf) for u, w in slit], [(2 * w, 0.05, 0.02) for u, w in slit]), blend=0.002))
    for sx in (-1.0, 1.0):
        body.append(PD.limb([(sx * (w + 0.011), front(u, w + 0.011) - 0.002, u * hf) for u, w in slit], (0.017, 0.012, 0.02), blend=0.003))      # its facings
        body.append(PD.limb([(sx * (0.07 + 0.045 * t), front(1.02 + 0.3 * t, 0.07 + 0.045 * t) - 0.001, (1.02 + 0.3 * t) * hf) for t in (0.0, 0.25, 0.5, 0.75, 1.0)], 0.009, blend=0.003))
    for c, d, by in ((on(1.16, -128, 0.03)[0], 0.09, -0.004), (on(1.22, -55, 0.03)[0], 0.1, -0.004), (on(1.12, -40, 0.03)[0], 0.07, 0.003)):
        body.append(PD.raise_(PD.ball(c, d), by=by, rough=0.035, blend=0.03))
    jr.add(PD.group(body, blend=0.005))
    rnd = random.Random(seed + 50)
    ntab = 14
    for k in range(ntab):
        a = -90.0 + 360.0 * (k + 0.5) / ntab
        q = math.radians(a)
        n = Vector((math.cos(q), math.sin(q) / sy, 0.0)).normalized()
        w, h = (0.098 if abs(math.sin(q)) > 0.5 else 0.07) * (hr / 0.191), (0.155 + rnd.uniform(-0.012, 0.012)) * hf
        zt_, hw_, hd_t, oy_ = sec(ub, 0.033)                     # from under the belt out over the hips
        top_ = Vector((hw_ * math.cos(q), oy_ + hd_t * math.sin(q), zt_ - 0.012))
        low_ = Vector(((hr + 0.016) * math.cos(q), oy95 + (hr + 0.016) * sy * math.sin(q), zt_ - h))
        out_ = (low_ - top_).dot(n)
        ol = [(-w * 0.46, 0.0), (w * 0.46, 0.0), (w * 0.5, -h * 0.72), (w * 0.3, -h * 0.95), (0.0, -h), (-w * 0.3, -h * 0.95), (-w * 0.5, -h * 0.72)]
        rim = [(x * 0.9, -0.006, z * 0.95 - 0.002) for x, z in ol[2:]]
        jr.add(PD.group([PD.slab(ol, 0.013, on='xz', corner=0.012, round=0.007), PD.limb([(ol[1][0] * 0.9, -0.006, -0.01)] + rim + [(ol[0][0] * 0.9, -0.006, -0.01)], 0.0075, blend=0.0015)],
                        at=top_, turn=(-math.degrees(math.atan2(max(0.0, out_), h * 0.9)) + rnd.uniform(-2, 2), rnd.uniform(-3, 3), facing(n)), blend=0.0015))
    parts.append(jr.mesh(jerk))

    # the lacing: crossed cord over the slit, its ends hanging
    cd = S('cord', blend=0.001, detail=0.0018, color='#7a6446')
    us = [1.105 + 0.038 * k for k in range(7)]
    for k, u in enumerate(us):
        w = float(np.interp(u, [p[0] for p in slit], [p[1] for p in slit])) + 0.012
        w2 = float(np.interp(u + 0.038, [p[0] for p in slit], [p[1] for p in slit])) + 0.012
        for sx in (-1.0, 1.0):
            brass_pts.append(Vector((sx * w, front(u, w) - 0.009, u * hf)))
            cd.add(PD.limb([(sx * w, front(u, w) - 0.008, u * hf), (0.0, front(u + 0.019) - 0.013 - (0.004 if sx > 0 else 0.0), (u + 0.019) * hf), (-sx * w2, front(u + 0.038, w2) - 0.008, (u + 0.038) * hf)], 0.0075))
    y = front(1.09)
    cd.add(PD.limb([(-0.012, y - 0.01, 1.105 * hf), (0.0, y - 0.018, 1.095 * hf), (0.012, y - 0.01, 1.105 * hf)], 0.011),
           PD.limb([(0.004, y - 0.016, 1.093 * hf), (0.022, y - 0.02, 1.07 * hf), (0.026, y - 0.03, 1.03 * hf), (0.022, y - 0.034, 0.99 * hf)], 0.007),
           PD.limb([(-0.004, y - 0.016, 1.093 * hf), (-0.014, y - 0.022, 1.065 * hf), (-0.012, y - 0.032, 1.02 * hf)], 0.007))
    parts.append(cd.mesh(cordm))

    # ---------------------------------------------------------------- belts, a pouch, a hank of snare cord
    lt = S('leather_cmd' if cmd else 'leather', detail=0.0024, color='#4a3422')
    zb, hw, hd, oyb = sec(ub, 0.041)
    lt.add(PD.group([FM.ring(0.0, hw, hd, 0.05, 0.013), FM.ring(0.0215, hw + 0.002, hd + 0.002, 0.006, 0.013, blend=0.001), FM.ring(-0.0215, hw + 0.002, hd + 0.002, 0.006, 0.013, blend=0.001)],
                    at=(0.0, oyb, zb), blend=0.0015))
    yb = oyb - hd
    lt.add(PD.limb([(-0.02, yb - 0.009, zb), (0.03, yb - 0.012, zb - 0.002), (0.052, yb - 0.016, zb - 0.03), (0.056, yb - 0.026, zb - 0.09), (0.05, yb - 0.03, zb - 0.15)],
                   [(0.03, 0.011, 0.036), (0.034, 0.011, 0.036), (0.034, 0.011, 0.034), (0.032, 0.01, 0.03), (0.024, 0.009, 0.02)], blend=0.0015))
    hw2, hd2 = hw + 0.016 + 0.7 * wdef, hd + 0.018 + 0.4 * wdef          # the second belt, slung low to the left
    slung = lambda a: (-0.045 - 0.032 * math.cos(math.radians(a)) - 0.012 * math.sin(math.radians(a))) * hf            # noqa: E731
    lt.add(PD.group([FM.ring(0.0, hw2, hd2, 0.032, 0.012, n=28, wave=slung), FM.ring(0.013, hw2 + 0.001, hd2 + 0.001, 0.005, 0.0125, n=28, wave=slung, blend=0.001)], at=(0.0, oyb, zb), blend=0.0015))
    for a in range(0, 360, 24):
        q = math.radians(a + 5)
        brass_pts.append(Vector((hw * 1.0 * math.cos(q), oyb + hd * math.sin(q), zb)) + Vector((math.cos(q), math.sin(q), 0.0)) * 0.007)
    if not cmd:
        q = math.radians(-54.0)
        lt.add(FM.pouch(((hw2 + 0.03) * math.cos(q), oyb + (hd2 + 0.03) * math.sin(q), zb + slung(-54.0) - 0.042), 30.0, w=0.095, h=0.105, d=0.055, blend=0.002))
        lt.add(PD.limb([((hw2 + 0.008) * math.cos(math.radians(aa)), oyb + (hd2 + 0.008) * math.sin(math.radians(aa)), zb + slung(-54.0) + dz) for aa, dz in ((-56, -0.02), (-56, 0.024))], (0.016, 0.016, 0.02), blend=0.002))
    parts.append(lt.mesh(leather))
    sn = S('snare', blend=0.001, detail=0.002, color='#7a6446')
    q = math.radians(-8.0)
    c0 = Vector(((hw2 + 0.026) * math.cos(q), oyb + (hd2 + 0.02) * math.sin(q), zb + slung(-8.0) - 0.05))
    for k in range(5):
        rr = 0.05 + 0.004 * math.sin(k * 2.1)
        sn.add(PD.group([PD.limb([(rr * 0.72 * math.cos(math.tau * i / 14), 0.003 * math.sin(i * 1.3 + k), rr * 1.15 * math.sin(math.tau * i / 14)) for i in range(14)] + [(rr * 0.72, 0.003 * math.sin(k), 0.0)], 0.0095)],
                        at=c0 + Vector((0.007 * (k - 2), 0.0, -0.002 * k)), turn=(0.0, 4.0 * (k - 2), 82.0)))
    sn.add(PD.limb([c0 + Vector((-0.02, 0, 0.05)), c0 + Vector((0.0, 0, 0.066)), c0 + Vector((0.02, 0, 0.05)), c0 + Vector((0.0, 0, 0.036)), c0 + Vector((-0.02, 0, 0.05))], 0.011))
    pb = S('mends', blend=0.003, detail=0.0024, color='#57452f')          # old cloth over the skirt's worn places
    for half in (1, -1):                                          # and its bound edges, whipped on
        pb.add(PD.limb([skirt(half, -1.0 + 2.0 * k / 18, 0.985 + 0.012 * math.sin(k * 2.3), 0.0015) for k in range(19)], (0.027, 0.027, 0.029), blend=0.002))
        for u in (-1.0, 1.0):
            pb.add(PD.limb([skirt(half, u * 0.985, t, 0.003) for t in (0.02, 0.25, 0.5, 0.75, 0.99)], (0.025, 0.027, 0.02), blend=0.002))
        for k in range(12):
            p = skirt(half, -0.95, 0.12 + 0.07 * k, 0.0135)
            sn.add(PD.limb([p + Vector((half * -0.006, -0.0015, -0.003)), p + Vector((half * 0.007, -0.0015, 0.004 + 0.002 * (k % 3)))], 0.0048))
    for half, u0, u1, t0_, t1_ in ((1, -0.86, -0.5, 0.56, 0.9), (-1, -0.62, -0.36, 0.36, 0.66)):
        for k in range(5):
            u = u0 + (u1 - u0) * k / 4
            e, g_ = skirt(half, u - 0.02, 0.7), skirt(half, u + 0.02, 0.7)
            yaw = math.atan2(g_.y - e.y, g_.x - e.x)
            c, s_ = math.cos(yaw), math.sin(yaw)
            w = (skirt(half, u0, 0.7) - skirt(half, u1, 0.7)).length / 4
            pb.add(PD.limb([(q_.x * c + q_.y * s_, -q_.x * s_ + q_.y * c, q_.z) for q_ in [skirt(half, u, t0_ + (t1_ - t0_) * j / 3, 0.0095) for j in range(4)]], (w * 1.7, 0.012, 0.012), turn=(0.0, 0.0, math.degrees(yaw))))
        for k in range(5):                                       # big plain stitches, no two alike
            for side_ in range(4):
                q = (k + 0.5 + rnd.uniform(-0.18, 0.18)) / 5.0
                u, t = ((u0 + (u1 - u0) * q, t0_), (u0 + (u1 - u0) * q, t1_), (u0, t0_ + (t1_ - t0_) * q), (u1, t0_ + (t1_ - t0_) * q))[side_]
                e = Vector((rnd.uniform(-0.3, 0.3), 0.0, 1.0)) if side_ < 2 else (skirt(half, u1, t0_, 0.0) - skirt(half, u0, t0_, 0.0)).normalized() + Vector((0, 0, rnd.uniform(-0.3, 0.3)))
                p = skirt(half, u, t, 0.0155)
                sn.add(PD.limb([p - e * 0.0065, p + e * rnd.uniform(0.006, 0.009)], 0.005))
    parts += [sn.mesh(cordm), pb.mesh(G.cloth('mends', color='#54432f', blood=0.15, mud=1.6, seed=56))]

    # ---------------------------------------------------------------- bracers, half-gloves, hands
    bl, brr = S(f'bracer_{way}' + ('_vet' if vet else ''), detail=0.0024, color='#553d28'), S(f'bracer_r_{way}', detail=0.0024, color='#33261b')
    lace = S(f'laces_{way}' + ('_vet' if vet else ''), blend=0.001, detail=0.0018, color='#7a6446')
    gilt_pts = []
    gl, fi = S(f'gloves_{way}', detail=0.0022, color='#33261b'), S(f'fingers_{way}', blend=0.003, detail=0.0022, color='#94796a')
    for side, s in (('l', 1.0), ('r', -1.0)):
        el, wr = J['el_' + side], J['wr_' + side]
        fa = wr - el
        L = fa.length
        fwd = abs(fa.normalized().y) > 0.55                      # an arm held out: its top is what is seen
        back = (0.0, 0.0, -1.0) if fwd else (0.0, 1.0, 0.0)
        t0, t1 = (0.3, 0.93) if side == 'l' else (0.42, 0.93)
        r0, r1 = arm[2] + 0.018 - 0.005 * (t0 > 0.4), arm[3] + 0.016
        tgt = bl if side == 'l' else brr
        seat = FM.seat(el, fa, back)
        if vet and side == 'l':                                      # a dead man's steel: four lames, gilt-riveted
            tgt.add(PD.group(FM.lames(L * t0, L * t1, 4, r0 + 0.004, r1 + 0.004, ratio=0.96, thick=0.012), blend=0.002, **seat))
            for k in range(4):
                t = t0 + (t1 - t0) * (k + 0.35) / 4
                r = r0 + (r1 - r0) * (k + 0.35) / 4 + 0.012
                for a in (-90.0, -40.0, -140.0, 90.0):
                    q = math.radians(a)
                    gilt_pts.append(el + (A.frame(fa, back) @ Vector((r * math.cos(q), r * 0.96 * math.sin(q), L * t)).to_4d()).to_3d())
        else:
            shape = [FM.tube([(L * t0, r0, r0), (L * (t0 + t1) / 2, (r0 + r1) / 2 + 0.002, (r0 + r1) / 2), (L * t1, r1, r1 - 0.002)], 0.016),
                     FM.ring(L * t0, r0 + 0.002, r0 + 0.002, 0.014, 0.013, blend=0.002), FM.ring(L * t1, r1 + 0.002, r1, 0.014, 0.012, blend=0.002)]
            for a in (-150.0, -30.0) if side == 'l' else (-160.0, -10.0):           # two raised strakes, tooled between
                q = math.radians(a)
                shape.append(PD.limb([(r0 * math.cos(q), r0 * math.sin(q), L * (t0 + 0.03)), (r1 * math.cos(q), r1 * math.sin(q), L * (t1 - 0.03))], 0.012, blend=0.003))
            for k in range(3):
                t = t0 + (t1 - t0) * (0.24 + 0.26 * k)
                r = float(np.interp(t, (t0, t1), (r0, r1)))
                shape.append(PD.raise_(FM.ring(L * t, r + 0.004, r + 0.004, 0.006, 0.02), by=-0.0035, blend=0.004))
            tgt.add(PD.group(shape, blend=0.004, **seat))
            zig = []
            mid = -90.0 if side == 'l' else -78.0                    # laced where it closes, along what is seen of it
            for k in range(9):
                t = t0 + 0.06 + (t1 - t0 - 0.12) * k / 8
                r = float(np.interp(t, (t0, t1), (r0, r1))) + 0.0085
                q = math.radians(mid + (17.0 if k % 2 else -17.0))
                zig.append((r * math.cos(q), r * math.sin(q), L * t))
            lace.add(PD.group([PD.limb([zig[k], zig[k + 1]], 0.0072) for k in range(8)] + [PD.ball(p, 0.011) for p in zig]
                              + [PD.limb([zig[-1], (zig[-1][0] + 0.006, zig[-1][1] - 0.006, zig[-1][2] - 0.02), (zig[-1][0] + 0.016, zig[-1][1] - 0.004, zig[-1][2] - 0.036)], 0.006)], **seat))
        held = side in fr.grip
        shut = way == 'bow' and side == 'r'                      # the other hand, shut loosely at the thigh
        g = Vector(fr.grip[side]) if held else Vector((0.06, -0.5, -0.86)) if shut else Vector((0.0, -1.0, 0.0))
        palm = Vector(fr._palm(side, np.array(fa.normalized()))) if held else Vector((-s, 0.12, 0.0))
        z = fa.normalized()
        yy = -(palm - z * palm.dot(z)).normalized()
        thumb = 1.0 if yy.cross(z).dot(g) > 0 else -1.0
        a_, b_ = (FR.grip if held else FR.loose if shut else FR.rest)(hsize * (1.07 if shut else 1.0), thumb)
        hf_ = FM.hand_frame(wr + z * (0.008 if shut else 0.0), fa, g, palm)
        gl.add(PD.group(a_, blend=0.004, **hf_))
        fi.add(PD.group(b_, blend=0.003, **hf_))
    parts += [bl.mesh(G.steel('blackened', color='#3a3b3e', rust=0.3, blood=0.2, seed=4, edge=0.8) if vet else bracer_l), brr.mesh(jerk), lace.mesh(cordm),
              gl.mesh(gloves), fi.mesh(skin)]

    # ---------------------------------------------------------------- the capelet and its cowl, the strap, the hood, the cloak
    ztop = 1.58 * hf               # the collar rises round the hood's neck, just under the chin
    drape = Drape(D, ztop, 1.27 * hf, [a * 5.0 for a in range(72)], 0.046, rows=20, oy=0.02, collar=(0.1 * s_head + 0.025, 0.5), flare=0.03, closed=True,
                  hem=lambda a: 0.055 * hf * max(0.0, -math.sin(math.radians(a))) ** 1.5)     # shorter in front
    fold = dict(n=14, depth=0.031, start=0.07, power=1.25, seed=seed + 4, ragged=0.09, drift=6.0, calm=(0.0, 62.0))
    smooth = FR.Hang(drape, **fold)
    strap = None
    if armed and not spear:                                        # over the right shoulder, across the chest, to the left hip
        knots = [(122.0, 1.43), (150.0, 1.47), (180.0, 1.5), (-150.0, 1.5), (-122.0, 1.46), (-104.0, 1.38), (-90.0, 1.3), (-78.0, 1.2), (-66.0, 1.1), (-52.0, 1.0)]
        sp, sn_ = [], []
        off = None                                                 # the height at which it left the capelet's hem
        for (a0, u0), (a1, u1) in zip(knots[:-1], knots[1:]):
            da = ((a1 - a0 + 180.0) % 360.0) - 180.0
            for k in range(4):
                a, u = a0 + da * k / 4, u0 + (u1 - u0) * k / 4
                hem_t = smooth.t_of(a, u * hf)
                if off is None and hem_t < smooth.tear(a) - 0.03:
                    sp.append(smooth.at(a, hem_t, 0.0095 + 0.02 * max(0.0, 1.0 - hem_t / 0.55), env=True))
                    sn_.append(smooth.normal(a, hem_t))
                elif off is None:                                  # over the edge, then straight in to the jerkin
                    e, n = smooth.at(a, smooth.tear(a), 0.012, env=True), smooth.normal(a, 0.9)
                    off = e.z
                    sp += [e, e + Vector((0.004, 0.012, -0.024))]
                    sn_ += [n, n]
                elif u * hf < off - 0.085:
                    p, n = on(u, a, 0.041 if u > 1.12 else 0.058)
                    sp.append(p)
                    sn_.append(n)
        for _ in range(2):
            sp[1:-1] = [(sp[i - 1] + sp[i] * 2 + sp[i + 1]) / 4 for i in range(1, len(sp) - 1)]
        strap = (sp, sn_)
    cape = FR.Hang(drape, press=[strap[0]] if strap else (), **fold)
    cp = S(f'capelet_{way}', blend=0.006, detail=0.0034, color='#3b4532')
    cp.add(cape.cloth(76, thick=0.0125, rows=9, seed=seed, jag=0.02, blend=0.006))
    cp.add(cape.line(0.93, 0.0085, lift=0.0055, hem=True, n=90, blend=0.004), cape.line(0.99, 0.0145, hem=True, n=90, blend=0.003))        # the stitched hem
    rnd = random.Random(seed + 60)
    for k in range(16):                                              # drag folds, slanting off the shoulders
        a, t0_, da = -90.0 + (k - 7.5) * 21.0 + rnd.uniform(-7, 7), rnd.uniform(0.3, 0.55), rnd.uniform(6.0, 15.0) * (1 if k > 7 else -1)
        t1_ = t0_ + rnd.uniform(0.22, 0.4)
        cp.add(PD.limb([cape.at(a + da * u, t0_ + (t1_ - t0_) * u, 0.002) for u in (0.0, 0.33, 0.66, 1.0)], [0.006, 0.015, 0.017, 0.007], blend=0.011))
    for t0_, sag, span, d_, sk in ((0.02, 0.09, 118.0, 0.024, 4.0), (0.05, 0.19, 104.0, 0.029, -11.0), (0.1, 0.3, 80.0, 0.026, 12.0)):             # the cowl, slack at the throat
        pts, ds = [], []
        for k in range(13):
            u = -1.0 + k / 6.0
            pts.append(cape.at(-90.0 + sk + span * u, t0_ + sag * math.cos(u * math.pi / 2) ** 1.5 + 0.012 * math.sin(u * 9.0 + sk), 0.003, env=True))
            ds.append(d_ * (0.45 + 0.55 * math.cos(u * math.pi / 2) ** 0.7 if abs(u) < 1 else 0.45))
        cp.add(PD.limb(pts, ds, blend=0.009))
    cp.add(cape.line(0.0, 0.022, n=40, wave=lambda a: 0.012 + 0.012 * math.sin(math.radians(a) * 3), blend=0.006))
    cp.add(cape.rip(-62.0, 0.2, 0.026), cape.rip(-131.0, 0.13, 0.03, -0.012), cape.rip(150.0, 0.25, 0.03))
    parts.append(cp.mesh(wool))
    _LAST[sex] = {'cape': cape}

    hd_ = S('hood', blend=0.005, detail=0.0026, color='#3b4532')            # in head space: it goes where the head goes
    hd_.add(*FR.hood(0.0105, seed))
    hood = hd_.mesh(wool)
    hood.matrix_world = H
    parts.append(hood)

    ck = Drape(D, 1.4 * hf, 0.36 * hf, [8.0 + 164.0 * k / 40 for k in range(41)], 0.03, rows=30, oy=0.02, flare=0.19)
    cloak = FR.Hang(ck, n=27, depth=0.036, start=0.2, power=0.7, seed=seed + 1, ragged=0.07, drift=3.0)
    cl = S(f'cloak_{way}', blend=0.008, detail=0.0042, color='#2f382a')
    cl.add(cloak.cloth(60, thick=0.013, rows=11, seed=seed + 1, jag=0.02, blend=0.008))
    cl.add(cloak.line(0.985, 0.015, hem=True, n=70, blend=0.004))
    for a in (8.0, 172.0):
        cl.add(PD.limb([cloak.at(a, t * cloak.tear(a)) for t in [k / 10 for k in range(11)]], 0.019, blend=0.005))
    cl.add(cloak.rip(33.0, 0.14, 0.04), cloak.rip(150.0, 0.18, 0.045, -0.03), cloak.rip(100.0, 0.2, 0.04), cloak.rip(20.0, 0.07, 0.03))
    parts.append(cl.mesh(cloak_m))

    if vet:      # a dead man's mail under the capelet, and somebody else's cloth sewn over the holes
        md = Drape(D, ztop - 0.006, 1.17 * hf, [a * 5.0 for a in range(72)], 0.034, rows=22, oy=0.02, collar=(0.1 * s_head + 0.0095, 0.5), flare=0.016, closed=True)
        mant = FR.Hang(md, n=10, depth=0.011, start=0.1, seed=seed + 3, ragged=0.05, drift=8.0)
        mm = S(f'mantle_{way}', blend=0.008, detail=0.003, color='#4c4e51')
        mm.add(mant.cloth(60, thick=0.013, t0=0.5, rows=7, seed=seed + 3, blend=0.01))
        mm.add(mant.line(0.985, 0.0155, hem=True, n=90, blend=0.003))
        for k in range(40):                                        # its hem dagged, some points gone
            if rnd.random() < 0.16:
                continue
            a = 360.0 * (k + rnd.uniform(-0.1, 0.1)) / 40
            p, w = mant.at(a, mant.tear(a) * 0.985), math.tau * mant.rz(a, 1.0)[0] / 40
            mm.add(PD.group([PD.limb([(0, 0, 0.004), (0, 0, -0.014), (0, 0, -0.03)], [(w * 0.95, 0.0145, 0.014), (w * 0.62, 0.0135, 0.014), (0.0125, 0.0125, 0.012)])],
                            at=p, turn=(0.0, 0.0, a + 90.0), blend=0.003))
        parts.append(mm.mesh(G.maille('maille')))
        pt = S(f'patches_{way}', blend=0.004, detail=0.0026, color='#5a3320')
        st = S(f'stitches_{way}', blend=0.0005, detail=0.0016, color='#8d7c5c')
        for hang, a0, a1, t0_, t1_, n in ((cape, -166.0, -140.0, 0.46, 0.76, 12), (cape, -56.0, -32.0, 0.56, 0.87, 12), (cloak, 12.0, 30.0, 0.5, 0.68, 12)):
            pt.add(hang.cloth(n, thick=0.011, a0=a0, a1=a1, t0=t0_, t1=t1_, lift=0.0075, rows=9, torn=False, over=1.5, blend=0.004))
            for k in range(7):
                u = k / 6.0
                for a, t in ((a0 + (a1 - a0) * u, t0_), (a0 + (a1 - a0) * u, t1_), (a0 - 1.0, t0_ + (t1_ - t0_) * u), (a1 + 1.0, t0_ + (t1_ - t0_) * u)):
                    along = t in (t0_, t1_)
                    p, q_ = hang.at(a - (0 if along else 1.6), t - (0.022 if along else 0), 0.0135), hang.at(a + (0 if along else 1.6), t + (0.022 if along else 0), 0.0135)
                    st.add(PD.limb([p, q_], 0.0055))
        parts += [pt.mesh(G.cloth('patch', color='#54382a', blood=0.2, seed=55)), st.mesh(cordm)]

    if strap:
        qs = S('strap', blend=0.002, detail=0.0024, color='#4a3422')
        qs.add(FR.band(*strap, w=0.034, t=0.0115))
        i = min(range(len(strap[0])), key=lambda k: abs(strap[0][k].z - 1.425 * hf) + (1 if strap[0][k].y > 0 else 0))
        P_, N_ = strap[0][i], strap[1][i]
        T_ = (strap[0][i + 1] - strap[0][i - 1]).normalized()
        qs.add(FR.band([P_ + N_ * 0.009 + T_ * d_ for d_ in (0.012, 0.03, 0.05, 0.068)], [N_] * 4, w=0.028, t=0.009))       # the end, past its buckle
        parts.append(qs.mesh(leather))
        bk = S('buckle', blend=0.001, detail=0.0016, color='#6b5426')
        W_ = T_.cross(N_).normalized()
        c = [P_ + N_ * 0.012 + T_ * a + W_ * b for a, b in ((-0.017, -0.023), (0.017, -0.023), (0.017, 0.023), (-0.017, 0.023), (-0.017, -0.023))]
        for p, q_ in zip(c, c[1:]):
            bk.add(PD.limb([p, q_], 0.0088))
        bk.add(PD.limb([P_ + N_ * 0.013 + T_ * -0.018, P_ + N_ * 0.018, P_ + N_ * 0.014 + T_ * 0.02], 0.0068))
        parts.append(bk.mesh(old_gilt))

    # ---------------------------------------------------------------- brass: buckles, eyelets, belt studs
    bs = S('brass', blend=0.0006, detail=0.0016, color='#6b5426')
    bs.add(FM.rivets(brass_pts, 0.0105))
    bs.add(PD.group([PD.slab([(-0.032, -0.034), (0.032, -0.034), (0.032, 0.034), (-0.032, 0.034)], 0.013, on='xz', corner=0.012, round=0.006),
                     PD.cut(PD.slab([(-0.019, -0.021), (0.019, -0.021), (0.019, 0.021), (-0.019, 0.021)], 0.05, on='xz', corner=0.005)),
                     PD.limb([(-0.03, -0.007, 0.0), (0.028, -0.007, 0.0)], 0.0085)], at=(-0.028, yb - 0.013, zb)))
    q = math.radians(-112.0)
    bs.add(PD.group([PD.slab([(-0.02, -0.022), (0.02, -0.022), (0.02, 0.022), (-0.02, 0.022)], 0.01, on='xz', corner=0.006, round=0.004),
                     PD.cut(PD.slab([(-0.011, -0.013), (0.011, -0.013), (0.011, 0.013), (-0.011, 0.013)], 0.05, on='xz', corner=0.003)), PD.limb([(-0.018, -0.005, 0), (0.018, -0.005, 0)], 0.006)],
                    at=((hw2 + 0.008) * math.cos(q), oyb + (hd2 + 0.008) * math.sin(q), zb + slung(-112.0)), turn=(0.0, 0.0, -22.0)))
    parts.append(bs.mesh(brass))
    if gilt_pts:
        gp = S(f'gilt_rivets_{way}', blend=0.0005, detail=0.0016, color='#6b5426')
        gp.add(FM.rivets(gilt_pts, 0.0115))
        parts.append(gp.mesh(old_gilt))

    # ---------------------------------------------------------------- rank: the clasp
    if cmd:
        t = 0.13
        p, n = cape.at(-90.0, t, 0.014, env=True), cape.normal(-90.0, t)
        n = (n + Vector((0.0, -0.5, 0.0))).normalized()
        cs = S(f'clasp_{way}', blend=0.0015, detail=0.0017, color='#6b5426')
        cs.add(PD.group([PD.ball((0, 0, 0.004), (0.078, 0.078, 0.02)), FM.ring(0.009, 0.038, 0.038, 0.011, 0.012), FM.ring(0.012, 0.022, 0.022, 0.007, 0.007),
                         PD.ball((0, 0, 0.012), (0.024, 0.024, 0.02))]
                        + [PD.ball((0.03 * math.cos(math.tau * k / 8), 0.03 * math.sin(math.tau * k / 8), 0.013), 0.0085) for k in range(8)], **FM.seat(p, n, (0.0, 0.0, 1.0))))
        for s in (-1.0, 1.0):                                     # its chain, to a stud on each side
            pts = [cape.at(-90.0 + s * a, t - 0.025 + 0.055 * math.sin(math.radians((a - 13.0) * 5.8)) + 0.004 * s, 0.021, env=True) for a in (13.0, 19.0, 25.0, 31.0, 37.0, 43.0)]
            for k in range(5):
                m_ = (pts[k] + pts[k + 1]) / 2
                e = (pts[k + 1] - pts[k]).normalized()
                cs.add(PD.limb([m_ - e * 0.009, m_ + e * 0.009], 0.0095 if k % 2 else 0.0125))
            cs.add(PD.ball(pts[-1], 0.026))
        parts.append(cs.mesh(clasp_m))

    # ---------------------------------------------------------------- the head
    if head:
        if look is None:
            look = dict(LK.anchor(sex, commander=cmd, veteran=vet), seed=seed)
        hood_ = {'tail': _tail_path(cape, H)} if look['style'] == 'tail' else True
        hroot, _ = LK.build_head(look, gaze=16.0 if v.get('portrait') else 0.0,
                                 tag=None if look.get('anchor') else look['id'], hood=hood_)
        hroot.matrix_world = H
        parts.append(hroot)
    if rev:
        parts.append(K.glow('face_glow', Vector(H.translation) + Vector((0.0, -0.105, 0.012)), '#b98cf0', 0.18, radius=0.012))

    # ---------------------------------------------------------------- the Commander's banner, over the cloak
    if cmd:
        yp = cloak.at(90.0, cloak.t_of(90.0, 1.2 * hf), 0.03, env=True).y

        def V(x, y_, z):
            return Vector((x, y_, z * hf))
        pole = S(f'banner_pole_{way}', color='#3b2c1e')
        pole.add(PD.limb([V(0.02, yp, 0.95), V(0.018, yp + 0.02, 1.6), V(0.02, yp + 0.04, 2.3)], [0.038, 0.036, 0.031]),
                 PD.limb([V(-0.29, yp + 0.036, 2.2), V(0.02, yp + 0.032, 2.206), V(0.33, yp + 0.036, 2.196)], [0.023, 0.027, 0.023], blend=0.004),
                 PD.limb([V(0.0, yp + 0.02, 2.185), V(0.04, yp + 0.016, 2.225)], 0.012, blend=0.002), PD.limb([V(0.04, yp + 0.02, 2.185), V(0.0, yp + 0.016, 2.225)], 0.012, blend=0.002))
        parts.append(pole.mesh(wood))
        tip = S(f'banner_finial_{way}', color='#6b5426')          # a plain turned ball
        tip.add(PD.ball(V(0.02, yp + 0.04, 2.325), 0.056), FM.ring(2.3 * hf, 0.02, 0.02, 0.014, 0.012, at=(0.02, yp + 0.04, 0.0)))
        parts.append(tip.mesh(brass))
        cz = (2.19 - 0.29) * hf
        flag_m = G.cloth('banner', color='#551714', blood=0.25, mud=0.0, seed=23, device=(0.02, cz, 0.12, '#b39a62'))
        fl = S(f'banner_{way}', color='#551714')
        fl.add(FM.cloth(0.59, 0.62 * hf, folds=6, depth=0.02, thick=0.012, tatter=0.28, bulge=-0.02, flare=1.02, seed=seed + 12, rips=2, at=V(0.02, yp + 0.03, 2.2)))
        parts.append(fl.mesh(flag_m))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
