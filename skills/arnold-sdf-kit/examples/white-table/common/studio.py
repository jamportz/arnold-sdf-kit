# The white table, its lights and the shared materials
from core import *
from oslib import *

TEX = 'tex/'
METALS = dict(brass=(0.87, 0.725, 0.41), gold=(1.0, 0.78, 0.34), steel=(0.62, 0.60, 0.57), copper=(0.95, 0.64, 0.54))


def materials(S):
    m = S.mat
    m['table'] = dict(
        pre=osl(
            'tab_c',
            'shader tabc(output color result=0){ point p=transform("object",P); float a=(float)noise("snoise",p*.0075)*.6+(float)noise("snoise",p*.03)*.3; float f=(float)noise("snoise",p*1.7); float s=smoothstep(.74,.86,(float)noise("perlin",p*.55)); result=color(.80,.795,.785)*(1+.022*a+.012*f)*(1-.05*s); }',
        )
        + osl(
            'tab_r',
            'shader tabr(output float result=0){ point p=transform("object",P); float n=.5+.5*(float)noise("snoise",p*.011)+.25*(float)noise("snoise",p*.045); float th=(float)noise("snoise",point(p[0]*.9+p[1]*.12,p[1]*.02-p[0]*.004,1))*.5+(float)noise("snoise",point(p[1]*1.1-p[0]*.2,p[0]*.02,4))*.5; result=.27+.13*clamp(n,0,1.2)-.10*smoothstep(.45,.62,th); }',
        )
        + osl(
            'tab_n',
            'shader tabn(output vector result=0){ point p=transform("object",P); vector g=vector((float)noise("snoise",p*.8),(float)noise("snoise",p*.8+vector(9,1,4)),0)*.006+vector((float)noise("snoise",p*3.1),(float)noise("snoise",p*3.1+vector(9,1,4)),0)*.008; vector w=transform("object","common",g); result=normalize(N+w-N*dot(w,N)); }',
        ),
        base_color='@tab_c',
        base_diffuse_roughness=0.3,
        specular_weight=0.75,
        specular_roughness='@tab_r',
        geometry_normal='@tab_n',
        specular_ior=1.47,
    )

    def grain(n, base, mode, a=0.0, b=5.0, lo=0.14, hi=0.26, an=0.5, fine=0.012, wave=0.006, sc=0.08, **k):
        q = dict(base)
        q.update(k)
        q['pre'] = (
            osl(n + '_t', TANG, mode=mode, a=float(a), b=float(b))
            + osl(n + '_n', NORM, mode=mode, a=float(a), b=float(b), fine=fine, wave=wave)
            + osl(n + '_r', ROUGH, lo=lo, hi=hi, s=sc)
        )
        q.update(
            geometry_tangent='@' + n + '_t',
            geometry_normal='@' + n + '_n',
            specular_roughness='@' + n + '_r',
            specular_roughness_anisotropy=an,
        )
        m[n] = q

    B = dict(base_color=METALS['brass'], base_metalness=1.0, specular_color=(0.99, 0.94, 0.82))
    ST = dict(base_color=METALS['steel'], base_metalness=1.0, specular_color=(0.92, 0.92, 0.92))
    BL = dict(base_color=(0.055, 0.095, 0.27), base_metalness=1.0, specular_color=(0.55, 0.68, 1.0))
    grain('brass', B, 0, 0.4, lo=0.09, hi=0.20, an=0.25, fine=0.006)
    grain('brass_satin', B, 0, 0.0, lo=0.18, hi=0.30, an=0.6, fine=0.02)
    grain('perlage', B, 2, b=4.6, lo=0.15, hi=0.24, an=0.72, fine=0.03)
    grain('geneva', B, 3, a=0.55, b=6.2, lo=0.13, hi=0.21, an=0.62, fine=0.016)
    grain('cam', B, 1, lo=0.13, hi=0.22, an=0.70, fine=0.022)
    grain('steel', ST, 0, 0.9, lo=0.07, hi=0.18, an=0.2, fine=0.006)
    grain('blued', BL, 0, 0.0, lo=0.10, hi=0.20, an=0.45, fine=0.010)
    grain('gold', dict(base_color=METALS['gold'], base_metalness=1.0), 1, lo=0.08, hi=0.14, an=0.3, fine=0.004)
    m['black'] = dict(
        base_color=(0.010, 0.0095, 0.0095),
        specular_roughness=0.13,
        specular_ior=1.52,
        coat_weight=0.5,
        coat_roughness=0.04,
    )
    m['walnut'] = dict(
        pre=osl('wal_c', WOODC, s=1.35)
        + osl('wal_n', WOODN, d=0.03, s=1.35)
        + osl('wal_r', ROUGH, lo=0.26, hi=0.42, s=0.05),
        base_color='@wal_c',
        specular_roughness='@wal_r',
        geometry_normal='@wal_n',
        coat_weight=0.55,
        coat_roughness=0.14,
        coat_darkening=0.6,
    )
    m['paper'] = dict(
        pre=osl('pap_n', FIBRE, d=0.016, s=2.2) + osl('pap_c', FIBREC, c=(0.87, 0.845, 0.78), s=1.0),
        base_color='@pap_c',
        geometry_normal='@pap_n',
        base_diffuse_roughness=0.7,
        specular_weight=0.35,
        specular_roughness=0.55,
    )
    m['ink'] = dict(base_color=(0.004, 0.006, 0.018), specular_roughness=0.07, specular_ior=1.38)
    m['ruby'] = dict(
        base_color=(0.36, 0.008, 0.022),
        specular_roughness=0.04,
        specular_ior=1.76,
        coat_weight=1.0,
        coat_roughness=0.02,
    )


def table(S, size=4000.0, hor=1500.0, rise=900.0, mat='table'):
    """seamless white sweep: flat, then a wide curve up behind"""
    R0 = 900.0
    a = np.linspace(0, np.pi / 2, 40)
    y = np.r_[-size, np.linspace(-1500, hor, 30), hor + R0 * np.sin(a[1:]), hor + R0]
    z = np.r_[0, np.zeros(30), R0 - R0 * np.cos(a[1:]), R0 + 4000.0]
    x = np.linspace(-size * 1.5, size * 1.5, 31)
    n = len(x)
    V = np.stack([np.tile(x, len(y)), np.repeat(y, n), np.repeat(z, n)], 1)
    i, j = np.meshgrid(np.arange(len(y) - 1), np.arange(n - 1), indexing='ij')
    Q = np.stack([i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j], 2).reshape(-1, 4)
    S.add('table', Mesh(V, Q).smooth(60), mat)


def quad(name, pos, to, w, h, power, color=(1, 1, 1), **k):
    """softbox: w by h millimetres, facing a point; power is radiance so size changes do not change its look in reflections"""
    M = look(pos, to, (0, 0, 1) if abs(unit(np.asarray(to, float) - np.asarray(pos, float))[2]) < 0.98 else (0, 1, 0))
    M = M @ S_(w / 2, h / 2)
    return dict(
        kind='quad_light',
        name=name,
        matrix=M,
        color=color,
        intensity=float(power),
        normalize=False,
        samples=k.pop('samples', 2),
        **k
    )


def S_(x, y):
    return np.diag([x, y, 1.0, 1.0])


def studio_soft(S, key=2.6, top=1.5, fill=0.35, sky=0.42, mirror=1, scale=1.0, wash=5.0):
    k = scale
    S.lights += [
        quad(
            'key',
            (-620 * k * mirror, -120 * k, 620 * k),
            (0, 40, 0),
            420 * k,
            560 * k,
            key * 2.4,
            (1.0, 0.965, 0.92),
            samples=3,
        ),
        quad(
            'top', (60 * k, 260 * k, 900 * k), (0, 60, 0), 900 * k, 620 * k, top * 1.5, (0.96, 0.98, 1.0), samples=3
        ),
        quad(
            'strip',
            (560 * k * mirror, 300 * k, 340 * k),
            (0, 40, 30),
            90 * k,
            700 * k,
            2.4,
            (0.92, 0.96, 1.0),
            samples=2,
        ),
        quad('wash', (0, 900 * k, 1500 * k), (0, 2300, 700), 2600, 500, wash, (0.97, 0.985, 1.0), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.95, 0.97, 1.0), intensity=sky, samples=2, camera=0.0),
    ]


# the second look: a small warm key raking in low from behind on the left, a cool weak fill, a dark room beyond the table
def studio(S, key=2.6, top=1.5, fill=0.35, sky=0.42, mirror=1, scale=1.0, wash=5.0, **q):
    if os.environ.get('WTLOOK', '2') == '1':
        return studio_soft(S, key, top, fill, sky, mirror, scale, wash)
    k = scale
    g = key / 2.6
    S.lights += [
        quad(
            'key',
            (-560 * k * mirror, 360 * k, 470 * k),
            (0, 0, 10 * k),
            150 * k,
            190 * k,
            58 * g,
            (1.0, 0.90, 0.76),
            samples=2,
        ),
        quad(
            'soft',
            (-520 * k * mirror, -420 * k, 560 * k),
            (0, 20 * k, 10 * k),
            420 * k,
            420 * k,
            1.15 * g,
            (0.93, 0.96, 1.0),
            samples=1,
        ),
        quad(
            'top',
            (90 * k, 120 * k, 900 * k),
            (0, 40 * k, 0),
            700 * k,
            520 * k,
            top * 0.62,
            (0.88, 0.94, 1.0),
            samples=1,
        ),
        quad(
            'strip',
            (560 * k * mirror, 240 * k, 300 * k),
            (0, 40 * k, 30 * k),
            70 * k,
            620 * k,
            4.6,
            (0.80, 0.90, 1.0),
            samples=1,
        ),
        quad('wash', (0, 1100 * k, 900 * k), (0, 2300, 900), 2600, 420, wash * 0.34, (0.80, 0.88, 1.0), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.80, 0.89, 1.0), intensity=sky * 0.30, samples=1, camera=0.0),
    ]
