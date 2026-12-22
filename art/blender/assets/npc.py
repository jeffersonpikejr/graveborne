"""NPC. The story's own characters, seen on the story cards as a head and shoulders. Modelled in Claude 3D Builds.

  npc_maren_f   Princess Maren of Karsk: a king's daughter of thirty or so, working by night against a traitor at court.
                Clever, tired, unafraid.

Brief: nobility against the company's oxblood and steel. A high-collared gown of deep slate, Karsk's colour, and a
fur-edged mantle over it; a plain worn silver band on her brow with one dull stone; black hair braided and pinned up,
some of it come loose; a narrow silver chain across the collar; a folded letter held to her breast, its seal broken, the
other hand at her belt. It was all rich once and has been worn since: the hem rubbed pale, one cuff mended in another
cloth, a button gone, the silver tarnished. At 56 px she is a dark face between a bright band and a pale fur collar.

The game crops her card from the whole figure as it does a soldier's (.spr-card.pt), so she stands on the company's tile
at the company's scale; her face is turned up to the camera a little more than theirs. The clothes are gb/forms_npc.py,
written into art/builds/npc, one part per material; the head is the house head (gb/looks.py) with her own look. She
carries no weapon and none is modelled.
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from gb import body as BD
from gb import face as F
from gb import forms as FM
from gb import forms_brigands as FB
from gb import forms_npc as FN
from gb import forms_villagers as FV
from gb import grit as G
from gb import heads3d as H3
from gb import kit as K
from gb import looks as LK
from gb import mat as M
from gb import pd as PD

FIG_SCALE = 0.6
FAMILY = 'npc'
VARIANTS = {'npc_maren_f': {'sex': 'female'}}
TILT = -12.0                        # degrees more than the company's: her face up to the camera

# her head: a face from far down the pool, in her own colours. No marks, no scars.
_BASE = LK.roll('f', 149)
_MORE = dict(lip_hu=0.0009, lip_hl=0.0012, lip_pu=0.0006, lip_pl=0.0006, nose=-0.06, jaw=-0.05, chin=-0.05, brow=-0.06, eye=0.03)
LOOK = dict(_BASE, offsets={k: _BASE['offsets'].get(k, 0.0) + _MORE.get(k, 0.0) for k in {*_BASE['offsets'], *_MORE}}, id='maren', style='braids', skin_hex='#6a4c3b', lips='#582d29', hair_hex='#15110f', beard_hex=None,
            iris='#2c1d14', scar=None, crooked=0.0, lines=1, age=0.42, grey=0.0, windburn=0.05, dirt=0.35, anchor=False)

PAL = dict(gown='#35444f', trim='#625e54', mantle='#242b31', fur='#554e46', guard='#80776a', silver='#999a97', stone='#2c3f45',
           mend='#6c675a', thread='#7d7461', girdle='#33271e', shoe='#2c231c', paper='#a89a7a', wax='#5e1712')

TOP = 1.425
US = (1.4, 1.35, 1.27, 1.18, 1.115, 1.08, 1.055, 1.03, 0.99, 0.92, 0.82, 0.7, 0.55, 0.4, 0.25)
WAIST = 1.09


def pose(sex='female'):
    """Upright, the feet close. Her left hand holds the letter flat to her breast; the right lies on her belt."""
    fr = BD.Frame(sex)
    fr.sex = sex
    fr.hunch(bend=2.5, pivot=1.0, drop=0.008, stride=0.05, spread=0.03)
    fr.reach('l', (0.112, -0.176, 1.142), pole=(0.9, 0.25, -0.8))
    fr.reach('r', (-0.098, -0.158, 0.985), pole=(-0.9, 0.35, -0.5))
    return fr


def head_frame(sex='female', portrait=False):
    H = pose(sex).head_frame(portrait)
    if not portrait:                # turned at the neck's root, not at the eyes, so the neck still stands in its collar
        H = Matrix.Translation((0.0, 0.042, 0.004)) @ H
    return H @ Matrix.Rotation(math.radians(0.0 if portrait else TILT), 4, 'X')


def materials():
    def wool(name, hexc, seed, **k):
        return G.cloth(f'npc_{name}', color=hexc, **{**dict(blood=0.0, mud=0.7, grime=0.6), **k}, seed=seed)
    return dict(
        gown=wool('gown', PAL['gown'], 211), trim=wool('trim', PAL['trim'], 212, grime=0.8), mantle=wool('mantle', PAL['mantle'], 213),
        mend=wool('mend', PAL['mend'], 214, mud=0.0), thread=wool('thread', PAL['thread'], 215, mud=0.0, grime=0.3),
        darn=wool('darn', '#3d3f3d', 222),
        fur=G.hair('npc_fur', PAL['fur'], seed=216), guard=G.hair('npc_guard', PAL['guard'], seed=217),
        silver=G.steel('npc_silver', color=PAL['silver'], rough=0.4, rust=0.0, blood=0.0, grime=1.0, scratch=0.9, pits=0.35, mud=0.0, dents=0.3, seed=218, edge=1.4, dirt=0.62),
        dull=G.steel('npc_dull', color='#8a8983', rough=0.46, rust=0.0, blood=0.0, grime=1.2, scratch=0.8, pits=0.5, mud=0.0, dents=0.3, seed=223, edge=1.2, dirt=0.8),
        stone=G.flat('npc_stone', PAL['stone'], rough=0.32),
        girdle=G.leather('npc_girdle', color=PAL['girdle'], blood=0.0, mud=0.0, seed=219), shoe=G.leather('npc_shoe', color=PAL['shoe'], blood=0.0, mud=1.4, seed=220),
        paper=wool('paper', PAL['paper'], 221, mud=0.0, grime=0.8), wax=G.flat('npc_wax', PAL['wax'], rough=0.42))


def own_skin(mat):
    """The house skin is painted for fair faces: raw red on the nose and cheeks, pale mottling. The same paint, in the
    tones a dark brown skin shows."""
    swap = {'#94412f': '#5b2b1e', '#9a4a36': '#5b2f20', '#6e5a4c': '#5a3f2f', '#b89a86': '#8a6249', '#5e4336': '#3f2a1f'}
    want = [(np.array(M.hexlin(a)[:3]), M.hexlin(b)) for a, b in swap.items()]
    for nd in mat.node_tree.nodes:
        for sock in [s for s in (*nd.inputs, *nd.outputs) if s.type == 'RGBA' and not s.is_linked or s.type == 'RGBA' and s.is_output]:
            c = np.array(sock.default_value[:3])
            for a, b in want:
                if np.abs(c - a).max() < 1e-4:
                    sock.default_value = (*b[:3], 1.0)
    return mat


def build(v, seed=7, turn=-4.0, look=None, head=True):
    sex = v.get('sex', 'female')
    level = v.get('portrait') or v.get('level')
    M.set_mode(revenant=False)
    fr = pose(sex)
    W = FN.Court(fr)
    H = head_frame(sex, level)
    look = look or LOOK
    mt = materials()
    parts = []

    def S(name, blend=0.004, detail=0.0028, color='#35444f'):
        return PD.Sculpt(FAMILY, f'maren_{name}_f', blend=blend, detail=detail, color=color)

    L = F.Layout(LK.settings(look), look['crooked'])
    sk = H3.Skull(L)
    robe = gown(W, S, mt, parts, seed, H, sk)
    mantle(W, S, mt, parts, robe, seed)
    hands(W, S, mt, parts, look)

    # ---- the head, and what it wears
    if head:
        hroot, _ = LK.build_head(look, tag=look['id'])
        hroot.matrix_world = H
        for ob in hroot.children:
            if ob.name.split('.')[0] == 'head':
                own_skin(ob.data.materials[0])
        parts.append(hroot)
        band, stone = W.circlet(H, sk, seed=3)
        parts.append(S('circlet', 0.001, 0.0011, '#a6a7a4').add(*band).mesh(mt['silver'], wear=0.004))
        parts.append(S('stone', 0.001, 0.0011, '#2c3f45').add(*stone).mesh(mt['stone']))
        locks = [(1.0, 56.0, 0.046, 0.125, 0.012, 0.010), (-1.0, 60.0, 0.04, 0.1, 0.014, 0.004), (1.0, 74.0, 0.034, 0.085, 0.009, 0.0), (-1.0, 48.0, 0.05, 0.075, 0.009, 0.012)]
        hair = G.hair(f'hair_{look["id"]}', look['hair_hex'], flow='back', seed=17 + (look['n'] or 0))
        parts.append(S('loose_hair', 0.0008, 0.0011, '#15110f').add(*W.loose(H, sk, locks, seed=5)).mesh(hair, wear=0.002))

    fig = K.root('figure')
    K.parent(parts, fig)
    fig.scale = (FIG_SCALE,) * 3
    fig.rotation_euler.z = math.radians(turn)
    return fig


def gown(W, S, mt, parts, seed, H, sk):
    """The gown: close to the waist, buttoned down the breast, a deep skirt to the floor; its standing collar; a narrow
    girdle; one cuff mended."""
    parts.append(S('shoes', 0.004, 0.0028, '#33291f').add(*W.turnshoes(height=0.1, seed=3)).mesh(mt['shoe']))
    robe = W.robe(TOP, lambda a: 0.045 + 0.008 * math.sin(math.radians(2 * a + 30)), US, clear=0.012, neck=(0.066, 0.085, 0.058), rope=(WAIST, 0.012), blouse=0.004, cling=(0.4, 0.8),
                  flare=0.105, folds=11, depth=0.042, first=0.1, wide=0.34, tatter=0.014, seed=seed + 5)
    g = S('gown', 0.004, 0.0028).add(*robe.shapes, *W.gathers(robe, WAIST, 30, up=0.03, down=0.13, d=0.012, seed=5), *W.pipes(robe, WAIST, 15, 0.03, seed=4), W.edge(robe, d=0.013, seed=2, n=72))
    z = W.z
    g.add(*W.creases(robe, ((-125, z(1.33), -98, z(1.2)), (-52, z(1.33), -80, z(1.21)), (-118, z(1.24), -96, z(1.14)), (-60, z(1.23), -84, z(1.13)))))
    placket = [robe.at(-86.0 + 0.6 * math.sin(q * 9.0), q, 0.0015)[0] for q in np.linspace(1.325, 1.035, 14)]
    g.add(limb_(placket, (0.0085, 0.006, 0.012)))
    parts.append(g.mesh(mt['gown']))
    parts.append(S('hem', 0.002, 0.002, '#625e54').add(*W.fringe(robe, -180, 180, step=0.02, L=0.022, d=0.0052, seed=seed)).mesh(mt['trim']))      # its edge walked to threads

    # the collar, standing to the jaw and open at the throat
    def top(a):
        q = 0.5 + 0.5 * math.sin(math.radians(a))       # 0 before, 1 behind
        return 1.455 + 0.055 * q ** 0.9
    cloth, edge, breast = W.collar(H, sk, robe, top, gap=15.0, seed=4)
    parts.append(S('collar', 0.004, 0.0024).add(*cloth).mesh(mt['gown']))
    tr = S('trim', 0.0015, 0.0018, '#77736a')
    tr.add(*FB.rope(edge, 0.0084, seed=3, twist=0.0095))
    parts.append(tr.mesh(mt['trim']))

    # sleeves: close, wrinkled at the elbow; the left cuff's edge gone, bound again in a scrap of undyed wool
    sv, ct = S('sleeves', 0.004, 0.0026), S('cuffs', 0.002, 0.002, '#77736a')
    for side in 'rl':
        sh_, sat = W.loose_sleeve(side, (0.06, 0.055, 0.05, 0.036), end=0.97, seed=15, cuff='band', wrinkles=(3, 5, 5))
        sv.add(*sh_)
        _, el, wr = W.arm(side)
        ct.add(PD.group([FM.ring(-0.022, 0.0405, 0.0405, 0.008, 0.008, n=18, blend=0.001), FM.ring(0.012, 0.0375, 0.0375, 0.008, 0.008, n=18, blend=0.001)], **FM.seat(el.lerp(wr, 0.97), wr - el)))
        if side == 'l':
            mend = sat
    parts += [sv.mesh(mt['gown']), ct.mesh(mt['trim'])]
    a0 = facing(mend, 1.88)
    cl, st = W.patch(lambda x, y, lift: mend(1.88 - y / 0.23, a0 + math.degrees(x / 0.042), lift), 0.06, 0.046, roll=4, seed=3, thick=0.006, stitch=0.0125, L=0.011)
    parts.append(S('mend', 0.002, 0.002, '#6c675a').add(*cl).mesh(mt['mend']))
    parts.append(S('stitches', 0.001, 0.0014, '#a9a18c').add(*st).mesh(mt['thread']))

    # the girdle: narrow leather, its long end hanging, tipped and buckled in the same silver
    zb = z(WAIST)
    n = 44
    P = [robe.at(360.0 * k / n - 90.0, zb + 0.004 * math.sin(math.radians(360.0 * k / n + 20.0)), 0.005)[0] for k in range(n)]
    for _ in range(3):
        P = [(P[k - 1] + 2 * P[k] + P[(k + 1) % n]) / 4 for k in range(n)]
    P.append(P[0])
    gd = S('girdle', 0.0015, 0.0022, '#33271e').add(limb_(P, (0.011, 0.011, 0.026)))
    for q in (-1.0, 1.0):
        gd.add(limb_([p + Vector((p.x, p.y, 0)).normalized() * 0.002 + Vector((0, 0, q * 0.0105)) for p in P], (0.0105, 0.0105, 0.006), blend=0.001))
    tail = [robe.at(-68.0 + 3.0 * math.sin(3.0 * t), zb - 0.005 - 0.3 * t, 0.012 - 0.004 * t)[0] for t in np.linspace(0.0, 1.0, 9)]
    gd.add(limb_(tail, (0.022, 0.0075, 0.012)))
    parts.append(gd.mesh(mt['girdle']))
    sl = S('silver', 0.001, 0.0016, '#a6a7a4')
    bp, bo = robe.at(-68.0, zb, 0.012)
    sl.add(FB.buckle(bp, math.degrees(math.atan2(bo.y, bo.x)) + 90.0, w=0.034, h=0.036, t=0.007))
    tip = tail[-1]
    sl.add(PD.group([PD.slab([(-0.0125, 0.02), (0.0125, 0.02), (0.0125, -0.012), (0.0, -0.022), (-0.0125, -0.012)], 0.0095, on='xz', corner=0.002, round=0.002)], at=tuple(tip), turn=(0, 0, 20)))
    for k in range(11):                     # small buttons down the breast: one is gone, its thread left
        q = 1.318 - 0.0265 * k
        p, o = robe.at(-90.0, q, 0.002)
        if k == 8:
            parts.append(S('lost_button', 0.0006, 0.0012, '#a9a18c').add(limb_([p - Vector((0.003, 0, 0)), p + o * 0.006 + Vector((0, 0, -0.004)), p + Vector((0.004, 0, -0.012)) + o * 0.003], 0.0026)).mesh(mt['thread']))
            continue
        sl.add(PD.ball(p + o * 0.004, (0.0145, 0.0095, 0.0145)))

    # the chain across the collar, from one edge of the mantle to the other (the clasps are the mantle's)
    for f in (0.24, 0.5, 0.76):             # and on the yoke above them
        p, o = breast(f, 0.0085)
        sl.add(PD.ball(p, (0.0145, 0.0095, 0.0125)))
    W.silver = sl
    return robe


def limb_(points, d, **kw):
    return FV.limb(points, d, **kw)


def facing(at, t):
    """Which way round a sleeve looks most at the camera (degrees from the arm's outer side)."""
    cam = Vector((0.0, -1.0, 1.0)).normalized()
    c = (at(t, 0.0) + at(t, 180.0)) / 2
    return max(range(0, 360, 6), key=lambda a: (at(t, a) - c).normalized().dot(cam))


def mantle(W, S, mt, parts, robe, seed):
    """The mantle: open before, over both arms and down to the heels, edged with old grey fur; its clasps and chain."""
    mn = W.robe(TOP, lambda a: 0.075 + 0.01 * math.sin(math.radians(3 * a)), (1.405, 1.37, 1.33, 1.28, 1.2, 1.1, 1.0, 0.88, 0.72, 0.52, 0.3), clear=0.03, under=[robe], neck=(0.114, 0.13, 0.088), a0=-43, a1=223,
                n=56, arms=True, bridge=2, cling=(0.1, 0.16), flare=0.02, folds=12, depth=0.055, first=0.38, wide=0.34, thick=0.014, tatter=0.012, seed=seed + 31)
    parts.append(S('mantle', 0.005, 0.003, '#242b31').add(*mn.shapes, W.edge(mn, d=0.015, seed=6, n=60)).mesh(mt['mantle']))
    cl, st = W.patch(W.on_shell(mn, 203.0, 0.6), 0.1, 0.13, roll=-6, seed=9)      # torn once on something, and sewn up
    parts.append(S('mantle_mend', 0.003, 0.0024, '#3d3f3d').add(*cl).mesh(mt['darn']))
    parts.append(S('mantle_stitches', 0.001, 0.0016, '#a9a18c').add(*st).mesh(mt['thread']))
    edge = W.open_edge(mn)
    coat, guard = W.fur(edge, seed=seed + 2)
    for g, nm in ((0, 'neck'), (-1, 'left'), (1, 'right'), (-2, 'left_low'), (2, 'right_low')):
        dt = 0.0018 if abs(g) < 2 else 0.0026
        parts.append(S(f'fur_{nm}', 0.0012, dt, '#554e46').add(*coat[g]).mesh(mt['fur'], wear=0.002))
        parts.append(S(f'guard_{nm}', 0.0012, dt, '#80776a').add(*guard[g]).mesh(mt['guard'], wear=0.002))

    # two plain round clasps on the fur, and the chain that holds the mantle to
    sl = W.silver
    ends = []
    for g in (-1, 1):
        p, o, e, _ = min((q for q in edge if round(q[3]) == g), key=lambda q: abs(q[0].z - 1.322))
        c = p + o * 0.026 + e * 0.012
        y = -(o + e * 0.35).normalized()
        x = Vector((0, 0, 1)).cross(y).normalized() * -1.0
        zz = x.cross(y).normalized()
        sl.add(PD.group([PD.ball((0, 0, 0), (0.028, 0.011, 0.028)), limb_([(0.0115 * math.cos(2 * math.pi * i / 14), -0.0045, 0.0115 * math.sin(2 * math.pi * i / 14)) for i in range(15)], 0.005, blend=0.001),
                         PD.ball((0, -0.005, 0), 0.0095, blend=0.001)], blend=0.001, at=tuple(c), turn=FN.turn_of(x, y, zz)))
        ends.append(c - y * 0.003 + e * 0.01)
    a, b = ends
    P, N = [], []
    for t in np.linspace(0.0, 1.0, 13):
        q = a.lerp(b, t) + Vector((0, 0, -0.026 * 4 * t * (1 - t)))
        ang = math.degrees(math.atan2(q.y - W.axis(q.z), q.x))
        s, o = robe.at(ang, q.z, 0.009)
        r = q if (Vector((q.x, q.y)).length > Vector((s.x, s.y)).length) else s
        P.append(r), N.append((o + Vector((0, 0, 0.5))).normalized())
    sl.add(*FN.fine_chain(P, N))
    parts.append(sl.mesh(mt['dull'], wear=0.004))


def hands(W, S, mt, parts, look):
    """The letter held flat to her breast under her left hand; the right hand resting on the girdle."""
    skin = own_skin(G.skin('npc_skin_maren', look['skin_hex'], windburn=look['windburn'], dirt=look['dirt']))
    sk = S('skin', 0.004, 0.0018, '#614536')
    wl = W.J['wr_l']
    d, p = Vector((-0.93, -0.03, 0.36)).normalized(), Vector((-0.02, 0.95, -0.3))
    sk.add(W.wrist('l', 0.25), W.open_palm('l', d, p, curl=0.13, spread=0.8))
    sk.add(W.wrist('r', 0.25), W.open_palm('r', (0.96, -0.1, 0.05), (0.0, 1.0, -0.1), curl=0.26, spread=0.7))
    parts.append(sk.mesh(skin))
    c = Vector((-0.036, wl.y + 0.0235, 1.243))
    paper, wax = FN.letter(c, (0.985, 0.0, -0.1), (0.1, 0.3, 0.95), w=0.114, h=0.082, seed=4)
    parts.append(S('letter', 0.0006, 0.0012, '#b9ab8b').add(*paper).mesh(mt['paper'], smooth=35))
    parts.append(S('seal', 0.0006, 0.001, '#5e1712').add(*wax).mesh(mt['wax']))
