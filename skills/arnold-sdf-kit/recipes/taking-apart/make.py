"""python3 make.py [draft] [together | drawing]: writes scene.usda, and labels.json, which says where each part lands in the picture."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *
import json

draft, together, drawing = ('draft' in sys.argv, 'together' in sys.argv, 'drawing' in sys.argv); size = (960, 600) if draft else (1920, 1200)
variant = '-together' if together else '-drawing' if drawing else ''; apart = 0.0 if together else 1.0
s = new(f'{HERE}/{variant[1:] or "scene"}.usda', doc='taking-apart: a bearing, pulled apart along the line it goes together on')

if drawing:      # the same model as a line drawing: a flat colour, with a line wherever the surface turns or ends
    look = lambda n, c, **k: material(s, '/looks/' + n, 'toon', base=0.0, specular=0.0, emission=1.0, emission_color=c, edge_color=(0.04, 0.04, 0.05), edge_width_scale=1.0, angle_threshold=35.0)
    look('steel', (0.86, 0.88, 0.89)); look('polished', (0.97, 0.97, 0.97)); look('brass', (0.93, 0.72, 0.36)); look('shield', (0.70, 0.74, 0.77)); material(s, '/looks/paper', 'flat', color=(1.0, 1.0, 1.0))
else:
    material(s, '/looks/steel', base_color=(0.60, 0.60, 0.60), base_metalness=1.0, specular_roughness=0.26)
    material(s, '/looks/polished', base_color=(0.70, 0.70, 0.70), base_metalness=1.0, specular_roughness=0.06)
    material(s, '/looks/brass', base_color=(0.86, 0.58, 0.24), base_metalness=1.0, specular_roughness=0.24)
    material(s, '/looks/shield', base_color=(0.50, 0.51, 0.53), base_metalness=1.0, specular_roughness=0.34)
    material(s, '/looks/paper', base_color=(0.44, 0.42, 0.39), specular_roughness=0.5)

# Every part: its look, where it belongs, and how far along the axis it goes when the bearing is taken apart
AXIS, CENTRE, cell = np.array((1.0, 0, 0)), np.array((0, 3.0 if together else 5.2, 0)), 0.04 if draft and not drawing else 0.02
PARTS = {'shield_front': ('shield', 'shield', 0.76, 9.2), 'inner': ('inner', 'steel', 0, 5.6), 'cage': ('cage', 'brass', 0, 2.4),
         'outer': ('outer', 'steel', 0, -4.6), 'shield_back': ('shield', 'shield', -0.76, -8.4)}
where = lambda home, away: CENTRE + AXIS * (home + apart * away)
for name, (part, look_, home, away) in PARTS.items():
    flip = -1.0 if name == 'shield_back' else 1.0
    procedural(s, '/bearing/' + name, 'bearing_part', '/looks/' + look_, matrix(where(home, away), AXIS * flip, (0, 1, 0), (0, 0, flip)), part=part, cell=cell)
for i in range(9):
    a = 2 * np.pi * i / 9; off = np.array((0, np.sin(a), np.cos(a))) * 2.05
    procedural(s, f'/bearing/ball_{i}', 'bearing_part', '/looks/polished', matrix(where(0, -1.0) + off), part='ball', cell=cell)

camera(s, at=(38, 21, 62), aim=(0, 2.6 if together else 4.5, 0), fov=7.5 if together else 10.8, size=size, fstop=0.0 if drawing else 16.0)
if drawing:
    block(s, '/paper', (-300, -300, -300), (300, 300, -290), '/looks/paper')
    render(s, f'taking-apart{variant}.exr', size, groups=(), denoise=False, filter='contour_filter', width=3.0, draft=draft, AA_samples=5, enable_adaptive_sampling=False)
else:
    cove(s, '/looks/paper'); studio(s, aim=(0, 4, 0), scale=1.3, window=9.0, sun=160.0); render(s, f'taking-apart{variant}.exr', size, draft=draft)
s.Save()

# Where each label's line should end: the top of the part, as a fraction of the picture
labels = {name: on_picture(s, where(home, away) + np.array((0, {'outer': 2.98, 'cage': 2.4, 'inner': 1.62}.get(name, 2.48), 0))) for name, (_, _, home, away) in PARTS.items()}
labels['balls'] = on_picture(s, where(0, -1.0) + np.array((0, 2.05 * np.cos(np.pi / 18) + 0.6, 0)))
json.dump({k: [round(float(x), 4) for x in v] for k, v in labels.items()}, open(f'{HERE}/labels.json', 'w'), indent=1)
