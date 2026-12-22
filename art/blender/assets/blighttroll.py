"""BLIGHT-TROLL. Wave 2, asset #19 (step 7 of the enemy plan): the Warhost's brute, 34 HP of it.

Brief (in the Line-Breaker's register): something the Blight grew out of a corpse and kept growing. Hunched from the
small of the back under a hump of shoulder, wider than two men, its arms hanging to the ground and ending in hands
like shovels, its head small and sunk between the shoulders; a hide the green of a drowned corpse, livid and split;
violet Blight crystals burst through the back in clusters, lighting the hump; a hide kilt on a rope; a greataxe of
black corroded iron held upright in one fist. At 26 px a Troll is its size (it fills the sprite's canvas, over its
neighbours' tiles), the crystals on its back and the axe.

Modelled in Claude 3D Builds, one part per material, in art/builds/blighttroll, on the brute anchor (gb/beast.py:
brute(), a third end on the body dial), posed with the company's Frame (hunch, reach) and beast.ik (short legs bent
under it), in corpse mode, with a head from the enemy pool, shaved, its eyes two violet points. The greataxe is not
modelled: it is the 2D layer art/weapons keeps, and the right fist closes on nothing where that layer's haft runs.
One form, two seeds. No revenant flag: no violet back-light.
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

FAMILY = 'blighttroll'
SCALE = 0.75            # tiles per metre of the brute: as large as the house canvas holds (a man's is 0.6)
FOOT = 1.5
SHIFT = -0.05           # (tiles) its mass a little to the left, so its long shadow stays inside the canvas
HIP = 0.50              # the hips' height (m): short legs, bent
HEAD_AT = (0.0, -0.02, 1.63)

VARIANTS = {'foe_blighttroll_1': dict(n=1), 'foe_blighttroll_2': dict(n=2)}

GRIP_DIR = (0.10, 0.18, 0.97)       # how the thing the right fist closes on stands (a 2D picture, laid over the render)
SEEDS = {1: dict(bend=34.0, stride=0.10, turn=-5.0, hide='#5f7048'),
         2: dict(bend=38.0, stride=-0.08, turn=5.0, hide='#566a4c')}
# the crystals: (angle round the back, height on the upright body, length, radius, lesser ones round its foot)
CRYSTALS = [(92.0, 1.37, 0.36, 0.06, 3), (60.0, 1.42, 0.27, 0.048, 2), (122.0, 1.41, 0.3, 0.05, 2),
            (78.0, 1.22, 0.22, 0.04, 2), (110.0, 1.17, 0.18, 0.036, 1), (36.0, 1.34, 0.16, 0.03, 1),
            (146.0, 1.3, 0.15, 0.03, 1)]


def pose(n=1):
    """Hunched under its own back, the knees bent out over wide feet; the left arm hanging to the ground, the right
    fist round the greataxe's haft, the axe upright beside it."""
    sd = SEEDS[n]
    fr = BD.Frame(BE.brute())
    fr.sex = 'male'
    J = fr.joints
    for s in 'lr':          # arms that reach the ground
        sh, el, wr = J['sh_' + s], J['el_' + s], J['wr_' + s]
        el2 = sh + (el - sh) * 1.3
        J['el_' + s], J['wr_' + s] = el2.astype(np.float32), (el2 + (wr - el) * 1.4).astype(np.float32)
    fr.hunch(bend=sd['bend'], pivot=1.0, drop=0.965 - HIP)
    for s, side, st in ((1.0, 'l', sd['stride']), (-1.0, 'r', 0.0)):
        hp = J['hp_' + side]
        an = np.array((s * 0.28, hp[1] + 0.03 - st, 0.085 * FOOT), np.float32)
        J['kn_' + side], J['an_' + side] = BE.ik(hp, an, 0.27, 0.25, (s * 0.55, -1.0, 0.0))
    sh_l, sh_r = J['sh_l'], J['sh_r']
    fr.reach('l', (sh_l[0] + 0.0, sh_l[1] - 0.12, 0.36), pole=(0.7, 0.6, -0.2))
    ax = np.array(GRIP_DIR, np.float32) / np.linalg.norm(GRIP_DIR)
    fr.reach('r', (sh_r[0] + 0.03, sh_r[1] - 0.1, 0.5), pole=(-0.8, 0.5, -0.2), grip=ax)
    return fr


def _spine(fr):
    bend, pv, drop = fr.spine
    return (Matrix.Translation(Vector((pv[0], pv[1], pv[2] - drop))) @ Matrix.Rotation(math.radians(bend), 4, 'X')
            @ Matrix.Translation(-Vector(pv)))


def flesh_of(fr, H, arms=True):
    """The brute's masses in its pose (arms=False: what a kilt hangs on): the gut, the barrel of the chest, the hump, arms like thighs, short bent legs."""
    J, f = fr.joints, fr.f
    bend = fr.spine[0]
    B = FB.Flesh(0.04)

    def U(x, y, u):
        return tuple(fr.from_upper(np.array((x, y, u), np.float32)))
    B.ball((0, 0.02, HIP + 0.02), (0.46, 0.3, 0.26))
    B.ball(U(0, -0.045, 1.08), (0.51, 0.42, 0.36), turn=(bend * 0.6, 0, 0))
    B.ball(U(0, -0.12, 1.02), (0.42, 0.26, 0.2), turn=(bend * 0.4, 0, 0), blend=0.03)                      # the gut, slung over the rope
    B.ball(U(0, 0.01, 1.28), (0.63, 0.4, 0.46), turn=(bend, 0, 0))
    B.ball(U(0, 0.095, 1.4), (0.62, 0.3, 0.4), turn=(bend, 0, 0), blend=0.05)                               # the hump
    neck = np.array(H @ Vector((0, 0.03, -0.08)), np.float32)
    for s in (1.0, -1.0):
        B.ball(U(s * 0.2, 0.09, 1.36), (0.26, 0.22, 0.36), turn=(bend, 0, s * -12.0), blend=0.03)           # the great muscles of the back
        B.limb([U(s * 0.34, 0.03, 1.47), U(s * 0.19, 0.055, 1.545), tuple(neck + FB._v(s * 0.045, 0.03, 0.02))], [0.17, 0.19, 0.11], blend=0.05)      # traps
        B.ball(U(s * 0.155, -0.125, 1.35), (0.31, 0.15, 0.24), turn=(bend - 6, 0, s * 14.0), blend=0.028)   # the slab of the breast
        B.limb([U(s * 0.3, 0.04, 1.38), U(s * 0.26, 0.05, 1.24), U(s * 0.21, 0.04, 1.1)], [0.17, 0.17, 0.12], blend=0.04)
    B.limb([U(0, 0.0, 1.5), tuple(neck)], [0.25, 0.16], blend=0.05)
    for side, s in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = (np.asarray(J[k + side]) for k in ('hp_', 'kn_', 'an_'))
        B.limb([hp, (hp + kn) / 2 + FB._v(0, -0.01, 0.01), kn], [0.29, 0.262, 0.19], blend=0.04)
        B.limb([kn, kn + (an - kn) * 0.4 + FB._v(0, 0.018, 0), an], [0.18, 0.2, 0.128], blend=0.025)
        if not arms:
            continue
        sh, el, wr = (np.asarray(J[k + side]) for k in ('sh_', 'el_', 'wr_'))
        ua, fa = el - sh, wr - el
        ha = FB.unit(fa)
        out = FB.unit(FB._v(s, 0, 0) - ha * float(ha[0] * s))
        B.ball(tuple(sh + FB._v(s * 0.02, 0, 0.012)), (0.25, 0.27, 0.27), blend=0.035)
        B.limb([sh, sh + ua * 0.5, el], [0.215, 0.2, 0.158], blend=0.03)
        B.ball(tuple(sh + ua * 0.52 + FB._v(-s * 0.012, -0.055, 0)), (0.14, 0.13, 0.21), blend=0.022)       # biceps
        B.ball(tuple(sh + ua * 0.45 + FB._v(s * 0.02, 0.055, 0)), (0.15, 0.14, 0.24), blend=0.024)          # triceps
        B.limb([el, el + fa * 0.26 + out * 0.012, el + fa * 0.6, wr], [0.168, 0.212, 0.168, 0.126], blend=0.026)
    return B


def great_hand(size, thumb, curl=1.0):
    """The left hand, hanging: a palm like a shovel, four thick jointed fingers half closed, a thumb; and its nails.
    In forms.hand_frame's axes (palm toward -Y)."""
    k = size
    fl = [PD.ball((0, 0.004 * k, 0.052 * k), (0.098 * k, 0.046 * k, 0.108 * k)), PD.limb([(0, 0, -0.02 * k), (0, 0, 0.03 * k)], [(0.068 * k, 0.056 * k, 0.03 * k), (0.082 * k, 0.05 * k, 0.03 * k)]),
          PD.ball((0.03 * k * thumb, -0.018 * k, 0.03 * k), (0.045 * k, 0.034 * k, 0.06 * k))]
    nl = []
    for i, (x, L, sp, cu) in enumerate(((-0.038, 0.064, -0.5, 1.15), (-0.0135, 0.08, -0.17, 0.9), (0.0125, 0.084, 0.13, 1.0), (0.037, 0.074, 0.42, 0.8))):
        x, sp, cu = x * thumb, sp * thumb, cu * curl
        p = [np.array((x, 0.007, 0.084)), np.array((x + sp * L * 0.5, 0.006 * cu, 0.084 + L * 0.52)), np.array((x + sp * L * 0.86, -0.016 * cu, 0.084 + L * 0.94)), np.array((x + sp * L * 1.02, -0.044 * cu, 0.084 + L * 1.12))]
        fl += [PD.limb([tuple(p[0] * k), tuple((p[0] * 0.5 + p[1] * 0.5 + (0, 0.002, 0)) * k), tuple(p[1] * k)], [0.0275 * k, 0.0235 * k, 0.0265 * k], blend=0.004),
               PD.limb([tuple(p[1] * k), tuple((p[1] * 0.5 + p[2] * 0.5 + (0, 0.002, 0)) * k), tuple(p[2] * k)], [0.0265 * k, 0.0215 * k, 0.0245 * k], blend=0.003),
               PD.limb([tuple(p[2] * k), tuple(p[3] * k)], [0.0235 * k, 0.0175 * k], blend=0.003)]
        fl += [PD.ball(tuple((p[0] + (0, 0.009, 0.0)) * k), (0.029 * k, 0.026 * k, 0.03 * k), blend=0.007), PD.ball(tuple((p[1] + (0, 0.0055, 0.0)) * k), 0.0265 * k, blend=0.005), PD.ball(tuple((p[2] + (0, 0.004, 0.0)) * k), 0.0235 * k, blend=0.005)]
        fl += [PD.raise_(PD.limb([tuple((p[j] + (dx, 0.0165, o_)) * k) for dx in (-0.01, 0.0, 0.01)], 0.005 * k), by=-0.003 * k, blend=0.004) for j in (1, 2) for o_ in (-0.004, 0.005)]
        fl.append(PD.limb([tuple((p[0] + (0, 0.013, -0.004)) * k), tuple((np.array((x * 0.5, 0.027, 0.03))) * k)], [0.012 * k, 0.007 * k], blend=0.008))       # the cord to each knuckle
        d = FB.unit(p[3] - p[2])
        nl.append(PD.limb([tuple((p[3] + (0, 0.005, 0.002)) * k), tuple((p[3] + d * 0.015 + (0, 0.004, 0.002)) * k), tuple((p[3] + d * 0.032 + (0, -0.001, 0.0)) * k)], [0.0165 * k, 0.013 * k, 0.005 * k]))
    t = [np.array((0.034 * thumb, -0.006, 0.02)), np.array((0.066 * thumb, -0.014, 0.046)), np.array((0.08 * thumb, -0.036, 0.08))]
    fl.append(PD.limb([tuple(q * k) for q in t], [0.036 * k, 0.03 * k, 0.022 * k], blend=0.006))
    nl.append(PD.limb([tuple((t[2] + (0.004 * thumb, 0.0, 0.006)) * k), tuple((t[2] + (0.006 * thumb, -0.005, 0.02)) * k)], [0.015 * k, 0.007 * k]))
    return fl, nl


def great_foot(an, s, size):
    """A broad bare foot turned out a little: heel, instep, five splayed toes with thick nails, the sole's edge."""
    k = size
    fl = [PD.ball((0, 0.028 * k, -0.045 * k), (0.078 * k, 0.09 * k, 0.082 * k)), PD.limb([(0, 0.005 * k, 0.0), (0, -0.05 * k, -0.036 * k), (s * 0.004 * k, -0.115 * k, -0.058 * k)], [(0.075 * k, 0.08 * k, 0.07 * k), (0.092 * k, 0.07 * k, 0.07 * k), (0.108 * k, 0.06 * k, 0.05 * k)]),
          PD.ball((s * 0.036 * k, 0.012 * k, -0.004 * k), (0.03 * k, 0.034 * k, 0.034 * k), blend=0.01), PD.ball((-s * 0.036 * k, 0.006 * k, 0.002 * k), (0.03 * k, 0.034 * k, 0.034 * k), blend=0.01)]
    nl = []
    for i, x in enumerate((-0.042, -0.017, 0.004, 0.024, 0.043)):        # the great toe inside
        d, L = (0.036, 0.17) if i == 0 else (0.027 - 0.0015 * i, 0.172 - 0.0075 * i)
        X = s * x
        fl.append(PD.limb([(X * 0.8 * k, -0.105 * k, -0.056 * k), (X * k, -(L - 0.02) * k, -0.05 * k), (X * 1.12 * k, -L * k, -0.066 * k)], [d * k, d * k, d * 0.92 * k], blend=0.004))
        nl.append(PD.limb([(X * 1.1 * k, -(L + 0.002) * k, -0.055 * k), (X * 1.14 * k, -(L + 0.014) * k, -0.063 * k), (X * 1.15 * k, -(L + 0.019) * k, -0.074 * k)], [(d * 0.62 * k, 0.013 * k, 0.011 * k), (d * 0.6 * k, 0.012 * k, 0.012 * k), (d * 0.45 * k, 0.008 * k, 0.008 * k)]))
    for j in range(3):
        fl.append(PD.raise_(PD.limb([(-0.035 * k, -(0.06 + 0.018 * j) * k, -0.02 * k), (0, -(0.066 + 0.018 * j) * k, -0.012 * k), (0.035 * k, -(0.06 + 0.018 * j) * k, -0.02 * k)], [(0.03 * k, 0.005 * k, 0.05 * k)] * 3), by=-0.003, blend=0.006))
    o = dict(at=tuple(an), turn=(0, 0, s * 12.0))
    return PD.group(fl, blend=0.012, **o), PD.group(nl, blend=0.001, **o)


def shard(base, axis, length, r, rnd):
    """One Blight crystal: a six-sided prism of uneven faces cut to an off-centre point."""
    sides = 6
    tw = rnd.uniform(0, 1.0)
    rad = [r * rnd.uniform(0.74, 0.98) for _ in range(sides)]
    hexa = [(rad[i] * math.cos(tw + 2 * math.pi * i / sides), rad[i] * math.sin(tw + 2 * math.pi * i / sides)) for i in range(sides)]
    z0, z1, zt = -0.3 * length, 0.7 * length, length
    out = [PD.slab(hexa, zt - z0, on='xy', at=(0, 0, (zt + z0) / 2))]
    tip = (r * rnd.uniform(-0.2, 0.2), r * rnd.uniform(-0.2, 0.2), zt)
    for i in range(sides):
        a, b = hexa[i], hexa[(i + 1) % sides]
        z = z1 + length * rnd.uniform(-0.05, 0.05)
        A_, B_ = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
        nrm = (B_ - A_).cross(Vector(tip) - A_).normalized()
        if nrm.z < 0:
            nrm = -nrm
        c = (A_ + B_ + Vector(tip)) / 3 + nrm * (2.0 * r)
        e = Matrix.Identity(3)
        e = nrm.to_track_quat('Z', 'Y').to_euler('XYZ')
        w = length
        out.append(PD.cut(PD.slab([(-w, -w), (w, -w), (w, w), (-w, w)], 4.0 * r, on='xy', at=tuple(c), turn=tuple(math.degrees(q) for q in e))))
    e = Vector(axis).to_track_quat('Z', 'Y').to_euler('XYZ')
    return PD.group(out, blend=0.0006, at=tuple(base), turn=tuple(math.degrees(q) for q in e))


def shards(base, axis, length, r, n, rnd):
    """A cluster: one great crystal along `axis`, n lesser ones splayed round its foot, and splinters."""
    axis = Vector(axis).normalized()
    out = [shard(base, axis, length, r, rnd)]
    side = axis.orthogonal().normalized()
    for k in range(n + 2):
        a = 2.0 * math.pi * (k + rnd.uniform(-0.25, 0.25)) / (n + 2)
        lean = Matrix.Rotation(a, 3, axis) @ side
        small = k >= n
        ax = (axis + lean * rnd.uniform(0.45, 0.8) * (1.4 if small else 1.0)).normalized()
        out.append(shard(Vector(base) + lean * r * (1.0 if small else 0.7), ax, length * (rnd.uniform(0.2, 0.3) if small else rnd.uniform(0.35, 0.62)),
                         r * (rnd.uniform(0.26, 0.36) if small else rnd.uniform(0.45, 0.65)), rnd))
    return out


def build(v, seed=7, turn=None, look=None, head=True):
    """One variant (VARIANTS)."""
    n = v.get('n', 1)
    sd = SEEDS[n]
    M.set_mode(revenant=True, corpse=True)
    seed = seed + 31 * n
    fr = pose(n)
    J = fr.joints
    if look is None:
        look = dict(LK.foe('m', 40 + n, rough=False), style='shaved', beard=None)
    H = (_spine(fr) @ Matrix.Translation(Vector(HEAD_AT)) @ Matrix.Rotation(math.radians(10.0 - sd['bend']), 4, 'X')
         @ Matrix.Scale(fr.head_scale, 4))
    rnd = np.random.default_rng(seed)
    rn2 = np.random.default_rng(seed + 100)
    bend = fr.spine[0]

    hide = G.skin(f'troll_hide{n}', sd['hide'], windburn=0.0, dirt=0.7, rot=1.0, seed=seed)
    kiltm = G.leather('troll_kilt', color='#33271c', scuff_c='#5c4a36', mud=0.9, seed=seed + 1)
    furm = G.hair('troll_fur', '#4b4636', seed=seed + 2)
    ropem = G.cloth('troll_rope', color='#7a6d58', blood=0.1, mud=0.8, grime=0.7, seed=61)
    iron = G.steel('troll_iron', color='#4a4540', rust=1.2, blood=0.4, seed=seed + 3, edge=0.6, scratch=0.5, dirt=0.7, dents=1.0)
    bone = G.cloth('troll_bone', color='#c2b79c', blood=0.3, mud=0.2, grime=0.8, kind='bone', seed=seed + 4)
    horn = G.leather('troll_horn', color='#3a3329', blood=0.0, mud=0.4, seed=seed + 5, crackle=0.2, scuff_c='#5f5545')
    gore = G.leather('troll_gore', color='#5a2322', blood=0.6, mud=0.0, seed=seed + 6, scuff_c='#7c3a34', crackle=0.5)
    xtal = BE.crystal_mat()

    def S(name, blend=0.01, detail=0.005, color='#5f7048'):
        return PD.Sculpt(FAMILY, f'{name}{n}', blend=blend, detail=detail, color=color)

    def U(x, y, u):
        return tuple(fr.from_upper(np.array((x, y, u), np.float32)))
    B = flesh_of(fr, H)
    parts = []
    body, limbs, hands = S('body', 0.03), S('limbs', 0.02, 0.0045), S('hands', 0.006, 0.0036)
    meat, bones, nails = S('gore', 0.006, 0.004, '#4a1d1c'), S('bone', 0.004, 0.0036, '#b9ae95'), S('nails', 0.001, 0.003, '#3a342a')
    sew = S('stitches', 0.001, 0.003, '#7a6d58')
    body.add(*B.shapes())

    def ridge(pts, d, bl=0.012, lift=0.0):
        body.add(PD.limb(B.path(pts, lift), d, blend=bl))

    def furrow(pts, d, by=-0.012, bl=0.018):
        body.add(PD.raise_(PD.limb(B.path(pts, 0.0), d), by=by, blend=bl))

    # ---------------------------------------------------------------- the trunk: bone, sinew and slack hide
    for k in range(9):                      # the backbone, climbing over the hump and standing out of it
        u = 1.02 + 0.065 * k
        o = np.array(U(0, 0.0, u), np.float32)
        dv = np.array((0, 1.0, 0.0), np.float32) @ np.array(fr._spine_R()).T
        p = B.cast(o, dv)
        body.add(PD.ball(tuple(p), (0.085, 0.07, 0.06), blend=0.03), PD.ball(tuple(p + dv * 0.022), (0.036, 0.05, 0.036), blend=0.018))
    for s in (1.0, -1.0):
        for k in range(4):                  # ribs down the flank
            u = 1.3 - 0.052 * k
            ridge([U(s * 0.3, 0.1, u + 0.03), U(s * 0.33, 0.0, u), U(s * 0.3, -0.1, u - 0.035), U(s * 0.2, -0.17, u - 0.05)], [0.026, 0.036, 0.034, 0.018], 0.024, -0.002)
        furrow([U(s * 0.3, -0.12, 1.27), U(s * 0.18, -0.2, 1.225), U(s * 0.05, -0.2, 1.235), U(s * 0.012, -0.2, 1.3)], [0.02, 0.026, 0.026, 0.018])                # under the breast
        furrow([U(s * 0.03, 0.16, 1.5), U(s * 0.075, 0.2, 1.36), U(s * 0.06, 0.2, 1.2)], [0.02, 0.026, 0.02], -0.009)
        furrow([U(s * 0.33, 0.12, 1.5), U(s * 0.25, 0.2, 1.42), U(s * 0.16, 0.22, 1.3)], [0.018, 0.024, 0.018], -0.009)                                        # the shoulder blade's edge
        for k in range(3):                  # striations fanning out of the breast into the arm
            ridge([U(s * 0.06, -0.2, 1.31 + 0.03 * k), U(s * 0.17, -0.22, 1.345 + 0.032 * k), U(s * 0.29, -0.15, 1.39 + 0.025 * k)], [0.014, 0.022, 0.016], 0.018, -0.004)
        ridge([tuple(H @ Vector((s * 0.05, 0.02, -0.07))), U(s * 0.07, -0.06, 1.53), U(s * 0.035, -0.14, 1.46)], [0.03, 0.036, 0.026], 0.02, 0.0)                   # the neck's cords
        ridge([U(s * 0.03, -0.16, 1.455), U(s * 0.16, -0.14, 1.475), U(s * 0.3, -0.08, 1.475)], [0.02, 0.026, 0.026], 0.03, -0.006)                                 # the collar bones
    for k, u in enumerate((1.145, 1.08, 1.015)):       # the gut's folds
        furrow([U(-0.22, -0.14, u + 0.02), U(-0.1, -0.24, u), U(0.03, -0.26, u - 0.006), U(0.16, -0.21, u + 0.006), U(0.24, -0.1, u + 0.03)], [0.014, 0.022, 0.024, 0.022, 0.012], -0.011)
    body.add(PD.cut(PD.ball(tuple(B.on(U(0.0, -0.26, 1.055))[0]), (0.03, 0.05, 0.022)), blend=0.012))

    # ---------------------------------------------------------------- the arms and legs
    for side, s in (('l', 1.0), ('r', -1.0)):
        sh, el, wr = (np.asarray(J[k + side]) for k in ('sh_', 'el_', 'wr_'))
        ua, fa = el - sh, wr - el
        front = FB._v(0, -1, 0)
        furrow([sh + FB._v(s * 0.06, -0.12, 0.09), sh + FB._v(s * 0.05, -0.12, -0.04), sh + ua * 0.42 + FB._v(s * 0.06, -0.09, 0)], [0.018, 0.024, 0.014], -0.011)          # the shoulder's cap
        furrow([sh + FB._v(s * 0.12, 0.05, 0.05), sh + ua * 0.36 + FB._v(s * 0.11, 0.0, 0), sh + ua * 0.8 + FB._v(s * 0.08, -0.03, 0)], [0.016, 0.022, 0.014], -0.01)
        for a in (-0.5, 0.15, 0.8):
            ridge([sh + FB._v(s * 0.02, -0.12 * math.cos(a), 0.12 * math.sin(a) + 0.03), sh + FB._v(s * 0.1, -0.1 * math.cos(a), 0.08 * math.sin(a)), sh + ua * 0.4 + FB._v(s * 0.1, -0.05 * math.cos(a), 0)], [0.014, 0.024, 0.012], 0.02, -0.004)
        body.add(PD.ball(tuple(el + FB._v(s * 0.035, 0.055, 0.012)), (0.08, 0.075, 0.085), blend=0.03), PD.ball(tuple(el + FB._v(-s * 0.05, 0.02, 0)), (0.05, 0.06, 0.05), blend=0.025))
        for t0_, off in ((0.05, 0.075), (0.14, 0.082), (0.23, 0.08)):       # the slack at the elbow
            ridge([el + fa * t0_ + FB._v(s * 0.08, -0.03, 0.02), el + fa * t0_ + FB._v(0.0, -off - 0.02, 0.0), el + fa * t0_ + FB._v(-s * 0.08, -0.02, -0.02)], [0.012, 0.02, 0.012], 0.014, -0.002)
        u = FB.unit(fa)
        x = FB.unit(np.cross(u, front))
        y = np.cross(u, x)
        for k, a in enumerate((-1.15, -0.55, 0.1, 0.75, 1.4, 2.3)):          # cords down the forearm to the wrist
            c = x * math.sin(a) + y * math.cos(a) * (1 if (y @ front) > 0 else -1)
            ridge([el + fa * 0.16 + c * 0.1, el + fa * 0.42 + c * 0.1, el + fa * 0.7 + c * 0.08, el + fa * 0.97 + c * 0.065], [0.016, 0.03, 0.026, 0.02], 0.016, -0.003)
        for a, da in ((-0.25, 0.5), (0.9, -0.55), (-1.5, 0.4)):              # veins like rope
            pts = []
            for t in np.linspace(0.02, 0.98, 7):
                g = a + da * t + 0.22 * math.sin(t * 9 + a * 5)
                pts.append(el + fa * t + (x * math.sin(g) + y * math.cos(g) * (1 if (y @ front) > 0 else -1)) * 0.095)
            ridge(pts, [0.011, 0.016, 0.018, 0.016, 0.017, 0.014, 0.01], 0.008, 0.002)
        ridge([sh + FB._v(-s * 0.01, -0.13, 0.02), sh + ua * 0.4 + FB._v(-s * 0.02, -0.14, 0), sh + ua * 0.7 + FB._v(-s * 0.03, -0.12, 0), el + FB._v(-s * 0.02, -0.09, 0.0)], [0.012, 0.018, 0.017, 0.012], 0.008, 0.002)
        hp, kn, an = (np.asarray(J[k + side]) for k in ('hp_', 'kn_', 'an_'))
        body.add(PD.ball(tuple(kn + FB._v(s * 0.01, -0.07, 0.012)), (0.12, 0.07, 0.12), blend=0.025))
        for dz in (0.05, -0.045):
            furrow([kn + FB._v(-0.07, -0.08, dz), kn + FB._v(0.0, -0.12, dz + 0.012), kn + FB._v(0.07, -0.08, dz)], [0.012, 0.018, 0.012], -0.009)
        ridge([kn + FB._v(-s * 0.02, -0.09, -0.05), (kn + an) / 2 + FB._v(-s * 0.015, -0.09, 0), an + FB._v(-s * 0.01, -0.07, 0.03)], [0.026, 0.024, 0.018], 0.018, -0.002)      # the shin's edge
        ft, nl = great_foot(an, s, FOOT)
        hands.add(ft)
        nails.add(nl)
    body.add(PD.raise_(PD.ball((0, 0, 0.6), (2.4, 2.4, 2.4)), by=0.0045, rough=0.045, blend=0.05), PD.raise_(PD.ball((0, 0, 0.6), (2.4, 2.4, 2.4)), by=0.002, rough=0.016, blend=0.05))
    warts = []
    for _ in range(60):                     # boils, in drifts over the shoulders and down the arms
        c = [(0.3, 0.05, 0.98), (-0.34, -0.12, 0.95), (0.1, 0.1, 0.95), (0.5, -0.2, 0.66), (-0.52, -0.16, 0.7), (-0.12, -0.28, 0.7), (0.42, -0.24, 0.86)][int(rn2.integers(7))]
        warts.append(tuple(np.array(c) + rn2.normal(0, 0.06, 3)))
    W, _ = B.snap(warts, -0.001, steps=12)
    ok = np.abs(B.sdf(W)) < 0.006
    for d_, sel in ((0.02, slice(0, 24)), (0.03, slice(24, 42)), (0.014, slice(42, 60))):
        P_ = [tuple(p) for p, k in zip(W[sel], ok[sel]) if k]
        if P_:
            body.add(FM.rivets(P_, d_, blend=0.006))

    # ---------------------------------------------------------------- sores, a laid-open forearm, a seam sewn shut
    for (px, py, pz), r in (((0.24, -0.3, 0.88), 0.045), ((-0.22, -0.34, 0.78), 0.04), ((0.44, -0.24, 0.98), 0.036), ((-0.5, -0.24, 0.8), 0.04), ((0.12, 0.08, 1.02), 0.045), ((-0.3, 0.0, 1.03), 0.05), ((0.2, -0.3, 0.68), 0.034)):
        p, nn = B.on((px + rn2.uniform(-0.03, 0.03), py, pz + rn2.uniform(-0.03, 0.03)))
        body.add(PD.raise_(PD.ball(p, r * 1.8), by=0.007, blend=0.018), PD.raise_(PD.ball(p, r), by=-0.02, rough=0.016, blend=0.012))
        meat.add(PD.ball(tuple(p - nn * r * 0.32), r * 0.92))
    el, wr = np.asarray(J['el_l']), np.asarray(J['wr_l'])
    fa = wr - el
    g0, gn = B.on(el + fa * 0.5 + FB._v(-0.02, -0.1, 0.06))
    u = FB.unit(fa)
    w = np.cross(gn, u)
    pit = [PD.limb([g0 - u * 0.085, g0 - u * 0.03 + w * 0.006, g0 + u * 0.03 - w * 0.004, g0 + u * 0.085], [0.03, 0.068, 0.062, 0.024])]
    rim = []
    for k in range(13):
        a = 2 * math.pi * k / 12
        rim.append(g0 + u * 0.1 * math.cos(a) + w * (0.04 + 0.006 * math.sin(3 * a)) * math.sin(a))
    rim[-1] = rim[0]
    body.add(PD.limb(B.path(rim, 0.0), [0.022, 0.026, 0.02, 0.028, 0.022, 0.024, 0.02, 0.026, 0.022, 0.028, 0.02, 0.024, 0.022], blend=0.014), *[PD.cut(q, blend=0.008) for q in pit])
    meat.add(PD.limb([el + fa * 0.2, el + fa * 0.5, el + fa * 0.8], [0.11, 0.146, 0.11]))
    q0 = g0 - gn * 0.03
    bones.add(PD.limb([q0 - u * 0.11 + w * 0.012, q0 + w * 0.014, q0 + u * 0.11 + w * 0.01], [0.032, 0.026, 0.032]), PD.limb([q0 - u * 0.11 - w * 0.02, q0 - w * 0.016, q0 + u * 0.11 - w * 0.018], [0.024, 0.02, 0.024]))
    for t in (-0.05, -0.012, 0.03, 0.06):
        meat.add(PD.limb(B.path([g0 + u * t + w * 0.04, g0 + u * (t + 0.01), g0 + u * (t + 0.02) - w * 0.04], -0.01), [0.018, 0.008, 0.016]))
    line = [U(-0.33, -0.09, 1.46), U(-0.24, -0.2, 1.4), U(-0.13, -0.24, 1.31), U(-0.05, -0.26, 1.2), U(0.03, -0.28, 1.1)]       # from the right shoulder to the gut
    C, _ = FB._curve(line, [0.01] * 5, step=8)
    P, N = B.snap(C, 0.0)
    body.add(PD.limb([tuple(p) for p in P[::3]], 0.03, blend=0.016), PD.raise_(PD.limb([tuple(p) for p in P[::3]], 0.009), by=-0.012, blend=0.007))
    for k in range(1, len(P) - 1, 2):
        t = FB.unit(P[k + 1] - P[k - 1])
        c = np.cross(N[k], t)
        L = 0.034 * rn2.uniform(0.8, 1.25)
        t = t * rn2.uniform(-0.012, 0.012)
        sew.add(PD.limb([tuple(P[k] + c * L * 0.9 + t - N[k] * 0.004), tuple(P[k] + c * L * 0.5 + N[k] * 0.017), tuple(P[k] - c * L * 0.5 + N[k] * 0.017), tuple(P[k] - c * L * 0.9 - t - N[k] * 0.004)], 0.0115))

    # ---------------------------------------------------------------- hands: the left hanging like a shovel, the right a fist on nothing
    hk = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2
    d = FB.unit(FB.unit(np.asarray(J['wr_l']) - J['el_l']) * 0.55 + FB._v(-0.06, -0.62, -0.5))
    palm = FB.unit(FB._v(-0.18, 0.55, -0.8))
    x = np.cross(-(palm - d * float(palm @ d)), d)
    fl, nl = great_hand(hk * 1.04, 1.0 if x[0] < 0 else -1.0)
    o = FM.hand_frame(tuple(J['wr_l']), Vector(d), None, Vector(palm))
    hands.add(PD.group(fl, blend=0.012, **o))
    nails.add(PD.group(nl, blend=0.001, **o))
    o, th = FB.fist_at(fr, 'r', hk)
    k = hk * 0.92
    fist = FM.fist(k, thumb=th, d=0.0255)
    fist += [PD.raise_(PD.limb([((-0.0325 + 0.0215 * i + dx) * k * th, 0.004 * k, 0.108 * k) for dx in (-0.008, 0.0, 0.008)], 0.006 * k), by=-0.003 * k, blend=0.004) for i in range(4)]
    fist += [PD.limb([((-0.026 + 0.018 * i) * k * th, 0.03 * k, 0.078 * k), ((-0.016 + 0.011 * i) * k * th, 0.031 * k, 0.03 * k)], [0.013 * k, 0.009 * k], blend=0.008) for i in range(4)]        # the back of the hand's cords
    hands.add(PD.group(fist, blend=0.008, **o))
    nails.add(PD.group([PD.ball(((-0.0325 + 0.0215 * i) * k * th, -0.0585 * k, 0.062 * k), (0.014 * k, 0.008 * k, 0.016 * k)) for i in range(4)]
                       + [PD.ball((0.028 * k * th, -0.066 * k, 0.086 * k), (0.015 * k, 0.008 * k, 0.016 * k))], blend=0.001, **o))
    hands.add(PD.raise_(PD.ball((0, 0, 0.4), (2.4, 2.4, 2.4)), by=0.002, rough=0.02, blend=0.05))
    parts += [body.mesh(hide, wear=0.014), hands.mesh(hide, wear=0.01), bones.mesh(bone), nails.mesh(horn), sew.mesh(ropem)]

    # ---------------------------------------------------------------- a hide kilt on a rope, an iron cuff and its broken chain
    kilt, trim, cord = S('kilt', 0.008, 0.0045, '#3d3023'), S('kilt_fur', 0.004, 0.0045, '#4a4034'), S('rope', 0.002, 0.0036, '#7a6d58')
    T = flesh_of(fr, H, arms=False)
    cols = 38
    ztop = HIP + 0.085
    for layer, (low, clr) in enumerate(((HIP - 0.24, 0.012), (HIP - 0.13, 0.026))):
        for k in range(cols):
            a = 2 * math.pi * (k + 0.5 * layer) / cols
            dirn = np.array((math.cos(a), math.sin(a), 0.0), np.float32)
            ride = max(math.exp(-(((a - math.radians(c_) + math.pi) % (2 * math.pi) - math.pi) / 0.42) ** 2) for c_ in (-38.0, -142.0))
            bot = low + (0.13 - 0.05 * layer) * ride + 0.045 * math.sin(a * 5 + seed) + rn2.uniform(-0.03, 0.03) + 0.06 * abs(math.cos(a)) ** 2
            if layer and rn2.random() < 0.12:
                bot += 0.06
            zs = np.linspace(ztop, bot, 6)
            r_, pts, ds = 0.0, [], []
            f_ = rn2.uniform(0.6, 1.4) if k % 2 else 0.0
            for j, z in enumerate(zs):
                o_ = (0.0, -0.03, max(float(z), 0.3))
                rr = float(np.linalg.norm(np.asarray(T.cast(o_, dirn, 0.5)) - o_))
                r_ = max(r_, min(rr, r_ + 0.05)) if j else rr
                q = dirn * (r_ + clr + 0.009 * f_ * j / 5) + np.array((0, -0.03, z), np.float32)
                pts.append(tuple(q))
                w_, t_ = 2 * math.pi * r_ / cols * 1.9 * (0.6 if j == 5 else 1.0), 0.02
                ds.append((math.hypot(t_ * math.cos(a), w_ * math.sin(a)), math.hypot(t_ * math.sin(a), w_ * math.cos(a)), 0.024))
            kilt.add(PD.limb(pts, ds, blend=0.012))
            if not layer:
                continue
            for _ in range(3):              # a fringe of its own hair at the hem, and tufts left on it
                q, L = np.array(pts[-1]), rn2.uniform(0.05, 0.1)
                t = np.array((-dirn[1], dirn[0], 0)) * rn2.uniform(-0.03, 0.03)
                trim.add(PD.limb([tuple(q + t + (0, 0, 0.03) + dirn * 0.004), tuple(q + t * 1.2 + dirn * 0.016 - (0, 0, L * 0.45)), tuple(q + t * 1.5 + dirn * 0.01 - (0, 0, L))], [0.02, 0.017, 0.0045]))
            for z_ in (0.25, 0.5, 0.75):
                if rn2.random() < 0.62:
                    q = np.array(pts[0]) * (1 - z_) + np.array(pts[4]) * z_ + dirn * 0.012
                    L = rn2.uniform(0.05, 0.09)
                    trim.add(PD.limb([tuple(q - dirn * 0.006), tuple(q + dirn * 0.012 - (0, 0, L * 0.5)), tuple(q + dirn * 0.012 - (0, 0, L))], [0.02, 0.018, 0.0045]))
    loops = []
    for zz, cl in ((ztop + 0.012, 0.026), (ztop - 0.03, 0.036)):
        lp = []
        for k in range(29):
            a = 2 * math.pi * k / 28
            z = zz + 0.012 * math.sin(a * 2 + zz * 40)
            dirn = np.array((math.cos(a), math.sin(a), 0.0), np.float32)
            p = T.cast((0, -0.02, z), dirn, 0.5)
            lp.append(tuple(np.array(p) + dirn * cl))
        lp[-1] = lp[0]
        loops.append(lp)
        cord.add(*FB.rope(lp, 0.036, closed=True))
    kx = np.array(min(loops[0], key=lambda p: abs(p[0] - 0.1) + (1 if p[1] > 0 else 0)))       # the knot, off to its left, two ends hanging
    cord.add(PD.ball(tuple(kx + (0, -0.02, -0.01)), (0.075, 0.056, 0.066), blend=0.006), PD.limb([tuple(kx + (-0.03, -0.035, 0.02)), tuple(kx + (0.004, -0.052, -0.006)), tuple(kx + (0.034, -0.035, -0.034))], 0.03, blend=0.003))
    for dx, L in ((-0.02, 0.17), (0.03, 0.22)):
        e = [kx + (dx * 0.4, -0.036, -0.03), kx + (dx, -0.05, -0.03 - L * 0.5), kx + (dx * 1.5, -0.045, -0.03 - L)]
        cord.add(*FB.rope([tuple(q) for q in e], 0.03))
        cord.add(*[PD.limb([tuple(e[2] + (0, 0, 0.01)), tuple(e[2] + (0.016 * math.cos(g), 0.014 * math.sin(g), -0.045))], [0.014, 0.005]) for g in (0.3, 1.9, 3.3, 4.8)])
    parts += [kilt.mesh(kiltm, wear=0.01), trim.mesh(furm, wear=0.01), cord.mesh(ropem)]
    fe = S('iron', 0.002, 0.0034, '#4a4540')
    c = el + fa * 0.9
    rc = 0.078
    fe.add(PD.group([FM.ring(0, rc, rc, 0.062, 0.018), FM.ring(0.03, rc + 0.003, rc + 0.003, 0.012, 0.022, blend=0.002), FM.ring(-0.03, rc + 0.003, rc + 0.003, 0.012, 0.022, blend=0.002),
                     PD.ball((0.0, -rc - 0.012, 0.0), (0.04, 0.036, 0.05), blend=0.003), PD.ball((-rc - 0.01, 0, 0), 0.026, blend=0.002), PD.ball((rc + 0.01, 0, 0), 0.026, blend=0.002)], **FM.seat(tuple(c), Vector(fa))))
    e = FM.seat(tuple(c), Vector(fa))
    from mathutils import Euler
    p = Vector(c) + Euler([math.radians(a) for a in e['turn']], 'XYZ').to_matrix() @ Vector((0, -rc - 0.036, 0))
    for k in range(4):                      # links; the last one wrenched open
        ang = (0.0, 1.0)[k % 2]
        oval = [(0.021 * math.cos(g), 0.0, 0.034 * math.sin(g)) for g in np.linspace(0.5 if k == 3 else 0.0, 2 * math.pi - (0.5 if k == 3 else 0.0), 11)]
        if k < 3:
            oval[-1] = oval[0]
        fe.add(PD.group([PD.limb(oval, 0.0145)], at=tuple(p + Vector((0.004 * k, -0.002 * k, -0.02 - 0.05 * k))), turn=(8.0 * k, 0, 20.0 + 90.0 * ang)))
    parts.append(fe.mesh(iron))

    # ---------------------------------------------------------------- the crystals through the back
    xt = S('crystals', 0.001, 0.0034, '#8a4ae8')
    R = fr._spine_R()
    big = None
    for i, (a, zu, ln, r, k) in enumerate(CRYSTALS):
        a = math.radians(a + rnd.uniform(-7.0, 7.0))
        dv = np.array((math.cos(a), math.sin(a), 0.3), np.float32)
        dv = (dv / np.linalg.norm(dv)) @ R.T
        base = Vector(B.cast(fr.from_upper(np.array((0.0, 0.03, zu), np.float32)), dv))
        base -= Vector(dv) * 0.035
        axis = (Vector(dv) * 0.55 + Vector((rnd.uniform(-0.15, 0.15), 0.1, 0.85))).normalized()
        xt.add(*shards(base, axis, ln * rnd.uniform(0.9, 1.12), r, k, np.random.default_rng(seed + i)))
        t1 = axis.orthogonal().normalized()
        t2 = axis.cross(t1)
        ring = B.path([tuple(base + (t1 * math.cos(g) + t2 * math.sin(g)) * r * 1.5 + Vector(dv) * 0.035) for g in np.linspace(0, 2 * math.pi, 9)], 0.0)
        rn = [r * rn2.uniform(0.6, 0.95) for _ in range(8)]
        body_ring = PD.limb(ring[:-1] + [ring[0]], rn + [rn[0]], blend=0.02)
        limbs.add(body_ring)                # the hide burst up round it, raw inside
        meat.add(PD.limb([tuple(Vector(p) * 0.72 + base * 0.28) for p in ring[:-1]] + [tuple(Vector(ring[0]) * 0.72 + base * 0.28)], r * 0.62))
        if big is None:
            big = base + axis * 0.15
    parts += [xt.mesh(xtal, smooth=22.0), limbs.mesh(hide, wear=0.012), meat.mesh(gore)]
    parts.append(K.glow('crystal_glow', big + Vector((0.0, -0.1, 0.12)), '#9a5cf0', 0.7, radius=0.06))

    # ---------------------------------------------------------------- a mangy mane: the nape, the tops of the shoulders
    nz = F._Noise(seed + 9)
    Rm = np.array(R, np.float32)

    def region(P_, N_):
        q = fr.to_upper(P_)
        nape = np.exp(-(q[:, 0] / 0.13) ** 2) * np.clip((q[:, 2] - 1.4) / 0.08, 0, 1) * (q[:, 1] > -0.03)
        top = 0.3 * np.clip((q[:, 2] - 1.42) / 0.06, 0, 1) * (N_[:, 2] > 0.3) * np.clip((nz(P_, 5.0) - 0.57) / 0.1, 0, 1) * np.clip((0.4 - np.abs(q[:, 0])) / 0.1, 0, 1)
        hd = np.linalg.norm(P_ - np.array(H.translation, np.float32), axis=1) > 0.1
        return np.clip(np.maximum(nape, top), 0, 1) * hd * (q[:, 1] > -0.075) * (q[:, 2] > 1.38)

    def flow(P_, N_):
        return np.stack((P_[:, 0] * 4.0, np.full(len(P_), -0.7), np.full(len(P_), -0.6)), 1).astype(np.float32)
    c1, g1 = FB.pelt(B, ((-0.5, -0.45, 0.8), (0.5, 0.2, 1.25)), region, flow, seed=seed + 8, spacing=0.021, length=(0.11, 0.21), width=(0.012, 0.019), lift=(0.016, 0.045), n=26000, most=560, under=False, part=(0.3, 0.9))
    mn = S('mane', 0.004, 0.005, '#4a4034')
    mn.add(*(c1 + g1))
    parts.append(mn.mesh(furm, wear=0.01))

    # ---------------------------------------------------------------- the head, small, sunk between the shoulders
    if head:
        hroot, info = LK.build_head(look, tag=f'troll_{look["id"]}', yoke=False, rot=1.0)
        hroot.matrix_world = H
        parts.append(hroot)
        bloom = M.halo('troll_eye_bloom', '#9a5cf0', 2.0, 0.7, 1.4)
        for e in info['eyes']:
            ob = K.sphere('eye_bloom', tuple(H @ (e + Vector((0.0, -0.012, 0.0)))), 0.022, bloom, seg=16, rings=10)
            ob.visible_shadow = False
            parts.append(ob)
    parts.append(K.glow('face_glow', H @ Vector((0.0, -0.1, 0.01)), '#b98cf0', 0.2, radius=0.012))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (SCALE,) * 3
    fig.location.x = SHIFT
    fig.rotation_euler.z = math.radians(sd['turn'] if turn is None else turn)
    return fig
