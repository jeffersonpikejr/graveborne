"""The Crown's kit as 3D Builds shapes: what the Shieldman and the Levy Pikeman wear.

They walked off with the kit and kept the drill: a coif worn up under a kettle hat, a mantle over the shoulders (mail, or
quilted), plate on the arms, a tall heater in the slate livery with the Crown's device scraped off it. The body they
hang on, and the breeches, wraps, shoes, tabard, quilting and belts, are the road's (gb/forms_brigands.py: Wearer); the
materials are gb/karsk.py's, a few of them made again here for this light. Everything returned is a list of shapes in
metres for Sculpt.add(). No weapon is modelled: the fists are closed on nothing.
"""
import math
import random

import numpy as np
from mathutils import Vector

from . import armor as A
from . import forms as FM
from . import forms_brigands as FB
from . import grit as G
from . import karsk as KK
from . import pd as PD

TAU = 2.0 * math.pi
BIG = [(-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)]
limb, lerp = FB.limb, FB.lerp


def materials():
    """The Karsk materials (gb/karsk.py), with the ones the new shapes want lighter or plainer."""
    mt = KK.materials()
    mt.update(
        tabard=G.cloth('karsk_livery', color='#4f606d', blood=0.2, mud=1.6, grime=0.7, seed=71),
        jack=G.cloth('karsk_quilt', color='#4e5e6a', blood=0.3, mud=1.6, grime=0.9, seed=73),
        undyed=G.cloth('karsk_quilt_undyed', color='#7b725d', blood=0.35, mud=1.7, grime=0.95, seed=74),
        padded=G.cloth('karsk_mantle', color='#625a46', blood=0.2, mud=0.7, grime=0.95, seed=76),
        ghost=G.cloth('karsk_torn', color='#333d46', blood=0.0, mud=0.5, grime=0.5, seed=72),
        mail=G.maille('karsk_maille', color='#74777b', rust=0.3, blood=0.12, mud=0.8, seed=81),
        plate=G.steel('karsk_plate', color='#84878a', rust=0.4, blood=0.08, seed=82, edge=1.4, dirt=0.4, pits=0.35),
        hat_iron=G.steel('karsk_kettle', color='#8b8e91', rust=0.4, blood=0.05, grime=0.6, seed=83, dents=0.8, dirt=0.3, edge=1.4, pits=0.25),
        hat_paint=G.paint_over_steel('karsk_kettle_paint', paint='#52626d', steel_color='#74777a', chip=0.5, blood=0.12, seed=85),
        brass=G.brass('karsk_brass', color='#7a6236', tarnish=1.0, seed=92, film=0.8),
        heater=G.paint_over_steel('karsk_shield', paint='#56646d', steel_color='#72757a', chip=0.36, blood=0.4, seed=86),
        scraped=G.steel('karsk_bare', color='#707376', rough=0.55, rust=0.5, blood=0.0, grime=0.5, scratch=1.6, seed=87, edge=0.6, dirt=0.4, pits=0.2),
        rim=G.steel('karsk_rim', color='#6f7275', rust=0.5, blood=0.2, seed=93, edge=1.2, dirt=0.4),
        strapping=G.steel('karsk_strapping', color='#55585b', rust=0.55, blood=0.2, seed=94, edge=1.2, dirt=0.45),
        knee=G.steel('karsk_knee', color='#606366', rust=0.6, blood=0.05, grime=0.7, seed=97, edge=1.1, dirt=0.5, pits=0.4),
        shoes=G.leather('karsk_marching', color='#3d2d20', mud=2.4, seed=79, crackle=0.1),
        hide=G.leather('karsk_hide', color='#4a3a2a', scuff_c='#77644a', mud=1.0, seed=95),
    )
    for nd in mt['mail'].node_tree.nodes:   # the rings a little shallower: this mail faces the light, and glittered
        if nd.type == 'BUMP':
            nd.inputs['Strength'].default_value = 0.45
    return mt


# ------------------------------------------------------------------------------------------------ hands
def fist_on(W, side, plated=False, bend=0.85):
    """A hand closed on nothing, its hollow centred on fr.fist() and lying along fr.grip: the wrist bends, as a hand's
    does, where the forearm is not square to what the hand would hold. plated: in a gauntlet, its cuff on the forearm."""
    fr = W.fr
    sh, el, wr = W.arm(side)
    hd = (wr - el).normalized()
    g = Vector([float(c) for c in fr.grip[side]]).normalized()
    p = Vector([float(c) for c in fr._palm(side, np.array(hd, np.float32))])
    z = (hd - g * hd.dot(g) * bend).normalized()
    s = W.hs
    th = 1.0 if side == 'r' else -1.0
    y = -(p - z * p.dot(z)).normalized()
    x = y.cross(z)
    c = Vector([float(q) for q in fr.fist(side)])
    at = c - (y * -0.027 + z * 0.074) * s   # the hollow of FM.fist
    out = [PD.group(FM.fist(s, th, 0.026 if plated else 0.024), blend=0.004, **FM.hand_frame(at, z, x, p))]
    out.append(PD.group([PD.ball((0.0, -0.022 * s, 0.066 * s), (0.074 * s, 0.044 * s, 0.05 * s)),
                         limb([(0.036 * s * th, -0.004 * s, 0.024 * s), (0.047 * s * th, -0.03 * s, 0.05 * s), (0.034 * s * th, -0.054 * s, 0.08 * s)], [0.036 * s, 0.032 * s, 0.026 * s], blend=0.004)],
                        blend=0.004, **FM.hand_frame(at, z, x, p)))
    a3 = W.f['arm'][3]
    out.append(limb([wr - hd * 0.05, wr.lerp(at, 0.5), at + z * 0.02 * s], [2 * a3 + 0.004, 2 * a3 + 0.002, (0.066 * s,) * 3], blend=0.01))
    if plated:
        pl = [PD.ball((0.0, 0.026 * s, 0.045 * s), (0.094 * s, 0.026 * s, 0.08 * s), blend=0.002),
              limb([(-0.044 * s, 0.024 * s, 0.084 * s), (0.0, 0.03 * s, 0.09 * s), (0.044 * s, 0.024 * s, 0.084 * s)], 0.021 * s, blend=0.002),
              FM.ring(0.004 * s, 0.043 * s, 0.037 * s, 0.018, 0.01, blend=0.002)]
        for k in range(4):
            q = (-0.0325 + 0.0215 * k) * s * th
            for yy, zz in ((-0.004, 0.106), (-0.024, 0.113), (-0.042, 0.102)):
                pl.append(PD.ball((q, yy * s, zz * s), (0.025 * s, 0.017 * s, 0.015 * s), blend=0.0015))
        out.append(PD.group(pl, blend=0.002, **FM.hand_frame(at, z, x, p)))
        out.append(PD.group([FM.tube([(-0.1 * s, 0.064 * s, 0.06 * s), (-0.055 * s, 0.054 * s, 0.05 * s), (-0.004 * s, 0.045 * s, 0.04 * s)], 0.016),
                             FM.ring(-0.102 * s, 0.065 * s, 0.061 * s, 0.013, 0.013, blend=0.002), FM.ring(-0.05 * s, 0.054 * s, 0.05 * s, 0.009, 0.01, blend=0.002)], blend=0.003, **FM.seat(wr, hd)))
    return out


# ------------------------------------------------------------------------------------------------ on the head
COIF_FACE = ((0.0, -0.132), (0.03, -0.124), (0.054, -0.1), (0.066, -0.05), (0.066, -0.004), (0.055, 0.022), (0.03, 0.034), (0.0, 0.037))


def coif(s, thick=0.009, neck_to=-0.25, quilted=False, seed=0):
    """A coif worn up, in head space times s: close over the skull and the jaw and down the neck, open round the face
    from the brow to the chin, its edge rolled and bound. quilted: in channels front to back, else hanging as mail does."""
    rnd = random.Random(seed)

    def S(p):
        return tuple(x * s for x in p)
    c, r = KK.COIF_C, KK.COIF_R
    (na, nb, nr) = KK.COIF_NECK

    def mass(g, low):
        return [PD.ball(S(c), tuple(2 * (x + g) * s for x in r)),
                limb([S(na), S((0.0, 0.028, (na[2] + low) / 2)), S((0.0, 0.026, low))], 2 * (nr + g) * s, blend=0.04 * s)]
    sh = mass(thick, neck_to)
    if quilted:
        for k in range(-4, 5):              # stuffed channels over the skull and down the nape
            t = k * 0.3
            pts = [(1.02 * (r[0] + thick) * math.sin(t) * math.cos(q), c[1] - (r[1] + thick) * math.cos(q) * (0.6 + 0.4 * math.cos(t)), c[2] + (r[2] + thick) * math.sin(q) * math.cos(t))
                   for q in (0.5, 1.1, 1.7, 2.4, 3.0, 3.6)]
            sh.append(limb([S(p) for p in pts], 0.018 * s, blend=0.006))
    for sd in (-1.0, 1.0):                  # folds round the jaw and the neck, where it bunches on the mantle
        for k in range(5):
            a = math.radians(-58.0 + 34.0 * k + rnd.uniform(-6, 6))
            q = nr + thick
            pts = [S((sd * q * math.cos(a), 0.028 + q * math.sin(a), z)) for z in (-0.09, -0.15, -0.2, neck_to)]
            sh.append(limb(pts, [0.01 * s, 0.02 * s, 0.024 * s, 0.02 * s], blend=0.01))
    half = list(COIF_FACE)
    poly = [(x * s, z * s) for x, z in half] + [(-x * s, z * s) for x, z in reversed(half[1:-1])]
    sh = [PD.group(sh, blend=0.012), PD.cut(PD.group(mass(0.0, neck_to - 0.08), blend=0.03), blend=0.002),
          PD.cut(PD.slab(poly, 0.17 * s, on='xz', at=S((0.0, -0.13, 0.0))), blend=0.003),
          PD.cut(PD.slab(BIG, 0.3 * s, on='xy', at=S((0.0, 0.0, 0.008 + 0.15)), turn=(-FB.HAT_TILT, 0.0, 0.0)), blend=0.002)]      # nothing under the hat to show through
    edge = []
    for x, z in half:                       # the bound edge round the face, laid on the coif itself
        x, z = x * 1.07, z * 1.03 - 0.001
        dz = (z - c[2]) / (r[2] + thick)
        q = max(0.0, 1.0 - dz * dz - (x / (r[0] + thick)) ** 2)
        edge.append((x, c[1] - (r[1] + thick) * math.sqrt(q) + (0.012 if z < -0.1 else 0.0), z))
    loop = [S(p) for p in edge] + [S((-x, y, z)) for x, y, z in reversed(edge[1:-1])]
    sh.append(limb(loop + [loop[0]], 0.0125 * s, blend=0.003))
    return PD.group(sh, blend=0.003)


def kettle_hat(kind=1):
    """The Crown's kettle hat in its own frame (FB.hat_on seats it): kind 1 the strapped one the road's deserters keep,
    kind 2 raised in one piece, a comb along its crown, the brim riveted on in halves. Returns (iron, rivets)."""
    if kind == 1:
        return FB.kettle_hat(brim=0.06, drop=0.026)
    rx, ry, rz = FB.HELM_R[0] + 0.006, FB.HELM_R[1] + 0.006, FB.HELM_R[2] + 0.016
    zr, brim, drop = FB.HAT_RIM, 0.062, 0.03

    def cone(z, t):
        return limb([(0, 0, zr - drop + z), (0, 0, zr + 0.004 + z)], [(2 * (rx + brim), 2 * (ry + brim), t), (2 * (rx - 0.002), 2 * (ry - 0.002), t)])
    edge = [((rx + brim) * math.cos(TAU * k / 24), (ry + brim) * math.sin(TAU * k / 24), zr - drop + 0.005 * math.sin(TAU * k / 12 + 2.2)) for k in range(24)]
    iron = [PD.group([cone(0.0, 0.007), PD.cut(cone(-0.0075, 0.007), blend=0.001), PD.cut(PD.slab(BIG, 0.2, on='xy', at=(0, 0, zr - drop - 0.1055)), blend=0.001)], blend=0.001),
            PD.group([PD.ball((0, 0, 0), (2 * rx, 2 * ry, 2 * rz)), PD.cut(PD.slab(BIG, 0.3, on='xy', at=(0, 0, zr - 0.152)), blend=0.001)], blend=0.001)]
    iron = [PD.group([PD.group(iron, blend=0.007), PD.cut(PD.ball((0, 0, -0.004), (2 * rx - 0.028, 2 * ry - 0.028, 2 * rz - 0.036)), blend=0.001)], blend=0.001)]
    comb = [(0.0, -(ry + 0.001) * math.cos(t), (rz + 0.002) * math.sin(t)) for t in [math.pi * (0.06 + 0.88 * k / 10) for k in range(11)]]
    iron += [limb(edge + [edge[0]], 0.0105, blend=0.002),
             limb(comb, [0.006, 0.009, 0.012, 0.014, 0.015, 0.016, 0.015, 0.014, 0.012, 0.009, 0.006], blend=0.01),
             PD.raise_(PD.ball((0.052, -0.055, 0.058), 0.055), by=-0.006, blend=0.03),
             PD.raise_(PD.ball((-0.066, 0.02, 0.055), 0.045), by=-0.0055, blend=0.026),
             PD.raise_(PD.ball((-0.11, -0.09, zr - drop), 0.1), by=-0.0018, rough=0.05, blend=0.03),
             PD.raise_(limb([(-0.03, -0.1, 0.03), (-0.055, -0.06, 0.085)], [(0.005, 0.02, 0.005)] * 2), by=-0.003, blend=0.004)]
    band = [((rx + 0.003) * math.cos(TAU * k / 18), (ry + 0.003) * math.sin(TAU * k / 18), zr + 0.011) for k in range(18)]
    iron.append(limb(band + [band[0]], (0.008, 0.008, 0.018), blend=0.001))
    for sd in (-1.0, 1.0):                  # where the brim's two halves overlap
        iron.append(limb([(sd * (rx + 0.004), -0.006, zr + 0.001), (sd * (rx + brim * 0.94), -0.006, zr - drop + 0.005)], (0.012, 0.034, 0.009), blend=0.001))
    riv = [((rx + 0.0075) * math.cos(TAU * (k + 0.5) / 18), (ry + 0.0075) * math.sin(TAU * (k + 0.5) / 18), zr + 0.011) for k in range(18)]
    riv += [((rx + brim * 0.82) * math.cos(TAU * k / 16), (ry + brim * 0.82) * math.sin(TAU * k / 16), zr - drop * 0.76 + 0.005) for k in range(16)]
    return iron, FM.rivets(riv, 0.0084)


# ------------------------------------------------------------------------------------------------ over the shoulders
def along(on, path, lift=0.0):
    """Points on a mantle: (angle, height) pairs through its sampler."""
    return [on(a, z, lift)[0] for a, z in path]


def mantle(W, z_hem=1.4, clear=0.036, padded=False, seed=0, n=60, side_lift=0.0, dag=0.0, **kw):
    """The coif's mantle: a short closed cape over the shoulders, in mail to a zigzag hem, or in heavy padded wool: slow
    folds out from the neck, rows of stitching sunk round it, a bound hem gone uneven. side_lift: how much higher it is
    cut over the arms; dag: how deep its hem is cut in tongues (m). Returns (cloth, sampler)."""
    hf = W.hf
    q = 0.1 * W.fr.head_scale + 0.012
    rnd = random.Random(seed)
    ph = rnd.uniform(0.0, TAU)

    def hem(a):
        c, t = math.cos(math.radians(a)), math.radians(a)
        return (side_lift * c * c + dag * (0.5 + 0.5 * math.sin(t * 7.0 + ph)) + 0.4 * dag * math.sin(t * 3.0 + 2 * ph)) * hf
    if padded:
        opt = dict(rows=9, thick=0.026, fold=0.015, fold0=0.2, per=7.0, over=2.2, blend=0.016, flare=0.014, tatter=0.0)
    else:
        opt = dict(rows=8, thick=0.013, fold=0.007, fold0=0.15, per=5.0, over=1.9, blend=0.01, flare=0.012, jag=0.011, tatter=0.05)
    opt.update(kw)
    sh, on = W.hang([360.0 * k / n for k in range(n)], 1.57 * hf, z_hem * hf, clear, 'upper', closed=True, collar=(q, 0.55), seed=seed, hem=hem, group=False, **opt)

    def ring(up, lift, m=56):               # a line round it, `up` (0 the hem, 1 the neck) of the way
        P = []
        for k in range(m):
            a = 360.0 * k / m
            z = lerp(z_hem * hf + hem(a) + 0.004, 1.55 * hf, up)
            P.append(Vector([float(c) for c in W.fr.to_upper(np.array([tuple(on(a, z, lift)[0])], np.float32))[0]]))
        return P + [P[0]]
    if padded:
        for up in (0.32, 0.58):
            sh.append(PD.raise_(limb(ring(up, 0.002), 0.008), by=-0.0028, blend=0.008))
        sh.append(PD.raise_(PD.ball((0, 0, 1.45 * hf), (0.8, 0.7, 0.5)), by=0.003, rough=0.045, blend=0.05))
        sh.append(limb(ring(0.0, -0.45 * opt['thick']), (0.0205, 0.0205, 0.022), blend=0.003))
    return [PD.group(sh, blend=0.004, **W.seat('upper'))], on


# ------------------------------------------------------------------------------------------------ plate on the arms
def plate_arm(W, side, size=1.0, hand=True, haute=False, seed=0):
    """Plate laid on a posed arm: a pauldron of three lames over the shoulder, a rerebrace, a couter with its wing, a
    vambrace strapped shut, a gauntlet closed on nothing. Returns (plates, straps, rivet points in the figure)."""
    s = 1.0 if side == 'l' else -1.0
    f, sh, el, wr = W.f, *W.arm(side)
    a = f['arm']
    u, w = el - sh, wr - el
    L, Lf = u.length, w.length
    ud, wd = u.normalized(), w.normalized()
    q = (f['deltoid'] + 0.056) / 0.125 * size
    up = (-ud * 0.55 + Vector((s * 0.22, -0.1, 0.85))).normalized()
    P = sh + Vector((s * 0.014, -0.006, 0.024))
    plates, straps, riv = [], [], []
    lam = []
    for k in reversed(range(3)):            # the lames, lowest first, each under the next
        z, r = (-0.05 - 0.043 * k) * q, (0.129 - 0.007 * k) * q
        lam.append(PD.group([FM.ring(z, r, r, 0.06 * q, 0.013), FM.ring(z - 0.024 * q, r + 0.0035, r + 0.0035, 0.01, 0.014, blend=0.002)], blend=0.0015))
    dome = [PD.group([PD.ball((0, 0, 0), (0.256 * q, 0.268 * q, 0.18 * q)),
                      PD.ball((-s * 0.05 * q, -0.084 * q, -0.01 * q), (0.17 * q, 0.13 * q, 0.16 * q), blend=0.03),       # the wing over the breast
                      PD.ball((-s * 0.05 * q, 0.084 * q, -0.01 * q), (0.17 * q, 0.13 * q, 0.16 * q), blend=0.03),        # and the one behind
                      PD.cut(PD.slab(BIG, 0.3, on='xy', at=(0, 0, -0.172 * q)), blend=0.002)], blend=0.003),
            FM.ring(-0.018 * q, 0.134 * q, 0.137 * q, 0.014, 0.015, blend=0.003),
            limb([(0, -0.137 * q, 0.012 * q), (0, -0.084 * q, 0.076 * q), (0, 0.0, 0.096 * q), (0, 0.094 * q, 0.07 * q)], 0.014, blend=0.013),
            limb([(s * 0.07 * q, -0.112 * q, 0.012 * q), (s * 0.066 * q, -0.066 * q, 0.062 * q), (s * 0.06 * q, 0.0, 0.082 * q), (s * 0.066 * q, 0.07 * q, 0.056 * q)], 0.009, blend=0.01)]
    if haute:                               # a guard standing up against a blow at the neck
        dome.append(limb([(-s * 0.06 * q, -0.1 * q, 0.056 * q), (-s * 0.088 * q, -0.038 * q, 0.1 * q), (-s * 0.09 * q, 0.03 * q, 0.104 * q), (-s * 0.064 * q, 0.09 * q, 0.066 * q)],
                         (0.014, 0.03, 0.058), blend=0.006))
    dome += [PD.raise_(PD.ball((s * 0.03 * q, -0.1 * q, 0.056 * q), 0.06 * q), by=-0.007, blend=0.035),
             PD.raise_(PD.ball((-s * 0.05 * q, -0.06 * q, 0.07 * q), 0.05 * q), by=-0.0045, blend=0.022),
             PD.raise_(limb([(-s * 0.03 * q, -0.115 * q, 0.05 * q), (s * 0.03 * q, -0.115 * q, 0.045 * q), (s * 0.08 * q, -0.1 * q, 0.03 * q)], [(0.003, 0.02, 0.003), (0.007, 0.02, 0.007), (0.003, 0.02, 0.003)]), by=-0.002, blend=0.004)]
    seat = FM.seat(P, up)
    plates.append(PD.group(lam + dome, blend=0.0015, **seat))
    F = A.frame(up)
    for z, r, angs in ((0.004, 0.139, (-150, -112, -68, -30)), (-0.062, 0.137, (-128, -52)), (-0.105, 0.13, (-128, -52))):
        for ang in angs:
            t = math.radians(ang)
            riv.append(P + (F @ Vector((r * q * math.cos(t), r * q * math.sin(t), z * q)).to_4d()).to_3d())
    r0, r1 = a[0] + 0.021, a[1] + 0.027
    plates.append(PD.group([FM.tube([(L * 0.44, r0, r0), (L * 0.7, (r0 + r1) / 2 - 0.001, (r0 + r1) / 2 - 0.001), (L - 0.045, r1, r1)], 0.018),
                            FM.ring(L - 0.046, r1 + 0.003, r1 + 0.003, 0.012, 0.012, blend=0.002),
                            FM.ring(L * 0.62, r0 + 0.001, r0 + 0.001, 0.008, 0.01, blend=0.002)], **FM.seat(sh, u)))
    ce = a[1] + 0.031                       # the couter: a cop with a wing over the crook
    bis = (ud - wd).normalized()
    side_ = ud.cross(wd)
    side_ = (side_ * (1.0 if side_.y < 0 else -1.0)).normalized() if side_.length > 1e-3 else Vector((0, -1, 0))
    plates.append(PD.group([PD.ball((0, 0, 0), 2 * ce + 0.01), PD.ball((0, 0, ce * 0.72), (0.058, 0.058, 0.052), blend=0.014),
                            FM.ring(0.0, ce + 0.006, ce + 0.006, 0.013, 0.013, blend=0.003), FM.ring(ce * 0.5, ce * 0.9, ce * 0.9, 0.008, 0.01, blend=0.004)], blend=0.003, **FM.seat(el, bis)))
    fan = el + side_ * (ce + 0.004) - bis * 0.012
    plates.append(PD.group([PD.ball((0, 0, 0), (0.108, 0.122, 0.022)), PD.cut(PD.ball((0, 0, 0.018), (0.07, 0.08, 0.02)), blend=0.004), PD.ball((0, 0, 0.004), (0.03, 0.03, 0.022), blend=0.004)],
                           blend=0.003, **FM.seat(fan, side_)))
    riv.append(fan + side_ * 0.016)
    v0, v1 = a[2] + 0.026, a[3] + 0.026
    plates.append(PD.group([FM.tube([(0.045, v0, v0), (Lf * 0.42, v0 - 0.002, v0 - 0.002), (Lf - 0.03, v1, v1)], 0.018),
                            FM.ring(0.047, v0 + 0.003, v0 + 0.003, 0.013, 0.013, blend=0.002), FM.ring(Lf - 0.05, v1 + 0.003, v1 + 0.003, 0.012, 0.012, blend=0.002),
                            limb([(0, -v0 - 0.001, 0.06), (0, -v1 - 0.002, Lf - 0.06)], 0.011, blend=0.01),
                            PD.raise_(PD.ball((0.02, -v0, Lf * 0.4), 0.05), by=-0.006, blend=0.03)], **FM.seat(el, w)))
    for t in (0.36, 0.68):
        e = lerp(v0, v1, t) + 0.0045
        straps.append(PD.group([FM.ring(Lf * t, e, e, 0.022, 0.009, n=16), PD.ball((0.0, -e - 0.004, Lf * t), (0.02, 0.012, 0.024), blend=0.002)], blend=0.0015, **FM.seat(el, w)))
    if hand:
        plates += fist_on(W, side, True)
    return plates, straps, riv


def mail_sleeve(W, side, grow=0.012, end=0.9):
    """A mail sleeve down a posed arm, sagging in rings at the crook."""
    sh, el, wr = W.arm(side)
    a = [x + grow for x in W.f['arm']]
    out = [limb([sh, sh.lerp(el, 0.5), el], [2 * a[0] + 0.02, 2 * a[0], 2 * a[1] + 0.008]), limb([el, el.lerp(wr, 0.5), el.lerp(wr, end)], [2 * a[1] + 0.008, 2 * a[2], 2 * a[3] + 0.006]),
           PD.ball(tuple(sh), 2 * (W.f['deltoid'] + grow), blend=0.02)]
    for o, d, r0, r1 in ((sh, el - sh, a[0], a[1]), (el, wr - el, a[2], a[3])):
        L = d.length
        out.append(PD.group([FM.ring(L * t, lerp(r0, r1, t) + 0.002, lerp(r0, r1, t) + 0.002, 0.018, 0.012, n=14, wave=lambda q, h=h: 0.006 * math.sin(math.radians(q + h))) for t, h in ((0.3, 20), (0.5, 130), (0.72, 250), (0.88, 60))],
                            blend=0.008, **FM.seat(o, d)))
    return out


def knee_cop(W, side, size=1.0):
    """An iron knee strapped over the breeches: a cop, a lame above and below it, a wing at its outer side. Returns
    (plates, straps, rivet points)."""
    s = 1.0 if side == 'l' else -1.0
    hp, kn, an = (W.J[k + side] for k in ('hp_', 'kn_', 'an_'))
    r = (W.f['leg'][2] + 0.032) * size
    d = (an - hp)
    seat = FM.seat(kn, d)
    a0, a1 = -170.0, -10.0
    o = -s                                  # (a limb that hangs has its local X turned about: the outer side is -s)
    pl = PD.group([PD.group([FM.ring(z, r - 0.002, r + 0.008, h, 0.012, a0, a1, wave=lambda a, w=w: w * math.exp(-((a + 90) / 32.0) ** 2)), FM.ring(z + q * h * 0.44, r - 0.001, r + 0.009, 0.007, 0.012, a0, a1, blend=0.003, wave=lambda a, w=w: w * math.exp(-((a + 90) / 32.0) ** 2))], blend=0.0015)
                   for z, q, h, w in ((-0.07, -1.0, 0.05, 0.0), (0.076, 1.0, 0.06, 0.018))]
                  + [PD.group([PD.ball((0, -0.006, 0), (2 * r + 0.012, 2 * r + 0.034, 0.15)), PD.cut(PD.slab(BIG, 0.4, on='xz', at=(0, 0.2 + r * 0.2, 0)), blend=0.002)], blend=0.002),
                     limb([(0, -r - 0.01, -0.05), (0, -r - 0.028, 0.0), (0, -r - 0.01, 0.05)], (0.014, 0.02, 0.02), blend=0.018),
                     PD.ball((o * (r + 0.004), -0.01, 0.0), (0.02, 0.1, 0.108), blend=0.004), PD.ball((o * (r + 0.012), -0.01, 0.0), (0.014, 0.034, 0.036), blend=0.003),
                     PD.raise_(PD.ball((-o * 0.03, -r - 0.02, -0.025), 0.05), by=-0.007, blend=0.026)], blend=0.0015, **seat)
    st = PD.group([FM.ring(z, r + 0.002, r + 0.006, 0.024, 0.01, -14.0, 194.0, n=14) for z in (-0.07, 0.076)], blend=0.002, **seat)
    F = A.frame(d)
    riv = [kn + (F @ Vector((x, y, z)).to_4d()).to_3d() for x, y, z in ((o * (r + 0.02), -0.01, 0.0), (r * 0.8, -r * 0.7, -0.07), (-r * 0.8, -r * 0.7, -0.07), (r * 0.8, -r * 0.7, 0.08), (-r * 0.8, -r * 0.7, 0.08))]
    return pl, st, riv


def shin(W, side, t0=0.16, t1=0.86):
    """An iron plate over a shin, keeled, strapped round the calf twice. Returns (plate, straps, rivet points)."""
    lg = W.f['leg']
    kn, an = W.J['kn_' + side], W.J['an_' + side]
    d = an - kn
    L = d.length
    r = [lg[2] + 0.03, lg[3] + 0.026, lg[4] + 0.032]
    seat = FM.seat(kn, d)
    a0, a1 = -176.0, -4.0
    m = 9
    bands = []
    for k in range(m):                      # one sheet, from bands melted together
        t = k / (m - 1)
        z = L * lerp(t0, t1, t)
        e = float(np.interp(z / L, (t0, 0.4, t1), r))
        bands.append(FM.ring(z, e, e + 0.004, L * (t1 - t0) / (m - 1) * 1.7, 0.011, a0, a1, n=12))
    z0, z1 = L * t0, L * t1
    pl = PD.group([PD.group(bands, blend=0.008), limb([(0, -r[0] - 0.006, z0), (0, -r[1] - 0.012, L * 0.42), (0, -r[2] - 0.006, z1)], 0.013, blend=0.012),
                   FM.ring(z0 - 0.008, r[0] + 0.003, r[0] + 0.007, 0.014, 0.014, a0, a1, blend=0.002), FM.ring(z1 + 0.008, r[2] + 0.003, r[2] + 0.007, 0.014, 0.014, a0, a1, blend=0.002),
                   PD.raise_(PD.ball((0.03, -r[1], L * 0.5), 0.06), by=-0.006, blend=0.03)], blend=0.002, **seat)
    st, riv = [], []
    F = A.frame(d)
    for t in (0.3, 0.68):
        e = float(np.interp(t, (t0, 0.4, t1), r)) + 0.0065
        st.append(FM.ring(L * t, e, e + 0.004, 0.024, 0.009, n=18))
        for ang in (-150.0, -30.0):
            q = math.radians(ang)
            riv.append(kn + (F @ Vector(((e + 0.004) * math.cos(q), (e + 0.008) * math.sin(q), L * t)).to_4d()).to_3d())
    return pl, PD.group(st, blend=0.002, **seat), riv


# ------------------------------------------------------------------------------------------------ the tall heater
CROWN = [(-0.78, -0.76), (0.0, -0.84), (0.78, -0.76), (0.92, 0.84), (0.66, 0.3), (0.44, -0.02), (0.22, 0.4), (0.02, 1.04), (-0.2, 0.38), (-0.44, -0.04), (-0.66, 0.28), (-0.94, 0.8)]


def ragged_crown(cx, cz, a, b, seed=0, jitter=0.07, sub=3):
    """The Crown's device (a band under three points) as an outline scraped by hand: its edge wandering."""
    rnd = random.Random(seed)
    out = []
    n = len(CROWN)
    for i in range(n):
        p, q = CROWN[i], CROWN[(i + 1) % n]
        for k in range(sub):
            t = k / sub
            out.append((cx + a * (lerp(p[0], q[0], t) + rnd.uniform(-jitter, jitter)), cz + b * (lerp(p[1], q[1], t) + rnd.uniform(-jitter, jitter))))
    return out


def bent(w, h, curve, thick, y0=0.0, n=17):
    """A sheet w by h bent round X as the shield is (its face toward -Y, y0 before the curve)."""
    pw = w / n
    out = []
    for i in range(n):
        x = -w / 2 + pw * (i + 0.5)
        out.append(PD.slab([(-pw * 0.62, -h / 2), (pw * 0.62, -h / 2), (pw * 0.62, h / 2), (-pw * 0.62, h / 2)], thick, on='xz', at=(x, curve * x * x - y0, 0.0),
                           turn=(0.0, 0.0, math.degrees(math.atan(2 * curve * x)))))
    return out


def heater(w=0.62, h=1.06, curve=0.9, kind=1):
    """The Karsk heater in its own frame (face -Y, centred, point down): one tall sheet of iron-faced board painted in
    the livery, keeled down the middle, two straps riveted across it, a thick rim; the device scraped off. kind 2: its
    lower corner broken and a hide patch nailed over the split. Returns a dict of shape lists."""
    zd, a, b = 0.13 * h, 0.225 * w, 0.17 * w

    def on(x, z, lift=0.0):
        return (x, curve * x * x - 0.012 - lift, z)
    outline = [(-x, z) for x, _, z in FM.heater_outline(w, h, curve, 0.0)][:-1]
    crown = ragged_crown(0.0, zd, a, b, seed=4 if kind == 1 else 9, jitter=0.045)
    face = [PD.group(bent(w * 1.06, h * 1.1, curve, 0.024), blend=0.004), PD.keep(PD.slab(outline, 0.7, on='xz'), blend=0.002),
            limb([on(0, z, -0.005) for z in (0.5 * h, 0.2 * h, -0.1 * h, -0.46 * h)], (0.03, 0.016, 0.03), blend=0.02),       # the keel
            PD.raise_(PD.slab(crown, 0.3, on='xz'), by=-0.0035, blend=0.0015)]
    scars = ((-0.24, 0.44, -0.12, 0.35, 6), (0.12, 0.29, 0.25, 0.22, 7), (-0.26, 0.05, -0.15, -0.05, 6), (0.13, -0.02, 0.24, 0.03, 5), (0.15, -0.16, 0.08, -0.3, 6))
    for x0, z0, x1, z1, dp in scars:
        if kind == 2:
            x0, x1 = -x0 * 0.94, -x1 * 0.94
        xm, zm = (x0 + x1) / 2, (z0 + z1) / 2 + 0.012
        face.append(PD.raise_(limb([on(x0, z0), on(xm, zm), on(x1, z1)], [(0.004, 0.03, 0.004), (0.013, 0.03, 0.013), (0.005, 0.03, 0.005)]), by=-dp / 3200.0, blend=0.009))
    for x, z, d in ((0.17, 0.3, 0.16), (-0.18, -0.1, 0.2), (0.12, -0.24, 0.15), (-0.2, 0.36, 0.13)):
        face.append(PD.raise_(PD.ball(on(x, z), d), by=-0.006, rough=0.06, blend=0.05))
    k = 1.0 if kind == 1 else -1.0
    hacks = [PD.cut(limb([(k * 0.23, 0.045, 0.57), (k * 0.19, 0.03, 0.455)], [(0.05, 0.14, 0.05), (0.004, 0.14, 0.004)])),
             PD.cut(limb([(-k * 0.35, 0.09, 0.13), (-k * 0.265, 0.06, 0.1)], [(0.05, 0.14, 0.05), (0.004, 0.14, 0.004)]))]
    face += hacks
    scrape = [PD.group(bent(2.3 * a, 2.4 * b, curve, 0.006, 0.0085, n=9), at=(0, 0, zd), blend=0.006), limb([on(0, zd - 1.2 * b, -0.0065), on(0, zd + 1.2 * b, -0.0065)], (0.03, 0.016, 0.03), blend=0.02), PD.keep(PD.slab(crown, 0.3, on='xz'), blend=0.001)]
    iron, nails = [], []
    for z in (0.345 * h, -0.11 * h):        # the straps across it
        half = A._heater_half(0.5 - z / h, w) - 0.012
        xs = [half * (-1 + 2 * i / 8) for i in range(9)]
        iron.append(limb([on(x, z, 0.002) for x in xs], (0.02, 0.011, 0.042)))
        for x in xs[::1]:
            if abs(x) > 0.02:
                nails.append(on(x * 0.96, z, 0.0105))
        for e in (-1.0, 1.0):
            iron.append(limb([on(x, z + e * 0.02, 0.003) for x in xs], (0.016, 0.01, 0.007), blend=0.001))
    loop = FM.heater_outline(w, h, curve, 0.004)
    rim = [limb([(x, y - 0.002, z) for x, y, z in loop], (0.034, 0.036, 0.034)), PD.raise_(PD.ball((-0.29, 0.07, 0.06), 0.1), by=-0.007, blend=0.03),
           PD.raise_(PD.ball((k * 0.12, 0.0, 0.53), 0.12), by=-0.008, blend=0.04), PD.raise_(PD.ball((k * 0.2, 0.03, -0.3), 0.09), by=-0.007, blend=0.03)]
    for x, y, z in ((k * 0.225, 0.045, 0.54), (-k * 0.3, 0.08, 0.115)):      # and notched where it was hit
        rim.append(PD.cut(limb([(x - 0.012, y - 0.04, z + 0.03), (x + 0.004, y + 0.0, z - 0.012)], [(0.02, 0.05, 0.03), (0.004, 0.03, 0.004)]), blend=0.003))
    nails += [(x * 0.99, y - 0.019, z) for x, y, z in FM.heater_outline(w, h, curve, 0.007)[1::3]]
    out = dict(face=face, scrape=scrape, iron=iron, rim=rim, nails=None)
    if kind == 2:                           # a square of hide nailed over a split
        q = [(-0.2, -0.33), (-0.05, -0.36), (-0.025, -0.2), (-0.09, -0.175), (-0.215, -0.2)]
        out['hide'] = [PD.group(bent(0.4, 0.3, curve, 0.012, 0.013, n=9), at=(0, 0, -0.26), blend=0.004), PD.keep(PD.slab(q, 0.4, on='xz', corner=0.012), blend=0.002),
                       PD.raise_(PD.ball(on(-0.12, -0.26), 0.26), by=0.002, rough=0.03, blend=0.02), PD.raise_(limb([on(-0.19, -0.23), on(-0.12, -0.27), on(-0.06, -0.29)], [(0.012, 0.04, 0.012)] * 3), by=-0.004, blend=0.012)]
        for i in range(len(q)):
            for t in (0.12, 0.5, 0.88):
                x, z = lerp(q[i][0], q[(i + 1) % len(q)][0], t), lerp(q[i][1], q[(i + 1) % len(q)][1], t)
                x, z = -0.12 + (x + 0.12) * 0.86, -0.26 + (z + 0.26) * 0.86
                nails.append(on(x, z, 0.0095))
    out['nails'] = [FM.rivets(nails, 0.0145)]
    return out
