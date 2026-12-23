"""UNDERKINGDOM SHADE, the Cinderling. A runner of the buried kingdom: fast, quiet, thinly armoured, no graft and no Blight
in her. Modelled in Claude 3D Builds.

Brief (in the Line-Breaker's register): she came up out of the ash with grey riders behind her and nothing on her that
would ring, shine or catch. A close black hood, its doubled brow standing out over the eyes so the jaw and the mouth
carry the soldier, sewn to a short mantle that lies in on the shoulders; a jerkin of black leather cut to the body and
toggled off its middle, over a charcoal shirt quilted in channels; forearms and shins wound in grey-brown linen, close
gloves, close breeches with one knee patched, soft boots split at the toe and bound on over rope soles. A narrow belt
with flat pouches tied shut and a coil of thin cord. From the left shoulder alone hangs half a cloak, gathered in a roll
and held by a strap across the chest, in tongues at the hem and grey there with ash; and at the hip the end of a sash in
the company's oxblood. The darkest of the company, never a black hole: every edge of her is worn grey. At 26 px a Shade is
the black hood, a narrow waist, and a cloak that falls on one side only.

Commander (any class; here on the Shade): the banner strapped to the back, one mark of rank (a tarnished gilt clasp where
the half-cloak is pinned), the founding scar, fewer loose pieces (the coil stays behind). Veteran (level 5): dead men's
gear (a blackened steel plate on the bare shoulder, a steel cop on one knee) and a mantle patched in other people's cloth.
Revenant: the same kit drained to grave-grey, violet light in the cracks and the eyes.

Every part is written here as 3D Builds shapes (gb/pd.py, gb/forms.py, gb/forms_shade.py) into art/builds/shade, one part
per material. What a Shade is armed with is not modelled: she takes the flat pictures the Acolyte takes (art/weapons), so
her right fist stands, closed on nothing, exactly where the Acolyte's does (pose), and her left hand is empty. The hood
keeps the shape the heads' hair is fitted under (gb/face.py).
"""
import math
import random

import numpy as np
from mathutils import Vector

from gb import armor as A
from gb import body as BD
from gb import forms as FM
from gb import forms_acolyte as FA
from gb import forms_ranger as FR
from gb import forms_shade as FS
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD
from gb.garb import Drape

FIG_SCALE = 0.6
FAMILY = 'shade'

VARIANTS = {}
for _w in ('', '_spear'):
    for _t, _v in (('', {}), ('_commander', {'commander': True}), ('_veteran', {'veteran': True}),
                   ('_revenant', {'revenant': True}), ('_commander_revenant', {'commander': True, 'revenant': True})):
        for _f, _sex in (('m', 'male'), ('f', 'female')):
            VARIANTS[f'shade{_w}{_t}_{_f}'] = dict(_v, sex=_sex, **({'weapon': 'spear'} if _w else {}))

LOW = (-0.2, -0.32, -0.93)              # the line the right fist closes round when it hangs low (the Acolyte's own)
_LAST = {}                              # sex -> the last build's mantle (add_head lays a ponytail on it)


def pose(sex, weapon='shortsword'):
    """The Shade's body and pose. The right arm is the Acolyte's own, in both stances (the kept pictures are placed for
    it); the left hangs a little out from the body, the hand forward of the cloak and empty."""
    fr = BD.Frame(sex)
    hf, f = fr.hf, fr.f
    fr.reach('l', (f['shoulder'] + 0.125, -0.15 * hf, 0.95 * hf), pole=(0.5, 0.42, -1.0))
    if weapon == 'spear':
        fr.reach('r', (-(f['shoulder'] + 0.075), -0.2 * hf, 1.03 * hf), pole=(-0.45, 0.45, -1.0), grip=(0.0, 0.0, 1.0))
    elif weapon:
        fr.reach('r', (-(f['shoulder'] + 0.07), -0.045 * hf, 0.915 * hf), pole=(-0.3, 0.4, -1.0),
                 grip=np.array(LOW, np.float32))
    return fr


def head_frame(sex, portrait=False):
    return BD.Frame(sex).head_frame(portrait)


def _tail_path(mantle, H):
    """A ponytail under the hood, in head space: tied low behind the left ear, brought forward inside the hood along
    the neck and out of its opening under the jaw, then over the mantle on the left of the chest."""
    Hi = H.inverted()
    c = Hi @ mantle.at(-61.0, 0.0, 0.0, env=True)           # the collar, where it comes over
    pts = [Vector((0.058, 0.05, -0.06)), Vector((0.082, 0.004, c.z + 0.02)), Vector((c.x * 0.93, c.y * 0.8, c.z + 0.024))]
    for a, t, lift, up in ((-61.0, 0.05, 0.02, 0.016), (-63.0, 0.27, 0.024, 0.004), (-66.0, 0.6, 0.021, 0.0), (-68.0, 0.93, 0.02, 0.0)):
        pts.append(Hi @ (mantle.at(a, t, lift, env=True) + Vector((0.0, 0.0, up))))
    return pts


def add_head(fig, look, sex, portrait=False):
    """Seat a look's head, fitted to the hood, on a figure built with head=False; returns the head's root."""
    last = _LAST.get(sex)
    H = BD.Frame(sex).head_frame(portrait)
    hood = {'tail': _tail_path(last['mantle'], H)} if (last and look['style'] == 'tail') else True
    hroot, _ = LK.build_head(look, gaze=16.0 if portrait else 0.0, tag=None if look.get('anchor') else look['id'],
                             hood=hood)
    hroot.matrix_basis = H
    hroot.parent = fig
    return hroot


def _hem_ash(m, z0, z1, amount, color='#8b857d', kind='cloth'):
    """Ash caught in a hem: pale at the bottom (world height z0, tiles), gone by z1, broken up by the weave."""
    if m.get('hem_ash'):
        return m
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N['Principled BSDF']
    src = bsdf.inputs['Base Color'].links[0].from_socket
    geo, tco, sep, nz = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeTexNoise')
    L.new(geo.outputs['Position'], sep.inputs[0])
    L.new(tco.outputs['Object'], nz.inputs['Vector'])
    nz.inputs['Scale'].default_value = 16.0
    nz.inputs['Detail'].default_value = 8.0
    nz.inputs['Roughness'].default_value = 0.7
    h = M._math(nt, 'ADD', sep.outputs['Z'], M._math(nt, 'MULTIPLY', M._math(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), (z1 - z0) * 1.5))
    c = M.hexlin(color)
    c = tuple(M._corrupt(c, kind)[:3]) if M.MODE['revenant'] else tuple(c[:3])
    L.new(M._mix(nt, 'MIX', src, c, M._math(nt, 'MULTIPLY', M._math(nt, 'POWER', M._maprange(nt, h, z0, z1, 1.0, 0.0), 1.4), amount)), bsdf.inputs['Base Color'])
    m['hem_ash'] = True
    return m


def _worn(m, color='#6f6d70', amount=0.5, kind='cloth'):
    """Black cloth rubbed grey along every fold and hem (grit.cloth wears no edge of its own): by the part's relief."""
    if m.get('worn'):
        return m
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N['Principled BSDF']
    src = bsdf.inputs['Base Color'].links[0].from_socket
    rel, tco, nz = N.new('ShaderNodeAttribute'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeTexNoise')
    rel.attribute_name = 'relief'
    L.new(tco.outputs['Object'], nz.inputs['Vector'])
    nz.inputs['Scale'].default_value = 22.0
    nz.inputs['Detail'].default_value = 8.0
    c = M.hexlin(color)
    c = tuple(M._corrupt(c, kind)[:3]) if M.MODE['revenant'] else tuple(c[:3])
    e = M._math(nt, 'MULTIPLY', M._maprange(nt, rel.outputs['Fac'], 0.515, 0.575), M._maprange(nt, nz.outputs['Fac'], 0.35, 0.65, 0.35, 1.0))
    L.new(M._mix(nt, 'MIX', src, c, M._math(nt, 'MULTIPLY', e, amount)), bsdf.inputs['Base Color'])
    m['worn'] = True
    return m


def build(v, seed=7, turn=-4.0, look=None, head=True):
    """One variant (VARIANTS). look: a soldier's own face (gb/looks.py); by default the variant's anchor face.
    head=False leaves the head off, for the look pipeline (render.py --looks) to seat each look's head."""
    sex = v.get('sex', 'male')
    rev, cmd, vet = v.get('revenant', False), v.get('commander', False), v.get('veteran', False)
    spear = v.get('weapon') == 'spear'
    armed = v.get('armed', True)
    M.set_mode(revenant=rev)
    fr = pose(sex, ('spear' if spear else 'shortsword') if armed else None)
    way = ('up' if spear else 'low') if armed else 'rest'          # the right arm's pose, and the parts cut to it
    hf, f, f_ = fr.hf, fr.f, sex[0]
    D = FR.Body(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    s_head = fr.head_scale
    M0 = BD.Frame('male')
    wdef = (fr.hips() - float(fr.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    J = {k: Vector(p) for k, p in fr.joints.items()}
    arm, leg = f['arm'], f['leg']
    hsize = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2
    tier = '_cmd' if cmd else '_vet' if vet else ''
    parts, gilt_pts = [], []

    def S(name, blend=0.004, detail=0.0028, color='#26262a', **k):
        return PD.Sculpt(FAMILY, f'{name}_{f_}', blend=blend, detail=detail, color=color, **k)

    # ---------------------------------------------------------------- materials
    black = _worn(G.cloth('shade_wool', color='#1a1a1e', blood=0.04, mud=0.0, grime=0.7, seed=91, ash=0.26))
    cloak_m = _hem_ash(_worn(G.cloth('shade_cloak', color='#1c1b1f', blood=0.06, mud=0.0, grime=0.8, seed=92, ash=0.24)), 0.16, 0.5, 0.75)
    jerk = G.leather('shade_leather', color='#141417', blood=0.08, mud=0.4, seed=93, scuff_c='#5e5d62', ash=0.12, crackle=0.12, cells=70.0)
    quilt = G.cloth('shade_quilt', color='#2f2e34', blood=0.1, mud=0.8, grime=0.85, seed=94)
    breech = _worn(G.cloth('shade_breeches', color='#1d1c20', blood=0.06, mud=1.2, seed=37), amount=0.35)
    linen = G.cloth('shade_wraps', color='#4f483e', blood=0.12, mud=1.6, grime=0.9, seed=95)
    boots = G.leather('shade_boots', color='#1a191b', blood=0.05, mud=1.5, seed=96, scuff_c='#565350', crackle=0.1, cells=110.0)
    gloves = G.leather('shade_gloves', color='#17171a', blood=0.05, mud=0.0, seed=41, scuff_c='#4e4d53', crackle=0.1, cells=120.0)
    strap = G.leather('shade_straps', color='#30261f', blood=0.1, mud=0.8, seed=83, scuff_c='#5a4a3b', crackle=0.1, cells=120.0)
    cordm = G.leather('cord', color='#6d634f', seed=44, crackle=0.1)
    boneT = G.cloth('bone_toggles', color='#8c8069', blood=0.1, mud=0.0, grime=0.9, seed=58, kind='bone')
    sash_m = G.cloth('sash', color='#5a1a14', blood=0.25, mud=0.3, grime=0.8, seed=75)
    old_gilt = G.brass('old_gilt', color='#6c5529', tarnish=0.65, blood=0.1, seed=14, film=0.35)
    iron = G.steel('iron', color='#3f3f42', rough=0.6, rust=0.6, blood=0.1, seed=6, edge=0.5, scratch=0.4, dirt=0.7)
    blackened = G.steel('blackened', color='#3d3e42', rough=0.52, rust=0.35, blood=0.2, seed=4, edge=0.4, scratch=0.3, dirt=0.65)
    wood = G.wood('wood')
    tone = '#94796a' if sex == 'male' else '#9e8476'
    skin = G.skin('shade_skin', tone, windburn=0.3, dirt=0.7)

    # ---------------------------------------------------------------- the trunk's sections, `c` off the skin
    def sec(u, c):
        w, tf, tb = (float(x) for x in fr.torso(u))
        return u * hf, w + c, (tf + tb) / 2 + c, (tb - tf) / 2
    # one bound swell across the chest, his or hers
    if f['bust']:
        swell = ((0.0, -float(fr.torso(1.3)[1]) + 0.012, 1.315 * hf), (0.122, 0.052, 0.085))
    else:
        swell = ((0.0, -float(fr.torso(1.36)[1]) + 0.01, 1.365 * hf), (0.15, 0.044, 0.078))

    def clr(u):
        return float(np.interp(u, (1.17, 1.32), (0.0125, 0.019)))

    def front(x, u, c=None):
        """The jerkin's face (its y) at x and height u: the trunk's oval, or the chest's swell over it."""
        z, hw, hd, oy = sec(u, clr(u) if c is None else c)
        y = oy - hd * math.sqrt(max(0.0, 1.0 - min(1.0, abs(x) / hw) ** 2))
        (_, cy, cz), (rx, ry, rz) = swell
        e = 1.0 - (x / rx) ** 2 - ((z - cz) / rz) ** 2
        return min(y, cy - ry * math.sqrt(e)) if e > 0 else y

    def chest(x, u, lift=0.0):
        """A place on it, lifted off it, and the way out."""
        e = 0.012
        n = Vector(((front(x + e, u) - front(x - e, u)) / (2 * e), -1.0, (front(x, u + e) - front(x, u - e)) / (2 * e * hf))).normalized()
        return Vector((x, front(x, u), u * hf)) + n * lift, n

    def side(a, z, c):
        """A place on the trunk's oval at angle a and height z (m), and the way out: round the ribs, where chest() ends."""
        _, hw, hd, oy = sec(z / hf, c)
        q = math.radians(a)
        return Vector((hw * math.cos(q), oy + hd * math.sin(q), z)), Vector((math.cos(q) / hw, math.sin(q) / hd, 0.0)).normalized()

    def hoop(z, clear, h, t, wave=None, n=48, **kw):
        """A band round the trunk at height z, `clear` off the skin: h tall, t thick."""
        P, _ = D.ring(z, clear, n=n)
        P = [(P[k - 1] + P[k] * 2 + P[(k + 1) % n]) / 4 for k in range(n)]
        P = [p + Vector((0, 0, wave(360.0 * k / n) if wave else 0.0)) for k, p in enumerate(P)]
        return PD.limb(P + [P[0]], (t, t, h), **kw)

    def round_(a, z, lift):
        """A place at angle a and height z, `lift` off the skin, and the way out."""
        P = [D.on(a + da, z, lift)[0] for da in (-7.5, 0.0, 7.5)]
        return (P[0] + P[1] * 2 + P[2]) / 4, Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0))

    zb = (1.05 + 1.5 * wdef) * hf               # the belt: his at the hips, hers at her natural waist
    ub = zb / hf
    bc = 0.031                                  # how far off her it stands

    # ---------------------------------------------------------------- legs: close breeches, wound shins, split boots
    br_, wr_, th_ = S('breeches', blend=0.008), S('shinwraps', blend=0.0015, detail=0.0025, color='#6a6153'), S('thongs', blend=0.001, detail=0.0021)
    up_, so_, bi_ = S('boots', blend=0.005, detail=0.0025), S('soles', blend=0.002, detail=0.0025), S('bindings', blend=0.001, detail=0.0022, color='#6a6153')
    pad = S('kneepatch', blend=0.003, detail=0.0024)
    pst = S('patchstitches', blend=0.0005, detail=0.0016, color='#7f745f')
    for sd, s in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = J['hp_' + sd], J['kn_' + sd], J['an_' + sd]
        rk = leg[2] + 0.0075
        br_.add(PD.limb([hp + Vector((0, 0, -0.02)), hp.lerp(kn, 0.5), kn + Vector((0, 0.004, 0.03)), kn + Vector((0, 0.004, -0.1 * hf))],
                        [2 * leg[0] - 0.002, 2 * leg[1] + 0.006, 2 * rk, 2 * rk - 0.002]))
        rnd = random.Random(seed + int(s))
        for k in range(6):                      # drawn close, dragged into thin folds over the thigh and the knee
            z = (0.23 - 0.055 * k + rnd.uniform(-0.012, 0.012)) * hf
            r = float(np.interp(z / hf, (0.0, 0.05, 0.24), (rk, rk, leg[1] + 0.006)))
            c = kn.lerp(hp, max(0.0, z) / (hp.z - kn.z)) if z > 0 else kn + Vector((0, 0.004, z))
            br_.add(PD.group([FA.wrinkle(0.0, r - 0.003, -90 + rnd.uniform(-70, 70), rnd.uniform(90, 160), rnd.uniform(0.009, 0.013), rnd.choice((-1, 1)) * rnd.uniform(0.025, 0.05))],
                             at=(c.x, c.y, c.z if z > 0 else kn.z + z), blend=0.009))
        br_.add(PD.limb([hp + Vector((s * leg[0] * 0.9, 0.004, -0.06)), hp.lerp(kn, 0.55) + Vector((s * (leg[1] + 0.002), 0.004, 0.0)), kn + Vector((s * (rk - 0.001), 0.004, 0.04))], 0.008, blend=0.004))
        a, b = kn.lerp(an, 0.13), kn.lerp(an, 0.8)
        L = (b - a).length

        def shin(t, ex=0.0):
            u = 0.13 + 0.67 * t
            return float(np.interp(u, (0.0, 0.28, 0.5, 0.8, 1.0), (leg[2] + 0.004, leg[3] + 0.003, leg[3] - 0.002, leg[4] + 0.013, leg[4] + 0.008))) + ex
        wr_.add(FR.wound(a, b, shin, d=(0.0125, 0.0125, 0.033), pitch=0.0275 * hf, side=s, seed=5 + s))
        for sg in (1.0, -1.0):                  # crossed thongs hold them
            pts = []
            for k in range(41):
                t = k / 40
                q = math.radians(-90.0) + sg * math.tau * 2.0 * (t + 0.06)
                r = shin(t, 0.0072)
                pts.append((r * math.cos(q), r * math.sin(q), L * t))
            th_.add(PD.group([PD.limb(pts, (0.0085, 0.0085, 0.0105))], **FM.seat(a, b - a)))
        r = shin(0.0, 0.0072)
        th_.add(PD.group([FM.ring(0.004, r, r, 0.016, 0.0095), FM.ring(0.02, r + 0.001, r + 0.001, 0.011, 0.0095), PD.ball((s * 0.02, -r - 0.004, 0.012), (0.022, 0.017, 0.02)),
                          *[PD.limb([(s * 0.02, -r - 0.006, 0.014), (s * (0.02 + 0.012 * sx), -shin(0.12, 0.013), 0.036), (s * (0.02 + 0.017 * sx), -shin(0.25, 0.0125), zz)], (0.0095, 0.006, 0.0095)) for sx, zz in ((-1.0, 0.066), (1.0, 0.082))]],
                         blend=0.0015, **FM.seat(a, b - a)))
        up, so, bd = FS.split_boot(an, kn, s, *f['foot'], hf, leg[3], leg[4], 0.215)
        up_.add(PD.group(up, blend=0.005))
        so_.add(PD.group(so, blend=0.002))
        bi_.add(PD.group(bd, blend=0.001))
        if s < 0:                               # one knee patched: a square of hide sewn on over the hole
            c = kn + Vector((0.0, 0.004, 0.018 * hf))
            sq = [(-0.036, -0.04), (0.034, -0.044), (0.038, 0.036), (-0.032, 0.042)]
            pad.add(PD.group([PD.group([PD.limb([(rr * math.cos(math.radians(q)), rr * math.sin(math.radians(q)), z) for q in (-142, -116, -90, -64, -38)], (0.0105, 0.0105, 0.019), blend=0.004)
                                        for z, rr in [(-0.045 + 0.0113 * j, rk + 0.0035) for j in range(9)]]),
                              PD.keep(PD.slab(sq, 0.4, on='xz', corner=0.006), blend=0.002)], at=c, turn=(-3.0, 4.0, -9.0)))
            R = FS.rotated((-3.0, 4.0, -9.0))
            for i in range(4):
                (x0, z0), (x1, z1) = sq[i], sq[(i + 1) % 4]
                for j in range(5):
                    u = (j + 0.5 + rnd.uniform(-0.12, 0.12)) / 5
                    x, z = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
                    ds = []
                    for g_ in (0.86, 1.12):
                        X = x * (g_ if i % 2 else 1.0)
                        Z = z * (1.0 if i % 2 else g_)
                        rr = rk + (0.0105 if g_ < 1 else 0.004)
                        ds.append(c + R @ Vector((X, -math.sqrt(max(0.0, rr * rr - X * X)), Z)))
                    pst.add(PD.limb(ds, 0.0045))
    parts += [br_.mesh(breech), wr_.mesh(linen), th_.mesh(strap), up_.mesh(boots), so_.mesh(cordm), bi_.mesh(linen), pad.mesh(jerk), pst.mesh(cordm)]
    if vet:                                     # a steel cop off somebody's harness, strapped to the other knee
        r = leg[2] + 0.013
        c = J['kn_l'] + Vector((0, 0.002, 0.012 * hf))
        vc = S('kneecop_vet', blend=0.003, detail=0.0024, color='#46474a')
        vc.add(PD.group(FS.knee_cop(r, 1.0), at=c, turn=(-4.0, 0.0, 9.0), blend=0.003))
        vs = S('copstrap_vet', blend=0.001, detail=0.0022, color='#3c2f26')
        vs.add(FM.ring(0.0, leg[2] + 0.0115, leg[2] + 0.0135, 0.02, 0.0105, -25, 205, at=c), FM.ring(0.0, leg[2] + 0.0125, leg[2] + 0.0145, 0.008, 0.0105, -25, 205, at=c + Vector((0, 0, -0.03))))
        parts += [vc.mesh(blackened), vs.mesh(strap)]

    # ---------------------------------------------------------------- the quilted shirt: its tail, its sleeves
    ring72 = [a * 5.0 for a in range(72)]
    qd = Drape(D, zb - 0.018, 0.79 * hf, ring72, 0.0105, rows=14, oy=0.01, flare=0.006, arms=False, closed=True, hem=lambda a: 0.02 * hf * math.sin(math.radians(a) * 2.0 + 0.6))
    qh = FS.Rag(qd, n=9, depth=0.007, start=0.0, seed=seed + 2, ragged=0.05)
    qt = S('shirttail', blend=0.0025, detail=0.0028, color='#424046')
    qt.add(FS.channels(qh, 46, thick=0.0185, seed=seed))
    qt.add(qh.rip(-96.0, 0.42, 0.02, 0.0), qh.rip(18.0, 0.3, 0.018, 0.0), qh.rip(196.0, 0.3, 0.018, 0.0))
    parts.append(qt.mesh(quilt))
    sl, sr = S('sleeve_l', blend=0.004, detail=0.0026, color='#424046'), S(f'sleeve_r_{way}', blend=0.004, detail=0.0026, color='#424046')
    dl = f['deltoid']
    for tgt, sd, s in ((sl, 'l', 1.0), (sr, 'r', -1.0)):
        sh, el, wr = J['sh_' + sd], J['el_' + sd], J['wr_' + sd]
        tgt.add(PD.ball(sh + Vector((s * 0.004, 0, -0.008)), (2 * dl + 0.012, 2.05 * dl + 0.012, 2.3 * dl), blend=0.01),
                FR.quilted_sleeve(sh, el, arm[0] + 0.0095, arm[1] + 0.012, 10, seed=11 + int(s), end=0.97, thick=0.0145),
                PD.ball(el, 2 * arm[1] + 0.022, blend=0.008),
                FR.quilted_sleeve(el, wr, arm[2] + 0.009, arm[3] + 0.01, 3, seed=21 + int(s), start=0.06, end=0.3, thick=0.0165))
        fa = (wr - el).normalized()
        for k, (dz, q0, sp) in enumerate(((-0.028, -95.0, 170.0), (0.0, -80.0, 200.0), (0.026, -100.0, 170.0))):      # creased at the elbow
            tgt.add(PD.group([FA.wrinkle(dz, arm[1] + 0.012, q0, sp, 0.012, 0.012 * (-1) ** k)], blend=0.006, **FM.seat(el, fa)))
    parts += [sl.mesh(quilt), sr.mesh(quilt)]
    th = S('throat', blend=0.02, detail=0.003, color=tone)
    n_ = f['neck']
    th.add(FM.tube([(1.44 * hf, 0.1, 0.075, 0.002), (1.495 * hf, n_ + 0.012, n_ + 0.008, 0.002), (1.55 * hf, n_ - 0.004, n_ - 0.004, 0.006)], 0.03))
    parts.append(th.mesh(skin))

    # ---------------------------------------------------------------- forearms wound in linen, a splint of hide on each
    for sd, s in (('l', 1.0), ('r', -1.0)):
        el, wr = J['el_' + sd], J['wr_' + sd]
        fa = wr - el
        L = fa.length
        sfx = 'l' if sd == 'l' else f'r_{way}'
        fwd = abs(fa.normalized().y) > 0.55
        back = (0.0, 0.0, -1.0) if fwd else (0.0, 1.0, 0.0)
        t0, t1 = 0.25, 0.95
        fa_r = lambda t: float(np.interp(t, (0.0, 0.25, 0.62, 1.0), (arm[1] + 0.008, arm[2] + 0.0075, arm[2] * 0.84 + 0.006, arm[3] + 0.008)))          # noqa: E731
        aw = S(f'armwraps_{sfx}', blend=0.0015, detail=0.0024, color='#6a6153')
        aw.add(FA.wound(el + fa * t0, el + fa * t1, lambda t: fa_r(t0 + (t1 - t0) * t), w=0.03, t=0.0115, pitch=0.0205, side=s, seed=seed + int(s), back=back))
        aw.add(FA.tatter(el + fa * 0.33 + Vector((s * 0.026, -0.008, -fa_r(0.33) * 0.6)), 0.07 * hf, 0.022, 70.0 * s, sway=(s * 0.012, 0.004), seed=3 + int(s), blend=0.002))
        parts.append(aw.mesh(linen))
        sp, sb = S(f'splint_{sfx}', blend=0.003, detail=0.0024), S(f'splintstraps_{sfx}', blend=0.001, detail=0.0021, color='#3c2f26')
        seat = FM.seat(el, fa, back)
        q0 = {'l': -62.0, 'r': -118.0}[sd] if not fwd else {'l': -72.0, 'r': -108.0}[sd]     # over the outer side, toward the camera
        strips = []
        for k in range(5):
            q = math.radians(q0 + (k - 2) * 17.0)
            strips.append(PD.limb([((fa_r(t) + 0.0085) * math.cos(q), (fa_r(t) + 0.0085) * math.sin(q), L * t) for t in (0.36 + 0.02 * abs(k - 2), 0.6, 0.86 - 0.025 * abs(k - 2))], [(0.0205, 0.0205, 0.014), (0.0185, 0.0185, 0.014), (0.0155, 0.0155, 0.014)], blend=0.012))
        q = math.radians(q0)
        strips.append(PD.raise_(PD.ball(((fa_r(0.5) + 0.014) * math.cos(q + 0.3), (fa_r(0.5) + 0.014) * math.sin(q + 0.3), L * 0.5), 0.045), by=-0.003, rough=0.02, blend=0.015))
        sp.add(PD.group(strips, blend=0.003, **seat))
        for t in (0.45, 0.77):
            r = fa_r(t) + 0.0135
            sb.add(PD.group([FM.ring(L * t, r, r, 0.016, 0.0095, n=22, wave=lambda a: 0.003 * math.sin(math.radians(a)))], **seat))
        parts += [sp.mesh(jerk), sb.mesh(strap)]

        # the gloves: the right shut on nothing where the kept pictures' grip is, the left hanging empty
        held = sd in fr.grip
        gv = Vector(fr.grip[sd]) if held else Vector((0.0, -1.0, 0.0))
        pal = Vector(fr._palm(sd, np.array(fa.normalized()))) if held else Vector((-s, 0.3, 0.0))
        z_ = fa.normalized()
        yy = -(pal - z_ * pal.dot(z_)).normalized()
        thumb = 1.0 if yy.cross(z_).dot(gv) > 0 else -1.0
        gl = S(f'glove_{sfx}', blend=0.003, detail=0.0021)
        gl.add(PD.group(FA.fist(hsize, thumb) if held else FS.easy_hand(hsize, thumb), blend=0.003, **FM.hand_frame(wr, fa, gv, pal)))
        parts.append(gl.mesh(gloves))

    # ---------------------------------------------------------------- the jerkin: cut close, toggled off its middle
    jr = S('jerkin', blend=0.005, detail=0.0025)
    body = [FM.tube([sec(ub - 0.03, 0.024), sec(ub + 0.006, 0.0285), sec(ub + 0.026, 0.0275), sec(ub + 0.055, 0.0205)] + [sec(u, clr(u)) for u in (max(1.12, ub + 0.095), 1.17, 1.24, 1.32, 1.4, 1.45, 1.478) if u > ub + 0.09], 0.03), PD.ball(swell[0], tuple(2 * x for x in swell[1]), blend=0.03),
            hoop(zb + 0.008, bc - 0.0125, 0.05, 0.018, blend=0.02), hoop(zb + 0.042, bc - 0.02, 0.05, 0.018, blend=0.024)]        # drawn in full over the belt
    edge = [(0.012, 1.465), (0.036, 1.43), (0.05, 1.385), (0.055, 1.33), (0.052, 1.27), (0.045, 1.2), (0.04, 1.13), (0.038, ub)]          # where it closes
    edge = [(x * (0.88 if f['bust'] else 1.0), u) for x, u in edge]
    body.append(PD.raise_(PD.slab([(x, u * hf) for x, u in edge] + [(-0.4, ub * hf - 0.02), (-0.4, 1.48 * hf)], 0.4, on='xz', at=(0, -0.2, 0)), by=0.0035, blend=0.002))
    body.append(PD.limb([chest(x - 0.004, u, 0.0025)[0] for x, u in edge], 0.0105, blend=0.003))
    body.append(PD.raise_(PD.limb([chest(x - 0.0125, u, 0.004)[0] for x, u in edge], 0.005), by=-0.003, blend=0.003))
    for sx, pts in ((-1.0, ((0.118, 1.42), (0.1, 1.34), (0.088, 1.26), (0.078, 1.18), (0.076, ub))), (1.0, ((0.128, 1.42), (0.112, 1.34), (0.1, 1.26), (0.088, 1.18), (0.084, ub)))):      # its panels' seams
        k_ = 0.86 if f['bust'] else 1.05
        line = [chest(sx * x * k_, u, 0.003 if sx < 0 else 0.0)[0] for x, u in pts]
        body += [PD.limb(line, 0.0088, blend=0.004), PD.raise_(PD.limb([p + Vector((sx * 0.0075, 0, 0)) for p in line], 0.0045), by=-0.003, blend=0.003)]
    for x0, u0, x1, u1 in ((-0.15, 1.2, -0.03, 1.185), (-0.14, 1.165, -0.02, 1.142), (0.05, 1.18, 0.14, 1.2), (0.05, 1.145, 0.13, 1.155), (-0.13, 1.25, -0.06, 1.232)):      # creased at the waist
        q_ = 0.84 if f['bust'] else 1.0
        P = [chest((x0 + (x1 - x0) * u) * q_, u0 + (u1 - u0) * u + 0.008 * math.sin(u * math.pi), 0.0) for u in (0.0, 0.33, 0.66, 1.0)]
        body.append(PD.limb([p for p, _ in P], [0.005, 0.0105, 0.0105, 0.005], blend=0.008))
    for (x, u), d_, by in (((0.1, 1.3), 0.08, -0.004), ((-0.09, 1.3), 0.09, -0.004), ((-0.02, 1.22), 0.07, -0.003)):
        body.append(PD.raise_(PD.ball(chest(x, u)[0], d_), by=by, rough=0.03, blend=0.03))
    for (x0, u0), (x1, u1) in (((-0.1, 1.36), (-0.045, 1.315)), ((0.075, 1.25), (0.105, 1.21)), ((-0.07, 1.18), (-0.035, 1.16))):      # cuts it took
        body.append(PD.raise_(PD.limb([chest(x0, u0, 0.003)[0], chest(x1, u1, 0.003)[0]], [(0.005, 0.03, 0.005), (0.003, 0.03, 0.003)]), by=-0.0045, blend=0.003))
    jr.add(PD.group(body, blend=0.005))
    # its skirts: thin leather in four panels, each cut longer to the outside
    jd = Drape(D, zb - 0.01, 0.8 * hf, ring72, 0.0215, rows=12, oy=0.01, flare=0.006, arms=False, closed=True)
    jh = FR.Hang(jd, n=8, depth=0.006, start=0.1, seed=seed + 6, ragged=0.0)
    for a0, a1, h0, h1, ln in ((-82.0, -28.0, 0.62, 0.95, 0.0), (-24.0, 44.0, 0.86, 0.8, 0.002), (-158.0, -101.0, 0.98, 0.55, 0.002), (134.0, 198.0, 0.8, 0.9, 0.0), (50.0, 128.0, 0.86, 0.86, 0.0)):
        jr.add(FS.sheet(jh, a0, a1, lambda u, h0=h0, h1=h1: h0 + (h1 - h0) * u - 0.05 * (2 * u - 1) ** 6, n=13, lift=ln, blend=0.002))
    parts.append(jr.mesh(jerk))
    tb, tc = S('toggles', blend=0.0006, detail=0.0016, color='#a2967c'), S('toggleloops', blend=0.0006, detail=0.0016, color='#7f745f')
    for k, u in enumerate((1.375, 1.315, 1.255, 1.195, 1.14)):
        x = float(np.interp(-u, [-p[1] for p in edge], [p[0] for p in edge]))
        if u < ub + 0.03:
            continue
        p, n = chest(x - 0.004, u, 0.006)
        bone, crd = FS.toggle(p, n, seed=k)
        tb.add(*bone)
        tc.add(*crd)
    parts += [tb.mesh(boneT), tc.mesh(cordm)]

    # ---------------------------------------------------------------- the belt, its flat pouches, a coil of cord, the sash
    bl = S('belt', blend=0.0015, detail=0.0023, color='#3c2f26')
    bl.add(PD.group([hoop(zb, bc, 0.034, 0.0125), hoop(zb + 0.0145, bc + 0.0017, 0.0055, 0.0125, blend=0.001), hoop(zb - 0.0145, bc + 0.0017, 0.0055, 0.0125, blend=0.001)], blend=0.0015))
    yb = round_(-90.0, zb, bc)[0].y
    bl.add(PD.limb([(-0.012, yb - 0.008, zb), (-0.044, yb - 0.0065, zb - 0.001), (-0.056, yb - 0.008, zb - 0.016), (-0.058, yb - 0.015, zb - 0.05), (-0.055, yb - 0.02, zb - 0.085)],
                   [(0.024, 0.0095, 0.026), (0.024, 0.0095, 0.026), (0.024, 0.0095, 0.024), (0.024, 0.0085, 0.022), (0.015, 0.008, 0.012)], blend=0.0015))
    parts.append(bl.mesh(strap))
    po = S('pouches' + ('_cmd' if cmd else ''), blend=0.0015, detail=0.0022)
    for a, w_, h_, dz in ((-61.0, 0.06, 0.07, -0.048), (-34.0 if cmd else -9.0, 0.052, 0.062, -0.042), (-128.0, 0.062, 0.066, -0.046)):
        p, _ = round_(a, zb + dz, bc + 0.019)
        q, _ = round_(a, zb, bc + 0.0085)
        po.add(FS.flat_pouch(p, a + 90.0, w=w_, h=h_, seed=int(-a), blend=0.0015))
        tn = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0.0))
        for g_ in (-0.0125, -0.004, 0.004, 0.0125):              # hung by a broad loop over the belt
            po.add(PD.limb([p + tn * g_ + Vector((0, 0, h_ * 0.4)), q + tn * g_ + Vector((0, 0, -0.006)), q + tn * g_ + Vector((0, 0, 0.017))], (0.0105, 0.0105, 0.012), blend=0.005))
    parts.append(po.mesh(jerk))
    if not cmd:
        co = S('coil', blend=0.0008, detail=0.0018, color='#7f745f')
        p, o_ = round_(-34.0, zb - 0.064, bc + 0.026)
        co.add(FS.coil(p, 56.0, r=0.036, seed=seed, blend=0.0008))
        q, _ = round_(-34.0, zb, bc + 0.009)
        co.add(PD.limb([p + Vector((0, 0, 0.05)), q + Vector((0.004, 0, -0.004)), q + Vector((0, 0, 0.02))], 0.0085, blend=0.0008))
        parts.append(co.mesh(cordm))
    bb = S('beltbuckle', blend=0.0012, detail=0.0017, color='#46474a')
    bb.add(PD.group([PD.slab([(-0.02, -0.0245), (0.02, -0.0245), (0.02, 0.0245), (-0.02, 0.0245)], 0.011, on='xz', corner=0.007, round=0.0045), PD.cut(PD.slab([(-0.0115, -0.0155), (0.0115, -0.0155), (0.0115, 0.0155), (-0.0115, 0.0155)], 0.05, on='xz', corner=0.003)),
                     PD.limb([(-0.02, -0.0055, 0), (0.019, -0.0055, 0)], 0.0072)], at=(0.012, yb - 0.0095, zb), turn=(0, 2.0, 2.0)))
    parts.append(bb.mesh(iron))
    ss = S('sash', blend=0.003, detail=0.0023, color='#5c1c15')
    rnd = random.Random(seed + 40)
    zs, sc_ = zb - 0.026, bc + 0.0005
    slung = lambda a: -0.01 * math.cos(math.radians(a + 106.0))              # noqa: E731  (lower toward the knot)
    for k, (dz, d_) in enumerate(((0.002, 0.012), (-0.011, 0.014))):         # a strip of the company's oxblood under the belt
        P, _ = D.ring(zs + dz, sc_ + 0.0012 * k, n=40)
        ph = [rnd.uniform(0, math.tau) for _ in range(2)]
        P = [p + Vector((0, 0, slung(9.0 * i) + 0.003 * math.sin(math.radians(9.0 * i) * (3 + k) + ph[0]))) for i, p in enumerate(P)]
        W = [d_ * (1.0 + 0.3 * math.sin(math.radians(9.0 * i) * (4 + k) + ph[1])) for i in range(40)]
        ss.add(PD.limb(P + [P[0]], [(0.0105, 0.0105, w) for w in W + [W[0]]], blend=0.0025))
    kp, out_ = round_(-104.0, zs - 0.016, sc_ + 0.013)
    kq = math.radians(-104.0)
    tn = Vector((-math.sin(kq), math.cos(kq), 0))
    ss.add(PD.ball(kp, (0.034, 0.03, 0.032), blend=0.005), PD.limb([kp - tn * 0.022 + Vector((0, 0, 0.011)), kp - tn * 0.004 + out_ * 0.013 + Vector((0, 0, 0.004)), kp + tn * 0.021 - Vector((0, 0, 0.011))], [0.018, 0.024, 0.018], blend=0.003),
           PD.raise_(PD.limb([kp - tn * 0.012 + out_ * 0.024 + Vector((0, 0, -0.008)), kp + tn * 0.013 + out_ * 0.022 + Vector((0, 0, 0.007))], 0.005), by=-0.003, blend=0.003))
    for k, (da, ln, w0, ry) in enumerate(((-3.0, 0.27, 0.058, 4.0), (5.0, 0.17, 0.05, -10.0))):
        p, _ = jh.point(-104.0 + da, zs - 0.022, lift=0.014 + 0.008 * k)
        ss.add(FA.rag_end(p, w0, ln * hf, -104.0 + da + 90.0, tip=-5.0, roll=ry, seed=seed + 20 + k, blend=0.002))
    parts.append(ss.mesh(sash_m))

    # ---------------------------------------------------------------- the mantle, and the hood sewn to it
    ztop = 1.56 * hf
    drapes = []
    for w_ in ('shortsword', 'spear'):          # one mantle for both stances: it clears whichever arm stands out further
        drapes.append(Drape(FR.Body(pose(sex, w_)), ztop, 1.345 * hf, ring72, 0.028, rows=20, oy=0.02, collar=(0.1 * s_head + 0.02, 0.42), flare=0.012, closed=True,
                            hem=lambda a: 0.085 * hf * max(0.0, -math.sin(math.radians(a))) ** 1.3))      # cut short before
    drape = drapes[0]
    drape.R = np.maximum(drape.R, drapes[1].R)
    mant = FS.Rag(drape, n=15, depth=0.021, start=0.08, power=1.2, seed=seed + 4, ragged=0.07, drift=6.0, calm=(0.0, 62.0), tongues=0.13, every=19.0)
    _LAST[sex] = {'mantle': mant}
    mn = S('mantle', blend=0.005, detail=0.003)
    mn.add(mant.cloth(84, thick=0.0115, rows=9, seed=seed, jag=0.012, blend=0.005))
    mn.add(mant.line(0.9, 0.0075, lift=0.005, hem=True, n=96, blend=0.003), mant.line(0.985, 0.0125, hem=True, n=110, blend=0.003))
    rnd = random.Random(seed + 60)
    for k in range(16):                         # drag folds, slanting off the shoulders
        a, t0_, da = -90.0 + (k - 7.5) * 21.0 + rnd.uniform(-7, 7), rnd.uniform(0.28, 0.5), rnd.uniform(7.0, 16.0) * (1 if k > 7 else -1)
        t1_ = t0_ + rnd.uniform(0.25, 0.42)
        mn.add(PD.limb([mant.at(a + da * u, t0_ + (t1_ - t0_) * u, 0.0015) for u in (0.0, 0.33, 0.66, 1.0)], [0.005, 0.0125, 0.0145, 0.006], blend=0.009))
    for t0_, sag, span, d_, sk in ((0.02, 0.17, 112.0, 0.019, 5.0), (0.07, 0.33, 94.0, 0.022, -12.0), (0.15, 0.46, 72.0, 0.018, 13.0)):      # slack at the throat
        pts, ds = [], []
        for k in range(13):
            u = -1.0 + k / 6.0
            pts.append(mant.at(-90.0 + sk + span * u, t0_ + sag * math.cos(u * math.pi / 2) ** 1.5 + 0.012 * math.sin(u * 9.0 + sk), 0.0025, env=True))
            ds.append(d_ * (0.4 + 0.6 * math.cos(u * math.pi / 2) ** 0.7 if abs(u) < 1 else 0.4))
        mn.add(PD.limb(pts, ds, blend=0.007))
    mn.add(mant.line(0.0, 0.019, n=40, wave=lambda a: 0.012 + 0.012 * math.sin(math.radians(a) * 3) + 0.1 * max(0.0, -math.sin(math.radians(a))) ** 4, blend=0.006))
    parts.append(mn.mesh(black))
    hd_ = PD.Sculpt(FAMILY, 'hood', blend=0.0045, detail=0.0025, color='#26262a')         # in head space: one hood fits both
    hd_.add(*FS.hood(seed=seed))
    hood = hd_.mesh(black)
    hood.matrix_world = H
    parts.append(hood)

    # ---------------------------------------------------------------- half a cloak, off the left shoulder
    ca0, ca1 = -42.0, 126.0
    cd = Drape(D, 1.5 * hf, 0.36 * hf, [ca0 + (ca1 - ca0) * k / 42 for k in range(43)], 0.04, rows=34, oy=0.02, flare=0.045,
               hem=lambda a: 0.06 * hf * max(0.0, (a - 95.0) / 31.0) + 0.1 * hf * max(0.0, 1.0 - (a + 10.0) / 40.0))
    T = np.linspace(0.0, 1.0, cd.R.shape[0])[:, None]
    for i, a in enumerate(cd.A):                # it lies on the mantle, never in it
        for k in range(cd.R.shape[0]):
            z = float(cd.Zg[k, i])
            if z > 1.33 * hf:
                cd.R[k, i] = max(cd.R[k, i], (mant.point(float(a), z, 0.013)[0] - Vector((0.0, cd.oy, z))).length)
    cd.R = np.maximum.accumulate(cd.R, axis=0)
    for _ in range(5):                          # stiff enough to bridge what stands out under it
        cd.R[1:-1] = (cd.R[:-2] + 2.0 * cd.R[1:-1] + cd.R[2:]) / 4.0
        cd.R[:, 1:-1] = (cd.R[:, :-2] + 2.0 * cd.R[:, 1:-1] + cd.R[:, 2:]) / 4.0
    cd.R = cd.R + 0.055 * T ** 1.7 * np.exp(-((np.asarray(cd.A) - 6.0) / 38.0) ** 2)[None, :]       # it stands out to her left as she turns
    cloak = FS.Rag(cd, n=17, depth=0.03, start=0.22, power=0.75, seed=seed + 1, ragged=0.06, drift=4.0, tongues=0.2, every=15.0)
    fore = lambda t: ca0 + 43.0 * (1.0 - math.exp(-3.2 * max(0.0, t) ** 1.3))       # noqa: E731  (its front edge, back over the arm)
    cl = S('halfcloak', blend=0.006, detail=0.0042)
    cl.add(cloak.swept(66, fore, ca1, thick=0.0115, seed=seed + 1, jag=0.03, blend=0.0085))
    cl.add(PD.limb([cloak.at(fore(t), t, 0.001) for t in [(cloak.tear(fore(1.0)) - 0.05) * k / 14 for k in range(15)]], 0.0145, blend=0.004))
    cl.add(cloak.rip(14.0, 0.16, 0.035, -0.02), cloak.rip(38.0, 0.12, 0.03), cloak.rip(88.0, 0.2, 0.04))
    # its top edge, gathered into a roll over the shoulder
    m_ = 15
    roll = [cloak.at(ca0 - 5.0 + (ca1 - ca0 + 8.0) * k / (m_ - 1), 0.012 + 0.012 * math.sin(k * 1.9), 0.008, env=True) for k in range(m_)]
    cl.add(FS.bundle(roll, [0.022, 0.03, 0.035, 0.038, 0.04, 0.038, 0.04, 0.038, 0.036, 0.036, 0.034, 0.034, 0.032, 0.03, 0.026], seed=seed + 3, strands=3))
    parts.append(cl.mesh(cloak_m))

    # ---------------------------------------------------------------- the strap that holds it (and the banner's, crossing)
    def course(knots, lift, c):
        """A strap's path from knots (angle, height): over the mantle as far as its hem, over the edge, then on the jerkin."""
        P, N, off = [], [], None
        knots = [(a, max(u, ub + 0.1)) for a, u in knots]          # never down into the fullness over the belt
        for (a0, u0), (a1, u1) in zip(knots, knots[1:]):
            for k in range(4):
                a, u = a0 + (a1 - a0) * k / 4, u0 + (u1 - u0) * k / 4
                t = mant.t_of(a, u * hf)
                if off is None and t < mant.tear(a) - 0.04:
                    P.append(mant.at(a, t, lift, env=True))
                    N.append(mant.normal(a, t))
                elif off is None:
                    e, n = mant.at(a, mant.tear(a), lift, env=True), mant.normal(a, 0.9)
                    off = e.z
                    P += [e, e + Vector((0.0, 0.01, -0.02))]
                    N += [n, n]
                elif u * hf < off - 0.05:
                    p, n = side(a, u * hf, clr(u) + c)
                    if a > -150 and a < -30:
                        q, m = chest(p.x, u, c + 0.0035)
                        if q.y < p.y:
                            p, n = q, m
                    P.append(p)
                    N.append(n)
        for _ in range(2):
            P[1:-1] = [(P[i - 1] + P[i] * 2 + P[i + 1]) / 4 for i in range(1, len(P) - 1)]
        return P, N
    st = S('strap' + ('_cmd' if cmd else ''), blend=0.0015, detail=0.0023, color='#3c2f26')
    P, N = course([(-41.0, 1.47), (-52.0, 1.455), (-66.0, 1.42), (-81.0, 1.36), (-98.0, 1.29), (-118.0, 1.225), (-140.0, 1.175), (-165.0, 1.145), (-190.0, 1.13)], 0.0085, 0.0075)
    st.add(FA.band(P, N, w=0.027, t=0.0105, blend=0.001))
    i_ = min(range(1, len(P) - 1), key=lambda k: abs(P[k].z - 1.268 * hf))
    T_ = (P[i_ + 1] - P[i_ - 1]).normalized()
    W_ = T_.cross(N[i_]).normalized()
    st.add(FA.band([P[i_] + N[i_] * (0.0085 + 0.002 * (j == 3)) + T_ * d_ for j, d_ in enumerate((0.01, 0.026, 0.044, 0.06))], [N[i_]] * 4, w=0.022, t=0.0085, blend=0.001))      # its end, past the buckle
    if cmd:
        P2, N2 = course([(-205.0, 1.5), (-182.0, 1.5), (-163.0, 1.492), (-147.0, 1.475), (-134.0, 1.45), (-118.0, 1.41), (-101.0, 1.35), (-84.0, 1.285), (-64.0, 1.225), (-42.0, 1.18), (-16.0, 1.15), (10.0, 1.13)], 0.0085, 0.0145)
        st.add(FA.band(P2, N2, w=0.027, t=0.0105, blend=0.001))
    parts.append(st.mesh(strap))
    sb = S('strapbuckle', blend=0.001, detail=0.0017, color='#46474a')
    c = [P[i_] + N[i_] * 0.0105 + T_ * a + W_ * b for a, b in ((-0.013, -0.0185), (0.013, -0.0185), (0.013, 0.0185), (-0.013, 0.0185), (-0.013, -0.0185))]
    for p, q_ in zip(c, c[1:]):
        sb.add(PD.limb([p, q_], 0.0078))
    sb.add(PD.limb([P[i_] + N[i_] * 0.0115 + T_ * -0.014, P[i_] + N[i_] * 0.016, P[i_] + N[i_] * 0.0125 + T_ * 0.016], 0.006))
    parts.append(sb.mesh(iron))
    pinp = cloak.at(ca0 + 1.0, 0.012, 0.03, env=True)      # where the strap takes the roll: a ring and a pin, or the Commander's clasp
    pinn = (mant.normal(ca0 - 4.0, 0.45) + Vector((0.1, -0.55, 0.25))).normalized()
    if cmd:
        gc = S('clasp', blend=0.0015, detail=0.0017, color='#6b5426')
        gc.add(PD.group([PD.ball((0, 0, 0), (0.07, 0.016, 0.07)), FS.disc(0.0305, 0.0095), FS.disc(0.0195, 0.006), PD.ball((0, -0.007, 0), (0.026, 0.017, 0.026), blend=0.002),
                         *[PD.ball((0.025 * math.cos(q), -0.0065, 0.025 * math.sin(q)), 0.0072, blend=0.001) for q in [math.tau * k / 9 for k in range(9)]]], blend=0.002, **FS.turned(pinp, pinn)))
        parts.append(gc.mesh(old_gilt))
    else:
        ir_ = S('cloakring', blend=0.001, detail=0.0017, color='#46474a')
        ir_.add(PD.group([PD.limb([(0.0185 * math.cos(q), 0, 0.0185 * math.sin(q)) for q in [math.tau * k / 14 for k in range(14)]] + [(0.0185, 0, 0)], 0.008),
                          PD.limb([(-0.0185, -0.004, 0.0), (0.0, -0.007, 0.001), (0.0195, -0.004, 0.001)], 0.0065)], **FS.turned(pinp, pinn)))
        parts.append(ir_.mesh(iron))

    # ---------------------------------------------------------------- dead men's gear
    if vet:
        q_ = 0.95 * (dl + 0.032) / (M0.f['deltoid'] + 0.032)
        up = Vector((-0.5, -0.06, 1.0))
        P0 = Vector(BD.Frame(sex).joints['sh_r']) + Vector((-0.038, -0.004, 0.036)) * q_
        shp, riv = FS.shoulder_plate(q_ * 1.13)
        sp = S('shoulderplate_vet', blend=0.003, detail=0.0025, color='#46474a')
        sp.add(PD.group(shp, blend=0.003, **FM.seat(P0, up)))
        R = A.frame(up)
        gilt_pts += [P0 + (R @ Vector(p).to_4d()).to_3d() for p in riv]
        parts.append(sp.mesh(blackened))
        # the mantle mended in other people's cloth, in big plain stitches
        for name, m, spans in (('patchbrown_vet', G.cloth('patch_brown', color='#5b4837', blood=0.15, mud=0.0, seed=55, ash=0.2), ((-122.0, -100.0, 0.5, 0.86),)),
                               ('patchgrey_vet', G.cloth('patch_grey', color='#6b6862', blood=0.2, mud=0.0, seed=57, ash=0.1), ((-79.0, -62.0, 0.56, 0.9),))):
            pt = S(name, blend=0.0035, detail=0.0025, color='#5b4837')
            for a0, a1, t0_, t1_ in spans:
                pt.add(mant.cloth(11, thick=0.0105, a0=a0, a1=a1, t0=t0_, t1=t1_, lift=0.0105, rows=8, torn=False, over=1.5, blend=0.0035))
            parts.append(pt.mesh(m))
        sx = S('stitches_vet', blend=0.0005, detail=0.0016, color='#8d7c5c')
        for a0, a1, t0_, t1_ in ((-122.0, -100.0, 0.5, 0.86), (-79.0, -62.0, 0.56, 0.9)):
            for k in range(6):
                u = (k + 0.5) / 6.0 + rnd.uniform(-0.03, 0.03)
                for a, t, al in ((a0 + (a1 - a0) * u, t0_, 1), (a0 + (a1 - a0) * u, t1_, 1), (a0 - 0.6, t0_ + (t1_ - t0_) * u, 0), (a1 + 0.6, t0_ + (t1_ - t0_) * u, 0)):
                    sx.add(PD.limb([mant.at(a - (0 if al else 1.9), t - (0.035 if al else 0), 0.0155), mant.at(a + (0 if al else 1.9), t + (0.035 if al else 0), 0.0155)], 0.0052))
        parts.append(sx.mesh(cordm))

    if gilt_pts:
        gp = S('giltrivets_vet', blend=0.0006, detail=0.0018, color='#6b5426')
        gp.add(FM.rivets(gilt_pts, 0.0115))
        parts.append(gp.mesh(old_gilt))

    # ---------------------------------------------------------------- the head
    if head:
        if look is None:
            look = dict(LK.anchor(sex, commander=cmd, veteran=vet), seed=seed)
        hd = {'tail': _tail_path(mant, H)} if look['style'] == 'tail' else True
        hroot, _ = LK.build_head(look, gaze=16.0 if v.get('portrait') else 0.0, tag=None if look.get('anchor') else look['id'], hood=hd)
        hroot.matrix_world = H
        parts.append(hroot)
    if rev:
        parts.append(K.glow('face_glow', Vector(H.translation) + Vector((0.0, -0.105, 0.012)), '#b98cf0', 0.18, radius=0.012))

    # ---------------------------------------------------------------- the Commander's banner, strapped to the back
    if cmd:
        yp = max(mant.at(90.0, 0.95, 0.012, env=True).y, *(cloak.at(90.0, t, 0.012, env=True).y for t in (0.1, 0.3, 0.5)))

        def V(x, y, z):
            return Vector((x, yp + y, (z + dn) * hf))
        dn = 0.0 if f['bust'] else -0.025       # his stands taller in the frame
        pole = S('banner_pole', color='#3b2c1e')
        pole.add(PD.limb([V(0.02, 0.0, 0.95), V(0.02, 0.02, 1.6), V(0.02, 0.04, 2.21)], [0.037, 0.035, 0.03]),
                 PD.limb([V(-0.292, 0.036, 2.11), V(0.02, 0.032, 2.116), V(0.332, 0.036, 2.106)], [0.023, 0.027, 0.023], blend=0.004))
        parts.append(pole.mesh(wood))
        tip = S('banner_finial', color='#6b5426')      # a plain turned ball on a ring
        tip.add(PD.ball(V(0.02, 0.041, 2.235), 0.054), FM.ring((2.21 + dn) * hf, 0.02, 0.02, 0.014, 0.012, at=(0.02, yp + 0.04, 0)))
        parts.append(tip.mesh(old_gilt))
        flag_m = G.cloth('banner', color='#551714', blood=0.25, mud=0.0, seed=23, device=(0.02, (2.1 + dn - 0.27) * hf, 0.12, '#b39a62'))
        fb = S('banner', color='#551714')
        fb.add(FM.cloth(0.59, 0.57 * hf, folds=5, depth=0.016, thick=0.011, tatter=0.3, bulge=0.012, flare=1.02, seed=seed + 12, rips=2, at=V(0.02, 0.074, 2.104)))
        for x in (-0.262, -0.13, 0.17, 0.302):              # it hangs clear behind the pole, looped over the crossbar
            fb.add(PD.limb([V(x, 0.055 + 0.034 * math.cos(q), 2.107) + Vector((0, 0, 0.0195 * math.sin(q))) for q in [math.tau * k / 12 for k in range(13)]], (0.026, 0.0075, 0.0075), blend=0.003))
        parts.append(fb.mesh(flag_m))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig
