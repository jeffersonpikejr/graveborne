"""GRAVEGUARD: the Risen's knight, modelled in Claude 3D Builds.

Brief: a knight the Blight got up again in the plate he was buried in. Black corroded iron from sabaton to helm, pitted
and rust-run, holed where it lay in the wet; a great helm closed over whatever is left of the head, its eye slit lit
violet from within (the only light on him: no violet back-light, that marks the company's own risen); the rags of a
tabard gone corpse grey-green hanging from the belt; one fist held up on the haft of a halberd. At 26 px a Graveguard is
a black-iron knight, a violet slit, a halberd.

Two looks per form: 1 a sugarloaf helm, both pauldrons; 2 a flat-topped barrel helm, rustier plate, a paler shroud of a
tabard, and the left arm come out of its iron: the pauldron gone from the shoulder, the gauntlet from the hand.

Every part is written here as 3D Builds shapes (gb/pd.py, gb/forms.py, gb/forms_risen.py) into art/builds/graveguard,
one part per material. The halberd is not modelled: it is the 2D layer art/weapons keeps, and the right gauntlet is
closed on nothing exactly where that layer's haft passes.
"""
import math

from mathutils import Vector

from gb import armor as A
from gb import body as BD
from gb import forms as FM
from gb import forms_risen as FR
from gb import grit as G
from gb import kit as K
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'graveguard'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_graveguard_{_n}_{_f}'] = dict(sex=_sex, n=_n)

GRIP_UP = (-0.075, 0.0, 1.0)                # what the right fist closes round: leaning out to the right, clear of the helm
TABARD = {1: '#626b57', 2: '#857f6a'}       # before the corpse mode sinks it: grey-green, a bone-grey shroud


def head_frame(sex, portrait=False):
    return BD.Frame(sex).head_frame(portrait)


def build(v, seed=7, turn=-4.0, look=None, head=True):
    sex, n = v.get('sex', 'male'), v.get('n', 1)
    M.set_mode(revenant=True, corpse=True)
    B, M0 = BD.Frame(sex), BD.Frame('male')
    hf, f_ = B.hf, sex[0]
    dl = [B.d('leg', i) for i in range(5)]           # thigh, mid-thigh, knee, calf, ankle
    da = [B.d('arm', i) for i in range(4)]           # upper arm, elbow, forearm, wrist
    dhip = B.hips() - M0.hips()
    dhj, kin, dnk = B.d('hip'), B.f['knee_in'], B.d('neck')
    fs = B.ratio('foot', 0)
    hsize = (B.ratio('hand', 0) + B.ratio('hand', 1)) / 2
    q_ = 1.02 * (B.f['deltoid'] + 0.025) / (M0.f['deltoid'] + 0.025)
    wdef = (B.hips() - float(B.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    seed = seed + 13 * n + (5 if sex == 'female' else 0)
    parts, riv = [], []

    def V(x, y, z):
        return Vector((x, y, z * hf))

    def S(name, blend=0.003, detail=0.0028, color='#5c5e61'):
        return PD.Sculpt(FAMILY, f'{name}_{n}_{f_}', blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- materials
    mt = FR.iron(n)
    leather = G.leather('grave_leather', color='#43342a', mud=1.4, seed=11)
    boots = G.leather('grave_boots', color='#33271d', mud=2.4, seed=12)
    hose = G.cloth('grave_hose', color='#2a2622', blood=0.1, mud=1.5, seed=10)
    rag = G.cloth(f'grave_tabard{n}', color=TABARD[n], blood=0.3, mud=2.0, grime=0.9, seed=9 + n)
    bone_m = G.cloth('grave_bone', color='#7f755e', blood=0.4, mud=1.8, grime=1.2, seed=33, kind='bone')

    # ---------------------------------------------------------------- the pose: joints the plates are seated on
    legs = ((V(0.116 + dhj, 0.0, 0.97), V(0.19 + dhj - kin, -0.035, 0.52), V(0.228 + dhj - kin * 0.5, 0.0, 0.12), 1),
            (V(-0.116 - dhj, 0.0, 0.97), V(-0.184 - dhj + kin, -0.04, 0.52), V(-0.222 - dhj + kin * 0.5, 0.0, 0.12), -1))
    sh = 0.272 + B.d('shoulder')
    arm_r = (V(-sh, 0.0, 1.455), V(-sh - 0.075 * hf, 0.035 * hf, 1.175), V(-sh - 0.1 * hf, -0.215 * hf, 1.14))
    arm_l = (V(sh, 0.0, 1.455), V(sh + 0.055 * hf, -0.01 * hf, 1.17), V(sh + 0.065 * hf, -0.12 * hf, 0.945))
    arms = ((arm_r, -1), (arm_l, 1))

    pl, dk, bt, ho, bn = S('plate'), S('lames', 0.002), S('boots', color='#2b2017'), S('hose', 0.01, 0.0034, '#24211e'), S('bone', 0.003, 0.0022, '#b7ab90')

    # ---------------------------------------------------------------- legs: cuisses, poleyns, greaves, sabatons
    for hip, knee, ank, s in legs:
        d = knee - hip
        L = d.length
        ho.add(PD.limb([hip, knee, ank], [0.2 + 2 * dl[0], 0.15 + 2 * dl[2], 0.11 + 2 * dl[4]]))
        a, b = 0.126 + dl[0], 0.1 + dl[2]
        cu = [FM.tube([(0.06, a, a), (L * 0.5, (a + b) / 2 + 0.004, (a + b) / 2 + 0.006), (L - 0.09, b + 0.003, b + 0.003)], 0.02),
              PD.limb([(0, -a - 0.002, 0.08), (0, -b - 0.012, L - 0.1)], 0.016, blend=0.014)]
        for k in range(2):              # two lames closing on the knee
            z = L - 0.084 + 0.028 * k
            cu.append(PD.group([FM.ring(z, b + 0.006 - 0.004 * k, b + 0.006 - 0.004 * k, 0.036, 0.012, wave=lambda t: 0.006 * math.exp(-((t + 90) / 24.0) ** 2) if t < 0 else 0.0),
                                FM.ring(z + 0.017, b + 0.009 - 0.004 * k, b + 0.009 - 0.004 * k, 0.008, 0.012, blend=0.002)], blend=0.0015))
        cu += FM.dents([((0.05 * s, -a + 0.01, L * 0.4), 0.09), ((-0.06 * s, -a + 0.02, L * 0.62), 0.07)], by=-0.008, rough=0.05, blend=0.03)
        if n == 2 and s > 0:            # rusted through to the thigh
            cu.append(FR.rust_hole((0.02, -a + 0.004, L * 0.6), 0.075, 0.1, seed + 3, 0.07))
        pl.add(PD.group(cu, **FM.seat(hip, d)))
        r = 0.088 + dl[2]
        kd = ank - hip
        pl.add(PD.group([PD.ball((0, -0.012, 0), (2 * r, 2 * r + 0.034, 0.15)),
                         PD.limb([(0, -r - 0.012, -0.06), (0, -r - 0.04, 0.0), (0, -r - 0.012, 0.06)], [0.014, 0.02, 0.014], blend=0.014),
                         *[PD.group([FM.ring(z, r - 0.002, r + 0.004, 0.03, 0.012), FM.ring(z + e, r + 0.001, r + 0.007, 0.008, 0.012, blend=0.002)], blend=0.0015) for z, e in ((-0.072, -0.014), (0.074, 0.014))],
                         PD.ball((-s * (r + 0.006), 0.012, 0.0), (0.02, 0.125, 0.115), blend=0.004),        # the wing at its outer side, a ridged fan (down a leg, local X is turned about)
                         *[PD.raise_(PD.limb([(-s * (r + 0.016), 0.012, 0.0), (-s * (r + 0.016), 0.012 + 0.06 * math.cos(t), 0.056 * math.sin(t))], 0.007), by=-0.004, blend=0.004) for t in (-2.5, -1.9, -1.25, -0.6, 0.6, 1.25, 1.9, 2.5)],
                         PD.ball((-s * (r + 0.015), 0.012, 0.0), (0.014, 0.034, 0.034), blend=0.002),
                         *FM.dents([((-s * 0.034, -r - 0.004, 0.024), 0.05)], by=-0.008, rough=0.04, blend=0.02)], blend=0.0025, **FM.seat(knee, kd)))
        riv += [knee + Vector((s * (r + 0.024), 0.012, 0.0)), knee + Vector((0.036, -r - 0.018, -0.05)), knee + Vector((-0.036, -r - 0.018, -0.05))]
        g = ank - knee
        Lg = g.length
        c0, c1, c2 = 0.092 + dl[2], 0.1 + dl[3], 0.077 + dl[4]
        gr = [FM.tube([(0.075, c0, c0), (Lg * 0.36, c1, c1 + 0.004), (Lg * 0.75, (c1 + c2) / 2 - 0.006, (c1 + c2) / 2 - 0.004), (Lg - 0.02, c2, c2 + 0.004)], 0.02),
              PD.limb([(0, -c0 - 0.003, 0.08), (0, -c1 - 0.013, Lg * 0.36), (0, -c2 - 0.013, Lg - 0.03)], 0.016, blend=0.016),
              FM.ring(0.082, c0 + 0.004, c0 + 0.004, 0.014, 0.013, blend=0.002), FM.ring(Lg - 0.018, c2 + 0.004, c2 + 0.007, 0.014, 0.013, blend=0.002),
              PD.raise_(PD.limb([(s * c1 * 0.98, -0.012, 0.1), (s * (c1 + 0.002), -0.012, Lg * 0.4), (s * c2, -0.012, Lg - 0.04)], 0.007), by=-0.005, blend=0.003),      # where its two halves meet
              *FM.dents([((0.05, -0.08, Lg * 0.45), 0.09), ((-0.04, -0.07, Lg * 0.7), 0.06)], by=-0.007, rough=0.05, blend=0.03)]
        if (n, s) in ((1, -1), (2, 1)):         # eaten open down the shin, the bone in it
            gr.append(FR.rust_hole((-s * 0.012, -c1 + 0.004, Lg * 0.52), 0.06, 0.15, seed + 9, 0.085))
            bn.add(PD.group([PD.limb([(-0.004, -c1 + 0.034, Lg * 0.2), (0.0, -c1 + 0.03, Lg * 0.5), (0.002, -c2 + 0.03, Lg * 0.9)], [0.034, 0.03, 0.03]),
                             PD.raise_(PD.limb([(0.004, -c1 + 0.016, Lg * 0.34), (0.002, -c1 + 0.015, Lg * 0.7)], 0.004), by=-0.003, blend=0.002)], **FM.seat(knee, g)))
        dk.add(PD.group(gr, **FM.seat(knee, g)))
        for t in (0.34, 0.8):
            e = (c1 if t < 0.5 else (c1 + c2) / 2 - 0.004) + 0.006
            bt.add(PD.group([FM.ring(0.0, e, e + 0.004, 0.024, 0.01, 20, 340 if t < 0.5 or n == 1 else 250)], **FM.seat(knee + g * t, g)))
        heel, ball_, toe = ank + Vector((0, 0.03, -0.075 * hf)), ank + Vector((s * 0.02, -0.13 * fs, -0.088 * hf)), ank + Vector((s * 0.03, -0.215 * fs, -0.094 * hf))
        bt.add(PD.limb([ank + Vector((0, 0.005, 0.03)), ank + Vector((0, 0.008, -0.03 * hf)), heel], [0.15 + 2 * dl[4], 0.15 + 2 * dl[4], 0.085], blend=0.01),
               PD.limb([heel, ball_, toe], [(0.09 * fs, 0.09, 0.06), (0.118 * fs, 0.1, 0.055), (0.09 * fs, 0.07, 0.042)], blend=0.01))
        for k in range(5):              # the sabaton: lames over the instep, and a toe cap
            if (n, s, k) in ((1, 1, 3), (2, -1, 2)):
                continue                # one of them gone
            u = k / 4.0
            p = ank + Vector((s * (0.006 + 0.022 * u), -0.045 * fs - 0.15 * fs * u, (-0.022 - 0.058 * u) * hf))
            w = 0.058 - 0.012 * max(0.0, u - 0.6)
            dk.add(PD.group([PD.limb([(-w * fs, 0, -0.036), (-0.042 * fs, 0, 0.012 - 0.014 * u), (0, -0.004, 0.03 - 0.018 * u), (0.042 * fs, 0, 0.012 - 0.014 * u), (w * fs, 0, -0.036)], (0.013, 0.05 * fs, 0.013)),
                             PD.limb([(-(w + 0.002) * fs, -0.022 * fs, -0.03), (-0.043 * fs, -0.022 * fs, 0.014 - 0.014 * u), (0, -0.026 * fs, 0.032 - 0.018 * u), (0.043 * fs, -0.022 * fs, 0.014 - 0.014 * u), ((w + 0.002) * fs, -0.022 * fs, -0.03)], 0.01, blend=0.002)],
                            at=p, turn=(18.0 - 6.0 * u, 0, s * 8.0), blend=0.0015))

    # ---------------------------------------------------------------- maille: the skirt gone to tongues, the sleeves
    ml = S('maille', 0.008, 0.0032, '#3a3b3d')
    rw, rh = 0.206 + B.dw(1.02), 0.232 + 1.3 * dhip
    ml.add(FR.round_rag(lambda z: FR.curve(z / hf, ((0.62, rh + 0.006), (0.78, rh), (0.9, rw + 0.014), (1.06, rw - 0.012))), 0.82, 1.04 * hf, 0.6 * hf, folds=10, thick=0.014, fold=0.012, tear=0.11, pitch=26.0, flare=0.012, seed=seed))
    for (a, b, c), s in arms:
        ml.add(PD.limb([a, a * 0.5 + b * 0.5, b], [0.17 + 2 * da[0], 0.158 + 2 * da[0], 0.13 + 2 * da[1]]),
               PD.limb([b, b * 0.6 + c * 0.4, b * 0.35 + c * 0.65], [0.13 + 2 * da[1], 0.126 + 2 * da[2], 0.1 + 2 * da[3]]))
    ml.add(PD.limb([V(-0.13, 0.0, 1.5), V(0, 0.0, 1.52), V(0.13, 0.0, 1.5)], [0.12, 0.16, 0.12], blend=0.02))

    # ---------------------------------------------------------------- faulds, and the tassets left hanging from them
    W, C = 0.206 + B.dw(1.03), 0.25 + B.dw(1.35)
    sy = 0.64 + (B.dd(1.35) - 0.64 * B.dw(1.35)) / C
    fa_ = S('faulds', 0.0015)
    r0, r1 = W + 0.026, W + 0.044 + 0.9 * dhip
    for k in range(3):
        z, r = (1.018 - 0.036 * k) * hf, r0 + (r1 - r0) * k / 2.0
        wv = (lambda a, k=k: (0.012 + 0.004 * k) * math.exp(-((a + 90) / 22.0) ** 2) if a < 180 else 0.0)
        fa_.add(PD.group([FM.ring(z, r, r * (sy + 0.1), 0.05, 0.013, wave=wv, n=26), FM.ring(z - 0.021, r + 0.003, (r + 0.003) * (sy + 0.1), 0.009, 0.013, blend=0.002, wave=wv, n=26)], blend=0.0015))
        riv += [Vector((*[(r + 0.011) * q for q in (math.cos(math.radians(a)), (sy + 0.1) * math.sin(math.radians(a)))], z + 0.006)) for a in (-150, -128, -52, -30)]
    for hip, knee, _, s in legs:
        d = (knee - hip).normalized()
        at = hip + Vector((s * (0.024 + 0.7 * dhip), -0.014, -0.05 * hf))
        q = 0.136 + dhip * 0.5
        askew = n == 2 and s < 0        # hanging by one strap
        out = []
        for k in range(3 if (n, s) == (1, 1) else 4):
            z, r = 0.03 + 0.058 * k, q + 0.005 * k
            a0, a1 = -164 + s * 14, -16 + s * 14
            wv = (lambda a, k=k: (0.022 if k == 3 else 0.008) * math.exp(-((a + 90 - s * 14) / 30.0) ** 2))
            out.append(PD.group([FM.ring(z, r, r, 0.076, 0.012, a0, a1, n=11, wave=wv), FM.ring(z + 0.034, r + 0.003, r + 0.003, 0.009, 0.013, a0, a1, n=11, wave=wv, blend=0.002)], blend=0.0015))
            riv += [at + (A.frame(d) @ Vector(((r + 0.008) * math.cos(math.radians(a)), (r + 0.008) * math.sin(math.radians(a)), z - 0.01)).to_4d()).to_3d() for a in (a0 + 12, a1 - 12)] if not askew else []
        if (n, s) == (1, -1):
            out.append(FR.rust_hole((0.03, -q - 0.004, 0.2), 0.05, 0.06, seed + 5, 0.05))
        out += FM.dents([((-0.04 * s, -q, 0.1), 0.08)], by=-0.008, rough=0.05, blend=0.03)
        seat = FM.seat(at, d)
        fa_.add(PD.group([PD.group(out, blend=0.0015, turn=(0.0, 0.0, 0.0) if not askew else (0.0, 13.0, 0.0))], **seat))

    # ---------------------------------------------------------------- the cuirass, waisted, keeled, with its plackart
    def pinch(u):
        return 0.6 * wdef * math.exp(-((u - 1.15) / 0.05) ** 2)

    def chest(u):       # half-width at a height on the male scale
        return FR.curve(u, ((1.03, W), (1.1, W + 0.006), (1.18, (W + C) / 2 + 0.004), (1.27, C - 0.004), (1.35, C), (1.42, C - 0.008), (1.47, C - 0.036), (1.505, C - 0.085))) - pinch(u)

    def on_chest(x, u, lift=0.0):
        """The cuirass's front at x and height u."""
        r = chest(u)
        e = math.sqrt(max(0.0, 1.0 - min(1.0, abs(x) / r) ** 2))
        swell = 0.03 * math.exp(-((u - 1.34) / 0.09) ** 2) * math.exp(-((abs(x) - 0.06) / 0.09) ** 2)
        return Vector((x, -(r * sy * e + swell + (0.02 if u < 1.13 else 0.0) + lift), u * hf))
    bust = 0.024 * B.f['bust']
    cu = S('cuirass', 0.005, 0.0026)
    c1 = [FM.tube([(u * hf, chest(u), chest(u) * sy) for u in (1.03, 1.1, 1.18, 1.27, 1.35, 1.42, 1.47, 1.505)], 0.03),
          PD.ball(V(0.085, -0.085 * (sy / 0.64), 1.355), (0.2, 0.13 + bust * 2, 0.19), pair=True, blend=0.03),
          PD.limb([V(0, -chest(1.06) * sy - 0.006, 1.06), V(0, -chest(1.2) * sy - 0.03, 1.2), V(0, -chest(1.33) * sy - 0.032, 1.33), V(0, -chest(1.45) * sy - 0.008, 1.45)], [0.02, 0.022, 0.022, 0.018], blend=0.03)]
    for s in (-1.0, 1.0):               # a rolled edge round each arm, a scored line inside it
        E_ = [on_chest(s * x, u, 0.0) for x, u in ((0.15, 1.47), (0.172, 1.4), (0.19, 1.32), (0.215, 1.25))]
        c1 += [PD.limb(E_, 0.018, blend=0.004), PD.raise_(PD.limb([p + Vector((-s * 0.022, -0.004, 0.0)) for p in E_], 0.006), by=-0.004, blend=0.003)]
    c1.append(PD.limb([V(-0.135, -chest(1.44) * sy * 0.72, 1.455), V(-0.075, -chest(1.44) * sy * 0.95, 1.437), V(0, -chest(1.44) * sy - 0.008, 1.43), V(0.075, -chest(1.44) * sy * 0.95, 1.437), V(0.135, -chest(1.44) * sy * 0.72, 1.455)], (0.02, 0.022, 0.018), blend=0.003))
    c1 += FM.dents([(V(0.12, -0.17, 1.34), 0.12), (V(-0.17, -0.1, 1.4), 0.09), (V(-0.05, -0.2, 1.3), 0.07)], by=-0.01, rough=0.05, blend=0.03)
    for (x, u), (y, w) in (((-0.15, 1.42), (-0.03, 1.33)), ((0.05, 1.42), (0.16, 1.32)), ((0.09, 1.27), (0.17, 1.22))):        # hacked
        c1.append(PD.raise_(PD.limb([on_chest(x, u), on_chest((x + y) / 2, (u + w) / 2), on_chest(y, w)], [0.005, 0.012, 0.005]), by=-0.006, blend=0.004))
    pk = PD.group([FM.tube([(1.0 * hf, W + 0.012 - pinch(1.03), (W + 0.014) * sy), (1.08 * hf, chest(1.08) + 0.012, chest(1.08) * sy + 0.02), (1.17 * hf, chest(1.17) + 0.012, chest(1.17) * sy + 0.024), (1.27 * hf, chest(1.27) + 0.01, chest(1.27) * sy + 0.022)], 0.02),
                   PD.limb([V(0, -chest(1.1) * sy - 0.024, 1.02), V(0, -chest(1.2) * sy - 0.038, 1.24)], 0.02, blend=0.03),
                   PD.cut(PD.slab([(-0.5, 1.12 * hf), (-0.16, 1.13 * hf), (-0.06, 1.17 * hf), (0, 1.235 * hf), (0.06, 1.17 * hf), (0.16, 1.13 * hf), (0.5, 1.12 * hf), (0.5, 1.6), (-0.5, 1.6)], 1.2, on='xz'), blend=0.004)], blend=0.0015)
    c1.append(pk)
    x, u = (-0.115, 1.225) if n == 1 else (0.105, 1.235)        # rusted open over the ribs
    c1.append(FR.rust_hole(on_chest(x, u, -0.004), 0.1, 0.11, seed + 7, 0.1))
    for k in range(3):
        e = (u + 0.036 - 0.034 * k)
        s = 1.0 if x > 0 else -1.0
        bn.add(PD.limb([on_chest(x - s * 0.075, e - 0.01, -0.028), on_chest(x, e, -0.02), on_chest(x + s * 0.06, e + 0.016, -0.026)], [0.016, 0.018, 0.016]))
    c1 += [FM.ring(1.475 * hf, 0.118 + dnk, 0.108 + dnk, 0.05, 0.016, blend=0.006), FM.ring(1.505 * hf, 0.111 + dnk, 0.103 + dnk, 0.04, 0.013), FM.ring(1.535 * hf, 0.105 + dnk, 0.098 + dnk, 0.05, 0.012), FM.ring(1.558 * hf, 0.108 + dnk, 0.101 + dnk, 0.011, 0.014, blend=0.002),
           FM.ring(1.522 * hf, 0.114 + dnk, 0.106 + dnk, 0.009, 0.012, blend=0.002)]        # the gorget's lames
    cu.add(PD.group(c1, blend=0.005))
    ho.add(FM.tube([(1.1 * hf, W - 0.035, (W - 0.035) * sy), (1.25 * hf, C - 0.045, (C - 0.045) * sy), (1.4 * hf, C - 0.05, (C - 0.05) * sy)], 0.03))
    for a in (-122, -106, -74, -58):
        t = math.radians(a)
        riv.append(Vector(((chest(1.1) + 0.017) * math.cos(t), (chest(1.1) * sy + 0.026) * math.sin(t), 1.1 * hf)))
    riv += [on_chest(s * 0.176, u, 0.004) for s in (-1, 1) for u in (1.37, 1.29)]

    # ---------------------------------------------------------------- arms: pauldrons, rerebraces, couters, gauntlets
    ar, pd_ = S('armplate', 0.002, 0.0026), S('pauldrons', 0.003, 0.0026)
    for (a, b, c), s in arms:
        bare = n == 2 and s > 0         # this arm has come out of its iron
        u = b - a
        L = u.length
        q = q_
        up = -u.normalized() + Vector((s * 0.34, 0.0, 0.0))
        P = a + Vector((s * 0.022, 0.0, 0.004)) * q
        if not bare:
            dome, pts = FR.pauldron(q, s, 3 if s < 0 or n == 2 else 4, seed, hole=s < 0 and n == 2)
            pd_.add(PD.group(dome, blend=0.003, **FM.seat(P, up)))
            riv += [P + (A.frame(up) @ p.to_4d()).to_3d() for p in pts]
        else:                           # torn maille over a shoulder with nothing on it but its strap
            ml.add(PD.group([PD.ball((0, 0, 0), (0.19 * q, 0.2 * q, 0.17 * q)), *[PD.limb([(0.07 * q * math.cos(t), 0.07 * q * math.sin(t), 0.045 * q), (0.1 * q * math.cos(t + 0.2), 0.1 * q * math.sin(t + 0.2), -0.03 * q), (0.092 * q * math.cos(t + 0.3), 0.094 * q * math.sin(t + 0.3), -0.11 * q)], [0.016, 0.028, 0.02], blend=0.012) for t in [FR.TAU * k / 8 for k in range(8)]]],
                            blend=0.01, **FM.seat(P, up)))
            bt.add(PD.group([PD.limb([(-0.1 * q, -0.08 * q, 0.02 * q), (-0.03 * q, -0.09 * q, 0.058 * q), (0.02 * q, -0.04 * q, 0.088 * q), (0.03 * q, 0.05 * q, 0.082 * q)], (0.03, 0.03, 0.012)),
                             PD.limb([(-0.03 * q, -0.09 * q, 0.058 * q), (0.03 * q, -0.118 * q, 0.03 * q), (0.05 * q, -0.128 * q, -0.05 * q), (0.046 * q, -0.122 * q, -0.1 * q)], (0.026, 0.011, 0.02))], blend=0.002, **FM.seat(P, up)))
        ra = 0.079 + da[0]
        ar.add(PD.group([FM.tube([(0.15, ra + 0.004, ra + 0.004), (L - 0.05, 0.075 + da[1], 0.075 + da[1])], 0.018),
                         FM.ring(0.152, ra + 0.007, ra + 0.007, 0.012, 0.012, blend=0.002), FM.ring(L - 0.052, 0.078 + da[1], 0.078 + da[1], 0.012, 0.012, blend=0.002),
                         *FM.dents([((0.02, -ra, 0.2), 0.06)], by=-0.007, rough=0.05, blend=0.025)], **FM.seat(a, u)))
        ce = 0.074 + da[1]              # the couter: a cop with a wing over the crook
        bis = ((b - a).normalized() - (c - b).normalized()).normalized()
        ar.add(PD.group([PD.ball((0, 0, 0), (2 * ce + 0.012, 2 * ce + 0.012, 2 * ce + 0.012)), PD.ball((0, 0, ce * 0.72), (0.06, 0.06, 0.06), blend=0.014),
                         FM.ring(0.0, ce + 0.006, ce + 0.006, 0.013, 0.013, blend=0.003), PD.ball((-s * (ce + 0.002), -0.012, -0.004), (0.02, 0.11, 0.13), blend=0.003)], blend=0.003, **FM.seat(b, bis)))
        fo = c - b
        Lf = fo.length
        hd = fo.normalized()
        if not bare:
            ar.add(PD.group([FM.tube([(0.05, 0.074 + da[2], 0.074 + da[2]), (Lf * 0.45, 0.071 + da[2], 0.071 + da[2]), (Lf - 0.03, 0.058 + da[3], 0.056 + da[3])], 0.018),
                             FM.ring(0.052, 0.077 + da[2], 0.077 + da[2], 0.013, 0.013, blend=0.002),
                             PD.limb([(0, -0.074 - da[2], 0.07), (0, -0.06 - da[3], Lf - 0.05)], 0.012, blend=0.012)], **FM.seat(b, fo)))
        palm = Vector((-s, 0.25 * (s > 0), 0.0))
        fr = FM.hand_frame(c, fo, GRIP_UP, palm)
        if s < 0:                       # closed round nothing, its hollow where the haft of the 2D layer passes
            back = (-palm + hd * palm.dot(hd)).normalized()
            fr['at'] = tuple(c + hd * (0.06 - 0.072 * hsize) + back * 0.022 * hsize)
        if bare:                        # what was in the gauntlet
            bn.add(PD.group(FR.claw(hsize * 1.02, -1.0, 0.7, seed), blend=0.0035, **fr))
            r2, r3 = 0.04 + da[2] * 0.5, 0.034 + da[3] * 0.5
            bn.add(PD.group([PD.limb([(k * r2 * 0.5, 0.0, Lf * 0.1), (k * r2 * 0.72, 0.003 * k, Lf * 0.55), (k * r3 * 0.6, 0.0, Lf * 1.02)], [0.024, 0.019 + 0.002 * k, 0.026]) for k in (-1.0, 1.0)], blend=0.003, **FM.seat(b, fo)))
            ml.add(FR.limb_rag(b, c, 0.062 + da[2], 0.02, Lf * 0.55, seed=seed + 4))
        else:
            ar.add(PD.group(FM.gauntlet(hsize, thumb=1.0 if s < 0 else -1.0), blend=0.003, **fr))

    # ---------------------------------------------------------------- leather: the belt and its hanging end
    lt = S('leather', 0.002, 0.0024, '#4a3524')
    ub = 1.05 + 1.5 * wdef
    rx = W + 0.032 - pinch(ub)
    ry = rx * (sy + 0.13)
    lt.add(FM.ring(ub * hf, rx, ry, 0.054, 0.014), FM.ring(ub * hf + 0.021, rx + 0.002, ry + 0.002, 0.005, 0.013, blend=0.001), FM.ring(ub * hf - 0.021, rx + 0.002, ry + 0.002, 0.005, 0.013, blend=0.001))
    lt.add(PD.limb([(0.0, -ry - 0.012, ub * hf), (0.05, -ry * 0.98 - 0.022, ub * hf - 0.03), (0.062, -ry * 0.96 - 0.034, ub * hf - 0.12), (0.056, -ry * 0.96 - 0.04, ub * hf - 0.2)], [(0.04, 0.012, 0.04), (0.038, 0.012, 0.04), (0.034, 0.011, 0.03), (0.026, 0.01, 0.02)], blend=0.002))
    bk = S('buckle', 0.002, 0.002, '#75604c')
    bk.add(PD.group([PD.limb([(-0.036, 0, -0.036), (0.036, 0, -0.036), (0.036, 0, 0.036), (-0.036, 0, 0.036), (-0.036, 0, -0.036)], 0.014), PD.limb([(-0.036, -0.004, 0), (0.034, -0.008, 0)], 0.01)], at=(-0.035, -ry - 0.014, ub * hf), turn=(0, 0, -6.0), blend=0.003))
    riv += [Vector((rx * math.cos(math.radians(a)), ry * math.sin(math.radians(a)), ub * hf)) + Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.008 for a in (-160, -142, -124, -56, -38, -20)]

    # ---------------------------------------------------------------- what is left of the tabard
    cl = S('tabard', 0.004, 0.0028, '#56634c')
    rt, zt = W + 0.05 + (B.dw(1.03) + dhip) / 2, (ub - 0.015) * hf
    rty = rt * (sy + 0.15)
    cl.add(FR.sheet(0.27, (0.62 if n == 1 else 0.47) * hf, folds=3.4, per=8.0, depth=0.018, thick=0.009, seed=seed, tear=0.2 if n == 1 else 0.16, pitch=0.09, slits=0.3, bulge=0.075, flare=1.2, pinch=0.1, arc=0.03,
                    rents=((0.3, 0.62, 0.06), (0.74, 0.4, 0.08)) if n == 1 else ((0.58, 0.66, 0.07), (0.2, 0.34, 0.09)), at=(0.0, -rty + 0.004, zt)))
    sides = [(-152.0, 0.17, 0.44)] + ([(-28.0, 0.15, 0.36)] if n == 1 else [])
    for k, (a, w, ln) in enumerate(sides + [(55.0, 0.24, 0.52), (90.0, 0.26, 0.56), (125.0, 0.24, 0.5)]):
        t = math.radians(a)
        cl.add(FR.sheet(w, ln * hf, folds=2.2, depth=0.014, thick=0.009, seed=seed + 1 + k, tear=0.2, pitch=0.07, bulge=0.05, flare=1.25, arc=0.012, at=(rt * math.cos(t), rty * math.sin(t), zt), turn=(0, 0, a + 90.0)))

    parts += [ho.mesh(hose), pl.mesh(mt['plate']), dk.mesh(mt['lames']), bt.mesh(boots), bn.mesh(bone_m), ml.mesh(mt['mail']), fa_.mesh(mt['lames']), cu.mesh(mt['plate']), ar.mesh(mt['lames']), pd_.mesh(mt['plate']),
              lt.mesh(leather), bk.mesh(mt['rivet']), cl.mesh(rag)]
    rv = S('rivets', 0.0006, 0.0016, '#75604c')
    rv.add(FM.rivets(riv, 0.0125))
    parts.append(rv.mesh(mt['rivet']))

    # ---------------------------------------------------------------- the great helm, its slit lit
    H = B.head_frame(v.get('portrait') or v.get('level'))
    if head:
        plate_s, dark_s, points, glow, eyes = FR.great_helm(('sugarloaf', 'barrel')[n - 1], seed)
        hm, hd_, hr, hg = S('helm', 0.002, 0.0022), S('helm_bands', 0.0015, 0.002), S('helm_rivets', 0.0005, 0.0014, '#75604c'), S('helm_slit', 0.001, 0.002, FR.VIOLET)
        hm.add(*plate_s)
        hd_.add(*dark_s)
        hr.add(FM.rivets(points, 0.0095))
        hg.add(*glow)
        slit = hg.mesh(M.emissive('grave_slit', FR.VIOLET, 1.7))
        slit.visible_shadow = False
        bloom = M.halo('grave_eye_bloom', FR.VIOLET, 1.5, 0.6, 1.6)     # two blooms before the slit, so the violet holds at the game's sizes
        lit = [K.sphere('helm_bloom', e, 0.016, bloom, seg=16, rings=10) for e in eyes]
        for ob in lit:
            ob.visible_shadow = False
        for ob in [hm.mesh(mt['helm']), hd_.mesh(mt['lames']), hr.mesh(mt['rivet']), slit] + lit:
            ob.matrix_world = H @ ob.matrix_world
            parts.append(ob)
        parts.append(K.glow('slit_glow', H @ Vector((0.0, -0.17, 0.0)), FR.VIOLET, 0.08, radius=0.012))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
