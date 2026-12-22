"""BRIGAND: the road's own, two to every Warband. Modelled in Claude 3D Builds.

Brief (in the Line-Breaker's register): a man or a woman the war put out on the road with no lord. A quilted gambeson in
mustard gone to rags, patched where it wore through with dun and with the slate of a Karsk tabard somebody didn't need
any more; raw-leather belt, baldric and a cut-down shoulder piece, wrapped and cross-gartered legs, turnshoes; a round
shield of planks, painted ochre and daubed with three black strokes. An ochre rag over the nose and mouth, or pulled down
round the neck. On guard: the shield across the body, the right fist back and low, the knees bent. At 45 px a Brigand is
the round shield (the only one on the board) and the ochre at the face.

The brigands' palette and materials live here and dress the Cutthroat and the Archer too (cutthroat.py, archer.py); the
shapes are gb/forms_brigands.py, written into art/builds/brigand, one part per material.

Variants: both forms, two looks each (masked; the mask pulled down); Hardened (tier 2): a dented nasal helm, mail under
the gambeson, an iron shoulder off a dead man; the Captain (the leader when a brigand leads): a trophy standard on the
back, a wolf-pelt collar over a torn cloak.

No weapon is modelled: the sword, the knife at the belt and the Captain's great axe are the 2D layers art/weapons keeps,
and the fists stand where those layers' grips are (pose()).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from gb import armor as A
from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
LOOKS = 100             # the brigands' heads: looks.foe(form, LOOKS + k), rough

# the brigand palette: faded ochre and mustard rags, undyed raw leather, rusted iron, dun; looted Karsk slate
PAL = dict(ochre='#7a6134', mustard='#6c6145', dun='#655c4b', umber='#4a3f30', raw='#7a5a3a', slate='#56626b',
           black='#1d1b19', soot='#302922', fur='#4b3d2e')

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_brigand_{_n}_{_f}'] = dict(sex=_sex, n=_n)
    VARIANTS[f'foe_brigand_hardened_1_{_f}'] = dict(sex=_sex, n=1, tag='hardened')
    VARIANTS[f'foe_brigand_captain_1_{_f}'] = dict(sex=_sex, n=1, tag='captain')

FAMILY = 'brigand'
GRIP_DIR = (0.16, -0.72, 0.67)         # how the low right fist is turned (its picture's grip runs this way)


# ------------------------------------------------------------------------------------------------ the brigand kit
def materials():
    """The brigand kit's materials (the three foes share them)."""
    return dict(
        gambeson=G.cloth('brigand_gambeson', color=PAL['mustard'], blood=0.35, mud=1.8, grime=0.85, seed=31,
                         patches=(0.11, 0.1, (PAL['dun'], PAL['slate'], '#5b4a33'))),
        shirt=G.cloth('brigand_shirt', color='#8a7a58', blood=0.25, mud=1.4, grime=0.7, seed=32),
        breeches=G.cloth('brigand_breeches', color=PAL['umber'], blood=0.15, mud=2.0, grime=0.7, seed=37),
        wraps=G.cloth('brigand_wraps', color='#81765f', blood=0.05, mud=2.8, grime=0.8, seed=39),
        rag=G.cloth('ochre_rag', color=PAL['ochre'], blood=0.3, mud=0.5, grime=0.75, seed=57),
        raw=G.leather('raw_leather', color=PAL['raw'], scuff_c='#a07d56', blood=0.2, mud=1.4, seed=43),
        shoes=G.leather('turnshoes', color='#5a4230', mud=2.8, seed=12),
        iron=G.steel('brigand_iron', color='#4b4642', rust=1.25, blood=0.35, grime=0.9, seed=61, edge=0.4, dents=0.8),
        wood=G.wood('brigand_wood', color='#4a3a2a', seed=48),
    )


def look_for(form, k):
    return LK.foe(form, LOOKS + k)


# ------------------------------------------------------------------------------------------------ the Brigand
def pose(sex, tag=None):
    """On guard: the knees bent, the left foot forward; the shield fist before the body at the waist, the other
    low by the right hip. The Captain's two fists stand one above the other across his body."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=9.0, pivot=1.0, drop=0.035 * hf, stride=0.16 * hf, spread=0.1)
    J = fr.joints
    sh_l, sh_r = J['sh_l'], J['sh_r']
    if tag == 'captain':
        lo = np.array((sh_r[0] + 0.03, sh_r[1] - 0.2 * hf, 0.93 * hf), np.float32)
        hi = np.array((sh_l[0] - 0.09, sh_l[1] - 0.3 * hf, 1.2 * hf), np.float32)
        ax = (hi - lo) / np.linalg.norm(hi - lo)
        fr.reach('r', lo, pole=(-0.6, 0.4, -1.0), grip=ax)
        fr.reach('l', hi, pole=(0.7, 0.3, -1.0), grip=ax)
    else:
        fr.reach('l', (sh_l[0] - 0.02, sh_l[1] - 0.33 * hf, sh_l[2] - 0.34 * hf), pole=(0.6, 0.2, -1.0),
                 grip=np.array((1.0, 0.0, 0.0), np.float32))
        fr.reach('r', (sh_r[0] - 0.02, sh_r[1] - 0.16 * hf, 0.94 * hf), pole=(-0.6, 0.5, -1.0),
                 grip=np.array(GRIP_DIR, np.float32) / np.linalg.norm(GRIP_DIR))
    return fr


def head_frame(sex, portrait=False):
    return pose(sex).head_frame(portrait)


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: the head's look; by default the variant's own, from the enemy pool."""
    sex = v.get('sex', 'male')
    n, tag = v.get('n', 1), v.get('tag')
    form = f_ = 'm' if sex == 'male' else 'f'
    cap, hard = tag == 'captain', tag == 'hardened'
    M.set_mode(revenant=False)
    fr = pose(sex, tag)
    hf = fr.hf
    W = FB.Wearer(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    if look is None:
        look = look_for(form, {None: n, 'hardened': 3, 'captain': 4}[tag])
    mt = materials()
    skin = G.skin(f'brigand_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    quilt = G.cloth('brigand_quilt', color='#71633f', blood=0.45, mud=1.6, grime=0.95, seed=31)
    dun = G.cloth('brigand_dun', color='#5c4a35', blood=0.25, mud=1.6, grime=0.8, seed=33)
    slate = G.cloth('brigand_slate', color='#5d6b75', blood=0.3, mud=1.4, grime=0.8, seed=34)
    thread = G.leather('brigand_thread', color='#2a2119', scuff_c='#4a3c2c', mud=0.6, seed=35)
    dark = G.leather('brigand_dark_leather', color='#4d3624', scuff_c='#8a6a48', blood=0.25, mud=1.2, seed=36)
    kind = '_cap' if cap else '_hard' if hard else ''
    arms = '_cap' if cap else ''            # the Captain's arms are elsewhere: what's on them is built again
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#8a7a58', by_form=True):
        return PD.Sculpt(FAMILY, f'{name}_{f_}' if by_form else name, blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- from the belt down, the same for all of them
    parts.append(S('breeches', 0.008, 0.003, '#4a3f30').add(*W.breeches(seed=3)).mesh(mt['breeches']))
    parts.append(S('wraps', 0.003, 0.0026, '#655c4b').add(*W.leg_wraps(seed=5)).mesh(mt['wraps']))
    parts.append(S('shoes', 0.004, 0.0026, '#5a4230').add(*W.turnshoes(seed=2)).mesh(mt['shoes']))
    parts.append(S('garters', 0.002, 0.002, '#2a2119').add(*W.garters()).mesh(thread))

    # ---------------------------------------------------------------- the quilted gambeson, its skirt split and torn
    wdef = 0.0 if sex == 'male' else 0.02
    zb = (1.03 + 1.2 * wdef) * hf
    gm = S('gambeson' + arms, 0.004, 0.0032, '#6c6145')
    slim = cap or sex == 'female'
    gm.add(W.core(), *W.quilted_trunk(0.009 if slim else 0.012, thick=0.026 if slim else 0.03))
    ends = (0.55, 0.55) if cap else (0.55, 0.8)
    for side, end in zip('rl', ends):
        gm.add(*W.sleeve(side, (0.013, 0.014, 0.014, 0.014) if slim else (0.016, 0.018, 0.017, 0.016), end=end, seed=4))
    gm.add(W.armhole('l'))
    gm.add(*W.skirt(0.755 if cap else 0.73, ((-84.0, -4.0), (4.0, 84.0), (96.0, 176.0), (184.0, 264.0)), clear=0.008 if slim else 0.013, flare=0.018 if slim else 0.035, thick=0.018 if slim else 0.022, n=34, tatter=0.09, bind=0.02, seed=6))
    rn = fr.f['neck'] + 0.052               # the standing collar, open at the throat
    gm.add(PD.group([FM.ring(1.535 * hf, rn, rn * 0.98, 0.085, 0.024, -62, 242, n=18, wave=lambda a: 0.02 * math.sin(math.radians(a))),
                     FM.ring(1.572 * hf, rn + 0.004, rn + 0.002, 0.02, 0.026, -60, 240, n=18, wave=lambda a: 0.022 * math.sin(math.radians(a)), blend=0.003)], **W.seat('upper')))
    parts.append(gm.mesh(quilt))

    # ---------------------------------------------------------------- patches: Karsk slate, dun sacking, coarse thread
    u = (lambda x, z: (x, z * hf))
    p1 = [u(0.03, 1.3), u(0.11, 1.285), u(0.17, 1.31), u(0.165, 1.44), u(0.1, 1.462), u(0.045, 1.43)]
    p2 = [u(-0.17, 1.1), u(-0.075, 1.085), u(-0.06, 1.2), u(-0.155, 1.215)]
    th = S('thread' + kind, 0.001, 0.0018, '#2a2119')
    if not cap:
        parts.append(S('patch_slate').add(W.trunk_patch(p1, 0.019)).mesh(slate))
        th.add(W.sewn(p1, 0.019, seed=1))
    pd_ = S('patch_dun' + arms).add(W.trunk_patch(p2, 0.019))
    sh, el, wr = W.arm('r')
    e = fr.f['arm'][1] + 0.0215             # an elbow of sacking on the sword arm
    out = ((el - sh).normalized() - (wr - el).normalized()).normalized() + Vector((-0.55, 0.0, 0.1))
    pd_.add(PD.group([PD.ball(tuple(el), 2 * e + 0.012), PD.keep(PD.ball(tuple(el + out * 0.055), (0.15, 0.15, 0.13)), blend=0.004)], blend=0.003))
    parts.append(pd_.mesh(dun))
    th.add(W.sewn(p2, 0.019, seed=2))

    # ---------------------------------------------------------------- raw leather: belts, baldric, bracer, shoulder, pouches
    lt = S('leather' + kind, 0.0025, 0.0024, '#7a5a3a')
    ir = S('iron' + kind, 0.002, 0.0018, '#4b4642')
    riv = []
    bl, front = W.belt(zb, 0.027, 0.05 if cap else 0.046)
    lt.add(*bl)
    ir.add(FB.buckle(front + Vector((-0.012, -0.009, 0.0)), 0.0, 0.062 if cap else 0.054, 0.066 if cap else 0.058))
    lt.add(FB.limb([front + Vector((0.024, -0.008, 0.0)), front + Vector((0.055, -0.012, -0.02)), front + Vector((0.066, -0.02, -0.09)), front + Vector((0.06, -0.024, -0.15))],
                   [(0.034, 0.011, 0.034), (0.033, 0.011, 0.034), (0.03, 0.01, 0.03), (0.024, 0.009, 0.02)]))
    b2, _ = W.belt(zb - 0.03 * hf, 0.036, 0.034, wave=lambda a: 0.034 * math.cos(math.radians(a + 20)) * hf, stitched=False)
    lt.add(*b2)
    for a, dz, w in ((-157.0, -0.085, 1.0), (-62.0, -0.075, 0.9)):
        p, nn = W.on(a, zb + dz * hf, 0.058)
        lt.add(FM.pouch(p, a + 90.0, 0.088 * w, 0.1 * w, 0.05, blend=0.002))
    p, nn = W.on(-172.0, zb - 0.02, 0.03)
    if cap:                                 # his belt is studded
        riv += [W.on(q, zb, 0.034)[0] for q in (-152.0, -138.0, -124.0, -56.0, -42.0, -28.0)]
    if not cap:                             # over the right shoulder to the left hip, a satchel hung on it
        bal, path = W.strap_over('r', 78.0, 0.03, 0.044)
        lt.add(*bal)
        riv += [q + Vector((0.0, -0.008, 0.0)) for q in path[2:6]]
        q = path[4]
        ir.add(FB.buckle(q + Vector((0, -0.009, 0)), -6.0, 0.05, 0.05, pitch=-8.0))
        p, nn = W.on(14.0, zb - 0.09 * hf, 0.05)
        parts.append(S('satchel', 0.002, 0.0026, '#4d3624').add(FM.pouch(p, 104.0, 0.13, 0.14, 0.055)).mesh(dark))
    hide, lace = W.bracer('r', 0.52, 0.96)
    lt.add(hide)
    th.add(lace)
    if hard:                                # an iron shoulder off a dead man, four lames of it left
        pl, rv = W.spaulder('r', 1.04, step=0.007, grow=0.038)
        parts.append(S('shoulder_hard', 0.0015, 0.0024, '#4b4642').add(pl, FM.rivets(rv, 0.0125, blend=0.001)).mesh(mt['iron']))
    elif not cap:                           # or a boot's worth of dark leather cut into one, in tongues (the Captain's pelt hides his)
        pl, rv = W.spaulder('r', 1.0, (56.0, 84.0, 110.0), step=0.008, lip=0.013, grow=0.036, scallop=0.012, crest=False)
        parts.append(S('shoulder', 0.002, 0.0024, '#4d3624').add(pl).mesh(dark))
        riv += rv
    if cap:
        hide, lace = W.bracer('l', 0.52, 0.96)
        lt.add(hide)
        th.add(lace)
    ir.add(FM.rivets(riv, 0.013))
    parts += [lt.mesh(mt['raw']), ir.mesh(mt['iron']), th.mesh(thread)]

    # ---------------------------------------------------------------- hands
    sk = S('skin' + arms, 0.005, 0.0022, '#94796a')
    for side in 'rl':
        sk.add(W.wrist(side, 0.35), W.hand(side))
    parts.append(sk.mesh(skin))

    if hard or cap:                         # mail under the gambeson: at its hem and down the forearms
        maille = G.maille('brigand_mail', color='#5a5b5c', rust=0.7, blood=0.2, seed=24)
        ml = S('mail' + arms, 0.006, 0.003, '#48494a')
        ml.add(*W.hang([10.0 * k for k in range(36)], 1.0 * hf, (0.665 if cap else 0.64) * hf, 0.006 if slim else 0.01, space='lower', closed=True, flare=0.022 if slim else 0.035, fold=0.004, thick=0.014, seed=9, over=2.6, blend=0.014,
                       jag=0.012)[0])
        for side in 'lr':
            sh, el, wr = W.arm(side)
            L = (wr - el).length
            r0, r1 = fr.f['arm'][2] + 0.012, fr.f['arm'][3] + 0.014
            ml.add(PD.group([FM.tube([(L * 0.4, r0, r0), (L * 0.7, (r0 + r1) / 2, (r0 + r1) / 2), (L * 0.97, r1, r1)], 0.016)]
                            + [FM.ring(L * q, r1 + 0.004 + 0.012 * (0.97 - q), r1 + 0.004 + 0.012 * (0.97 - q), 0.014, 0.012, n=14, wave=lambda a: 0.006 * math.sin(math.radians(5 * a))) for q in (0.97, 0.9)],
                           **FM.seat(el, wr - el)))
        parts.append(ml.mesh(maille))

    # ---------------------------------------------------------------- the round shield
    if not cap:
        facing = Vector((0.3, -0.93, 0.2)).normalized()
        boards, hide, iron, nails = FB.round_shield(0.29, seed=5)
        planks = G.planks('brigand_shield', paint='#8a6c34', wood='#5b4530', chip=0.3, device=(PAL['black'], 28.0), seed=26)
        rawhide = G.leather('rawhide', color='#8f7657', scuff_c='#b39a74', mud=0.8, seed=44)
        root = K.root('shield_root')
        K.parent([S('shield_boards', 0.001, 0.0028, '#7a6134', False).add(*boards).mesh(planks), S('shield_hide', 0.002, 0.0026, '#8f7657', False).add(*hide).mesh(rawhide),
                  S('shield_iron', 0.003, 0.0024, '#4b4642', False).add(*iron).mesh(mt['iron']), S('shield_nails', 0.0005, 0.0018, '#4b4642', False).add(nails).mesh(mt['iron'])], root)
        root.matrix_world = Matrix.Translation(Vector(fr.fist('l')) + facing * 0.045) @ A.frame(facing, back=(0.05, 0.15, 1.0))
        parts.append(root)
    else:
        parts += captain(W, S, mt, seed)

    # ---------------------------------------------------------------- the head: masked, the mask down, or helmed
    masked = hard or (tag is None and n == 1)
    if head:
        hroot, info = LK.build_head(look, tag=f'brig_{look["id"]}', helm=hard, mask=('rag', mt['rag']) if masked else None)
        hroot.matrix_world = H
        parts.append(hroot)
        if masked and info.get('knot') is not None:
            re = S('rag_ends', 0.004, 0.0022, '#7a6134', False)
            re.add(PD.ball((0, 0.004, 0), (0.034, 0.026, 0.03)), *FB.rag_end([(0.004, 0.006, 0), (0.024, 0.026, -0.03), (0.036, 0.034, -0.08), (0.05, 0.03, -0.13)], 0.034, 0.03, seed=1),
                   *FB.rag_end([(-0.004, 0.006, 0), (-0.03, 0.03, -0.02), (-0.05, 0.04, -0.06), (-0.06, 0.036, -0.1)], 0.032, 0.026, seed=2))
            ob = re.mesh(mt['rag'])
            ob.matrix_world = Matrix.Translation(H @ Vector(info['knot']))
            parts.append(ob)
    if not masked:                          # the rag pulled down round the neck, its ends on the chest
        rg = S('neck_rag' + arms, 0.004, 0.0026, '#7a6134')
        q = fr.f['neck'] + 0.05
        rg.add(PD.group([*FM.wrap((0.0, -0.006, 1.535 * hf), q, q * 0.98, 0.046, turns=2, rise=0.024, seed=11)], **W.seat('upper')))
        if not cap:
            k0 = W.face(0.035, 1.47 * hf, 0.05)
            rg.add(PD.group([PD.ball(k0, (0.05, 0.04, 0.042)), FM.cloth(0.075, 0.2 * hf, folds=2, depth=0.008, tatter=0.35, bulge=0.02, flare=1.3, seed=5, rips=0, at=k0 + Vector((0.006, 0.0, 0.0)), turn=(-6, 0, 8)),
                             FM.cloth(0.055, 0.13 * hf, folds=1, depth=0.008, tatter=0.3, bulge=0.015, flare=1.3, seed=6, rips=0, at=k0 + Vector((-0.02, 0.0, 0.0)), turn=(-4, 0, -16))], **W.seat('upper')))
        parts.append(rg.mesh(mt['rag']))
    if hard:
        iron, nails = FB.nasal_helm()
        for nm, sh_, d in (('helm', iron, 0.0022), ('helm_rivets', [nails], 0.0014)):
            ob = S(nm, 0.002, d, '#4b4642', False).add(*sh_).mesh(mt['iron'], wear=0.005)
            ob.matrix_world = H
            parts.append(ob)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig


def lerp_u(a, b, t):
    return a + (b - a) * t


def captain(W, S, mt, seed):
    """What marks the leader: a pelt over a torn cloak, and the standard lashed to the back with what was taken."""
    fr, hf = W.fr, W.hf
    wool = G.cloth('captain_cloak', color='#43372a', blood=0.25, mud=2.0, grime=0.8, seed=15)
    fur = G.hair('captain_fur', '#54453a', seed=16, flow='down')
    slate = G.paint_over_steel('kettle_slate', paint='#64727c', steel_color='#5a5d60', chip=0.55, seed=10)
    bone = G.cloth('bone', color='#b9ae95', blood=0.15, mud=0.0, grime=0.9, kind='bone', seed=11)
    oxblood = G.cloth('company_rag', color='#551714', blood=0.15, mud=0.0, grime=0.6, seed=12)
    cordm = G.cloth('cord', color='#3d3327', blood=0.0, mud=0.0, seed=13)
    parts = []
    oy = float(fr.joints['sh_l'][1] + fr.joints['sh_r'][1]) / 2.0 + 0.02
    oy_nk = float(fr.from_upper(np.array((0.0, 0.01, 1.53 * hf), np.float32))[1])

    # ---------------------------------------------------------------- the cloak: hung wide behind him to the calves, torn
    back = [W.on(90.0, z * hf, 0.035, 'world')[0] for z in (1.36, 1.2, 1.0, 0.9)]
    ys, yh = back[0].y, max(p.y for p in back[1:])
    cl = [FM.cloth(0.54, 1.12 * hf, folds=5, depth=0.042, thick=0.02, tatter=0.17, bulge=-0.01, flare=1.72, seed=5, rips=2, lean=0.03, arc=-0.06,
                   at=(0.0, max(ys, yh - 0.03 * hf) + 0.012, 1.42 * hf), turn=(4.0, 0.0, 0.0))]
    parts.append(S('cloak', 0.012, 0.0036, '#3d3428').add(*cl).mesh(wool))

    # ---------------------------------------------------------------- the pelt: rows of locks, the lowest first
    def up(a):                              # it rides up before the breast, where it is tied
        return 0.05 * hf * max(0.0, -math.sin(math.radians(a))) ** 2.0
    base, on = W.hang([12.0 * k for k in range(30)], 1.55 * hf, 1.375 * hf, 0.036, space='world', oy=oy_nk, rows=6, closed=True, flare=0.012, fold=0.012, thick=0.03,
                      collar=(0.1 * fr.head_scale + 0.024, 0.42), seed=4, over=1.7, hem=up)
    fu = S('pelt', 0.006, 0.0028, '#4b3d2e').add(*base)
    for i, (z, L, d, m) in enumerate(((1.378, 0.115, 0.024, 58), (1.402, 0.1, 0.023, 56), (1.428, 0.092, 0.023, 52), (1.456, 0.086, 0.022, 48), (1.484, 0.078, 0.022, 42), (1.512, 0.066, 0.02, 36), (1.542, 0.05, 0.019, 28))):
        fu.add(*FB.tufts([on(q, z * hf + up(q) * (1.55 - z) / 0.17, 0.0) for q in (360.0 * (k + 0.5 * (i % 2)) / m for k in range(m))], L, d, seed=i, curl=0.5, down=0.68 + 0.05 * i, blend=0.003))
    # the beast's forelegs, tied across his breast and hanging
    for s_, a0, z1 in ((-1.0, -112.0, 1.19), (1.0, -66.0, 1.1)):
        q = [on(a0, 1.5 * hf, 0.0)[0]] + [W.on(a0 - s_ * 8.0 * k, lerp_u(1.42, z1, k / 3.0) * hf, 0.066 - 0.004 * k, 'world')[0] for k in range(4)]
        fu.add(PD.group([FB.limb(q, [(0.066, 0.05, 0.05), (0.06, 0.044, 0.05), (0.05, 0.038, 0.05), (0.04, 0.034, 0.04), (0.046, 0.04, 0.04)], blend=0.006),
                         *FB.tufts([(q[2].lerp(q[3], t) + Vector((sd * 0.018, -0.008, 0.0)), Vector((sd, -0.7, 0.0))) for t in (0.0, 0.4, 0.8) for sd in (-1.0, 1.0)], 0.05, 0.017, seed=30, curl=0.3, down=0.85),
                         PD.ball(tuple(q[4] + Vector((0, -0.004, -0.016))), (0.056, 0.048, 0.05), blend=0.008),
                         *[PD.ball(tuple(q[4] + Vector((x, -0.016, -0.036 - 0.004 * (abs(x) < 0.012)))), (0.017, 0.022, 0.026), blend=0.003) for x in (-0.021, -0.007, 0.007, 0.021)]], blend=0.004))
    parts.append(fu.mesh(fur))

    # ---------------------------------------------------------------- the standard on the back
    yb = yh + 0.045                         # clear of the cloak
    foot, tip = Vector((0.03, yb + 0.03, 0.9 * hf)), Vector((0.05, yb + 0.09, min(2.24 * hf, 2.06)))
    up = (tip - foot).normalized()
    side = (Vector((1, 0, 0)) - up * up.x).normalized()
    fwd = up.cross(side)
    cb = foot + (tip - foot) * 0.8
    out = -fwd                              # toward the viewer
    L = (tip - foot).length
    pole = S('std_wood', 0.003, 0.0026, '#4a3a2a')
    pole.add(FB.limb([foot, foot.lerp(tip, 0.35) + side * 0.004, foot.lerp(tip, 0.7) - side * 0.003, tip - up * 0.04], [0.038, 0.037, 0.035, 0.03]),
             *[PD.ball(foot.lerp(tip, t) + side * s * 0.012 + out * 0.01, 0.026, blend=0.008) for t, s in ((0.55, 1), (0.68, -1), (0.9, 1))],
             FB.limb([cb - side * 0.29 + up * 0.012, cb - side * 0.1, cb + side * 0.1, cb + side * 0.28 - up * 0.008], [0.026, 0.03, 0.03, 0.024], blend=0.003),
             PD.ball(cb - side * 0.29 + up * 0.012, 0.034, blend=0.004), PD.ball(cb + side * 0.28 - up * 0.008, 0.032, blend=0.004))
    parts.append(pole.mesh(mt['wood']))

    # its tip: a skull on the pole, tipped back to stare down at you
    R = A.frame(up, back=tuple(fwd)).to_3x3() @ Matrix.Rotation(math.radians(-32.0), 3, 'X')
    turn = tuple(math.degrees(a) for a in R.to_euler('XYZ'))
    bn = S('std_bone', 0.004, 0.0018, '#b9ae95')
    bn.add(PD.group([
        PD.ball((0, 0.012, 0.03), (0.122, 0.146, 0.116)), PD.ball((0, -0.03, 0.044), (0.106, 0.07, 0.07), blend=0.02),     # the cranium, the brow
        PD.ball((0.034, -0.046, 0.004), (0.036, 0.03, 0.024), pair=True, blend=0.012), PD.ball((0, -0.046, -0.02), (0.062, 0.05, 0.05), blend=0.014),
        FB.limb([(-0.045, -0.048, 0.034), (-0.018, -0.062, 0.031), (0.018, -0.062, 0.031), (0.045, -0.048, 0.034)], [0.015, 0.017, 0.017, 0.015], blend=0.014),
        PD.cut(PD.ball((0.024, -0.072, 0.014), (0.034, 0.05, 0.032), turn=(0, 14, 0)), blend=0.004), PD.cut(PD.ball((-0.024, -0.072, 0.014), (0.034, 0.05, 0.032), turn=(0, -14, 0)), blend=0.004),
        PD.cut(PD.slab([(-0.009, -0.016), (0.009, -0.016), (0.0, 0.006)], 0.05, on='xz', at=(0, -0.075, 0)), blend=0.002),
        PD.group([FB.limb([(-0.044, 0.008, -0.012), (-0.036, -0.026, -0.046), (0.0, -0.057, -0.06), (0.036, -0.026, -0.046), (0.044, 0.008, -0.012)], [0.014, 0.02, 0.027, 0.02, 0.014])], blend=0.004),
        *[PD.ball((x, -0.0685 + 1.2 * abs(x) ** 1.6, -0.041), (0.0088, 0.012, 0.016), blend=0.0008) for x in (-0.024, -0.0145, -0.005, 0.005, 0.0145, 0.024)],
        PD.raise_(FB.limb([(0.02, -0.03, 0.09), (0.034, 0.0, 0.088), (0.03, 0.04, 0.08)], [(0.004, 0.004, 0.05)] * 3), by=-0.004, blend=0.003)], blend=0.006,
        at=tuple(tip + up * 0.022), turn=turn))
    e2 = cb - side * 0.24
    bc = e2 - up * 0.2 + out * 0.012
    for k, tilt in enumerate((0.55, -0.5)):         # two long bones, crossed, on a cord
        d = (up + side * tilt).normalized()
        o = out * (0.018 * k)
        a, b = bc - d * 0.105 + o, bc + d * 0.105 + o
        s2 = d.cross(out).normalized()
        bn.add(PD.group([FB.limb([a, a.lerp(b, 0.3), a.lerp(b, 0.7), b], [0.028, 0.02, 0.02, 0.03], blend=0.006),
                         *[PD.ball(e + s2 * q * 0.014 + d * w * 0.006, 0.03, blend=0.006) for e, w in ((a, -1), (b, 1)) for q in (-1, 1)]], blend=0.006))
    parts.append(bn.mesh(bone, wear=0.005))

    # a strip of the company's oxblood, torn off one of yours
    yaw = 0.0
    rg = S('std_rag', 0.004, 0.0026, '#551714')
    rg.add(FM.cloth(0.2, 0.4 * hf, folds=3, depth=0.014, thick=0.011, tatter=0.42, bulge=0.0, flare=1.08, seed=8, rips=1, at=tuple(cb + out * 0.028 + up * 0.004), turn=(-3, 0, yaw)),
           FB.limb([cb - side * 0.1 + out * 0.02, cb + out * 0.03, cb + side * 0.1 + out * 0.02], [0.034, 0.037, 0.034], blend=0.004))
    parts.append(rg.mesh(oxblood))

    # cords: the crossbar's lashing, the bones', the hat's strap; the straps that hold the pole are the baldric's leather
    e1 = cb + side * 0.235
    hc = e1 - up * 0.2 + out * 0.03
    co = S('std_cord', 0.0015, 0.0018, '#3d3327')
    for q in (-1.0, 1.0):
        ring = [cb + side * (0.024 * math.cos(t) * 1.0) * q + up * (0.03 * math.cos(t)) + out * (0.027 * math.sin(t)) for t in [2 * math.pi * k / 12 for k in range(12)]]
        for w in (-0.008, 0.0, 0.008):
            co.add(FB.limb([p + side * w * q * -1 for p in ring] + [ring[0] + side * w * q * -1], 0.009, blend=0.001))
    co.add(*FB.rope([e2 + up * 0.022, e2 + out * 0.016, bc + up * 0.06], 0.012), *FB.rope([e1 + up * 0.02, e1 + out * 0.014, hc + up * 0.09], 0.012))
    for p in (e1, e2):
        co.add(PD.group([FM.ring(w, 0.02, 0.02, 0.009, 0.01, n=10) for w in (-0.009, 0.0, 0.009)], blend=0.001, **FM.seat(p, side)))
    for t in (0.13, 0.27):                  # lashed to the back
        co.add(PD.group([FM.ring(w, 0.023, 0.023, 0.012, 0.011, n=10) for w in (-0.012, 0.0, 0.012)], blend=0.001, **FM.seat(foot.lerp(tip, t), up)))
    parts.append(co.mesh(cordm))

    # and a Karsk kettle hat by its strap, seen in profile
    iron, nails = FB.kettle_hat()
    hm = Matrix.Translation(hc) @ A.frame((side * 0.85 + out * 0.4 - up * 0.3).normalized(), back=tuple(up))
    for nm, sh_, d, m in (('hat', iron, 0.0024, slate), ('hat_rivets', [nails], 0.0014, mt['iron'])):
        ob = PD.Sculpt(FAMILY, nm, blend=0.002, detail=d, color='#56626b').add(*sh_).mesh(m, wear=0.005)
        ob.matrix_world = hm
        parts.append(ob)
    return parts


# ------------------------------------------------------------------------------------------------ the old kit's helpers
# What other assets still call while they are being remodelled (their old meshes, not the brigands'): lower, belt,
# gambeson, neck_rag, band. Delete each once nothing outside this file names it.
from gb import garb as GB  # noqa: E402


def lower(D, fr, mt, parts, wraps=True, shoe_top=0.1):
    """From the belt down: breeches, leg wraps up the calves, turnshoes."""
    hf = fr.hf
    parts.append(D.layer('breeches', mt['breeches'], lambda P: np.full(len(P), 0.0035, np.float32),
                         lambda P: np.maximum(D.heights(0.1, 1.0)(P), -D.arms(1.2)(P)), inner=0.002, tris=9000))
    if wraps:
        parts.append(D.layer('wraps', mt['wraps'], GB.wraps(fr),
                             lambda P: np.maximum(D.heights(0.09, 0.44)(P), -D.arms(1.2)(P)), inner=-0.0015,
                             feather=0.002, floor=0.9, tris=7000))
    parts.append(D.layer('shoes', mt['shoes'], lambda P: np.full(len(P), 0.0045, np.float32),
                         lambda P: np.maximum(D.heights(-0.02, shoe_top)(P), -D.arms(1.2)(P)), inner=-0.001,
                         tris=6000, smooth=40))
    return hf


def belt(D, fr, z, mat, buckle, parts, clear=0.02):
    """A raw-leather belt at height z (m), an iron buckle before; returns its ring (points, normals)."""
    bp, bn = D.ring(z, clear, n=56)
    parts += A.strap('belt', bp, bn, 0.04, 0.006, mat, closed=True)
    front = min(range(len(bp)), key=lambda i: bp[i].y)
    parts.append(K.rbox('buckle', (0.048, 0.012, 0.052), (bp[front].x - 0.02, bp[front].y - 0.009, z), buckle,
                        bev=0.005))
    return bp, bn


def mask_ends(name, H, knot, mat, lengths=(0.075, 0.1), r=0.0065):
    """A rag mask's two knotted ends hanging behind the head, from its knot (info['knot'], head space)."""
    k = Vector(H @ knot)
    parts = []
    for s, ln in zip((-1.0, 1.0), lengths):
        parts.append(GB.cord(name, [k, k + Vector((0.012 * s, 0.025, -0.35 * ln)), k + Vector((0.02 * s, 0.035, -ln))],
                             r, mat))
    return parts


def neck_rag(name, H, mat, seed=0):
    """The mask pulled down: the rag rolled round the neck under the jaw."""
    c = H @ Vector((0.0, 0.004, -0.165))
    ax = (H.to_3x3() @ Vector((0.0, 0.08, 1.0))).normalized()
    s = float(np.cbrt(abs(H.to_3x3().determinant())))
    ring = A.torus(name, (0.0, 0.0, 0.0), 0.066 * s, 0.017 * s, mat, sx=1.0, sy=1.12, seg=36, rseg=10, lumpy=0.22,
                   seed=seed, rz=0.014 * s, folds=0.004)
    A.place(ring, c, A.frame(ax, back=(0.0, 1.0, 0.0)))
    return ring


def band(fr, D, z0, z1):
    """Between a height z0 of the posed figure (a hem, from the hips down) and a height z1 of the upright upper body (a
    collar, which goes with the upper body when the spine is bent), on the male anchor's scale."""
    if fr.spine is None:
        return D.heights(z0, z1)
    hf = fr.hf
    return lambda P: np.maximum(z0 * hf - P[:, 2], fr.to_upper(P)[:, 2] - z1 * hf)


def gambeson(D, fr, mt, parts, skirt_to=0.72, sleeve=0.55):
    """The quilted gambeson: the trunk and the sleeves to `sleeve` of the forearm, its skirt split front and back and
    flaring over the hips down to `skirt_to` (on the male anchor's scale)."""
    hf = fr.hf
    drop = fr.spine[2] if fr.spine is not None else 0.0
    J = fr.joints

    def region(P):
        r = np.maximum(band(fr, D, 0.86, 1.545)(P), -D.hands(cuff=0.03)(P))
        for s in 'lr':      # the sleeves end part-way down the forearm, raggedly
            el, wr = J['el_' + s], J['wr_' + s]
            u = (wr - el) / np.linalg.norm(wr - el)
            past = (P - el) @ u - sleeve * float(np.linalg.norm(wr - el))
            near = GB.seg_dist(P, el, wr + u * 0.1) < 0.075
            r = np.where(near & (past > 0), np.maximum(r, past), r)
        return r
    parts.append(D.layer('gambeson', mt['gambeson'], GB.quilted(fr), region, inner=0.003, tris=14000, smooth=45))
    _, tf95, tb95 = (float(x) for x in fr.torso(0.95))
    hr = fr.hips() + 0.016
    sy = ((tf95 + tb95) / 2.0 + 0.016) / hr
    oy = (tb95 - tf95) / 2.0

    def skirt_j(i, a):
        return (-0.0035 * math.exp(-(math.sin(a * 13.0) / 0.3) ** 2) + 0.005 * math.sin(a * 5.0 + i),
                0.012 * math.sin(a * 7.0 + 2.0) if i == 0 else 0.0)
    for arc in ((-82.0, 82.0), (98.0, 262.0)):
        sk = K.lathe('gambeson_skirt', [(hr + 0.034, skirt_to * hf - drop), (hr + 0.016, 0.8 * hf - drop),
                                        (hr, 0.9 * hf - drop), (hr - 0.012, 0.985 * hf - drop)],
                     mt['gambeson'], seg=24, sy=sy, loc=(0.0, oy, 0.0), arc=arc, cap_bottom=False, cap_top=False,
                     jitter=skirt_j)
        A.solid(sk, 0.009)
        K.subsurf(sk, 1)
        parts.append(sk)
