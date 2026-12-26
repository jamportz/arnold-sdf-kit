"""python3 make.py [draft] [new]: writes scene.usda. 'new' is the same bracket on its first day."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft, fresh = 'draft' in sys.argv, 'new' in sys.argv; size = (750, 600) if draft else (1500, 1200); name = 'worn-paint-new' if fresh else 'worn-paint'
s = new(f'{HERE}/{"new" if fresh else "scene"}.usda', doc='worn-paint: paint that goes from the edges first, driven by curvature')

# How far gone the paint is at a point: 0 sound, over 0.5 down to the primer, over 0.75 to the metal
WEAR = '''
shader wear(float bend = 0, float age = 1, output float out = 0) {
    point p = transform("object", P);
    float rough = 0.6 * noise("perlin", p * 1.3) + 0.3 * noise("perlin", p * 5.1) + 0.15 * noise("perlin", p * 19.0);      // chips: large, small, tiny
    float edge = smoothstep(1.0, 14.0, bend);                       // sharp outside edges go first
    float knocks = smoothstep(0.36, 0.50, noise("perlin", p * 2.3 + 7.0)) * smoothstep(-0.10, 0.25, noise("perlin", p * 11.0));
    out = clamp(age * (0.95 * edge + 1.15 * rough + 0.55 * knocks), 0, 1);
}'''
COLOUR = '''
shader paint_colour(float gone = 0, float bend = 0, float age = 1, output color out = 0) {
    point p = transform("object", P); normal n = normalize(transform("world", N));
    color paint = color(0.055, 0.155, 0.135) * (1 + 0.10 * noise("perlin", p * 0.7));
    float dirt = age * (0.75 * smoothstep(0.4, 2.0, -bend) + 0.12 * smoothstep(0.1, 0.5, noise("perlin", p * 1.9)));      // hollows hold grime
    float dust = age * 0.22 * smoothstep(0.5, 1.0, n[1]);                                                                // and what faces up, dust
    out = mix(mix(paint, color(0.030, 0.022, 0.016), clamp(dirt, 0, 1)), color(0.34, 0.30, 0.25), dust);
    if (gone > 0.50) out = color(0.36, 0.115, 0.055);               // red primer
    if (gone > 0.60) out = color(0.56, 0.54, 0.51);                 // steel
}'''
METAL = 'shader is_metal(float gone = 0, output float out = 0) { out = gone > 0.60; }'
ROUGH = 'shader paint_rough(float gone = 0, float age = 1, output float out = 0) { out = gone > 0.60 ? 0.34 : gone > 0.50 ? 0.7 : mix(0.20, 0.34 + 0.12 * noise("perlin", transform("object", P) * 3.0), age); }'
age = 0.0 if fresh else 1.0
material(s, '/looks/paint', nodes={
    'bend': ('float', 'user_data_float', dict(attribute='curvature', default=0.0)),
    'gone': ('float', 'osl', dict(code=WEAR, bend='@bend', age=age)),
    'colour': ('color', 'osl', dict(code=COLOUR, gone='@gone', bend='@bend', age=age)),
    'metal': ('float', 'osl', dict(code=METAL, gone='@gone')),
    'rough': ('float', 'osl', dict(code=ROUGH, gone='@gone', age=age))},
    base_color='@colour', base_metalness='@metal', specular_roughness='@rough')
material(s, '/looks/steel', base_color=(0.60, 0.59, 0.57), base_metalness=1.0, specular_roughness=0.28)
material(s, '/looks/bronze', base_color=(0.80, 0.50, 0.24), base_metalness=1.0, specular_roughness=0.24)
material(s, '/looks/paper', base_color=(0.50, 0.46, 0.40), specular_roughness=0.6)

cell = 0.05 if draft else 0.03
procedural(s, '/bracket/casting', 'bracket_part', '/looks/paint', part='bracket', cell=cell)
procedural(s, '/bracket/bush', 'bracket_part', '/looks/bronze', part='bush', cell=cell)
for i, (x, z) in enumerate(((-4.5, 2), (4.5, 2), (-4.5, -2), (4.5, -2))):
    a = np.radians((17, 41, 5, 28)[i])                              # nobody lines up the heads
    procedural(s, f'/bracket/bolt_{i}', 'bracket_part', '/looks/steel', matrix((x, 1.20, z), (np.cos(a), 0, np.sin(a)), (0, 1, 0), (-np.sin(a), 0, np.cos(a))), part='bolt', cell=cell)

cove(s, '/looks/paper'); studio(s, aim=(0, 4, 0), window=12.0)
camera(s, at=(27, 24, 58), aim=(0.1, 4.1, 0), fov=12.2, size=size, fstop=8)
render(s, name + '.exr', size, draft=draft); s.Save()
