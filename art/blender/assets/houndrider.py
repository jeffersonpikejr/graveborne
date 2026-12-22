"""HOUND-RIDER. Wave 2, asset #16 (step 6 of the enemy plan): the Outriders' bow, mounted.

Brief (in the Line-Breaker's register): a brigand bowman on a great hound. The hound is the Blight-hound's rig at 1.4
of a dog's size, mangy grey-green, its eyes violet, a rag of a saddle blanket girthed over its back; the rider sits
it astride behind the withers, knees out round its barrel, in the Brigand Archer's kit (the ochre cowl worn low, a
raw-leather jerkin over a mustard shirt, breeches and calf wraps, a quiver at the hip), the hunting bow at half-draw.
At 26 px a Hound-Rider is a bowman up on a dog that runs over the edge of its tile.

Modelled in Claude 3D Builds, one part per material, in art/builds/houndrider: the hound by gb/forms_beasts.py (the
Blight-hound's own hand, unspined and unopened), the rider here on gb/body.py's Frame, his legs posed astride by IK
(beast.ik). The bow, the arrow and the quiver are not modelled: they are the 2D layer art/weapons keeps, and both
fists close on nothing exactly where it needs them. Both forms, two looks each. The hound in corpse mode's palette,
the rider among the living; no violet back-light.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from gb import beast as BE
from gb import body as BD
from gb import face as F
from gb import forms as FM
from gb import forms_beasts as FB
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FAMILY = 'houndrider'
FIG_SCALE = 0.6
MOUNT = 1.4             # the great hound: the hound's rig at 1.4 of a dog's size
SEAT_Y = 0.0            # where the rider sits along the hound's back (hound space)
TURN = -30.0
LOOKS = 100             # the brigands' heads: looks.foe(form, LOOKS + k), rough (brigand.py)

# the brigand palette: faded ochre and mustard rags, undyed raw leather, rusted iron, dun
PAL = dict(ochre='#7a6134', mustard='#6c6145', dun='#655c4b', umber='#4a3f30', raw='#7a5a3a', slate='#56626b')

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_houndrider_{_n}_{_f}'] = dict(sex=_sex, n=_n)

CANT = (0.34, -0.12, 0.93)
MOUNTS = {1: dict(pose=dict(stride=(0.1, -0.07, -0.08, 0.09), head=(0.0, -0.62, 0.7), pitch=20.0, yaw=14.0, jaw=16.0,
                            tail=(0.05, 0.05), wound=0, torn=-1), hide='#6f7a5e', fur='#4f4a3c'),
          2: dict(pose=dict(stride=(-0.07, 0.1, 0.09, -0.07), head=(0.0, -0.6, 0.76), pitch=14.0, yaw=18.0, jaw=12.0,
                            tail=(-0.05, 0.08), wound=0, torn=1), hide='#687458', fur='#45413a')}


def pose(sex, half_width):
    """The seat: astride, the knees out and forward round the hound's barrel, the feet hanging at its flanks; the
    upper body as the Brigand Archer's at half-draw. Returns (frame, feet)."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    J = fr.joints
    lt = float(np.linalg.norm(J['kn_l'] - J['hp_l']))
    ls = float(np.linalg.norm(J['an_l'] - J['kn_l']))
    fr.hunch(bend=9.0, pivot=1.0, drop=0.0)
    feet = {}
    for s, side in ((1.0, 'l'), (-1.0, 'r')):
        hp = J['hp_' + side]
        an = np.array((s * (half_width + 0.07), hp[1] - 0.04, hp[2] - 0.58 * hf), np.float32)
        J['kn_' + side], J['an_' + side] = BE.ik(hp, an, lt, ls, (s * 0.9, -1.0, 0.25))
        feet[side] = (np.array((s * 0.25, -1.0, -0.4), np.float32), np.array((0.0, -0.35, 1.0), np.float32))
    sh_l, sh_r = J['sh_l'], J['sh_r']
    up = np.array(CANT, np.float32) / np.linalg.norm(CANT)
    bow = np.array((sh_l[0] + 0.42, sh_l[1] - 0.26 * hf, sh_l[2] - 0.03), np.float32)
    draw = bow + np.array((-0.45, 0.07, -0.03), np.float32)
    fr.reach('l', bow, pole=(0.1, 0.6, -1.0), grip=up)
    fr.reach('r', draw, pole=(-1.0, 0.4, 0.15), grip=np.array((0.05, 0.1, 1.0), np.float32))
    fr.bow_up = up
    return fr, feet


def saddle(n, q, flesh, top, half, seed):
    """The rag of a blanket over the great hound's back, its girth and the noose round its neck (figure space).
    Returns (cloth, leather, rope, iron) sculpts."""
    rnd = np.random.default_rng(seed)
    X = MOUNT
    rag = PD.Sculpt(FAMILY, f'rag{n}', blend=0.007, detail=0.0036, color='#6c6145')
    lea = PD.Sculpt(FAMILY, f'girth{n}', blend=0.003, detail=0.0034, color='#5a4230')
    rp = PD.Sculpt(FAMILY, f'noose{n}', blend=0.002, detail=0.003, color='#7a6c54')
    ir = PD.Sculpt(FAMILY, f'girth_iron{n}', blend=0.001, detail=0.0024, color='#4b4642')

    def over(y, ph, lift):                  # a point of the cloth at angle ph round the barrel (90: the ridge)
        o = (0.0, y / X, 0.62)
        u = (math.cos(math.radians(ph)), 0.0, math.sin(math.radians(ph)))
        p = np.asarray(flesh.cast(o, u), np.float32) * X
        return p + np.array(u, np.float32) * lift
    cols = 15
    y0, y1 = SEAT_Y * X - 0.265, SEAT_Y * X + 0.315
    w = (y1 - y0) / cols
    hem = {1.0: [], -1.0: []}
    for k in range(cols):
        y = y0 + w * (k + 0.5)
        f = 1.0 if k % 2 else 0.0
        for s in (1.0, -1.0):
            drop = 0.17 + 0.05 * math.sin(k * 1.9 + s) + rnd.uniform(-0.03, 0.03)
            pts, ds = [], []
            for j in range(6):              # from the ridge down to the barrel's widest
                ph = 90.0 - 17.5 * j
                p = over(y, ph if s > 0 else 180.0 - ph, 0.012 + 0.012 * f * j / 5.0)
                pts.append(p)
                ds.append((0.016, w * 1.5, 0.016))
            for j in (1, 2, 3):             # and hanging free below it
                v = j / 3.0
                pts.append(pts[5] + np.array((s * (0.012 * v + 0.012 * f * v), 0.012 * math.sin(k + j) + 0.02 * v * (k / cols - 0.5), -drop * v), np.float32))
                ds.append((0.015, w * (1.55 if j < 3 else 1.0), 0.016))
            rag.add(PD.limb([tuple(p) for p in pts], ds, blend=0.006))
            hem[s].append(pts[-2])
    for s in (1.0, -1.0):                   # a border sewn along it, and draggled ends
        rag.add(PD.limb([tuple(p + np.array((s * 0.006, 0, 0.01), np.float32)) for p in hem[s]], (0.014, 0.014, 0.024), blend=0.004))
    for x_, ph in ((0.0, 70.0), (0.0, 112.0)):      # creases dragged across it by the rider's weight
        rag.add(PD.limb([tuple(over(y0 + 0.03 + 0.055 * j, ph - 3.0 * j * (1 if ph < 90 else -1), 0.018)) for j in range(9)], [0.012, 0.018, 0.02, 0.02, 0.018, 0.02, 0.02, 0.018, 0.012], blend=0.012))
    gy = SEAT_Y * X + 0.17
    ring = [over(gy + 0.012 * math.sin(math.radians(a * 2)), a, 0.03 if 0 < a < 180 else 0.012) for a in np.linspace(90, 450, 25)]
    ring = [tuple(p) for p in ring]
    ring[-1] = ring[0]
    lea.add(PD.limb(ring, (0.013, 0.05, 0.013)))
    for off in (-0.02, 0.02):
        lea.add(PD.limb([(p[0] * 1.006, p[1] + off, p[2] + 0.001) for p in ring[:-1]] + [(ring[0][0] * 1.006, ring[0][1] + off, ring[0][2] + 0.001)], (0.016, 0.007, 0.016), blend=0.001))
    b = over(gy, 14.0, 0.038)               # its buckle, on the near flank
    ir.add(PD.group([PD.slab([(-0.036, -0.034), (0.036, -0.034), (0.036, 0.034), (-0.036, 0.034)], 0.014, on='xz', corner=0.01, round=0.006),
                     PD.cut(PD.slab([(-0.022, -0.02), (0.022, -0.02), (0.022, 0.02), (-0.022, 0.02)], 0.05, on='xz', corner=0.004)),
                     PD.limb([(0, -0.006, -0.03), (0, -0.006, 0.03)], 0.009)], at=tuple(b), turn=(0, 0, 90)))
    # the noose: rope round the root of the neck, over the mane, its end trailing
    nb = (np.array((0, -0.37, 0.665), np.float32) * 0.62 + np.asarray(q.head_pt((0.0, 0.055, -0.012))) * 0.38)
    ax = FB.unit(np.asarray(q.head_pt((0.0, 0.055, -0.012))) - np.array((0, -0.33, 0.665), np.float32))
    e1 = np.array((1.0, 0, 0), np.float32)
    e1 = FB.unit(e1 - ax * float(e1 @ ax))
    e2 = np.cross(ax, e1)
    lp = []
    for k in range(17):
        a = 2 * math.pi * k / 16
        u = e1 * math.cos(a) + e2 * math.sin(a)
        lp.append(tuple((np.asarray(flesh.cast(nb, u)) + u * 0.021 + ax * 0.012 * math.sin(a * 2)) * X))
    lp[-1] = lp[0]
    rp.add(*FB.rope(lp, 0.034, closed=True))
    k0 = max(range(16), key=lambda i: lp[i][0] - 0.4 * lp[i][1])
    p0 = np.array(lp[k0], np.float32)
    rp.add(PD.ball(tuple(p0 + np.array((0.008, -0.008, 0), np.float32)), (0.05, 0.05, 0.046)))
    rp.add(*FB.rope([p0, p0 + np.array((0.03, -0.03, -0.05), np.float32), p0 + np.array((0.03, -0.028, -0.13), np.float32), p0 + np.array((0.036, -0.016, -0.2), np.float32)], 0.028))
    for a in (0.2, 1.8, 3.2, 4.9):
        e = p0 + np.array((0.036, -0.016, -0.2), np.float32)
        rp.add(PD.limb([tuple(e), tuple(e + np.array((0.016 * math.cos(a), 0.016 * math.sin(a), -0.05), np.float32))], [0.012, 0.005]))
    return rag, lea, rp, ir


def build(v, seed=7, turn=TURN, look=None, head=True):
    """One variant (VARIANTS)."""
    sex = v.get('sex', 'male')
    n = v.get('n', 1)
    form = 'm' if sex == 'male' else 'f'
    mseed = 7 + 29 * n                      # the hound is one animal, whoever rides it
    seed = seed + 29 * n + (5 if form == 'f' else 0)
    fig = K.root('figure')

    # ---------------------------------------------------------------- the great hound
    md = MOUNTS[n]
    M.set_mode(revenant=True, corpse=True)
    q = BE.Quad(**md['pose'])
    top = q.top(SEAT_Y) * MOUNT
    half = q.side(SEAT_Y, q.top(SEAT_Y) - 0.2) * MOUNT

    def clear(P):                           # no coat under the saddle rag
        return np.maximum(np.abs(P[:, 1] - 0.02) - 0.19, 0.5 - P[:, 2])
    mparts, info = FB.hound(FAMILY, f'mount{n}', q, md['pose'], FB.hound_materials(f'mount{n}', mseed, md['hide'], md['fur'], rot=0.6),
                            seed=mseed, spines=0.0, glow=0.9, patch=0.36, clear=clear)
    mount = K.root('mount')
    K.parent(mparts, mount)
    mount.scale = (MOUNT,) * 3
    mount.parent = fig

    M.set_mode(revenant=False)
    rag, girth, noose, giron = saddle(n, q, info['flesh'], top, half, mseed)
    raw = G.leather('rider_raw', color=PAL['raw'], scuff_c='#a07d56', blood=0.2, mud=1.2, seed=43)
    iron = G.steel('rider_iron', color='#4b4642', rust=1.1, blood=0.3, grime=0.8, seed=61, edge=0.6, dents=0.8, dirt=0.5)
    ropem = G.cloth('rider_rope', color='#84745a', blood=0.1, mud=0.8, grime=0.8, seed=62)
    blanket = G.cloth(f'saddle_rag{n}', color=PAL['mustard'], blood=0.2, mud=0.4, grime=0.8, seed=mseed + 6, patches=(0.11, 0.2, (PAL['dun'], PAL['slate'])))
    K.parent([rag.mesh(blanket, wear=0.01), girth.mesh(raw), noose.mesh(ropem), giron.mesh(iron)], fig)

    # ---------------------------------------------------------------- the rider: his frame, his cloth
    fr, feet = pose(sex, half)
    hf, J = fr.hf, fr.joints
    f = fr.f
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    if look is None:
        look = LK.foe(form, LOOKS + 30 + n)
    skin = G.skin(f'rider_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    cowl_m = G.cloth(f'rider_cowl{n}', color=(PAL['ochre'], '#6b5530')[n - 1], blood=0.03, mud=0.8, grime=0.8, seed=seed + 1)
    jerk = G.leather('rider_jerkin', color=PAL['raw'], scuff_c='#a07d56', blood=0.25, mud=1.0, seed=seed + 2)
    shirt_m = G.cloth('rider_shirt', color='#8a7a58', blood=0.05, mud=0.8, grime=0.8, seed=32)
    breech = G.cloth('rider_breeches', color=PAL['umber'], blood=0.15, mud=1.2, grime=0.7, seed=37)
    wrapm = G.cloth('rider_wraps', color=PAL['dun'], blood=0.05, mud=1.2, grime=0.9, seed=39)
    shoem = G.leather('rider_shoes', color='#5a4230', mud=1.6, seed=12)
    hk = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2
    a0, a1, a2, a3 = f['arm']
    l0, l1, l2, l3, l4 = f['leg']

    def S(name, blend=0.006, detail=0.003, color='#7a5a3a'):
        return PD.Sculpt(FAMILY, f'{name}{n}_{form}', blend=blend, detail=detail, color=color)

    def U(x, y, u):                         # a place on the upright body (male heights), carried with the bent back
        return fr.from_upper(np.array((x, y, u * hf), np.float32))

    def T(u, clear):                        # the trunk's section there: centre, full width and depth
        w, df, db = (float(c) for c in fr.torso(u))
        return U(0.0, (db - df) / 2, u), 2 * (w + clear), df + db + 2 * clear
    parts = []

    # ---------------------------------------------------------------- legs: breeches, wraps, turnshoes
    br, wr, sh, lc = S('breeches', 0.012, color='#4a3f30'), S('wraps', 0.003, color='#655c4b'), S('shoes', 0.006, 0.0028, '#5a4230'), S('straps', 0.002, 0.0026, '#7a5a3a')
    c95, w95, d95 = T(0.95, 0.012)
    br.add(PD.limb([tuple(T(u, 0.012)[0]) for u in (0.9, 0.95, 1.03)], [(T(u, 0.012)[1], T(u, 0.012)[2], 0.05) for u in (0.9, 0.95, 1.03)]))
    if f['hipmass'] > 0.02:
        br.add(PD.ball((0, 0.02, 0.94 * hf), (2 * fr.hips(), d95 * 0.95, 0.2), blend=0.03))
    for side, s in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = J['hp_' + side], J['kn_' + side], J['an_' + side]
        br.add(FB.sleeve(hp, kn, l0 + 0.012, l2 + 0.022, seed=seed + 3 + (s > 0), wrinkles=8, depth=0.021, bulge=0.012, t0=-0.05, t1=0.98, bunch=0.5),
               PD.ball(tuple(kn), 2 * l2 + 0.036, blend=0.012),
               FB.sleeve(kn, an, l2 + 0.018, l3 + 0.016, seed=seed + 5 + (s > 0), wrinkles=2, depth=0.015, t0=0.0, t1=0.2, hem=True))
        th_ = FB.unit(kn - hp)
        pk = kn - th_ * 0.055 + FB.unit(FB._v(s * 0.35, -0.55, 0.75) - th_ * float(FB._v(s * 0.35, -0.55, 0.75) @ th_)) * (l2 + 0.018)       # a patch let in over the knee
        e_ = FB.unit(np.cross(th_, pk - kn))
        br.add(PD.raise_(PD.limb([tuple(pk - th_ * 0.032), tuple(pk + th_ * 0.032)], 0.082), by=0.0045, blend=0.002))
        for i in range(12):
            g_ = 2 * math.pi * i / 12
            o2 = th_ * math.cos(g_) + e_ * math.sin(g_)
            br.add(PD.raise_(PD.limb([tuple(pk + o2 * 0.05 + th_ * 0.022 * math.cos(g_)), tuple(pk + o2 * 0.034 + th_ * 0.022 * math.cos(g_))], 0.009), by=0.003, blend=0.002))
        for k in range(4):                  # drags from the seat toward the knee
            g_ = 0.6 + 0.8 * k
            o1, o2 = e_ * math.cos(g_) + np.cross(e_, th_) * math.sin(g_), e_ * math.cos(g_ + 0.5) + np.cross(e_, th_) * math.sin(g_ + 0.5)
            br.add(PD.limb([tuple(hp + (kn - hp) * 0.35 + o1 * (l0 * 0.65 + l2 * 0.35 + 0.004)), tuple(hp + (kn - hp) * 0.62 + (o1 + o2) / 2 * (l0 * 0.4 + l2 * 0.6 + 0.012)), tuple(hp + (kn - hp) * 0.86 + o2 * (l2 + 0.012))], [0.012, 0.02, 0.012], blend=0.014))
        for k in range(3):                  # the knee's own creases
            br.add(PD.limb([tuple(kn + FB._v(s * 0.02 + 0.05 * math.cos(a), -0.012 + 0.012 * k, 0.03 - 0.022 * k + 0.05 * math.sin(a)) * _knee(l2)) for a in (-0.6, 0.4, 1.4)], [0.008, 0.014, 0.008], blend=0.008))
        r = l3 + 0.004
        wr.add(FB.bands(kn, an, r + 0.008, l4 + 0.017, t0=0.16, t1=0.98, pitch=0.03, seed=seed + 7 + (s > 0)))
        sk = an - kn
        e = kn + sk * 0.3 + FB._v(s * (l3 + 0.02), -0.01, 0)
        wr.add(PD.limb([tuple(e), tuple(e + FB._v(s * 0.014, -0.006, -0.04)), tuple(e + FB._v(s * 0.01, 0.004, -0.09))], [(0.012, 0.03, 0.02), (0.01, 0.034, 0.02), (0.008, 0.022, 0.012)], blend=0.003))
        Ls = float(np.linalg.norm(sk))
        lc.add(PD.group([FM.ring(Ls * t, (r + 0.008) * (1 - t) + (l4 + 0.017) * t + 0.01, (r + 0.008) * (1 - t) + (l4 + 0.017) * t + 0.01, 0.011, 0.009,
                                 wave=lambda g, t=t, z=z: z * 0.03 * math.cos(math.radians(g))) for t in (0.42, 0.64, 0.84) for z in (1, -1)], **FM.seat(tuple(kn), Vector(sk))))
        toe, up = feet[side]
        up = FB.unit(up)
        toe = FB.unit(toe - up * float(toe @ up))
        R = Matrix((np.cross(-toe, up).tolist(), (-toe).tolist(), up.tolist())).transposed()
        fo = dict(at=tuple(an), turn=tuple(math.degrees(a) for a in R.to_euler('XYZ')))
        k = f['foot'][0] / 0.27
        sh.add(PD.group([FM.tube([(-0.03, 0.05 * k, 0.056 * k), (0.012, 0.046 * k, 0.05 * k), (0.04, 0.051 * k, 0.055 * k)], 0.018),
                         FM.ring(0.044, 0.052 * k, 0.056 * k, 0.02, 0.014, wave=lambda g: 0.006 * math.sin(math.radians(2 * g)), blend=0.003),
                         PD.ball((0, 0.03 * k, -0.048), (0.076 * k, 0.09 * k, 0.076)),
                         PD.limb([(0, 0.02 * k, -0.045), (0, -0.075 * k, -0.052), (s * 0.01, -0.15 * k, -0.062), (s * 0.012, -0.185 * k, -0.066)],
                                 [(0.08 * k, 0.08, 0.08), (0.094 * k, 0.08, 0.07), (0.092 * k, 0.07, 0.05), (0.05 * k, 0.04, 0.034)], blend=0.012),
                         PD.limb([(0, 0.045 * k, -0.083), (0, -0.06 * k, -0.083), (s * 0.01, -0.165 * k, -0.082)], [(0.084 * k, 0.06, 0.013), (0.1 * k, 0.08, 0.013), (0.086 * k, 0.07, 0.013)], blend=0.0015),
                         PD.limb([(s * -0.036 * k, -0.07 * k, -0.045), (0, -0.09 * k, -0.018), (s * 0.04 * k, -0.075 * k, -0.045)], [0.01, 0.012, 0.01], blend=0.006),
                         PD.limb([(s * -0.034 * k, -0.045 * k, -0.035), (0, -0.056 * k, -0.004), (s * 0.038 * k, -0.045 * k, -0.035)], [0.01, 0.013, 0.01], blend=0.006),
                         PD.raise_(PD.limb([(-0.03 * k, -0.115 * k, -0.05), (0, -0.14 * k, -0.034), (0.034 * k, -0.115 * k, -0.05)], 0.007), by=-0.003, blend=0.004)], blend=0.008, **fo))
        lc.add(PD.group([FM.ring(0.0, 0.055 * k, 0.06 * k, 0.016, 0.009), PD.ball((s * 0.056 * k, -0.014, 0.0), 0.016)], **fo))
    parts += [br.mesh(breech, wear=0.009), wr.mesh(wrapm), sh.mesh(shoem)]

    # ---------------------------------------------------------------- the shirt's sleeves, the bracer, the hands
    st = S('shirt', 0.01, 0.003, '#8a7a58')
    for side, s in (('l', 1.0), ('r', -1.0)):
        so, el, wt = J['sh_' + side], J['el_' + side], J['wr_' + side]
        st.add(FB.sleeve(so, el, a0 + 0.018, a1 + 0.02, seed=seed + 11 + (s > 0), wrinkles=8, depth=0.018, bulge=0.008, t0=-0.1),
               PD.ball(tuple(el), 2 * a1 + 0.04, blend=0.012),
               FB.sleeve(el, wt, a2 + 0.012, a3 + 0.012, seed=seed + 13 + (s > 0), wrinkles=7, depth=0.015, bulge=0.006, t0=0.0, t1=0.9, hem=True))
    st.add(PD.limb([tuple(T(u, 0.006)[0]) for u in (1.0, 1.2, 1.4)], [(T(u, 0.006)[1], T(u, 0.006)[2], 0.05) for u in (1.0, 1.2, 1.4)]))
    parts.append(st.mesh(shirt_m))
    hands = S('hands', 0.004, 0.0024, '#a87f63')
    for side in 'lr':
        o, th = FB.fist_at(fr, side, hk)
        hands.add(PD.group(FM.fist(hk * 1.02, thumb=th), blend=0.004, **o))
    parts.append(hands.mesh(skin, wear=0.004))
    el, wt = J['el_l'], J['wr_l']           # the bracer on the bow arm, laced underneath
    Lf = float(np.linalg.norm(wt - el))
    rr = lambda t: (a2 + 0.012) * (1 - t) + (a3 + 0.012) * t + 0.006
    lc.add(PD.group([FM.tube([(Lf * t, rr(t), rr(t)) for t in (0.34, 0.6, 0.9)], 0.014)]
                    + [FM.ring(Lf * t, rr(t) + 0.001, rr(t) + 0.001, 0.012, 0.01, blend=0.003) for t in (0.34, 0.9)]
                    + [PD.limb([((i % 2 * 2 - 1) * 0.012, -rr(t) - 0.0075, Lf * t), (0, -rr(t) - 0.011, Lf * (t + 0.035)), (-(i % 2 * 2 - 1) * 0.012, -rr(t) - 0.0075, Lf * (t + 0.07))], 0.0055, blend=0.001) for i, t in enumerate((0.42, 0.49, 0.56, 0.63, 0.7, 0.77))]
                    + [PD.raise_(FM.ring(Lf * t, rr(t) + 0.007, rr(t) + 0.007, 0.006, 0.006), by=-0.003, blend=0.003) for t in (0.4, 0.84)]
                    + [PD.limb([(0, -rr(0.4) - 0.003, Lf * 0.38), (0, -rr(0.86) - 0.003, Lf * 0.86)], [0.018, 0.012], blend=0.008)], blend=0.003, **FM.seat(tuple(el), Vector(wt - el))))

    # ---------------------------------------------------------------- the jerkin: raw leather, laced, its skirts over the thighs
    jk = S('jerkin', 0.008, 0.003, '#7a5a3a')
    us = (0.93, 1.0, 1.07, 1.14, 1.2, 1.27, 1.34, 1.4, 1.46)
    jk.add(PD.limb([tuple(T(u, 0.018)[0]) for u in us], [(T(u, 0.018)[1], T(u, 0.018)[2], 0.04) for u in us]))
    if f['bust'] > 0.02:
        jk.add(PD.ball(tuple(U(0.058, -0.098, 1.3)), (0.13, 0.115, 0.13), blend=0.03), PD.ball(tuple(U(-0.058, -0.098, 1.3)), (0.13, 0.115, 0.13), blend=0.03))
    else:
        jk.add(PD.ball(tuple(U(0.075, -0.11, 1.35)), (0.17, 0.08, 0.13), blend=0.03), PD.ball(tuple(U(-0.075, -0.11, 1.35)), (0.17, 0.08, 0.13), blend=0.03))
    rj = np.random.default_rng(seed + 21)
    body = FB.Flesh(0.02)
    body.limb([tuple(T(u, 0.018)[0]) for u in us], [(T(u, 0.018)[1], T(u, 0.018)[2], 0.04) for u in us])

    def front(x, u, lift=0.0):
        p = U(x, 0.0, u)
        return tuple(np.asarray(body.cast(p, (0, -1, 0))) + np.array((0, -lift, 0), np.float32))
    for side, s in (('l', 1.0), ('r', -1.0)):
        hp, kn = J['hp_' + side], J['kn_' + side]
        L = float(np.linalg.norm(kn - hp))
        ra, rb = l0 + 0.028, l2 + 0.033
        rad = lambda t: ra + (rb - ra) * t
        t1 = 0.62
        sk = [FM.tube([(L * t, rad(t), rad(t)) for t in (-0.1, 0.1, 0.3, 0.5, t1)], 0.016)]
        for a, dd in ((-168, 0.05), (-128, 0.034), (-101, 0.056), (-66, 0.04), (-38, 0.054), (-6, 0.04)):        # a few broad, slack folds
            a += rj.uniform(-7, 7)
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            k0, k1 = rad(0.02) - dd * 0.36, rad(t1) - dd * 0.3
            sk.append(PD.limb([(k0 * c_, k0 * s_, 0.0), ((k0 + k1) / 2 * c_, (k0 + k1) / 2 * s_, L * 0.3), ((k1 + 0.004) * c_, (k1 + 0.004) * s_, L * (t1 + rj.uniform(-0.03, 0.05)))], [dd * 0.5, dd * 0.8, dd], blend=0.024))
        sk += [FM.ring(L * (t1 - 0.05), rad(t1) + 0.003, rad(t1) + 0.003, 0.007, 0.009, blend=0.002),
               FM.tube([(L * t, rad(t) + 0.009, rad(t) + 0.009) for t in (-0.12, 0.06, 0.24)], 0.014, blend=0.0015),       # the upper flap, lapped over it
               FM.ring(L * 0.25, rad(0.25) + 0.012, rad(0.25) + 0.012, 0.012, 0.011, wave=lambda g: 0.012 * math.sin(math.radians(g * 3 + 40)), blend=0.004)]
        for k in range(14):                 # stitches round the hem
            g = math.radians(-172 + 13 * k)
            sk.append(PD.ball(((rad(t1) + 0.008) * math.cos(g), (rad(t1) + 0.008) * math.sin(g), L * (t1 - 0.085)), (0.008, 0.008, 0.013), blend=0.001))
        for a, dp in ((-60, 0.07), (-110, 0.05), (-20, 0.05), (-150, 0.06)):         # its hem split and torn
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            sk.append(PD.cut(PD.limb([(rad(t1) * c_, rad(t1) * s_, L * t1 + 0.09), (rad(t1) * c_, rad(t1) * s_, L * t1 + 0.02), (rad(t1) * c_, rad(t1) * s_, L * t1 - dp)], [0.05, 0.034, 0.006]), blend=0.002))
        sk.append(PD.cut(FM.tube([(L * -0.2, ra - 0.014, ra - 0.014), (L * 0.8, rb - 0.016, rb - 0.016)], 0.03), blend=0.001))
        jk.add(PD.group(sk, blend=0.005, **FM.seat(tuple(hp), Vector(kn - hp), (0.0, 0.6, -0.8))))
        jk.add(PD.limb([front(s * 0.018, u, 0.002) for u in (1.0, 1.1, 1.2, 1.3, 1.4)], (0.018, 0.016, 0.018), blend=0.004))       # the two edges that lace
        seam = [tuple(body.on(U(s * 0.12, -0.08, u))[0]) for u in (1.02, 1.12, 1.22, 1.32, 1.42)]
        jk.add(PD.limb(seam, 0.01, blend=0.004))
        for k in range(12):                 # stitches along it
            p, q_ = np.array(seam[k // 3]), np.array(seam[k // 3 + 1])
            c = p + (q_ - p) * ((k % 3) + 0.5) / 3
            jk.add(PD.limb([tuple(c + FB._v(s * -0.009, -0.004, 0.002)), tuple(c + FB._v(s * 0.007, 0.0, -0.002))], 0.006, blend=0.001))
    jk.add(PD.raise_(PD.limb([front(0, 1.0), front(0, 1.2), front(0, 1.42)], [(0.014, 0.05, 0.03)] * 3), by=-0.012, blend=0.006))
    for x, u, x1, u1 in ((-0.13, 1.13, -0.03, 1.1), (0.14, 1.12, 0.03, 1.07), (-0.13, 1.06, -0.05, 1.05), (0.12, 1.2, 0.04, 1.16), (-0.12, 1.22, -0.04, 1.2)):      # creases where it bends
        jk.add(PD.raise_(PD.limb([tuple(body.on(U(x, -0.06, u))[0]), front((x + x1) / 2, (u + u1) / 2), front(x1, u1)], [0.008, 0.012, 0.007]), by=-0.005, blend=0.008))
    parts.append(jk.mesh(jerk, wear=0.008))
    us_l = [1.06 + 0.052 * k for k in range(7)]
    for k, u in enumerate(us_l[:-1]):       # its lacing
        for s in (1.0, -1.0):
            lc.add(PD.limb([front(s * 0.02, u, 0.011), front(0, u + 0.026, 0.017), front(-s * 0.02, u + 0.052, 0.011)], 0.0085))
    lc.add(PD.limb([front(0.006, 1.06, 0.014), front(0.016, 1.02, 0.02), front(0.012, 0.965, 0.022)], [0.008, 0.008, 0.006]), PD.limb([front(-0.006, 1.06, 0.014), front(-0.02, 1.03, 0.02), front(-0.024, 0.99, 0.022)], [0.008, 0.008, 0.006]))

    # ---------------------------------------------------------------- belt, pouches, a coil of leash rope
    cb, wb, db = T(1.04, 0.026)
    rx, ry = wb / 2, db / 2
    o = dict(at=tuple(cb), turn=(fr.spine[0], 0.0, 0.0))
    lc.add(PD.group([FM.ring(0, rx, ry, 0.046, 0.013), FM.ring(0.018, rx + 0.002, ry + 0.002, 0.005, 0.013, blend=0.001), FM.ring(-0.018, rx + 0.002, ry + 0.002, 0.005, 0.013, blend=0.001),
                     PD.limb([(0.02, -ry - 0.01, 0), (0.07, -ry * 0.96 - 0.018, -0.012), (0.09, -ry * 0.93 - 0.02, -0.11)], [(0.036, 0.011, 0.036), (0.034, 0.011, 0.036), (0.028, 0.01, 0.026)], blend=0.002)], **o))
    for ang, w_, h_ in ((-35.0, 0.082, 0.09), (-148.0, 0.074, 0.08)):
        t = math.radians(ang)
        lc.add(PD.group([FM.pouch(((rx + 0.03) * math.cos(t), (ry + 0.03) * math.sin(t), -0.03), ang + 90.0, w=w_, h=h_)], **o))
    ib = S('iron', 0.001, 0.002, '#4b4642')
    ib.add(PD.group([PD.group([PD.slab([(-0.032, -0.032), (0.032, -0.032), (0.032, 0.032), (-0.032, 0.032)], 0.013, on='xz', corner=0.01, round=0.006),
                               PD.cut(PD.slab([(-0.019, -0.019), (0.019, -0.019), (0.019, 0.019), (-0.019, 0.019)], 0.05, on='xz', corner=0.004)),
                               PD.limb([(-0.026, -0.006, 0), (0.026, -0.006, 0)], 0.008)], at=(-0.012, -ry - 0.009, 0.0))]
                    + [PD.ball(((rx + 0.009) * math.cos(math.radians(a)), (ry + 0.009) * math.sin(math.radians(a)), 0.0), 0.0125) for a in (-10, -62, -118, -170, 170)], **o))
    parts += [lc.mesh(raw), ib.mesh(iron)]
    parts.append(cowl(fr, H, U, T, S, seed).mesh(cowl_m, wear=0.009))

    if head:
        hroot, _ = LK.build_head(look, tag=f'rider_{look["id"]}', hood=True)
        hroot.matrix_world = H
        parts.append(hroot)

    rider = K.root('rider')
    K.parent(parts, rider)
    seat_z = top - 0.9 * hf + 0.035          # the seat of the breeches on the hound's back
    rider.location = (0.0, SEAT_Y * MOUNT + 0.02, seat_z)
    rider.parent = fig

    fig.scale = (FIG_SCALE,) * 3
    fig.location.y = 0.07       # (tiles) the pair stood a little back, so the hound's head and forepaws stay inside the canvas
    fig.rotation_euler.z = math.radians(turn)
    return fig


def _knee(r):
    return r / 0.052


def cowl(fr, H, U, T, S, seed):
    """The ochre cowl worn low: a hood close over the skull (face.HOOD_*: the head's hair is fitted to that room), its
    peak over the brow, its lip rolled; and its cape, in heavy folds over the shoulders and the upper arms."""
    rnd = np.random.default_rng(seed + 3)
    hf, J, f = fr.hf, fr.joints, fr.f
    cw = S('cowl', 0.01, 0.003, '#7a6134')
    # the cape: rows of an oval from the neck out over the shoulders, then every fold on its own
    dl = f['shoulder'] + f['deltoid']
    rows = ((1.565, 0.088, 0.085), (1.53, 0.115, 0.105), (1.495, dl * 0.72, 0.128), (1.455, dl * 0.98, 0.148), (1.41, dl * 1.06, 0.162))
    cape = FB.Flesh(0.012)
    pts = [tuple(U(0.0, 0.012, u)) for u, _, _ in rows]
    cape.limb(pts, [(2 * x, 2 * y, 0.03) for _, x, y in rows])
    for side, s in (('l', 1.0), ('r', -1.0)):       # drawn over each upper arm as it is raised
        so, el = J['sh_' + side], J['el_' + side]
        cape.limb([tuple(so + FB._v(0, 0, 0.004)), tuple(so + (el - so) * 0.34)], [2 * f['deltoid'] + 0.066, 2 * f['arm'][0] + 0.068], blend=0.05)
    cw.add(*cape.shapes())
    n = 30
    seedp = rnd.uniform(0, 6.28)
    O = U(0.0, 0.012, 1.44)

    def lines(a, us_):                      # down the cape at one bearing, falling free past the last of it
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        path = [np.asarray(cape.cast(U(0.0, 0.012, u), (c_, s_, 0.0), 0.5)) for u in us_]
        for j in range(1, len(path)):       # never stepping out along a raised arm
            q_ = path[j] - path[j - 1]
            if np.linalg.norm(q_) > 0.085:
                path[j] = path[j - 1] + q_ / np.linalg.norm(q_) * 0.06
        return path, FB._v(c_, s_, 0)
    for k in range(n):                      # the sheet: broad laps that make one hem
        a = 360.0 * (k + 0.5) / n
        front_ = max(0.0, -math.sin(math.radians(a))) ** 1.5
        path, o_ = lines(a, (1.5, 1.45, 1.41))
        drop = (0.05 + 0.014 * math.sin(3 * math.radians(a) + seedp) + rnd.uniform(-0.009, 0.009) - 0.012 * front_) * hf
        path.append(path[-1] + o_ * 0.004 - FB._v(0, 0, drop))
        t = np.array((-o_[1], o_[0], 0))
        ds = []
        for q_ in path:
            w_ = 2 * math.pi * float(np.linalg.norm(q_[:2] - np.asarray(O)[:2])) / n * 1.9
            ds.append((math.hypot(0.016 * o_[0], w_ * t[0]), math.hypot(0.016 * o_[1], w_ * t[1]), 0.02))
        cw.add(PD.limb([tuple(q_) for q_ in path], ds, blend=0.012))
    for a, h_, w_ in ((-128, 0.009, 0.05), (-101, 0.006, 0.036), (-76, 0.01, 0.054), (-50, 0.007, 0.04), (-24, 0.011, 0.056), (4, 0.006, 0.04), (38, 0.01, 0.06), (74, 0.008, 0.05), (108, 0.011, 0.06),
                      (146, 0.009, 0.056), (178, 0.006, 0.04), (206, 0.011, 0.056)):         # folds: broad and low, some dying half way down
        path, o_ = lines(a + rnd.uniform(-7, 7), (1.52, 1.47, 1.42))
        if rnd.random() < 0.7:
            path.append(path[-1] + o_ * 0.006 - FB._v(0, 0, 0.05 * hf))
        m = len(path)
        cw.add(PD.limb([tuple(q_ + o_ * (h_ * min(1.0, 0.4 + 0.3 * j) - w_ * (0.3 + 0.17 * j) / 2)) for j, q_ in enumerate(path)], [w_ * (0.3 + 0.17 * j) for j in range(m)], blend=0.022))
    for u, a0_, a1_, d_ in ((1.485, -140, -45, 0.012), (1.455, -120, -20, 0.014), (1.49, 30, 140, 0.013)):      # and slack hung between the shoulders
        cw.add(PD.limb(cape.path([U(0.17 * math.cos(math.radians(g)), 0.012 + 0.15 * math.sin(math.radians(g)), u - 0.02 * math.sin(math.pi * j / 6)) for j, g in enumerate(np.linspace(a0_, a1_, 7))], -0.001), [d_ * 0.5, d_, d_ * 1.4, d_ * 1.5, d_ * 1.4, d_, d_ * 0.5], blend=0.014))
    for side, s in (('l', 1.0), ('r', -1.0)):       # the cape's hem on the arm, and folds across it
        so, el = J['sh_' + side], J['el_' + side]
        d = el - so
        L = float(np.linalg.norm(d))
        r = f['arm'][0] + 0.036
        g = [FM.tube([(L * 0.06, r - 0.004, r - 0.004), (L * 0.28, r - 0.002, r - 0.002), (L * 0.45, r + 0.002, r + 0.002)], 0.02),
             FM.ring(L * 0.45, r, r, 0.02, 0.014, wave=lambda a: 0.014 * math.sin(math.radians(a * 2 + 40)) + 0.006 * math.sin(math.radians(a * 5)), blend=0.006)]
        for k_, t_ in enumerate((0.12, 0.24, 0.36)):         # what gathers across the arm where it is lifted
            c = rnd.uniform(0, 360)
            g.append(FM.ring(L * t_, r - 0.003, r - 0.003, 0.03, 0.02, c - 80, c + 80, n=9, wave=lambda x, c=c, t=rnd.uniform(-0.03, 0.03): t * (x - c) / 80.0, blend=0.018))
        for a in (20, 100, 165, 250, 320):
            a += rnd.uniform(-12, 12)
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            w_ = rnd.uniform(0.03, 0.046)
            g.append(PD.limb([((r - w_ * 0.4) * c_, (r - w_ * 0.4) * s_, L * 0.16), ((r + 0.008 - w_ * 0.5) * c_, (r + 0.008 - w_ * 0.5) * s_, L * 0.32), ((r + 0.012 - w_ * 0.5) * c_, (r + 0.012 - w_ * 0.5) * s_, L * 0.47)], [w_ * 0.5, w_ * 0.8, w_], blend=0.018))
        cw.add(PD.group(g, blend=0.01, **FM.seat(tuple(so), Vector(d))))
    # wool bunched round the neck under the hood
    k = fr.head_scale
    nk = np.array(H @ Vector((0.0, 0.02, -0.175)), np.float32)
    cw.add(*FM.wrap(tuple(nk), 0.108 * k, 0.105 * k, 0.04, turns=2, rise=0.026, seed=seed + 1))
    # the hood, in the head's own space
    R = H.to_3x3().normalized()
    ho = dict(at=tuple(H.translation), turn=tuple(math.degrees(a) for a in R.to_euler('XYZ')))
    th = 0.0085

    def shell(grow):
        h = FB.Flesh(0.035)
        h.ball([c * k for c in F.HOOD_C], [2 * (r + grow) * k for r in F.HOOD_R], turn=(F.HOOD_TILT, 0, 0))
        a, b, r = F.HOOD_BEAK
        h.limb([[c * k for c in a], [c * k for c in b]], [2 * (r + grow) * k] * 2, blend=0.018)
        a, b, ra, rb = F.HOOD_PEAK
        h.limb([[c * k for c in a], [c * k for c in b]], [2 * (ra + grow) * k, 2 * (rb + grow) * k], blend=0.035)
        a, b, r = F.HOOD_NECK
        h.limb([[c * k for c in a], [0, b[1] * k, -0.2 * k]], [2 * (r + grow) * k] * 2, blend=0.045)
        return h
    out, inn = shell(th), shell(0.0)
    edge = ((0.0, 0.031), (0.022, 0.027), (0.044, 0.014), (0.064, -0.008), (0.076, -0.04), (0.08, -0.08), (0.076, -0.125), (0.066, -0.17))
    hs = out.shapes()
    top = np.array((0, 0.05 * k, 0.11 * k), np.float32)
    for s in (1.0, -1.0):                   # folds from the crown down behind the face, and dragged round to the nape
        for (y0, y1, y2, z2), w in (((-0.02, -0.03, -0.02, -0.12), 0.014), ((0.02, 0.03, 0.05, -0.14), 0.018), ((0.06, 0.09, 0.1, -0.13), 0.02)):
            hs.append(PD.limb(out.path([(s * 0.03 * k, y0 * k, 0.115 * k), (s * 0.085 * k, y1 * k, 0.05 * k), (s * 0.1 * k, (y1 + y2) / 2 * k, -0.03 * k), (s * 0.1 * k, y2 * k, z2 * k)], 0.0), [w * 0.5, w * 0.9, w, w * 1.2], blend=0.014))
        hs.append(PD.limb(out.path([(s * 0.05 * k, 0.12 * k, 0.04 * k), (s * 0.09 * k, 0.07 * k, -0.02 * k), (s * 0.1 * k, 0.0, -0.07 * k), (s * 0.085 * k, -0.05 * k, -0.1 * k)], 0.0), [0.01, 0.016, 0.018, 0.012], blend=0.014))
    hs.append(PD.limb(out.path([(0, -0.09 * k, 0.09 * k), (0, -0.03 * k, 0.13 * k), (0, 0.05 * k, 0.12 * k), (0, 0.13 * k, 0.04 * k)], -0.001), 0.011, blend=0.007))     # the seam over the crown
    hs += [PD.cut(PD.group(inn.shapes(), blend=0.03), blend=0.001),
           PD.cut(PD.slab([(x * k, z * k) for x, z in edge] + [(0.06 * k, -0.24 * k), (-0.06 * k, -0.24 * k)] + [(-x * k, z * k) for x, z in reversed(edge[1:])], 0.26 * k, on='xz', corner=0.006, at=(0, -0.128 * k, 0)), blend=0.002)]
    lip = []
    for x, z in [(-x, z) for x, z in reversed(edge[1:])] + list(edge):
        p = out.cast((x * k, 0.0, z * k), (0, -1, 0), 0.3)
        lip.append((float(p[0]) * 1.0, float(p[1]) + 0.004, float(p[2])))
    hs.append(PD.limb(lip, 0.0175, blend=0.003))
    hs.append(PD.limb([(x * 1.09, y + 0.014, z + (0.012 if z > -0.02 else 0.0)) for x, y, z in lip], 0.006, blend=0.002))
    cw.add(PD.group(hs, blend=0.008, **ho))
    return cw
