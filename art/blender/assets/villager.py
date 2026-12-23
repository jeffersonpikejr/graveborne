"""VILLAGER. The Protect objective's charge: an unarmed peasant, to be kept alive. Modelled in Claude 3D Builds.

Brief: nobody's soldier. Homespun in layers, everything they own on their back: undyed linen and brown wool, tied with
rope, patched with whatever there was; no iron, no livery, nothing in the hand. Stooped a little, the feet together:
someone who would rather be anywhere else. At 45 px a Villager is a pale skirt or a brown one on two thin legs, soft all
round, with two empty hands or a burden hugged to the chest.

  1 m   a long linen smock, a wool hood pushed back on the shoulders, slack hose, wooden clogs; the hands hanging open
  1 f   a linen kirtle and apron, a fringed shawl drawn across the breast, a kerchief knotted under the chin, clogs
  2 m   a patched brown coat over a linen shirt, a close linen cap, a piece of blanket on the
        shoulders, legs and feet bound in rags; a knotted bundle
  2 f   a brown kirtle over a linen shift, a shoulder shawl, her hair in its knot, bound feet; a willow basket

Built on the company's body (gb/body.py), posed as ever; the clothes are gb/forms_villagers.py, written into
art/builds/villager, one part per material. The heads come from the enemy look pool's far end, dealt as rolled (never a
soldier's face). A villager carries no weapon and none is modelled.
"""
import math

import numpy as np
from mathutils import Vector

from gb import body as BD
from gb import forms as FM
from gb import forms_brigands as FB
from gb import forms_villagers as FV
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'villager'
LOOKS = 300                         # looks.foe(form, LOOKS + n, rough=False)

VARIANTS = {}
for _f, _sex in (('m', 'male'), ('f', 'female')):
    for _n in (1, 2):
        VARIANTS[f'prop_villager_{_n}_{_f}'] = dict(sex=_sex, n=_n)

PAL = dict(linen='#8d8168', bleached='#93896f', wool='#6b5843', umber='#4a3a2a', madder='#5c3a2b', moss='#4f4b3b', dun='#5e5444',
           hose='#574b3a', rag='#7b715b', rope='#8a7a5a', wood='#5a4833', hide='#4a3828')


def pose(sex, n=1):
    """Stooped, the feet near together. 1: the empty hands hanging a little before the hips. 2: both arms round a bundle
    held to the chest (fr.bundle: its centre)."""
    fr = BD.Frame(sex)
    fr.sex = sex
    hf = fr.hf
    fr.hunch(bend=9.0, pivot=1.0, drop=0.025 * hf, stride=0.07 * hf, spread=0.03)
    J = fr.joints
    sh_l, sh_r = J['sh_l'], J['sh_r']
    if n == 2:
        c = np.array((0.0, 0.5 * (sh_l[1] + sh_r[1]) - 0.2 * hf, 1.2 * hf), np.float32)
        fr.reach('l', c + np.array((0.1, -0.1, -0.03), np.float32), pole=(0.9, 0.2, -0.7))
        fr.reach('r', c + np.array((-0.09, -0.11, -0.08), np.float32), pole=(-0.9, 0.2, -0.7))
        fr.bundle = c
    else:
        fr.reach('l', (sh_l[0] + 0.085, sh_l[1] - 0.15 * hf, 0.98 * hf), pole=(0.5, 0.5, -1.0))
        fr.reach('r', (sh_r[0] - 0.08, sh_r[1] - 0.12 * hf, 0.96 * hf), pole=(-0.5, 0.5, -1.0))
    return fr


def head_frame(sex, portrait=False):
    return pose(sex).head_frame(portrait)


def materials():
    """Homespun: undyed linen, brown and dyed wools gone dull, rag, rope, willow, clog wood."""
    def wool(name, hexc, seed, **k):
        return G.cloth(f'vill_{name}', color=hexc, **{**dict(blood=0.05, mud=1.8, grime=0.8), **k}, seed=seed)
    return dict(
        linen=wool('linen', PAL['linen'], 48, blood=0.1), apron=wool('apron', PAL['bleached'], 52, blood=0.0, grime=0.95),
        brown=wool('brown', PAL['wool'], 89, blood=0.1), umber=wool('umber', PAL['umber'], 90), madder=wool('madder', PAL['madder'], 91, mud=0.8),
        moss=wool('moss', PAL['moss'], 92, mud=0.8), dun=wool('dun', PAL['dun'], 98), hose=wool('hose', PAL['hose'], 93, mud=1.0),
        rag=wool('rag', PAL['rag'], 94, mud=0.5), kerchief=wool('kerchief', '#8c826b', 99, mud=0.0, grime=0.85), coif=wool('coif', '#7f745c', 104, mud=0.0, grime=0.95),
        sack=wool('sack', '#9a8b6b', 97, mud=0.6, grime=0.95), rope=wool('rope', PAL['rope'], 96, mud=0.8, grime=0.7),
        thread=wool('thread', '#9c8d6c', 100, blood=0.0, mud=0.4, grime=0.4), hide=G.leather('vill_hide', color=PAL['hide'], mud=1.0, seed=95),
        clog=G.wood('vill_clog', color=PAL['wood'], blood=0.0, seed=101),
        willow=G.leather('vill_willow', color='#6e5636', scuff_c='#8f774c', blood=0.0, mud=0.0, seed=102, crackle=0.1, cells=40.0),
        bread=wool('bread', '#573c26', 103, blood=0.0, mud=0.0, grime=0.7))


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: the head's look; by default the variant's own."""
    sex = v.get('sex', 'male')
    n = v.get('n', 1)
    form = 'm' if sex == 'male' else 'f'
    M.set_mode(revenant=False)
    fr = pose(sex, n)
    hf = fr.hf
    W = FV.Folk(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    if look is None:
        look = LK.foe(form, LOOKS + n, rough=False)
    mt = materials()
    skin = G.skin(f'vill_skin_{look["id"]}', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt'])
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#857a63'):
        return PD.Sculpt(FAMILY, f'{name}{n}_{form}', blend=blend, detail=detail, color=color)

    sk = S('skin', 0.005, 0.0022, '#94796a')
    (smock_1 if n == 1 and form == 'm' else kirtle_1 if n == 1 else coat_2 if form == 'm' else kirtle_2)(W, S, mt, sk, parts, H, look, seed)
    parts.append(sk.mesh(skin))
    if head:
        hroot, _ = LK.build_head(look, tag=f'vill_{look["id"]}', helm=form == 'f' and n == 1)
        hroot.matrix_world = H
        parts.append(hroot)

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig


# ------------------------------------------------------------------------------------------------ the four of them
TOP = 1.425                         # where a garment leaves the shoulders and begins to hang
US = (1.4, 1.35, 1.27, 1.18, 1.115, 1.08, 1.055, 1.03, 0.99, 0.92, 0.82, 0.7)


def smock_1(W, S, mt, sk, parts, H, look, seed):
    """Him, empty-handed: the long smock, the hood pushed back, hose and clogs."""
    hf = W.hf
    parts.append(S('hose', 0.006, 0.0028, '#4a4034').add(*W.stockings(0.013, seed=3)).mesh(mt['hose']))
    parts.append(S('clogs', 0.004, 0.0026, '#7d6647').add(*W.clogs(seed=4)).mesh(mt['clog']))
    rg = S('garters', 0.0025, 0.0024, '#7b715b').add(W.garter('l', 0.1), W.garter('r', 0.14))
    parts.append(rg.mesh(mt['rag']))

    ur = 1.035
    robe = W.robe(TOP, lambda a: 0.555 + 0.012 * math.sin(math.radians(2 * a + 40)), US, clear=0.017, neck=(0.084, 0.105, 0.072),
                  rope=(ur, 0.02), blouse=0.022, flare=0.062, folds=9, depth=0.036, wide=0.33, tatter=0.05, seed=seed)
    sm, sv = S('smock', 0.005, 0.0028).add(*robe.shapes), S('sleeves', 0.005, 0.0028)
    sm.add(*W.gathers(robe, ur, 26, seed=5), *W.pipes(robe, ur, 13, 0.028, seed=3, clear=((-62, 17),)), W.edge(robe, d=0.014, seed=2))
    for side in 'rl':
        sh_, _ = W.loose_sleeve(side, (0.07, 0.073, 0.068, 0.056), end=0.44, seed=11, cuff=None, wrinkles=(3, 4, 1))
        sv.add(*sh_, W.rolled_cuff(side, 0.46, 0.057, 0.056, seed=6))
        sk.add(W.wrist(side, 0.62), W.open_palm(side, curl=0.3 if side == 'l' else 0.42))
    sm.add(W.tear(robe, -62, 0.09, 0.022, 3), W.tear(robe, -128, 0.05, 0.016, -2), W.tear(robe, 20, 0.07, 0.02))
    sm.add(*W.creases(robe, ((-120, W.z(1.3), -80, W.z(1.17)), (-55, W.z(1.32), -95, W.z(1.2)), (-140, W.z(1.22), -105, W.z(1.12)), (-40, W.z(1.2), -72, W.z(1.12)))))
    parts += [sm.mesh(mt['linen']), sv.mesh(mt['linen'])]

    pt, st = S('patch', 0.003, 0.0022, '#5e5444'), S('stitch', 0.001, 0.0016, '#b0a080')
    c, s = W.patch(W.on_shell(robe, -116, W.z(1.175)), 0.08, 0.078, roll=-7, seed=3)
    pt.add(*c), st.add(*s)
    c, s = W.patch(W.on_shell(robe, -62, W.z(0.71)), 0.1, 0.12, roll=6, seed=5)
    pt.add(*c), st.add(*s)
    parts += [pt.mesh(mt['dun']), st.mesh(mt['thread'])]
    parts.append(S('rope', 0.001, 0.002, '#8a7a5a').add(*W.cord_belt(robe, ur, 0.021, seed=4, ends=(0.21, 0.15), a_knot=-88)).mesh(mt['rope']))

    # the hood, pushed back: a short cape on the shoulders and the bag behind the neck
    cape = W.robe(TOP, lambda a: 1.315 + 0.03 * math.sin(math.radians(a)) - 0.012 * math.cos(math.radians(2 * a)), (1.405, 1.38, 1.35), clear=0.03, neck=(0.1, 0.125, 0.085),
                  under=[robe], lift=0.016, cling=(0.05, 0.05), arms=True, flare=0.008, folds=8, depth=0.026, first=0.35, thick=0.014, tatter=0.03, seed=seed + 2, bridge=2)
    hd = S('hood', 0.005, 0.0028, '#4a3a2a').add(*cape.shapes, W.edge(cape, d=0.014, seed=8), *W.cowl(W.z(1.52), 0.112, 0.112, seed=5, d=0.056, y=-0.008))
    hd.add(W.tear(cape, -48, 0.035, 0.018), W.tear(cape, -140, 0.03, 0.014))
    parts.append(hd.mesh(mt['umber']))


def kirtle_1(W, S, mt, sk, parts, H, look, seed):
    """Her, empty-handed: kirtle, apron, the crossed shawl, the kerchief, clogs."""
    parts.append(S('hose', 0.006, 0.0028, '#4a4034').add(*W.stockings(0.012, seed=6)).mesh(mt['hose']))
    parts.append(S('clogs', 0.004, 0.0026, '#7d6647').add(*W.clogs(seed=9)).mesh(mt['clog']))
    ur = 1.09
    us = US + (0.58, 0.48)
    robe = W.robe(TOP, lambda a: 0.39 + 0.012 * math.sin(math.radians(2 * a)), us, clear=0.014, neck=(0.076, 0.1, 0.066), rope=(ur, 0.014), blouse=0.014,
                  flare=0.06, folds=10, depth=0.032, wide=0.36, tatter=0.035, seed=seed + 5)
    kt = S('kirtle', 0.005, 0.0028).add(*robe.shapes, *W.gathers(robe, ur, 28, down=0.13, seed=5), *W.pipes(robe, ur, 15, 0.028, seed=4), W.edge(robe, d=0.014, seed=2))
    sv = S('sleeves', 0.005, 0.0028)
    for side in 'rl':
        sh_, _ = W.loose_sleeve(side, (0.059, 0.066, 0.061, 0.041), end=0.88, seed=21, cuff='band', wrinkles=(3, 5, 4))
        sv.add(*sh_)
        sk.add(W.wrist(side, 0.2), W.open_palm(side, curl=0.38 if side == 'l' else 0.3))
    kt.add(W.tear(robe, -140, 0.07, 0.02, 2), W.tear(robe, -28, 0.05, 0.016, -2))
    parts += [kt.mesh(mt['linen']), sv.mesh(mt['linen'])]

    ap = W.robe(ur + 0.004, lambda a: 0.475 + 0.02 * math.sin(math.radians(3 * a)), (1.075, 1.05, 1.02, 0.98, 0.92, 0.84, 0.75, 0.66, 0.57), clear=0.02, under=[robe], lift=0.006, a0=-139, a1=-41, n=30,
                cling=(0.02, 0.02), flare=0.012, folds=5, depth=0.014, first=0.3, thick=0.011, tatter=0.04, seed=seed + 8)
    aps = S('apron', 0.004, 0.0026, '#a1977f').add(*ap.shapes, W.edge(ap, d=0.012, seed=3, n=24), *W.gathers(ap, ur - 0.004, 13, up=0.004, down=0.12, d=0.012, seed=2, a0=-134, a1=-46), *W.pipes(ap, ur, 5, 0.022, seed=5, a0=-130, a1=-50, clear=((-78, 17),)))
    aps.add(W.tear(ap, -105, 0.06, 0.018, 1))
    parts.append(aps.mesh(mt['apron']))
    pt, st = S('patch', 0.003, 0.0022, '#6b5843'), S('stitch', 0.001, 0.0016, '#b0a080')
    c, s = W.patch(W.on_shell(ap, -78, W.z(0.7)), 0.105, 0.095, roll=8, seed=6)
    pt.add(*c), st.add(*s)
    parts += [pt.mesh(mt['brown']), st.mesh(mt['thread'])]
    parts.append(S('rope', 0.001, 0.002, '#8a7a5a').add(*W.cord_belt(robe, ur, 0.017, lift=0.012, seed=8, ends=(0.2, 0.27), a_knot=-112)).mesh(mt['rope']))
    shawl(W, S, mt['madder'], robe, parts, seed, z_back=1.06, z_arm=1.25, z_front=1.15)
    parts.append(S('kerchief', 0.003, 0.0022, '#a1977f').add(*W.head_cloth(H, look, 'kerchief', seed=3)).mesh(mt['kerchief']))


def shawl(W, S, mat, robe, parts, seed, z_back, z_arm, z_front, color='#6d3f2e', fall=0.13):
    """A wool shawl folded to a triangle: over both shoulders and the upper arms, its point down the back, one side drawn
    across the breast over the other so that its fringed edge runs slantwise from the right shoulder to the left side, `fall`
    lower there."""
    def hem(a):
        back, front = max(0.0, math.cos(math.radians(a - 90.0))), max(0.0, math.cos(math.radians(a + 80.0)))
        return z_arm - (z_arm - z_back) * back ** 3 - (z_arm - z_front) * front ** 3
    neck = (0.09, 0.128, 0.074)
    sh = W.robe(TOP, hem, (1.405, 1.37, 1.33, 1.28), clear=0.027, neck=neck, under=[robe], lift=0.01, n=44, cling=(0.06, 0.03), arms=True, flare=0.014, folds=9,
                depth=0.022, first=0.35, thick=0.014, tatter=0.02, seed=seed + 11, bridge=2)

    def slant(a):
        t = FV.turn_from(a, -142.0) / 100.0             # from the shoulder down to the other side, then along the arm
        return max(1.392 - fall * FV.smooth(0.0, 1.0, t), hem(a) + 0.028)
    lap = W.robe(TOP, slant, (1.405, 1.37, 1.33), clear=0.027, neck=neck, under=[sh], lift=0.006, a0=-142, a1=70, n=30, cling=(0.06, 0.03), arms=True, flare=0.008, folds=5,
                 depth=0.016, first=0.4, thick=0.013, tatter=0.012, seed=seed + 23, bridge=1)
    s = S('shawl', 0.004, 0.0026, color).add(*sh.shapes, W.edge(sh, d=0.013, seed=5), *W.fringe(sh, -180, 180, seed=seed, L=0.05))
    parts.append(s.mesh(mat))
    s = S('shawl_lap', 0.004, 0.0026, color).add(*lap.shapes, W.edge(lap, d=0.013, seed=6, n=30), *W.fringe(lap, -128, 66, seed=seed + 1, L=0.045))
    roll = [lap.at(a, lap.top(a) - 0.004, 0.004)[0] if -138 < a < 66 else sh.at(a, sh.top(a) - 0.002, 0.006)[0] for a in range(-180, 180, 15)]      # turned over at the neck
    s.add(FV.limb(roll + [roll[0]], 0.03, blend=0.006))
    parts.append(s.mesh(mat))
    return sh


def coat_2(W, S, mt, sk, parts, H, look, seed):
    """Him, with a bundle: the patched coat over his shirt, the coif, rags to the knee."""
    legs_2(W, S, mt, parts)
    ur = 1.035
    c = Vector([float(q) for q in W.fr.bundle])
    robe = W.robe(TOP, lambda a: 0.585 + 0.014 * math.sin(math.radians(2 * a + 70)), US, clear=0.02, neck=(0.09, 0.115, 0.076), rope=(ur, 0.022), blouse=0.016,
                  flare=0.055, folds=8, depth=0.027, wide=0.36, thick=0.016, tatter=0.05, seed=seed + 41)
    under = W.robe(0.78, lambda a: 0.535 + 0.01 * math.sin(math.radians(3 * a)), (0.74, 0.68, 0.62, 0.57), clear=0.02, under=[_shrunk(robe, 0.03)], lift=0.0, cling=(0.0, 0.0), flare=0.01, folds=11, depth=0.012,
                   first=0.6, thick=0.011, tatter=0.03, seed=3)
    ln = S('shirt', 0.004, 0.0028).add(*under.shapes, W.edge(under, d=0.012, seed=7))
    co = S('coat', 0.005, 0.0028, '#6b5843').add(*robe.shapes, *W.gathers(robe, ur, 20, d=0.016, seed=6), *W.pipes(robe, ur, 10, 0.026, seed=8, clear=((-58, 17), (-128, 15))), W.edge(robe, d=0.017, seed=4))
    front = W.robe(1.42, 0.6, US, clear=0.02, under=[robe], lift=0.007, a0=-108, a1=-80, n=9, cling=(0.0, 0.0), rope=(ur, 0.03), blouse=0.0, flare=0.004, folds=1, depth=0.004, thick=0.013, tatter=0.03,
                   seed=5)                      # one front lapped over the other
    co.add(PD.group(front.shapes, blend=0.004), FV.limb([front.at(-81, z, 0.0)[0] for z in np.linspace(W.z(1.41), front.hem(-81) + 0.01, 12)], 0.013, blend=0.003))
    st = S('stitch', 0.001, 0.0016, '#b0a080')
    sv = S('sleeves', 0.005, 0.0028, '#6b5843')
    pts = {'dun': S('patch_dun', 0.003, 0.0022, '#5e5444'), 'madder': S('patch_red', 0.003, 0.0022, '#6d3f2e')}
    for side in 'rl':
        sh_, at = W.loose_sleeve(side, (0.074, 0.075, 0.069, 0.053), end=0.84, seed=31, cuff=None, wrinkles=(3, 5, 4), deep=1.15)
        sv.add(*sh_)
        ln.add(W.rolled_cuff(side, 0.86, 0.055, 0.046, seed=9))
        sk.add(W.wrist(side, 0.2))
        if side == 'r':                         # the elbow gone, and mended
            q, s = W.patch(lambda x, y, lift: at(0.86 - y / 0.29, 20.0 - math.degrees(x / 0.08), lift), 0.085, 0.1, roll=5, seed=7)
            pts['dun'].add(*q), st.add(*s)
    q, s = W.patch(W.on_shell(robe, -58, W.z(0.76)), 0.11, 0.12, roll=-7, seed=2)
    pts['madder'].add(*q), st.add(*s)
    q, s = W.patch(W.on_shell(robe, -128, W.z(0.7)), 0.09, 0.1, roll=9, seed=4)
    pts['dun'].add(*q), st.add(*s)
    # a piece of old blanket worn over the shoulders, open before
    cape = W.robe(TOP, lambda a: 1.325 - 0.02 * math.cos(math.radians(a - 20.0)) - 0.05 * max(0.0, math.sin(math.radians(a))) ** 2, (1.405, 1.375), clear=0.036, neck=(0.1, 0.12, 0.085), under=[robe], lift=0.021,
                  a0=-68, a1=246, n=40, cling=(0.05, 0.05), arms=True, flare=0.006, folds=8, depth=0.024, first=0.35, thick=0.015, tatter=0.035, seed=seed + 60, bridge=2)
    bl = S('blanket', 0.005, 0.0028, '#5e5444').add(*cape.shapes, W.edge(cape, d=0.014, seed=9))
    roll = [cape.at(a, cape.top(a) - 0.004, 0.004)[0] for a in range(-68, 247, 13)]
    bl.add(FV.limb(roll, [0.022] + [0.034] * (len(roll) - 2) + [0.022], blend=0.006), W.tear(cape, -34, 0.04, 0.018), W.tear(cape, -152, 0.03, 0.014))
    parts.append(bl.mesh(mt['dun']))
    parts += [ln.mesh(mt['linen']), co.mesh(mt['brown']), sv.mesh(mt['brown'])]
    parts.append(S('rope', 0.001, 0.002, '#8a7a5a').add(*W.cord_belt(robe, ur, 0.021, lift=0.006, seed=5, ends=(0.2, 0.15), a_knot=-64)).mesh(mt['rope']))
    parts.append(S('coif', 0.003, 0.0022, '#a1977f').add(*W.head_cloth(H, look, 'coif', clear=0.0095, seed=4)).mesh(mt['coif']))

    bd, at = FV.sack(c, seed=6)
    q, s = W.patch(at, 0.075, 0.07, roll=-12, seed=8)
    pts['dun'].add(*q), st.add(*s)
    parts.append(S('bundle', 0.004, 0.0026, '#9a8b6b').add(*bd).mesh(mt['sack']))
    parts += [p.mesh(mt[k]) for k, p in pts.items()] + [st.mesh(mt['thread'])]
    cradle(W, sk, c)


def _shrunk(sh, by):
    """The inside of a shell: what a layer worn under it may fill."""
    q = FV.Shell(sh.axis, sh.deg, sh.Z.copy(), sh.R - by, sh.thick, sh.closed, [])
    q.Z[-1] -= 0.2
    return q


def cradle(W, sk, c):
    """Both hands on what is held to the chest: the left across its front, the right under it."""
    sk.add(W.open_palm('l', (-0.94, -0.1, -0.3), (0.0, 1.0, 0.15), curl=0.34, spread=1.2),
           W.open_palm('r', (0.95, -0.05, -0.02), (0.0, 0.75, 0.66), curl=0.4, spread=1.1))


def legs_2(W, S, mt, parts):
    """Wrapped to the knee and shod in rags."""
    parts.append(S('breeches', 0.008, 0.003, '#4a4034').add(*W.breeches(0.014, seed=33)).mesh(mt['hose']))
    rag, sole, thong = W.foot_rags(seed=12)
    parts.append(S('rags', 0.003, 0.0026, '#7b715b').add(*W.leg_wraps(0.1, 0.96, seed=36), *rag).mesh(mt['rag']))
    parts.append(S('hide', 0.002, 0.0022, '#4a3828').add(*sole, *thong).mesh(mt['hide']))


def kirtle_2(W, S, mt, sk, parts, H, look, seed):
    """Her, with a basket: a brown kirtle over the linen shift, the shawl, bound feet."""
    legs_2(W, S, mt, parts)
    ur = 1.09
    c = Vector([float(q) for q in W.fr.bundle])
    us = US + (0.57,)
    robe = W.robe(TOP, lambda a: 0.455 + 0.014 * math.sin(math.radians(2 * a + 50)), us, clear=0.016, neck=(0.076, 0.1, 0.066), rope=(ur, 0.016), blouse=0.012, flare=0.055, folds=9, depth=0.032, wide=0.36,
                  thick=0.015, tatter=0.045, seed=seed + 46)
    under = W.robe(0.66, lambda a: 0.4 + 0.01 * math.sin(math.radians(3 * a)), (0.6, 0.54, 0.48, 0.43), clear=0.02, under=[_shrunk(robe, 0.03)], lift=0.0, cling=(0.0, 0.0), flare=0.012, folds=11, depth=0.012, first=0.6, thick=0.011,
                   tatter=0.025, seed=8)
    ln = S('shift', 0.004, 0.0028).add(*under.shapes, W.edge(under, d=0.012, seed=7))
    kt = S('kirtle', 0.005, 0.0028, '#6b5843').add(*robe.shapes, *W.gathers(robe, ur, 26, down=0.13, d=0.015, seed=7), *W.pipes(robe, ur, 14, 0.029, seed=6, clear=((-64, 16),)), W.edge(robe, d=0.016, seed=4), W.tear(robe, -118, 0.08, 0.022, 2), W.tear(robe, -40, 0.05, 0.018))
    for side in 'rl':
        sh_, _ = W.loose_sleeve(side, (0.059, 0.065, 0.06, 0.047), end=0.62, seed=41, cuff=None, wrinkles=(3, 5, 2))
        ln.add(*sh_, W.rolled_cuff(side, 0.64, 0.046, 0.05, seed=5))
        sk.add(W.wrist(side, 0.45))
    parts += [ln.mesh(mt['linen']), kt.mesh(mt['brown'])]
    pt, st = S('patch', 0.003, 0.0022, '#5e5444'), S('stitch', 0.001, 0.0016, '#b0a080')
    q, s = W.patch(W.on_shell(robe, -64, W.z(0.68)), 0.1, 0.115, roll=7, seed=3)
    pt.add(*q), st.add(*s)
    parts += [pt.mesh(mt['dun']), st.mesh(mt['thread'])]
    parts.append(S('rope', 0.001, 0.002, '#8a7a5a').add(*W.cord_belt(robe, ur, 0.018, seed=3, ends=(0.24, 0.18), a_knot=-118)).mesh(mt['rope']))
    shawl(W, S, mt['moss'], robe, parts, seed + 3, z_back=1.08, z_arm=1.285, z_front=1.315, color='#4f4b3b', fall=0.07)

    wl, seat = FV.basket(c, seed=2)
    parts.append(S('basket', 0.001, 0.002, '#8a6c40').add(*wl).mesh(mt['willow']))
    br = S('bread', 0.003, 0.002, '#75502f').add(PD.group([FV.loaf((-0.058, -0.016, 0.062), (0.125, 0.115, 0.085), (10, 8, 24), 1), FV.loaf((0.062, -0.004, 0.058), (0.12, 0.11, 0.08), (8, -10, -30), 2),
                                                           FV.loaf((0.008, 0.055, 0.075), (0.125, 0.1, 0.08), (0, 4, 70), 3)], blend=0.001, **seat))
    parts.append(br.mesh(mt['bread']))
    parts.append(S('basket_cloth', 0.004, 0.0024, '#9a8b6b').add(FV.lining(seat, seed=4)).mesh(mt['sack']))
    cradle(W, sk, c)
