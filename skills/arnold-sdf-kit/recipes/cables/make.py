"""python3 make.py [draft]: writes scene.usda. Two boxes, and hoses that each run from one named port to another."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft = 'draft' in sys.argv; size = (840, 600) if draft else (1680, 1200)
s = new(HERE + '/scene.usda', doc='cables: every hose is plugged in at both ends')
material(s, '/looks/orange', base_color=(0.72, 0.17, 0.025), specular_roughness=0.32, coat_weight=0.3, coat_roughness=0.1)
material(s, '/looks/grey', base_color=(0.20, 0.21, 0.22), specular_roughness=0.35)
material(s, '/looks/steel', base_color=(0.62, 0.61, 0.59), base_metalness=1.0, specular_roughness=0.25)
material(s, '/looks/rubber', base_color=(0.022, 0.022, 0.024), specular_roughness=0.42)
material(s, '/looks/braid', nodes={'tint': ('float', 'user_data_float', dict(attribute='tint', default=0.0)),
    'metal': ('color', 'osl', dict(code='shader wire(float tint = 0, output color out = 0) { out = tint > 0.5 ? color(0.62, 0.61, 0.60) : color(0.03); }', tint='@tint'))},
    base_color='@metal', base_metalness=1.0, specular_roughness=0.3)
material(s, '/looks/paper', base_color=(0.42, 0.44, 0.42), specular_roughness=0.6)

# Two boxes. Each has three ports on its front, and their names are all a hose needs to know
cell = 0.05 if draft else 0.03; PORTS = {}; rng = np.random.default_rng(4)
for box_, at, look, turn in (('pump', (-9.0, 2.5, 0), '/looks/orange', 24.0), ('valve', (9.0, 2.5, 0), '/looks/grey', -24.0)):
    c, n = np.cos(np.radians(turn)), np.sin(np.radians(turn)); X, Y, Z = np.array((c, 0, -n)), np.array((0, 1.0, 0)), np.array((n, 0, c))
    procedural(s, f'/{box_}/housing', 'cable_part', look, matrix(at, X, Y, Z), part='housing', cell=cell)
    for i, port in enumerate(('a', 'b', 'c')):
        face = np.array(at) + X * 2.7 * (i - 1) - Y * 0.3 + Z * 2.36
        procedural(s, f'/{box_}/port_{port}', 'cable_part', '/looks/steel', matrix(face, X, Z, -Y), part='port', cell=cell)
        PORTS[f'{box_}.{port}'] = (face + Z * 1.25, Z)              # the mouth of its collar, and the way it points
    for i, (x, z) in enumerate(((-3.8, -1.8), (3.8, -1.8), (-3.8, 1.8), (3.8, 1.8))):
        a = rng.uniform(0, 6.283); screw_x = X * np.cos(a) + Z * np.sin(a)      # each screw stopped where it was tight
        procedural(s, f'/{box_}/screw_{i}', 'cable_part', '/looks/steel', matrix(np.array(at) + X * x + Z * z + Y * 2.45, screw_x, Y, np.cross(screw_x, Y)), part='screw', cell=cell)

def hose(name, start, end, look='/looks/rubber', **k):
    """A hose is made only if both its ports exist, so none can end in mid-air."""
    missing = [p for p in (start, end) if p not in PORTS]
    if missing: print(f'WARNING: hose {name} is left out: there is no port {", ".join(missing)}'); return
    (a, da), (b, db) = PORTS[start], PORTS[end]
    procedural(s, '/hoses/' + name, 'hose', look, **{'from': tuple(a), 'from_dir': tuple(da), 'to': tuple(b), 'to_dir': tuple(db)}, **k)

hose('feed', 'pump.c', 'valve.a', slack=0.2)
hose('back', 'pump.b', 'valve.b', '/looks/braid', slack=0.5, braid=12)
hose('drain', 'pump.a', 'valve.c', slack=0.9)
hose('spare', 'pump.a', 'valve.d')                                  # there is no valve.d, so this only prints a warning

cove(s, '/looks/paper'); studio(s, aim=(0, 2.5, 4), scale=1.5, window=10.0)
camera(s, at=(8, 40, 74), aim=(0, 1.9, 3.0), fov=14.6, size=size, fstop=11)
render(s, 'cables.exr', size, draft=draft); s.Save()
