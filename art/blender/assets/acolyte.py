"""ASH ACOLYTE, the Grafted. Asset #4: "reads the Blight and answers it. Every rank of it a bill that comes due."
Modelled in Claude 3D Builds.

Brief (in the Line-Breaker's register): a runaway from the Conclave's grafting cells (a failed apprentice, a seminary
novice, the one survivor of a cohort) who carries the Blight in one arm and spends it for the company, in leather
armour of the Conclave's own make, taken when they ran. A cuirass of boiled leather moulded to the chest with a keel
down its middle, the Conclave's mark on its breast scored through, over a fauld of overlapping bands, scorched
ash-black, worn ash-grey at every edge and dusted pale on the shoulders; a skirt of hardened leather strips to mid-thigh
over a ragged under-robe in the company's oxblood; a high standing collar, open at the throat, that the hood tucks into
(the hood worn low, its front out over the brow so the eyes sit in its shadow and the jaw and the mouth carry the
soldier); on the right arm a leather spaulder of three lames and a vambrace; breeches, tall strapped boots, leather knee
cops; a broad belt, and the company's oxblood again as a sash knotted at the hip. The left arm is bare from the shoulder,
its sleeve torn away, for the graft: the flesh gone ash-grey and bruised violet and split by veins of violet light from
the palm up, bound in dirty bandage and a harness of buckled straps that runs across the chest, a broken Conclave
manacle still locked on the wrist, its chain hanging. Over the open palm floats the ashfire: a white heart in a knot of
violet flame, embers and flakes of ash turning round it, its light on the arm, the armour and the face. A scroll case at
the hip. At 26 px an Acolyte is the hood, the dark ash-leather with its strip skirt, one bare arm, and the violet point
of the ashfire at the hand.

Commander (any class; here on the Acolyte): the banner strapped to the back, one mark of rank (a tarnished gilt clasp
and chain across the collar's throat), the founding scar, fewer loose pieces (the scroll case stays behind). Veteran
(level 5): dead men's gear (a blackened steel spaulder for the leather one, a mail hem under the strips, an iron plate
riveted over the heart), and the graft has taken more: a crust of dull bone has come up through the forearm. Revenant:
the same kit drained to grave-grey, violet light in the cracks and the eyes, and the ashfire burning colder.

Every part is written here as 3D Builds shapes (gb/pd.py, gb/forms.py, gb/forms_acolyte.py) into art/builds/acolyte, one
part per material. What an Acolyte is armed with is not modelled: art/weapons keeps it as the flat picture it was, and
the right fist stands, closed on nothing, exactly where that picture's grip is (pose). The hood keeps the shape the
heads' hair is fitted under (gb/face.py).
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from gb import armor as A
from gb import body as BD
from gb import forms as FM
from gb import forms_acolyte as FA
from gb import garb as GB
from gb import grit as G
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'acolyte'

VARIANTS = {}
for _w in ('', '_spear'):
    for _t, _v in (('', {}), ('_commander', {'commander': True}), ('_veteran', {'veteran': True}),
                   ('_revenant', {'revenant': True}), ('_commander_revenant', {'commander': True, 'revenant': True})):
        for _f, _sex in (('m', 'male'), ('f', 'female')):
            VARIANTS[f'acolyte{_w}{_t}_{_f}'] = dict(_v, sex=_sex, **({'weapon': 'spear'} if _w else {}))

LOW = (-0.2, -0.32, -0.93)              # the line the right fist closes round when it hangs low: down, a little forward
SLEEVE_CUT = 0.3                        # the left sleeve is torn away this far down the upper arm
_LAST = {}                              # sex -> the last build's collar and body (add_head lays a ponytail on them)


def pose(sex, weapon='shortsword'):
    """The Acolyte's body and pose: the left forearm raised forward, the open palm turned up under the ashfire; the
    shortsword low in the right fist, or a spear upright in it (butt on the ground); or (None) the arms at rest."""
    fr = BD.Frame(sex)
    hf, f = fr.hf, fr.f
    if weapon is None:
        return fr
    fr.reach('l', (f['shoulder'] + 0.14, -0.26 * hf, 1.18 * hf), pole=(0.35, 0.45, -1.0))
    fr.open_hand('l', (0.38, -1.0, 0.08), (0.0, 0.0, 1.0))
    if weapon == 'spear':
        fr.reach('r', (-(f['shoulder'] + 0.075), -0.2 * hf, 1.03 * hf), pole=(-0.45, 0.45, -1.0), grip=(0.0, 0.0, 1.0))
    else:
        fr.reach('r', (-(f['shoulder'] + 0.07), -0.045 * hf, 0.915 * hf), pole=(-0.3, 0.4, -1.0),
                 grip=np.array(LOW, np.float32))
    return fr


def palm(fr):
    """The middle of the open left palm (figure space), and where the ashfire floats over it."""
    wr = fr.joints['wr_l']
    d, n = fr.open['l']
    p = wr + d * fr.f['hand'][0] * 0.38 + n * 0.012
    return Vector(p), Vector(p + n * 0.14 * fr.hf)


def head_frame(sex, portrait=False):
    return BD.Frame(sex).head_frame(portrait)


def _tail_path(collar, D, H, hf):
    """A ponytail under the hood, in head space: tied low behind the left ear, brought forward inside the hood along
    the neck and out of its opening under the jaw, then over the collar and down the cuirass on the left of the chest."""
    Hi = H.inverted()
    pts = [Vector((0.058, 0.05, -0.06)), Vector((0.085, 0.005, -0.125)), Vector((0.062, -0.05, -0.18))]
    for a, z, lift in ((-44.0, 1.6 * hf + 0.006, 0.02), (-54.0, 1.535 * hf, 0.016)):
        pts.append(Hi @ collar.point(a, z, lift=lift)[0])
    for a, z, clear in ((-60.0, 1.47 * hf, 0.062), (-64.0, 1.41 * hf, 0.066), (-68.0, 1.34 * hf, 0.062)):
        pts.append(Hi @ D.on(a, z, clear)[0])
    return pts


def add_head(fig, look, sex, portrait=False):
    """Seat a look's head, fitted to the hood, on a figure built with head=False; returns the head's root."""
    last = _LAST.get(sex)
    H = BD.Frame(sex).head_frame(portrait)
    hood = {'tail': _tail_path(last['collar'], last['D'], H, last['hf'])} if (last and look['style'] == 'tail') else True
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
    fr = pose(sex, ('spear' if spear else 'shortsword') if armed else None)
    way, lway = ('up' if spear else 'low') if armed else 'rest', 'raised' if armed else 'rest'      # the arms' poses
    hf, f, f_ = fr.hf, fr.f, sex[0]
    D = FA.Body(fr)
    H = fr.head_frame(v.get('portrait') or v.get('level'))
    s_head = fr.head_scale
    M0 = BD.Frame('male')
    wdef = (fr.hips() - float(fr.torso(1.17)[0])) - (M0.hips() - float(M0.torso(1.17)[0]))
    J = {k: Vector(p) for k, p in fr.joints.items()}
    arm, leg, bust = f['arm'], f['leg'], f['bust']
    hsize = (fr.ratio('hand', 0) + fr.ratio('hand', 1)) / 2
    tier = '_cmd' if cmd else '_vet' if vet else ''
    parts, iron_pts, gilt_pts = [], [], []

    def S(name, blend=0.004, detail=0.0028, color='#3a3536', **k):
        return PD.Sculpt(FAMILY, f'{name}_{f_}', blend=blend, detail=detail, color=color, **k)

    # ---------------------------------------------------------------- materials
    cuir = G.leather('cuirbouilli', color='#262225', blood=0.2, mud=0.8, seed=81, scuff_c='#7d756d', ash=0.55, crackle=0.1, cells=28.0)
    under = G.cloth('underskirt', color='#4c1510', blood=0.3, mud=1.5, grime=0.7, seed=79)
    strap = G.leather('straps', color='#3f2c1e', blood=0.12, mud=1.0, seed=83, crackle=0.1, cells=120.0)
    dstrap = G.leather('darkstraps', color='#2f221a', blood=0.12, mud=1.4, seed=84, crackle=0.1, cells=120.0)
    wool = G.cloth('acolyte_shirt', color='#35302f', blood=0.15, mud=0.8, grime=0.7, seed=71 if not rev else 74)      # (74: no lit vein across the throat)
    hood_m = G.cloth('acolyte_hood', color='#38363f', blood=0.05, mud=0.0, grime=0.8, seed=73, ash=0.6)
    cordm = G.leather('cord', color='#7d7058', seed=44, crackle=0.1)
    breech = G.cloth('breeches', color='#2b2723', blood=0.1, mud=1.6, seed=37)
    sash_m = G.cloth('sash', color='#491510', blood=0.35, mud=0.5, grime=0.9, seed=75)
    linen = G.cloth('bandage', color='#8d826c', blood=0.45, mud=0.0, grime=0.9, seed=78)
    boots = G.leather('boots', color='#30241b', mud=2.4, seed=12, scuff_c='#7b654c', crackle=0.1, cells=110.0)
    gloves = G.leather('gloves', color='#33271d', seed=41, crackle=0.1, cells=120.0)
    case_m = G.leather('scrollcase', color='#4a3020', seed=77, crackle=0.1, cells=120.0)
    old_gilt = G.brass('old_gilt', color='#6c5529', tarnish=0.65, blood=0.1, seed=14, film=0.35)
    iron = G.steel('iron', color='#3b3b3d', rough=0.6, rust=0.7, blood=0.15, seed=6, edge=0.4, scratch=0.4, dirt=0.75)
    blackened = G.steel('blackened', color='#3d3e42', rough=0.55, rust=0.3, blood=0.2, seed=4, edge=0.45, scratch=0.35, dirt=0.6)
    wood = G.wood('wood')
    tone = '#94796a' if sex == 'male' else '#9e8476'
    skin = G.skin('acolyte_skin', tone, windburn=0.3, dirt=0.6)
    if 'l' in fr.open:
        hand_p, fire_at = palm(fr)
    else:
        hand_p = Vector(fr.joints['wr_l'] + fr.hand_dir('l') * f['hand'][0] * 0.38)
    graft = G.graft('graft', tone, tuple(hand_p), reach=0.34 * hf, glow=0.75, light=GB.ASHFIRE[rev][4])

    # ---------------------------------------------------------------- the trunk's sections, `c` off the skin
    def sec(u, c):
        w, tf, tb = (float(x) for x in fr.torso(u))
        return u * hf, w + c, (tf + tb) / 2 + c, (tb - tf) / 2

    def on(u, a, c):
        """A place on the trunk's oval at height u, a degrees round from the figure's left (-90: the front), and the way out."""
        z, hw, hd, oy = sec(u, c)
        q = math.radians(a)
        return Vector((hw * math.cos(q), oy + hd * math.sin(q), z)), Vector((math.cos(q) / hw, math.sin(q) / hd, 0.0)).normalized()

    if bust:
        swell = ((0.06, -float(fr.torso(1.3)[1]) + 0.004, 1.3 * hf), (0.075, 0.066, 0.07))
    else:
        swell = ((0.08, -float(fr.torso(1.36)[1]) + 0.004, 1.365 * hf), (0.088, 0.05, 0.066))

    def clr(u):
        """How far the cuirass stands off him: less at the waist."""
        return float(np.interp(u, (1.17, 1.32), (0.011, 0.02)))

    def front(x, u, c=None):
        """The cuirass's face (its y) at x and height u: the oval, or the breast's swell over it."""
        z, hw, hd, oy = sec(u, clr(u) if c is None else c)
        y = oy - hd * math.sqrt(max(0.0, 1.0 - min(1.0, abs(x) / hw) ** 2))
        (cx, cy, cz), (rx, ry, rz) = swell
        e = 1.0 - ((abs(x) - cx) / rx) ** 2 - ((z - cz) / rz) ** 2
        return min(y, cy - ry * math.sqrt(e)) if e > 0 else y

    def chest(x, u, lift=0.0):
        """A place on it, lifted off it, and the way out."""
        e = 0.012
        n = Vector(((front(x + e, u) - front(x - e, u)) / (2 * e), -1.0, (front(x, u + e) - front(x, u - e)) / (2 * e * hf))).normalized()
        return Vector((x, front(x, u), u * hf)) + n * lift, n

    def hoop(z, clear, h, t, wave=None, n=48, **kw):
        """A band round the trunk at height z, `clear` off the skin: h tall, t thick. Returns (shape, places round it)."""
        P, N = D.ring(z, clear, n=n)
        P = [(P[k - 1] + P[k] * 2 + P[(k + 1) % n]) / 4 for k in range(n)]
        P = [p + Vector((0, 0, wave(360.0 * k / n) if wave else 0.0)) for k, p in enumerate(P)]
        return PD.limb(P + [P[0]], (t, t, h), **kw)

    def round_(a, z, lift):
        """A place at angle a and height z, `lift` off the skin, and the way out."""
        P = [D.on(a + da, z, lift)[0] for da in (-7.5, 0.0, 7.5)]
        return (P[0] + P[1] * 2 + P[2]) / 4, Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0))

    zb = (1.05 + 1.5 * wdef) * hf               # the belt: his at the hips, hers at her natural waist
    ub = zb / hf
    ft = zb + 0.15 * hf                         # the fauld's three bands, from here down to the belt

    # ---------------------------------------------------------------- legs: breeches, tall boots, knee cops
    br_, up_, so_, bs_ = S('breeches', blend=0.008), S('boots', detail=0.0027, color='#2c2119'), S('soles', detail=0.0026), S('bootstraps', blend=0.002, detail=0.0024)
    cops, ib = S('cops', blend=0.003, detail=0.0026), S('bootirons', blend=0.001, detail=0.0018, color='#46474a')
    for side, s in (('l', 1.0), ('r', -1.0)):
        hp, kn, an = J['hp_' + side], J['kn_' + side], J['an_' + side]
        br_.add(PD.limb([hp + Vector((0, 0, -0.02)), hp.lerp(kn, 0.5), kn + Vector((0, 0.004, 0.03)), kn + Vector((0, 0.004, -0.09 * hf))],
                        [2 * leg[0] + 0.004, 2 * leg[1] + 0.012, 2 * leg[2] + 0.018, 2 * leg[2] + 0.016]))
        rnd = random.Random(seed + int(s))
        for k in range(6):                      # bagged over the knee
            br_.add(PD.group([FA.wrinkle((0.13 - 0.032 * k) * hf, leg[2] + 0.014 + 0.012 * (k < 3), -90 + rnd.uniform(-60, 60), rnd.uniform(150, 230), 0.018, rnd.uniform(-0.025, 0.025))], at=kn, blend=0.012))
        up, so, st, bk = FA.tall_boot(an, kn, s, *f['foot'], hf, leg[3], leg[4], 0.425, seed)
        up_.add(PD.group(up, blend=0.006))
        so_.add(PD.group(so, blend=0.002))
        bs_.add(PD.group(st, blend=0.0015))
        for p, yaw in bk:
            ib.add(FA.buckle(0.026, 0.03, 0.0072, **FM.upright(p, yaw)))
        # the knee cop: a hardened cup with a rolled rim and a wing over the outer side, strapped on
        r = leg[2] + 0.017
        c = kn + Vector((0, 0.002, 0.012 * hf))
        cops.add(PD.group([PD.ball((0, -0.012, 0.0), (2 * r + 0.012, 2 * r + 0.022, 0.125 * hf)),
                           PD.cut(PD.slab([(-0.3, 0.012), (0.3, 0.012), (0.3, 0.4), (-0.3, 0.4)], 0.6, on='xy')),
                           PD.limb([(0, -r - 0.012, -0.045), (0, -r - 0.026, 0.0), (0, -r - 0.012, 0.045)], [0.012, 0.017, 0.012], blend=0.012),
                           PD.limb([(-r - 0.002, -0.004, 0.012), (-r * 0.72, -r * 0.74, 0.05), (0, -r - 0.006, 0.06), (r * 0.72, -r * 0.74, 0.05), (r + 0.002, -0.004, 0.012)], 0.0105, blend=0.002),
                           PD.limb([(-r - 0.002, -0.004, -0.012), (-r * 0.72, -r * 0.74, -0.05), (0, -r - 0.006, -0.06), (r * 0.72, -r * 0.74, -0.05), (r + 0.002, -0.004, -0.012)], 0.0105, blend=0.002),
                           PD.ball((s * (r + 0.004), -0.004, 0.0), (0.018, 0.078, 0.088), blend=0.003),
                           PD.raise_(PD.ball((-s * 0.02, -r - 0.012, 0.012), 0.05), by=-0.004, rough=0.02, blend=0.02)],
                          at=c, turn=(-4.0, 0.0, s * 7.0), blend=0.003))
        bs_.add(FM.ring(0.0, leg[2] + 0.015, leg[2] + 0.017, 0.022, 0.011, -35, 215, at=c, blend=0.001))
        iron_pts += [c + Vector((s * (r + 0.0135), -0.01, dz)) for dz in (-0.024, 0.024)]
    parts += [br_.mesh(breech), up_.mesh(boots), so_.mesh(strap), bs_.mesh(dstrap), ib.mesh(iron), cops.mesh(cuir)]

    # ---------------------------------------------------------------- the under-robe, torn; (vet) a dead man's mail
    ring72 = [a * 5.0 for a in range(72)]
    rd = GB.Drape(D, zb + 0.012, 0.455 * hf, ring72, 0.018 if not vet else 0.006, rows=18, oy=0.01, flare=0.05, seed=seed + 2, arms=False, closed=True,
                  hem=lambda a: 0.085 * hf * max(0.0, -math.sin(math.radians(a))) ** 2)               # shorter in front
    robe = FA.Hang(rd, n=17, depth=0.017, start=0.12, power=1.1, seed=seed + 3, drift=5.0, ragged=0.2)
    rb = S('underrobe' + ('_vet' if vet else ''), blend=0.007, detail=0.0032, color='#521712')
    rb.add(robe.cloth(84, thick=0.0105, seed=seed + 3, jag=0.06, gone=0.07, blend=0.0065))
    parts.append(rb.mesh(under))
    if vet:
        md = GB.Drape(D, zb + 0.008, 0.545 * hf, ring72, 0.017, rows=14, oy=0.01, flare=0.03, seed=seed, arms=False, closed=True)
        mail = FA.Hang(md, n=13, depth=0.009, start=0.1, seed=seed + 5, ragged=0.05)
        mm = S('mail_hem', blend=0.008, detail=0.003, color='#4c4e51')
        mm.add(mail.cloth(60, thick=0.012, seed=seed + 5, blend=0.01))
        for k in range(38):                     # its hem dagged, a few points gone
            if k % 9 != 4:
                a = 360.0 * k / 38
                mm.add(PD.group([PD.limb([(0, 0, 0.012), (0, 0, -0.008), (0, 0, -0.022)], [(0.034, 0.0125, 0.012), (0.024, 0.0115, 0.012), (0.011, 0.011, 0.011)])],
                                at=mail.at(a, mail.tear(a) * 0.985), turn=(0, 0, a + 90.0), blend=0.003))
        parts.append(mm.mesh(G.maille('maille', color='#5c5e62', rust=0.35, mud=0.7)))

    # ---------------------------------------------------------------- the skirt of hardened strips
    skirt = GB.Drape(D, zb + 0.012, 0.6 * hf, ring72, 0.028, rows=16, oy=0.01, flare=0.06, seed=seed, arms=False, closed=True)
    sk = S('strips', blend=0.003, detail=0.0027)
    rnd = random.Random(seed + 1)
    ns = 16
    w_ = 0.0635 * (fr.hips() + 0.03) / (M0.hips() + 0.03)
    for k in range(ns):
        a = 360.0 * k / ns
        short = {10: 0.055, 14: 0.03}.get(k, 0.0)            # one broken off short, one worn
        g, riv = FA.strip(skirt, a + rnd.uniform(-1.6, 1.6), zb - 0.004, (0.578 + short + rnd.uniform(-0.016, 0.014)) * hf, w_, lift=0.0105 + 0.003 * (k % 2),
                          lean=rnd.uniform(-4.5, 4.5), curl=rnd.uniform(0.0, 0.014), seed=seed * 31 + k, crack=k in (11, 15, 3), blend=0.0012)
        sk.add(g)
        iron_pts += riv if k != 10 else riv[:1]
    sk.add(hoop(zb + 0.014, 0.027, 0.05, 0.016, blend=0.004), hoop(zb + 0.038, 0.0275, 0.012, 0.018, blend=0.003))      # the band they hang from
    parts.append(sk.mesh(cuir))

    # ---------------------------------------------------------------- shirt: the neck, the shoulders, the right sleeve, the torn left
    dl = f['deltoid']
    st = S('shirt', blend=0.01, detail=0.003, color='#35302f')
    st.add(FM.tube([sec(u, 0.01) for u in (1.36, 1.43, 1.475)], 0.03))
    for s in (1.0, -1.0):
        st.add(PD.limb([(s * 0.05, 0.022, 1.515 * hf), (s * (f['shoulder'] - 0.03), 0.01, 1.468 * hf)], [0.075 + 0.02 * f['traps'], 0.07 + 0.02 * f['traps']], blend=0.02),
               PD.ball((s * (f['shoulder'] + 0.006), 0.0, 1.43 * hf), (2 * dl + 0.02, 2.1 * dl + 0.02, 2.4 * dl + 0.02), blend=0.02))
    st.add(FM.ring(1.478 * hf, f['neck'] + 0.034, f['neck'] + 0.026, 0.02, 0.02, wave=lambda a: 0.028 * hf * math.sin(math.radians(a)), at=(0, 0.004, 0), blend=0.006))     # its neck band, open low
    ny = float(fr.torso(1.45)[1])
    for dz, dy, d_ in ((0.004, 0.004, 0.036), (0.022, 0.014, 0.024)):      # and rucked up inside the scoop of the cuirass
        st.add(PD.limb([(s_ * x, -(ny + 0.012) * math.sqrt(1.0 - (x / 0.16) ** 2) + dy, (1.448 + 0.9 * x * x) * hf + dz) for s_, x in ((-1, 0.1), (-1, 0.066), (-1, 0.033), (1, 0.0), (1, 0.033), (1, 0.066), (1, 0.1))], d_, blend=0.008))
    parts.append(st.mesh(wool))
    ts = S(f'tornsleeve_{lway}', blend=0.005, detail=0.0026, color='#35302f')
    ts.add(FA.torn_sleeve(J['sh_l'], J['el_l'], arm[0] + 0.014, arm[1] + 0.016, cut=SLEEVE_CUT, seed=seed))
    ua = J['el_l'] - J['sh_l']
    for k, (t, x, y, ln, yaw) in enumerate(((0.36, 0.036, -0.035, 0.115, 35.0), (0.42, 0.05, 0.012, 0.085, 80.0), (0.3, 0.004, -0.056, 0.07, 5.0))):
        ts.add(FA.tatter(J['sh_l'] + ua * t + Vector((x, y, 0.012)), ln * hf, 0.034, yaw, sway=(0.012, -0.004), seed=k, blend=0.003))
    parts.append(ts.mesh(wool))
    sl = S(f'sleeve_{way}', blend=0.006, detail=0.0028, color='#35302f')
    sl.add(FA.sleeve(J['sh_r'], J['el_r'], arm[0] + 0.012, arm[1] + 0.013, seed=seed + 2, folds=9),
           PD.ball(J['el_r'], 2 * arm[1] + 0.028, blend=0.01),
           FA.sleeve(J['el_r'], J['wr_r'], arm[2] + 0.012, arm[3] + 0.012, seed=seed + 4, folds=5, t1=0.5))
    v_ = J['wr_r'] - J['el_r']
    sl.add(PD.group([FM.ring(v_.length * t, r_, r_, 0.024, 0.022, wave=lambda a: 0.003 * math.sin(math.radians(a) * 5), blend=0.006) for t, r_ in ((0.2, arm[2] + 0.0095), (0.255, arm[2] + 0.0075))], **FM.seat(J['el_r'], v_)))
    parts.append(sl.mesh(wool))
    th = S('throat', blend=0.02, detail=0.003, color=tone)
    n_ = f['neck']
    kt = 1.0 if not bust else 0.8
    th.add(FM.tube([(1.4 * hf, 0.12 * kt, 0.085 * kt, 0.004), (1.455 * hf, 0.105 * kt, 0.08 * kt, 0.0), (1.495 * hf, n_ + 0.018, n_ + 0.012, 0.002), (1.545 * hf, n_ - 0.004, n_ - 0.004, 0.006)], 0.03),
           PD.limb([(0.012 * kt, -0.077 * kt, 1.462 * hf), (0.06 * kt, -0.068 * kt, 1.478 * hf), (0.105 * kt, -0.03, 1.488 * hf)], [0.018, 0.016, 0.014], pair=True, blend=0.012))
    parts.append(th.mesh(skin))

    # ---------------------------------------------------------------- the cuirass: moulded, keeled, over a banded fauld
    cu = S('cuirass', blend=0.006, detail=0.0026)
    body = [FM.tube([sec(u, clr(u)) for u in (ub - 0.03, 1.1, 1.17, 1.24, 1.32, 1.4, 1.45, 1.478)], 0.03),
            hoop(ft + 0.018 * hf, 0.0085, 0.07 * hf, 0.022, blend=0.014), PD.ball(swell[0], tuple(2 * x for x in swell[1]), pair=True, blend=0.026)]
    body.append(PD.limb([(0, front(0, u) - 0.002, u * hf) for u in (1.2, 1.26, 1.33, 1.4, 1.44)], [0.014, 0.02, 0.021, 0.02, 0.014], blend=0.016))       # the keel
    for s in (1.0, -1.0):                       # under the breast, and two ribs moulded either side
        b0 = (swell[0][2] - swell[1][2] * 0.92) / hf
        body.append(PD.raise_(PD.limb([(s * x, front(s * x, b0 + dz) - 0.002, (b0 + dz) * hf) for x, dz in ((0.018, 0.012), (0.055, -0.004), (0.1, 0.004), (0.14, 0.034))], (0.012, 0.03, 0.012)), by=-0.0045, blend=0.011))
        for u0, x1 in ((1.235, 0.15), (1.265, 0.158)) if not bust else ((1.215, 0.115),):
            body.append(PD.limb([(s * x, front(s * x, u0 - q) - 0.0005, (u0 - q) * hf) for x, q in ((0.035, 0.022), (0.08, 0.004), (x1 - 0.02, -0.002), (x1, 0.006))], [0.006, 0.011, 0.011, 0.005], blend=0.011))
    # the Conclave's mark on the right breast, its long mask, and the scores that struck it out
    mx, mz, mr = -swell[0][0] - 0.002, swell[0][2] + 0.006 * hf, 0.037 if not bust else 0.031

    def on_mark(x, z):
        return (mx + x * mr, front(mx + x * mr, (mz + z * mr) / hf) - 0.001, mz + z * mr)
    body.append(PD.limb([on_mark((0.66 - 0.1 * math.sin(q)) * math.cos(q), 1.05 * math.sin(q)) for q in [math.tau * k / 16 for k in range(16)]] + [on_mark(0.66, 0.0)], 0.0088, blend=0.0022))
    body += [PD.limb([on_mark(s * 0.16, 0.12), on_mark(s * 0.4, 0.3)], 0.0095, blend=0.002) for s in (1.0, -1.0)] + [PD.limb([on_mark(0.0, 0.42), on_mark(0.0, -0.62)], 0.0075, blend=0.0022)]
    for (x0, z0), (x1, z1) in (((-1.2, 0.85), (1.1, -0.7)), ((-0.55, 1.25), (1.25, 0.15))):
        body.append(PD.raise_(PD.limb([on_mark(x0, z0), on_mark(x1, z1)], [(0.004, 0.04, 0.004), (0.0065, 0.04, 0.0065)]), by=-0.006, blend=0.003))
    for c, d_, by in ((chest(0.11, 1.2)[0], 0.09, -0.005), (chest(-0.12, 1.2)[0], 0.08, -0.004), (chest(0.03, 1.4)[0], 0.07, -0.003)):
        body.append(PD.raise_(PD.ball(c, d_), by=by, rough=0.035, blend=0.03))
    for (x0, u0), (x1, u1) in (((0.05, 1.29), (0.13, 1.24)), ((0.03, 1.22), (0.085, 1.19)), ((-0.14, 1.27), (-0.09, 1.21))):      # cuts it took
        body.append(PD.raise_(PD.limb([(x0, front(x0, u0), u0 * hf), (x1, front(x1, u1), u1 * hf)], [(0.005, 0.03, 0.005), (0.003, 0.03, 0.003)]), by=-0.005, blend=0.004))
    body.append(PD.cut(PD.ball((0, -0.12, 1.522 * hf), (0.215, 0.26, 0.142 * hf)), blend=0.004))          # the scooped neck, with a rolled edge
    scoop = [(x, front(x, u) + 0.002, u * hf) for x, u in ((-0.1, 1.468), (-0.088, 1.466), (-0.06, 1.459), (-0.03, 1.4535), (0, 1.452), (0.03, 1.4535), (0.06, 1.459), (0.088, 1.466), (0.1, 1.468))]
    body.append(PD.limb(scoop, 0.0135, blend=0.003))
    cu.add(PD.group(body, blend=0.006))
    nf = 3
    hb = (ft - zb + 0.01 * hf) / nf
    for k in range(nf):                         # each band laps the one below, its lower edge standing off
        zc = ft - hb * (k + 0.5)
        cl_ = 0.0155 + 0.002 * k
        fp = round_(-90 + (14 - 22 * k), zc, cl_)[0]
        cu.add(PD.group([hoop(zc, cl_, hb * 1.3, 0.0135), hoop(zc - hb * 0.6, cl_ + 0.0045, 0.0095, 0.0145, blend=0.002),
                         PD.raise_(hoop(zc - hb * 0.3, cl_ + 0.007, 0.0045, 0.012), by=-0.003, blend=0.003),
                         PD.raise_(PD.ball(fp, 0.06), by=-0.004, rough=0.025, blend=0.02)], blend=0.0015))
        for a in (-150, -118, -62, -30):
            iron_pts.append(round_(a + 4 * k, zc + 0.004, cl_ + 0.0072)[0])
    for s in (1.0, -1.0):                       # the shoulder straps that hang it
        P = [(chest(s * 0.108, 1.425, 0.006)[0], (s * 0.2, -1, 0.35)), (chest(s * 0.112, 1.462, 0.008)[0], (s * 0.2, -0.8, 0.7)), (Vector((s * 0.112, -0.045, 1.512 * hf)), (s * 0.2, -0.4, 1)),
             (Vector((s * 0.112, 0.02, 1.522 * hf)), (s * 0.2, 0.1, 1)), (Vector((s * 0.108, 0.075, 1.48 * hf)), (s * 0.2, 0.8, 0.6))]
        cu.add(FA.band([p for p, _ in P], [Vector(n).normalized() for _, n in P], w=0.05, t=0.0125, blend=0.002))
        iron_pts += [chest(s * (0.108 + dx), 1.432, 0.0125)[0] for dx in (-0.013, 0.013)]
    parts.append(cu.mesh(cuir))

    # ---------------------------------------------------------------- the harness across the chest, that holds the graft
    hx, hu = 0.05, 1.402
    ringp, ringn = chest(hx, hu, 0.012)
    hs = S('harness' + tier, blend=0.002, detail=0.0024, color='#3f2c1e')
    runs = [[(0.104, 1.462), (0.09, 1.442), (hx + 0.012, hu + 0.016)], [(hx - 0.013, hu - 0.012), (0.01, 1.355), (-0.05, 1.29), (-0.1, 1.235), (-0.145, 1.19), (-0.178, 1.16)],
            [(hx + 0.016, hu - 0.004), (0.09, 1.388), (0.13, 1.372), (0.165, 1.36)]]
    if cmd:                                     # and the banner's, crossing it
        runs.append([(-0.104, 1.462), (-0.07, 1.40), (-0.03, 1.33), (0.03, 1.255), (0.09, 1.2), (0.15, 1.16)])
    for j, run in enumerate(runs):
        pn = [chest(x * (1.0 if not bust else 0.84), u, 0.0085 + 0.004 * (j == 3)) for x, u in run]
        P, N = [p for p, _ in pn], [n for _, n in pn]
        mids = []
        for i in range(len(P) - 1):
            mids += [P[i], (P[i] + P[i + 1]) / 2]
        hs.add(FA.band(P, N, w=0.031, t=0.0108, blend=0.001))
        for i in range(1, len(P) - 1):
            iron_pts.append(P[i] + N[i] * 0.006)
    hi = S('harnessring', blend=0.001, detail=0.0018, color='#46474a')
    hi.add(PD.group([PD.limb([(0.0185 * math.cos(q), 0, 0.0185 * math.sin(q)) for q in [math.tau * k / 14 for k in range(14)]] + [(0.0185, 0, 0)], 0.0085)],
                    at=ringp + ringn * 0.004, turn=(math.degrees(math.asin(max(-1, min(1, ringn.z)))) * -1.0, 0, math.degrees(math.atan2(ringn.x, -ringn.y)))))
    pb, nb = chest(-0.085 if not bust else -0.07, 1.252, 0.0165)
    hi.add(FA.buckle(0.03, 0.042, 0.008, at=pb, turn=(0, 45.0, math.degrees(math.atan2(nb.x, -nb.y)))))
    parts += [hs.mesh(strap), hi.mesh(iron)]
    if vet:                                     # a dead man's iron plate riveted over the heart
        c, n = chest(0.092, 1.25, 0.012) if not bust else chest(0.08, 1.29, 0.0065)
        pl = S('heartplate', blend=0.002, detail=0.0022, color='#46474a')
        tz, tx = math.degrees(math.atan2(n.x, -n.y)), -math.degrees(math.asin(n.z))
        pl.add(PD.group([PD.slab([(-0.043, -0.05), (0.038, -0.046), (0.045, 0.043), (-0.036, 0.05)], 0.014, on='xz', corner=0.01, round=0.005),
                         PD.raise_(PD.ball((0.01, -0.006, 0.008), 0.055), by=-0.0035, rough=0.02, blend=0.02),
                         PD.raise_(PD.limb([(-0.03, -0.007, 0.026), (0.02, -0.007, -0.03)], (0.004, 0.02, 0.004)), by=-0.0035, blend=0.003)], at=c, turn=(tx, 0, tz), blend=0.002))
        parts.append(pl.mesh(iron))
        R = (Matrix.Rotation(math.radians(tz), 3, 'Z') @ Matrix.Rotation(math.radians(tx), 3, 'X'))
        gilt_pts += [c + R @ Vector((x, -0.0085, z)) for x, z in ((-0.032, -0.038), (0.028, -0.036), (0.034, 0.033), (-0.027, 0.039))]

    # ---------------------------------------------------------------- the right arm: spaulder, vambrace, glove
    q_ = 0.97 * (f['deltoid'] + 0.025) / (M0.f['deltoid'] + 0.025)
    a_, b_, c_ = J['sh_r'], J['el_r'], J['wr_r']
    u_ = b_ - a_
    up = Vector((-0.42, -0.04, 1.0))
    P0 = a_ + Vector((-0.024, 0.0, 0.004)) * q_
    dome = [PD.ball((0, 0, 0), (0.252 * q_, 0.264 * q_, 0.176 * q_)),
            PD.ball((0.05 * q_, -0.08 * q_, -0.012 * q_), (0.165 * q_, 0.13 * q_, 0.165 * q_), blend=0.03),
            PD.ball((0.05 * q_, 0.08 * q_, -0.012 * q_), (0.165 * q_, 0.13 * q_, 0.165 * q_), blend=0.03),
            PD.cut(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 0.2, on='xy', at=(0, 0, -0.12 * q_)), blend=0.002),
            FM.ring(-0.021 * q_, 0.131 * q_, 0.133 * q_, 0.014, 0.0145, blend=0.003)]
    for x in (-0.05, 0.0, 0.05):                # ridges pressed over the crown of it
        dome.append(PD.limb([(x * 1.5 * q_, -0.12 * q_, 0.0), (x * 1.15 * q_, -0.075 * q_, (0.066 - abs(x) * 0.25) * q_), (x * q_, 0, (0.0885 - abs(x) * 0.22) * q_), (x * 1.15 * q_, 0.08 * q_, (0.064 - abs(x) * 0.25) * q_)],
                            0.0125 if x == 0 else 0.0095, blend=0.009))
    dome.append(PD.raise_(FM.ring(-0.002 * q_, 0.132 * q_, 0.134 * q_, 0.0045, 0.02), by=-0.003, blend=0.003))
    dome.append(PD.raise_(PD.ball((-0.07 * q_, -0.075 * q_, 0.05 * q_), 0.09 * q_), by=-0.006, rough=0.04, blend=0.04))
    dome.append(PD.raise_(PD.limb([(-0.02 * q_, -0.12 * q_, 0.05 * q_), (-0.09 * q_, -0.06 * q_, 0.065 * q_)], [(0.006, 0.05, 0.03), (0.004, 0.05, 0.03)]), by=-0.005, blend=0.004))
    for k in range(3):
        z, r = (-0.052 - 0.043 * k) * q_, (0.129 - 0.0075 * k) * q_
        dome.append(PD.group([FM.ring(z, r, r * 1.02, 0.056 * q_, 0.0135), FM.ring(z - 0.023 * q_, r + 0.0035, r * 1.02 + 0.0035, 0.0095, 0.014, blend=0.002),
                              PD.raise_(PD.ball((-r * math.cos(k * 1.1), -r * math.sin(0.5 + k * 0.5), z), 0.05), by=-0.004, rough=0.02, blend=0.02)], blend=0.0015))
        for a in (-158, -118, -78):
            q = math.radians(a)
            (gilt_pts if vet else iron_pts).append(P0 + (A.frame(up) @ Vector(((r + 0.008) * math.cos(q), (r * 1.02 + 0.008) * math.sin(q), z + 0.002)).to_4d()).to_3d())
    sp = S('spaulder' + ('_vet' if vet else ''), blend=0.003, detail=0.0026)
    sp.add(PD.group(dome, blend=0.003, **FM.seat(P0, up)))
    parts.append(sp.mesh(blackened if vet else cuir))
    fa = c_ - b_
    L = fa.length
    fwd = abs(fa.normalized().y) > 0.55
    back = (0.0, 0.0, -1.0) if fwd else (0.0, 1.0, 0.0)
    vb, vs, gl = S(f'vambrace_{way}', blend=0.003, detail=0.0025), S(f'vambrace_straps_{way}', blend=0.002, detail=0.0022), S(f'glove_{way}', blend=0.003, detail=0.0022, color='#33271d')
    t0, t1 = 0.27, 0.93
    r0, r1 = arm[2] + 0.021, arm[3] + 0.0175
    rr = lambda t: r0 + (r1 - r0) * (t - t0) / (t1 - t0)          # noqa: E731
    shape = [FM.tube([(L * t0, r0, r0), (L * (t0 + t1) / 2, rr(0.6) + 0.002, rr(0.6) + 0.001), (L * t1, r1, r1)], 0.016),
             PD.ball((0, 0, L * t0), (2 * r0 - 0.004, 2 * r0 - 0.004, 0.03)), FM.ring(L * t0, r0 + 0.002, r0 + 0.002, 0.015, 0.0145, blend=0.002), FM.ring(L * t1, r1 + 0.003, r1 + 0.003, 0.015, 0.0135, blend=0.002),
             PD.limb([(0, -r0 - 0.001, L * (t0 + 0.03)), (0, -rr(0.6) - 0.004, L * 0.6), (0, -r1 - 0.001, L * (t1 - 0.03))], 0.013, blend=0.01)]
    for a in (-150, -30):
        q = math.radians(a)
        shape.append(PD.limb([(rr(t) * math.cos(q), rr(t) * math.sin(q), L * t) for t in (t0 + 0.04, 0.6, t1 - 0.04)], 0.0095, blend=0.004))
    shape.append(PD.raise_(PD.ball((0.02, -r0, L * 0.5), 0.05), by=-0.004, rough=0.02, blend=0.02))
    seat = FM.seat(b_, fa, back)
    vb.add(PD.group(shape, blend=0.003, **seat))
    vi = S(f'vambrace_irons_{way}', blend=0.001, detail=0.0018, color='#46474a')
    for t in (0.42, 0.76):
        r = rr(t) + 0.0075
        vs.add(PD.group([FM.ring(L * t, r, r, 0.021, 0.0105)], **seat))
        q = math.radians(-128.0 if not fwd else -60.0)
        vi.add(PD.group([FA.buckle(0.026, 0.03, 0.007, at=((r + 0.007) * math.cos(q), (r + 0.007) * math.sin(q), L * t), turn=(0, 0, math.degrees(q) + 90.0))], **seat))
    held = 'r' in fr.grip
    g = Vector(fr.grip['r']) if held else Vector((0.0, -1.0, 0.0))
    pal = Vector(fr._palm('r', np.array(fa.normalized()))) if held else Vector((1.0, 0.12, 0.0))
    z_ = fa.normalized()
    yy = -(pal - z_ * pal.dot(z_)).normalized()
    thumb = 1.0 if yy.cross(z_).dot(g) > 0 else -1.0
    s_ = hsize
    fist = FA.fist(s_, thumb)
    gl.add(PD.group(fist, blend=0.003, **FM.hand_frame(c_, fa, g, pal)))
    parts += [vb.mesh(cuir), vs.mesh(dstrap), vi.mesh(iron), gl.mesh(gloves)]

    # ---------------------------------------------------------------- the graft: bare flesh, bandage, harness, manacle
    sh, el, wr = J['sh_l'], J['el_l'], J['wr_l']
    ua, fa = el - sh, wr - el
    Lu, Lf = ua.length, fa.length
    fwd = abs(fa.normalized().y) > 0.55
    fback, uback = (0.0, 0.0, -1.0) if fwd else (0.0, 1.0, 0.0), (0.0, 1.0, 0.0)
    fr_ = lambda t: float(np.interp(t, (0, 0.24, 0.62, 1.0), (arm[1] + 0.005, arm[2] + 0.0065, arm[2] * 0.86 + 0.002, arm[3] + 0.0035)))      # noqa: E731
    ur_ = lambda t: float(np.interp(t, (0, 0.5, 1.0), (arm[0] + 0.003, arm[0] + 0.001, arm[1] + 0.004)))        # noqa: E731
    fl = S(f'graft_{lway}', blend=0.008, detail=0.0023, color='#6a5c68')
    fl.add(PD.group([PD.limb([(0, 0, Lu * t) for t in (0.1, 0.5, 1.0)], [2 * ur_(t) for t in (0.1, 0.5, 1.0)]),
                     PD.limb([(-0.004, -arm[0] * 0.42, Lu * 0.24), (0, -arm[0] * 0.5, Lu * 0.52), (0, -arm[0] * 0.26, Lu * 0.84)], [arm[0] * 0.8, arm[0] * 1.24, arm[0] * 0.7], blend=0.014),       # biceps
                     PD.limb([(0, arm[0] * 0.4, Lu * 0.2), (0.004, arm[0] * 0.46, Lu * 0.45), (0, arm[0] * 0.3, Lu * 0.75)], [arm[0] * 0.9, arm[0] * 1.2, arm[0] * 0.7], blend=0.014)],                # triceps
                    **FM.seat(sh, ua, uback)))
    fshape = [PD.limb([(0, 0, Lf * t) for t in (0.0, 0.24, 0.62, 1.0)], [2 * fr_(t) for t in (0.0, 0.24, 0.62, 1.0)]), PD.ball((0, 0.006, 0), 2 * arm[1] + 0.012)]
    for q0, q1, a, b, d_ in ((-150, -115, 0.05, 0.62, 0.034), (-62, -80, 0.08, 0.7, 0.03), (-8, -40, 0.1, 0.72, 0.028)):       # the forearm's bellies, drawn long
        fshape.append(PD.limb([(fr_(t) * 0.62 * math.cos(math.radians(q0 + (q1 - q0) * u)), fr_(t) * 0.62 * math.sin(math.radians(q0 + (q1 - q0) * u)), Lf * t)
                               for u, t in ((u, a + (b - a) * u) for u in (0.0, 0.35, 0.7, 1.0))], [d_ * 0.7, d_ * 1.1, d_ * 0.85, d_ * 0.4], blend=0.01))
    for q in (-104, -84, -62):                  # cords standing at the wrist
        c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
        fshape.append(PD.limb([(fr_(t) * 0.93 * c, fr_(t) * 0.93 * s, Lf * t) for t in (0.6, 0.8, 1.02)], [0.006, 0.0095, 0.0085], blend=0.006))
    rnd = random.Random(seed + 9)
    for k in range(6):                          # veins swollen under the skin, branching up from the wrist
        q, pts = -160 + 32 * k + rnd.uniform(-8, 8), []
        for i in range(8):
            t = 1.0 - 0.118 * i
            q += rnd.uniform(-13, 13)
            r = fr_(t) + 0.002
            pts.append((r * math.cos(math.radians(q)), r * math.sin(math.radians(q)), Lf * t))
        fshape.append(PD.group([PD.limb(pts, [0.0085, 0.0088, 0.0082, 0.0085, 0.0076, 0.0078, 0.0066, 0.004])], blend=0.0045))
    fl.add(PD.group(fshape, blend=0.008, **FM.seat(el, fa, fback)))
    d_h = Vector(fr.hand_dir('l'))
    if armed:
        fl.add(PD.group(FA.cradle(hsize * 1.03, thumb=-1.0), blend=0.005 * hsize, **FM.hand_frame(wr, d_h, None, Vector(fr.open['l'][1]))))
    else:
        fl.add(PD.group(FM.open_hand(hsize, thumb=1.0), blend=0.005, **FM.hand_frame(wr, d_h, None, (-1.0, 0.1, 0.0))))
    parts.append(fl.mesh(graft, wear=0.004))

    bn = S(f'bandage_{lway}', blend=0.0015, detail=0.0025, color='#8d826c')
    b0, b1 = 0.1, 0.44
    bn.add(FA.wound(el + fa * b0, el + fa * b1, lambda t: fr_(b0 + (b1 - b0) * t) + 0.007, w=0.037, t=0.0125, pitch=0.0235, side=1.0, seed=seed, back=fback))
    under_ = el + fa * (b1 - 0.03) + Vector((0.012, 0, -fr_(b1) - 0.006))
    bn.add(FA.tatter(under_, 0.15 * hf, 0.032, 62.0, sway=(0.03, 0.014), seed=5, blend=0.002),              # its loose end, and a shorter
           FA.tatter(el + fa * (b0 + 0.03) + Vector((0.034, 0, -0.022)), 0.085 * hf, 0.03, 100.0, sway=(0.022, 0.0), seed=8, blend=0.002))
    parts.append(bn.mesh(linen))

    hb_, irn = S(f'armstraps_{lway}', blend=0.0015, detail=0.0022, color='#3f2c1e'), S(f'armirons_{lway}', blend=0.001, detail=0.0018, color='#46474a')
    for (o, dv, bk, rad, L_), t, ang in (((sh, ua, uback, ur_, Lu), 0.56, -58.0), ((sh, ua, uback, ur_, Lu), 0.84, -40.0), ((el, fa, fback, fr_, Lf), 0.3, -70.0), ((el, fa, fback, fr_, Lf), 0.62, -96.0)):
        r = rad(t) + (0.0195 if t == 0.3 else 0.0075 if L_ == Lu else 0.004)
        ry = r + (arm[0] * 0.09 if t == 0.56 else 0.0)
        tl = 0.006 if t in (0.56, 0.62) else -0.005
        wav = lambda a, tl=tl: tl * math.sin(math.radians(a))       # noqa: E731
        st_ = FM.seat(o, dv, bk)
        q = math.radians(ang)
        hb_.add(PD.group([FM.ring(L_ * t, r, ry, 0.026, 0.0105, wave=wav), FM.ring(L_ * t + 0.011, r + 0.0008, ry + 0.0008, 0.005, 0.0105, wave=wav, blend=0.001),
                          FM.ring(L_ * t - 0.011, r + 0.0008, ry + 0.0008, 0.005, 0.0105, wave=wav, blend=0.001),
                          PD.limb([((r + 0.0065) * math.cos(q - e), (ry + 0.0065) * math.sin(q - e), L_ * t + wav(ang - math.degrees(e)) - 0.006 * i) for i, e in enumerate((0.25, 0.6, 0.95))], [(0.0085, 0.0085, 0.021)] * 3, blend=0.001)], **st_))
        irn.add(PD.group([FA.buckle(0.03, 0.036, 0.008, at=((r + 0.008) * math.cos(q), (ry + 0.008) * math.sin(q), L_ * t + wav(ang)), turn=(0, 0, ang + 90.0))], **st_))
        for e in (0.55, 0.85, 2.2, 2.9):
            irn.add(PD.group([PD.ball(((r + 0.0085) * math.cos(q + e), (ry + 0.0085) * math.sin(q + e), L_ * t + wav(ang + math.degrees(e))), 0.0095)], **st_))
    band, chain = FA.manacle(el + fa * 0.87, fa, arm[3] + 0.0085, back=fback)
    irn.add(*band)
    irn.add(*chain)
    parts += [hb_.mesh(strap), irn.mesh(iron)]
    if vet:                                     # the graft has taken more: dull knuckled bone come up through the skin
        cr = S(f'crust_{lway}', blend=0.005, detail=0.0022, color='#b3a88f')
        rnd = random.Random(seed + 14)
        lumps = []
        for t, a, d_ in ((0.5, -112, 0.03), (0.56, -72, 0.034), (0.66, -120, 0.027), (0.71, -84, 0.034), (0.76, -50, 0.026), (0.52, -34, 0.026), (0.79, -108, 0.022)):
            q = math.radians(a)
            r = fr_(t) + 0.001
            lumps.append(PD.group([PD.ball((0, 0, 0), (d_, d_ * 0.62, d_ * 1.35)), PD.ball((d_ * 0.12, -d_ * 0.2, d_ * 0.2), (d_ * 0.62, d_ * 0.42, d_ * 0.7), blend=0.004),
                                   PD.raise_(PD.ball((0, -d_ * 0.2, 0), d_), by=-0.0025, rough=0.009, blend=0.004)],
                                  at=(r * math.cos(q), r * math.sin(q), Lf * t), turn=(rnd.uniform(-14, 14), rnd.uniform(-30, 30), a + 90.0), blend=0.003))
        cr.add(PD.group(lumps, blend=0.003, **FM.seat(el, fa, fback)))
        parts.append(cr.mesh(G.cloth('bone', color='#a59a80', blood=0.3, mud=0.0, grime=0.9, seed=58, kind='bone')))

    # ---------------------------------------------------------------- the belt, its pouch, the sash
    bc = 0.041
    bl = S('belt', blend=0.0015, detail=0.0024, color='#3f2c1e')
    bl.add(PD.group([hoop(zb, bc, 0.052, 0.014), hoop(zb + 0.0225, bc + 0.002, 0.007, 0.014, blend=0.001), hoop(zb - 0.0225, bc + 0.002, 0.007, 0.014, blend=0.001)], blend=0.0015))
    yb = round_(-90.0, zb, bc)[0].y
    bl.add(PD.limb([(-0.02, yb - 0.009, zb), (-0.062, yb - 0.007, zb - 0.001), (-0.08, yb - 0.0085, zb - 0.02), (-0.084, yb - 0.018, zb - 0.07), (-0.081, yb - 0.03, zb - 0.16 * hf)],
                   [(0.034, 0.0105, 0.036), (0.034, 0.0105, 0.036), (0.034, 0.0105, 0.034), (0.034, 0.0095, 0.03), (0.026, 0.0085, 0.016)], blend=0.0015))
    pp, pn = round_(-132.0, zb - 0.052, bc + 0.031)
    bl.add(FM.pouch(pp, -42.0, w=0.082, h=0.088, d=0.05, blend=0.002), PD.limb([round_(-132.0, zb, bc + 0.0095)[0] + Vector((0, 0, dz)) for dz in (-0.03, 0.028)], (0.016, 0.016, 0.02), blend=0.002))
    parts.append(bl.mesh(strap))
    for a in range(-150, 0, 21):
        if abs(a + 90) > 12:
            iron_pts.append(round_(a, zb, bc + 0.0072)[0])
    bb = S('beltbuckle', blend=0.0015, detail=0.0018, color='#46474a')
    bb.add(PD.group([PD.slab([(-0.03, -0.036), (0.03, -0.036), (0.03, 0.036), (-0.03, 0.036)], 0.014, on='xz', corner=0.012, round=0.006), PD.cut(PD.slab([(-0.0175, -0.0225), (0.0175, -0.0225), (0.0175, 0.0225), (-0.0175, 0.0225)], 0.05, on='xz', corner=0.005)),
                     PD.limb([(-0.03, -0.007, 0), (0.028, -0.007, 0)], 0.009)], at=(0.012, yb - 0.012, zb), turn=(0, 3.0, 2.0)))
    parts.append(bb.mesh(iron))
    ss = S('sash', blend=0.004, detail=0.0024, color='#5c1c15')
    zs, sc_ = zb - 0.036, 0.0555
    slung = lambda a: -0.02 * math.cos(math.radians(a - 306.0))              # noqa: E731  (lower toward the knot)
    rnd = random.Random(seed + 40)
    for k, (dz, d_) in enumerate(((0.004, 0.014), (-0.01, 0.02), (-0.023, 0.017), (-0.036, 0.013))):          # wound round under the belt, bunched and slack
        P, _ = D.ring(zs + dz, sc_ + 0.0015 * k - 0.003 * (k == 3), n=48)
        ph = [rnd.uniform(0, math.tau) for _ in range(3)]
        P = [p + Vector((0, 0, slung(7.5 * i) + 0.0065 * math.sin(math.radians(7.5 * i) * (2 + k) + ph[0]) + 0.003 * math.sin(math.radians(7.5 * i) * 9 + ph[1]))) for i, p in enumerate(P)]
        W = [d_ * (1.0 + 0.35 * math.sin(math.radians(7.5 * i) * (4 + k) + ph[2])) for i in range(48)]
        ss.add(PD.limb(P + [P[0]], [(0.012 + w * 0.2, 0.012 + w * 0.2, w) for w in W + [W[0]]], blend=0.0025))
    kq = math.radians(-54.0)
    kp, out_ = round_(-54.0, zs - 0.036, sc_ + 0.018)
    tn = Vector((-math.sin(kq), math.cos(kq), 0))
    ss.add(PD.ball(kp, (0.046, 0.04, 0.044), blend=0.006), PD.limb([kp - tn * 0.032 + Vector((0, 0, 0.016)), kp - tn * 0.008 + out_ * 0.02 + Vector((0, 0, 0.006)), kp + tn * 0.03 - Vector((0, 0, 0.016))], [0.026, 0.034, 0.026], blend=0.004),
           PD.limb([kp - tn * 0.026 - Vector((0, 0, 0.014)), kp + out_ * 0.022 - Vector((0, 0, 0.004)), kp + tn * 0.032 + Vector((0, 0, 0.012))], [0.018, 0.026, 0.02], blend=0.003),
           PD.raise_(PD.limb([kp - tn * 0.018 + out_ * 0.034 + Vector((0, 0, -0.01)), kp + tn * 0.02 + out_ * 0.032 + Vector((0, 0, 0.01))], 0.006), by=-0.004, blend=0.004))
    for k, (da, ln, w0, ry) in enumerate(((-7.0, 0.31, 0.082, 5.0), (8.0, 0.235, 0.072, -9.0))):
        p, n = skirt.point(-54.0 + da * 0.5, zs - 0.05, lift=0.034 + 0.008 * k)
        ss.add(FA.rag_end(p, w0, ln * hf, -54.0 + da + 90.0, tip=-8.0, roll=ry, seed=seed + 20 + k, blend=0.002))
    parts.append(ss.mesh(sash_m))

    # ---------------------------------------------------------------- the collar, and the hood tucked into it
    s_hr = s_head / 1.08
    collar = GB.Drape(D, 1.6 * hf, 1.465 * hf, [-60.0 + 5.0 * k for k in range(61)], 0.02, rows=10, oy=0.02, collar=(0.138 * s_hr, 0.25), seed=seed, arms=False)
    cl = S('collar', blend=0.004, detail=0.0026)
    rnd = random.Random(seed + 31)
    nc = 58
    wave = lambda a: (0.006 * math.sin(math.radians(a) * 4.0 + 1.0) + 0.003 * math.sin(math.radians(a) * 9.0)) * hf        # noqa: E731
    zt, zl = 1.6 * hf, 1.462 * hf

    def coll(a, t, lift=0.0):
        """A place on the collar, t of the way down it, lifted off it; its foot turned out over the shoulders."""
        z = zt + wave(a) * (1 - t) + (zl - zt) * t
        return collar.point(a, min(z, zt), lift + 0.012 * t ** 4)[0] + Vector((0, 0, z - min(z, zt)))
    for k in range(nc):
        a = -60.0 + 300.0 * k / (nc - 1)
        pts = [coll(a, t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        u_, w__ = coll(a - 2.6, 0.9), coll(a + 2.6, 0.9)
        wd = [max(0.016, (coll(a + 2.6, t) - coll(a - 2.6, t)).length * 2.1) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        cl.add(FA.flat(pts, wd, 0.0125, math.degrees(math.atan2(w__.y - u_.y, w__.x - u_.x)), blend=0.008))
    angs = [-60.0 + 300.0 * k / 36 for k in range(37)]
    cl.add(PD.limb([coll(a, 0.0) for a in angs], 0.0175, blend=0.003), PD.limb([coll(a, 0.16, 0.0055) for a in angs], 0.0085, blend=0.003), PD.limb([coll(a, 1.0) for a in angs], 0.0155, blend=0.003))
    for a in (-60.0, 240.0):
        cl.add(PD.limb([coll(a, t) for t in (0.0, 0.35, 0.7, 1.0)], 0.0165, blend=0.003))
    for a in (-38.0, -8.0, 28.0, 90.0, 152.0, 188.0, 218.0):        # stiffened with ribs, riveted top and bottom
        cl.add(PD.limb([coll(a, t, 0.0045) for t in (0.2, 0.5, 0.78, 0.96)], [0.0105, 0.012, 0.012, 0.008], blend=0.004))
        iron_pts += [coll(a, t, 0.0115) for t in (0.24, 0.86)]
    for a, t in ((-22.0, 0.55), (60.0, 0.4)):
        cl.add(PD.raise_(PD.ball(coll(a, t, 0.005), 0.06), by=-0.003, rough=0.045, blend=0.03))
    parts.append(cl.mesh(cuir))
    _LAST[sex] = {'collar': collar, 'D': D, 'hf': hf}
    hd_ = PD.Sculpt(FAMILY, 'hood', blend=0.005, detail=0.0026, color='#37343a')         # in head space: one hood fits both
    hd_.add(*FA.hood(0.011, seed))
    hood = hd_.mesh(hood_m)
    hood.matrix_world = H
    parts.append(hood)
    hs_ = PD.Sculpt(FAMILY, 'hoodstitches', blend=0.0005, detail=0.0016, color='#7d7058')
    hs_.add(*FA.hood_stitches(0.011, seed))
    hst = hs_.mesh(cordm)
    hst.matrix_world = H
    parts.append(hst)

    # ---------------------------------------------------------------- the ashfire over the open palm
    if armed:
        parts += ashfire(fire_at, rev, seed)

    # ---------------------------------------------------------------- the scroll case, at the right hip
    if not cmd:
        cp, cn = skirt.point(150.0, zb - 0.03, lift=0.03)
        d = Vector((-0.1, 0.25, -1.0)).normalized()
        a_, b_ = cp + cn * 0.018 - d * 0.03, cp + cn * 0.026 + d * 0.28
        sc, si = S('scrollcase', blend=0.002, detail=0.0024, color='#4a3020'), S('scrollirons', blend=0.0015, detail=0.002, color='#46474a')
        Ls = (b_ - a_).length
        st_ = FM.seat(a_, d)
        sc.add(PD.group([FM.tube([(0, 0.027, 0.027), (Ls * 0.5, 0.0275, 0.0275), (Ls, 0.026, 0.026)], 0.016), PD.limb([(0, -0.027, 0.03), (0, -0.0275, Ls * 0.5), (0, -0.026, Ls - 0.02)], 0.009, blend=0.003),
                         PD.raise_(PD.ball((-0.02, -0.02, Ls * 0.6), 0.05), by=-0.004, rough=0.02, blend=0.02)], **st_))
        for t in (0.3, 0.72):
            sc.add(PD.group([FM.ring(Ls * t, 0.0305, 0.0305, 0.018, 0.009)], blend=0.001, **st_))
        sc.add(PD.limb([round_(158.0, zb + 0.02, bc + 0.01)[0], round_(158.0, zb - 0.02, bc + 0.02)[0], a_ + d * Ls * 0.3 - cn * 0.02], (0.016, 0.016, 0.012), blend=0.002))
        si.add(PD.group([FM.tube([(-0.034, 0.02, 0.02), (-0.028, 0.029, 0.029), (0.012, 0.031, 0.031)], 0.01), FM.ring(0.012, 0.031, 0.031, 0.009, 0.009, blend=0.002),
                         FM.tube([(Ls - 0.018, 0.0295, 0.0295), (Ls + 0.008, 0.0285, 0.0285), (Ls + 0.016, 0.02, 0.02)], 0.01), FM.ring(Ls - 0.018, 0.03, 0.03, 0.009, 0.009, blend=0.002)], **st_))
        parts += [sc.mesh(case_m), si.mesh(iron)]

    # ---------------------------------------------------------------- rank: a gilt clasp across the collar's throat
    if cmd:
        gc = S('clasp', blend=0.0015, detail=0.0018, color='#6b5426')
        ends = [(coll(a, 0.5, 0.012), Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0.25)).normalized()) for a in (-60.0, 240.0)]
        for p, n in ends:
            gc.add(PD.group([PD.ball((0, 0, 0), (0.06, 0.014, 0.06)), _disc(0.026, 0.0085), PD.ball((0, -0.006, 0), (0.024, 0.016, 0.024), blend=0.002),
                             *[PD.ball((0.0175 * math.cos(q), -0.006, 0.0175 * math.sin(q)), 0.0075, blend=0.001) for q in [math.tau * k / 7 for k in range(7)]]],
                            at=p, turn=(-14.0, 0, math.degrees(math.atan2(n.x, -n.y))), blend=0.002))
        A0, B0 = ends[0][0] + ends[0][1] * 0.008, ends[1][0] + ends[1][1] * 0.008
        for sag, m in ((0.034, 9), (0.062, 11)):              # two swags of chain between
            pts = [A0.lerp(B0, i / m) + Vector((0, -0.024 * math.sin(math.pi * i / m), -sag * hf * math.sin(math.pi * i / m) - 0.008)) for i in range(m + 1)]
            for i in range(m):
                p, dv = (pts[i] + pts[i + 1]) / 2, (pts[i + 1] - pts[i])
                wv = Vector((0, -1, 0)).cross(dv).normalized() if i % 2 else Vector((0, -1, 0.3)).normalized()
                h, w = dv.length * 0.66, 0.0075
                loop = [p + dv.normalized() * h * math.cos(q) + wv * w * math.sin(q) for q in [math.tau * k / 8 for k in range(8)]]
                gc.add(PD.limb(loop + [loop[0]], 0.0058, blend=0.0005))
        parts.append(gc.mesh(old_gilt))

    # ---------------------------------------------------------------- rivets
    ir = S('rivets' + tier, blend=0.0006, detail=0.0018, color='#46474a')
    ir.add(FM.rivets(iron_pts, 0.0115))
    parts.append(ir.mesh(iron))
    if gilt_pts:
        gp = S('giltrivets', blend=0.0006, detail=0.0018, color='#6b5426')
        gp.add(FM.rivets(gilt_pts, 0.0125))
        parts.append(gp.mesh(old_gilt))

    # ---------------------------------------------------------------- the head
    if head:
        if look is None:
            look = dict(LK.anchor(sex, commander=cmd, veteran=vet), seed=seed)
        hood = {'tail': _tail_path(collar, D, H, hf)} if look['style'] == 'tail' else True
        hroot, _ = LK.build_head(look, gaze=16.0 if v.get('portrait') else 0.0, tag=None if look.get('anchor') else look['id'], hood=hood)
        hroot.matrix_world = H
        parts.append(hroot)
    if rev:
        parts.append(K.glow('face_glow', Vector(H.translation) + Vector((0.0, -0.105, 0.012)), '#b98cf0', 0.18, radius=0.012))

    # ---------------------------------------------------------------- the Commander's banner, strapped to the back
    if cmd:
        yb = max(D.on(90.0, 1.25 * hf, 0.06)[0].y, skirt.point(90.0, 0.9 * hf, lift=0.03)[0].y)

        def V(x, y, z):
            return Vector((x, yb + y, z * hf))
        pole = S('banner_pole', color='#3b2c1e')
        pole.add(PD.limb([V(0.02, 0.0, 0.95), V(0.02, 0.02, 1.6), V(0.02, 0.04, 2.3)], [0.037, 0.035, 0.03]),
                 PD.limb([V(-0.292, 0.036, 2.2), V(0.02, 0.032, 2.206), V(0.332, 0.036, 2.196)], [0.023, 0.027, 0.023], blend=0.004))
        parts.append(pole.mesh(wood))
        tip = S('banner_finial', color='#6b5426')      # a plain turned ball on a ring
        tip.add(PD.ball(V(0.02, 0.041, 2.325), 0.054), FM.ring(2.3 * hf, 0.02, 0.02, 0.014, 0.012, at=(0.02, yb + 0.04, 0)))
        parts.append(tip.mesh(old_gilt))
        flag_m = G.cloth('banner', color='#551714', blood=0.25, mud=0.0, seed=23, device=(0.02, (2.19 - 0.29) * hf, 0.12, '#b39a62'))
        fb = S('banner', color='#551714')
        fb.add(FM.cloth(0.59, 0.61 * hf, folds=5, depth=0.016, thick=0.011, tatter=0.3, bulge=0.012, flare=1.02, seed=seed + 12, rips=2, at=V(0.02, 0.074, 2.194)))
        for x in (-0.262, -0.13, 0.17, 0.302):              # it hangs clear behind the pole, looped over the crossbar
            fb.add(PD.limb([V(x, 0.055 + 0.034 * math.cos(q), 2.197) + Vector((0, 0, 0.0195 * math.sin(q))) for q in [math.tau * k / 12 for k in range(13)]], (0.026, 0.0075, 0.0075), blend=0.003))
        parts.append(fb.mesh(flag_m))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig


def _disc(r, d):
    """The raised rim of a clasp's disc, lying on -Y."""
    return PD.limb([(r * math.cos(q), -0.003, r * math.sin(q)) for q in [math.tau * k / 14 for k in range(14)]] + [(r, -0.003, 0.0)], d, blend=0.002)


def _burning(name, core, rim, strength, body):
    """Flame: bright where it is seen through its thickness, deeper in colour and clear toward its edges and its tips."""
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.remove(N['Principled BSDF'])
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    tc, sep = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Object'], sep.inputs[0])
    thick = M._math(nt, 'SUBTRACT', 1.0, lw.outputs['Facing'])
    low = M._maprange(nt, sep.outputs['Z'], -0.01, 0.13, 1.0, 0.25)
    em = N.new('ShaderNodeEmission')
    L.new(M._mix(nt, 'MIX', tuple(M.hexlin(rim)[:3]), tuple(M.hexlin(core)[:3]), M._math(nt, 'MULTIPLY', M._math(nt, 'POWER', thick, 2.2), low)), em.inputs['Color'])
    em.inputs['Strength'].default_value = strength
    mix = N.new('ShaderNodeMixShader')
    L.new(M._math(nt, 'MULTIPLY', M._maprange(nt, thick, 0.0, 0.4, 0.35, body), M._maprange(nt, sep.outputs['Z'], 0.06, 0.15, 1.0, 0.75)), mix.inputs['Fac'])
    L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N['Material Output'].inputs['Surface'])
    return m


def ashfire(at, rev, seed):
    """The ashfire at `at`: its flame, embers and flakes (3D Builds parts, the same for every Acolyte), the bloom of its
    light, and the light it throws. Nothing of it casts a shadow, so its light reaches the palm under it."""
    core_c, inner_c, outer_c, halo_c, light_c = GB.ASHFIRE[rev]
    sfx = '_rev' if rev else ''
    C = Vector(at)
    mats = (M.emissive('ashfire_heart' + sfx, core_c, 5.0), _burning('ashfire_inner' + sfx, core_c, inner_c, 2.6, 1.0), _burning('ashfire_outer' + sfx, inner_c, outer_c, 1.6, 0.92),
            M.emissive('ashfire_ember' + sfx, inner_c, 2.2), G.flat('ash_flake', '#3a3634'))
    parts = []
    for name, shapes, mat in zip(('heart', 'inner', 'outer', 'embers', 'flakes'), FA.flame(seed), mats):
        s = PD.Sculpt(FAMILY, 'ashfire_' + name, blend=0.004 if name in ('inner', 'outer') else 0.0008, detail=0.0014, color='#8a45e0' if name != 'flakes' else '#3a3634')
        s.add(*shapes)
        ob = s.mesh(mat)
        ob.location = C
        parts.append(ob)
    for r, op, st, hollow in ((0.06, 0.85, 1.4, True), (0.11, 0.38, 1.1, False)):     # its bloom: light, not a thing
        parts.append(K.sphere('ashfire_halo', tuple(C + Vector((0.0, 0.0, 0.006))), r, M.halo(f'ashfire_halo{r}' + sfx, halo_c, st, op, hollow=hollow), seg=24, rings=14))
    for ob in parts:
        ob.visible_shadow = False
    parts.append(K.glow('ashfire_light', C, light_c, 0.8, radius=0.03))
    return parts
