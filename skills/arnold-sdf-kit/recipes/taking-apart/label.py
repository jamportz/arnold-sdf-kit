"""python3 label.py PICTURE.jpg OUT.jpg: draws the labels on a developed picture. The lines end where labels.json says, so nothing is placed by eye."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); WORDS = {'shield_front': 'Shield', 'inner': 'Inner ring', 'cage': 'Brass cage', 'balls': 'Nine balls', 'outer': 'Outer ring', 'shield_back': 'Shield'}
im = Image.open(sys.argv[1]).convert('RGB'); W, H = im.size; d = ImageDraw.Draw(im); at = json.load(open(HERE + '/labels.json'))
font = ImageFont.load_default(size=round(W / 58)); top = 0.13 * H; ink = (246, 243, 236) if sum(im.resize((1, 1)).getpixel((0, 0))) < 480 else (30, 30, 34)
for name, (x, y) in at.items():
    x, y = x * W, y * H; d.line((x, top + 0.012 * H, x, y - 0.012 * H), fill=ink, width=max(1, round(W / 900))); r = W / 420; d.ellipse((x - r, y - 0.012 * H - r, x + r, y - 0.012 * H + r), fill=ink)
    d.text((x, top), WORDS[name], font=font, fill=ink, anchor='mb')
im.save(sys.argv[2], quality=93)
