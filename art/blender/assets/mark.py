"""MARKS. The landmarks of the march map: the towns, Karsk Gate, ruins, a wayside shrine, barrows, old battlefields and a
watchtower. One figure per sprite, on the house stage (gb/rig.py), modelled in Claude 3D Builds from gb/forms_mark.py into
art/builds/mark.

  mark_town_1..3         a poor march town: a chapel and two cottages behind a scrap of palisade; a longhouse, a hut and a
                         well; a tower mill, a barn and a cottage
  mark_karsk_1           Karsk Gate, the capital's gatehouse: pale stone, two square towers, slate-blue cloth
  mark_ruin_1..2         a broken wall about an empty arch; the gable of a fallen chapel
  mark_shrine_1          a wayside cross on two steps: candle stubs, a scrap of oxblood cloth
  mark_barrow_1..2       a round barrow and a long one, their doorways framed in stone
  mark_battlefield_1..2  an old field: torn banners, a broken cart wheel, burial mounds, crows; a cairn and the shrouded dead
  mark_watchtower_1      a tall round tower, its crown corbelled out, a cold fire basket on it

A landmark is drawn in tiles, as the terrain is, and stands on the same anchor. The map shows it 40 to 60 pixels wide, so
its forms are few and stout: light walls and roofs, dark doors, one side in shade.

No weapon is modelled, nor a part or a stand-in for one. The battlefields are told in cloth, earth, wood and birds; every
pole ends in a ball, and every log and bar is cut off flat.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from gb import forms as FM
from gb import forms_mark as MK
from gb import forms_props as FP
from gb import forms_terrain as FT
from gb import grit as G
from gb import mat as M
from gb import pd as PD
from gb import terrain as T
from gb.forms_mark import V, at_

FAMILY = MK.FAMILY
TAU = 2.0 * math.pi

VARIANTS = {'mark_town_1': dict(kind='town', n=1), 'mark_town_2': dict(kind='town', n=2), 'mark_town_3': dict(kind='town', n=3),
            'mark_karsk_1': dict(kind='karsk', n=1),
            'mark_ruin_1': dict(kind='ruin', n=1), 'mark_ruin_2': dict(kind='ruin', n=2),
            'mark_shrine_1': dict(kind='shrine', n=1),
            'mark_barrow_1': dict(kind='barrow', n=1), 'mark_barrow_2': dict(kind='barrow', n=2),
            'mark_battlefield_1': dict(kind='battlefield', n=1), 'mark_battlefield_2': dict(kind='battlefield', n=2),
            'mark_watchtower_1': dict(kind='watchtower', n=1)}

SLATE = '#4f6785'       # Karsk's blue
OXBLOOD = '#6a1c15'


def cloth_(name, color, seed=9, mud=0.0, grime=0.8):
    return G.cloth(name, color=color, blood=0.0, mud=mud, grime=grime, seed=seed)


# ================================================================ towns
def _palisade(kit, key, r, pts, h=0.2, gone=()):
    """A run of palisade: round logs side by side, sawn off flat and weathered round, lashed to a rail."""
    lg, rl = [], []
    for i, (x, y) in enumerate(pts):
        if i in gone:
            continue
        hh = h * r.uniform(0.82, 1.1)
        lx, ly = r.gauss(0, 0.012), r.gauss(0, 0.012)
        d = r.uniform(0.042, 0.052)
        lg.append(PD.group([PD.limb([(x, y, -0.01), (x + lx * 0.5, y + ly * 0.5, hh * 0.5), (x + lx, y + ly, hh)], [d * 1.05, d, d * 0.95]),
                            PD.cut(PD.slab([(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)], 0.1, on='xy', at=(x + lx, y + ly, hh + 0.05), turn=(r.uniform(-6, 6), r.uniform(-6, 6), 0)), blend=0.006)], blend=0.002))
    for z in (0.32, 0.7):
        P = [(x, y - 0.032, h * z + r.uniform(-0.006, 0.006)) for x, y in pts]
        rl.append(PD.limb(P, 0.024))
    m = MK.grained('palisade', '#6d5d49', seed=23, stretch=(1, 1, 0.08), tone=0.35, grey=0.6, mud=1.0, mud_h=0.08)
    kit.add(key + '_logs', m, lg, blend=0.0, detail=0.0036, color='#6d5d49')
    kit.add(key + '_rail', MK.oak(), rl + [FT.ground()], blend=0.0, detail=0.0036)


def _well(kit, key, r, at):
    """A well: a ring of stones, two posts, a little roof of shakes, the bucket on its rope."""
    Mw = at_(*at, -20)
    st, co = MK.drum(r, lambda z: 0.112, 0.0, 0.1, ch=0.05, n=9, t=0.04, a0=-180, a1=180)
    kit.add(key + '_ring', MK.pale_stone('house_stone', '#8c867a', '#5f5b52', moss=0.2, seed=19), st, blend=0.0, M=Mw)
    kit.add(key + '_hole', MK.soot(), [FT.disc(0.076, 0.05, 0.088, 0.0)], detail=0.005, M=Mw)
    w = [PD.slab([(-0.014, -0.014), (0.014, -0.014), (0.014, 0.014), (-0.014, 0.014)], 0.27, on='xy', at=(s * 0.112, 0, 0.135), round=0.004) for s in (-1, 1)]
    w += [PD.limb([(-0.13, 0, 0.2), (0.13, 0, 0.2)], 0.026), PD.limb([(0.13, 0, 0.2), (0.15, 0, 0.2), (0.15, -0.02, 0.17)], 0.012)]
    kit.add(key + '_wood', MK.oak(), w, blend=0.0015, detail=0.0036, M=Mw)
    rf = MK.Roof(0.27, 0.13, 0.235, 0.085, over=0.03, ends=0.02, t=0.012)
    sh, bed = MK.shakes(r, rf, rows=2, w=0.05, gone=0.0)
    kit.add(key + '_shakes', MK.grained('shakes_6c655a', '#6c655a', seed=13, stretch=(1.0, 0.09, 0.09), scale=80.0, tone=0.42, edge=0.6, grey=0.5, moss=0.12, mud=0.0), sh, blend=0.0, detail=0.0036, M=Mw)
    kit.add(key + '_bed', MK.soot('mark_shade', '#16110d'), bed, detail=0.005, M=Mw)


def _mill(kit, key, r, at, face=-20.0, spin=33.0):
    """A tower mill: a battered round tower of stone, a cap of shakes, four lattice sails with canvas still on them."""
    H = 0.6
    Mm = at_(*at)

    def rad(z):
        return 0.185 - 0.055 * z / H
    dz, dh, da = 0.02, 0.17, -118.0

    def hole(a, b):
        return (da - 17, da + 17) if a < dh else None
    st, co = MK.drum(r, rad, 0.0, H, ch=0.066, n=11, hole=hole)
    kit.add(key + '_stone', MK.pale_stone('mill_stone', '#b0a998', '#7b7567', moss=0.12, seed=29), st, blend=0.0, M=Mm, color='#b0a998')
    kit.add(key + '_core', FT.earth('mark_core', color='#2b261f', seed=50), co, detail=0.006, M=Mm)
    dk = [PD.group([PD.slab([(-0.05, 0.0), (0.05, 0.0), (0.05, dh), (-0.05, dh)], 0.02, on='xz')], at=(math.cos(math.radians(da)) * 0.166, math.sin(math.radians(da)) * 0.166, 0), turn=(0, 0, da + 90)),
          PD.group([PD.slab([(-0.028, 0.0), (0.028, 0.0), (0.028, 0.07), (-0.028, 0.07)], 0.02, on='xz')], at=(math.cos(math.radians(-55)) * 0.146, math.sin(math.radians(-55)) * 0.146, 0.36), turn=(-5, 0, 35))]
    kit.add(key + '_dark', MK.soot(), dk, detail=0.005, M=Mm)
    sh, bed = MK.cone(r, 0.165, H - 0.01, 0.22, rows=4)
    kit.add(key + '_cap', MK.grained('shakes_5b5b5b', '#5b5b5b', seed=13, stretch=(0.3, 0.3, 0.09), scale=80.0, tone=0.42, edge=0.6, grey=0.5, grey_c='#8f8a80', moss=0.12, mud=0.0), sh, blend=0.0, detail=0.004, M=Mm)
    kit.add(key + '_bed', MK.soot('mark_shade', '#16110d'), bed, detail=0.006, M=Mm)
    q = math.radians(da)
    kit.add(key + '_sill', MK.pale_stone('mill_stone', '#b0a998', '#7b7567', moss=0.12, seed=29), [PD.group([MK.block(r, [(-0.08, -0.07), (0.08, -0.07), (0.08, 0.02), (-0.08, 0.02)], -0.01, 0.024, chips=2), MK.block(r, [(-0.08, -0.016), (0.08, -0.016), (0.08, 0.05), (-0.08, 0.05)], dh - 0.006, dh + 0.036, chips=2)], at=(math.cos(q) * 0.178, math.sin(q) * 0.178, 0), turn=(0, 0, da + 90), blend=0.0)], blend=0.0, M=Mm)
    # the sails, on a shaft out of the cap, in their own frame (facing -Y)
    R = 0.385
    wd, cv = [], []
    for k in range(4):
        q = dict(turn=(0, -(spin + 90 * k), 0))
        g = [PD.slab([(0.0, -0.013), (R, -0.010), (R, 0.010), (0.0, 0.013)], 0.026, on='xz', round=0.004, corner=0.002)]
        g += [PD.slab([(0.11, 0.076), (R - 0.004, 0.08), (R - 0.004, 0.093), (0.11, 0.089)], 0.014, on='xz', round=0.003, corner=0.001)]
        for j in range(7):
            x = 0.115 + (R - 0.13) * j / 6
            g.append(PD.slab([(x - 0.006, 0.0), (x + 0.006, 0.0), (x + 0.006, 0.092), (x - 0.006, 0.092)], 0.012, on='xz', round=0.002, corner=0.001))
        wd.append(PD.group(g, blend=0.0015, **q))
        x0, x1 = (0.12, 0.12, 0.22, 0.12)[k], (R - 0.01, R - 0.01, R - 0.03, R - 0.1)[k]
        n = 7
        c = []
        for j in range(n):
            z = 0.012 + 0.07 * j / (n - 1)
            e0, e1 = x0 + r.uniform(0, 0.025), x1 - r.uniform(0, 0.03)
            c.append(PD.limb([(e0, -0.012, z), ((e0 + e1) / 2, -0.011 - 0.005 * math.sin(j), z), (e1, -0.012, z)], [(0.03, 0.009, 0.022)] * 3, blend=0.005))
        cv.append(PD.group(c, blend=0.004, **q))
    hub = [PD.limb([(0, 0.18, 0), (0, -0.03, 0)], 0.05), PD.ball((0, -0.034, 0), (0.07, 0.04, 0.07), blend=0.004)]
    hx, hy = math.sin(math.radians(face)), -math.cos(math.radians(face))
    Ms = Matrix.Translation(V(at[0] + hx * 0.235, at[1] + hy * 0.235, H + 0.045)) @ Matrix.Rotation(math.radians(face), 4, 'Z') @ Matrix.Rotation(math.radians(-7), 4, 'X')
    kit.add(key + '_sails', MK.grained('mill_wood', '#6a5a45', seed=31, stretch=(0.5, 0.5, 0.5), tone=0.2, mud=0.0, grey=0.6), wd + hub, blend=0.0015, detail=0.0032, M=Ms, color='#6a5a45')
    kit.add(key + '_canvas', cloth_('mill_canvas', '#b8ae96', seed=8), cv, blend=0.004, detail=0.0036, M=Ms, color='#a2977d')


def town(n):
    r = random.Random(1100 + n)
    kit = MK.Kit()
    k = f'town_{n}'
    if n == 1:      # the chapel tall behind, two cottages before it, a scrap of palisade
        rf, C = MK.house(kit, k + '_chapel', r, (-0.27, 0.12), 62, L=0.6, W=0.34, h=0.34, rh=0.4, roof='shakes', end=-1, door=('end', 0.0), windows=[('end', 0.0, 0.36)], frame=False, daub_c='#b8b1a0', shake_c='#5b5b5b', rows=7, back=0.5)
        MK.house(kit, k + '_a', r, (0.27, 0.17), -26, L=0.54, W=0.36, end=1, door=('end', -0.03), windows=[('front', 0.13, 0.09)], chimney=('ridge', 0.12), bays=3)
        MK.house(kit, k + '_b', r, (0.15, -0.27), 52, L=0.38, W=0.32, h=0.2, rh=0.23, end=-1, door=('end', -0.03), windows=[('front', 0.02, 0.07)], bays=2, tiers=2, straw_c='#787060')
        # the bell gable standing on its front: a slab of wall with an arch through it, the bell hung there
        z, x = 0.34 + 0.4 * 0.62, -0.262
        zt = 0.34 + 0.4 + 0.17
        w = [PD.slab([(-0.092, z), (0.092, z), (0.092, zt), (0.0, zt + 0.085), (-0.092, zt)], 0.075, on='yz', at=(x, 0, 0), corner=0.004, round=0.009),
             PD.cut(PD.slab([(-0.045, zt - 0.135), (0.045, zt - 0.135), (0.045, zt - 0.03), (0.032, zt + 0.004), (0.0, zt + 0.018), (-0.032, zt + 0.004), (-0.045, zt - 0.03)], 0.3, on='yz', at=(x, 0, 0)), blend=0.002),
             PD.raise_(PD.ball((x, 0, zt), 1), by=0.003, rough=0.04, blend=0.02), PD.ball((x, 0, zt + 0.105), 0.042, blend=0.004)]
        for sg in (-1, 1):
            w.append(PD.slab([(sg * 0.004, zt + 0.102), (sg * 0.118, zt - 0.006), (sg * 0.106, zt - 0.022), (sg * 0.004, zt + 0.074)][::sg], 0.105, on='yz', at=(x, 0, 0), round=0.005, corner=0.002, blend=0.001))
        kit.add(k + '_cote', MK.pale_stone('chapel_stone', '#aaa393', '#777163', moss=0.15, seed=15), w, blend=0.002, detail=0.0036, M=C, color='#aaa393')
        kit.add(k + '_bell', G.brass('mark_bell', color='#8a7038', tarnish=0.6, mud=0.0, seed=5), [PD.limb([(x, 0, zt + 0.02), (x, 0, zt - 0.03), (x, 0, zt - 0.07), (x, 0, zt - 0.085)], [0.02, 0.04, 0.05, (0.066, 0.066, 0.014)]), PD.ball((x, 0, zt - 0.096), 0.018)], detail=0.003, M=C)
        _palisade(kit, k + '_pal', r, [(0.4 + 0.27 * t, -0.33 + 0.24 * t ** 1.5) for t in np.linspace(0, 1, 7)], h=0.2, gone=(4,))
        tufts = [(-0.56, -0.12, 0.9), (-0.3, -0.27, 0.8), (-0.1, -0.34, 0.8), (0.02, -0.52, 0.9), (0.3, -0.48, 0.8), (0.42, -0.4, 1.0), (0.64, -0.17, 0.9), (0.62, 0.12, 0.9), (-0.6, 0.12, 0.8), (-0.1, -0.44, 0.7), (0.54, -0.27, 0.8)]
        stones = [(-0.42, -0.3, 0.9), (-0.16, -0.27, 0.7), (0.0, -0.45, 0.6), (0.37, -0.45, 0.8), (0.5, -0.35, 0.6), (-0.58, -0.02, 0.8)]
    elif n == 2:    # the longhouse, a hut before it, the well
        MK.house(kit, k + '_long', r, (-0.02, 0.15), -20, L=1.0, W=0.4, h=0.31, rh=0.27, end=1, door=('front', -0.12), windows=[('front', 0.08, 0.12), ('front', -0.31, 0.12), ('end', 0.0, 0.12)], chimney=('ridge', -0.22), bays=5)
        MK.house(kit, k + '_hut', r, (0.36, -0.29), 52, L=0.36, W=0.32, h=0.2, rh=0.24, roof='shakes', end=-1, door=('end', -0.02), windows=[('front', 0.03, 0.07)], bays=2, rows=4, daub_c='#b0a58d')
        _well(kit, k + '_well', r, (-0.36, -0.33))
        _palisade(kit, k + '_pal', r, [(-0.69 + 0.17 * t, -0.1 - 0.1 * t) for t in np.linspace(0, 1, 5)], h=0.2, gone=())
        tufts = [(-0.66, -0.32, 0.9), (-0.44, -0.4, 0.9), (-0.15, -0.46, 0.8), (0.02, -0.28, 0.7), (0.1, -0.48, 0.9), (0.3, -0.52, 0.8), (0.6, -0.33, 0.9), (0.62, 0.0, 0.9), (-0.52, -0.2, 0.7), (-0.6, 0.16, 0.8)]
        stones = [(-0.36, -0.45, 0.8), (-0.08, -0.36, 0.6), (0.15, -0.42, 0.7), (0.55, -0.42, 0.7), (-0.5, -0.33, 0.6)]
    else:           # the mill, a boarded barn, a cottage
        _mill(kit, k + '_mill', r, (-0.29, 0.12))
        MK.house(kit, k + '_barn', r, (0.33, 0.2), -26, L=0.54, W=0.4, h=0.3, rh=0.28, roof='shakes', end=1, door=None, walls='boards', frame=False, rows=6, shake_c='#6b6252')
        Mb = at_(0.33, 0.2, -26)       # the barn's great door, standing open
        yf = -0.2
        kit.add(k + '_door', MK.soot(), [PD.slab([(-0.09, 0.01), (0.09, 0.01), (0.09, 0.21), (-0.09, 0.21)], 0.03, on='xz', at=(0, yf - 0.002, 0))], detail=0.005, M=Mb)
        lv = [MK.beam(r, (e * 0.1, 0.0), (e * 0.1, 0.22), 0.026, 'xz', yf, 0.03) for e in (-1, 1)] + [MK.beam(r, (-0.13, 0.222), (0.13, 0.222), 0.03, 'xz', yf, 0.034)]
        lv.append(PD.group([PD.slab([(0, 0.012), (0.09, 0.012), (0.09, 0.205), (0, 0.205)], 0.014, on='xz', round=0.003), MK.beam(r, (0.0, 0.05), (0.09, 0.17), 0.02, 'xz', -0.006, 0.01), MK.beam(r, (0.0, 0.18), (0.09, 0.18), 0.02, 'xz', -0.006, 0.01)], at=(0.1, yf - 0.02, 0), turn=(0, 0, -28), blend=0.001))
        kit.add(k + '_leaf', MK.oak(), lv, blend=0.001, detail=0.0036, M=Mb)
        MK.house(kit, k + '_cot', r, (0.2, -0.31), 52, L=0.36, W=0.3, h=0.2, rh=0.22, end=-1, door=('end', -0.03), windows=[('front', 0.02, 0.07)], chimney=('ridge', 0.07), bays=2, tiers=2)
        tufts = [(-0.55, 0.02, 0.9), (-0.42, -0.08, 0.9), (-0.2, -0.05, 0.7), (-0.18, -0.42, 0.9), (0.02, -0.54, 0.8), (0.32, -0.48, 0.9), (0.48, -0.3, 0.8), (0.66, -0.1, 0.9), (0.62, 0.16, 0.9), (-0.32, -0.22, 0.8)]
        stones = [(-0.5, -0.07, 0.8), (-0.28, -0.12, 0.7), (-0.12, -0.33, 0.7), (0.4, -0.4, 0.8), (0.56, -0.22, 0.6)]
    MK.foot(kit, r, tufts, stones)


# ================================================================ Karsk Gate
def karsk(n=1):
    r = random.Random(1201)
    kit = MK.Kit()
    k = 'karsk'
    MM = at_(-0.02, 0.05, -13) @ Matrix.Scale(0.93, 4)
    stone = MK.pale_stone('karsk_stone', '#b8b1a0', '#847d6f', moss=0.16, lichen=0.2, seed=41, warm=0.1, edge=0.5)
    core = FT.earth('mark_core', color='#2b261f', seed=50)
    HT, HW = 0.84, 0.6
    w, d, x0 = 0.37, 0.4, 0.42
    dk, tr, cl = [], [], []
    for sg in (-1, 1):
        s_ = 'l' if sg < 0 else 'r'
        Mt = MM @ Matrix.Translation(V(sg * x0, 0, 0))

        def window(a, b, side):
            return (-0.024, 0.024) if side == 'f' and 0.3 < (a + b) / 2 < 0.44 else None
        st, co = MK.tower(r, w, d, 0.0, HT, ch=0.07, sw=0.125, batter=0.09, sides='frl', hole=window)
        co.append(FT.box(-w / 2 - 0.004, w / 2 + 0.004, -d / 2 - 0.004, d / 2 + 0.004, HT, HT + 0.02))
        kit.add(f'{k}_{s_}_core', core, co, detail=0.006, M=Mt)
        # the crown: a string course standing out, a parapet, battlements, flags on its floor
        W, D = w / 2 + 0.024, d / 2 + 0.024
        ring = []
        for f in ('f', 'r', 'l', 'b'):
            L = W if f in 'fb' else D - 0.05
            for a, b in MK._split(r, -L, L, 0.14):
                g = 0.003
                for zz0, zz1, o, t in ((HT, HT + 0.04, 0.008, 0.07), (HT + 0.043, HT + 0.105, 0.0, 0.05)):
                    P = {'f': [(a + g, -D - o), (b - g, -D - o), (b - g, -D + t), (a + g, -D + t)], 'b': [(a + g, D - t), (b - g, D - t), (b - g, D + o), (a + g, D + o)],
                         'r': [(W - t, a + g), (W + o, a + g), (W + o, b - g), (W - t, b - g)], 'l': [(-W - o, a + g), (-W + t, a + g), (-W + t, b - g), (-W - o, b - g)]}[f]
                    ring.append(MK.block(r, P, zz0, zz1, chips=1))
        zc = HT + 0.107
        m = [(-W + 0.045 + (2 * W - 0.09) * j / 2, y, 0) for y in (-D + 0.026, D - 0.026) for j in range(3)] + [(x, 0.0, 90) for x in (-W + 0.026, W - 0.026)]
        ring += MK.merlons(r, m, 0.092, 0.054, 0.085, zc)
        kit.add(f'{k}_{s_}_stone', stone, st, blend=0.0, M=Mt, color='#bdb6a5')
        kit.add(f'{k}_{s_}_crown', stone, ring, blend=0.0, M=Mt, color='#bdb6a5')
        dk.append(PD.slab([(sg * x0 - 0.03, 0.28), (sg * x0 + 0.03, 0.28), (sg * x0 + 0.03, 0.45), (sg * x0 - 0.03, 0.45)], 0.02, on='xz', at=(0, -d / 2 + 0.012, 0)))
        # its pole, a ball at the top, and the long pennant
        px, py = sg * x0 + 0.0, 0.05
        tr += MK.pole((px, py, HT), (px, py, HT + 0.5), 0.022, ball=2.2)
        cl.append(PD.group(MK.pennant(r, 0.3, 0.16, droop=0.3), at=(px + 0.008, py, HT + 0.415), turn=(0, 0, 8)))
        # and a long cloth down its face
        cl.append(PD.group([FM.cloth(0.15, 0.3, folds=3, depth=0.012, thick=0.009, tatter=0.16, bulge=0.008, flare=1.0, seed=7 + sg, rips=0)], at=(sg * x0, -d / 2 - 0.034, 0.8)))
        tr.append(PD.limb([(sg * x0 - 0.09, -d / 2 - 0.03, 0.803), (sg * x0 + 0.09, -d / 2 - 0.03, 0.803)], 0.018))
    # ---- the wall between, its arch
    ri, zs = 0.15, 0.24
    y0, y1 = -0.13, 0.12
    st, co = MK.wall(r, -x0 + w / 2 - 0.01, x0 - w / 2 + 0.01, y0, y0 + 0.07, lambda x: HW, ch=0.068, sw=0.12, hole=MK.arch_hole(0, zs, ri, ri + 0.072), chips=1)
    st += MK.arch(r, 0, zs, ri, ri + 0.075, y0 - 0.014, y0 + 0.07, n=9)
    for a, b in MK._split(r, -x0 + w / 2, x0 - w / 2, 0.12):
        st.append(MK.block(r, [(a + 0.003, y0 - 0.026), (b - 0.003, y0 - 0.026), (b - 0.003, y0 + 0.05), (a + 0.003, y0 + 0.05)], HW + 0.004, HW + 0.05))
    st += MK.merlons(r, [(x, y0 + 0.006, 0) for x in (-0.15, 0.0, 0.15)], 0.088, 0.054, 0.085, HW + 0.052)
    kit.add(f'{k}_gate_stone', stone, st, blend=0.0, M=MM, color='#bdb6a5')
    back = [FT.box(-x0 + w / 2, x0 - w / 2, y0 + 0.065, y1, zs + ri + 0.02, HW + 0.03), FT.box(-x0 + w / 2, -ri - 0.004, y0 + 0.02, y1, 0, HW), FT.box(ri + 0.004, x0 - w / 2, y0 + 0.02, y1, 0, HW)]
    kit.add(f'{k}_gate_core', core, back, detail=0.006, M=MM)
    dk += [PD.slab([(-0.2, 0), (0.2, 0), (0.2, 0.43), (-0.2, 0.43)], 0.02, on='xz', at=(0, y0 + 0.09, 0))]
    kit.add(f'{k}_dark', MK.soot(), dk, detail=0.005, M=MM)
    # the grille, drawn up into the arch: flat-ended bars
    gr = []
    zb = 0.2
    for j in range(5):
        x = -0.112 + 0.056 * j
        gr.append(PD.slab([(x - 0.0105, zb), (x + 0.0105, zb), (x + 0.0105, 0.42), (x - 0.0105, 0.42)], 0.02, on='xz', at=(0, y0 + 0.045, 0), corner=0.002))
    for z in (zb + 0.024, zb + 0.08, zb + 0.136):
        gr.append(PD.slab([(-0.155, z - 0.008), (0.155, z - 0.008), (0.155, z + 0.008), (-0.155, z + 0.008)], 0.014, on='xz', at=(0, y0 + 0.036, 0), corner=0.002))
    kit.add(f'{k}_grille', G.steel('karsk_iron', color='#57534c', rust=0.8, blood=0.0, mud=0.0, seed=8, edge=1.2, dirt=0.4), gr, blend=0.001, detail=0.0036, M=MM, color='#5a5650')
    kit.add(f'{k}_cloth', cloth_('karsk_blue', SLATE, seed=6, grime=0.6), cl, blend=0.003, detail=0.0036, M=MM, color=SLATE)
    kit.add(f'{k}_poles', MK.oak(), tr, blend=0.002, detail=0.0036, M=MM)
    # ---- the way in, worn setts running out into the mud
    pv = []
    for a in range(5):
        y = y0 + 0.022 - 0.066 * a
        for p, q in MK._split(r, -0.17 + 0.012 * a, 0.17 - 0.012 * a, 0.08):
            if r.random() < 0.16 * a:
                continue
            pv.append(MK.block(r, [(p + 0.002, y - 0.062), (q - 0.002, y - 0.062), (q - 0.002, y), (p + 0.002, y)], -0.02, 0.012 - 0.003 * a + r.uniform(-0.003, 0.003), chips=1, tilt=1.6))
    kit.add(f'{k}_way', MK.pale_stone('karsk_setts', '#a29b8b', '#7a7466', moss=0.1, seed=44, mud=0.5, mud_h=0.03), pv + [FT.ground()], blend=0.0, M=MM)
    tufts = [(-0.66, -0.2, 0.9), (-0.52, -0.25, 0.8), (-0.26, -0.24, 0.8), (0.2, -0.32, 0.9), (0.42, -0.36, 0.8), (0.62, -0.32, 0.9), (0.68, -0.1, 0.8), (-0.16, -0.38, 0.7), (-0.4, -0.22, 0.7)]
    MK.foot(kit, r, tufts, [(-0.58, -0.28, 0.9), (0.26, -0.4, 0.7), (0.52, -0.4, 0.8), (-0.3, -0.33, 0.6), (0.1, -0.43, 0.6)])


# ================================================================ ruins
def _heap(r, cx, cy, sx, sy, n, size=(0.5, 1.2)):
    """Places for fallen stones about a point, the bigger ones low and wide."""
    return [(cx + r.gauss(0, sx), cy + r.gauss(0, sy), r.uniform(*size)) for _ in range(n)]


def ruin(n):
    r = random.Random(1300 + n)
    kit = MK.Kit()
    k = f'ruin_{n}'
    stone = MK.pale_stone('ruin_stone', '#9f998a', '#6b665a', moss=0.3, lichen=0.5, seed=51)
    core = FT.earth('mark_core', color='#2b261f', seed=50)
    MK.rubble(kit, MK.pale_stone('ruin_rubble', '#96907f', '#625d52', moss=0.25, lichen=0.4, seed=52, copies=True))
    if n == 1:      # a wall about an empty arch, falling away to the east; its return, broken low
        MM = at_(0.0, 0.05, -16)
        ax, zs, ri, ro = -0.2, 0.36, 0.17, 0.252

        def top(x):
            q = np.interp(x, (-0.62, -0.5, -0.42, -0.33, -0.05, 0.02, 0.1, 0.2, 0.32, 0.46, 0.64), (0.22, 0.44, 0.6, 0.74, 0.7, 0.62, 0.5, 0.42, 0.26, 0.18, 0.06))
            return float(q) + 0.03 * math.sin(x * 31)
        st, co = MK.wall(r, -0.6, 0.62, -0.065, 0.065, top, ch=0.074, sw=0.13, hole=MK.arch_hole(ax, zs, ri, ro), chips=2, wander=0.006)
        st += MK.arch(r, ax, zs, ri, ro, -0.076, 0.072, n=9)
        kit.add(k + '_wall', stone, st, blend=0.0, M=MM, color='#9f998a')
        kit.add(k + '_core', core, co, blend=0.0, detail=0.006, M=MM)
        M2 = MM @ Matrix.Translation(V(-0.545, 0.07, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z')
        st, co = MK.wall(r, 0.0, 0.42, -0.055, 0.055, lambda x: 0.36 - 0.6 * x + 0.03 * math.sin(x * 40), ch=0.074, sw=0.13, chips=2)
        kit.add(k + '_ret', stone, st, blend=0.0, M=M2)
        kit.add(k + '_ret_core', core, co, blend=0.0, detail=0.006, M=M2)
        spots = _heap(r, 0.3, -0.2, 0.14, 0.07, 15, (0.5, 1.4)) + _heap(r, 0.56, -0.14, 0.06, 0.06, 6) + _heap(r, -0.46, -0.1, 0.06, 0.05, 5, (0.4, 0.9)) + _heap(r, 0.05, -0.16, 0.06, 0.05, 6, (0.4, 1.0)) + _heap(r, 0.1, 0.2, 0.2, 0.05, 7)
        tufts = MK.ring_of(r, 10, 0.6, 0.27, 170, 370, c=(0, 0.0)) + [(-0.1, -0.06, 0.7), (-0.28, 0.0, 0.8), (0.42, 0.02, 0.9)]
    else:           # the west gable of a chapel, its window empty, the side walls gone to their footings
        MM = at_(0.02, 0.16, 15)
        zs, ri, ro = 0.5, 0.115, 0.182

        def top(x):
            return float(np.interp(x, (-0.42, -0.36, -0.28, -0.16, -0.06, 0.06, 0.12, 0.2, 0.3, 0.4), (0.5, 0.62, 0.8, 0.98, 1.06, 1.04, 0.92, 0.7, 0.48, 0.36))) + 0.02 * math.sin(x * 37)
        st, co = MK.wall(r, -0.4, 0.4, -0.065, 0.065, top, ch=0.074, sw=0.13, hole=MK.arch_hole(0.0, zs, ri, ro, z0=0.26, pointed=True), chips=2, wander=0.006)
        st += MK.arch(r, 0.0, zs, ri, ro, -0.076, 0.072, n=8, pointed=True)
        st.append(MK.block(r, [(-0.15, -0.09), (0.15, -0.09), (0.15, 0.08), (-0.15, 0.08)], 0.236, 0.27, chips=2))
        for sg, h in ((-1, 0.44), (1, 0.3)):         # a stepped buttress at each corner
            for j in range(int(h / 0.074)):
                e = 0.13 - 0.05 * (j * 0.074 > h * 0.55)
                a, b = sorted((sg * 0.29, sg * 0.4))
                st.append(MK.block(r, [(a, -0.07 - e), (b, -0.07 - e), (b, -0.07), (a, -0.07)], 0.074 * j + 0.003, 0.074 * j + 0.071, chips=2))
        kit.add(k + '_wall', stone, st, blend=0.0, M=MM, color='#9f998a')
        kit.add(k + '_core', core, co, blend=0.0, detail=0.006, M=MM)
        for q, x, h0, L in (('w', -0.35, 0.2, 0.34), ('e', 0.35, 0.14, 0.24)):
            M2 = MM @ Matrix.Translation(V(x, -0.2, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'Z')
            st, co = MK.wall(r, 0.0, L, -0.055, 0.055, lambda u: h0 - 0.4 * u + 0.02 * math.sin(u * 40), ch=0.074, sw=0.13, chips=2)
            kit.add(f'{k}_{q}', stone, st, blend=0.0, M=M2)
            kit.add(f'{k}_{q}_core', core, co, blend=0.0, detail=0.006, M=M2)
        spots = _heap(r, 0.34, -0.12, 0.12, 0.1, 13, (0.5, 1.4)) + _heap(r, -0.05, -0.12, 0.12, 0.06, 9, (0.4, 1.1)) + _heap(r, 0.55, 0.05, 0.05, 0.08, 5) + _heap(r, -0.5, -0.1, 0.05, 0.08, 4, (0.4, 0.9)) + _heap(r, 0.12, -0.4, 0.12, 0.05, 5, (0.4, 0.9))
        tufts = MK.ring_of(r, 11, 0.56, 0.42, 160, 380, c=(0.0, -0.05)) + [(-0.1, -0.24, 0.8), (0.15, -0.28, 0.9)]
    kit.build()
    kit.stock(*[f'rub_{i}' for i in range(1, 6)])
    MK.strew(kit, r, spots)
    MK.foot(kit, r, tufts, MK.ring_of(r, 6, 0.6, 0.36, 180, 360, size=(0.6, 0.9)))


# ================================================================ the wayside shrine
def shrine(n=1):
    r = random.Random(1401)
    kit = MK.Kit()
    k = 'shrine'
    MM = at_(0.0, 0.0, -15)
    stone = MK.pale_stone('shrine_stone', '#a39d8e', '#6d685c', moss=0.3, lichen=0.6, seed=61, island=0.15)
    st = []
    for (w, d, z0, z1) in ((0.86, 0.66, -0.01, 0.1), (0.6, 0.45, 0.1, 0.205)):       # two steps, each of a few great slabs
        for a, b in MK._split(r, -w / 2, w / 2, w / 3):
            for c, e in ((-d / 2, -d / 2 + 0.52 * d), (-d / 2 + 0.52 * d, d / 2)):
                g = 0.004
                st.append(MK.block(r, [(a + g, c + g), (b - g, c + g), (b - g, e - g), (a + g, e - g)], z0, z1 - r.uniform(0, 0.006), round_=0.012, chips=3, tilt=0.8, bite=(0.01, 0.025)))
    kit.add(k + '_steps', stone, st, blend=0.0, detail=0.0044, M=MM, color='#a39d8e')
    kit.add(k + '_bed', FT.earth('mark_core', color='#2b261f', seed=50), [FT.box(-0.41, 0.41, -0.31, 0.31, -0.01, 0.085), FT.box(-0.28, 0.28, -0.21, 0.21, 0.08, 0.19)], detail=0.006, M=MM)
    # the cross: a socket stone, a tapering shaft, stout arms in a ring; its edges gone, an arm's end broken short
    zc = 0.93
    def worn(shape, chips, **kw):       # each limb broken by itself: a chip's cut runs on past what it chips
        g = [shape]
        for e, m, b_, h_ in chips:
            mv = V(*m).normalized()
            g.append(FT.chip(r, e, mv, mv.cross(V(0.2, 1, 0.1)).normalized(), b_, h_, blend=0.004))
        return PD.group(g, **{'blend': 0.003, **kw})
    x = [worn(PD.slab([(-0.15, -0.12), (0.15, -0.12), (0.15, 0.12), (-0.15, 0.12)], 0.11, on='xy', at=(0, 0, 0.255), corner=0.012, round=0.022), [((0.15, -0.12, 0.31), (1, -1, 1), 0.02, 0.06), ((-0.14, -0.12, 0.31), (-0.6, -1, 1), 0.015, 0.06)]),
         worn(PD.slab([(-0.092, 0.28), (0.092, 0.28), (0.074, zc), (0.082, zc + 0.24), (-0.082, zc + 0.24), (-0.074, zc)], 0.13, on='xz', corner=0.01, round=0.022), [((0.08, -0.06, zc + 0.24), (0.8, -0.3, 1), 0.026, 0.06), ((-0.08, -0.06, zc + 0.24), (-1, -0.5, 0.8), 0.014, 0.05), ((-0.088, -0.065, 0.55), (-1, -1, 0), 0.01, 0.05), ((0.085, -0.065, 0.44), (1, -1, 0), 0.013, 0.06)], blend=0.012),
         worn(PD.slab([(-0.31, zc - 0.084), (0.0, zc - 0.07), (0.27, zc - 0.082), (0.258, zc + 0.03), (0.275, zc + 0.084), (0.0, zc + 0.07), (-0.31, zc + 0.084)], 0.13, on='xz', corner=0.008, round=0.022), [((-0.31, -0.06, zc + 0.08), (-1, -0.4, 1), 0.02, 0.05), ((0.27, -0.06, zc - 0.08), (1, -0.3, -0.8), 0.028, 0.06), ((0.27, -0.06, zc + 0.08), (1, -0.6, 0.6), 0.014, 0.05)], blend=0.006),
         FP.arc_slab(0.155, 0.215, 0, 180, 0.085, at=(0, 0, zc), round=0.014, blend=0.006), FP.arc_slab(0.155, 0.215, 180, 360, 0.085, at=(0, 0, zc), round=0.014, blend=0.006),
         PD.ball((0, -0.065, zc), (0.11, 0.05, 0.11), blend=0.008)]
    x.append(PD.cut(PD.limb([(-0.09, -0.07, 0.7), (-0.03, -0.07, 0.66), (0.02, -0.07, 0.68), (0.09, -0.07, 0.62)], [0.012, 0.014, 0.012, 0.01]), blend=0.003))
    x += [PD.raise_(PD.ball((0, 0, 0.7), 3), by=0.007, rough=0.09, blend=0.03), PD.raise_(PD.ball((0, 0, 0.7), 3), by=0.0028, rough=0.028, blend=0.02)]
    Mx = MM @ Matrix.Translation(V(0, 0.03, 0)) @ Matrix.Rotation(math.radians(2.5), 4, 'Y')
    kit.add(k + '_cross', stone, [PD.group(x, blend=0.004)], detail=0.0042, M=Mx, color='#a39d8e')
    # a scrap of oxblood cloth over one arm, its ends hanging before and behind
    ox = cloth_('shrine_cloth', '#4e1812', seed=12, grime=0.7)
    dr = []
    for j in range(8):
        a = -0.255 + 0.021 * j
        L = 0.24 + 0.1 * math.sin(j * 0.9) + r.uniform(-0.03, 0.05)
        f = 0.012 * math.cos(j * 1.7)
        dr.append(PD.limb([(a, 0.085, zc - 0.06), (a, 0.082, zc + 0.04), (a, 0.05, zc + 0.09), (a, -0.05, zc + 0.09), (a, -0.086 - f, zc + 0.04), (a + 0.004, -0.092 - f, zc - 0.1), (a + 0.012 + 0.01 * math.sin(j), -0.094 - 1.5 * f, zc + 0.05 - L)],
                          [(0.038, 0.015, 0.015)] * 6 + [(0.022, 0.012, 0.014)], blend=0.006))
    kit.add(k + '_cloth', ox, dr, blend=0.005, detail=0.0036, M=Mx, color='#7a2219')
    # candle stubs on the steps, their wax run down
    wx, wk = [], []
    for (cx, cy, cz, h, d) in ((-0.2, -0.17, 0.2, 0.13, 0.046), (-0.145, -0.19, 0.2, 0.07, 0.044), (0.19, -0.18, 0.2, 0.1, 0.046), (0.25, -0.27, 0.095, 0.06, 0.05), (-0.33, -0.27, 0.095, 0.115, 0.046), (-0.27, -0.285, 0.095, 0.05, 0.046), (0.31, -0.255, 0.095, 0.125, 0.044)):
        g = [PD.limb([(cx, cy, cz - 0.006), (cx, cy, cz + h)], [(d * 1.08, d * 1.08, 0.012), (d, d, 0.012)]), PD.ball((cx, cy, cz), (d * 1.7, d * 1.5, 0.014), blend=0.012)]
        for q in range(2):
            a = -1.57 + (q - 0.5) * r.uniform(0.7, 1.5)
            g.append(PD.limb([(cx + d * 0.46 * math.cos(a), cy + d * 0.46 * math.sin(a), cz + h * 0.98), (cx + d * 0.5 * math.cos(a), cy + d * 0.5 * math.sin(a), cz + h * r.uniform(0.45, 0.75))], [0.01, 0.014], blend=0.006))
        wx.append(PD.group(g, blend=0.003))
        wk.append(PD.limb([(cx, cy, cz + h - 0.01), (cx, cy, cz + h + 0.008), (cx + 0.006, cy, cz + h + 0.026)], 0.0095))
    kit.add(k + '_wax', FT.soft('shrine_wax', color='#b9ab86', pale='#ddd2b0', seed=8, bump=0.6, edge=0.5, rough=0.6, cav='#6a5a3a'), wx, detail=0.003, M=MM, color='#d0c49e')
    kit.add(k + '_wick', MK.soot(), wk, detail=0.003, M=MM)
    kit.build()
    MK.foot(kit, r, MK.ring_of(r, 14, 0.5, 0.42, 150, 390, size=(0.7, 1.2)) + [(-0.44, 0.24, 1.0), (0.45, 0.2, 1.0)], MK.ring_of(r, 7, 0.52, 0.44, 170, 370, size=(0.7, 1.2)))


# ================================================================ barrows
def _doorway(kit, k, r, MM, w=0.2, h=0.25, stone=None, lean=0.0, seed=0):
    """A barrow's door: two rough uprights and a great lintel about the dark."""
    g = np.random.default_rng(1500 + seed)
    q = []
    for sg in (-1, 1):
        q.append(FT.rock(FT.Hull(g, (0.17, 0.17, h + 0.2), 18), r, Matrix.Rotation(sg * 0.04 + lean, 3, 'Y'), (sg * (w / 2 + 0.06), 0.0, h / 2 - 0.02), edge=0.01, facets=2, dish=1, cracks=1, chips=0.5, rough=0.7))
    q.append(FT.rock(FT.Hull(g, (w + 0.42, 0.24, 0.17), 20), r, Matrix.Rotation(0.03 + lean, 3, 'Y'), (0.0, -0.01, h + 0.055), edge=0.01, facets=2, dish=2, cracks=1, chips=0.6, rough=0.7))
    kit.add(k + '_door', stone, q + [FT.ground()], blend=0.0, detail=0.0044, M=MM, color='#a39d8e')
    kit.add(k + '_dark', MK.soot(), [PD.slab([(-w / 2 - 0.05, 0), (w / 2 + 0.05, 0), (w / 2 + 0.05, h - 0.01), (-w / 2 - 0.05, h - 0.01)], 0.02, on='xz', at=(0, 0.1, 0))], detail=0.005, M=MM)
    kit.add(k + '_sill', FT.earth('mark_core', color='#2b261f', seed=50), [FT.box(-w / 2 - 0.04, w / 2 + 0.04, 0.0, 0.1, -0.003, 0.004)], detail=0.005, M=MM)


def _sward(kit, r, skin, n, box, size=(0.45, 0.85), keep=None):
    """Grass over a mound, thick enough to break its outline."""
    out = []
    for _ in range(n * 4):
        if len(out) >= n:
            break
        x, y = r.uniform(box[0], box[1]), r.uniform(box[2], box[3])
        h = skin.down(x, y)
        if h is None or h[0].z < 0.012 or (keep and not keep(x, y)):
            continue
        out.append((x, y, r.uniform(*size), h[0].z - 0.004))
    return out


def barrow(n):
    r = random.Random(1500 + n)
    kit = MK.Kit()
    k = f'barrow_{n}'
    stone = MK.pale_stone('barrow_stone', '#9c9686', '#6a6457', moss=0.25, lichen=0.6, seed=71, scale=1.6, island=0.2, mud_h=0.05)
    MK.rubble(kit, MK.pale_stone('barrow_kerb', '#908a7a', '#6b665a', moss=0.25, lichen=0.5, seed=72, copies=True))
    turf = MK.turf('barrow_turf', color='#69694a', pale='#aea781', bare='#6b5d48', bald=0.4)
    if n == 1:      # a round barrow, its door to the road
        kit.add(k + '_mound', turf, [MK.mound(r, 0.62, 0.5, 0.58, at=(0, 0.1), lump=0.016), MK.passage(-0.04, -0.33, 8, 0.31, 0.3), FT.ground()], detail=0.006, wear=0.012, color='#5d5c40')
        _doorway(kit, k, r, at_(-0.04, -0.33, 8), 0.24, 0.29, stone, seed=1)
        kerb = [(0.6 * math.cos(a), 0.1 + 0.5 * math.sin(a), s) for a, s in ((-2.95, 1.2), (-2.6, 1.5), (-2.28, 1.3), (-1.02, 1.5), (-0.72, 1.2), (-0.4, 1.6), (-0.05, 1.2))]
        kerb += [(-0.3, -0.38, 1.25), (0.24, -0.4, 1.4)]
        box, keep = (-0.6, 0.6, -0.36, 0.58), lambda x, y: not (abs(x + 0.04) < 0.27 and y < -0.14)
        tufts = [(-0.4, -0.38, 1.0), (0.36, -0.38, 1.0), (0.55, -0.2, 1.0), (-0.6, -0.12, 0.9), (0.04, -0.5, 0.8), (-0.18, -0.5, 0.8)]
    else:           # a long barrow lying aslant, one capstone slipped, a leaning stone at its head
        kit.add(k + '_mound', turf, [MK.mound(r, 0.63, 0.31, 0.5, at=(0.1, 0.14), yaw=25, lump=0.016, n=11), PD.group([MK.mound(r, 0.33, 0.32, 0.62, at=(-0.25, -0.02), lump=0.014)], blend=0.06), MK.passage(-0.33, -0.3, -14, 0.29, 0.28), FT.ground()], detail=0.006, wear=0.012, color='#5d5c40')
        _doorway(kit, k, r, at_(-0.33, -0.3, -14), 0.22, 0.27, stone, lean=0.05, seed=2)
        g = np.random.default_rng(1560)         # a squat slab, its head broken off flat
        kit.add(k + '_menhir', stone, [FT.rock(FT.Hull(g, (0.27, 0.17, 0.72), 22), r, Matrix.Rotation(0.13, 3, 'Y'), (0.0, 0.0, 0.14), edge=0.012, facets=2, dish=1, cracks=1, chips=0.6, rough=0.7,
                                                       extra=(PD.cut(FT.box(-0.4, 0.4, -0.4, 0.4, 0.2, 0.7), blend=0.008),)), FT.ground()], blend=0.0, detail=0.0044, M=at_(0.12, -0.3, 10), color='#a39d8e')
        kerb = [(-0.6, -0.22, 1.3), (-0.08, -0.33, 1.2), (0.3, -0.17, 1.3), (0.43, -0.09, 1.5), (0.56, 0.03, 1.2), (0.66, 0.17, 1.4), (0.68, 0.34, 1.1), (-0.6, -0.04, 1.1)]
        box, keep = (-0.6, 0.72, -0.33, 0.6), lambda x, y: not (abs(x + 0.33) < 0.26 and y < -0.12)
        tufts = [(-0.54, -0.36, 1.0), (-0.12, -0.42, 0.9), (0.22, -0.34, 1.0), (0.47, -0.16, 1.0), (0.64, 0.03, 0.9), (-0.32, -0.48, 0.8)]
    kit.build()
    kit.stock(*[f'rub_{i}' for i in range(1, 6)])
    for i, (x, y, s) in enumerate(kerb):                # the kerb: stones set on edge round the foot
        kit.copy(f'rub_{i % 5 + 1}', (x, y, 0.022 * s), (r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 360)), (s, s * 0.9, s * 1.25))
    skin = FT.Skin(kit.ob[k + '_mound'])
    MK.foot(kit, r, tufts + _sward(kit, r, skin, 130, box, size=(0.5, 0.95), keep=keep), [(-0.02, -0.5, 0.8), (0.28, -0.46, 0.9), (-0.5, -0.36, 0.7)])


# ================================================================ old battlefields
def _wheel(kit, k, r, Mw, stone=None):
    """A cart wheel, broken: a third of its rim gone, two spokes lost, the stumps sawn blunt by the weather."""
    R = 0.55
    rim, sp, _ = FP.wheel(r, R, 9, 6, gone=(5, 6), snapped=())
    lose = PD.cut(PD.slab([(0.0, 0.0), (-0.75, 0.16), (-0.7, -0.62), (-0.1, -0.7)], 0.5, on='xz', at=(-0.13, 0, -0.1)), blend=0.004)
    S = 0.36
    Ms = Mw @ Matrix.Diagonal((S, S * 1.35, S, 1.0))
    wood = dict(color='#6a5945', mud=0.6, mud_h=0.05, wear=0.7, tone=0.25)
    kit.add(k + '_rim', FP.lumber('mark_rim', seed=34, axis='rim', **wood), [PD.group(rim, blend=0.002), lose], blend=0.002, detail=0.009, wear=0.015, M=Ms, color='#6a5945')
    kit.add(k + '_spokes', FP.lumber('mark_spoke', seed=37, axis='spoke', **wood), [PD.group(sp, blend=0.003)], blend=0.002, detail=0.009, wear=0.015, M=Ms, color='#6a5945')


def _standard(kit, k, r, Mw, H=0.95, w=0.34, h=0.5, mat=None, seed=1, bar=True):
    """A torn banner on its plain pole: a crossbar, the cloth hung from it, a ball at the top."""
    p = MK.pole((0, 0, -0.02), (0, 0, H), 0.03, ball=1.9)
    p.append(PD.limb([(-w / 2 - 0.03, -0.026, H - 0.09), (0, -0.028, H - 0.085), (w / 2 + 0.03, -0.026, H - 0.095)], 0.024))
    for x in (-w / 2 - 0.03, w / 2 + 0.03):
        p.append(PD.ball((x, -0.026, H - 0.093), 0.034))
    kit.add(k + '_pole', MK.oak('mark_ash', color='#5d4d3b'), p, blend=0.002, detail=0.0036, M=Mw)
    c = [PD.group(MK.banner(r, w, h, seed=seed), at=(0, -0.034, H - 0.1))]
    for x in np.linspace(-w / 2 + 0.03, w / 2 - 0.03, 5):
        c.append(PD.limb([(x, -0.05, H - 0.115), (x, -0.03, H - 0.075), (x, -0.008, H - 0.095), (x, -0.024, H - 0.12)], (0.03, 0.013, 0.013)))
    kit.add(k + '_cloth', mat, c, blend=0.003, detail=0.0038, M=Mw, color='#6a1c15')


def battlefield(n):
    r = random.Random(1600 + n)
    kit = MK.Kit()
    k = f'field_{n}'
    earth = MK.turf('mark_grave', color='#40382c', pale='#6d6453', bare='#574d3c', seed=83, bald=0.3)
    mud = MK.turf('mark_mud', color='#2e261c', pale='#4b4032', bare='#3a3024', seed=81, bald=0.3)
    red = G.cloth('field_red', color='#5a1a13', blood=0.0, mud=0.0, grime=0.7, seed=9, cross=(0.0, 1.6, 1.4, 0.1, '#a89d85'))      # its crossing is above the cloth: a pale down the middle
    bone = G.cloth('field_bone', color='#a59a82', blood=0.0, mud=0.0, grime=0.8, seed=10, cross=(0.0, 1.6, 1.4, 0.08, '#5a1a13'))
    # trampled mud: churned lumps and footmarks, low
    md = []
    for _ in range(80):
        a, q = r.uniform(0, TAU), r.random() ** 0.7
        x, y = 0.6 * q * math.cos(a), -0.08 + 0.34 * q * math.sin(a)
        s = r.uniform(0.06, 0.14) * (1.2 - 0.7 * q)
        md.append(PD.ball((x, y, -0.004), (s * 1.3, s, s * 0.3), turn=(0, 0, r.uniform(0, 180)), blend=0.014))
    for _ in range(26):
        x, y = r.uniform(-0.42, 0.42), r.uniform(-0.36, 0.16)
        md.append(PD.cut(PD.ball((x, y, 0.014), (0.03, 0.06, 0.02), turn=(0, 0, r.uniform(0, 180))), blend=0.006))
    md += [PD.raise_(PD.ball((0, 0, 0), 2), by=0.004, rough=0.03, blend=0.02), FT.ground(0.0)]
    kit.add(k + '_mud', mud, md, blend=0.01, detail=0.005, wear=0.012, color='#3a3024')
    if n == 1:      # two banners over the mounds, a broken wheel, crows
        kit.add(k + '_mounds', earth, [MK.mound(r, 0.27, 0.13, 0.13, at=(-0.37, -0.27), yaw=12, lump=0.009), MK.mound(r, 0.27, 0.13, 0.135, at=(0.02, -0.38), yaw=6, lump=0.009), MK.mound(r, 0.29, 0.14, 0.17, at=(0.38, 0.06), yaw=14, lump=0.01), FT.ground()], detail=0.005, wear=0.01, color='#40382c')
        _standard(kit, k + '_a', r, at_(-0.2, 0.1, 10) @ Matrix.Rotation(math.radians(-6), 4, 'Y'), 1.2, 0.48, 0.66, red, seed=4)
        _standard(kit, k + '_b', r, at_(0.2, 0.26, -14) @ Matrix.Rotation(math.radians(14), 4, 'Y'), 0.92, 0.36, 0.48, bone, seed=11)
        _wheel(kit, k + '_wheel', r, Matrix.Translation(V(0.38, -0.2, 0.235)) @ Matrix.Rotation(math.radians(-22), 4, 'Z') @ Matrix.Rotation(math.radians(-28), 4, 'X') @ Matrix.Rotation(math.radians(60), 4, 'Y'))
        birds = [(-0.42, -0.28, 0.118, -40, 1.25, 0), (0.06, -0.38, 0.122, 50, 1.2, 1), (-0.16, -0.11, 0.012, 62, 1.15, 0), (-0.25, 0.07, 1.115, 25, 1.2, 0)]
        tufts = MK.ring_of(r, 12, 0.6, 0.42, 150, 390, c=(0, -0.02), size=(0.7, 1.1)) + [(-0.12, 0.1, 0.8), (0.3, 0.26, 0.9)] + [(-0.5, -0.25, 0.7, 0.07), (-0.27, -0.24, 0.6, 0.1), (-0.1, -0.36, 0.7, 0.09), (0.16, -0.38, 0.6, 0.09), (0.5, 0.1, 0.8, 0.1), (0.3, 0.02, 0.6, 0.12)]
    else:           # a cairn with a banner in it, the shrouded dead laid by, crows
        kit.add(k + '_mounds', earth, [MK.mound(r, 0.27, 0.13, 0.13, at=(0.4, -0.25), yaw=18, lump=0.009), FT.ground()], detail=0.005, wear=0.01, color='#40382c')
        li, co = MK.shroud(r, 0.5, 0.16, seed=3)
        kit.add(k + '_shroud', cloth_('field_shroud', '#90866f', seed=22, grime=0.9, mud=0.75), li, blend=0.004, detail=0.0036, color='#b5ab93')
        kit.add(k + '_cords', cloth_('field_cord', '#5a4b36', seed=23), co, blend=0.002, detail=0.0034, color='#5a4b36')
        _standard(kit, k + '_a', r, at_(-0.13, 0.17, 6) @ Matrix.Rotation(math.radians(7), 4, 'Y'), 1.2, 0.46, 0.62, red, seed=6)
        MK.rubble(kit, MK.pale_stone('cairn_stone', '#8a8476', '#5e594e', moss=0.15, lichen=0.5, seed=91, copies=True))
        birds = [(0.44, -0.25, 0.118, 55, 1.25, 0), (0.09, -0.21, 0.012, -62, 1.15, 0)]
        tufts = MK.ring_of(r, 13, 0.6, 0.42, 150, 390, c=(0, -0.04), size=(0.7, 1.1)) + [(0.3, 0.14, 0.9)]
    kit.build()
    if n == 2:
        kit.stock(*[f'rub_{i}' for i in range(1, 6)], k + '_shroud', k + '_cords')
        for i, (x, y, a, s) in enumerate(((-0.36, -0.16, 16, 1.0), (-0.26, -0.31, 12, 1.05), (-0.13, -0.46, 14, 0.95))):
            for q in ('_shroud', '_cords'):
                kit.copy(k + q, (x, y, 0), (0, 0, a + 180 * (i == 1)), s)
        z = 0.0                         # the cairn, course on course, smaller as it rises
        for c, (m, rr) in enumerate(((13, 0.215), (12, 0.185), (10, 0.15), (8, 0.112), (6, 0.072), (3, 0.03))):
            for j in range(m):
                a = TAU * (j + 0.5 * (c % 2)) / m + r.uniform(-0.12, 0.12)
                s = r.uniform(1.1, 1.45) * (1.0 - 0.05 * c)
                kit.copy(f'rub_{r.randint(1, 5)}', (0.14 + rr * math.cos(a), 0.12 + rr * math.sin(a), z + 0.035), (r.uniform(-18, 18), r.uniform(-18, 18), r.uniform(0, 360)), s)
            z += 0.058
        kit.add(k + '_fill', MK.pale_stone('cairn_fill', '#7a7569', '#4b473e', seed=92), [PD.limb([(0.14, 0.12, 0.0), (0.14, 0.12, 0.17), (0.14, 0.12, 0.31)], [(0.42, 0.42, 0.05), (0.3, 0.3, 0.05), (0.08, 0.08, 0.05)]), PD.raise_(PD.ball((0.14, 0.12, 0), 2), by=0.012, rough=0.05, blend=0.02)], detail=0.006)
        birds.append((0.14, 0.11, z + 0.04, -25, 1.3, 0))
    MK.crows(kit, r, birds)
    MK.foot(kit, r, tufts, MK.ring_of(r, 6, 0.58, 0.4, 170, 370, size=(0.6, 0.9)))


# ================================================================ the watchtower
def watchtower(n=1):
    r = random.Random(1701)
    kit = MK.Kit()
    k = 'watch'
    MM = at_(0.0, 0.06)
    H = 0.86
    stone = MK.pale_stone('watch_stone', '#a29c8d', '#6f695d', moss=0.15, lichen=0.35, seed=81)

    def rad(z):
        return 0.172 + 0.05 * max(0.0, 1 - z / 0.3) ** 1.6
    da, dh = -112.0, 0.25

    def hole(a, b):
        return (da - 16, da + 16) if a < dh - 0.03 else None
    st, co = MK.drum(r, rad, 0.0, H, ch=0.072, n=10, t=0.06, hole=hole)
    kit.add(k + '_stone', stone, st, blend=0.0, M=MM, color='#a29c8d')
    core = FT.earth('mark_core', color='#2b261f', seed=50)
    co.append(FT.disc(0.225, H, H + 0.088, 0.0))
    kit.add(k + '_core', core, co, detail=0.006, M=MM)
    # the crown: corbels, a wider ring standing on them, battlements
    cr = []
    for j in range(16):
        a = 22.5 * j
        cr.append(PD.group([MK.block(r, [(0.15, -0.026), (0.245, -0.026), (0.245, 0.026), (0.15, 0.026)], H - 0.014, H + 0.036, chips=1), MK.block(r, [(0.14, -0.026), (0.205, -0.026), (0.205, 0.026), (0.14, 0.026)], H - 0.056, H - 0.012, chips=0)], turn=(0, 0, a), blend=0.0))
    s2, _ = MK.drum(r, lambda z: 0.262, H + 0.038, H + 0.156, ch=0.059, n=12, t=0.07, a0=-180, a1=180)
    cr += s2
    cr += MK.merlons(r, [(0.232 * math.cos(math.radians(a)), 0.232 * math.sin(math.radians(a)), a + 90) for a in np.arange(-90, 270, 45)], 0.108, 0.06, 0.1, H + 0.157)
    kit.add(k + '_crown', stone, cr, blend=0.0, M=MM, color='#a29c8d')
    # the door, up two steps, and two dark windows
    def on(a, z, R, w, h):
        q = math.radians(a)
        return PD.group([PD.slab([(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.75), (w * 0.3, h), (-w * 0.3, h), (-w / 2, h * 0.75)], 0.03, on='xz')], at=(R * math.cos(q), R * math.sin(q), z), turn=(0, 0, a + 90))
    kit.add(k + '_dark', MK.soot(), [on(da, 0.02, rad(0.1) - 0.02, 0.1, dh - 0.02), on(-72, 0.42, 0.168, 0.05, 0.1), on(-125, 0.62, 0.168, 0.05, 0.1)], detail=0.005, M=MM)
    q = math.radians(da)
    ex = [PD.group([MK.block(r, [(-0.085, -0.1), (0.085, -0.1), (0.085, 0.0), (-0.085, 0.0)], -0.01, 0.026, chips=2), MK.block(r, [(-0.075, -0.05), (0.075, -0.05), (0.075, 0.02), (-0.075, 0.02)], 0.026, 0.05, chips=1), MK.block(r, [(-0.085, -0.014), (0.085, -0.014), (0.085, 0.05), (-0.085, 0.05)], dh - 0.008, dh + 0.04, chips=2)], at=(math.cos(q) * rad(0.1), math.sin(q) * rad(0.1), 0), turn=(0, 0, da + 90), blend=0.0)]
    # a stub of the old yard wall
    kit.add(k + '_steps', stone, ex, blend=0.0, M=MM)
    Mw = at_(0.36, -0.03, -24)
    st, co = MK.wall(r, -0.17, 0.26, -0.05, 0.05, lambda x: 0.2 - 0.32 * (x + 0.17) + 0.02 * math.sin(x * 40), ch=0.062, sw=0.11, chips=2)
    kit.add(k + '_yard', stone, st, blend=0.0, M=Mw)
    kit.add(k + '_yard_core', core, co, blend=0.0, detail=0.006, M=Mw)
    # the fire basket, long cold: an iron stalk, hoops, upright straps cut off flat, clinker and ash
    z0 = H + 0.08
    fe = [PD.limb([(0, 0, z0), (0, 0, z0 + 0.2)], 0.03), PD.ball((0, 0, z0 + 0.2), (0.12, 0.12, 0.03), blend=0.006)]
    for z, R in ((z0 + 0.222, 0.075), (z0 + 0.275, 0.098), (z0 + 0.33, 0.115)):
        fe.append(FM.ring(z, R, R, 0.019, 0.012))
    for j in range(9):
        a = TAU * j / 9
        fe.append(PD.limb([(0.05 * math.cos(a), 0.05 * math.sin(a), z0 + 0.2), (0.077 * math.cos(a), 0.077 * math.sin(a), z0 + 0.224), (0.1 * math.cos(a), 0.1 * math.sin(a), z0 + 0.275), (0.116 * math.cos(a), 0.116 * math.sin(a), z0 + 0.335)], 0.015))
    kit.add(k + '_basket', G.steel('watch_iron', color='#5f5a52', rust=1.0, blood=0.0, mud=0.0, seed=8, edge=1.0, dirt=0.5), fe, blend=0.0015, detail=0.0034, M=MM, color='#4a4743')
    cl = []
    for j in range(26):
        a, s = r.uniform(0, TAU), math.sqrt(r.random())
        cl.append(PD.ball((0.08 * s * math.cos(a), 0.08 * s * math.sin(a), z0 + 0.29 + 0.03 * (1 - s) + r.uniform(-0.01, 0.01)), (r.uniform(0.03, 0.05), r.uniform(0.028, 0.045), 0.03), turn=(r.uniform(0, 60), 0, r.uniform(0, 180)), blend=0.002))
    kit.add(k + '_ash', FT.soft('watch_ash', color='#1d1b1a', pale='#6f6a64', seed=8, bump=2.0, edge=0.5, cav='#0a0909'), cl + [PD.ball((0, 0, z0 + 0.265), (0.15, 0.15, 0.09))], blend=0.002, detail=0.0036, M=MM)
    kit.build()
    MK.foot(kit, r, MK.ring_of(r, 12, 0.34, 0.33, 150, 390, c=(0.03, 0.02), size=(0.7, 1.1)) + [(0.58, -0.17, 0.9), (0.42, -0.14, 0.9), (0.28, -0.1, 0.8)], MK.ring_of(r, 6, 0.36, 0.36, 170, 370, c=(0.05, 0.0), size=(0.7, 1.1)) + [(0.5, -0.22, 1.0), (0.62, -0.1, 0.8)])


BUILDERS = {'town': town, 'karsk': karsk, 'ruin': ruin, 'shrine': shrine, 'barrow': barrow, 'battlefield': battlefield, 'watchtower': watchtower}


# scale and a step east/north, so that every piece keeps clear of the frame's edges about the same ground anchor
FIT = {('town', 1): (0.92, -0.01, 0.03), ('town', 2): (0.92, 0.0, 0.045), ('town', 3): (0.91, -0.03, 0.045), ('karsk', 1): (0.92, -0.03, 0.0),
       ('ruin', 2): (0.97, 0.0, 0.035), ('barrow', 1): (0.95, 0.0, 0.03), ('barrow', 2): (0.92, -0.035, 0.0), ('battlefield', 1): (0.92, -0.02, 0.03), ('battlefield', 2): (0.93, 0.0, 0.035)}


def build(v):
    import bpy
    M.set_mode(revenant=False)
    before = set(bpy.context.scene.objects)
    BUILDERS[v['kind']](v.get('n', 1))
    root = T.parent([o for o in bpy.context.scene.objects if o not in before], T.root(v['kind']))
    s, dx, dy = FIT.get((v['kind'], v.get('n', 1)), (1.0, 0.0, 0.0))
    root.scale = (s, s, s)
    root.location.x, root.location.y = dx, dy
    return root
