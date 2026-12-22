"""FIGHTER: the Line-Breaker. The style anchor, modelled in Claude 3D Builds.

Brief: a broad, planted human mercenary built like a siege wedge, square to the viewer in battered half-plate over
dark maille; every layer heavy, practical, inherited from dead campaigns. The shield is the key silhouette:
large, bone-white, scraped down to dull steel and old oxblood smears. Tarnished gold only as rivets, repairs and
mismatched trim, never ornament. Bareheaded: windburned, stubborn, unimpressed by terror.

Commander: the company banner strapped to the back, one tarnished mark of rank (a gilt gorget), a founding scar, gear
repaired into biography. Veteran: assembled from dead men's armour: a foreign gilt pauldron, a mismatched greave, a
patched cuirass.

Every part is written here as 3D Builds shapes (gb/pd.py, gb/forms.py) into art/builds/fighter, one part per material.
Metres; FIG_SCALE converts to tiles. The broadsword is not modelled: it is the 2D layer art/weapons keeps, and the
right fist stands exactly where that layer's grip is.
"""
import math

from mathutils import Matrix, Vector

from gb import armor as A
from gb import body as BD
from gb import forms as FM
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6          # 1 m = 0.6 tile: a 1.85 m mercenary stands ~1.1 tiles tall
FAMILY = 'fighter'

VARIANTS = {
    'fighter_m':                    {'sex': 'male'},
    'fighter_f':                    {'sex': 'female'},
    'fighter_commander_m':          {'sex': 'male', 'commander': True},
    'fighter_commander_f':          {'sex': 'female', 'commander': True},
    'fighter_veteran_m':            {'sex': 'male', 'veteran': True},
    'fighter_veteran_f':            {'sex': 'female', 'veteran': True},
    'fighter_revenant_m':           {'sex': 'male', 'revenant': True},
    'fighter_revenant_f':           {'sex': 'female', 'revenant': True},
    'fighter_commander_revenant_m': {'sex': 'male', 'commander': True, 'revenant': True},
    'fighter_commander_revenant_f': {'sex': 'female', 'commander': True, 'revenant': True},
}


def head_frame(sex, portrait=False):
    """Where the head sits on the figure (figure space): on the neck, chin a touch up in battle, level in portraits."""
    return BD.Frame(sex).head_frame(portrait)


def add_head(fig, look, sex, portrait=False):
    """Seat a look's head (gb/looks.py) on a figure built with head=False; returns the head's root."""
    hroot, _ = LK.build_head(look, gaze=16.0 if portrait else 0.0, tag=None if look.get('anchor') else look['id'])
    hroot.matrix_basis = head_frame(sex, portrait)
    hroot.parent = fig
    return hroot


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: a soldier's own face from gb/looks.py; head=False leaves the head off."""
    sex = v.get('sex', 'male')
    rev, cmd, vet = v.get('revenant', False), v.get('commander', False), v.get('veteran', False)
    M.set_mode(revenant=rev)
    B = BD.Frame(sex)
    hf, f_ = B.hf, sex[0]
    dl = [B.d('leg', i) for i in range(5)]           # thigh, mid-thigh, knee, calf, ankle
    da = [B.d('arm', i) for i in range(4)]           # upper arm, elbow, forearm, wrist
    dhip = B.hips() - BD.Frame('male').hips()
    dhj, kin, dnk = B.d('hip'), B.f['knee_in'], B.d('neck')
    fs = B.ratio('foot', 0)
    hsize = (B.ratio('hand', 0) + B.ratio('hand', 1)) / 2
    spaul = (B.f['deltoid'] + 0.025) / (BD.Frame('male').f['deltoid'] + 0.025)
    M0 = BD.Frame('male')
    wdef = (B.hips() - float(B.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    parts = []

    def V(x, y, z):
        return Vector((x, y, z * hf))

    def S(name, blend=0.004, detail=0.0028, color='#8a8f98', **k):
        return PD.Sculpt(FAMILY, f'{name}_{f_}', blend=blend, detail=detail, color=color, **k)

    # ---------------------------------------------------------------- materials
    plate = G.steel('plate', color='#7d7f81', rust=0.38, blood=0.34, seed=1, edge=1.5, dirt=0.4)
    lame_m = G.steel('lames', color='#6c6e70', rust=0.42, blood=0.36, seed=2, edge=1.5, dirt=0.4)
    blackened = G.steel('blackened', color='#3a3b3e', rust=0.3, blood=0.2, seed=4, edge=0.8)
    iron = G.steel('iron', color='#4a4c4f', rust=0.5, blood=0.25, seed=6, edge=1.0, scratch=0.8, dirt=0.5)
    rim_m = G.steel('shield_rim', color='#9a9c9e', rust=0.25, blood=0.2, seed=26, edge=1.8, dirt=0.25)
    mail = G.maille('maille')
    brass = G.brass('brass')
    old_gilt = G.brass('old_gilt', color='#4c3b1c', tarnish=1.0, blood=0.25, seed=14, film=0.6)
    leather = G.leather('leather')
    boots = G.leather('boots', color='#2b2017', mud=2.4, seed=12)
    ox = G.cloth('oxblood', color='#541a15', blood=0.4, seed=9)
    shield_face = G.paint_over_steel('shield_face', chip=0.6, blood=0.85)
    wood = G.wood('wood')

    # ---------------------------------------------------------------- the pose: joints the plates are seated on
    legs = ((V(0.116 + dhj, 0.0, 0.97), V(0.19 + dhj - kin, -0.035, 0.52), V(0.228 + dhj - kin * 0.5, 0.0, 0.12), 1),
            (V(-0.116 - dhj, 0.0, 0.97), V(-0.184 - dhj + kin, -0.04, 0.52), V(-0.222 - dhj + kin * 0.5, 0.0, 0.12), -1))
    sh = 0.272 + B.d('shoulder')
    arm_r = (V(-sh, 0.0, 1.455), V(-sh - 0.055 * hf, -0.01 * hf, 1.17), V(-sh - 0.065 * hf, -0.12 * hf, 0.945))
    arm_l = (V(sh, 0.0, 1.455), V(sh + 0.1 * hf, 0.03 * hf, 1.2), V(sh + 0.05 * hf, -0.2 * hf, 1.105))
    arms = ((arm_r, -1), (arm_l, 1))
    brass_pts = []

    # ---------------------------------------------------------------- legs: cuisses, poleyns, greaves, sabatons
    steel_l, dark, boot = S('legplate'), S('greaves_vet' if vet else 'greaves'), S('boots', color='#2b2017')
    odd = S('greave_odd') if vet else None
    for hip, knee, ank, s in legs:
        d = knee - hip
        L = d.length
        a, b = 0.128 + dl[0], 0.1 + dl[2]
        steel_l.add(PD.group([FM.tube([(0.06, a, a), (L * 0.5, (a + b) / 2 + 0.004, (a + b) / 2 + 0.006), (L - 0.05, b, b)], 0.02),
                              FM.ring(L - 0.055, b + 0.003, b + 0.003, 0.012, 0.012, blend=0.002),
                              FM.ring(0.12, a + 0.001, a + 0.001, 0.008, 0.01, blend=0.002),
                              PD.limb([(0, -a - 0.002, 0.08), (0, -b - 0.008, L - 0.06)], (0.014, 0.014, 0.014), blend=0.012)],
                             **FM.seat(hip, d)))
        r = 0.088 + dl[2]
        kd = (ank - hip)
        steel_l.add(PD.group([PD.ball((0, -0.012, 0), (2 * r, 2 * r + 0.03, 0.15)),
                              PD.limb([(0, -r - 0.012, -0.055), (0, -r - 0.034, 0.0), (0, -r - 0.012, 0.055)], (0.016, 0.02, 0.02), blend=0.014),
                              FM.ring(-0.066, r - 0.002, r + 0.004, 0.022, 0.012, blend=0.002),
                              FM.ring(0.068, r - 0.002, r + 0.004, 0.022, 0.012, blend=0.002),
                              PD.ball((s * (r + 0.004), 0.012, 0.0), (0.024, 0.115, 0.1), blend=0.004),
                              PD.limb([(s * (r + 0.012), -0.036, 0.0), (s * (r + 0.018), 0.012, 0.0), (s * (r + 0.01), 0.06, 0.0)], 0.012, blend=0.004)],
                             blend=0.003, **FM.seat(knee, kd)))
        brass_pts += [knee + Vector((s * (r + 0.02), 0.012, 0.0)), knee + Vector((0.034, -r - 0.022, -0.045)), knee + Vector((-0.034, -r - 0.022, -0.045))]
        g = ank - knee
        Lg = g.length
        c0, c1, c2 = 0.093 + dl[2], 0.101 + dl[3], 0.077 + dl[4]
        tgt = odd if (vet and s < 0) else dark
        tgt.add(PD.group([FM.tube([(0.07, c0, c0), (Lg * 0.36, c1, c1 + 0.004), (Lg * 0.75, (c1 + c2) / 2 - 0.006, (c1 + c2) / 2 - 0.004), (Lg - 0.02, c2, c2 + 0.004)], 0.02),
                          PD.limb([(0, -c0 - 0.003, 0.08), (0, -c1 - 0.012, Lg * 0.36), (0, -c2 - 0.012, Lg - 0.03)], 0.016, blend=0.016),
                          FM.ring(0.074, c0 + 0.004, c0 + 0.004, 0.014, 0.013, blend=0.002),
                          FM.ring(Lg - 0.018, c2 + 0.004, c2 + 0.007, 0.014, 0.013, blend=0.002),
                          PD.raise_(PD.ball((0.05, -0.08, Lg * 0.45), 0.09), by=-0.005, rough=0.03, blend=0.03)],
                         **FM.seat(knee, g)))
        for t in (0.42, 0.72):          # the greave's straps
            p = knee + g * t
            boot.add(PD.group([FM.ring(0.0, c1 + 0.006 - 0.02 * (t > 0.5), c1 + 0.006 - 0.02 * (t > 0.5), 0.024, 0.01, 20, 340)], **FM.seat(p, g)))
        heel = ank + Vector((s * 0.0, 0.03, -0.075 * hf))
        ball_ = ank + Vector((s * 0.02, -0.13 * fs, -0.088 * hf))
        toe = ank + Vector((s * 0.03, -0.215 * fs, -0.094 * hf))
        boot.add(PD.limb([ank + Vector((0, 0.005, 0.03)), ank + Vector((0, 0.008, -0.03 * hf)), heel], [0.15 + 2 * dl[4], 0.15 + 2 * dl[4], 0.085], blend=0.01),
                 PD.limb([heel, ball_, toe], [(0.09 * fs, 0.09, 0.06), (0.118 * fs, 0.1, 0.055), (0.09 * fs, 0.07, 0.042)], blend=0.01))
        for k in range(4):              # sabaton lames over the instep
            u = k / 3.0
            p = ank + Vector((s * (0.006 + 0.022 * u), -0.05 * fs - 0.135 * fs * u, (-0.028 - 0.05 * u) * hf))
            dark.add(PD.group([PD.limb([(-0.056 * fs, 0, -0.035), (-0.04 * fs, 0, 0.012 - 0.012 * u), (0, -0.004, 0.028 - 0.016 * u),
                                        (0.04 * fs, 0, 0.012 - 0.012 * u), (0.056 * fs, 0, -0.035)], (0.013, 0.058 * fs, 0.013))],
                              at=p, turn=(16.0 - 6.0 * u, 0, s * 8.0), blend=0.0015))
    parts += [steel_l.mesh(plate), dark.mesh(lame_m), boot.mesh(boots)]
    if odd:
        parts.append(odd.mesh(blackened))

    # ---------------------------------------------------------------- maille: the skirt, the sleeves
    ml = S('maille', blend=0.01, detail=0.0032)
    rw = 0.206 + B.dw(1.02)
    rh = 0.232 + 1.3 * dhip
    ml.add(FM.tube([(0.7 * hf, rh + 0.01, (rh + 0.01) * 0.82), (0.78 * hf, rh, rh * 0.8), (0.9 * hf, rw + 0.014, rw * 0.8), (1.06 * hf, rw - 0.02, rw * 0.7)], 0.03))
    for k in range(18):                 # the skirt hangs in heavy folds to a dagged hem
        a = 2 * math.pi * k / 18
        ml.add(PD.limb([((rh + 0.002) * math.cos(a), (rh + 0.002) * 0.8 * math.sin(a), 0.86 * hf),
                        ((rh + 0.014) * math.cos(a), (rh + 0.014) * 0.82 * math.sin(a), (0.665 - 0.02 * (k % 3)) * hf)], [0.03, 0.044], blend=0.018))
    for (a, b, c), s in arms:
        ml.add(PD.limb([a, a * 0.5 + b * 0.5, b], [0.17 + 2 * da[0], 0.158 + 2 * da[0], 0.13 + 2 * da[1]]),
               PD.limb([b, b * 0.6 + c * 0.4, b * 0.35 + c * 0.65], [0.13 + 2 * da[1], 0.126 + 2 * da[2], 0.1 + 2 * da[3]]))
    ml.add(PD.limb([V(-0.13, 0.0, 1.5), V(0, 0.0, 1.52), V(0.13, 0.0, 1.5)], [0.12, 0.16, 0.12], blend=0.02))
    parts.append(ml.mesh(mail))

    # ---------------------------------------------------------------- faulds and tassets
    W, C = 0.206 + B.dw(1.03), 0.25 + B.dw(1.35)
    sy = 0.64 + (B.dd(1.35) - 0.64 * B.dw(1.35)) / C
    lm = S('faulds')
    r0 = W + 0.026
    r1 = W + 0.044 + 0.9 * dhip
    for k in range(3):
        z, r = (1.018 - 0.036 * k) * hf, r0 + (r1 - r0) * k / 2.0
        lm.add(PD.group([FM.ring(z, r, r * (sy + 0.1), 0.05, 0.013), FM.ring(z - 0.02, r + 0.003, (r + 0.003) * (sy + 0.1), 0.009, 0.013, blend=0.002)], blend=0.0015))
        brass_pts += [Vector((*[(r + 0.011) * q for q in (math.cos(math.radians(a)), (sy + 0.1) * math.sin(math.radians(a)))], z + 0.006)) for a in (-150, -128, -52, -30)]
    for hip, knee, _, s in legs:        # tassets: four lames a side, hung over the thighs
        d = (knee - hip).normalized()
        at = hip + Vector((s * (0.022 + 0.7 * dhip), -0.012, -0.05 * hf))
        q = 0.134 + dhip * 0.5
        sh_ = []
        for k in range(4):
            z, r = 0.03 + 0.058 * k, q + 0.005 * k
            wav = (lambda a, k=k: (0.018 if k == 3 else 0.006) * math.exp(-((a + 90 - s * 14) / 30.0) ** 2))
            sh_ += [PD.group([FM.ring(z, r, r, 0.076, 0.012, -166 + s * 14, -14 + s * 14, n=11, wave=wav),
                              FM.ring(z + 0.034, r + 0.003, r + 0.003, 0.009, 0.013, -166 + s * 14, -14 + s * 14, n=11, wave=wav, blend=0.002)], blend=0.0015)]
        lm.add(PD.group(sh_, blend=0.0015, **FM.seat(at, d)))
    parts.append(lm.mesh(lame_m))

    # ---------------------------------------------------------------- the cuirass, waisted, keeled, with its plackart
    def pinch(u):
        return 0.6 * wdef * math.exp(-((u - 1.15) / 0.05) ** 2)

    def chest(u):       # half-width at a height on the male scale
        prof = [(1.03, W), (1.1, W + 0.006), (1.18, (W + C) / 2 + 0.004), (1.27, C - 0.004), (1.35, C), (1.42, C - 0.008), (1.47, C - 0.036), (1.505, C - 0.085)]
        for (u0, r_0), (u1, r_1) in zip(prof, prof[1:]):
            if u <= u1:
                return r_0 + (r_1 - r_0) * (u - u0) / (u1 - u0) - pinch(u)
        return prof[-1][1]
    bust = 0.024 * B.f['bust']
    cu = S('cuirass', blend=0.006, detail=0.0026)
    us = (1.03, 1.1, 1.18, 1.27, 1.35, 1.42, 1.47, 1.505)
    cu.add(FM.tube([(u * hf, chest(u), chest(u) * sy) for u in us], 0.03))
    cu.add(PD.ball(V(0.085, -0.085 * (sy / 0.64), 1.355), (0.2, 0.13 + bust * 2, 0.19), pair=True, blend=0.03),       # the breast's two swells
           PD.limb([V(0, -chest(1.06) * sy - 0.006, 1.06), V(0, -chest(1.2) * sy - 0.024, 1.2), V(0, -chest(1.33) * sy - 0.026, 1.33), V(0, -chest(1.45) * sy - 0.008, 1.45)],
                   [0.02, 0.022, 0.022, 0.018], blend=0.03))
    for a0 in (-0.2, 0.2):              # flutes fanning up from the waist
        for q in (0.55, 1.0):
            cu.add(PD.raise_(PD.limb([V(a0 * q * 0.5, -0.2, 1.12), V(a0 * q * 0.85, -0.2, 1.24), V(a0 * q * 1.05, -0.2, 1.36)], [(0.007, 0.2, 0.007)] * 3),
                             by=0.0045, blend=0.008))
    cu.add(PD.group([PD.limb([V(-0.135, -chest(1.44) * sy * 0.72, 1.455), V(-0.075, -chest(1.44) * sy * 0.95, 1.437), V(0, -chest(1.44) * sy - 0.008, 1.43),
                              V(0.075, -chest(1.44) * sy * 0.95, 1.437), V(0.135, -chest(1.44) * sy * 0.72, 1.455)], (0.02, 0.022, 0.018))], blend=0.003))   # the stop-rib
    pk = PD.group([FM.tube([(1.0 * hf, W + 0.012 - pinch(1.03), (W + 0.014) * sy), (1.08 * hf, chest(1.08) + 0.012, chest(1.08) * sy + 0.02), (1.17 * hf, chest(1.17) + 0.012, chest(1.17) * sy + 0.024),
                            (1.27 * hf, chest(1.27) + 0.01, chest(1.27) * sy + 0.022)], 0.02),
                   PD.limb([V(0, -chest(1.1) * sy - 0.022, 1.02), V(0, -chest(1.2) * sy - 0.034, 1.24)], 0.02, blend=0.03),
                   PD.cut(PD.slab([(-0.5, 1.115 * hf), (-0.16, 1.125 * hf), (-0.05, 1.18 * hf), (0, 1.255 * hf), (0.05, 1.18 * hf), (0.16, 1.125 * hf), (0.5, 1.115 * hf),
                                   (0.5, 1.6), (-0.5, 1.6)], 1.2, on='xz'), blend=0.004)], blend=0.0015)
    cu.add(pk)
    cu.add(*FM.dents([(V(0.13, -0.16, 1.33), 0.11), (V(-0.12, -0.17, 1.22), 0.09), (V(-0.17, -0.1, 1.4), 0.08)], by=-0.006, rough=0.04, blend=0.03))
    cu.add(PD.raise_(PD.limb([V(-0.13, -0.17, 1.42), V(-0.05, -0.22, 1.34)], [(0.004, 0.12, 0.004)] * 2), by=-0.004, blend=0.004),
           PD.raise_(PD.limb([V(0.06, -0.2, 1.4), V(0.16, -0.14, 1.3)], [(0.004, 0.12, 0.004)] * 2), by=-0.004, blend=0.004))
    cu.add(FM.ring(1.475 * hf, 0.118 + dnk, 0.108 + dnk, 0.05, 0.016, blend=0.008), FM.ring(1.53 * hf, 0.104 + dnk, 0.098 + dnk, 0.08, 0.012), FM.ring(1.568 * hf, 0.106 + dnk, 0.1 + dnk, 0.011, 0.014, blend=0.002))
    parts.append(cu.mesh(plate))
    for a in (-118, -104, -76, -62):
        q = math.radians(a)
        brass_pts.append(Vector(((chest(1.1) + 0.017) * math.cos(q), (chest(1.1) * sy + 0.026) * math.sin(q), 1.1 * hf)))

    def on_chest(x, u, lift=0.0):
        """The cuirass's front at x and height u."""
        r = chest(u)
        e = math.sqrt(max(0.0, 1.0 - min(1.0, abs(x) / r) ** 2))
        swell = 0.03 * math.exp(-((u - 1.34) / 0.09) ** 2) * math.exp(-((abs(x) - 0.06) / 0.09) ** 2)
        plack = 0.02 if u < 1.13 else 0.0
        return Vector((x, -(r * sy * e + swell + plack + lift), u * hf))

    if vet:                             # a patch riveted over a breach, in a different steel
        pt = S('patch')
        c = on_chest(-0.12, 1.31, 0.006)
        pt.add(PD.group([PD.slab([(-0.05, -0.058), (0.046, -0.052), (0.052, 0.05), (-0.044, 0.056)], 0.014, on='xz', corner=0.012, round=0.006),
                         PD.raise_(PD.ball((0, 0, 0), 0.08), by=-0.003, rough=0.02, blend=0.01)], at=c, turn=(-4, 0, -24)))
        parts.append(pt.mesh(blackened))
        brass_pts += [c + Vector((x, y, z)) for x, y, z in ((-0.036, 0.008, -0.044), (0.034, -0.026, -0.038), (0.038, -0.026, 0.038), (-0.032, 0.008, 0.044))]

    # ---------------------------------------------------------------- arms: pauldrons, rerebraces, couters, gauntlets
    ar, gilt = S('armplate_vet' if vet else 'armplate', detail=0.0026), S('gilt_vet' if vet else 'gilt_cmd', color='#6b5426')
    for (a, b, c), s in arms:
        u = b - a
        L = u.length
        q = spaul
        tgt = gilt if (vet and s < 0) else ar
        up = -u.normalized() + Vector((s * 0.34, 0.0, 0.0))
        P = a + Vector((s * 0.022, 0.0, 0.004)) * q
        dome = [PD.ball((0, 0, 0.0), (0.25 * q, 0.262 * q, 0.172 * q)),
                PD.ball((-s * 0.052 * q, -0.082 * q, -0.012 * q), (0.17 * q, 0.13 * q, 0.17 * q), blend=0.03),     # the wings: over the
                PD.ball((-s * 0.052 * q, 0.082 * q, -0.012 * q), (0.17 * q, 0.13 * q, 0.17 * q), blend=0.03),      # breast, and behind
                PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.2, on='xy', at=(0, 0, -0.118 * q)), blend=0.002),
                FM.ring(-0.02 * q, 0.131 * q, 0.131 * q, 0.013, 0.014, blend=0.003),
                PD.limb([(0, -0.132 * q, 0.012 * q), (0, -0.08 * q, 0.072 * q), (0, 0.0, 0.092 * q), (0, 0.09 * q, 0.066 * q)], 0.014, blend=0.014)]
        for k in range(3):
            z, r = (-0.052 - 0.044 * k) * q, (0.128 - 0.008 * k) * q
            dome.append(PD.group([FM.ring(z, r, r, 0.056 * q, 0.013), FM.ring(z - 0.022 * q, r + 0.003, r + 0.003, 0.009, 0.013, blend=0.002)], blend=0.0015))
        dome.append(PD.raise_(PD.ball((s * 0.06 * q, -0.09 * q, 0.05 * q), 0.09 * q), by=-0.004, rough=0.05, blend=0.04))
        if s > 0 or vet:                # the haute-piece: a guard standing up against a blow at the neck
            dome.append(PD.limb([(-s * 0.055 * q, -0.1 * q, 0.056 * q), (-s * 0.084 * q, -0.038 * q, 0.1 * q), (-s * 0.086 * q, 0.03 * q, 0.104 * q), (-s * 0.06 * q, 0.09 * q, 0.066 * q)],
                                (0.014, 0.03, 0.062), blend=0.006))
        tgt.add(PD.group(dome, blend=0.003, **FM.seat(P, up)))
        for ang in (-140, -90, -40):
            t = math.radians(ang)
            loc = Vector((0.137 * q * math.cos(t), 0.137 * q * math.sin(t), 0.004 * q))
            brass_pts.append(P + (A.frame(up) @ loc.to_4d()).to_3d())
        ra = 0.079 + da[0]
        ar.add(PD.group([FM.tube([(0.16, ra + 0.004, ra + 0.004), (L - 0.05, 0.075 + da[1], 0.075 + da[1])], 0.018),
                         FM.ring(L - 0.052, 0.077 + da[1], 0.077 + da[1], 0.012, 0.012, blend=0.002)], **FM.seat(a, u)))
        ce = 0.074 + da[1]              # the couter: a cop with a wing over the crook
        bis = ((b - a).normalized() - (c - b).normalized()).normalized()
        ar.add(PD.group([PD.ball((0, 0, 0), (2 * ce + 0.012, 2 * ce + 0.012, 2 * ce + 0.012)),
                         PD.ball((0, 0, ce * 0.72), (0.06, 0.06, 0.055), blend=0.014),
                         FM.ring(0.0, ce + 0.006, ce + 0.006, 0.013, 0.013, blend=0.003),
                         PD.ball((-s * (ce + 0.002), -0.012, -0.004), (0.02, 0.1, 0.12), blend=0.003)], blend=0.003, **FM.seat(b, bis)))
        fa = c - b
        Lf = fa.length
        ar.add(PD.group([FM.tube([(0.05, 0.074 + da[2], 0.074 + da[2]), (Lf * 0.45, 0.071 + da[2], 0.071 + da[2]), (Lf - 0.03, 0.058 + da[3], 0.056 + da[3])], 0.018),
                         FM.ring(0.052, 0.077 + da[2], 0.077 + da[2], 0.013, 0.013, blend=0.002)], **FM.seat(b, fa)))
        grip = Vector((-0.28, -0.35, -0.9)) if s < 0 else Vector((1.0, 0.1, 0.0))
        palm = fa.normalized().cross(grip) * (1.0 if s < 0 else 1.0)
        if palm.dot(Vector((-s, 0, 0))) < 0:
            palm = -palm
        ar.add(PD.group(FM.gauntlet(hsize, thumb=-1.0 if s < 0 else 1.0), blend=0.003, **FM.hand_frame(c, fa, grip, palm)))
    if vet:                             # somebody else's gilt, a worn lion mask at its crown
        at = arm_r[0] + Vector((-0.085, -0.09, 0.07)) * spaul
        gilt.add(PD.group([PD.ball((0, 0, 0), (0.08, 0.06, 0.084)), PD.ball((0, -0.028, -0.014), (0.042, 0.036, 0.034), blend=0.006), PD.ball((0.03, 0, 0.034), 0.026, pair=True),
                           PD.cut(PD.ball((0.015, -0.032, 0.012), 0.012)), PD.cut(PD.ball((-0.015, -0.032, 0.012), 0.012)), PD.cut(PD.limb([(-0.013, -0.046, -0.026), (0.013, -0.046, -0.026)], 0.008))],
                          at=at, turn=(-28, 0, -38), blend=0.006))
    if cmd:                             # one tarnished mark of rank: a gilt gorget, the company's roundel at its centre
        gilt.add(PD.group([PD.limb([on_chest(x, u, 0.012) for x, u in ((-0.125, 1.462), (-0.09, 1.428), (-0.045, 1.405), (0, 1.398), (0.045, 1.405), (0.09, 1.428), (0.125, 1.462))],
                                   [(0.02, 0.014, 0.034), (0.02, 0.014, 0.05), (0.02, 0.014, 0.06), (0.02, 0.014, 0.066), (0.02, 0.014, 0.06), (0.02, 0.014, 0.05), (0.02, 0.014, 0.034)]),
                           PD.ball(on_chest(0, 1.4, 0.02), (0.056, 0.024, 0.056), blend=0.002),
                           PD.cut(PD.ball(on_chest(0, 1.4, 0.036), (0.034, 0.014, 0.034)))], blend=0.003))
    parts.append(ar.mesh(plate))
    if vet or cmd:
        parts.append(gilt.mesh(old_gilt))

    # ---------------------------------------------------------------- leather: belts, baldric, pouches
    lt = S('leather_cmd' if cmd else 'leather', detail=0.0024, color='#4a3524')
    ub = 1.052 + 1.5 * wdef
    rx = W + 0.03 - pinch(ub)
    lt.add(FM.ring(ub * hf, rx, rx * (sy + 0.13), 0.054, 0.014), FM.ring(ub * hf + 0.021, rx + 0.002, (rx + 0.002) * (sy + 0.13), 0.005, 0.013, blend=0.001), FM.ring(ub * hf - 0.021, rx + 0.002, (rx + 0.002) * (sy + 0.13), 0.005, 0.013, blend=0.001))
    lt.add(PD.limb([(0.03, -rx * (sy + 0.13) - 0.012, ub * hf), (0.085, -rx * (sy + 0.13) * 0.97 - 0.02, ub * hf - 0.03), (0.1, -rx * (sy + 0.13) * 0.94 - 0.022, ub * hf - 0.15)],
                   [(0.04, 0.012, 0.04), (0.038, 0.012, 0.04), (0.032, 0.011, 0.03)], blend=0.002))
    if not cmd:
        r2 = W + 0.052 + 1.1 * dhip
        lt.add(FM.ring(0.985 * hf, r2, r2 * (sy + 0.15), 0.042, 0.012, wave=lambda a: 0.035 * math.cos(math.radians(a)) * hf))
        for ang, zz in ((-156.0, 0.915), (-26.0, 0.975)):
            q = math.radians(ang)
            lt.add(FM.pouch(((r2 + 0.026) * math.cos(q), (r2 * (sy + 0.15) + 0.026) * math.sin(q), zz * hf), ang + 90.0, blend=0.002))
    bal = [on_chest(x, u, 0.009) for x, u in ((-0.15, 1.455), (-0.1, 1.39), (-0.04, 1.31), (0.03, 1.22), (0.1, 1.145), (0.165, 1.085))]
    lt.add(FM.strap(bal, 0.05, 0.013, 'xz', blend=0.001))
    brass_pts += [p + Vector((0, -0.009, 0)) for p in bal[1:5]]
    if cmd:                             # the banner harness crosses the baldric
        har = [on_chest(-x, u, 0.014) for x, u in ((-0.15, 1.455), (-0.1, 1.39), (-0.04, 1.31), (0.03, 1.22), (0.1, 1.145), (0.165, 1.085))]
        lt.add(FM.strap(har, 0.046, 0.013, 'xz', blend=0.001))
    parts.append(lt.mesh(leather))

    # ---------------------------------------------------------------- cloth: the torn oxblood tabard, the scarf
    cl = S('cloth_cmd' if cmd else 'cloth', detail=0.0028, color='#5a1a16')
    tat = 0.16 if cmd else 0.34
    rt = W + 0.05 + (B.dw(1.03) + dhip) / 2
    ry = rt * (sy + 0.15)
    zt = (ub - 0.02) * hf
    cl.add(FM.cloth(0.31, 0.66 * hf, folds=3, depth=0.015, tatter=tat, bulge=0.075, flare=1.28, seed=seed, rips=1 if cmd else 2, arc=0.03, at=(0, -ry + 0.006, zt)))
    for sgn, sd in ((-1, 1), (1, 2)):
        q = math.radians(-90 + sgn * 62)
        cl.add(FM.cloth(0.19, 0.52 * hf, folds=2, depth=0.013, tatter=tat, bulge=0.06, flare=1.3, seed=seed + sd, rips=0, arc=0.015,
                        at=(rt * math.cos(q), ry * math.sin(q), zt), turn=(0, 0, sgn * 56)))
    cl.add(*FM.wrap(V(0.0, -0.006, 1.525), 0.13 + dnk, 0.118 + dnk, 0.05, turns=3, rise=0.026, seed=seed))
    if not cmd:                         # the scarf's knot and its loose end over the breastplate
        k0 = on_chest(0.05, 1.45, 0.012)
        cl.add(FM.cloth(0.085, 0.27 * hf, folds=2, depth=0.008, thick=0.011, tatter=0.3, bulge=0.03, flare=1.35, seed=seed + 5, rips=0, at=k0 + Vector((0.0, 0.0, 0.03)), turn=(3, 0, 6)),
               PD.limb([k0 + Vector((-0.03, -0.012, 0.024)), k0 + Vector((0.005, -0.03, 0.012)), k0 + Vector((0.036, -0.014, 0.022))], [0.03, 0.04, 0.03], blend=0.008))
    parts.append(cl.mesh(ox))

    # ---------------------------------------------------------------- the great shield (left arm)
    if v.get('armed', True):
        w, h, cv = 0.6, 1.04, 0.9
        grip = Vector((0.305 + (sh - 0.272) + 0.05 * (hf - 1.0), -0.305 + 0.2 * (1.0 - hf), 0.87 * hf + 0.235 * (hf - 1.0)))
        sm = (Matrix.Translation(grip) @ Matrix.Rotation(math.radians(27), 4, 'Z') @ Matrix.Rotation(math.radians(-5), 4, 'X'))
        face = PD.Sculpt(FAMILY, 'shield_face', blend=0.001, detail=0.0028, color='#c9c2ae')
        face.add(*FM.heater(w, h, cv, planks=9, seed=3))
        for x0, z0, x1, z1, dp in ((-0.2, 0.3, 0.02, 0.12, 6), (0.1, 0.36, 0.24, 0.2, 5), (-0.22, -0.02, -0.08, -0.12, 6), (0.05, -0.08, 0.2, 0.02, 5), (-0.1, -0.24, 0.07, -0.3, 5), (0.12, -0.16, 0.05, -0.3, 4)):
            face.add(PD.raise_(PD.limb([(x0, cv * x0 * x0 - 0.012, z0), (x1, cv * x1 * x1 - 0.012, z1)], [(0.005, 0.03, 0.005), (0.009, 0.03, 0.009)]), by=-dp / 1000, blend=0.005))
        face.add(PD.cut(PD.limb([(0.2, 0.03, 0.56), (0.165, 0.02, 0.44)], [(0.05, 0.12, 0.05), (0.004, 0.12, 0.004)])),      # hacked edges
                 PD.cut(PD.limb([(-0.33, 0.09, 0.1), (-0.255, 0.05, 0.07)], [(0.05, 0.12, 0.05), (0.004, 0.12, 0.004)])))
        ir = PD.Sculpt(FAMILY, 'shield_iron', blend=0.002, detail=0.0026, color='#2c2d2f')
        zc = h * 0.5 - 0.36 * h
        lip = 0.018
        ir.add(PD.limb([(0, -lip, h * 0.5 - 0.012), (0, -lip, zc), (0, -lip, -h * 0.5 + 0.06)], [(0.062, 0.013, 0.02), (0.062, 0.013, 0.02), (0.03, 0.013, 0.02)]),
               PD.limb([(x, cv * x * x - lip + 0.002, zc) for x in (-0.27, -0.2, -0.1, 0, 0.1, 0.2, 0.27)], (0.02, 0.014, 0.062)))
        rim = PD.Sculpt(FAMILY, 'shield_rim', blend=0.003, detail=0.0026, color='#6b6e72')
        rim.add(PD.limb([(x, y - 0.002, z) for x, y, z in FM.heater_outline(w, h, cv, 0.006)], 0.032),
                PD.raise_(PD.ball((-0.28, 0.06, 0.12), 0.1), by=-0.008, rough=0.02, blend=0.02), PD.raise_(PD.ball((0.18, 0.0, 0.5), 0.09), by=-0.008, rough=0.02, blend=0.02))
        bs = PD.Sculpt(FAMILY, 'shield_boss', blend=0.004, detail=0.002)
        bs.add(PD.ball((0, -0.026, zc), (0.17, 0.03, 0.17)), PD.ball((0, -0.034, zc), (0.118, 0.085, 0.118), blend=0.006), PD.ball((0, -0.078, zc), (0.03, 0.022, 0.03), blend=0.004),
               PD.raise_(PD.ball((0.025, -0.07, zc + 0.02), 0.05), by=-0.003, rough=0.03, blend=0.02))
        nl = PD.Sculpt(FAMILY, 'shield_nails', blend=0.0005, detail=0.0016, color='#6b5426')
        nails = [(0.0, -lip - 0.008, z) for z in (0.47, 0.38, 0.29, 0.02, -0.08, -0.18, -0.28, -0.37)] + [(x, cv * x * x - lip - 0.006, zc) for x in (-0.24, -0.17, -0.11, 0.11, 0.17, 0.24)]
        nails += [(math.cos(t) * 0.073, -0.042, zc + math.sin(t) * 0.073) for t in [math.pi * (k + 0.5) / 4 for k in range(8)]]
        nails += [(x * 0.985, y - 0.018, z) for x, y, z in FM.heater_outline(w, h, cv, 0.008)[2::4]]
        nl.add(FM.rivets(nails, 0.0145))
        bg = PD.Sculpt(FAMILY, 'shield_bossring', blend=0.002, detail=0.002, color='#6b5426')
        bg.add(PD.limb([(0.086 * math.cos(t), -0.034, zc + 0.086 * math.sin(t)) for t in [2 * math.pi * k / 16 for k in range(17)]], (0.02, 0.018, 0.02)))
        sroot = K.root('shield_root')
        K.parent([face.mesh(shield_face), ir.mesh(iron), rim.mesh(rim_m), bs.mesh(plate), bg.mesh(brass), nl.mesh(brass)], sroot)
        sroot.matrix_world = sm
        parts.append(sroot)

    # ---------------------------------------------------------------- the Commander's banner, strapped to the back
    if cmd:
        yb = B.dd(1.3, 'back')
        pole = S('banner_pole', color='#3b2c1e')
        pole.add(PD.limb([V(0.02, 0.19 + yb, 0.95), V(0.02, 0.215 + yb, 1.6), V(0.02, 0.236 + yb, 2.3)], [0.038, 0.036, 0.031]),
                 PD.limb([V(-0.3, 0.232 + yb, 2.2), V(0.02, 0.228 + yb, 2.205), V(0.34, 0.232 + yb, 2.195)], [0.024, 0.028, 0.024], blend=0.004))
        parts.append(pole.mesh(wood))
        tip = S('banner_finial', color='#6b5426')      # a plain turned ball: the staff carries no blade
        tip.add(PD.ball(V(0.02, 0.236 + yb, 2.325), 0.056), FM.ring((2.3) * hf, 0.02, 0.02, 0.014, 0.012, at=(0.02, 0.236 + yb, 0)))
        parts.append(tip.mesh(brass))
        cz = (2.19 - 0.29) * hf
        flag_m = G.cloth('banner', color='#551714', blood=0.25, mud=0.0, seed=23, device=(0.02, cz, 0.12, '#b39a62'))
        fl = S('banner', color='#551714')
        fl.add(FM.cloth(0.6, 0.64 * hf, folds=5, depth=0.016, thick=0.011, tatter=0.3, bulge=-0.02, flare=1.02, seed=seed + 12, rips=2, at=V(0.02, 0.222 + yb, 2.2)))
        parts.append(fl.mesh(flag_m))

    # ---------------------------------------------------------------- brass: every rivet and the belt's buckle
    br = S('brass' + ('_cmd' if cmd else '_vet' if vet else ''), blend=0.0006, detail=0.0016, color='#6b5426')
    br.add(FM.rivets(brass_pts, 0.0125))
    yb_ = -rx * (sy + 0.13) - 0.008
    br.add(PD.group([PD.slab([(-0.036, -0.036), (0.036, -0.036), (0.036, 0.036), (-0.036, 0.036)], 0.014, on='xz', corner=0.01, round=0.006),
                     PD.cut(PD.slab([(-0.022, -0.022), (0.022, -0.022), (0.022, 0.022), (-0.022, 0.022)], 0.05, on='xz', corner=0.004)),
                     PD.limb([(-0.03, -0.006, 0), (0.03, -0.006, 0)], 0.008)], at=(-0.004, yb_, ub * hf)))
    parts.append(br.mesh(brass))

    # ---------------------------------------------------------------- the head
    if head:
        if look is None:
            look = dict(LK.anchor(sex, commander=cmd, veteran=vet), seed=seed)
        hroot, _ = LK.build_head(look, gaze=16.0 if v.get('portrait') else 0.0, tag=None if look.get('anchor') else look['id'])
        hroot.matrix_world = B.head_frame(v.get('portrait') or v.get('level'))
        parts.append(hroot)
    if rev:                             # blight light spilling from the eyes onto the face
        parts.append(K.glow('face_glow', V(0.0, -0.117, 1.727), '#b98cf0', 0.18, radius=0.012))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
