#!/usr/bin/env python3
"""Make the battlefield's ground: seamless top-down textures, one per kind of earth, and the march map's sheets.

    .bvenv/bin/python art/tools/ground.py                 # every sheet -> art/renders/ground/*.webp
    .bvenv/bin/python art/tools/ground.py heath map_hills # just those (edge and ui_grain are names too)
    .bvenv/bin/python art/tools/ground.py --draft         # a quick look: fewer samples, half size
    .bvenv/bin/python art/tools/ground.py --keep          # don't render again: finish the pictures already in raw/
    .bvenv/bin/python art/tools/ground.py --sheet out.png # a contact sheet of them all
    .bvenv/bin/python art/tools/ground.py --wrap out.png  # every sheet laid 2 x 2, to look for the seam

A texture is SPAN (8) tiles square and wraps on both axes: the game lays one sheet under the whole field and each tile
shows its own window of it, so no two neighbouring tiles repeat. The relief is modelled in 3D Builds and rendered from
straight above by art/blender/ground3d.py, a little past each edge; this script fades each edge into the other side's
overlap, brings the sheet to the colour and quiet it must have (LOOK), and writes it. Ground is a stage for the figures,
never louder than them: a sheet busier than LIMIT times its old self is calmed about its own average.
The interface's grain stays numeric: at a sixth of full strength, over panels, modelled relief could not be seen.
This file itself needs numpy and Pillow only; the rendering runs in the same Python as a program of its own.
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'art', 'renders', 'ground')
RAW = os.path.join(OUT, 'raw')
SPAN = 8            # tiles across a texture
PX = 1024           # 128 px a tile: enough for a 2x display at the default zoom
PAD = 32            # pixels rendered past each edge (ground3d.py)
MAP_PX = 320        # a march-map sheet
EDGE_PX = 192       # an edge mask: one tile
LUM = np.array([0.299, 0.587, 0.114], np.float32)
LIMIT = 1.2

# what each sheet must average (R, G, B) and how far its brightness ranges (standard deviation), 0..255: measured on the
# painted sheets these replace, which the game's light, fog and figures were balanced against
LOOK = {
    'heath': ((43.6, 41.6, 25.5), 13.12), 'forest': ((30.2, 30.6, 17.9), 11.00), 'marsh': ((35.8, 38.9, 24.7), 10.13),
    'stony': ((50.4, 47.6, 36.8), 18.27), 'dirt': ((53.8, 46.4, 27.8), 14.01), 'ashen': ((39.8, 36.4, 40.4), 12.98),
    'grave': ((36.2, 38.6, 24.4), 11.44), 'flag': ((56.6, 53.7, 47.9), 14.25), 'road': ((75.8, 65.6, 47.1), 13.69),
    'mire': ((25.1, 28.2, 19.9), 14.01), 'water': ((18.4, 28.8, 34.4), 8.66), 'planks': ((69.6, 55.4, 38.2), 15.73),
    'chasm': ((7.1, 8.4, 10.2), 3.09), 'blight': ((42.6, 32.2, 54.5), 29.23),
    'map_plains': ((71.7, 68.5, 46.7), 13.61), 'map_forest': ((38.6, 46.1, 25.3), 10.15), 'map_hills': ((89.3, 79.0, 57.4), 17.89),
    'map_marsh': ((41.1, 50.0, 38.3), 14.90), 'map_mountain': ((82.4, 78.8, 70.2), 25.71), 'map_blight': ((73.5, 54.8, 96.9), 18.29),
    'map_setl': ((96.8, 80.9, 47.6), 14.34),
}
VEIL = (185.2, 29.9)        # how much of what is under it the Blight's stain covers: mean and range of its alpha
COVER = {'n': 52.4, 'e': 52.0, 's': 47.0, 'w': 54.7}       # and an edge mask, of its tile: the mean of its alpha
NAMES = list(LOOK) + ['edge', 'ui_grain']


# ================================================================ noise that wraps (ground3d.py lays the pieces by it)
def fbm(rng, beta=2.0, lo=1.0, hi=None, n=PX):
    """Periodic fractal noise in 0..1: white noise with a 1/f^beta spectrum, band-limited to [lo, hi] cycles."""
    f = np.fft.fft2(rng.standard_normal((n, n)))
    fy = np.fft.fftfreq(n)[:, None] * n
    fx = np.fft.fftfreq(n)[None, :] * n
    r = np.sqrt(fx * fx + fy * fy)
    amp = np.where(r > 0, 1.0 / np.maximum(r, 1e-6) ** (beta / 2.0), 0.0)
    amp = np.where(r < lo, 0.0, amp)
    if hi:
        amp = amp * np.exp(-(r / hi) ** 4)
    v = np.real(np.fft.ifft2(f * amp))
    v -= v.min()
    return (v / max(v.max(), 1e-9)).astype(np.float32)


def norm(v):
    v = v - v.min()
    return v / max(float(v.max()), 1e-9)


def smooth(lo, hi, v):
    d = hi - lo                      # lo > hi runs the step the other way (1 below hi, 0 above lo)
    t = np.clip((v - lo) / (d if abs(d) > 1e-9 else 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ================================================================ from a rendered picture to a sheet
def raw(name, suffix=''):
    """The rendered picture, brought to full size (a draft is half) as floats 0..255."""
    im = Image.open(os.path.join(RAW, f'{name}{suffix}.png')).convert('RGB')
    n = PX + 2 * PAD
    if im.size[0] != n:
        im = im.resize((n, n), Image.LANCZOS)
    return np.asarray(im, np.float32)


def join(a):
    """Cut the overlap off, the sheet's first PAD rows and columns fading out of what was rendered past the far side."""
    w = np.linspace(1.0, 0.0, PAD, endpoint=False, dtype=np.float32)
    for _ in range(2):
        b = a[PAD:PAD + PX].copy()
        k = w.reshape((-1,) + (1,) * (a.ndim - 1))
        b[:PAD] = a[PAD + PX:] * k + b[:PAD] * (1 - k)
        a = b.swapaxes(0, 1)
    return a


def shrink(a, px):
    """Resize a sheet so that it still wraps."""
    k = PX // 16
    a = np.pad(a, ((k, k), (k, k), (0, 0)), mode='wrap')
    q = px / PX
    m = int(round((PX + 2 * k) * q))
    e = int(round(k * q))
    im = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).resize((m, m), Image.LANCZOS)
    return np.asarray(im, np.float32)[e:e + px, e:e + px]


def spread(a):
    return float((a @ LUM).std())


def grade(a, look):
    """The sheet at the average colour it must have, and no busier than it may be."""
    mean, sd = np.array(look[0], np.float32), look[1]
    for _ in range(6):               # clipping moves the average a little: settle it
        a = np.clip(a * (mean / np.maximum(a.reshape(-1, 3).mean(0), 0.5)), 0, 255)
        s = spread(a)
        if s > sd * LIMIT:
            a = np.clip(mean + (a - mean) * (sd * LIMIT / s), 0, 255)
    return a


def soften(a, r):
    """A 0..1 field blurred (in eight bits: that is all Pillow blurs)."""
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'L')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def veil(px):
    """How far the Blight covers: most where its light breaks through, least on thin crust, and fading over the field."""
    g = join(raw('blight', '.glow'))[..., 2]
    g = soften(np.pad(g, 24, mode='wrap') / 255, 3.5)[24:-24, 24:-24] * 255
    a = 0.71 * fbm(np.random.default_rng(26), 2.4, 2, 18) + np.clip(g / max(float(np.quantile(g, 0.98)), 1.0), 0, 1)
    a = (a - a.mean()) / a.std() * VEIL[1] + VEIL[0]
    a = np.clip(a, 0, 0.92 * 255)
    return a + (VEIL[0] - a.mean())


def finish(name):
    a = join(raw(name))
    if name.startswith('map_'):
        a = shrink(a, MAP_PX)
    a = grade(a, LOOK[name])
    if name == 'blight':
        a = np.concatenate([a, veil(PX)[..., None]], -1)
    return a


def edges():
    """The ragged edge one ground takes when it runs over its neighbour: an alpha mask per side (the paint is opaque on
    that side of the tile and breaks up toward the middle). The game masks a window of the neighbour's own texture.
    Four strips of clods and grass were rendered, each a tile long and joining itself; here their outline is kept, the
    crumbs softened, a thin dust laid past them so that nothing looks cut out."""
    im = Image.open(os.path.join(RAW, 'edge.png')).getchannel('A')
    n = (SPAN + 2 * PAD / PX * SPAN) * EDGE_PX
    al = np.asarray(im.resize((int(round(n)),) * 2, Image.LANCZOS), np.float32) / 255.0
    al = np.pad(al, ((0, EDGE_PX), (0, 0)))
    p = int(round(PAD * EDGE_PX * SPAN / PX))
    out = {}
    for i, side in enumerate('nesw'):
        k = EDGE_PX // 2
        strip = al[:, p + EDGE_PX * 3 - k:p + EDGE_PX * 4 + k]
        top = p + (2 * i + 1) * EDGE_PX         # then deeper into the strip, or less, until it covers what it must
        top += min(range(-24, 40), key=lambda d: abs(strip[top + d:top + d + EDGE_PX, k:-k].mean() * 255 - COVER[side]))
        a = strip[top - k:top + EDGE_PX + k].copy()
        a[:k] = 1.0
        a = (0.62 * soften(a, 1.1) + 0.38 * soften(a, 7.0))[k:-k, k:-k]
        out[side] = {'n': a, 's': a[::-1], 'w': a.T, 'e': a.T[:, ::-1]}[side]
    return out


def ui_grain(px=256):
    """The interface's own surface: a faint worn-leather grain laid over every panel (RGBA, mostly transparent)."""
    rng = np.random.default_rng(51)
    v = norm(fbm(rng, 1.6, 6, 120, n=px) * 0.7 + fbm(rng, 2.4, 1, 10, n=px) * 0.3)
    lum = np.where(v > 0.5, 1.0, 0.0).astype(np.float32)           # light flecks and dark pores
    return np.stack([lum * 0.93, lum * 0.86, lum * 0.72, np.abs(v - 0.5) * 2 * 0.16], -1) * 255


# ================================================================ writing and looking
def write(dst, a, **k):
    a8 = (np.clip(a, 0, 255) + 0.5).astype(np.uint8)
    im = Image.fromarray(a8, 'RGBA' if a8.shape[2] == 4 else 'RGB')
    im.save(dst, 'WEBP', method=6, exact=True, **k)
    return f'{dst}  {os.path.getsize(dst) / 1024:.0f} KB'


def seam(name):
    """How far the two pictures of the same ground, one at each side of the sheet, disagree where they are faded together:
    the average difference in brightness, 0..255. Nothing but the render's own noise if the pieces were laid right."""
    v, e = raw(name) @ LUM, PX + PAD
    return max(float(np.abs(v[:, PAD:2 * PAD] - v[:, e:]).mean()), float(np.abs(v[PAD:2 * PAD] - v[e:]).mean()))


def flatten(a, under=(59, 58, 38)):
    return a if a.shape[2] == 3 else a[..., :3] * a[..., 3:] / 255 + np.array(under, np.float32) * (1 - a[..., 3:] / 255)


def contact(path, made, wrap=False, k=384):
    names = list(made)
    sh = Image.new('RGB', (k * 4, k * ((len(names) + 3) // 4)), (10, 9, 7))
    for i, n in enumerate(names):
        rgb = np.clip(flatten(made[n]), 0, 255).astype(np.uint8)
        if wrap:                     # the join runs through the middle of the picture
            im = Image.fromarray(np.tile(rgb, (2, 2, 1))).resize((k, k), Image.LANCZOS)
        else:
            im = Image.fromarray(rgb).crop((0, 0, min(k, rgb.shape[1]), min(k, rgb.shape[0]))).resize((k, k), Image.LANCZOS)
        x, y = (i % 4) * k, (i // 4) * k
        sh.paste(im, (x, y))
        ImageDraw.Draw(sh).text((x + 6, y + 4), n, fill=(232, 217, 160))
    sh.save(path)
    print(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--keep', action='store_true', help='finish the pictures already rendered')
    ap.add_argument('--draft', action='store_true')
    ap.add_argument('--sheet', metavar='PNG')
    ap.add_argument('--wrap', metavar='PNG')
    ap.add_argument('--quality', type=int, default=82)
    a = ap.parse_args()
    names = a.names or NAMES
    for n in names:
        if n not in NAMES:
            sys.exit(f'no such ground: {n} (have {", ".join(NAMES)})')
    lay = [n for n in names if n != 'ui_grain']
    if lay and not a.keep:
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'art', 'blender', 'ground3d.py'), *lay] + ['--draft'] * a.draft, stdin=subprocess.DEVNULL)
        if r.returncode:
            sys.exit(r.returncode)
    os.makedirs(a.out, exist_ok=True)
    made = {}
    for n in names:
        if n == 'ui_grain':
            print(write(os.path.join(a.out, 'ui_grain.webp'), ui_grain(), quality=80))
        elif n == 'edge':
            for side, m in edges().items():
                m = np.dstack([np.full((EDGE_PX, EDGE_PX, 3), 255, np.float32), m * 255])
                print(write(os.path.join(a.out, f'ground_edge_{side}.webp'), m, lossless=True), f' covers {m[..., 3].mean():.1f}/255')
        else:
            m = made[n] = finish(n)
            far = np.abs(m[..., :3].reshape(-1, 3).mean(0) / np.array(LOOK[n][0]) - 1).max()
            print(write(os.path.join(a.out, f'{n if n.startswith("map_") else "ground_" + n}.webp'), m, quality=80 if n.startswith('map_') else a.quality),
                  f' colour within {far * 100:.1f}%, range x{spread(m[..., :3]) / LOOK[n][1]:.2f}, join off by {seam(n):.2f}', flush=True)
    if a.sheet:
        contact(a.sheet, made)
    if a.wrap:
        contact(a.wrap, made, wrap=True)


if __name__ == '__main__':
    main()
