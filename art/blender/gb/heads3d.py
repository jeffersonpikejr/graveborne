"""Heads, modelled in Claude 3D Builds: head() takes the arguments of face.head() and returns the same (root, info).

gb/face.py stays the map of a face: its Layout says where every mass and feature lies for a head's settings, its
marks() tells the skin material where to paint eyes, lips, scars and stubble, and its field() is the same skull as a
formula, which this module only measures by (where on the head a lock of hair lies). The shapes themselves are written
here, as parts of art/builds/heads:

  skin   the skull, brow, cheekbones, nose, lips, ears, jaw, neck, and the lids round the eyeballs: Layout's ellipsoids
         and capsules as balls and limbs, with the features a small sprite is read by (the brow's shelf, the nose's
         planes, the cheekbones, the ear's rim) cut a little stronger than the formula had them
  hair   a thin cap down to the hairline and, over it, locks: each a few tapering strands that start in the cap, follow
         the skull along the style's flow and lift off at the tip
  beard  a carpet along the jaw, clumps growing down out of it, a moustache in two wings, a tuft under the lip
  brow   short hairs fanned along the brow
  tail, bun, knot, plait, tie, mask, eye

A part's name is its kind and a short hash of the settings that shape it, so a head that several sprites share, or a
head and its revenant, is built once. The head's own space: metres, the origin at the skull's centre, facing -Y.
"""
import hashlib
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import b3d
from . import face as F
from . import forms as FM
from . import kit as K
from . import pd as PD

FAMILY = 'heads'
FACE, FINE, HAIR = 0.0011, 0.0009, 0.0014        # detail (m): the skin, the brows and ties, the hair
WEAR = 0.003                                     # how wide a hollow the materials fill with grime on a head
TAU = 2.0 * math.pi


# ------------------------------------------------------------------------------------------------ small tools
def _deg(M):
    """A rotation matrix (columns: the local axes) as the turn option's angles."""
    e = Matrix([[float(c) for c in r] for r in M]).to_euler('XYZ')
    return tuple(math.degrees(a) for a in e)


def _ell(c, r, M=None, **kw):
    """Layout's ellipsoid: centre, half-sizes, rotation."""
    if M is not None:
        kw['turn'] = _deg(M)
    return PD.ball(c, tuple(2.0 * float(v) for v in r), **kw)


def _cap(a, b, ra, rb=None, **kw):
    return PD.limb([a, b], [2.0 * float(ra), 2.0 * float(ra if rb is None else rb)], **kw)


def _key(*what):
    """A short name for what shapes a part."""
    def flat(v):
        if isinstance(v, dict):
            return '{' + ','.join(f'{k}:{flat(v[k])}' for k in sorted(v)) + '}'
        if isinstance(v, (list, tuple, np.ndarray)):
            return '(' + ','.join(flat(x) for x in v) + ')'
        if isinstance(v, (float, np.floating)):
            return f'{float(v):.5f}'
        return str(v)
    return hashlib.sha256(flat(what).encode()).hexdigest()[:10]


def _normal(fn, P, e=3e-4):
    g = np.stack([fn(P + o) - fn(P - o) for o in np.eye(3, dtype=np.float32) * np.float32(e)], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def _settle(fn, P, lift=0.0, n=5):
    """Move points to `lift` off the surface fn = 0, along its normal. Returns the points and the normals there."""
    P = np.asarray(P, np.float32).reshape(-1, 3).copy()
    lift = np.broadcast_to(np.asarray(lift, np.float32), len(P))
    N = None
    for _ in range(n):
        N = _normal(fn, P)
        P = P - N * np.clip(fn(P) - lift, -0.03, 0.03)[:, None]
    return P.astype(np.float32), N.astype(np.float32)


def _frame(axis):
    """A rotation (columns: the local axes) whose local Z is `axis`."""
    z = _unit(np.asarray(axis, np.float32))
    x = np.cross((0.0, 1.0, 0.0) if abs(z[1]) < 0.9 else (0.0, 0.0, 1.0), z)
    x = _unit(x.astype(np.float32))
    return np.column_stack((x, np.cross(z, x), z)).astype(np.float32)


def _unit(v):
    v = np.asarray(v, np.float32)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------------------------------------ the skin
def _nose(L):
    """The nose: a dorsum with a hard ridge, two side planes running back into the cheeks, a wedge of a tip, wings with
    the groove behind them, a floor with its nostrils."""
    f, S, ns, kx, nz = L.f, L.S, L.f['nose'], L.crooked, L.nz
    ly, bw = f['lower_y'], f['bridge']

    def ny(y):
        return -0.079 + (y + 0.079) * ns * f['nose_proj'] * 1.05
    kz = float(L.k[2])
    root = S(0.0, -0.0795, 0.004)
    mid = S(kx * 0.5, ny(-0.0958 + 0.0008 * (1 - ns) / 0.22), nz(-0.011))
    low = S(kx, ny(-0.1085), nz(-0.024))
    r0, r1, r2 = 0.0043 * ns * bw, 0.0056 * ns * bw, 0.0072 * ns
    out = [PD.limb([root, mid, low], [2 * r0, 2 * r1, 2 * r2], blend=0.005)]
    # the side planes: from the dorsum back onto the face, widening toward the wings
    back = [(0.0, 0.0065, 2 * r0 + 0.0052 * ns), (0.0, 0.0105, 2 * r1 + 0.0088 * ns), (0.0, 0.0145, 2 * r2 + 0.0116 * ns)]
    pts = [Vector(p) + Vector((0.0, dy, 0.0)) for p, (_, dy, _) in zip((root, mid, low), back)]
    out.append(PD.limb(pts, [(w, 0.017 * (0.9 + 0.1 * ns), 0.011) for _, _, w in back], blend=0.007))
    tip = S(kx * 0.8, ny(-0.1115), nz(-0.0305))
    tr = min(1.0, f['tip_round'])
    out.append(PD.ball(tip, (0.0176 * ns * (0.86 + 0.14 * tr), 0.0168 * ns, 0.0152 * ns), turn=(-28.0 + 14.0 * (1 - ns) / 0.22, 0, 0), blend=0.004))
    out.append(PD.ball(S(kx * 0.8 + 0.0029 * ns, ny(-0.1152), nz(-0.0295)), (0.0085 * ns, 0.0072 * ns, 0.0098 * ns), pair=True, blend=0.003))
    ay = ny(-0.0982) + 0.5 * ly
    out.append(PD.ball(S(0.0121 * ns, ay, nz(-0.0352)), (0.0126 * ns, 0.0238 * ns, 0.0126 * ns), turn=(0, 0, -24), pair=True, blend=0.005))
    out.append(PD.ball(S(kx * 0.5, ny(-0.1) + 0.5 * ly, nz(-0.0366)), (0.0226 * ns, 0.0232 * ns, 0.0086 * ns), blend=0.005))
    out.append(PD.ball(S(kx * 0.6, ny(-0.1048) + 0.5 * ly, nz(-0.0378)), (0.0078 * ns, 0.0156 * ns, 0.0084 * ns), blend=0.003))
    # the groove over and behind each wing
    g = [S(0.0098 * ns, ay - 0.0085 * ns, nz(-0.0286)), S(0.0158 * ns, ay + 0.0015 * ns, nz(-0.0292)), S(0.0186 * ns, ay + 0.0075 * ns, nz(-0.0356))]
    out.append(PD.cut('[' + PD.limb(g, [0.0008, 0.0018, 0.0012], pair=True) + ']', on_surface=0.0, blend=0.0016))
    out.append(PD.cut(PD.ball(S(0.0063 * ns, ny(-0.1034) + 0.5 * ly, nz(-0.0416)), (0.0064 * ns, 0.0098 * ns, 0.005 * ns), turn=(0, 0, -28), pair=True), blend=0.0014))
    del kz
    return out


def _lips(L, sc):
    f, S = L.f, L.S
    mo = L.mouth
    out = [_cap(a, b, r, pair=True, blend=0.002) for a, b, r in mo['phil']]
    up = [_ell(c, r, M, pair=True, blend=0.004) for c, M, r in mo['upper']]
    xs = np.linspace(-1.12 * mo['w'], 1.12 * mo['w'], 25)
    edge = [(float(x), float(L.bow(np.float32(x))) + 0.0003) for x in xs]
    above = edge + [(edge[-1][0] + 0.01, edge[-1][1] + 0.03), (edge[0][0] - 0.01, edge[0][1] + 0.03)]
    out.append(PD.group(up + [PD.cut(PD.slab(above, 0.4, on='xz'), blend=0.0009)], blend=0.004))
    out.append(PD.group([_ell(c, r, M, pair=True, blend=0.004) for c, M, r in mo['lower']], blend=0.0042))
    # the line where they meet, run a little past the corners and down
    pts, ds = [], []
    for u in np.linspace(-1.0, 1.0, 13):
        x = float(u * mo['w'])
        z = mo['zs'] - 0.0007 * math.exp(-(x / 0.006) ** 2) - 0.0006 * u * u
        p, _ = F.surface(L, x, z)
        pts.append((p[0], p[1] - 0.0001, p[2]))
        ds.append(0.0022 * (1.0 - 0.45 * abs(u)) + 0.0002)
    out.append(PD.cut(PD.limb(pts, ds), blend=0.0014))
    out.append(_ell(mo['modiolus'], S(0.0055, 0.0038, 0.0068) * f['modiolus'], pair=True, blend=0.006))
    if f['fold'] >= 0.5:
        out.append(PD.cut(_ell(mo['fold'], S(0.012, 0.0018, 0.0034)), blend=0.005))
    return out


def _ear(L):
    """An ear in its own frame (out +X, back +Y, up +Z): a plate, the bowl cut into it, the rim curling over the top and
    down the back, the fold inside the rim, the lobe and the tragus."""
    f, S, e, t = L.f, L.S, L.f['ear'], L.f['ear_t']

    def P(x, y, z):
        return (x * t, y * e, z * e)
    q = 0.5 + 0.5 * e
    shapes = [PD.ball(P(-0.0012, 0.001, 0.0), (0.0095 * t, 0.032 * e, 0.056 * e)),
              PD.cut(PD.ball(P(0.0052, -0.0022, -0.0035), (0.0115, 0.0165 * e, 0.025 * e)), blend=0.002),
              PD.cut(PD.limb([P(0.0052, -0.001, 0.0195), P(0.0052, 0.0088, 0.0135), P(0.0052, 0.0105, 0.0)], [0.0045, 0.0052, 0.0036]), blend=0.0015),
              PD.limb([P(0.0012, -0.0035, -0.0015), P(0.003, -0.0105, 0.006), P(0.0034, -0.0095, 0.0185), P(0.0034, 0.0, 0.0278),
                       P(0.0038, 0.0112, 0.0225), P(0.0042, 0.0158, 0.0095), P(0.0036, 0.0135, -0.005), P(0.0018, 0.0072, -0.0178)],
                      [0.0038 * q, 0.0048 * q, 0.0055 * q, 0.006 * q, 0.0062 * q, 0.0058 * q, 0.0052 * q, 0.0046 * q], blend=0.0016),
              PD.limb([P(0.0022, 0.003, 0.017), P(0.003, 0.0068, 0.006), P(0.0028, 0.0062, -0.0065), P(0.0018, 0.001, -0.0135)],
                      [0.0036 * q, 0.0046 * q, 0.0048 * q, 0.0044 * q], blend=0.0018),
              PD.ball(P(0.0012, -0.0022, -0.0238), (0.0082 * t, 0.0138 * e, 0.0155 * e), blend=0.004),
              PD.ball(P(0.0022, -0.0128, -0.0055), (0.006, 0.0066 * q, 0.0092 * q), blend=0.0025)]
    return [PD.ball(S(0.0662, 0.007, -0.014), 2 * S(0.0058, 0.0095, 0.02), pair=True, blend=0.008),
            PD.group(shapes, at=S(0.0714, 0.0155, -0.0125), turn=(-15.0, 0.0, f['ear_yaw']), pair=True, blend=0.004)]


def _eyes(L):
    """The lids as shells round the eyeballs, hooded, with the almond cut through them, a crease above and the tissue in
    the corners."""
    f, c = L.f, L.eye
    R = F.EYE_R + 0.003 + f['lid_t']
    out = [PD.group([PD.ball((0, 0, 0), 2 * R), PD.cut(PD.slab([(-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)], 0.04, on='xz', at=(0, 0.023, 0)), blend=0.001)],
                    at=c, pair=True, blend=0.003)]
    out.append(PD.cut(PD.ball(c, 2 * (F.EYE_R + 0.0002), pair=True), blend=0.0005))
    for dx in (-0.0125, 0.0128):
        out.append(PD.ball(c + np.array((dx, 0.0045, 0.0), np.float32), (0.0064, 0.0084, 0.0064), pair=True, blend=0.0015))
    ts = np.sin(np.linspace(-0.5 * math.pi, 0.5 * math.pi, 15))
    w = np.maximum(0.0, 1.0 - ts * ts)
    up = 0.0049 * f['eye'] * f['lid_h'] * w ** f['lid_round'] + 0.0008 * ts
    lo = -0.0051 * f['eye'] * w ** 0.8 + 0.0008 * ts
    ring = [(float(t * L.hw), float(z)) for t, z in zip(ts, up)] + [(float(t * L.hw), float(z)) for t, z in list(zip(ts, lo))[-2:0:-1]]
    out.append(PD.cut(PD.slab(ring, 0.08, on='xz', at=(c[0], c[1] - 0.04, c[2]), pair=True), blend=0.001))
    for cx, cz in F.CANTHI:
        out.append(PD.ball(c + np.array((cx, F.CANTHUS_Y, cz), np.float32), (0.0048, 0.0056, 0.0048), pair=True, blend=0.0008))
    return out


def skin_shapes(L, scar=None, bust=-0.195, yoke=True):
    """The whole of the head's skin, in the order face.field builds it."""
    f, S = L.f, L.S
    k = L.k
    big = [(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)]
    # cranium, occiput, the frontal bone, flat temples
    s = [_ell(S(0.0, 0.014, 0.025), S(0.072, 0.096, 0.081)),
         _ell(S(0.0, 0.06, 0.0), S(0.056, 0.05, 0.052), blend=0.02),
         _ell(S(0.0, 0.066, -0.024), S(0.05, 0.047, 0.036), blend=0.02)]
    fh = f['forehead']
    s.append(_ell(S(0.0, -0.043 - 0.0075 * fh, 0.025 + 0.011 * fh), S(0.06, 0.04, 0.05 + 0.006 * fh), turn=(10.0 - 24.0 * fh, 0, 0), blend=0.02))
    s.append(PD.keep(PD.slab(big, 2 * 0.0695 * f['sx'], on='yz'), blend=0.016))
    # the neck: a column, the mass behind it, the sternomastoids, the traps and the shoulders
    nk, nb, nd = f['neck'], f['neck_back'], f['neck_d']
    s.append(PD.limb([S(0.0, 0.024 + nb, -0.04), S(0.0, -0.002 + nb, -0.235)],
                     [(0.098 * nk, 0.098 * nk * nd, 0.098 * nk), (0.12 * nk, 0.12 * nk * nd, 0.12 * nk)], blend=0.018))
    s.append(_cap(S(0.0, 0.054 + nb, -0.05), S(0.0, 0.062 + nb, -0.13), 0.034 * nk, 0.036 * nk, blend=0.022))
    if yoke:
        s.append(_ell(S(0.0, 0.046 + nb, -0.186), S(0.09, 0.058, 0.05), blend=0.03))
    s.append(_cap(S(0.051, 0.032, -0.038), S(0.016, -0.034, -0.158), 0.0112 * nk * f['scm'], pair=True, blend=0.014))
    tr = f['trap']
    if yoke:
        s.append(_cap(S(0.018, 0.06, -0.08 - 0.012 * (1 - tr) + f['trap_z']), S(0.15, 0.018, -0.2), 0.005 + 0.02 * tr, pair=True, blend=0.03))
        s.append(_ell(S(0.0, 0.018, -0.2), S(0.125 * f['shoulder'], 0.066, 0.045), blend=0.03))
    zb = float(bust * k[2])
    s.append(PD.cut(PD.slab([(-0.4, zb), (0.4, zb), (0.4, zb - 0.4), (-0.4, zb - 0.4)], 0.8, on='xz'), blend=0.004))
    s.append(PD.keep(PD.slab(big, 0.2, on='yz'), blend=0.006))
    if f['adam'] > 0.05:
        s.append(_ell(S(0.0, -0.0335, -0.128), S(0.0055, 0.0048, 0.011) * (0.5 + 0.5 * f['adam']), blend=0.012))
    # the face: the maxilla, narrowing toward the chin on her
    ly = f['lower_y']
    c, r = S(0.0, -0.034 + ly, -0.032), S(0.058 * (0.9 + 0.1 * f['muzzle']), 0.058, 0.056)
    if f['taper'] > 0.01:
        pts, ds = [], []
        for u in (0.96, 0.75, 0.45, 0.1, -0.25, -0.55, -0.8, -0.97):
            z = float(c[2] + r[2] * u)
            q = math.sqrt(1.0 - u * u)
            t = min(1.0, max(0.0, (-0.01 * k[2] - z) / (0.07 * k[2])))
            pts.append((0.0, c[1], z))
            ds.append((2 * r[0] * q * (1.0 - f['taper'] * t), 2 * r[1] * q, 0.008))
        s.append(PD.limb(pts, ds, blend=0.02))
    else:
        s.append(_ell(c, r, blend=0.02))
    # the brow: one ridge laid across the forehead, strongest beside the nose, dying into the temples
    half = [(a[0], a[1]) for a, _, _ in L.brow_chain] + [L.brow_chain[-1][1]]
    push = 0.0011 * (0.4 + 0.6 * f['brow'])
    ridge = [(np.array(p) + (0.0, -push, 0.0), rr) for p, rr in half]
    chain = [((-p[0], p[1], p[2]), rr) for p, rr in ridge[:0:-1]] + [(tuple(p), rr) for p, rr in ridge]
    s.append(PD.limb([p for p, _ in chain], [2 * rr for _, rr in chain], blend=0.006))
    # the cheekbones and, on her, the soft cheek before and under them; the hollow below
    for i, (cc, M, rr) in enumerate(L.cheek):
        n = np.array(M)[:, 1]
        s.append(_ell(cc + n * (0.0009 if i == 0 else 0.0006), rr, M, pair=True, blend=0.007))
    for pc, pM, pr in L.pads:
        s.append(_ell(pc, pr, pM, pair=True, blend=0.014))
    g = f['gaunt']
    s.append(PD.cut(_ell(S(0.051, -0.086 + 0.006 * (1 - g), -0.052), S(0.015, 0.01, 0.016) * g ** 0.5, pair=True), blend=0.02))
    s.append(_ell(S(0.0, -0.071 + ly + f['muzzle_y'], -0.058), S(0.036 * (0.9 + 0.1 * f['muzzle']) * f['muzzle_w'], 0.025, 0.025), blend=f['muzzle_k']))
    # the mandible, the masseter, the chin, the floor under it
    jw, ch, mz = f['jaw'], f['chin'], f['menton_z']
    A = S(0.053 * jw, 0.02 + f['jaw_y'], -0.062 + f['jaw_z'])
    C, Rm = S(0.017 * ch, -0.0785 + ly, -0.0905 + mz), S(0.056 * jw, 0.017, -0.024)
    rj = 0.0102 * jw ** 1.2
    s.append(_cap(A, C, rj, rj * 0.9, pair=True, blend=f['jaw_k']))
    s.append(_cap(Rm, A, rj * 0.9, rj, pair=True, blend=f['jaw_k']))
    ms = f['masseter']
    s.append(_ell(S(0.049 * jw, -0.003, -0.041), S(0.0095 * ms, 0.016 * (0.7 + 0.3 * ms), 0.028 * (0.8 + 0.2 * ms)), turn=(27, 0, 0), pair=True, blend=0.016))
    cz = 0.0105 * (0.8 + 0.2 * ch)
    cc = S(0.0, -0.0812 + ly + f['chin_y'], -0.0895 + f['chin_z'] + mz)
    cr = min(1.0, max(0.0, f['chin_round']))
    hx = (0.02 * ch ** 1.5 + 0.002 - 0.0085) * (1.0 - cr) + 0.0035 * cr
    dy, dz = 2 * (0.011 + (0.0104 - 0.011) * cr), 2 * (cz + 0.0006 * cr)
    s.append(PD.limb([cc + S(-hx, 0.0008, 0.0), cc + S(0.0, -0.0004, 0.0), cc + S(hx, 0.0008, 0.0)], (0.02, dy, dz), blend=0.018))
    if cr < 0.5:                                   # his chin: two corners with a shallow dent between
        s.append(PD.ball(cc + S(0.0085 * ch, -0.0062, -0.001), (0.013, 0.011, 0.013), pair=True, blend=0.006))
    sm = f['submental']
    s.append(_ell(S(0.0, -0.046 + 0.5 * ly, -0.1 + mz), S(0.021 * jw, 0.034 * (0.7 + 0.3 * sm), 0.0105 * sm), turn=(-16, 0, 0), blend=0.012))
    # the sockets under the brow, and the plane under each eye
    c = L.eye
    s.append(PD.cut(_ell(S(0.03, 0, 0) * (1, 0, 0) + (0, c[1] - 0.0157, -0.001 * k[2]), S(0.0194, 0.0114, 0.0138), pair=True), blend=0.005))
    s.append(_ell(np.array((0.029 * k[0], c[1] - 0.0095, -0.013 * k[2])), S(0.0115, 0.0045, 0.0048), pair=True, blend=0.007))
    if f['fold'] >= 0.5:                           # the fold from the nose's wing to the mouth's corner
        pts = [F.surface(L, x * k[0], z * k[2])[0] for x, z in ((0.0185, -0.035), (0.0255, -0.046), (0.0305, -0.059))]
        s.append(PD.raise_(PD.limb(pts, [0.003, 0.005, 0.003], pair=True), by=-0.0011 * f['fold'], blend=0.005))
    s += _nose(L)
    s += _lips(L, scar)
    s += _ear(L)
    for a, b, w in scar or ():                     # an old scar: a shallow groove
        s.append(PD.cut(_cap(a, b, w * 0.8), blend=0.0012))
    s += _eyes(L)
    return s


# ------------------------------------------------------------------------------------------------ the head as a formula
class Skull:
    """The bare head to lay hair on: the masses of face.field without its small features (scalp), and all of it (face)."""

    def __init__(self, L):
        self.L = L
        f, S = L.f, L.S
        nk, nb = f['neck'], f['neck_back']
        sq = np.array((1.0, 1.0 / f['neck_d'], 1.0), np.float32)

        def scalp(P):
            P = np.asarray(P, np.float32)
            d = F._ell(P, S(0.0, 0.014, 0.025), S(0.072, 0.096, 0.081))
            d = F._smin(d, F._ell(P, S(0.0, 0.06, 0.0), S(0.056, 0.05, 0.052)), 0.02)
            d = F._smin(d, F._ell(P, S(0.0, 0.066, -0.024), S(0.05, 0.047, 0.036)), 0.02)
            d = F._smin(d, L.frontal(P), 0.02)
            d = F._smax(d, np.abs(P[:, 0]) - 0.0695 * f['sx'], 0.016)
            d = F._smin(d, F._cap(P * sq, S(0.0, 0.024 + nb, -0.04) * sq, S(0.0, -0.002 + nb, -0.235) * sq, 0.049 * nk, 0.06 * nk), 0.018)
            d = F._smin(d, F._cap(P, S(0.0, 0.054 + nb, -0.05), S(0.0, 0.062 + nb, -0.13), 0.034 * nk, 0.036 * nk), 0.022)
            d = F._smin(d, L.facemass(P), 0.02)
            Pm = np.column_stack((np.abs(P[:, 0]), P[:, 1], P[:, 2]))
            for a, b, kk in L.brow_chain:
                d = F._smin(d, F._cap(Pm, a[0], b[0], a[1], b[1]), kk)
            jw = f['jaw']
            A, Rm = S(0.053 * jw, 0.02 + f['jaw_y'], -0.062 + f['jaw_z']), S(0.056 * jw, 0.017, -0.024)
            return F._smin(d, F._cap(Pm, Rm, A, 0.0092 * jw, 0.0102 * jw), f['jaw_k'])
        self.scalp = scalp
        self.C = S(0.0, 0.014, 0.02)

    def face(self, P):
        return F.field(np.asarray(P, np.float32), self.L)

    def on(self, P, lift=0.0, n=5, fn=None):
        return _settle(fn or self.scalp, P, lift, n)

    def at(self, th, z, lift=0.0, side=1.0):
        """The scalp at an angle round the head (degrees: 0 the face, 90 the +X side, 180 the back) and a height."""
        th = np.radians(np.asarray(th, np.float32)) * side
        z = np.broadcast_to(np.asarray(z, np.float32), th.shape)
        lift = np.broadcast_to(np.asarray(lift, np.float32), th.shape)
        u = np.stack((np.sin(th), -np.cos(th), np.zeros_like(th)), 1)
        P = u * 0.2 + np.stack((np.zeros_like(z), np.zeros_like(z), z), 1)
        for _ in range(60):
            P = P - u * np.maximum(self.scalp(P) - lift, 0.0)[:, None]
        return P.astype(np.float32)


# ------------------------------------------------------------------------------------------------ locks
class Clip:
    """Where hair may be: out of a mask's band, inside a hood or a helm. push() moves points that break the rule to
    just inside it (which may lie under the skin, where nothing shows)."""

    def __init__(self, rules):
        self.rules, self.used = rules, False

    def push(self, P, r):
        P = np.asarray(P, np.float32)
        for fn in self.rules:
            for _ in range(5):
                over = fn(P) + r
                bad = over > 0.0002
                if not bad.any():
                    break
                self.used = True
                P = P.copy()
                P[bad] -= _normal(fn, P[bad]) * np.clip(over[bad], 0.0, 0.012)[:, None]
        return P


def strands(path, N, d, n=3, width=0.7, blend=0.0012, clip=None, rnd=None, prof=None):
    """A lock: n tapering strands lying side by side along a path (M, 3) with its normals, drawn together at the tip.
    d: a strand's thickness at its fullest; width: how far apart the outer two lie, in strands."""
    path, N = np.asarray(path, np.float32), np.asarray(N, np.float32)
    M = len(path)
    t = _unit(np.gradient(path, axis=0))
    s = _unit(np.cross(N, t))
    u = np.linspace(0.0, 1.0, M)
    if prof is None:
        prof = np.interp(u, [0.0, 0.3, 0.6, 0.85, 1.0], [0.62, 1.0, 0.95, 0.62, 0.26])
    prof = np.asarray(prof, np.float32)
    draw = np.interp(u, [0.0, 0.35, 0.7, 1.0], [0.75, 1.0, 0.8, 0.12])
    out = []
    for i in range(n):
        o = (i - (n - 1) / 2.0) / max((n - 1) / 2.0, 1.0)
        amp = width * d * (n - 1) / 2.0
        j = rnd.uniform(-0.12, 0.12) if rnd else 0.0
        end = 1.0 - (0.06 + (rnd.random() * 0.14 if rnd else 0.0)) * abs(o)      # the outer strands end short
        P = path + s * (amp * (o + j) * draw)[:, None] + N * (d * 0.16 * (1.0 - abs(o)))
        if end < 0.999:                                 # shorten along the path
            q = np.linspace(0.0, end, M) * (M - 1)
            i0 = np.minimum(q.astype(int), M - 2)
            w = (q - i0)[:, None]
            P = P[i0] * (1 - w) + P[i0 + 1] * w
        dd = d * prof * (1.0 - 0.12 * abs(o))
        if clip is not None:
            P = clip.push(P, dd * 0.5)
        out.append(PD.limb([tuple(p) for p in P], [float(x) for x in dd], blend=blend))
    return out


def flow_locks(sk, roots, flow, length, lift, steps=5, fn=None):
    """Trace locks over the head: from each root, along flow(P, N, u) (a tangent direction for each), keeping to the
    surface at lift(u) (m, one value for each lock and step). Returns paths (n, steps + 1, 3) and normals."""
    P, N = sk.on(roots, lift(0.0), fn=fn)
    Ps, Ns = [P], [N]
    ds = np.asarray(length, np.float32)[:, None] / steps
    for k in range(1, steps + 1):
        u = k / steps
        v = flow(P, N, u)
        v = _unit(v - N * (v * N).sum(1)[:, None])
        P, N = sk.on(P + v * ds, lift(u), n=3, fn=fn)
        Ps.append(P)
        Ns.append(N)
    return np.stack(Ps, 1), np.stack(Ns, 1)


def rope(path, N, r, n=3, turns=6.0, d=None, phase=0.0, taper=None, blend=0.001, clip=None):
    """n strands twisted round one another along a path."""
    path, N = np.asarray(path, np.float32), np.asarray(N, np.float32)
    t = _unit(np.gradient(path, axis=0))
    s = _unit(np.cross(N, t))
    M = len(path)
    u = np.linspace(0.0, 1.0, M)
    tp = np.ones(M) if taper is None else np.asarray(taper)
    out = []
    for i in range(n):
        a = phase + TAU * i / n + TAU * turns * u
        P = path + (s * np.cos(a)[:, None] + N * np.sin(a)[:, None]) * (r * tp)[:, None]
        dd = (d or 2.0 * r) * tp
        if clip is not None:
            P = clip.push(P, dd * 0.5)
        out.append(PD.limb([tuple(p) for p in P], [float(x) for x in dd], blend=blend))
    return out


def plait(path, N, w, h, d, wave, taper=None, blend=0.0009, clip=None):
    """A plait of three strands along a path: each swings from side to side, passing over one and under the next."""
    path, N = np.asarray(path, np.float32), np.asarray(N, np.float32)
    t = _unit(np.gradient(path, axis=0))
    s = _unit(np.cross(N, t))
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    tp = np.ones(len(path)) if taper is None else np.asarray(taper)
    out = []
    for i in range(3):
        a = TAU * (L / wave + i / 3.0)
        P = path + s * (w * np.sin(a) * tp)[:, None] + N * (h * np.sin(2.0 * a) * tp)[:, None]
        dd = d * tp * (1.0 + 0.12 * np.cos(2.0 * a))
        if clip is not None:
            P = clip.push(P, dd * 0.5)
        out.append(PD.limb([tuple(p) for p in P], [float(x) for x in dd], blend=blend))
    return out


def resample(path, n):
    """n points evenly along a smooth curve through the path's points."""
    P = np.asarray(path, np.float64)
    seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    tan = np.gradient(P, seg, axis=0)
    q = np.linspace(0.0, seg[-1], n)
    i = np.clip(np.searchsorted(seg, q, side='right') - 1, 0, len(P) - 2)
    h = (seg[i + 1] - seg[i])[:, None]
    t = ((q - seg[i])[:, None]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * P[i] + (t ** 3 - 2 * t ** 2 + t) * h * tan[i]
            + (-2 * t ** 3 + 3 * t ** 2) * P[i + 1] + (t ** 3 - t ** 2) * h * tan[i + 1]).astype(np.float32)


def spots(n, rnd):
    """n directions spread evenly over a sphere, a little shaken."""
    out = []
    g = math.pi * (3.0 - math.sqrt(5.0))
    ph = rnd.uniform(0, TAU)
    for i in range(n):
        z = 1.0 - 2.0 * (i + 0.5) / n
        r = math.sqrt(1.0 - z * z)
        a = ph + g * i
        j = 0.9 / math.sqrt(n)
        out.append((r * math.cos(a) + rnd.uniform(-j, j), r * math.sin(a) + rnd.uniform(-j, j), z + rnd.uniform(-j, j)))
    return _unit(np.array(out, np.float32))


def scalp_cap(sk, line, t=0.0024, clip=None):
    """The layer under the locks: the skull's own shapes grown by t, kept above the hairline. line(th): its height."""
    L = sk.L
    f, S = L.f, L.S
    fh = f['forehead']
    g = np.array((t, t, t), np.float32)
    shapes = [_ell(S(0.0, 0.014, 0.025), S(0.072, 0.096, 0.081) + g),
              _ell(S(0.0, 0.06, 0.0), S(0.056, 0.05, 0.052) + g, blend=0.02),
              _ell(S(0.0, 0.066, -0.024), S(0.05, 0.047, 0.036) + g, blend=0.02),
              _ell(S(0.0, -0.043 - 0.0075 * fh, 0.025 + 0.011 * fh), S(0.06, 0.04, 0.05 + 0.006 * fh) + g, turn=(10.0 - 24.0 * fh, 0, 0), blend=0.02),
              PD.keep(PD.slab([(-0.4, -0.4), (0.4, -0.4), (0.4, 0.4), (-0.4, 0.4)], 2 * (0.0695 * f['sx'] + t), on='yz'), blend=0.016)]
    th = np.linspace(0.0, 180.0, 31)
    z = line(th)
    P = sk.at(th, z)
    prof = [(float(p[1]), float(p[2])) for p in P]
    for i in range(1, len(prof)):                   # the outline runs strictly from front to back
        if prof[i][0] <= prof[i - 1][0] + 0.0004:
            prof[i] = (prof[i - 1][0] + 0.0004, prof[i][1])
    prof = [(-0.3, prof[0][1])] + prof + [(0.3, prof[-1][1]), (0.3, 0.4), (-0.3, 0.4)]
    shapes.append(PD.keep(PD.slab(prof, 0.5, on='yz'), blend=0.003))
    shapes.append(PD.cut(_ell(S(0.0, 0.014, 0.022), S(0.05, 0.072, 0.058)), blend=0.001))      # hollow: it is only a cap
    del clip
    return PD.group(shapes, blend=0.01)


# ------------------------------------------------------------------------------------------------ the hairstyles
def _line(style, L, recede=0.0):
    """The hairline's height round the head, smooth (face.hairline without its noise)."""
    def flat(P, s):
        return np.full(len(P), 0.5)

    def line(th):
        a = np.radians(np.asarray(th, np.float32))
        P = np.stack((np.sin(a) * 0.08, -np.cos(a) * 0.09, np.zeros_like(a)), 1).astype(np.float32)
        th2 = F._theta(P)
        z = F.hairline(P, 'shaved' if style == 'crop' else ('long' if style == 'bob' else style), L, flat, recede)
        del th2
        return z
    return line


def _crop(sk, seed, recede, clip):
    """A man's crop: short clumps growing out from the crown, swept across the top, falling forward in a broken fringe,
    cut close at the sides and the nape."""
    L, rnd = sk.L, random.Random(seed * 31 + 5)
    k = L.k
    line = _line('crop', L, recede)
    side = 1.0 if rnd.random() < 0.6 else -1.0
    sweep = rnd.uniform(0.35, 0.9)
    fwd = rnd.uniform(0.75, 1.1)
    out = [scalp_cap(sk, lambda th: line(th) + 0.0035)]
    D = spots(460, rnd)
    P, _ = sk.on(sk.C + D * 0.09, 0.0, n=8)
    th = F._theta(P - (0, 0, 0))
    room = P[:, 2] - line(th)
    keep = room > 0.0005
    P, room, th = P[keep], room[keep], th[keep]
    order = np.argsort(P[:, 2] - 0.35 * P[:, 1])        # the lower ones first: the upper lie over them
    P, room, th = P[order], room[order], th[order]
    top = np.clip((P[:, 2] / k[2] - 0.045) / 0.045, 0.0, 1.0)
    front = np.clip((60.0 - th) / 25.0, 0.0, 1.0)
    W = np.array((0.012 * side, 0.052, 0.094), np.float32) * k          # the whorl
    r = np.array([[rnd.random() for _ in range(4)] for _ in P], np.float32)
    nape = np.clip((0.02 - P[:, 2] / k[2]) / 0.05, 0.0, 1.0)
    length = (0.018 - 0.005 * nape + 0.019 * top + 0.007 * front * (1.0 - 0.8 * recede) + 0.009 * r[:, 0])
    length = length * np.where(th < 62, np.clip(0.52 + room / 0.034, 0.52, 1.0), 1.0)      # the fringe is broken and short
    d = 0.0044 - 0.0008 * nape + 0.0024 * top + 0.0008 * r[:, 1]
    rise = (0.0012 - 0.0006 * nape + 0.0042 * top + 0.0012 * front) * (0.7 + 0.6 * r[:, 2])

    def flow(Q, N, u):
        away = _unit(Q - W)
        tp = np.clip((Q[:, 2] / k[2] - 0.045) / 0.045, 0.0, 1.0)[:, None]
        fr = np.clip((60.0 - F._theta(Q)) / 25.0, 0.0, 1.0)[:, None]
        v = away * 0.8 + np.array((0, 0, -0.8), np.float32) * (1.0 - 0.6 * tp)
        v = v + np.array((-side * sweep, -fwd, 0.0), np.float32) * (0.35 + 0.65 * fr) * tp
        v = v + np.array((-side * 0.55 * sweep, -0.1, -0.25), np.float32) * fr
        return v + (r[:, 3:4] - 0.5) * 0.7 * np.cross(N, away)

    def lift(u):
        return rise * np.interp(u, [0.0, 0.35, 0.75, 1.0], [0.25, 1.0, 1.0, 0.55]) - 0.0006
    Ps, Ns = flow_locks(sk, P, flow, length, lift, steps=4)
    for i in range(len(Ps)):
        out += strands(Ps[i], Ns[i], float(d[i]), n=3 if top[i] > 0.35 else 2, width=0.72, clip=clip, rnd=rnd)
    return out


def _to(sk, starts, end, n, lift, sag=0.0, noise=None):
    """Hair pulled over the head from each start to one place: the straight way, laid on the skull."""
    starts = np.asarray(starts, np.float32)
    end = np.asarray(end, np.float32)
    C = sk.C
    a, b = _unit(starts - C), _unit(end - C)
    dot = np.clip((a * b).sum(1), -1.0, 1.0)
    om = np.arccos(dot)[:, None]
    Ps, Ns = [], []
    for j in range(n):
        u = j / (n - 1)
        q = (np.sin((1 - u) * om) * a + np.sin(u * om) * b) / np.maximum(np.sin(om), 1e-4)
        q = _unit(q + np.array((0.0, 0.0, -sag), np.float32) * math.sin(math.pi * u))
        if noise is not None:
            q = _unit(q + noise * math.sin(math.pi * u))
        P, N = sk.on(C + q * 0.1, lift(u), n=7)
        Ps.append(P)
        Ns.append(N)
    return np.stack(Ps, 1), np.stack(Ns, 1)


def _pulled(sk, style, end, seed, clip, line, count=46, th1=178.0, strays=4):
    """Hair combed back hard from the hairline to where it is tied: long bands, each of a few strands, a second layer
    over the first, and a few short wisps that escaped at the temples and the nape."""
    L, rnd = sk.L, random.Random(seed * 37 + 11)
    k = L.k
    out = [scalp_cap(sk, lambda th: line(th) + np.where(np.asarray(th) < 125, 0.0045, 0.002), t=0.0026)]
    for layer in range(2):
        m = count // 2 if layer == 0 else count // 3
        for s in (1.0, -1.0):
            th = np.array([(i + 0.5 * layer + rnd.uniform(-0.2, 0.2)) / m * th1 for i in range(m)], np.float32)
            th = np.clip(th, 2.0, th1)
            back = np.array([rnd.uniform(-0.002, 0.0035) if layer == 0 else rnd.uniform(0.012, 0.026) for _ in range(m)], np.float32)
            z = line(th) + back * np.where(th < 120, 1.0, 0.6)
            P = sk.at(th, z, side=s)
            nz_ = np.array([[rnd.uniform(-0.02, 0.02) for _ in range(3)] for _ in range(m)], np.float32)
            base = 0.0012 + 0.0011 * layer
            Ps, Ns = _to(sk, P, end, 7, lambda u, b=base: b + 0.0026 * math.sin(math.pi * min(1.0, u * 1.15)) ** 0.7 if 0 < u < 0.87 else b, noise=nz_)
            for i in range(m):
                d = rnd.uniform(0.0052, 0.0068) * (1.0 if layer == 0 else 0.86)
                prof = np.interp(np.linspace(0, 1, 7), [0, 0.12, 0.5, 0.85, 1], [0.24, 0.7, 1.0, 0.8, 0.6])
                out += strands(Ps[i], Ns[i], d, n=3 if layer == 0 else 2, width=0.74, clip=clip, rnd=rnd, prof=prof)
    for s in (1.0, -1.0):                               # short hairs combed back along the edge, thickest at the temples
        for i in range(8):
            th = 5.0 + 10.0 * i + rnd.uniform(-3, 3)
            z0 = float(line(np.array([th]))[0])
            sl = rnd.uniform(2, 7) * (1 if i > 2 else rnd.choice((-1, 1)))
            q = sk.at(np.array([th - sl, th - sl * 0.4, th + sl * 0.4, th + sl]), np.array([z0 - rnd.uniform(0.0, 0.0045), z0 + 0.0045, z0 + 0.013, z0 + 0.024]), side=s,
                      lift=np.array([0.0, 0.0008, 0.0022, 0.0026]))
            _, N = sk.on(q, 0.001, n=1)
            out += strands(q, N, 0.0044, n=1, clip=clip, prof=[0.3, 0.72, 1.0, 0.7])
    for i in range(strays):                             # and the strands that got away, before the ears and at the nape
        s = 1.0 if (i + seed) % 2 else -1.0
        front = i % 3 != 2
        th = rnd.uniform(54, 70) if front else rnd.uniform(150, 172)
        z0 = float(line(np.array([th]))[0]) + 0.006
        ln = rnd.uniform(0.045, 0.062) if front else rnd.uniform(0.022, 0.03)
        b = rnd.uniform(3, 8)
        q = sk.at(np.array([th - 2, th, th + b * 0.8, th + b, th + b * 0.4]), z0 - ln * np.array([0.0, 0.25, 0.5, 0.75, 1.0]), side=s,
                  lift=np.array([0.0012, 0.0035, 0.004, 0.003, 0.0042]))
        _, N = sk.on(q, 0.002, n=1)
        for d, sh in ((0.0032, 0.0), (0.0024, 2.4)):
            q2 = q + np.array((0.0, 0.0006 * sh, 0.0), np.float32) * np.linspace(0, 1, 5)[:, None] * 2.0
            out += strands(q2, N, d, n=1, clip=clip, prof=[0.6, 1.0, 0.9, 0.7, 0.3])
    del k
    return out


def _curtain(sk, style, seed, clip):
    """Hair falling free from a parting: over the skull to its widest, then hanging in a curtain of long locks, layered,
    each a little out of line, their ends ragged; the bob to the jaw with a fringe swept from its parting, the long
    hair tucked behind the ears and falling on the shoulders."""
    L, rnd = sk.L, random.Random(seed * 41 + 3)
    k = L.k
    bob = style == 'bob'
    line = _line(style, L)
    px = (0.022 if bob else 0.0) * k[0]
    out = [scalp_cap(sk, line, t=0.0026)]
    cy = 0.014 * k[1]

    def ring(psi, z, zb, grow):
        """Where the curtain hangs at an angle round the head (radians, 0 the face) and a height below the crown."""
        zt = 0.03 * k[2]
        fall = min(1.0, max(0.0, (zt - z) / (zt - zb)))
        tuck = 1.0 - min(1.0, max(0.0, (z - zb) / 0.025))
        over = 0.008 * math.exp(-((z / k[2] + 0.013) / 0.026) ** 2) * math.exp(-((math.cos(psi) + 0.0) / 0.5) ** 2) if bob else 0.0
        ax = ((0.0785 if bob else 0.0765) + over + 0.004 * fall - (0.006 if bob else 0.006) * tuck) * k[0] + grow
        ay = (0.105 + 0.004 * fall - 0.005 * tuck) * k[1] + grow
        return np.array((ax * math.sin(psi), cy - ay * math.cos(psi), z), np.float32)

    def lock(psi, z_end, grow, d, n, drift=0.0, root_y=None):
        """One long lock: from the parting over the skull to the hang line at psi, and down."""
        s = 1.0 if math.sin(psi) >= 0 else -1.0
        back = max(0.0, -math.cos(psi))
        y0 = root_y if root_y is not None else (-0.05 + 0.105 * (0.5 - 0.5 * math.cos(psi))) * k[1] + 0.01 * back
        root, _ = sk.on(np.array([[px + 0.003 * s, y0, 0.12]]), 0.0, n=8)
        if back > 0.96:
            root, _ = sk.on(np.array([[px + 0.012 * s, 0.05 * k[1], 0.12]]), 0.0, n=8)
        zt = 0.03 * k[2]
        hang = ring(psi, zt, z_end, grow)
        a, b = _unit(root[0] - sk.C), _unit(hang - sk.C)
        om = math.acos(float(np.clip((a * b).sum(), -1, 1)))
        P, N = [], []
        for u in (0.0, 0.22, 0.5, 0.78):
            q = (math.sin((1 - u) * om) * a + math.sin(u * om) * b) / max(math.sin(om), 1e-4)
            p, nn = sk.on((sk.C + _unit(q) * 0.1)[None], 0.0016 + grow * 0.5 + 0.0042 * min(1.0, u * 3.0), n=7)
            P.append(p[0])
            N.append(nn[0])
        m = 5 if bob else 8
        wob = rnd.uniform(0, TAU)
        for j in range(m):
            v = j / (m - 1)
            z = zt - 0.008 + (z_end - zt + 0.008) * v
            wave = math.sin(psi * 3.0 + v * (4.6 if bob else 8.5) + seed) * (0.25 + 0.75 * v)
            a_ = psi + drift * v + 0.018 * math.sin(wob + v * 4.0) + (0.03 if bob else 0.055) * wave
            p = ring(a_, z, z_end, grow + 0.0016 * math.cos(psi * 5.0 + v * 7.0 + wob * 0.3))
            P.append(p)
            N.append(_unit(np.array((p[0], p[1] - cy, 0.0), np.float32)))
        M = len(P)
        prof = np.interp(np.linspace(0, 1, M), [0, 0.15, 0.45, 0.75, 0.92, 1], [0.45, 0.85, 1.0, 0.9, 0.6, 0.24])
        return strands(np.array(P), np.array(N), d, n=n, width=0.76, clip=clip, rnd=rnd, prof=prof, blend=0.0014)

    first = 52.0 if bob else 74.0            # where the curtain starts beside the face (degrees round the head)
    for layer, (count, grow, dz) in enumerate(((15, -0.0035, -0.004), (14, 0.0, 0.0), (9, 0.003, 0.012))):
        for s in (1.0, -1.0):
            for i in range(count):
                deg = first + (180.0 - first) * (i + (0.5 if layer % 2 else 0.1) + rnd.uniform(-0.25, 0.25)) / count
                deg = min(179.0, max(first, deg))
                psi = math.radians(deg) * s
                if bob:
                    zb = (-0.066 - 0.009 * max(0.0, math.cos(psi))) * k[2]
                else:
                    zb = (-0.13 - 0.026 * max(0.0, -math.cos(psi))) * k[2]
                zb += dz + rnd.uniform(-0.007, 0.007) * (0.7 if bob else 1.4)
                out += lock(psi, zb, grow, rnd.uniform(0.0066, 0.0086), 3 if layer else 2, drift=rnd.uniform(-0.05, 0.05))
    # the front: over the temples
    if bob:             # a fringe swept from the parting across the brow, longest on the far side
        for i in range(9):
            u = i / 8.0
            x0 = px + 0.004 - 0.004 * u
            y0 = (-0.052 + 0.012 * u) * k[1]
            end_th = 20.0 + 46.0 * u + rnd.uniform(-4, 4)
            end_z = (0.031 - 0.012 * u + rnd.uniform(-0.004, 0.003)) * k[2]
            root, _ = sk.on(np.array([[x0, y0, 0.1]]), 0.0, n=8)
            if i == 0:
                root = sk.at(np.array([15.0]), line(np.array([15.0])) + 0.001)
            end = sk.at(np.array([end_th]), end_z, side=-1.0)
            Ps, Ns = _to(sk, root, end[0], 6, lambda v: 0.002 + 0.0052 * math.sin(math.pi * (0.15 + 0.7 * v)))
            out += strands(Ps[0], Ns[0], rnd.uniform(0.0062, 0.0078), n=3, width=0.74, clip=clip, rnd=rnd)
        for i in range(5):      # and the near side
            u = i / 4.0
            root, _ = sk.on(np.array([[px + 0.004, (-0.06 + 0.03 * u) * k[1], 0.1]]), 0.0, n=8)
            if i == 0:
                root = sk.at(np.array([19.0]), line(np.array([19.0])) + 0.001)
            end = sk.at(np.array([34.0 + 26.0 * u]), (0.036 - 0.016 * u) * k[2])
            Ps, Ns = _to(sk, root, end[0], 6, lambda v: 0.002 + 0.005 * math.sin(math.pi * (0.15 + 0.7 * v)))
            out += strands(Ps[0], Ns[0], rnd.uniform(0.006, 0.0074), n=3, width=0.74, clip=clip, rnd=rnd)
    else:               # swept back over the temples and tucked behind the ears
        for s in (1.0, -1.0):
            for i in range(9):
                u = i / 8.0
                root, _ = sk.on(np.array([[px + 0.003 * s, (-0.066 + 0.075 * u) * k[1], 0.1]]), 0.0, n=8)
                mid = sk.at(np.array([44.0 + 36.0 * u]), (0.052 - 0.006 * u) * k[2], side=s)
                if i < 2:
                    root = sk.at(np.array([2.5]), line(np.array([2.5])) + 0.001 + 0.007 * i, side=s)
                    mid = sk.at(np.array([44.0]), line(np.array([44.0])) + 0.0012 + 0.006 * i, side=s)
                end = sk.at(np.array([112.0 + 8.0 * u]), (0.006 + 0.012 * u) * k[2], side=s)
                A, NA = _to(sk, root, mid[0], 4, lambda v: 0.0018 + 0.0042 * min(1.0, v * 2.5))
                B, NB = _to(sk, mid, end[0], 4, lambda v: 0.006 - 0.0015 * v)
                P = np.concatenate([A[0], B[0][1:]])
                N = np.concatenate([NA[0], NB[0][1:]])
                zb = (-0.118 - 0.02 * u) * k[2] + rnd.uniform(-0.01, 0.01)
                psi = math.radians(108.0 + 10.0 * u) * s
                tail = np.array([ring(psi, z, zb, 0.001) for z in (-0.045 * k[2], -0.08 * k[2], zb)])
                P = np.concatenate([P, tail])
                N = np.concatenate([N, _unit(np.column_stack((tail[:, 0], tail[:, 1] - cy, np.zeros(3))))])
                prof = np.interp(np.linspace(0, 1, len(P)), [0, 0.12, 0.45, 0.75, 0.92, 1], [0.45, 0.85, 1.0, 0.85, 0.55, 0.24])
                out += strands(P, N, rnd.uniform(0.006, 0.0074), n=3, width=0.74, clip=clip, rnd=rnd, prof=prof)
    return out


# ------------------------------------------------------------------------------------------------ what gathers behind
def _coil(c, axis, r0, r1, turns, rise, d, seed=0, squash=1.0, n=3):
    """A rope of hair wound into a bun round `axis` at c, spiralling out from r0 to r1 and standing `rise` along it."""
    A = _frame(axis)
    m = int(turns * 11) + 1
    pts, nrm = [], []
    for j in range(m):
        u = j / (m - 1)
        a = TAU * turns * u + seed
        r = r0 + (r1 - r0) * u ** 0.8
        loc = np.array((r * math.cos(a), r * math.sin(a) * squash, rise * (1.0 - u ** 1.3)), np.float32)
        pts.append(np.asarray(c, np.float32) + A @ loc)
        nrm.append(A @ _unit(np.array((math.cos(a) * 0.6, math.sin(a) * 0.6, 0.8), np.float32)))
    tp = np.interp(np.linspace(0, 1, m), [0, 0.1, 0.85, 1.0], [0.75, 1.0, 1.0, 0.45])
    return rope(np.array(pts), np.array(nrm), d * 0.3, n=n, turns=turns * 2.2, d=d * 0.66, taper=tp, blend=0.0012)


def _loose(c, axis, r, n, length, d, seed):
    """Ends that worked loose of a bun."""
    rnd = random.Random(seed)
    A = _frame(axis)
    out = []
    for i in range(n):
        a = TAU * (i + rnd.random() * 0.6) / n
        e, t = np.array((math.cos(a), math.sin(a), 0.0), np.float32), np.array((-math.sin(a), math.cos(a), 0.0), np.float32)
        ln = length * rnd.uniform(0.7, 1.2)
        loc = [e * r * 0.8, e * (r + 0.3 * ln) + t * 0.25 * ln, e * (r + 0.55 * ln) + t * 0.75 * ln + (0, 0, -0.2 * ln)]
        out.append(PD.limb([tuple(np.asarray(c) + A @ np.asarray(p, np.float32)) for p in loc], [d, d * 0.8, d * 0.3], blend=0.001))
    return out


def _tie(name, c, axis, r, t=0.0052):
    """A cord bound round hair: two turns of it and the knot."""
    s = PD.Sculpt(FAMILY, name, blend=0.0008, detail=FINE, color='#1a120e')
    s.add(PD.group([FM.ring(-t * 0.42, r, r, t, t * 0.9, n=14), FM.ring(t * 0.42, r * 0.985, r * 0.985, t, t * 0.9, n=14),
                    PD.ball((r + t * 0.3, 0.0, 0.0), (t * 1.4, t * 1.7, t * 1.9))], **FM.seat(c, Vector(axis))))
    return s


def _tail(path, r, seed, clip=None, flat=0.72):
    """A ponytail along a path from its tie: a core and two rings of long locks that swell below the tie, wave, cross a
    little and end ragged, each where it likes."""
    rnd = random.Random(seed * 53 + 7)
    m = 10
    Q = resample(path, m)
    t = _unit(np.gradient(Q, axis=0))
    back = np.array((0.0, 1.0, 0.0), np.float32)
    N = _unit(back - t * (t @ back)[:, None])
    S = _unit(np.cross(N, t))
    u = np.linspace(0, 1, m)
    full = np.interp(u, [0, 0.1, 0.3, 0.65, 1.0], [0.42, 0.5, 1.0, 0.92, 0.5])
    out = [PD.limb([tuple(p) for p in Q[:-2]], [float(x) for x in r * 1.15 * full[:-2]], blend=0.0014)]
    ph0 = rnd.uniform(0, TAU)
    for i in range(15):
        a = TAU * i / 15 * 1.0 + rnd.uniform(-0.15, 0.15)
        rr = rnd.uniform(0.82, 1.08)
        ph = ph0 + rnd.uniform(-0.7, 0.7)
        tw = 0.5 * u
        P = (Q + S * (r * full * (rr * np.cos(a + tw) + 0.24 * np.sin(ph + u * 9.0) * u))[:, None]
             + N * (r * flat * full * (rr * np.sin(a + tw) + 0.2 * np.cos(ph + u * 7.0) * u))[:, None])
        end = rnd.uniform(0.74, 1.04)
        q = np.linspace(0.0, min(1.0, end), m) * (m - 1)
        i0 = np.minimum(q.astype(int), m - 2)
        P = P[i0] * (1 - (q - i0))[:, None] + P[i0 + 1] * (q - i0)[:, None]
        dd = r * rnd.uniform(0.46, 0.6) * np.interp(u, [0, 0.1, 0.35, 0.75, 1.0], [0.6, 0.72, 1.0, 0.8, 0.22])
        if clip is not None:
            P = clip.push(P, dd * 0.5)
        out.append(PD.limb([tuple(p) for p in P], [float(x) for x in dd], blend=0.0012))
    return out


def _crown(sk, clip):
    """A plait laid round the head like a crown: over the top a few centimetres behind the hairline, down above the ears
    and round the back."""
    A = _unit(np.array((0.0, -0.3, 1.0), np.float32))
    B = _unit(np.array((0.0, 1.0, -0.12), np.float32))
    n = 132
    U = []
    for j in range(n + 1):
        t = TAU * j / n
        U.append((A + B) / 2 + math.cos(t) * (A - B) / 2 + math.sin(t) * np.array((0.92, 0, 0), np.float32))
    P, N = sk.on(sk.C + _unit(np.array(U)) * 0.1, 0.0084, n=8)
    P[-1], N[-1] = P[0], N[0]
    L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
    turns = round(L / 0.041)
    return plait(P, N, 0.0092, 0.0034, 0.0112, L / turns, clip=clip)


# ------------------------------------------------------------------------------------------------ beard and brows
def _beard(sk, trim, seed, clip):
    """A beard: a carpet along the jaw and under it, clumps growing down out of it toward the chin (long at the chin,
    close at the cheek), the moustache in two wings, a tuft under the lip. trim 1: full; 0.5: cut short."""
    L, rnd = sk.L, random.Random(seed * 43 + 17)
    k, mo = L.k, L.mouth
    full = trim >= 0.9
    flat = lambda P, s: np.full(len(P), 0.5)      # noqa: E731
    region = F._region_beard(L, flat, trim)
    fn = sk.face
    out = []

    def shoot(pts, lift):
        """Points on the face from the front or, past the jaw, from the side: (angle, height) pairs."""
        th = np.radians(np.array([p[0] for p in pts], np.float32))
        z = np.array([p[1] for p in pts], np.float32) * k[2]
        u = np.stack((np.sin(th), -np.cos(th), np.zeros_like(th)), 1)
        P = u * 0.2 + np.stack((np.zeros_like(z), np.zeros_like(z), z), 1)
        for _ in range(60):
            P = P - u * np.maximum(fn(P) - 0.0005, 0.0)[:, None]
        return _settle(fn, P, lift, 3)
    # the carpet: bands along the jaw from ear to ear, at several heights
    top = lambda a: float(np.interp(a, [0, 20, 32, 45, 60, 72, 86], [-0.074, -0.074, -0.064, -0.038, -0.021, -0.006, 0.008])) - (0.0 if full else 0.006 * min(1.0, a / 40.0))      # noqa: E731
    low = lambda a: float(np.interp(a, [0, 40, 70, 86], [-0.112, -0.104, -0.082, -0.05])) + (0.0 if full else 0.013)      # noqa: E731
    rows = 6
    for r in range(rows):
        v = r / (rows - 1.0)
        A = np.linspace(-88, 88, 25)
        pts = [(a, top(abs(a)) * (1 - v) + low(abs(a)) * v) for a in A]
        d = 0.0105
        P, N = shoot(pts, -d * 0.5 + (0.0022 if full else 0.0014))
        side = np.clip((np.abs(A) - 66.0) / 22.0, 0.0, 1.0)
        P = P - N * (0.0012 * side)[:, None]
        if clip is not None:
            P = clip.push(P, d * 0.5)
        out.append(PD.limb([tuple(p) for p in P], d, blend=0.004))
    # the clumps
    roots = []
    m = 28
    for r in range(6 if full else 5):
        v = (r + 0.2) / (6.0 if full else 5.0)
        for i in range(m):
            a = -86 + 172 * (i + 0.5 * (r % 2) + rnd.uniform(-0.3, 0.3)) / m
            z = top(abs(a)) * (1 - v) + low(abs(a)) * v
            roots.append((a, z + rnd.uniform(-0.002, 0.002)))
    order = sorted(range(len(roots)), key=lambda i: roots[i][1])
    roots = [roots[i] for i in order]
    P, N = shoot(roots, 0.0)
    ok = region(P) < 0.007
    P, th = P[ok], np.array([abs(r[0]) for r in roots], np.float32)[ok]
    chin = np.exp(-(th / 26.0) ** 2)
    r1 = np.array([rnd.random() for _ in P], np.float32)
    r2 = np.array([rnd.random() for _ in P], np.float32)
    if full:
        length = 0.014 + 0.013 * chin + 0.006 * r1
        rise = 0.0022 + 0.0052 * chin + 0.0012 * r2
        d = 0.0052 + 0.0012 * r2 + 0.0008 * chin
    else:
        length = 0.0085 + 0.0045 * chin + 0.003 * r1
        rise = 0.0012 + 0.0014 * chin + 0.0006 * r2
        d = 0.0036 + 0.0008 * r2
    r3 = np.array([rnd.uniform(-1, 1) for _ in P], np.float32)

    def flow(Q, N, u):
        v = np.zeros_like(Q)
        v[:, 2] = -1.0
        v[:, 1] = -0.55 * (1.0 - chin)
        v[:, 0] = -np.sign(Q[:, 0]) * 0.18 + 0.28 * r3
        return v

    # each clump leaves the jaw: it starts on the skin and grows straight on from there
    N = _normal(fn, P)
    v = flow(P, N, 0.0)
    v = _unit(v - N * np.minimum(0.0, (v * N).sum(1))[:, None] * 0.75)
    for i in range(len(P)):
        ln = float(length[i])
        n_, v_ = N[i], v[i]
        out_ = np.array((n_[0], n_[1], max(n_[2], -0.2)), np.float32)
        pts = [P[i] - n_ * 0.001, P[i] + v_ * 0.3 * ln + out_ * rise[i], P[i] + v_ * 0.65 * ln + out_ * rise[i] * 1.05,
               P[i] + v_ * ln + out_ * rise[i] * 0.55 + np.array((-math.copysign(0.1, P[i][0]) * ln, 0, 0), np.float32)]
        out += strands(np.array(pts), np.repeat(out_[None], 4, 0), float(d[i]), n=2, width=0.72, clip=clip, rnd=rnd, blend=0.001)
    # the moustache: each wing's hairs start under the nose and run out over the lip, past the corner of the mouth
    zs, w, hu = mo['zs'], mo['w'], mo['hu']
    zn = L.nz(-0.0395) * k[2]
    zl = zs + hu
    for s in (1.0, -1.0):
        nt = 6 if full else 5
        for i in range(nt):
            v = i / (nt - 1.0)
            x0 = (0.0028 + 0.0145 * v) * k[0]
            z0 = zl + (zn - zl) * (0.55 + 0.25 * v)
            drop = (0.0135 if full else 0.006) * (1.0 - 0.35 * v)
            x1 = w + 0.004 + 0.0035 * v
            pts = np.array([(s * x0, z0), (s * (x0 * 0.6 + x1 * 0.4), zl + 0.0024 + 0.0022 * v), (s * (x0 * 0.15 + x1 * 0.85), zl - 0.0005 + 0.0014 * v), (s * (x1 + 0.0015), zs - drop)])
            Q = np.array([F.surface(L, x, z)[0] for x, z in pts], np.float32)
            Q, NQ = _settle(fn, Q, np.array([0.0006, 0.002, 0.0022, 0.0016]) * (1.0 if full else 0.7), 3)
            out += strands(Q, NQ, 0.0044 if full else 0.0031, n=2, width=0.62, clip=clip, rnd=rnd, blend=0.0009)
    # under the lip
    for i in range(5):
        x = (i - 2) * 0.0034 * k[0]
        z0 = zs - mo['hl'] - 0.0035
        Q = np.array([F.surface(L, x * q, z0 - dz)[0] for q, dz in ((1.0, 0.0), (0.95, 0.006), (0.8, 0.013))], np.float32)
        Q, NQ = _settle(fn, Q, np.array([0.0002, 0.0018, 0.0016]) * (1.0 if full else 0.7), 3)
        out += strands(Q, NQ, 0.0036 if full else 0.0028, n=2, width=0.7, clip=clip, rnd=rnd, blend=0.0009)
    return out


def _brow_hairs(sk, scar_side, seed):
    """The brows: each a tapering ridge of short hairs, standing up at the inner end and lying along it toward the tail."""
    L, rnd = sk.L, random.Random(seed * 47 + 29)
    f, k = L.f, L.k
    lift, arch, bw = f['brow_lift'], f['brow_arch'], f['brow_w']
    pts = np.array([(0.0115, 0.0155 + lift), (0.024, 0.0172 + lift + 0.0012 * arch), (0.037, 0.0184 + lift + 0.0032 * arch), (0.0515, 0.0178 + lift - 0.0012 * arch)]) * (k[0], k[2])
    out = []

    def along(u):
        return np.array((np.interp(u, [0, 0.33, 0.66, 1], pts[:, 0]), np.interp(u, [0, 0.33, 0.66, 1], pts[:, 1])))
    for s in (1.0, -1.0):
        end = 1.0
        if scar_side == s:       # the scar ends the brow on its side
            end = 0.74
        base = [along(u) for u in np.linspace(0.03, end * 0.97, 6)]
        Q = np.array([F.surface(L, s * x, z)[0] for x, z in base], np.float32)
        Q, _ = _settle(sk.face, Q, 0.0, 2)
        dd = np.interp(np.linspace(0, end, 6), [0, 0.2, 0.6, 1.0], [0.0042, 0.0058, 0.0046, 0.0022]) * (0.55 + 0.45 * bw)
        out.append(PD.limb([tuple(p) for p in Q], [(float(x), float(x) * 0.8, float(x)) for x in dd], blend=0.001))
        m = 13
        for i in range(m):
            u = (i + rnd.uniform(-0.2, 0.2)) / (m - 1.0) * end
            u = min(end, max(0.0, u))
            c = along(u)
            rise = math.radians(np.interp(u, [0, 0.25, 0.6, 1.0], [62, 30, 10, -14]) + rnd.uniform(-7, 7))
            ln = np.interp(u, [0, 0.4, 1.0], [0.0068, 0.0098, 0.0072]) * (0.9 + 0.2 * rnd.random())
            dv = np.array((math.cos(rise), math.sin(rise))) * ln
            wd = np.interp(u, [0, 0.3, 1.0], [0.0009, 0.0011, 0.0003]) * bw * (1 if i % 2 else -1)
            a = c - dv * 0.4 + (0, wd)
            if scar_side == s and (a[0] + dv[0]) > 0.0424 * k[0]:
                continue
            P2 = np.array([a, a + dv * 0.5, a + dv])
            Q = np.array([F.surface(L, s * x, z)[0] for x, z in P2], np.float32)
            Q, _ = _settle(sk.face, Q, np.array([0.0004, 0.0016, 0.001]) * (0.6 + 0.4 * bw), 2)
            d0 = np.interp(u, [0, 0.4, 1.0], [0.0022, 0.0027, 0.0018]) * (0.6 + 0.4 * bw)
            out.append(PD.limb([tuple(p) for p in Q], [d0 * 0.8, d0, d0 * 0.4], blend=0.0006))
    return out


# ------------------------------------------------------------------------------------------------ masks
def _mask(sk, kind, seed):
    """A cloth over the lower face, knotted behind the head: bands of cloth from the knot round over the ears, across the
    nose and under the jaw, tenting straight from the nose's tip to the chin, sagging in folds, drawn together at the
    knot. Returns the shapes and the knot's place."""
    L, m, rnd = sk.L, F.MASKS[kind], random.Random(seed * 59 + 1)
    k = L.k
    rows = 11
    A = np.linspace(-180.0, 180.0, 49)
    a = np.abs(A)
    y_ = np.interp(a, [0, 78, 112, 180], [1.0, 1.0, 0.0, 0.0])                      # 1 before the ears, 0 behind them
    x_ = np.sin(np.radians(np.minimum(a, 90.0))) * 0.07
    top = (m['top'] * y_ + m['back'][0] * (1 - y_)) * k[2]
    low = m['point'] + (m['side'] - m['point']) * np.clip(x_ / 0.062, 0.0, 1.0)
    bot = (low * y_ + m['back'][1] * (1 - y_)) * k[2]
    V = np.linspace(0.0, 1.0, rows)
    Z = top[None] + (bot - top)[None] * V[:, None]
    th = np.radians(A)
    c0 = np.array((0.0, 0.012 * k[1], 0.0), np.float32)
    u = np.stack((np.sin(th), -np.cos(th), np.zeros_like(th)), 1).astype(np.float32)
    rho = np.zeros((rows, len(A)))
    for i in range(rows):               # how far out the head stands at each angle and height
        R = np.full(len(A), 0.2, np.float32)
        for _ in range(70):
            P = c0 + u * R[:, None] + np.stack((0 * Z[i], 0 * Z[i], Z[i]), 1)
            R = np.maximum(R - np.maximum(sk.face(P.astype(np.float32)) - 0.0006, 0.0), 0.02)
        rho[i] = R
    for j in range(len(A)):             # cloth spans hollows: the outer hull of each upright section, and hangs straight below
        z, r = Z[:, j], rho[:, j]
        hull = r.copy()
        for p in range(rows):
            for q in range(p + 1, rows):
                w = (z[p] - z[p:q + 1]) / max(z[p] - z[q], 1e-6)
                hull[p:q + 1] = np.maximum(hull[p:q + 1], r[p] * (1 - w) + r[q] * w)
        i0 = int(np.argmax(hull[1:] > 0)) if False else None
        del i0
        best = int(np.argmax(np.where(z < -0.07 * k[2], hull, 0))) if y_[j] > 0.5 else None
        if best is not None:            # past the chin it hangs, falling back a little
            for p in range(best, rows):
                hull[p] = max(hull[p], hull[best] - 0.35 * (z[best] - z[p]))
        rho[:, j] = hull
    sm = rho.copy()
    for _ in range(2):
        sm = 0.25 * np.roll(sm, 1, 1) + 0.5 * sm + 0.25 * np.roll(sm, -1, 1)
    rho = np.maximum(rho, sm)
    t = m['t']
    out = []
    ph = rnd.uniform(0, TAU)
    for i in range(rows):
        h = np.abs(bot - top) / (rows - 1) * 1.9 + 0.0012
        pts, ds = [], []
        for j in range(len(A)):
            v = V[i]
            fold = 0.0017 * math.sin(v * 15.0 + ph + 0.035 * a[j] * (1 if A[j] > 0 else 0.8) + 0.8 * math.sin(a[j] * 0.05)) * (1.0 if v > 0.12 else 0.3)
            r = rho[i, j] + t * 0.55 + fold * (0.6 + 0.4 * y_[j]) + (0.0014 if i in (0, rows - 1) else 0.0)
            z = Z[i, j] + 0.0012 * math.sin(a[j] * 0.09 + ph * 2) - 0.004 * math.exp(-((a[j] - 40) / 22.0) ** 2) * v * (1 - v) * 2
            p = c0 + u[j] * r
            pts.append((float(p[0]), float(p[1]), float(z)))
            ds.append((t, t, float(h[j])))
        pts[-1], ds[-1] = pts[0], ds[0]
        out.append(PD.limb(pts, ds, blend=0.0022))
        if i in (0, rows - 1):          # the rolled hem
            out.append(PD.limb([(p[0] * 1.012, p[1] * 1.012, p[2] + (0.001 if i == 0 else -0.001)) for p in pts], t * 0.95, blend=0.001))
    zb = 0.5 * (m['back'][0] + m['back'][1]) * k[2]
    yb = float(c0[1] + rho[rows // 2, 0])
    knot = (0.0, yb + t + 0.007, zb)
    out += [PD.limb([(-0.017, knot[1] - 0.006, zb + 0.002), (-0.004, knot[1] + 0.003, zb + 0.005), (0.006, knot[1] + 0.002, zb - 0.006), (0.016, knot[1] - 0.006, zb - 0.003)], [0.01, 0.0135, 0.0125, 0.009], blend=0.002),
            PD.limb([(0.004, knot[1] - 0.004, zb + 0.011), (0.0, knot[1] + 0.007, zb + 0.001), (-0.004, knot[1] - 0.003, zb - 0.011)], [0.009, 0.011, 0.009], blend=0.0015)]
    return out, knot


# ------------------------------------------------------------------------------------------------ the head
_LAYOUT = {}


def _sculpt(name, shapes, detail, blend=0.0014, color='#8a7565'):
    s = PD.Sculpt(FAMILY, name, blend=blend, detail=detail, color=color)
    s.add(*shapes)
    return s


def head(name, sex, skin, lips, hair, eye_mat, dark, beard=True, hair_style='crop', scar=None, crooked=0.0,
         greying=None, seed=0, gaze=0.0, recede=0.0, scar_kind='founding', bust=-0.195, yoke=True, hood=None,
         helm=False, mask=None):
    """Build a head (face.head's arguments and result; see there). Everything is a 3D Builds part of art/builds/heads."""
    if isinstance(beard, bool):
        beard = 'full' if beard else None
    tail_path = tuple(tuple(round(float(c), 5) for c in p) for p in hood.get('tail', ())) if isinstance(hood, dict) else ()
    L = F.Layout(sex, crooked)
    sk = Skull(L)
    fk = {a: round(float(b), 5) for a, b in L.f.items() if a not in ('shade', 'lash', 'lip_tint')}
    form = 'm' if L.f['adam'] > 0.4 else 'f'
    parts = []

    def part(kind, key, shapes, mat, detail=HAIR, blend=0.0014, color='#3a2c20', wear=WEAR, smooth=60.0):
        ob = _sculpt(f'{kind}_{_key(*key)}_{form}', shapes() if callable(shapes) else shapes, detail, blend, color).mesh(mat, smooth=smooth, wear=wear)
        ob.name = f'{name}_{kind}'
        parts.append(ob)
        return ob

    # ---- skin
    sc = F.scar_path(L, scar, lift=0.0012, kind=scar_kind) if scar else None
    ob = part('skin', (fk, scar, scar_kind if scar else None, round(crooked, 5), round(bust, 4), yoke),
              lambda: skin_shapes(L, sc, bust, yoke), skin, detail=FACE, blend=0.004, color='#94796a')
    ob.name = name
    F._stubble(ob, hair_style, L, F._Noise(seed + 101), recede=recede, beard=beard)

    # ---- hair: where it may be, under what the head wears
    noise = F._Noise(seed + 101)
    rules = []
    if hood:
        rules.append(F._under_hood)
    if helm:
        rules.append(F._under_helm)
    if mask:
        mreg = F._region_mask(mask[0], L, noise)
        if hair_style not in F.HANGING:
            rules.append(lambda P: np.minimum(-mreg(P), sk.scalp(P) + 0.0015))       # under a mask's band: under the skin
    clip = Clip(rules) if rules else None
    worn = (bool(hood), bool(helm), mask[0] if mask else None)
    low_tie = L.S(0.0, 0.106, 0.004)
    knot_at = L.S(0.0, 0.056, 0.098)
    line = _line(hair_style, L)
    if hair_style in F.CLIPPED:
        pass
    else:
        def grow():
            if hair_style == 'crop':
                return _crop(sk, seed, recede, clip)
            if hair_style in F.HANGING:
                return _curtain(sk, hair_style, seed, clip)
            if hair_style == 'knot':
                return _pulled(sk, hair_style, knot_at, seed, clip, line, count=44, strays=3)
            return _pulled(sk, hair_style, low_tie if hair_style != 'bun' else L.S(0.0, 0.108, -0.004), seed, clip, line, count=52)
        text = grow()
        part(f'hair_{hair_style}', (fk, seed, round(recede, 4), worn if clip is not None and clip.used else None), text, hair)

    def gathered(kind, shapes, key=()):
        part(kind, (fk, seed, key), shapes, hair, detail=HAIR, blend=0.0012)

    def tie(c, axis, r):
        c = tuple(round(float(v), 5) for v in c)
        nm = f'tie_{_key(c, tuple(axis), r)}'
        t = _tie(nm, c, axis, r).mesh(dark, wear=0.002)
        t.name = f'{name}_tie'
        parts.append(t)
    if hood:                    # under a hood nothing gathers on the crown or the nape; a ponytail may come forward
        if hair_style == 'tail' and tail_path:
            P = np.array(tail_path, np.float32)
            gathered('tailfwd', _tail(P, 0.0145, seed, flat=0.8), key=tail_path)
            tie(P[0] + (P[1] - P[0]) * 0.22, tuple(round(float(v), 4) for v in _unit(P[1] - P[0])), 0.0118)
    elif helm and hair_style in ('knot', 'braids'):
        pass
    elif hair_style == 'tail':
        P = np.array([L.S(0.0, 0.1, 0.006), L.S(0.0, 0.124, -0.01), L.S(0.004, 0.131, -0.045), L.S(-0.004, 0.118, -0.09), L.S(0.006, 0.112, -0.142)])
        gathered('tail', _tail(P, 0.019, seed))
        tie(L.S(0.0, 0.1135, -0.003), (0.0, 0.8, -0.6), 0.0125)
    elif hair_style == 'bun':
        c, ax = L.S(0.0, 0.112, -0.004), (0.0, 1.0, 0.12)
        gathered('bun', [PD.ball(c + L.S(0, 0.004, 0), (0.044, 0.03, 0.042))] + _coil(c + L.S(0, 0.004, 0), ax, 0.005, 0.0255, 2.4, 0.017, 0.0178, seed=seed % 7)
                 + _loose(c + L.S(0, 0.006, 0), ax, 0.025, 5, 0.017, 0.0034, seed))
        tie(c + L.S(0.0, -0.006, 0.0), ax, 0.022)
    elif hair_style == 'braids':
        gathered('plait', _crown(sk, clip), key=worn if clip is not None else None)
    elif hair_style == 'knot':
        ax = (0.0, 0.42, 1.0)
        c = knot_at + np.array((0.0, 0.004, 0.004), np.float32)
        gathered('knot', [PD.ball(c + (0, 0.002, 0.006), (0.038, 0.04, 0.032))] + _coil(c + (0, 0.0015, 0.005), ax, 0.0045, 0.0212, 2.3, 0.0165, 0.0162, seed=seed % 5)
                 + _loose(c + (0, 0.004, 0.006), ax, 0.021, 5, 0.017, 0.0034, seed))
        tie(c - np.array((0.0, 0.0022, 0.0052), np.float32), ax, 0.019)

    # ---- beard
    if beard in ('full', 'short'):
        trim = 1.0 if beard == 'full' else 0.5
        bclip = Clip([lambda P: np.minimum(-mreg(P), sk.face(P) + 0.0015)]) if mask else None
        shapes = _beard(sk, trim, seed, bclip)
        part(f'beard_{beard}', (fk, seed, round(crooked, 5), worn[2]), shapes, greying or hair)

    # ---- mask
    knot = None
    if mask:
        shapes, kn = _mask(sk, mask[0], seed)
        part(f'mask_{mask[0]}', (fk, seed, round(crooked, 5)), shapes, mask[1], detail=0.0013, blend=0.002, color='#5a4a3a')
        knot = Vector(kn)

    # ---- brows
    cut = scar if scar_kind == 'founding' else None
    part('brow', (fk, seed, cut), lambda: _brow_hairs(sk, cut, seed), hair, detail=0.0008, blend=0.0008, wear=0.002)

    # ---- eyes: one ball for every head
    eyes = []
    for s in (-1, 1):
        c = L.eye * (s, 1, 1)
        eyes.append(Vector(c))
        ball = _sculpt('eyeball', [PD.ball((0, 0, 0), 2 * F.EYE_R)], 0.0007, color='#d8d2c4').mesh(eye_mat, wear=WEAR)
        ball.name = f'{name}_eye'
        ball.location = Vector(c)
        ball.rotation_euler.z = math.radians(gaze)
        parts.append(ball)
    root = K.root(name + '_root')
    K.parent(parts, root)
    return root, dict(eyes=eyes, chin=Vector(F.surface(L, 0.0, -0.1 * L.k[2])[0]), knot=knot)
