"""A contact sheet of the kept weapon layers: python art/tools/weapon_sheet.py out.png"""
import glob
import os
import sys

from PIL import Image, ImageDraw

W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'weapons')
ps = sorted(glob.glob(W + '/body/*.png')) + sorted(glob.glob(W + '/*.png'))
c = 8
o = Image.new('RGB', (c * 230, (len(ps) + c - 1) // c * 230), (150, 140, 120))
d = ImageDraw.Draw(o)
for i, p in enumerate(ps):
    a = Image.open(p).resize((230, 230))
    o.paste(a, (i % c * 230, i // c * 230), a)
    d.text((i % c * 230 + 4, i // c * 230 + 4), os.path.basename(p)[:-4], fill=(0, 0, 0))
o.save(sys.argv[1])
