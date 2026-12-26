"""python3 make.py [draft]: writes scene.usda. Two parts, two materials, three lamps, a camera."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft = 'draft' in sys.argv; size = (600, 750) if draft else (1200, 1500)
s = new(HERE + '/scene.usda', doc='first-part: two parts, each made by the procedural in node.cpp')

# White plastic with light inside it, copper, and paper for the cove
material(s, '/looks/white', base_color=(0.86, 0.85, 0.83), subsurface_weight=0.6, subsurface_color=(0.93, 0.90, 0.86), subsurface_radius=0.35,
         subsurface_radius_scale=(1.0, 0.6, 0.4), specular_roughness=0.18, coat_weight=0.5, coat_roughness=0.05)
material(s, '/looks/copper', base_color=(0.95, 0.52, 0.34), base_metalness=1.0, specular_roughness=0.22)
material(s, '/looks/paper', base_color=(0.34, 0.37, 0.33), specular_roughness=0.6)

procedural(s, '/thing/body', 'first_part', '/looks/white', matrix((0, 5, 0)), part='body', cell=0.05)
procedural(s, '/thing/ring', 'first_part', '/looks/copper', matrix((0, 5, 0)), part='ring', cell=0.03)

cove(s, '/looks/paper'); studio(s, aim=(0, 5, 0))
camera(s, at=(14, 13, 68), aim=(0, 5.2, 0), fov=17, size=size, fstop=5.6)
render(s, 'first-part.exr', size, draft=draft); s.Save()
