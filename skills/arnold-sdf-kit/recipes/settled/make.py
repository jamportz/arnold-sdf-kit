"""python3 make.py [draft]: writes scene.usda from settled.json. Run settle.py first to drop them again."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *
import json

draft = 'draft' in sys.argv; size = (750, 600) if draft else (1500, 1200)
s = new(HERE + '/scene.usda', doc='settled: 110 dice, where a physics simulation left them')
def plastic(name, colour): material(s, '/looks/' + name, base_color=colour, subsurface_weight=0.35, subsurface_color=colour, subsurface_radius=0.12, specular_roughness=0.14, coat_weight=0.4, coat_roughness=0.04)
plastic('ivory', (0.84, 0.79, 0.68)); plastic('red', (0.55, 0.022, 0.018)); plastic('green', (0.02, 0.17, 0.10))
material(s, '/looks/ink', base_color=(0.012, 0.012, 0.014), specular_roughness=0.3); material(s, '/looks/white', base_color=(0.85, 0.84, 0.80), specular_roughness=0.3)
material(s, '/looks/leather', base_color=(0.075, 0.032, 0.016), specular_roughness=0.38); material(s, '/looks/felt', base_color=(0.045, 0.075, 0.10), fuzz_weight=0.6, fuzz_color=(0.2, 0.3, 0.4), specular_roughness=0.8)
material(s, '/looks/paper', base_color=(0.42, 0.37, 0.31), specular_roughness=0.55)

rng = np.random.default_rng(2)
for i, d in enumerate(json.load(open(HERE + '/settled.json'))):
    kind = ('ivory', 'ivory', 'ivory', 'red', 'green')[rng.integers(5)]; m = matrix(d['at'], *d['axes'])
    for part, look in (('die', kind), ('pips', 'ink' if kind == 'ivory' else 'white')): procedural(s, f'/dice/{part}_{i}', 'die_part', '/looks/' + look, m, part=part, cell=0.035 if draft else 0.02)

block(s, '/tray/floor', (-7.6, -0.3, -6.1), (7.6, 0, 6.1), '/looks/felt')
for n, lo, hi in (('left', (-7.8, -0.3, -6.3), (-7.0, 2.6, 6.3)), ('right', (7.0, -0.3, -6.3), (7.8, 2.6, 6.3)), ('back', (-7.0, -0.3, -6.3), (7.0, 2.6, -5.5)), ('front', (-7.0, -0.3, 5.5), (7.0, 2.6, 6.3))): block(s, '/tray/' + n, lo, hi, '/looks/leather')
block(s, '/table', (-300, -1.3, -300), (300, -0.3, 300), '/looks/paper')
studio(s, aim=(0, 2, 0), window=10.0, sun=330.0); camera(s, at=(17, 42, 50), aim=(0, 1.4, 0.2), fov=16.5, size=size, fstop=8)
render(s, 'settled.exr', size, draft=draft); s.Save()
