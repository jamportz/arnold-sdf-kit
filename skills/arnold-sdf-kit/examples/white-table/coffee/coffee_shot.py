# Shot 17: milk poured into iced coffee. Clear things inside clear things: water drops on glass, glass round coffee, ice in the coffee with air caught in the ice, and the milk a real cloud of light-scattering liquid (coffee/pour.py moves it).
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
from oslib import osl
import studio, functools, trimesh, pour
from scipy import ndimage as nd

FPS, DUR = 24, 10.0
LEVEL = pour.LEVEL
UP = 9.4
RUN = os.environ.get('MILK', HERE + '/coffee/run')
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rin = pour.rin
SLOW = pour.SLOW
rout = lambda z: 32.2 + 2.9 * np.clip(z + 9, 0, 125) / 120.0


@functools.lru_cache(None)
def glass():
    z = np.linspace(2.5, 112, 60)
    inn = (
        [(0, 0), (14, 0.0), (22, 0.05), (25.4, 0.45), (27.4, 1.35), (28.35, 2.4)]
        + [(float(rin(q)), q) for q in z[1:]]
        + [(31.75, 113.6), (32.7, 114.4), (33.8, 114.2), (34.6, 113.0)]
    )
    zo = np.linspace(111, -4, 60)
    out = [(float(rout(q)), q) for q in zo] + [
        (31.6, -6.6),
        (30.2, -8.4),
        (28.0, -9.2),
        (25.2, -9.4),
        (22.5, -9.05),
        (20.0, -8.55),
        (10.0, -8.0),
        (0, -7.9),
    ]
    m = lathe((inn + out)[::-1], 260, 50)
    return m


def wave(x, y, t):
    """the surface of the coffee: still, then ringing where the milk goes in"""
    r = np.hypot(x - pour.JX, y - pour.JY)
    on = ss(0.08, 0.3, t) * (1 - ss(2.1, 2.7, t))
    return (
        on * (0.42 * np.cos(1.35 * r - 38 * t) * np.exp(-r / 9.0) - 1.5 * np.exp(-((r / 3.4) ** 2)))
        + 0.05 * np.sin(0.5 * x + 6 * t)
        + 0.04 * np.sin(0.63 * y - 5 * t + 1)
    )


def coffee(t):
    n, m = 90, 300
    q = np.linspace(0, 1, n) ** 0.8
    a = np.arange(m) * 2 * np.pi / m
    R = float(rin(LEVEL)) + 0.12
    r = q * R
    x = np.outer(r, np.cos(a))
    y = np.outer(r, np.sin(a))
    z = LEVEL + wave(x, y, t) * np.clip((R - r) / 3, 0, 1)[:, None] + 1.5 * np.exp(-(R - r) / 1.15)[:, None]
    zz = np.linspace(LEVEL - 0.6, 1.2, 50)
    side = [(float(rin(k)) + 0.12, k) for k in zz] + [(27.4, 0.9), (25.2, 0.2), (21.5, -0.2), (12.0, -0.25)]
    S = np.array([[p * np.cos(a), p * np.sin(a), 0 * a + k] for p, k in side]).transpose(0, 2, 1)
    V = np.concatenate([np.stack([x, y, z], 2), S])
    k = len(V)
    V = np.concatenate([V.reshape(-1, 3), [[0, 0, -0.25]]])
    i, j = np.meshgrid(np.arange(k - 1), np.arange(m), indexing='ij')
    j2 = (j + 1) % m
    Q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], 2).reshape(-1, 4)
    e = np.arange(m) + (k - 1) * m
    F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], np.stack([e, np.full(m, len(V) - 1), np.roll(e, -1)], 1)])
    M = Mesh(V, F).smooth(60)
    return M


@functools.lru_cache(None)
def cubes():
    """ice: soft-edged blocks melted unevenly, with fine bubbles and a cloudy heart"""
    out = []
    rg = np.random.default_rng(6)
    ic = trimesh.creation.icosphere(subdivisions=1)
    cl = []
    for q, (c, h, r) in enumerate(pour.ICE):
        s = trimesh.creation.icosphere(subdivisions=6).vertices
        h = np.array(h)
        p = s / np.max(np.abs(s) ** 1.0, axis=1, keepdims=True)
        e = 7.0
        k = (np.abs(s) ** e).sum(1) ** (-1 / e)
        p = s * k[:, None]
        n = sum(
            a * np.sin(p @ (rg.normal(size=3) * w) + rg.uniform(0, 6))
            for a, w in ((0.050, 2.2), (0.036, 3.4), (0.022, 6.0), (0.012, 11.0))
        )
        V = p * (h * (1 + n[:, None] * 0.55))
        f = trimesh.creation.icosphere(subdivisions=6).faces
        W = [V]
        Fc = [f]
        o = len(V)
        m = 230
        b = rg.normal(size=(m, 3)) * 0.36
        b = b[np.abs(b).max(1) < 0.80]
        rr = 0.07 * (0.62 / 0.07) ** (rg.random(len(b)) ** 2.6)
        for bb, rad in zip(b, rr):
            ax = np.array([1, 1, 1 + 2.2 * rg.random()])
            W.append(ic.vertices * rad * ax + bb * h)
            Fc.append(ic.faces[:, ::-1] + o)
            o += len(ic.vertices)
        M = Mesh(np.concatenate(W) @ pour.rot(*r).T + np.array(c), np.concatenate(Fc)).smooth(70)
        out.append(M)
    return join(out)


ISO = float(os.environ.get('ISO', '.27'))


@functools.lru_cache(None)
def clear(shape, h):
    """a thin layer of coffee always stays between the milk and the glass"""
    nz, ny, nx = shape
    z = (np.arange(nz) + 0.5) * h
    x = -32 + (np.arange(nx) + 0.5) * h
    y = -32 + (np.arange(ny) + 0.5) * h
    r = np.hypot(*np.meshgrid(x, y))
    return (
        ss(0.30, 1.5, np.array([float(rin(max(q, 2.5))) for q in z])[:, None, None] - r[None])
        * ss(0.2, 1.3, z)[:, None, None]
    ).astype(np.float32)


def curds(C, h, corner, iso=ISO):
    """the thick of the milk as one soft body: light wanders inside it the way it does in milk, at a price a clip can bear"""
    from skimage.measure import marching_cubes

    st = 2 if h < 0.4 else 1
    g = nd.gaussian_filter(C, 0.75 if st == 2 else 0.5)
    a = np.pad(g, 1)
    if a.max() < iso * 1.2:
        return None
    V, F, _, _ = marching_cubes(a, iso)
    G = np.stack([nd.map_coordinates(nd.sobel(a, axis=k), V.T, order=1) for k in (2, 1, 0)], 1)
    c = nd.map_coordinates(np.pad(nd.gaussian_filter(C, 2.2), 1), V.T, order=1)
    V = V[:, ::-1] - 0.5
    V = V * h + np.array(corner)
    e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if np.sum(e * -G[F[:, 0]], 1).sum() < 0:
        F = F[:, ::-1]
    return Mesh(V, F, unit(-G), None, {'rich': c})


def ice_cloud(v, h, corner):
    """the white heart of each cube, added to the same grid as the milk"""
    nz, ny, nx = v.shape
    g = 0.0
    for c, hh, r in pour.ICE:
        c = np.array(c)
        lo = np.maximum(((c - 11 - corner) / h).astype(int), 0)
        hi = np.minimum(((c + 11 - corner) / h).astype(int), [nx, ny, nz])
        x, y, z = [corner[k] + (np.arange(lo[k], hi[k]) + 0.5) * h for k in range(3)]
        Z, Y_, X_ = np.meshgrid(z, y, x, indexing='ij')
        p = (np.stack([X_, Y_, Z], -1) - c) @ pour.rot(*r) / np.array(hh)
        q = np.sqrt((p**2).sum(-1))
        n = (
            np.sin(p[..., 0] * 9 + 3 * p[..., 2]) * np.sin(p[..., 1] * 8 + 1) * 0.5
            + np.sin(p[..., 2] * 17 + p[..., 0] * 5) * 0.25
        )
        a = 0.020 * ss(0.72, 0.10, q + 0.16 * n) * (1 + 0.6 * n)
        w = v[lo[2] : hi[2], lo[1] : hi[1], lo[0] : hi[0]]
        np.maximum(w, a.clip(0), out=w)
    return v


def stream(t):
    """the milk on its way down through the air"""
    a, b = 0.10, 2.15
    g = 9810.0
    top = LEVEL + 78.0
    v = pour.JS * 0.92
    z = np.linspace(LEVEL - 2.5, top, 140)
    hit = (top - LEVEL) / v
    if t < a - hit or t > b + 0.02:
        return None
    lo = LEVEL - 2.5 if t > a else LEVEL + (a - t) * v
    hi = top if t < b - hit * 1.0 else max(LEVEL + (b - t) * v, LEVEL - 1.0)
    z = np.linspace(lo, hi, 140)
    if hi - lo < 1.0:
        return None
    w = np.stack(
        [
            pour.JX + 0.30 * np.sin(z * 0.11 + t * 19) + 0.12 * np.sin(z * 0.37 - t * 31),
            pour.JY + 0.26 * np.sin(z * 0.13 + t * 17 + 2),
            z,
        ],
        1,
    )
    r = (
        pour.JR
        * (1.0 + 0.0022 * (z - LEVEL))
        * (1 + 0.055 * np.sin(z * 0.55 + t * 60) + 0.035 * np.sin(z * 0.21 - t * 23))
    )
    u = (z - lo) / (hi - lo)
    cap = np.sqrt(np.clip(1 - (1 - np.clip((z - lo) / 3.2, 0, 1)) ** 2, 0, 1)) if t < a else 1.0
    tail = np.sqrt(np.clip(1 - (1 - np.clip((hi - z) / 6.0, 0, 1)) ** 2, 0, 1)) if hi < top else 1.0
    return tube(w, np.maximum(r * cap * tail, 0.03), 40)


@functools.lru_cache(None)
def dew():
    """cold glass: fine drops all over the outside, bigger and further apart low down, clear tracks where some have run"""
    rg = np.random.default_rng(15)
    n = 15000
    a = rg.uniform(0, 2 * np.pi, n)
    z = rg.uniform(2, 111, n)
    R = 0.10 * (1.35 / 0.10) ** (rg.random(n) ** 2.6) * np.interp(z, [0, 40, 90, 112], [1.15, 1.05, 0.9, 0.75])
    dens = np.interp(z, [2, 30, 70, 96, 111], [0.42, 0.62, 1.0, 0.95, 0.35]) * (
        0.45 + 0.55 * (np.sin(a * 3 + z * 0.05) * np.sin(a * 7 - z * 0.08 + 1) > -0.35)
    )
    run = [(-1.95, 96, 30), (-1.05, 88, 12), (-2.6, 100, 50), (0.4, 90, 20), (2.2, 95, 10), (-1.52, 72, 34)]
    k = rg.random(n) < dens
    for aa, z1, z0 in run:
        k &= ~(
            (np.abs((a - aa + np.pi) % (2 * np.pi) - np.pi) * 34 < 1.15 + 0.4 * np.sin(z * 0.3)) & (z < z1) & (z > z0)
        )
    P = np.stack([a * 34.0, z, R], 1)[k]
    P = P[np.argsort(-P[:, 2])]
    big = np.array([[aa * 34.0, z0 - 1.2, 1.75] for aa, z1, z0 in run])
    P = np.concatenate([big, P])
    grid = {}
    keep = []
    for q, (x, zz, r) in enumerate(P):
        c = (int(x // 4), int(zz // 4))
        ok = True
        for i in range(-1, 2):
            for j in range(-1, 2):
                for w in grid.get((c[0] + i, c[1] + j), ()):
                    ok = ok and (P[w, 0] - x) ** 2 + (P[w, 1] - zz) ** 2 > (P[w, 2] + r) ** 2 * 1.10
        if ok:
            keep.append(q)
            grid.setdefault(c, []).append(q)
    P = P[keep]
    s = trimesh.creation.icosphere(subdivisions=2)
    U = s.vertices
    V = []
    hh = U[:, 2].clip(-0.25, None)
    for x, zz, r in P:
        aa = x / 34.0
        rr = float(rout(zz))
        sag = 0.18 * min(r / 1.2, 1.0)
        e = np.array([-math.sin(aa), math.cos(aa), 0])
        o = np.array([math.cos(aa), math.sin(aa), 0])
        dn = np.array([0, 0, 1.0])
        q = U * r
        ny = U[:, 1]
        V.append(
            o * (rr - 0.05 * r)
            + dn * zz
            + q[:, :1] * e
            + (q[:, 1:2] * (1.12 + 0.0 * ny[:, None]) - sag * r * (1 - ny[:, None] ** 2)) * dn
            + (hh * r * (0.58 - 0.16 * ny))[:, None] * o
        )
    n = len(U)
    return Mesh(np.concatenate(V), (s.faces[None] + np.arange(len(P))[:, None, None] * n).reshape(-1, 3)).smooth(100)


CARD = float(os.environ.get('CARD', '7'))
COFF = tuple(float(x) for x in os.environ.get('COFF', '.56,.37,.17').split(','))
MK = float(os.environ.get('MK', '60'))
LOF = lambda n: '%d 1 NODE ' % len(n) + ' '.join('"%s"' % x for x in n)


def camera(sec):
    u = ss(0, 10, sec)
    a = math.radians(-93 + 7 * u)
    e = math.radians(5.5)
    L = 560.0
    w = 112 - 18 * u
    to = np.array([0, 0, UP + 50.0 - 3.0 * u])
    ey = to + L * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    return dict(M=look(ey, to), fov=math.degrees(2 * math.atan(w / 2 / L)), focus=L - 29.0, ap=3.4)


def scene(f, cam=None):
    sec = f / FPS
    t = sec / SLOW
    S = Scene()
    studio.materials(S)
    studio.table(S)
    m = S.mat
    up = T(0, 0, UP)
    C, h = pour.load(f'{RUN}/{f:04d}.m')
    corner = np.array([-32.0, -32.0, 0.0])
    C = C * clear(C.shape, float(h))
    S.add('sglass', glass(), 'glass', up, opaque=False)
    S.add('scoffee', coffee(t), 'coffee', up, opaque=False)
    S.add('sice', cubes(), 'ice', up, opaque=False)
    S.add('sdew', dew(), 'dew', up, opaque=False)
    b = curds(C, h, corner)
    if b:
        S.add('curds', b, 'curd', up)
    S.add(
        'milkv',
        Vol(
            ice_cloud(np.minimum(C, ISO + 0.04) * ss(ISO + 0.12, ISO - 0.02, C), h, corner), h, tuple(corner), h * 2.0
        ),
        'milk',
        up,
    )
    st = stream(t)
    if st:
        S.add('stream', st, 'cream', up)
    m['glass'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        transmission_color=(0.985, 0.995, 0.99),
        transmission_depth=12.0,
        specular_ior=1.52,
        specular_roughness=0.0,
        dielectric_priority=6,
    )
    m['coffee'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        transmission_color=COFF,
        transmission_depth=10.0,
        specular_ior=1.345,
        specular_roughness=0.0,
        dielectric_priority=2,
    )
    m['ice'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        transmission_color=(0.985, 0.995, 1.0),
        transmission_depth=30.0,
        specular_ior=1.31,
        specular_roughness=0.02,
        dielectric_priority=4,
    )
    m['dew'] = dict(
        base_weight=0.0, transmission_weight=1.0, specular_ior=1.333, specular_roughness=0.0, dielectric_priority=3
    )
    ud = node('user_data_float', 'ud_rich', attribute='"rich"', default=1.0)
    m['curd'] = dict(
        pre=ud
        + osl(
            'curdc',
            'shader curdc(float r=1, output color result=0){ result=mix(color(.80,.56,.35),color(.965,.935,.87),smoothstep(.10,.62,r)); }',
        )[:-2]
        + ' param_r ud_rich\n}\n',
        subsurface_weight=1.0,
        subsurface_color='@curdc',
        base_color='@curdc',
        subsurface_radius=1.5,
        subsurface_radius_scale=(1.0, 0.80, 0.58),
        specular_weight=0.0,
        specular_ior=1.345,
    )
    m['milk'] = dict(
        kind='standard_volume', density=4.2, scatter=1.0, scatter_color=(1.0, 0.93, 0.80), scatter_anisotropy=0.2
    )
    m['cream'] = dict(
        subsurface_weight=1.0,
        subsurface_color=(0.965, 0.945, 0.90),
        base_color=(0.965, 0.945, 0.90),
        subsurface_radius=0.8,
        subsurface_radius_scale=(1.0, 0.85, 0.7),
        specular_ior=1.35,
        specular_roughness=0.05,
    )
    Q = studio.quad
    card = 'shader cardc(output color result=0){ float a=abs(u*2-1); float e=1-smoothstep(.55,1.,a); float k=.30+.70*smoothstep(.0,.55,v)*(1-.55*smoothstep(.45,1.,v)); result=color(1.,.90,.74)*(.25+.75*e)*k; }'
    # dark room, a card hidden behind the drink that makes it glow, strips that draw the edges of the glass, a warm key from the front left for the milk and the dew
    H = LEVEL + UP
    z0, z1 = UP - 2.0, H - 13.0
    c = Q(
        'card',
        (0, 88, (z0 + z1) / 2),
        (0, 0, (z0 + z1) / 2),
        76,
        z1 - z0,
        CARD,
        (1, 1, 1),
        samples=1,
        transmission=1.0,
        camera=0.0,
    )
    c['color'] = '@cardc'
    S.extra.append(osl('cardc', card))
    S.lights += [
        c,
        Q(
            'back',
            (60, 420, 190),
            (0, 0, 70),
            260,
            300,
            4.6,
            (1.0, 0.95, 0.88),
            samples=1,
            transmission=0.0,
            camera=0.0,
        ),
        Q(
            'key',
            (-330, -300, 330),
            (0, 0, 60),
            130,
            330,
            24.0,
            (1.0, 0.92, 0.82),
            samples=1,
            transmission=0.0,
            camera=0.0,
        ),
        Q(
            'edgel',
            (-185, 120, 90),
            (0, 0, 75),
            36,
            300,
            7.5,
            (1.0, 0.97, 0.92),
            samples=1,
            transmission=1.0,
            camera=0.0,
        ),
        Q(
            'edger',
            (190, 130, 90),
            (0, 0, 75),
            30,
            300,
            9.0,
            (0.84, 0.93, 1.0),
            samples=1,
            transmission=1.0,
            camera=0.0,
        ),
        Q(
            'strip',
            (330, -60, 190),
            (0, 0, 60),
            46,
            380,
            8.0,
            (0.86, 0.94, 1.0),
            samples=1,
            transmission=0.0,
            camera=0.0,
        ),
        Q('wash', (0, 900, 1200), (0, 2300, 500), 2600, 500, 0.24, (0.80, 0.90, 1.0), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.90, 0.95, 1.0), intensity=0.07, samples=1, camera=0.0),
    ]
    mine = [
        Q(
            'milkkey',
            (-300, -390, 330),
            (0, -8, 50),
            230,
            260,
            MK,
            (1.0, 0.93, 0.84),
            samples=1,
            camera=0.0,
            specular=0.0,
        ),
        Q(
            'milkfill',
            (370, -330, 110),
            (0, -8, 50),
            200,
            300,
            MK * 0.12,
            (0.90, 0.95, 1.0),
            samples=1,
            camera=0.0,
            specular=0.0,
        ),
    ]
    S.lights += mine
    S.cam = cam or camera(sec)
    S.opt.update(GI_transmission_depth=11, GI_volume_depth=1, GI_volume_samples=1, GI_sss_samples=1, light_samples=1)
    return S
