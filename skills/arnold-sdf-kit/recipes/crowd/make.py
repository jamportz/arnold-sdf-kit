"""python3 make.py [draft]: writes scene.usda. Four ducks, and 3,000 more like them."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft = 'draft' in sys.argv; size = (960, 540) if draft else (1920, 1080); COUNT, STEP = 3000, 7.8
s = new(HERE + '/scene.usda', doc='crowd: a few are made, the rest are instances')

# All ducks share one material. The shader works out which place on the floor it stands in, and takes a colour from that
PLACE = f'''
shader by_place(output color out = 0) {{
    float j = floor(P[2] / {STEP} + 0.5), i = floor(P[0] / {STEP} - 0.5 * mod(j, 2) + 0.5), h = cellnoise(i + 0.5, j + 0.5);
    color dye = h < 0.70 ? color(0.86, 0.50, 0.025) : h < 0.80 ? color(0.72, 0.09, 0.05) : h < 0.90 ? color(0.06, 0.28, 0.42) : color(0.78, 0.74, 0.68);
    out = dye * (0.90 + 0.2 * cellnoise(i + 9.5, j + 3.5));
}}'''
material(s, '/looks/duck', nodes={'dye': ('color', 'osl', dict(code=PLACE))}, base_color='@dye', subsurface_weight=0.25, subsurface_color='@dye', subsurface_radius=0.3, specular_roughness=0.24)
material(s, '/looks/bill', base_color=(0.80, 0.22, 0.03), specular_roughness=0.3)
material(s, '/looks/eye', base_color=(0.01, 0.01, 0.012), specular_roughness=0.08)
material(s, '/looks/paper', base_color=(0.30, 0.42, 0.45), specular_roughness=0.35)

# The ones that are really made. They stand at the origin, out of the picture under the floor, and only lend their shape
PARTS = [('body', '/looks/duck'), ('bill', '/looks/bill'), ('eyes', '/looks/eye')]; KINDS = 4
for k in range(KINDS):
    UsdGeom.Xform.Define(s, f'/made/duck_{k}'); place(s.GetPrimAtPath(f'/made/duck_{k}'), matrix((0, -50, 0)))
    for part, look in PARTS: procedural(s, f'/made/duck_{k}/{part}', 'duck_part', look, part=part, tip=0.10 * k, bill=0.30 + 0.06 * k, cell=0.12 if draft else 0.07)

rng = np.random.default_rng(3); at, turned, like = [], [], []
cells = sorted(((i, j) for i in range(-45, 46) for j in range(-75, 1)), key=lambda c: (c[0] * 0.95) ** 2 + (c[1] * 0.75) ** 2)[:COUNT]
for i, j in cells:
    at.append((STEP * i + float(rng.uniform(-0.35, 0.35)) + 0.5 * STEP * (j % 2), 0.0, STEP * j + float(rng.uniform(-0.35, 0.35))))
    turned.append(float(np.clip(rng.normal(-28, 7), -42, -16))); like.append(int(rng.integers(KINDS)))
odd = cells.index((-1, -3)); turned[odd] = 12.0; at[odd] = (STEP * -0.5, 0.0, STEP * -3)                     # one of them has seen you
procedural(s, '/crowd', 'many', of=[f'/made/duck_{k}' for k in range(KINDS)], parts=[p for p, _ in PARTS], like=like, at=at, turned=turned)

block(s, '/floor', (-2000, -1, -3000), (2000, 0, 400), '/looks/paper')
lamp(s, 'window', at=(-260, 210, 80), aim=(0, 0, -120), size=(220, 220), radiance=9.0, colour=kelvin(5600))
lamp(s, 'sun', at=(-420, 260, -330), aim=(0, 0, -100), size=(50, 50), radiance=170.0, colour=kelvin(4700))
lamp(s, 'strip', at=(0, 420, -350), aim=(0, 0, -250), size=(900, 500), radiance=1.3, colour=kelvin(7000))
EYE = (6, 40, 62); f = at[odd]; camera(s, at=EYE, aim=(-2, 0, -24), fov=22, size=size, fstop=4.0, focus=float(np.linalg.norm(np.array(EYE) - np.array(f) - (0, 4, 2))))
render(s, 'crowd.exr', size, draft=draft); s.Save(); print(COUNT, 'ducks;', len(PARTS) * COUNT, 'instances of', KINDS * len(PARTS), 'meshes')
