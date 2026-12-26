"""usdkit.py -- writes scenes that Arnold reads as they are, in plain USD: procedurals, materials, lamps, a camera, render settings.

    s = new('scene.usda')
    material(s, '/looks/red', base_color=(0.7, 0.05, 0.04), specular_roughness=0.3)
    procedural(s, '/ball', 'my_node', '/looks/red', matrix((0, 5, 0)), cell=0.05)
    studio(s, aim=(0, 5, 0)); camera(s, at=(0, 8, 60), aim=(0, 5, 0), fov=20, size=(800, 1000))
    render(s, 'scene.exr', size=(800, 1000)); s.Save()

Centimetres, y up, z to the front."""
import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdRender, UsdShade, Vt

N = Sdf.ValueTypeNames


def new(path, doc=None):
    s = Usd.Stage.CreateNew(path)
    UsdGeom.SetStageUpAxis(s, 'Y'); UsdGeom.SetStageMetersPerUnit(s, 0.01)
    if doc: s.GetRootLayer().documentation = doc
    return s


# ---- values -------------------------------------------------------------------------------------------------------------

def typed(v, colour=False):
    """The USD type for a Python value, and the value as USD wants it. A tuple of three is a vector or a colour; a list is an array."""
    if isinstance(v, bool): return N.Bool, v
    if isinstance(v, int): return N.Int, v
    if isinstance(v, (float, np.floating)): return N.Float, float(v)
    if isinstance(v, str): return N.String, v
    if isinstance(v, np.ndarray): v = [tuple(x) for x in v.tolist()] if v.ndim > 1 else v.tolist()
    if isinstance(v, tuple): return (N.Color3f if colour else N.Vector3f), Gf.Vec3f(*map(float, v))
    if v and isinstance(v[0], tuple): return N.Vector3fArray, Vt.Vec3fArray([Gf.Vec3f(*map(float, p)) for p in v])
    if v and isinstance(v[0], str): return N.StringArray, Vt.StringArray(v)
    if v and all(isinstance(x, int) for x in v): return N.IntArray, Vt.IntArray(v)
    return N.FloatArray, Vt.FloatArray([float(x) for x in v])


def put(prim, name, v, colour=False):
    t, x = typed(v, colour); prim.CreateAttribute(name, t, custom=False).Set(x)


def matrix(at=(0, 0, 0), x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1), scale=1.0):
    """USD and Arnold both multiply row vectors: the axes are the rows, and the last row is the position."""
    m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = np.array(x) * scale, np.array(y) * scale, np.array(z) * scale; m[3, :3] = at
    return Gf.Matrix4d(m.tolist())


def look_at(at, aim, up=(0, 1, 0)):
    """A camera or a lamp at `at` whose -z points to `aim`."""
    at, aim, up = (np.array(v, float) for v in (at, aim, up)); z = at - aim; z /= np.linalg.norm(z); x = np.cross(up, z)
    x = x / np.linalg.norm(x) if np.linalg.norm(x) > 1e-6 else np.array([1.0, 0, 0]); return matrix(at, x, np.cross(z, x), z)


def place(prim, m):
    if m is not None: x = UsdGeom.Xformable(prim); x.ClearXformOpOrder(); x.AddTransformOp().Set(m)


def bind(prim, look):
    if look: UsdShade.MaterialBindingAPI.Apply(prim).Bind(UsdShade.Material(prim.GetStage().GetPrimAtPath(look)))


# ---- things ---------------------------------------------------------------------------------------------------------------

def procedural(stage, path, node, look=None, m=None, **params):
    """One of your plug-in's nodes. Its parameters are ordinary attributes, so a person can read and override them."""
    p = stage.DefinePrim(path, 'ArnoldProceduralCustom')
    p.CreateAttribute('arnold:node_entry', N.String, custom=False, variability=Sdf.VariabilityUniform).Set(node)
    for k, v in params.items(): put(p, 'arnold:' + k, v)
    place(p, m); bind(p, look); return p


def block(stage, path, lo, hi, look=None):
    """A plain box from corner to corner: floors, walls, tables."""
    m = UsdGeom.Mesh.Define(stage, path)
    m.CreatePointsAttr([Gf.Vec3f(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    m.CreateFaceVertexCountsAttr([4] * 6); m.CreateSubdivisionSchemeAttr('none')
    m.CreateFaceVertexIndicesAttr([0, 1, 3, 2, 4, 6, 7, 5, 0, 4, 5, 1, 2, 3, 7, 6, 0, 2, 6, 4, 1, 5, 7, 3]); bind(m.GetPrim(), look); return m


def cove(stage, look, back=-60.0, radius=30.0, width=600.0, front=300.0):
    """A floor that curves up into a wall, so there is no horizon."""
    a = np.linspace(0, np.pi / 2, 24); yz = [(0.0, front)] + [(radius - radius * np.cos(t), back - radius * np.sin(t)) for t in a] + [(600.0, back - radius)]
    m = UsdGeom.Mesh.Define(stage, '/cove'); m.CreatePointsAttr([Gf.Vec3f(x, float(y), float(z)) for y, z in yz for x in (-width, width)])
    n = len(yz) - 1; m.CreateFaceVertexCountsAttr([4] * n); m.CreateFaceVertexIndicesAttr([i for k in range(n) for i in (2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2)])
    m.CreateNormalsAttr([Gf.Vec3f(0, 1, 0)] * 2 + [Gf.Vec3f(0, float(np.cos(t)), float(np.sin(t))) for t in a for _ in (0, 1)] + [Gf.Vec3f(0, 0, 1)] * 2)
    m.SetNormalsInterpolation('vertex'); m.CreateSubdivisionSchemeAttr('none'); bind(m.GetPrim(), look); return m


# ---- materials --------------------------------------------------------------------------------------------------------------

def shader(stage, path, node, looks, params, outputs):
    """One Arnold shader. A value '@name' is a connection to the shader of that name in the same material."""
    s = UsdShade.Shader.Define(stage, path); s.CreateIdAttr('arnold:' + node)
    for k, v in params.items():
        name = 'param_' + k if node == 'osl' and k != 'code' else k      # Arnold's prefix for an OSL shader's own parameters
        if isinstance(v, str) and v.startswith('@'):
            s.CreateInput(name, outputs[v[1:]]).ConnectToSource(UsdShade.Shader(stage.GetPrimAtPath(f'{looks}/{v[1:]}')).ConnectableAPI(), 'out')
        else: t, x = typed(v, True); s.CreateInput(name, t).Set(x)
    s.CreateOutput('out', N.Token); return s


def material(stage, path, surface='openpbr_surface', nodes=None, **params):
    """A material. `nodes` feed it: {name: (type, node, {parameters})}, type 'float' or 'color', in the order they depend on each other."""
    mat = UsdShade.Material.Define(stage, path); outputs = {}
    for n, (kind, node, q) in (nodes or {}).items():
        shader(stage, f'{path}/{n}', node, path, q, outputs); outputs[n] = N.Float if kind == 'float' else N.Color3f
    s = shader(stage, path + '/surface', surface, path, params, outputs)
    mat.CreateOutput('arnold:surface', N.Token).ConnectToSource(s.ConnectableAPI(), 'out'); return mat


# ---- light -------------------------------------------------------------------------------------------------------------------

def kelvin(t):
    """The colour of light at a temperature, its brightest channel 1."""
    c = np.array(UsdLux.BlackbodyTemperatureAsRgb(t)); return tuple(float(x) for x in c / c.max())


def lamp(stage, name, at, aim, size, radiance, colour=(1, 1, 1), group=True, **arnold):
    """A rectangular lamp, in a light group of its own name."""
    l = UsdLux.RectLight.Define(stage, '/lamps/' + name); l.CreateWidthAttr(float(size[0])); l.CreateHeightAttr(float(size[1]))
    l.CreateIntensityAttr(float(radiance)); l.CreateColorAttr(Gf.Vec3f(*colour)); place(l.GetPrim(), look_at(at, aim))
    if group: put(l.GetPrim(), 'primvars:arnold:aov', name)
    for k, v in arnold.items(): put(l.GetPrim(), 'primvars:arnold:' + k, v)
    return l


def studio(stage, aim=(0, 5, 0), scale=1.0, window=9.0, sun=260.0, strip=30.0):
    """A large soft window, a small hard sun, and a strip behind that draws the edge. `scale` 1 suits a thing about 12 cm tall."""
    a = np.array(aim, float); at = lambda *v: tuple(a + np.array(v, float) * scale); k = scale
    lamp(stage, 'window', at(-46, 29, 40), aim, (30 * k, 46 * k), window, kelvin(5700))
    lamp(stage, 'sun', at(-60, 47, 38), aim, (7 * k, 7 * k), sun, kelvin(5200))
    lamp(stage, 'strip', at(44, 21, -22), aim, (8 * k, 44 * k), strip, kelvin(6600)); return ('window', 'sun', 'strip')


# ---- camera and render -------------------------------------------------------------------------------------------------------

def camera(stage, at, aim, fov, size, fstop=0.0, focus=None):
    """fov: across the picture's shorter side, in degrees. fstop 0 keeps everything sharp. focus: a distance, or the aim's."""
    c = UsdGeom.Camera.Define(stage, '/camera'); W, H = size; short = 24.0; w, h = (short * W / H, short) if W > H else (short, short * H / W)
    c.CreateFocalLengthAttr(float(short / 2 / np.tan(np.radians(fov) / 2))); c.CreateHorizontalApertureAttr(float(w)); c.CreateVerticalApertureAttr(float(h))
    c.CreateFStopAttr(float(fstop)); c.CreateFocusDistanceAttr(float(focus or np.linalg.norm(np.array(at, float) - np.array(aim, float))))
    c.CreateClippingRangeAttr(Gf.Vec2f(0.1, 100000)); place(c.GetPrim(), look_at(at, aim)); return c


def on_picture(stage, p):
    """Where a point of the scene lands in the picture: across and down, 0 to 1 from the top left."""
    c = UsdGeom.Camera(stage.GetPrimAtPath('/camera')); m = np.array(c.GetPrim().GetAttribute('xformOp:transform').Get()); q = np.array(p, float) - m[3, :3]
    x, y, z = q @ m[0, :3], q @ m[1, :3], -(q @ m[2, :3]); f = c.GetFocalLengthAttr().Get()
    return 0.5 + x / z * f / c.GetHorizontalApertureAttr().Get(), 0.5 - y / z * f / c.GetVerticalApertureAttr().Get()


DRAFT = dict(AA_samples=2, AA_samples_max=6, AA_adaptive_threshold=0.06)
FINAL = dict(AA_samples=3, AA_samples_max=12, AA_adaptive_threshold=0.03)


def render(stage, out, size, groups=('window', 'sun', 'strip'), denoise=True, filter='gaussian_filter', width=2.0, draft=False, **options):
    """Render settings, for one EXR: the picture, a denoised copy (RGBA_dn), a layer for each lamp, and albedo and normals."""
    rs = UsdRender.Settings.Define(stage, '/Render/settings'); stage.SetMetadata('renderSettingsPrimPath', '/Render/settings')
    rs.CreateResolutionAttr(Gf.Vec2i(*size)); rs.CreateCameraRel().SetTargets(['/camera'])
    product = UsdRender.Product.Define(stage, '/Render/product'); product.CreateProductNameAttr(out); product.CreateProductTypeAttr('arnold'); rs.CreateProductsRel().SetTargets([product.GetPath()])
    layers = []
    for name, kind in [('RGBA', 'color4h')] + [('RGBA_' + g, 'color4h') for g in groups] + [('N', 'normal3h'), ('albedo', 'color3h')]:
        v = UsdRender.Var.Define(stage, '/Render/vars/' + name); v.CreateSourceNameAttr(name); v.CreateDataTypeAttr(kind); v.CreateSourceTypeAttr('raw'); p = v.GetPrim()
        put(p, 'driver:parameters:aov:name', name); put(p, 'arnold:filter', filter if name.startswith('RGBA') else 'gaussian_filter'); put(p, 'arnold:width', width if name.startswith('RGBA') else 2.0); layers.append(v.GetPath())
    product.CreateOrderedVarsRel().SetTargets(layers)
    options = {**(DRAFT if draft else FINAL), **dict(enable_adaptive_sampling=True, GI_diffuse_depth=3, GI_specular_depth=4, abort_on_error=True,
               GI_diffuse_samples=1, GI_specular_samples=1, GI_transmission_samples=1, GI_sss_samples=1), **options}
    for k, v in options.items(): put(rs.GetPrim(), 'arnold:global:' + k, v)
    if denoise:
        g = stage.DefinePrim('/Render/imagers', 'ArnoldNodeGraph'); d = shader(stage, '/Render/imagers/denoiser', 'imager_denoiser_oidn', '', dict(output_suffix='_dn'), {})
        g.CreateAttribute('outputs:input', N.Token).AddConnection(d.GetPath().AppendProperty('outputs:out')); rs.GetPrim().CreateAttribute('arnold:global:imager', N.String).Set('/Render/imagers')
    return rs
