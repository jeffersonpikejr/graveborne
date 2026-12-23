"""DESERTER: the furthest gone, alone on the road. Modelled in Claude 3D Builds.

Brief: the Shieldman's slate tabard with the Crown's device cut out of it with a knife, belted over a stained quilted
jack; no coif, so the face shows; a dented, rusting kettle hat, worn, or slung behind the shoulder by its strap; a
bedroll across the back, a water skin and a pouch: all he owns. Wary, the weight back, the right fist low, the left hand
out. At 45 px a Deserter is the slate tabard with its black hole, and the hat's brim.

Built on the Karsk kit's materials (gb/karsk.py) and the brigand kit's shapes (gb/forms_brigands.py) and look pool
(brigand.py), written into art/builds/deserter. Both forms, two looks each: the hat worn (1), or slung (2).

No weapon is modelled: the axe is the 2D layer art/weapons keeps, and the right fist is closed where its haft is (pose()).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import grit as G
from gb import karsk as KK
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

import brigand as BR

FIG_SCALE = BR.FIG_SCALE
FAMILY = 'deserter'

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'foe_deserter_{_n}_{_f}'] = dict(sex=_sex, n=_n)

GRIP_DIR = (-0.3, -0.5, -0.81)      # how the low right fist is turned: what it holds runs down and forward


def pose(sex):
    """Wary: the left foot forward, the weight back on the right; the right fist low, the left hand out before
    the body."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=4.0, pivot=1.0, drop=0.03 * hf, stride=0.15 * hf, spread=0.1)
    J = fr.joints
    sh_l, sh_r = J['sh_l'], J['sh_r']
    fr.reach('r', (sh_r[0] - 0.09, sh_r[1] - 0.09 * hf, 0.93 * hf), pole=(-0.5, 0.5, -1.0),
             grip=np.array(GRIP_DIR, np.float32) / np.linalg.norm(GRIP_DIR))
    fr.reach('l', (sh_l[0] + 0.05, sh_l[1] - 0.24 * hf, 1.06 * hf), pole=(0.6, 0.3, -1.0))
    return fr


def head_frame(sex, portrait=False):
    return pose(sex).head_frame(portrait)


CROWN = [(-0.058, -0.05), (0.052, -0.058), (0.05, -0.02), (0.084, 0.048), (0.036, 0.018), (0.022, 0.032), (0.004, 0.074), (-0.016, 0.03), (-0.034, 0.012), (-0.082, 0.056), (-0.056, -0.012)]


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: the head's look; by default the variant's own, from the enemy pool."""
    sex = v.get('sex', 'male')
    n = v.get('n', 1)
    form = 'm' if sex == 'male' else 'f'
    M.set_mode(revenant=False)
    fr = pose(sex)
    hf = fr.hf
    W = FB.Wearer(fr)
    drop = W.drop
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    if look is None:
        look = BR.look_for(form, 50 + n)
    mt = KK.materials()
    skin = G.skin(f'dsrt_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    roll = G.cloth('bedroll', color='#6a5c40', blood=0.1, mud=1.2, grime=0.9, seed=10)
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#6b5f49', by_form=True):
        return PD.Sculpt(FAMILY, f'{name}_{form}' if by_form else name, blend=blend, detail=detail, color=color)

    # ---------------------------------------------------------------- from the belt down
    parts.append(S('breeches', 0.008, 0.003, '#4a3f30').add(*W.breeches(seed=33)).mesh(mt['breeches']))
    parts.append(S('wraps', 0.003, 0.0026, '#655c4b').add(*W.leg_wraps(seed=35)).mesh(mt['wraps']))
    parts.append(S('shoes', 0.004, 0.0026, '#33261b').add(*W.turnshoes(seed=32)).mesh(mt['shoes']))

    # ---------------------------------------------------------------- the stained jack, its padded collar turned up
    jk = S('jack', 0.005, 0.0028).add(W.core(), *W.quilted_trunk(0.013))
    for side in 'rl':
        jk.add(*W.sleeve(side, (0.017, 0.019, 0.017, 0.014), end=0.93, seed=14), W.armhole(side))
        a, b, c = W.arm(side)
        q = fr.f['arm'][3] + 0.018
        L = (c - b).length
        jk.add(PD.group([FM.ring(L * 0.93, q, q, 0.022, 0.018, n=14, blend=0.004)], **FM.seat(b, c - b)))
    jk.add(*W.skirt(0.79, ((-84, 84), (96, 264)), clear=0.014, tatter=0.05, bind=0.018, seed=16))
    rn = fr.f['neck'] + 0.05
    jk.add(PD.group([FM.ring(1.535 * hf, rn, rn, 0.075, 0.026, -66, 246, n=18, wave=lambda a: 0.02 * math.sin(math.radians(a))),
                     FM.ring(1.565 * hf, rn + 0.005, rn + 0.004, 0.026, 0.03, -64, 244, n=18, wave=lambda a: 0.024 * math.sin(math.radians(a)), blend=0.003)], **W.seat('upper')))
    parts.append(jk.mesh(mt['stained']))

    # ---------------------------------------------------------------- the tabard, the device cut out of its breast
    wdef = 0.0 if sex == 'male' else 0.02
    zb = (1.04 + 1.3 * wdef) * hf
    tb = S('tabard', 0.004, 0.0026, '#56626b')
    fronts, backs, at = W.tabard(0.188 * hf, 0.7, 0.032, belt=(zb, 0.024), tatter=0.12, seed=3)
    zc = 1.232 * hf
    yc = at(0.0, zc).y
    hole = PD.cut(PD.slab([(x * 1.12, z * 1.12) for x, z in CROWN], 0.07, on='xz', at=(0.0, yc + 0.012, zc)), blend=0.002)
    fray = [FB.limb([at(dx, zc + dz, lift=-0.007), at(dx + ex, zc + dz + ez, lift=0.0), at(dx + 1.6 * ex, zc + dz + 2.1 * ez, lift=0.004)], [0.009, 0.007, 0.004], blend=0.002)
            for dx, dz, ex, ez in ((-0.05, 0.022, 0.008, -0.02), (0.034, 0.03, 0.002, -0.026), (0.064, -0.034, -0.018, -0.004), (-0.02, -0.062, 0.004, 0.02))]
    tb.add(PD.group([PD.group(fronts, blend=0.006), hole, *fray], blend=0.002, **W.seat('lower')), PD.group(backs, blend=0.006, **W.seat('lower')))
    q = 0.07                                # the neck's edge, turned under
    tb.add(PD.group([FB.limb([at(x, (1.43 + 0.05 * (x / 0.074) ** 2) * hf, lift=-0.004) for x in (-q, -0.05, -0.026, 0.0, 0.026, 0.05, q)], 0.017, blend=0.004)], **W.seat('lower')))
    parts.append(tb.mesh(mt['tabard']))
    ln = S('lining', 0.004, 0.003, '#1b1815')          # behind the hole, the black of its lining
    ln.add(PD.group([FB.limb([at(x, zc + z, lift=-0.0205) for z in (0.11, 0.05, 0.0, -0.05, -0.1)], (0.034, 0.007, 0.02)) for x in (-0.1, -0.075, -0.05, -0.025, 0.0, 0.025, 0.05, 0.075, 0.1)], blend=0.004, **W.seat('lower')))
    parts.append(ln.mesh(G.cloth('deserter_lining', color='#15120f', blood=0.0, mud=0.0, grime=0.6, seed=18)))

    # ---------------------------------------------------------------- leather and iron: belt, pouch, the roll's strap and ties
    lt = S('leather', 0.0025, 0.0024, '#4a3626')
    ir = S('iron', 0.002, 0.0018, '#3a3a3c')
    bl, front = W.belt(zb, 0.041, 0.048)
    lt.add(*bl)
    ir.add(FB.buckle(front + Vector((-0.012, -0.009, 0.0)), 0.0, 0.056, 0.06))
    lt.add(FB.limb([front + Vector((0.024, -0.008, 0.0)), front + Vector((0.055, -0.012, -0.02)), front + Vector((0.066, -0.02, -0.09)), front + Vector((0.06, -0.026, -0.16))],
                   [(0.034, 0.011, 0.034), (0.033, 0.011, 0.034), (0.03, 0.01, 0.03), (0.024, 0.009, 0.02)]))
    p, _n = W.on(-52.0, zb - 0.075 * hf, 0.07)
    lt.add(FM.pouch(p, 38.0, 0.088, 0.098, 0.048, blend=0.002))

    def way(a):                             # the strap's height at angle a: over the right shoulder, clear of the hole
        return min(1.275 + 0.21 * math.cos(math.radians(a - 210.0)), 1.43) * hf
    clear = 0.05
    loop = W.loop(0.0, clear, 24, 'lower', wave=way, smooth=4)
    lt.add(PD.group([FB.limb(loop, (0.015, 0.015, 0.04))], **W.seat('lower')))
    q = [W.world(x, 'lower') for x in loop]
    riv = []
    for i in (18, 19, 21):
        out = Vector((q[i].x, q[i].y, 0.0)).normalized()
        riv.append(q[i] + out * 0.009)
    ir.add(FM.rivets(riv, 0.013))

    # ---------------------------------------------------------------- the bedroll across the back
    e = 0.078
    lo, on_lo = W.on(42.0, way(42.0), 0.055 + e)
    hi, on_hi = W.on(152.0, way(152.0), 0.055 + e)
    ax = (hi - lo).normalized()
    lo, hi = lo - ax * 0.07, hi + ax * 0.07
    L = (hi - lo).length
    seat = FM.seat(lo, ax)
    rl = S('bedroll', 0.004, 0.0028, '#6a5c40')
    spiral = []
    for end, sg in ((0.0, -1.0), (L, 1.0)):
        pts = []
        for k in range(30):
            t = k / 29
            r, a = FB.lerp(e - 0.008, 0.01, t), 2 * math.pi * 2.6 * t
            pts.append((r * math.cos(a), r * math.sin(a), end + sg * 0.004 * (1 - t)))
        spiral.append(FB.limb(pts, (0.017, 0.017, 0.02), blend=0.0015))
    rl.add(PD.group([FB.limb([(0, 0, 0.008), (0.003, 0, L * 0.25), (0, 0.002, L * 0.5), (0.002, 0, L * 0.75), (0, 0, L - 0.008)], [(2 * e, 2 * e, 0.02), 2 * e - 0.006, 2 * e + 0.006, 2 * e - 0.006, (2 * e, 2 * e, 0.02)]), *spiral,
                     FB.limb([(-0.012, -e + 0.001, 0.0), (-0.004, -e - 0.002, L * 0.5), (-0.012, -e + 0.001, L)], 0.018, blend=0.004),          # the blanket's edge
                     *[PD.raise_(FB.limb([(e * math.cos(a), e * math.sin(a), L * t0), (e * math.cos(a + 0.4), e * math.sin(a + 0.4), L * (t0 + 0.12)), (e * math.cos(a + 0.5), e * math.sin(a + 0.5), L * (t0 + 0.24))], 0.022), by=-0.005, blend=0.014)
                       for a, t0 in ((0.4, 0.2), (1.8, 0.55), (3.6, 0.3), (4.9, 0.1), (5.2, 0.6))]], blend=0.004, **seat))
    parts.append(rl.mesh(roll))
    for t in (0.24, 0.76):
        r = e + 0.002
        lt.add(PD.group([FM.ring(L * t, r, r, 0.026, 0.012, n=18), FM.ring(L * t + 0.03, r, r, 0.012, 0.011, n=18), PD.ball((0.0, -r - 0.006, L * t + 0.012), (0.026, 0.018, 0.03), blend=0.003)], blend=0.002, **seat))
    # a water skin at the left hip
    p, _n = W.on(-8.0, zb - 0.13 * hf, 0.055)
    lt.add(PD.group([FB.limb([(0, 0, 0.075), (0, 0, 0.03), (0.004, 0, -0.03), (0.006, 0, -0.07)], [(0.03, 0.028, 0.03), (0.075, 0.05, 0.05), (0.115, 0.068, 0.07), (0.085, 0.055, 0.05)], blend=0.01), PD.ball((0, 0, 0.09), (0.034, 0.034, 0.022), blend=0.003),
                     FB.limb([(-0.045, -0.02, 0.0), (-0.05, 0.0, 0.05), (-0.02, 0.012, 0.13)], 0.011), FB.limb([(0.05, -0.02, 0.0), (0.05, 0.0, 0.05), (0.02, 0.012, 0.13)], 0.011),
                     FM.ring(-0.002, 0.056, 0.034, 0.016, 0.009, n=14, blend=0.002)], blend=0.003, **FM.upright(p, 82.0)))

    # ---------------------------------------------------------------- hands: the right closed, the left held out open
    sk = S('skin', 0.005, 0.0022, '#94796a')
    for side in 'rl':
        sk.add(W.wrist(side, 0.3), W.hand(side))
    parts.append(sk.mesh(skin))

    # ---------------------------------------------------------------- the kettle hat: worn, or slung behind the left shoulder
    iron, nails = FB.kettle_hat()
    if n == 1:
        hm = FB.hat_on(H)
    else:
        sl = W.J['sh_l']
        spot = sl + Vector((0.07, 0.17, 0.0))
        hm = FB.hat_slung(spot, crown=(0.45, 0.45, 0.77), scale=fr.head_scale * 1.0)
        throat = Vector(H @ Vector((0.0, -0.05, -0.17)))
        cord = S('hat_cord', 0.002, 0.002, '#4a3626')
        cord.add(FB.limb([spot + Vector((-0.05, -0.05, 0.05)), sl + Vector((-0.05, -0.02, 0.1)), sl.lerp(throat, 0.55) + Vector((0, -0.015, 0.05)), throat + Vector((0, -0.03, -0.01))], 0.012))
        parts.append(cord.mesh(mt['leather']))
    for nm, sh_, d, m in (('hat', iron, 0.0024, mt['hat_rust']), ('hat_rivets', [nails], 0.0014, mt['dark'])):
        ob = PD.Sculpt(BR.FAMILY, nm, blend=0.002, detail=d, color='#56626b').add(*sh_).mesh(m, wear=0.005)
        ob.matrix_world = hm
        parts.append(ob)
    parts += [lt.mesh(mt['leather']), ir.mesh(mt['dark'])]
    if head:
        hroot, _ = LK.build_head(look, tag=f'dsrt_{look["id"]}', helm=n == 1)
        hroot.matrix_world = H
        parts.append(hroot)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
