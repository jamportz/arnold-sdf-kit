# capt.py : the caption strip over the slow stitch
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CAP = [
    (0.0, 'The needle carries the orange thread down through the cloth.'),
    (4.0, 'As it starts back up, the thread behind it opens into a loop.'),
    (6.4, 'The hook’s point goes through the loop.'),
    (8.6, 'The hook pulls the loop right round the bobbin, one side in front and one behind.'),
    (12.9, 'The loop slips off with the teal thread now inside it, and is pulled up.'),
    (15.9, 'The two threads lock inside the cloth, and the cloth moves on for the next stitch.'),
]
H = 168
BG = (241, 242, 242)
INK = (21, 23, 26)
HOT = (214, 60, 6)
W = 1080
FD = 0.22
F = ImageFont.truetype((HERE + '/common/fonts/hanken-600.ttf'), 43)
G = ImageFont.truetype((HERE + '/common/fonts/hanken-700.ttf'), 84)


def wrap(d, t, w):
    q = t.split()
    best = None
    if d.textlength(t, font=F) <= w:
        return [t]
    for k in range(1, len(q)):  # the break that leaves the two lines most even
        a, b = ' '.join(q[:k]), ' '.join(q[k:])
        m = max(d.textlength(a, font=F), d.textlength(b, font=F))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


def card(i):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((44, H / 2 + 1), str(i + 1), font=G, fill=HOT, anchor='lm')
    L = wrap(d, CAP[i][1], W - 120 - 36)
    y = H / 2 - (len(L) - 1) * 26
    for l in L:
        d.text((120, y), l, font=F, fill=INK, anchor='lm')
        y += 52
    return np.asarray(im)


C = [card(i) for i in range(len(CAP))]


def strip(sec):
    i = max(k for k, (t, _) in enumerate(CAP) if t <= sec + 1e-6)
    f = min((sec - CAP[i][0]) / FD, 1.0) if i else 1.0
    return C[i] if f >= 1 else np.uint8(C[i - 1] * (1 - f) + C[i] * f + 0.5)
