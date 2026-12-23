"""Set new renders beside the sprites the game ships, armed as they will be, large and at the game's sizes.

    .bvenv/bin/python art/tools/preview.py out.png foe_brigand_1_m foe_brigand_1_f      # from art/renders/<asset>/
    .bvenv/bin/python art/tools/preview.py out.png fighter_m --body                       # a body layer (layers/)

Each row: the old sprite and the new one, zoomed; then both at 60 and 45 px, the size a player sees them (shown 3x).
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import arm  # noqa: E402

ART = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
GROUND = (52, 47, 36, 255)


def on_ground(im, box, size):
    bg = Image.new('RGBA', im.size, GROUND)
    bg.alpha_composite(im)
    return bg.crop(box).resize(size, Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('names', nargs='+')
    ap.add_argument('--body', action='store_true')
    ap.add_argument('--renders', default=os.path.join(ART, 'renders'))
    a = ap.parse_args()
    H = 560
    sh = Image.new('RGBA', (2 * H + 380, H * len(a.names)), (20, 18, 15, 255))
    d = ImageDraw.Draw(sh)
    for r, n in enumerate(a.names):
        hits = glob.glob(f'{a.renders}/*/{"layers/" if a.body else ""}{n}.png')
        old = f'{ART}/sprites/{"body/" if a.body else ""}{n}.webp'
        ims = [Image.open(old).convert('RGBA') if os.path.exists(old) else None, arm(Image.open(hits[0]).convert('RGBA').resize((384, 384), Image.LANCZOS), hits[0]) if hits else None]
        for i, im in enumerate(ims):
            if im is None:
                continue
            sh.paste(on_ground(im, (32, 0, 352, 320), (H, H)), (i * H, r * H))
            for k, px in enumerate((60, 45)):
                s = im.resize((px, px), Image.LANCZOS)
                sh.paste(on_ground(s, (0, 0, px, px), (180, 180)).resize((180, 180), Image.NEAREST), (2 * H + 8 + i * 186, r * H + 8 + k * 190))
        d.text((8, r * H + 8), n + '   old | new', fill=(230, 220, 200, 255))
    sh.convert('RGB').save(a.out)
    print(a.out)


if __name__ == '__main__':
    main()
