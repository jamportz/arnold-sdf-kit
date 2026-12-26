"""python3 make.py [draft] [wrong]: writes scene.usda. 'wrong' is the same glass with the priorities ignored, to compare."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft, wrong = 'draft' in sys.argv, 'wrong' in sys.argv; size = (600, 750) if draft else (1200, 1500); name = 'nested-glass-wrong' if wrong else 'nested-glass'
s = new(f'{HERE}/{"wrong" if wrong else "scene"}.usda', doc='nested-glass: four clear materials, one inside another')

def clear(name, ior, priority, tint=(1, 1, 1), depth=0.0):
    """tint: the colour of white light after `depth` centimetres of it."""
    material(s, '/looks/' + name, base_weight=0.0, transmission_weight=1.0, specular_roughness=0.0, specular_ior=ior,
             transmission_color=tint, transmission_depth=depth, dielectric_priority=priority)

# Where two overlap, the higher priority is the one that is really there
clear('glass', 1.52, 4, (0.93, 0.975, 0.955), 6.0)
clear('air', 1.0, 3)
clear('ice', 1.31, 2, (0.93, 0.975, 1.0), 9.0)
clear('water', 1.333, 1, (0.90, 0.965, 0.98), 24.0)
for part in ('glass', 'water', 'ice', 'air'): procedural(s, '/drink/' + part, 'iced_water', '/looks/' + part, part=part, cell=0.04 if draft else 0.025)

material(s, '/looks/paper', base_color=(0.62, 0.36, 0.27), specular_roughness=0.5)
cove(s, '/looks/paper'); studio(s, aim=(0, 5, 0), window=11.0)
lamp(s, 'glow', at=(6, 22, -48), aim=(0, 5, 0), size=(26, 26), radiance=9.0, colour=kelvin(4600))       # behind it: glass is lit by what is seen through it
camera(s, at=(10, 17, 66), aim=(0, 4.7, 0), fov=13, size=size, fstop=11)
render(s, name + '.exr', size, groups=(), draft=draft, dielectric_priorities=not wrong, GI_transmission_depth=24, GI_specular_depth=6, GI_total_depth=28); s.Save()
