"""python3 make.py [draft]: writes scene.usda. Six tiles, one operation each."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft = 'draft' in sys.argv; size = (900, 640) if draft else (1800, 1280)
s = new(HERE + '/scene.usda', doc='shaping: what each operation in sdf.h does to a face')
material(s, '/looks/clay', base_color=(0.80, 0.78, 0.74), specular_roughness=0.38)
material(s, '/looks/paper', base_color=(0.17, 0.20, 0.22), specular_roughness=0.6)

for i, tile in enumerate(('weld', 'cut', 'blend', 'pocket', 'seam', 'ringed')):
    at = (9.4 * (i % 3 - 1), 14.4 - 9.4 * (i // 3), 0)
    procedural(s, '/tiles/' + tile, 'shaping_tile', '/looks/clay', matrix(at), tile=tile, cell=0.05 if draft else 0.03)
block(s, '/wall', (-200, -200, -4), (200, 200, -1.3), '/looks/paper')

aim = (0, 9.7, 0); studio(s, aim, scale=1.6, window=4.0, sun=330.0, strip=8.0)
camera(s, at=(7, 13, 110), aim=aim, fov=10.9, size=size)
render(s, 'shaping.exr', size, draft=draft); s.Save()
