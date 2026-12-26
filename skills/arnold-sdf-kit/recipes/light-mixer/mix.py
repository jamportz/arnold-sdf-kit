"""python3 mix.py IN.exr OUT.jpg window=1 sun=0.2 strip=2:ff8040 [stops=0.3]: relights a finished picture. Each lamp has its own layer, and light adds up.

name=how much, or name=how much:colour. A lamp you don't name stays as it was."""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../../lib')
from develop import layers, rgb, save, view

source, out, *asked = sys.argv[1:]; L = layers(source); want = dict(a.split('=') for a in asked); stops = float(want.pop('stops', 0))
lamps = sorted({m[1] for k in L if (m := re.match(r'RGBA_(?!dn)(\w+?)(\.[RGBA])?$', k)) and not m[1].endswith('_dn')})
unknown = set(want) - set(lamps)
if unknown or not lamps: raise SystemExit(f'no lamp called {", ".join(unknown)}; there are: {", ".join(lamps) or "no light groups in this file"}')

total = 0
for lamp in lamps:
    much, _, colour = want.get(lamp, '1').partition(':'); c = np.ones(3)
    if colour: c = (np.array([int(colour[i:i + 2], 16) for i in (0, 2, 4)]) / 255) ** 2.2; c = c / max(c @ [0.2126, 0.7152, 0.0722], 1e-3)      # the hue only, not darker
    total = total + rgb(L, 'RGBA_' + lamp) * float(much) * c.astype(np.float32)
save(view(total * 2 ** stops), out); print('lamps:', ', '.join(f'{n} {want.get(n, "1")}' for n in lamps))
