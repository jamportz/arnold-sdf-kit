"""python3 make.py [draft]: writes scene.usda. A piece of knitting in three wools."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../../lib")
from usdkit import *

draft = 'draft' in sys.argv; size = (600, 750) if draft else (1200, 1500)
s = new(HERE + '/scene.usda', doc='knitting: every stitch and every fibre is a curve')

# One material for every fibre: the strand's own number, `tint`, picks the wool and the shade
WOOL = '''
shader wool(float tint = 0, color a = 1, color b = 1, color c = 1, output color out = 0) {
    float which = floor(tint), shade = tint - which;
    color dye = which < 0.5 ? a : which < 1.5 ? b : c;
    out = dye * mix(0.72, 1.22, shade);
}'''
material(s, '/looks/wool', nodes={
    'tint': ('float', 'user_data_float', dict(attribute='tint', default=0.0)),
    'dye': ('color', 'osl', dict(code=WOOL, tint='@tint', a=(0.76, 0.70, 0.60), b=(0.50, 0.13, 0.07), c=(0.10, 0.17, 0.20)))},
    base_color='@dye', base_diffuse_roughness=0.6, specular_weight=0.35, specular_roughness=0.55)
procedural(s, '/swatch', 'knitted', '/looks/wool', fibres=24 if draft else 45, fibre=0.005 if draft else 0.0035)

aim = (0, 0, 0); studio(s, aim, scale=1.0, window=7.0, sun=480.0, strip=30.0)
camera(s, at=(9, 5, 60), aim=aim, fov=6.6, size=size, fstop=4.0, focus=60.6)
render(s, 'knitting.exr', size, draft=draft, GI_diffuse_depth=4); s.Save()
