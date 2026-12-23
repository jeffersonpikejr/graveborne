"""TERRAIN. Wave 4: what stands on the battle map's ground (ASSETS.md #27-#29): trees, boulders, ruined wall blocks,
broken columns, standing stones, brush. One sprite per tile, on the house stage (gb/rig.py), modelled in Claude 3D
Builds from the terrain forms (gb/forms_terrain.py) into art/builds/terrain.

A blighted northern land: ragged dark conifers, a gnarled broadleaf holding a few dark leaves, a dead tree; grey
lichened rock; walls of coursed stone, broken down, their heads open to the rubble in them.

Terrain is drawn in tiles, not metres: x, y in [-0.5, 0.5] by [-0.707, 0.707] is the tile's footprint on the ground.

Walls fill their tile exactly with flush faces, so the sprites of neighbouring wall tiles butt into one wall; they carry
no ground shadow (it would fall on the neighbours). The courses, and the rows of stones along the wall's head, run at
the same heights and lines in all four walls, and each course has one stone that spans the seam between two tiles, cut
alike in every variant, so a stone begun in one sprite is finished in the next. The east and west faces run SEAM
(0.006 tile, 1.5 px of a shipped sprite) past x = +-0.5, so the antialiased edges of two neighbours overlap instead of
leaving a hairline of ground between them. The house canvas ends 0.39 tile below the tile centre, so the lowest 0.11
tile (on screen) of a wall's south face is cropped: its foot shows 0.11 tile above the tile's south edge.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from gb import forms_terrain as FT
from gb import mat as M
from gb import pd as PD
from gb import terrain as T

VARIANTS = {}
for _k, _n in (('tree', 4), ('boulder', 3), ('wall', 4), ('column', 2), ('stone', 2), ('brush', 3)):
    for _i in range(1, _n + 1):
        VARIANTS[f'terr_{_k}_{_i}'] = dict(kind=_k, n=_i)

TAU = 2.0 * math.pi
FY = T.FOOT_Y


def V(*a):
    return Vector(a)


def _rx(a):
    return Matrix.Rotation(a, 3, 'X')


def _ry(a):
    return Matrix.Rotation(a, 3, 'Y')


def _rz(a):
    return Matrix.Rotation(a, 3, 'Z')


# ================================================================ what lies at every foot: stones, grass
def _litter(kit):
    """The loose stones and tussocks that every foot shares."""
    r = random.Random(77)
    for i in range(4):
        kit.add(f'pebble_{i + 1}', FT.stone('foot_stone', color='#504c45', moss=0.3, lichen=0.35, seed=3, scale=2.0, copies=True, island=0.3, mud=1.0, mud_h=0.07),
                FT.pebble(r, 0.1), blend=0.004, detail=0.0025)
    for i in range(3):
        kit.add(f'tuft_{i + 1}', FT.green('foot_grass', root='#1b1f10', color='#393b1d', tip='#6b683a', dead='#544b33', dead_share=0.25, h=0.13, seed=4, edge=0.3, rough=0.82),
                FT.grass(r, n=(12, 15, 9)[i], h=((0.05, 0.13), (0.04, 0.11), (0.06, 0.15))[i], lean=((0.05, 0.75), (0.1, 0.95), (0.05, 0.6))[i]), blend=0.001, detail=0.0018, wear=0.004, color='#474a24')


def _pebbles(rnd, n, r0, r1, size=(0.03, 0.08), centre=(0.0, 0.0), sy=1.3):
    """Where small stones lie round a foot (in a ring r0..r1, deeper north-south than across, like the tile)."""
    out = []
    for _ in range(n):
        a = rnd.uniform(0.0, TAU)
        rr = rnd.uniform(r0, r1)
        s = rnd.uniform(*size)
        k = rnd.uniform(0.7, 1.2)
        for _ in range(10):         # (the draws the first kit's stones took, so everything lies where it lay)
            rnd.normal(size=3)
            rnd.uniform(0.72, 1.0)
        out.append((centre[0] + math.cos(a) * rr, centre[1] + math.sin(a) * rr * sy, s, k, rnd.uniform(0.0, 3.0)))
    return out


def _tuft(rnd, at, n=14, h=(0.06, 0.14), **_):
    for _ in range(6):
        rnd.normal(0, 1, n)
    rnd.uniform(h[0], h[1], n)
    rnd.uniform(0.1, 0.5, n)
    return (*at, h[1])


def _lay(kit, pebbles, tufts, t=(0.0, 0.0, 0.0), k=1.0):
    """Set the stones and tussocks down (moved by t and scaled by k with what they lie round)."""
    t = V(*t)
    for i, (x, y, s, q, a) in enumerate(pebbles):
        kit.copy(f'pebble_{i % 4 + 1}', V(x, y, -0.004) * k + t, (0, 0, math.degrees(a)), (s / 0.1 * k * 0.72, s / 0.1 * q * k * 0.72, s / 0.1 * k * 0.72))
    for i, (x, y, z, h) in enumerate(tufts):
        kit.copy(f'tuft_{i % 3 + 1}', V(x, y, z) * k + t, (0, 0, 137.5 * i), h / 0.115 * k)


LITTER = tuple(f'pebble_{i}' for i in (1, 2, 3, 4)) + tuple(f'tuft_{i}' for i in (1, 2, 3))


# ================================================================ trees
BOUGHS = {'a1': (0.42, 1.0), 'a2': (0.4, 0.92), 'b1': (0.29, 1.0), 'b2': (0.27, 0.95), 'c1': (0.19, 1.0), 'c2': (0.17, 1.0), 'd1': (0.1, 1.0),
          'x1': (0.36, 0.6), 'x2': (0.28, 0.4)}


def _boughs(kit):
    """The spruce's boughs, four lengths, and two that have lost their needles."""
    wood = FT.bark('conifer_twig', color='#33291f', moss=0.0, lichen=0.6, mud=0.0, seed=3, edge=0.25)
    needle = FT.green('conifer_needles', root='#121a15', color='#1c271e', tip='#36422f', dead='#372c1e', dead_share=0.05, seed=5, vary=0.3, edge=0.7, dark=0.8, sky=0.4)
    for i, (n, (L, full)) in enumerate(BOUGHS.items()):
        r = random.Random(500 + i)
        w, g = FT.bough(r, L, droop=0.4 if L > 0.25 else 0.3, full=full, gap=0.06 if full > 0.7 else 0.2)
        kit.add(f'bough_{n}_wood', wood, w, blend=0.002, detail=0.0022, wear=0.004, color='#4a3c30')
        kit.add(f'bough_{n}', needle, g, blend=0.0008, detail=0.002, wear=0.0035, color='#24382a')


def _conifer(kit, r, nz, name, base, H, R, lean, trunk_r, gap=0.12, bare=0.16, dead_low=0.25, nroots=5, reach=0.15):
    """A ragged northern spruce: a plated trunk on gripping roots, whorls of sagging boughs shortening to the leader."""
    bx, by = base
    n = 16
    t = np.linspace(0.0, 1.0, n)
    wob = nz.vec(np.column_stack((t * 3.0, np.full(n, bx * 7.0 + 1.0), np.full(n, by * 5.0))), 1.0, 2) * 0.05 * t[:, None]
    TP = np.column_stack((bx + lean[0] * t + wob[:, 0], by + lean[1] * t + wob[:, 1], H * t))
    TR = trunk_r * (1.0 - t) ** 1.15 + 0.004 + trunk_r * 0.5 * np.clip(1.0 - t / 0.07, 0.0, 1.0) ** 2

    def at(z):
        f = min(max(z / H, 0.0), 1.0) * (n - 1)
        i = min(int(f), n - 2)
        return Vector(TP[i] + (TP[i + 1] - TP[i]) * (f - i)), float(TR[i] + (TR[i + 1] - TR[i]) * (f - i))
    sh = [FT.limb_of(TP, TR, blend=0.01)]
    a0 = r.uniform(0, TAU)
    for j in range(nroots):                             # roots that take hold: over the ground, then under it
        a = a0 + TAU * j / nroots + r.uniform(-0.3, 0.3)
        L = reach * r.uniform(0.8, 1.25)
        P = [V(bx, by, trunk_r * 1.7)]
        for k in range(1, 7):
            u = k / 6
            b = a + 0.5 * math.sin(u * 4 + j) * u
            P.append(V(bx + math.cos(b) * L * u, by + math.sin(b) * L * u, trunk_r * 1.5 * (1 - u) ** 2.2 + 0.012 * math.sin(u * 6 + j) * (1 - u) - 0.022 * u ** 3))
        Rr = np.array([trunk_r * q for q in (0.75, 0.62, 0.46, 0.38, 0.3, 0.22, 0.14)])
        sh.append(FT.limb_of(np.array([tuple(p) for p in P]), Rr, blend=0.016))
        sh += FT.ridges(r, [tuple(p) for p in P], Rr, w=0.015, piece=(0.03, 0.08), side=FT.CAM, lo=0.1, hi=0.85)
    low = max(4, int(0.45 * n))
    sh += FT.ridges(r, TP[:low], TR[:low], w=0.017, piece=(0.022, 0.05), gap=0.5, side=FT.CAM, wander=0.12, thin=0.75)
    for _ in range(5):                                  # stubs of dead boughs
        p, q = at(H * r.uniform(0.1, 0.3))
        a = r.uniform(-2.8, -0.3)
        d = V(math.cos(a), math.sin(a), r.uniform(-0.3, 0.1))
        L = r.uniform(0.05, 0.12)
        sh.append(PD.limb([p, p + d * (q + L * 0.5), p + d * (q + L) + V(0, 0, -0.01)], [0.016, 0.011, 0.005], blend=0.008))
    kit.add(name, FT.bark('conifer_bark', color='#4b3d31', seed=4, moss=0.35, lichen=0.5), sh + [FT.ground()], blend=0.004, detail=0.0026, wear=0.005, color='#4b3d31')

    todo = []
    z = bare * H
    w = 0
    while z < H * 0.95:
        fr = z / H
        L0 = R * (1.0 - fr) ** 0.8 + 0.045
        k = r.randint(5, 7)
        a0 = r.uniform(0.0, TAU)
        for j in range(k):
            if r.random() < gap:
                continue
            a = a0 + TAU * j / k + r.uniform(-0.35, 0.35)
            L = min(L0 * r.uniform(0.68, 1.12), 0.92 * R)
            o, tr = at(z + r.uniform(-0.012, 0.012) * H)
            dead = fr < dead_low and r.random() < 0.22
            if dead:
                key = r.choice(('x1', 'x2'))
            else:
                key = min((q for q in BOUGHS if q[0] != 'x'), key=lambda q: abs(math.log(BOUGHS[q][0] / L)) + r.uniform(0, 0.25))
            pitch = 28.0 * fr ** 1.4 - 9.0 + r.uniform(-7, 7)
            rot = _rz(a - math.pi / 2) @ _rx(math.radians(pitch)) @ _ry(math.radians(r.uniform(-14, 14)))
            todo.append((key, o + V(math.cos(a), math.sin(a), 0) * tr * 0.4, rot, L / BOUGHS[key][0]))
        z += H * r.uniform(0.042, 0.066) * (1.0 - 0.3 * fr)
        w += 1
    for j in range(9):                                  # the leader: short boughs reaching up round the top of the trunk
        o, _ = at(H * (0.93 + 0.066 * j / 8))
        a = 2.4 * j
        todo.append(('d1', o, _rz(a) @ _rx(math.radians(48 + 4 * j)), r.uniform(0.55, 0.85) * (1.1 - 0.05 * j)))

    def place():
        for key, o, rot, q in todo:
            kit.copy(f'bough_{key}', o, rot, q)
            kit.copy(f'bough_{key}_wood', o, rot, q)
    return place


def _wood(r, sk, ridge_w=0.02, piece=(0.05, 0.14), twist=0.0, least=0.022, twigs=0, knots=(), proud=0.3, root_forks=True):
    """A skeleton (FT.Skeleton) as shapes: limbs, bark ridges on the stout ones, roots that fork and take hold."""
    sh = []
    for e in sk.limbs:
        P, R = e['P'], e['R'].copy()
        if e['order'] == 0:         # the butt swells into the roots
            s = np.linspace(0, 1, len(R))
            R = R * (1 + 0.18 * np.clip(1 - s / 0.25, 0, 1) ** 2)
        sh.append(FT.limb_of(P, R))
        if R[0] > least:
            sh += FT.ridges(r, P, R, w=min(ridge_w, R[0] * 0.55), piece=piece, twist=twist, side=FT.CAM, proud=proud)
        if e['broken']:
            sh += FT.snapped(r, P[-1], P[-1] - P[-2], float(R[-1]))
        if e['depth'] <= 1 and twigs:
            for _ in range(twigs):  # finer twigs than the limbs carry of themselves
                i = r.randint(1, len(P) - 2)
                t = Vector(P[i + 1] - P[i]).normalized()
                d = (t * r.uniform(0.4, 1.0) + FT.rnd_dir(r) * 0.8 + V(0, 0, 0.25)).normalized()
                L = r.uniform(0.03, 0.09)
                p = Vector(P[i])
                q = p + d * L * 0.5
                sh.append(PD.limb([p, q, q + (d + FT.rnd_dir(r) * 0.45).normalized() * L * 0.5], [0.0078, 0.0064, 0.0048], blend=0.003))
    for j, e in enumerate(sk.roots):
        P = e['P'].copy()
        P[:, :2] = P[0, :2] + (P[:, :2] - P[0, :2]) * 1.22
        n = 9
        s = np.linspace(0, 1, len(P))
        u = np.linspace(0, 1, n)
        P = np.column_stack([np.interp(u, s, P[:, k]) for k in range(3)])
        R = np.interp(u, s, e['R'])
        P[:, 2] = np.interp(u, (0, 0.18, 0.4, 0.7, 1.0), (P[0, 2] * 1.15, P[0, 2] * 0.62, P[0, 2] * 0.28 + 0.004, 0.006, -0.02)) + 0.008 * np.sin(u * 9 + j) * u * (1 - u) * 4
        side = np.array((-math.sin(e['a']), math.cos(e['a']), 0.0))
        P += side[None, :] * (0.02 * np.sin(u * 7 + j * 2))[:, None]
        sh.append(FT.limb_of(P, R, blend=0.02))
        sh += FT.ridges(r, P, R, w=min(ridge_w, R[0] * 0.5), piece=(0.04, 0.09), side=FT.CAM, lo=0.05, hi=0.85, proud=proud)
        if root_forks:
            for sg in (-1, 1):
                i = r.randint(3, 6)
                d = Vector(P[i + 1] - P[i]).normalized() + Vector(side) * sg * 0.8
                d.z = 0
                L = r.uniform(0.05, 0.1)
                p = Vector(P[i])
                sh.append(PD.limb([p, p + d * L * 0.5 + V(0, 0, 0.002), V(p.x + d.x * L, p.y + d.y * L, -0.012)], [float(R[i]) * 1.5, float(R[i]) * 1.1, 0.007], blend=0.012))
    for (u, a, q) in knots:
        P, R = sk.limbs[0]['P'], sk.limbs[0]['R']
        i = int(u * (len(P) - 1))
        d = V(math.cos(a), math.sin(a), 0.1)
        sh += FT.knot(r, Vector(P[i]) + d.normalized() * float(R[i]) * 0.96, d, q)
    return sh


def tree(n):
    rnd = np.random.default_rng(100 + n)
    r = random.Random(100 + n)
    nz = T.Field(40 + n)
    kit = FT.Kit()
    _litter(kit)
    place = []
    name = f'tree_{n}_wood'
    if n in (1, 2):
        _boughs(kit)
        if n == 1:
            place.append(_conifer(kit, r, nz, name, base=(0.0, 0.0), H=1.3, R=0.4, lean=(0.03, 0.0), trunk_r=0.06, gap=0.1))
        else:
            place.append(_conifer(kit, r, nz, name + '_a', base=(-0.17, 0.12), H=1.2, R=0.3, lean=(-0.03, 0.0), trunk_r=0.045, gap=0.12, nroots=4, reach=0.11))
            place.append(_conifer(kit, r, nz, name + '_b', base=(0.2, -0.12), H=0.88, R=0.27, lean=(0.04, 0.0), trunk_r=0.04, gap=0.14, bare=0.2, nroots=4, reach=0.1))
    elif n == 3:
        sk = FT.Skeleton(rnd, nz)
        sk.branch((0, 0, 0), (-0.1, 0, 1), 0.5, 0.1, 4, 0.36, 0.13, 0.7, (2, 3))
        sk.root((0, 0), 0.1, n=6, reach=0.22)
        sk.fit(1.3, 0.56, pad=0.18)
        zt = max(float(e['P'][:, 2].max()) for e in sk.limbs)
        for e in sk.limbs:              # a round low crown: the height it reaches for pressed down, its spread let out
            z = e['P'][:, 2] / zt
            e['P'][:, 2] = zt * (z - 0.3 * np.clip(z - 0.3, 0, 1) ** 1.3)
            e['P'][:, 0] = e['P'][:, 0] * (1 + 0.22 * z) - 0.075 * z
        sk.shift((-0.08, 0.0, 0.0))     # a step west: its shadow falls east, and must end inside the canvas
        kit.add(name, FT.bark('oak_bark', color='#4a3d31', seed=8, moss=0.45, lichen=0.5),
                _wood(r, sk, ridge_w=0.016, piece=(0.05, 0.13), twigs=2, proud=0.22, knots=((0.42, -1.2, 0.05), (0.75, -2.2, 0.036))) + [FT.ground()], blend=0.004, detail=0.0028, color='#4a3d31')
        leaf = FT.green('oak_leaves', root='#1b200e', color='#2b3118', tip='#474c26', dead='#432d1b', dead_share=0.24, seed=11, vary=0.35, edge=0.35, sky=0.25)
        twig = FT.bark('oak_twig', color='#362c23', seed=9, moss=0.1, lichen=0.3, mud=0.0, edge=0.2)
        for i in range(4):
            w, g = FT.spray(random.Random(700 + i), n=(12, 10, 13, 9)[i], L=(0.14, 0.12, 0.15, 0.1)[i], lobes=1, size=(0.036, 0.058))
            kit.add(f'spray_{i + 1}_wood', twig, w, blend=0.002, detail=0.002, wear=0.004, color='#4a3d31')
            kit.add(f'spray_{i + 1}', leaf, g, blend=0.0008, detail=0.0018, wear=0.004, color='#3b431f')
        todo = []
        for e in sk.limbs:
            if e['depth'] > 0:
                continue
            P = e['P']
            if r.random() > 0.85:
                continue
            for u in (0.25, 0.5, 0.75, 1.0):
                i = min(len(P) - 2, int(u * (len(P) - 1)))
                t = Vector(P[i + 1] - P[i]).normalized()
                d = (t * (0.5 if u < 1 else 1.2) + FT.rnd_dir(r) * 0.9 + V(0, 0, 0.1)).normalized()
                todo.append((r.randint(1, 4), Vector(P[i + 1] if u == 1 else P[i]), Matrix([Vector(q) for q in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]), d, r.uniform(0.85, 1.1), r.uniform(0, 360)))

        def leaves():
            for i, p, _, d, q, a in todo:
                rot = d.to_track_quat('Y', 'Z').to_matrix() @ _ry(math.radians(a * 0.25 - 45))
                kit.copy(f'spray_{i}', p, rot, q)
                kit.copy(f'spray_{i}_wood', p, rot, q)
        place.append(leaves)
    else:
        sk = FT.Skeleton(rnd, nz)
        sk.branch((0, 0, 0), (0.06, 0, 1), 0.5, 0.075, 5, 0.3, 0.2, 0.68, (2, 3), snap=0.09)
        sk.root((0, 0), 0.075, n=6, reach=0.2)
        sk.fit(1.3, 0.62)
        splits = []                     # the bole has dried and opened in long checks that follow its twist
        P, Rr = sk.limbs[0]['P'], sk.limbs[0]['R']
        for a0, u0, u1, w in ((-1.9, 0.12, 0.62, 0.019), (-1.1, 0.42, 0.95, 0.016), (-2.6, 0.5, 0.98, 0.014), (-0.5, 0.05, 0.4, 0.015), (-1.55, 0.7, 1.0, 0.012)):
            pts, ds = [], []
            for j in range(12):
                u = (u0 + (u1 - u0) * j / 11) * (len(P) - 1)
                i = min(int(u), len(P) - 2)
                f = u - i
                p, q_ = Vector(P[i] + (P[i + 1] - P[i]) * f), float(Rr[i] + (Rr[i + 1] - Rr[i]) * f)
                a = a0 + 0.35 * TAU * u / (len(P) - 1) + r.uniform(-0.07, 0.07)
                d = V(math.cos(a), math.sin(a), 0.0)
                pts.append(p + d * q_ * 1.02)
                ds.append(w * (0.25 + math.sin(math.pi * (j + 0.5) / 12)) * r.uniform(0.7, 1.15))
            splits.append(PD.cut(PD.limb(pts, ds), blend=0.002))
        kit.add(name, FT.bark('dead_wood', color='#40372f', pale='#96918a', bare=(0.12, 0.46), dim=(0.6, 0.95, 0.36), seed=9, moss=0.1, lichen=0.3, edge=0.4),
                _wood(r, sk, ridge_w=0.0105, piece=(0.06, 0.2), twist=0.35, twigs=1, knots=((0.5, -1.3, 0.055), (0.8, -0.7, 0.034)), proud=0.42) + splits + [FT.ground()],
                blend=0.0035, detail=0.0026, color='#8f8675')
    pb = _pebbles(rnd, 5, 0.1, 0.3, size=(0.03, 0.07))
    tf = []
    for _ in range(6):
        a, rr = rnd.uniform(0, TAU), rnd.uniform(0.08, 0.3)
        tf.append(_tuft(rnd, (math.cos(a) * rr, math.sin(a) * rr * 1.2, 0.0), n=10, h=(0.04, 0.1)))
    kit.build()
    stock = [q for q in kit.ob if not q.startswith('tree_')]
    kit.stock(*stock)
    for f in place:
        f()
    _lay(kit, pb, tf)


# ================================================================ boulders
def boulder(n):
    rnd = np.random.default_rng(210 + n)
    r = random.Random((1, 42, 43)[n - 1])
    kit = FT.Kit()
    _litter(kit)
    K, UP = 0.94, V(0.0, 0.085, 0.0)        # a step north and a little smaller: the canvas ends 0.39 tile below the tile centre
    sh = []

    def one(size, m, R, t, **kw):
        h = FT.Hull(rnd, tuple(q * K for q in size), m)
        sh.append(FT.rock(h, r, R, V(*t) * K + UP, **kw))
    if n == 1:          # one great boulder
        one((1.02, 1.1, 0.95), 18, _rz(0.3), (0.0, -0.05, 0.25), strata=((0.25, 0.15, 1), 5))
        pb = _pebbles(rnd, 7, 0.4, 0.5, size=(0.04, 0.12), sy=1.0)
    elif n == 2:        # an outcrop: tilted slabs breaking out of the ground
        for (x, y, sx, sy, sz, tilt, turn) in ((-0.14, 0.1, 0.55, 0.6, 1.0, 0.3, 0.2), (0.2, -0.1, 0.5, 0.6, 0.7, -0.25, -0.5),
                                               (-0.22, -0.3, 0.42, 0.42, 0.42, 0.4, 1.0), (0.24, 0.3, 0.4, 0.5, 0.5, 0.2, 2.0)):
            one((sx, sy, sz), 12, _rz(turn) @ _ry(tilt), (x, y, sz * 0.22), strata=((0.2, 0.1, 1), 5 if sz > 0.6 else 3), cracks=2 if sz > 0.6 else 1, facets=3)
        pb = _pebbles(rnd, 6, 0.38, 0.5, size=(0.04, 0.1), sy=1.0)
    else:               # a low boulder split in two, mossed over
        for (x, sx, turn) in ((-0.2, 0.5, 0.1), (0.24, 0.42, -0.2)):
            one((sx, 0.95, 0.6), 16, _rz(turn) @ _ry(0.12 * math.copysign(1, x)), (x, -0.02, 0.16), cracks=2, facets=4)
        pb = _pebbles(rnd, 8, 0.1, 0.5, size=(0.04, 0.11), sy=1.0)
    tf = []
    for _ in range(8):
        a = rnd.uniform(0, TAU)
        tf.append(_tuft(rnd, (math.cos(a) * 0.44, math.sin(a) * 0.5, 0.0), n=10, h=(0.05, 0.12)))
    moss = (0.3, 0.2, 0.55)[n - 1]
    kit.add(f'boulder_{n}', FT.stone(f'boulder_{n}', color=('#74716a', '#66655f', '#706e65')[n - 1], color2='#45433f', moss=moss, lichen=0.75, seed=20 + n, warm=(0.25, 0.08, 0.25)[n - 1], island=0.12),
            sh + [FT.ground()], blend=0.01, detail=0.0036)
    kit.build()
    skin = FT.Skin(kit.ob[f'boulder_{n}'])
    q = random.Random(60 + n)
    cush = FT.moss_on(skin, q, (5, 5, 13)[n - 1], (-0.42, 0.42, -0.35, 0.5), spread=(0.065, 0.055, 0.09)[n - 1], per=(50, 45, 75)[n - 1], up=0.4)
    kit.add(f'boulder_{n}_moss', FT.moss(), cush, blend=0.004, detail=0.003, color='#3c4420')
    kit.build()
    kit.stock(*LITTER)
    _lay(kit, pb, tf, UP, K)


# ================================================================ walls
SEAM = 0.006                            # overlap past x = +-0.5: 1.5 px of a shipped sprite (see T.clip_tile)
COURSES = (0.14, 0.13, 0.13, 0.12)      # 0.52 to the top of the fourth course
WALL_H = sum(COURSES)
ZC = [sum(COURSES[:i + 1]) for i in range(4)]
ROWS = (0.25, 0.21, 0.25, 0.22, 0.24)   # the rows of stones across the wall's head, south to north; the last takes the rest
YL = [-FY + sum(ROWS[:i]) for i in range(6)] + [FY]
GAP = 0.013


def _line(k, x):
    """The joint south of row k at x: it wanders, and comes round again a tile further on."""
    if k in (0, 6):
        return YL[k]
    return YL[k] + 0.026 * math.sin(TAU * x + 2.1 * k) + 0.012 * math.sin(2 * TAU * x + 4.3 * k)


def _wall_top(n, nz):
    """The height of the wall's broken head over its footprint, per variant: f(x, y) -> z."""
    def base(x, y):
        return (float(nz(np.array(((x, y, 0.0),)), 2.2, 3)[0]) - 0.5) * 0.07

    if n == 1:          # the courses standing, a stone or two gone from the top
        return lambda x, y: WALL_H + base(x, y) * 0.6
    if n == 2:          # the south-east corner fallen away
        def f(x, y):
            d = math.hypot((x - 0.5) / 0.62, (y + FY) / 0.8)
            k = min(1.0, max(0.0, (d - 0.35) / 0.65))
            return 0.17 + (WALL_H - 0.17) * k * k * (3 - 2 * k) + base(x, y) * 0.6
        return f
    if n == 3:          # broken low and heaped with its own rubble
        return lambda x, y: 0.4 + 0.15 * math.exp(-(((x + 0.06) / 0.3) ** 2 + ((y - 0.12) / 0.42) ** 2)) + base(x, y) * 0.9
    return lambda x, y: WALL_H - 0.008 - 0.055 * math.exp(-((x - 0.12) / 0.24) ** 2 - ((y + 0.15) / 0.5) ** 2) + base(x, y) * 0.8   # old, mossed, sagging


def _row(r, k, c):
    """The stones of one course in one row: (x0, x1, the skew of its joints), from the one across the west seam to the
    one across the east. The seam's stone is the same in every wall."""
    q = random.Random(f'seam {k} {c}')
    a, b = q.uniform(0.04, 0.22), q.uniform(0.05, 0.2)
    ja, jb = q.uniform(-0.024, 0.024), q.uniform(-0.024, 0.024)
    x, end = -0.5 + b, 0.5 - a
    m = max(2, round((end - x) / 0.235))
    w = [r.uniform(0.6, 1.5) for _ in range(m)]
    w = [v * (end - x) / sum(w) for v in w]
    joints = [(x, jb)]
    for v in w[:-1]:
        x += v
        joints.append((x, r.uniform(-0.022, 0.022)))
    joints.append((end, ja))
    out = [((-0.5 - a, ja), (-0.5 + b, jb), True)]
    out += [(p, q_, False) for p, q_ in zip(joints, joints[1:])]
    out.append(((0.5 - a, ja), (0.5 + b, jb), True))
    return out


def wall(n):
    T.no_ground_shadow()
    r = random.Random(320 + n)
    nz = T.Field(80 + n)
    top = _wall_top(n, nz)
    cap = 3 if n == 3 else 4
    moss = (0.25, 0.25, 0.12, 0.62)[n - 1]
    lost = (0.32, 0.24, 0.3, 0.24)[n - 1]
    kit = FT.Kit()
    # ---- the stones, row by row and course by course: wherever the wall still stands that high, and can be seen
    parts = {'south': [], 'mid': [], 'north': []}
    holes = []
    for k in range(6):
        for c in range(4):
            for (x0, j0), (x1, j1), seam in _row(r, k, c):
                xm, ym = (x0 + x1) / 2, (_line(k, x0) + _line(k + 1, x0)) / 2
                q = random.Random(f'stone {k} {c}') if seam else r
                h = top(min(0.5, max(-0.5, xm)), ym) + 0.035
                lv = min(cap, sum(z <= h for z in ZC))
                if c >= lv or (n == 3 and c >= cap):
                    continue
                open_ = -1.0 if k == 0 else min(top(min(0.5, max(-0.5, xm + dx)), ym + dy) for dx, dy in ((0, -0.26), (0.24, 0), (-0.24, 0)))
                topmost = c == lv - 1
                if not topmost and open_ + 0.035 >= ZC[c + 1]:
                    continue
                if topmost and not seam and k > 0 and r.random() < lost:
                    holes.append((xm, ym, ZC[c]))
                    continue
                g = GAP / 2
                pts = [(x0 + j0 + g, _line(k, x0) + (g if k else 0.0)), (x1 + j1 - g, _line(k, x1) + (g if k else 0.0)),
                       (x1 - j1 - g, _line(k + 1, x1) - (g if k < 5 else 0.0)), (x0 - j0 + g, _line(k + 1, x0) - (g if k < 5 else 0.0))]
                if k == 0:                              # its face stands back a hair, each its own
                    s = q.uniform(0.009, 0.018)             # (clear of the tile's edge, which would cut it open)
                    pts[0], pts[1] = (pts[0][0], pts[0][1] + s), (pts[1][0], pts[1][1] + s)
                if not topmost and k == 0:              # the courses under show only their faces
                    pts[2], pts[3] = (pts[2][0], -FY + 0.17), (pts[3][0], -FY + 0.17)
                z0, z1 = ZC[c] - COURSES[c] + 0.011, ZC[c]
                if topmost:
                    z1 += q.uniform(-0.012, 0.012) + min(0.0, max(-0.03, h - 0.035 - z1))
                    z0 = max(z0, z1 - 0.115)
                st = FT.ashlar(q, pts, z0, z1, round_=q.uniform(0.012, 0.024), chips=(4 if topmost else 2) if c else 0, tilt=1.6 if topmost else 0.4,
                               sink=0.006 if topmost and k else 0.0, split=0.2, broken=0.0 if (seam or not topmost or k == 0) else 0.12, flush=-FY if k == 0 else None)
                parts['south' if k == 0 else 'mid' if k < 3 else 'north'].append(st)
    stone_m = FT.stone(f'wall_stone_{n}', color='#716f68', color2='#4e4c47', moss=moss, lichen=0.55, seed=30, scale=1.6, island=0.3, per=True, warm=0.12, mud=0.5, mud_h=0.08, edge=0.36)
    for q, sh in parts.items():
        if sh:
            kit.add(f'wall_{n}_{q}', stone_m, sh, blend=0.0, detail=0.004)
    # ---- the core: mortar and packed rubble, a little under the stones
    core = [FT.box(-0.52, 0.52, -FY + 0.034, FY, 0.0, 0.1)]
    gx, gy = 9, 12
    cr = random.Random(50 + n)
    for i in range(gx):
        for j in range(gy):
            x, y = -0.52 + 1.04 * (i + 0.5) / gx, -FY + 0.02 + (2 * FY - 0.02) * (j + 0.5) / gy
            z = top(min(0.5, max(-0.5, x)), y) - 0.05
            core.append(FT.box(x - 0.06, x + 0.06, max(-FY + 0.034, y - 0.062), min(FY, y + 0.062), 0.0, max(0.05, z - 0.045), blend=0.01))
            x, y = x + cr.uniform(-0.025, 0.025), max(-FY + 0.15, y + cr.uniform(-0.025, 0.025))
            q = cr.uniform(0.17, 0.23)
            core.append(PD.ball((x, y, z - 0.055), (q, q, 0.12), blend=0.035))
    for _ in range(120):
        x, y = cr.uniform(-0.48, 0.48), cr.uniform(-FY + 0.08, FY - 0.03)
        s = cr.uniform(0.025, 0.07)
        core.append(PD.ball((x, y, top(x, y) - 0.05), (s, s * cr.uniform(0.7, 1.2), s * 0.7), turn=(0, 0, cr.uniform(0, 180)), blend=0.004))
    core += [PD.raise_(PD.ball((0, 0, 0.3), 3.0), by=0.01, rough=0.07, blend=0.03), PD.raise_(PD.ball((0, 0, 0.3), 3.0), by=0.003, rough=0.02, blend=0.02)]
    kit.add(f'wall_{n}_core', FT.earth(f'wall_core_{n}', color='#352f27', seed=50 + n, moss=moss * 0.9), core, blend=0.004, detail=0.005, color='#4b453a')
    # ---- what has come loose: broken stone, and a block or two whole
    rr = random.Random(900)
    for i in range(6):
        g = np.random.default_rng(900 + i)
        sz = (0.17, 0.14 + 0.02 * (i % 3), 0.11 + 0.015 * (i % 2))
        kit.add(f'rubble_{i + 1}', FT.stone(f'wall_rubble_{n}', color='#6f6d66', color2='#4b4944', moss=moss * 0.9, lichen=0.4, edge=0.36, seed=40, scale=2.0, island=0.3, copies=True, warm=0.12, mud=0.0),
                [FT.rock(FT.Hull(g, sz, 12, shrink=1.0), rr, edge=0.007, facets=1, chips=0.35, dish=1, cracks=1 if i % 3 == 0 else 0, crack_w=0.007, face=(0, -0.4, 0.9), rough=0.7)], blend=0.004, detail=0.003)
    kit.build()
    names = [q for q in kit.ob if q.startswith('wall_')]
    for q in names:
        T.clip_tile(kit.ob[q], south=True, pad=SEAM)
    skin = FT.Skin(*[kit.ob[q] for q in names])
    lr = random.Random(70 + n)
    spots = []
    for x, y, z in holes:                               # rubble fallen in where a stone is gone
        for _ in range(3):
            spots.append((x + lr.gauss(0, 0.05), y + lr.gauss(0, 0.05), lr.uniform(0.3, 0.6)))
    if n == 1:
        for cx, cy, m in ((-0.24, 0.42, 6), (0.26, 0.1, 5), (-0.12, -0.18, 4), (0.36, 0.55, 3)):
            spots += [(cx + lr.gauss(0, 0.075), cy + lr.gauss(0, 0.075), lr.uniform(0.35, 0.95)) for _ in range(m)]
    elif n == 2:
        for _ in range(34):
            u = lr.uniform(0.1, 1.0)
            a = lr.uniform(0.0, 1.57)
            spots.append((0.5 - math.cos(a) * 0.5 * u, -FY + math.sin(a) * 0.62 * u, lr.uniform(0.3, 1.1)))
        spots += [(-0.2 + lr.gauss(0, 0.09), 0.36 + lr.gauss(0, 0.09), lr.uniform(0.35, 0.8)) for _ in range(6)]
    elif n == 3:
        for i in range(95):
            u, w = lr.uniform(-0.46, 0.46), lr.uniform(-0.44, 0.68)
            if i > 60:
                u, w = lr.gauss(-0.05, 0.17), lr.gauss(0.14, 0.22)
            spots.append((u, w, lr.uniform(0.75, 1.35) if i < 40 or i > 75 else lr.uniform(0.4, 0.8)))
    else:
        for cx, cy, m in ((0.12, 0.25, 5), (-0.26, -0.05, 4)):
            spots += [(cx + lr.gauss(0, 0.07), cy + lr.gauss(0, 0.07), lr.uniform(0.35, 0.8)) for _ in range(m)]
    if n != 3:                                          # and lying about on every head: nobody walks along these
        for i in range((30, 24, 0, 26)[n - 1]):
            x, y = -0.44 + 0.88 * ((i * 0.618 + 0.13 * n) % 1.0), -FY + 0.2 + (2 * FY - 0.26) * (i + 0.5) / (30, 24, 1, 26)[n - 1]
            spots.append((x + lr.gauss(0, 0.05), y + lr.gauss(0, 0.05), lr.uniform(0.5, 1.3)))
    laid = []
    for i, (x, y, s) in enumerate(spots):
        lim = 0.49 - 0.085 * s
        x, y = min(lim, max(-lim, x)), min(FY - 0.05, max(-FY + 0.09 * s + 0.01, y))
        hit = skin.down(x, y)
        if hit is None:
            continue
        z, nr = hit[0].z, hit[1]
        most = z + 0.05
        for (u, w, q, zz) in laid:                      # it lies on what fell before it
            if math.hypot(u - x, w - y) < 0.055 * (q + s):
                z = max(z, min(most, zz + 0.03 * q))
        laid.append((x, y, s, z))
        R = nr.lerp(V(0, 0, 1), 0.4).to_track_quat('Z', 'Y').to_matrix() @ _rx(lr.uniform(-0.35, 0.35)) @ _rz(lr.uniform(0, TAU))
        kit.copy(f'rubble_{i % 6 + 1}', V(x, y, z + 0.03 * s), R, s)
    kit.stock(*[f'rubble_{i + 1}' for i in range(6)])
    # ---- moss in cushions over the joints; on the oldest, grass rooted in them
    q = random.Random(80 + n)
    cush = FT.moss_on(skin, q, (6, 5, 3, 30)[n - 1], (-0.47, 0.47, -FY + 0.03, FY - 0.03), spread=0.06, per=(38, 38, 34, 50)[n - 1], up=0.5, z0=0.2)
    kit.add(f'wall_{n}_moss', FT.moss(), cush, blend=0.004, detail=0.0032, color='#3c4420')
    if n == 4:
        _litter(kit)
    kit.build()
    if n == 4:
        kit.stock(*LITTER)
        for i in range(17):
            k = q.randint(1, 5)
            x = q.uniform(-0.45, 0.45)
            y = _line(k, x) + q.uniform(-0.01, 0.01)
            hit = skin.down(x, y)
            kit.copy(f'tuft_{i % 3 + 1}', V(x, y, hit[0].z - 0.006), (0, 0, 137.5 * i), q.uniform(0.6, 1.0))


# ================================================================ columns
def column(n):
    rnd = np.random.default_rng(430 + n)
    r = random.Random(430 + n)
    kit = FT.Kit()
    _litter(kit)
    rad = 0.17
    cx, cy = (0.0, 0.0) if n == 1 else (-0.14, 0.1)
    c = V(cx, cy, 0)
    # the plinth, a corner gone, and the base's mouldings: a fat roll, a hollow, a lesser roll, a fillet
    pl = [PD.slab([(-0.25, -0.25), (0.25, -0.25), (0.25, 0.25), (-0.25, 0.25)], 0.08, on='xy', corner=0.008, round=0.014, at=(0, 0, 0.03))]
    for e, m, bite, half in (((0.25, -0.25, 0.066), (1, -1, 0.7), 0.05, 0.2), ((-0.12, -0.25, 0.07), (0, -1, 1), 0.02, 0.05), ((-0.25, -0.08, 0.07), (-1, 0, 1), 0.024, 0.06),
                             ((0.05, -0.25, 0.07), (0, -1, 1), 0.012, 0.035), ((0.25, 0.1, 0.07), (1, 0, 1), 0.024, 0.07), ((-0.25, 0.25, 0.07), (-1, 1, 0.6), 0.04, 0.2),
                             ((-0.25, -0.25, 0.07), (-1, -1, 1), 0.014, 0.1)):
        mv = V(*m).normalized()
        pl.append(FT.chip(r, e, mv, V(0, 0, 1).cross(mv).normalized(), bite, half))
    pl.append(PD.cut(PD.limb([(-0.27, 0.05, 0.075), (-0.2, -0.02, 0.074), (-0.17, -0.12, 0.074), (-0.1, -0.19, 0.074), (-0.09, -0.262, 0.07), (-0.085, -0.262, 0.0)], [0.012, 0.015, 0.012, 0.015, 0.013, 0.011]), blend=0.002))
    pl += [PD.raise_(PD.ball((0, 0, 0), 1.0), by=0.004, rough=0.06, blend=0.02), PD.raise_(PD.ball((0, 0, 0), 1.0), by=0.0018, rough=0.02, blend=0.02)]
    bs = [FT.disc(rad * 1.37, 0.066, 0.108, 0.042), FT.disc(rad * 1.2, 0.1, 0.13, 0.004), FT.disc(rad * 1.24, 0.122, 0.15, 0.028), FT.disc(rad * 1.12, 0.145, 0.166, 0.006)]
    for a, bite, half in ((-2.0, 0.009, 0.03), (-0.95, 0.012, 0.035), (-2.75, 0.01, 0.04), (0.3, 0.012, 0.05)):
        m = V(math.cos(a), math.sin(a), 0.5).normalized()
        bs.append(FT.chip(r, V(math.cos(a), math.sin(a), 0) * rad * 1.36 + V(0, 0, 0.094), m, V(0, 0, 1).cross(m).normalized(), bite, half))
    bs.append(PD.cut(PD.limb([(rad * 1.38 * math.cos(-1.35 + 0.02 * k), rad * 1.38 * math.sin(-1.35 + 0.02 * k), z) for k, z in enumerate((0.06, 0.085, 0.11))] + [(rad * 1.2 * math.cos(-1.25), rad * 1.2 * math.sin(-1.25), 0.15)],
                             [0.01, 0.013, 0.011, 0.006]), blend=0.002))
    bs += [PD.raise_(PD.ball((0, 0, 0.1), 1.0), by=0.003, rough=0.05, blend=0.02), PD.raise_(PD.ball((0, 0, 0.1), 1.0), by=0.0016, rough=0.02, blend=0.02)]
    sh = [PD.group(pl, at=c, blend=0.003), PD.group(bs, at=c, blend=0.003)]
    if n == 1:      # standing to two thirds of its height, snapped
        z = 0.168
        for (h, jag, sc) in ((0.337, 0.0, 4), (0.33, 0.0, 4), (0.28, 0.16, 2)):
            ra = rad * (1.0 - 0.1 * (z - 0.165))
            d = FT.drum(r, ra, ra * 0.985, 0.0, h - 0.007, chips=9, scars=sc, snapped=jag, cracks=1)
            sh.append(PD.group(d, at=c + V(r.uniform(-0.007, 0.007), r.uniform(-0.006, 0.006), z), turn=(0, 0, r.uniform(-4, 4)), blend=0.003))
            z += h
        rnd.uniform(0, 3.0), rnd.uniform(-1, 1), rnd.uniform(-1, 1)
        for _ in range(2):
            rnd.uniform(0, 3.0), rnd.uniform(-1, 1), rnd.uniform(-1, 1)
        pb = _pebbles(rnd, 6, 0.3, 0.42, size=(0.04, 0.1))
    else:           # a stump of shaft, and a drum fallen beside it
        sh.append(PD.group(FT.drum(r, rad, rad * 0.985, 0.0, 0.335, chips=9, scars=2, snapped=0.14, cracks=1), at=c + V(0, 0, 0.168), blend=0.003))
        d = FT.drum(r, rad * 0.97, rad * 0.95, -0.2, 0.2, chips=9, scars=4, snapped=0.05, cracks=1, view=(-1, 0.3, 0))
        # the socket in its bed, where an iron pin held it to the next
        d += [PD.cut(FT.box(-0.02, 0.02, -0.02, 0.02, -0.26, -0.165), blend=0.002), PD.raise_(PD.ball((0, 0, -0.2), (0.22, 0.22, 0.05)), by=-0.007, blend=0.012)]
        sh.append(PD.group(d, at=(0.2, -0.3, rad * 0.9), turn=FT.degs(_rz(0.55) @ _ry(math.pi / 2 + 0.06)), blend=0.003))
        pb = _pebbles(rnd, 9, 0.2, 0.46, size=(0.04, 0.12))
    tf = []
    for _ in range(7):
        a = rnd.uniform(0, TAU)
        tf.append(_tuft(rnd, (cx + math.cos(a) * 0.3, cy + math.sin(a) * 0.32, 0.0), n=9, h=(0.04, 0.11)))
    kit.add(f'column_{n}', FT.stone(f'column_{n}', color='#9a9588', color2='#716d63', moss=0.35, lichen=0.75, seed=60 + n, scale=1.8, mud_h=0.1, island=0.08, edge=0.4, warm=0.1), sh + [FT.ground()],
            blend=0.0, detail=0.003, color='#938e80')
    kit.build()
    skin = FT.Skin(kit.ob[f'column_{n}'])
    q = random.Random(90 + n)
    cush = FT.moss_on(skin, q, 7, (cx - 0.27, cx + 0.27, cy - 0.27, cy + 0.27), size=(0.01, 0.022), spread=0.045, per=40, up=0.6, z0=0.05)
    if n == 2:
        cush += FT.moss_on(skin, q, 3, (0.05, 0.36, -0.42, -0.18), size=(0.01, 0.022), spread=0.05, per=45, up=0.5, z0=0.2)
    kit.add(f'column_{n}_moss', FT.moss(), cush, blend=0.004, detail=0.0028, color='#3c4420')
    kit.build()
    kit.stock(*LITTER)
    _lay(kit, pb, tf)


# ================================================================ standing stones
def standing(n):
    rnd = np.random.default_rng(540 + n)
    r = random.Random(540 + n)
    kit = FT.Kit()
    _litter(kit)
    sh = []

    def carve(h, marks, w=0.013, by=-0.0065):
        """Worn marks cut in the face of the stone: each a path of (x, z) in the stone's own space."""
        out = []
        for path in marks:
            pts = [h.ray(V(x, 0.0, z), V(0, -1, 0))[0] for x, z in path]
            out.append(PD.raise_(PD.limb(pts, [(w, 0.09, w)] * len(pts)), by=by, blend=0.006))
        return out

    def rings(x, z, *rs):
        """Rings round a cup, each worn away for part of its way."""
        out = [[(x, z), (x + 0.004, z)]]
        for k, q in enumerate(rs):
            a0 = 1.3 + 1.9 * k
            out.append([(x + q * math.cos(a0 + 5.3 * j / 14), z + q * math.sin(a0 + 5.3 * j / 14)) for j in range(15)])
        return out
    if n == 1:      # a tall weathered monolith, leaning a little
        h = FT.Hull(rnd, (0.42, 0.3, 1.5), 20)
        marks = rings(-0.005, 0.1, 0.034, 0.064) + [[(0.0, 0.03), (0.006, -0.06), (-0.002, -0.15)]] + [[(x, z), (x + 0.004, z)] for x, z in ((-0.05, -0.02), (0.052, -0.03), (-0.045, -0.1))]
        sh.append(FT.rock(h, r, _ry(0.07) @ _rx(-0.05), (0.0, 0.0, 0.5), edge=0.014, facets=0, dish=2, cracks=2, chips=1.1, rough=0.9, extra=carve(h, marks)))
        turf = [PD.ball((0.0, 0.02, -0.012), (0.36, 0.36, 0.055))]
        for k in range(16):             # packing stones and clods heaved up round its foot
            a = TAU * k / 16 + r.uniform(-0.2, 0.2)
            s = r.uniform(0.03, 0.065)
            turf.append(PD.ball((0.16 * math.cos(a) + r.gauss(0, 0.012), 0.02 + 0.15 * math.sin(a) + r.gauss(0, 0.012), 0.006), (s, s * 0.85, s * 0.6), turn=(0, 0, math.degrees(a)), blend=0.014))
        turf += [PD.raise_(PD.ball((0, 0, 0), 1.0), by=0.007, rough=0.05, blend=0.02), PD.raise_(PD.ball((0, 0, 0), 1.0), by=0.0025, rough=0.018, blend=0.02)]
        kit.add(f'standing_{n}_turf', FT.earth('stone_turf', color='#2b251d', seed=71, moss=0.3), turf + [FT.ground()], blend=0.006, detail=0.003, color='#2b251d')
    else:           # a squat slab like a grave marker, sunk and tilted, a smaller stone at its foot
        h = FT.Hull(rnd, (0.56, 0.2, 1.1), 22)
        marks = rings(0.0, 0.16, 0.032, 0.061, 0.09) + [[(0.0, 0.16), (0.01, 0.06), (-0.004, -0.04)]] + [[(x, z), (x + 0.004, z)] for x, z in ((-0.13, 0.05), (-0.15, -0.01), (0.12, 0.03))]
        sh.append(FT.rock(h, r, _ry(-0.14) @ _rx(0.1), (-0.04, 0.05, 0.34), edge=0.012, facets=2, dish=1, cracks=2, chips=0.8, rough=0.6, extra=carve(h, marks)))
        h2 = FT.Hull(rnd, (0.3, 0.26, 0.24), 12)
        sh.append(FT.rock(h2, r, None, (0.26, -0.22, 0.06), edge=0.007, facets=3, dish=1, cracks=1, crack_w=0.008))
    pb = _pebbles(rnd, 6, 0.22, 0.4, size=(0.035, 0.09))
    tf = []
    for _ in range(9):
        a = rnd.uniform(0, TAU)
        tf.append(_tuft(rnd, (math.cos(a) * 0.26, math.sin(a) * 0.24, 0.0), n=10, h=(0.05, 0.13)))
    kit.add(f'standing_{n}', FT.stone(f'standing_{n}', color='#75736b', color2='#4f4d48', moss=0.35, lichen=0.9, seed=70 + n, scale=1.3, mud_h=0.13, warm=0.12), sh + [FT.ground()], blend=0.01, detail=0.003)
    kit.build()
    skin = FT.Skin(kit.ob[f'standing_{n}'])
    q = random.Random(95 + n)
    cush = FT.moss_on(skin, q, (4, 5)[n - 1], (-0.3, 0.4, -0.32, 0.25), size=(0.01, 0.024), spread=0.05, per=45, up=0.6)
    kit.add(f'standing_{n}_moss', FT.moss(), cush, blend=0.004, detail=0.003, color='#3c4420')
    kit.build()
    kit.stock(*LITTER)
    _lay(kit, pb, tf)


# ================================================================ brush
def brush(n):
    """Low cover a figure stands in: kept under 0.35 high and thin enough to see a figure through."""
    rnd = np.random.default_rng(650 + n)
    r = random.Random(650 + n)
    nz = T.Field(110 + n)
    kit = FT.Kit()
    stem = FT.bark('brush_stem', color='#2e241c', seed=12, moss=0.0, lichen=0.45, mud=0.4, edge=0.3)
    if n == 1:      # thorn scrub: arching bare canes, a few dark leaves, withered hips
        wood, leaf, hip = [], [], []
        for _ in range(9):
            a, rr = rnd.uniform(0, TAU), rnd.uniform(0.05, 0.36)
            o = np.array((math.cos(a) * rr, math.sin(a) * rr * 1.25, 0.0))
            wood.append(PD.ball((o[0], o[1], -0.008), (0.03, 0.03, 0.024), blend=0.012))
            for _c in range(int(rnd.integers(3, 6))):
                b = rnd.uniform(0, TAU)
                L, h = rnd.uniform(0.18, 0.34), rnd.uniform(0.14, 0.3)
                s = np.linspace(0.0, 1.0, 9)
                d = np.array((math.cos(b), math.sin(b), 0.0))
                P = o[None, :] + d[None, :] * (L * s ** 1.3)[:, None]
                P[:, 2] = h * np.sin(s * math.pi * rnd.uniform(0.55, 0.8)) ** 0.8
                P += nz.vec(P, 9.0, 2) * 0.04 * s[:, None]
                P[:, 2] = np.clip(P[:, 2], 0.0, 0.33)
                for q in (rnd.integers(2, 9, 7), rnd.normal(0, 1, (7, 3)), rnd.normal(0, 1, (7, 3)), rnd.uniform(0, 1, 7), rnd.integers(1, 9, 10), rnd.normal(0, 1, (10, 3)), rnd.normal(0, 1, (10, 3)), rnd.uniform(0, 1, 10)):
                    pass        # (the draws the first kit's leaves and thorns took)
                wood.append(PD.limb([tuple(p) for p in P], [0.0155 - 0.0095 * u for u in s], blend=0.003))
                T_ = np.gradient(P, axis=0)
                for k in range(1, 9):               # thorns, hooked back down the cane
                    for _t in range(2):
                        u = k - r.random()
                        i = min(7, int(u))
                        p = Vector(P[i] + (P[i + 1] - P[i]) * (u - i))
                        t = Vector(T_[i]).normalized()
                        e = t.cross(FT.rnd_dir(r)).normalized()
                        q = r.uniform(0.014, 0.022)
                        wood.append(PD.limb([p, p + e * q * 0.6 - t * q * 0.1, p + e * q - t * q * 0.45], [0.0095, 0.0055, 0.0026], blend=0.002))
                if r.random() < 0.7:                # a side shoot
                    i = r.randint(3, 6)
                    p, t = Vector(P[i]), Vector(T_[i]).normalized()
                    e = (t + FT.rnd_dir(r) * 0.9 + V(0, 0, 0.4)).normalized()
                    q = r.uniform(0.05, 0.1)
                    m = p + e * q * 0.55
                    wood.append(PD.limb([p, m, m + (e + V(0, 0, -0.5)).normalized() * q * 0.5], [0.009, 0.0072, 0.005], blend=0.003))
                    leaf.append(FT.leaf(r, m, (e + FT.rnd_dir(r) * 0.8), r.uniform(0.03, 0.045), w=0.6, curl=0.35))
                for _l in range(5):
                    i = r.randint(3, 8)
                    p, t = Vector(P[i]), Vector(T_[i]).normalized()
                    leaf.append(FT.leaf(r, p, t * 0.5 + FT.rnd_dir(r), r.uniform(0.03, 0.048), w=0.58, curl=r.uniform(0.1, 0.5), roll=r.gauss(0, 0.5)))
                if r.random() < 0.45:
                    p = Vector(P[8])
                    hip += [PD.ball(p + V(0, 0, -0.006), (0.015, 0.015, 0.019)), PD.ball(p + V(0, 0, -0.017), (0.007, 0.007, 0.006), blend=0.001)]
        kit.add('brush_1_canes', stem, wood + [FT.ground()], blend=0.003, detail=0.0022, wear=0.004, color='#4d3d31')
        kit.add('brush_1_leaves', FT.green('thorn_leaves', root='#1c2311', color='#2c351b', tip='#4c5430', dead='#4a2d18', dead_share=0.25, seed=14, edge=0.4, sky=0.3), leaf, blend=0.0008, detail=0.0018, wear=0.004, color='#3b4722')
        kit.add('brush_1_hips', FT.soft('hips', color='#2c0b08', pale='#541a11', seed=8, speck=60.0, bump=1.5, edge=0.4, rough=0.55), hip, blend=0.001, detail=0.0018, wear=0.004, color='#6a1f14')
        kit.build()
    elif n == 2:    # dead bracken: brown fronds arching over
        kinds = ((0.3, 0.24), (0.26, 0.2), (0.22, 0.16), (0.18, 0.13))
        dry = FT.green('bracken_dry', root='#21160e', color='#432f20', tip='#604a33', dead='#33211a', dead_share=0.25, seed=17, vary=0.34, edge=0.45, sky=0.25)
        live = FT.green('bracken_live', root='#1b2210', color='#323d20', tip='#545f36', dead='#5a4526', dead_share=0.2, seed=18, vary=0.3, edge=0.45, sky=0.25)
        for i, (L, h) in enumerate(kinds):
            st, lf = FT.frond(random.Random(800 + i), L, h, pairs=(11, 10, 9, 8)[i], bend=(0.12, -0.1, 0.08, -0.05)[i])
            kit.add(f'frond_{i + 1}_stem', stem, st, blend=0.0015, detail=0.002, wear=0.004, color='#4d3d31')
            kit.add(f'frond_{i + 1}', dry, lf, blend=0.001, detail=0.0018, wear=0.004, color='#6b472b')
        crown = [PD.ball((0, 0, 0.0), (0.09, 0.09, 0.05))]
        todo = []
        for _ in range(26):
            a, rr = rnd.uniform(0, TAU), rnd.uniform(0.0, 0.34)
            o = V(math.cos(a) * rr, math.sin(a) * rr * 1.25, 0.0)
            b = rnd.uniform(0, TAU)
            L, h = rnd.uniform(0.16, 0.3), rnd.uniform(0.1, 0.26)
            rnd.uniform(0.6, 0.85)
            green = rnd.uniform() >= 0.75
            for q in range(2):
                rnd.uniform(-0.3, 0.1, (8, 1)), rnd.normal(0, 0.25, (8, 3))
            i = min(range(4), key=lambda j: abs(kinds[j][0] - L) + 0.5 * abs(kinds[j][1] - h))
            crown += [PD.ball(o + V(r.gauss(0, 0.01), r.gauss(0, 0.01), 0), (r.uniform(0.012, 0.02),) * 2 + (0.018,), blend=0.006) for _ in range(2)]
            todo.append((i, o, b, L / kinds[i][0], h / kinds[i][1], green))
        kit.add('brush_2_crown', FT.soft('bracken_root', color='#2a1d13', pale='#5c432c', seed=9, mud=0.6), crown + [FT.ground()], blend=0.006, detail=0.0024, color='#3a2a1d')
        kit.build()
        kit.stock(*[f'frond_{i + 1}{q}' for i in range(4) for q in ('', '_stem')])
        for i, o, b, k, kz, gr in todo:
            rot = _rz(b - math.pi / 2)
            kit.copy(f'frond_{i + 1}', o, rot, (k, k, k * min(1.25, kz / k)), mat=live if gr else None)
            kit.copy(f'frond_{i + 1}_stem', o, rot, (k, k, k * min(1.25, kz / k)))
    else:           # heather and dry grass: low twiggy mounds, pale blades standing out of them
        rr_ = random.Random(990)
        for i in range(3):
            w, g = _heather(rr_)
            kit.add(f'heather_{i + 1}_wood', stem, w, blend=0.002, detail=0.002, wear=0.004, color='#4d3d31')
            kit.add(f'heather_{i + 1}', FT.green('heather', root='#24241a', color='#46452c', tip='#77694e', dead='#6a4a3a', dead_share=0.3, seed=16, h=0.14, vary=0.3, edge=0.5, sky=0.3), g, blend=0.001, detail=0.002, wear=0.004, color='#46452c')
        for i in range(4):
            kit.add(f'straw_{i + 1}', FT.green('straw', root='#38311b', color='#6f6136', tip='#988752', dead='#5f5030', dead_share=0.25, seed=19, h=0.26, vary=0.3, edge=0.3, rough=0.7, dark=0.65),
                    FT.grass(rr_, n=(15, 13, 16, 12)[i], h=((0.12, 0.34), (0.12, 0.3), (0.1, 0.26), (0.14, 0.36))[i], w=0.0105, base=0.028, lean=(0.03, 0.62), curl=(0.02, 0.45), heads=0.06), blend=0.001, detail=0.002, wear=0.004, color='#8f7f48')
        todo = []
        for j in range(8):
            a, rr = rnd.uniform(0, TAU), rnd.uniform(0.05, 0.36)
            todo.append((f'heather_{j % 3 + 1}', V(math.cos(a) * rr, math.sin(a) * rr * 1.25, 0.0), 77.0 * j, r.uniform(0.85, 1.15)))
            for q in ((90, 3), (90, 3), (90, 3)):
                rnd.normal(0, 1, q)
            rnd.uniform(0, 1, 90)
            for _c in range(4):
                rnd.uniform(0, TAU), rnd.uniform(0.08, 0.16)
        for j in range(16):
            a, rr = rnd.uniform(0, TAU), rnd.uniform(0.0, 0.4)
            todo.append((f'straw_{j % 4 + 1}', V(math.cos(a) * rr, math.sin(a) * rr * 1.25, 0.0), 137.5 * j, r.uniform(0.75, 1.1)))
            _tuft(rnd, (0, 0, 0), n=12, h=(0.1, 0.3))
        kit.build()
        kit.stock(*list(kit.ob))
        for q, o, a, k in todo:
            kit.copy(q, o, (0, 0, a), k)
            if q.startswith('heather'):
                kit.copy(q + '_wood', o, (0, 0, a), k)


def _heather(r):
    """A low mound of heather: wiry stems forking up from one root, each ending in a plume of scale-like leaves: (wood,
    leaves)."""
    wood, up = [PD.ball((0, 0, -0.004), (0.04, 0.04, 0.02))], []
    n = 30
    for k in range(n):
        a = 2.4 * k + r.uniform(-0.3, 0.3)
        q = 0.115 * math.sqrt((k + 0.5) / n)
        z = (0.105 - 0.06 * (q / 0.115) ** 2) * r.uniform(0.7, 1.15)
        o = V(math.cos(a), math.sin(a), 0)
        p, e = o * q * 0.22, o * q + V(0, 0, z)
        m = p.lerp(e, 0.5) + o * 0.014
        wood.append(PD.limb([p, m, e], [0.0078, 0.0062, 0.0045], blend=0.002))
        for s in range(3):
            d = ((e - m).normalized() * 0.8 + FT.rnd_dir(r) * 0.45 + V(0, 0, 0.75)).normalized()
            b = m.lerp(e, 0.4 * s + 0.2)
            L = r.uniform(0.035, 0.07)
            wood.append(PD.limb([b, b + d * L * 0.9], [0.0045, 0.0032], blend=0.001))
            e1 = d.cross(V(0.3, 1, 0)).normalized()
            e2 = d.cross(e1)
            for j in range(15):
                t = 0.22 + 0.78 * j / 14
                g = e1 * math.cos(2.4 * j) + e2 * math.sin(2.4 * j)
                up.append((b + d * L * t, d * 1.1 + g * (1.1 - 0.7 * t)))
    return wood, FT.needles([p for p, _ in up], [tuple(d) for _, d in up], 0.0165, 0.0058, bins=70)


BUILDERS = {'tree': tree, 'boulder': boulder, 'wall': wall, 'column': column, 'stone': standing, 'brush': brush}


def build(v):
    import bpy
    M.set_mode(revenant=False)
    before = set(bpy.context.scene.objects)
    BUILDERS[v['kind']](v.get('n', 1))
    return T.parent([o for o in bpy.context.scene.objects if o not in before], T.root(v['kind']))
