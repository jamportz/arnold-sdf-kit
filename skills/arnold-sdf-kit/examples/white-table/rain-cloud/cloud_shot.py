# Shot 18: a small cloud over the table, raining into a glass of water. cloudy/puff.py heaps up the cloud; the rain falls four times slower than life and every drop that lands in the glass rings the surface.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
from oslib import osl
import studio, functools, puff, trimesh, coffee_shot as gl
from scipy import ndimage as nd

FPS, DUR = 24, 10.0
NF = 240
BASE = puff.BASE
UP = gl.UP
WL = 66.0
SLOW = 4.0
GR = 9810.0 / SLOW**2
ss = gl.ss
rin = gl.rin
RW = float(rin(WL))


@functools.lru_cache(None)
def rain():
    """every drop: born, x, y, radius, where it lands (z), when"""
    rg = np.random.default_rng(44)
    n = 3400
    t = np.sort(rg.uniform(-1.2, 10.2, n))
    a = rg.uniform(0, 2 * np.pi, n)
    q = np.sqrt(rg.random(n))
    x = 57 * q * np.cos(a) - 2
    y = 33 * q * np.sin(a)
    R = 0.50 * (1.15 / 0.50) ** (rg.random(n) ** 1.6)
    r = np.hypot(x, y)
    ing = r < RW - 1.8
    rim = (~ing) & (r < 37.5)
    zl = np.where(ing, UP + WL, np.where(rim, UP + 113.0, 0.0))
    k = ~rim
    z0 = BASE + 3 + rg.uniform(0, 6, n)
    T_ = np.sqrt(2 * (z0 - zl) / GR)
    return dict(t=t[k], x=x[k], y=y[k], R=R[k], z0=z0[k], zl=zl[k], hit=(t + T_)[k], ing=ing[k])


N2 = 170
DX = 2 * 32.0 / N2


@functools.lru_cache(None)
def waves():
    """the surface in the glass: the wave equation with a push from every drop"""
    r = rain()
    c = 52.0
    dt = 1 / 480.0
    x = (np.arange(N2) + 0.5) * DX - 32
    X, Y = np.meshgrid(x, x)
    IN = np.hypot(X, Y) < RW
    h = np.zeros((N2, N2), np.float32)
    v = np.zeros_like(h)
    H = []
    hit = sorted((q, i) for i, q in enumerate(r['hit']) if r['ing'][i])
    p = 0
    k4 = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], np.float32)
    t = -1.0
    nx = int((DUR + 1.2) / dt)
    f = 0
    while f <= NF + 1:
        while p < len(hit) and hit[p][0] <= t:
            i = hit[p][1]
            d2 = (X - r['x'][i]) ** 2 + (Y - r['y'][i]) ** 2
            v -= IN * r['R'][i] ** 2.2 * 95 * (np.exp(-d2 / 2.6**2) - 0.42 * np.exp(-d2 / 4.0**2))
            p += 1
        L = nd.convolve(np.where(IN, h, 0), k4, mode='nearest')
        nb = nd.convolve(
            IN.astype(np.float32), k4 + np.array([[0, 0, 0], [0, 4, 0], [0, 0, 0]], np.float32), mode='nearest'
        )
        L = L + (4 - nb) * h  # edges reflect
        v = (v + dt * (c * c / DX**2 * L * 0.97 - 1.15 * v - 2.0 * h)) * IN
        v = v + dt * 3.2 * nd.convolve(v, k4, mode='nearest') * IN
        h = (h + dt * v) * IN
        t += dt
        if t >= f / FPS - 1e-9:
            H.append(h.copy())
            f += 1
    return np.array(H)


def water(f):
    H = (
        np.load(HERE + '/rain-cloud/ripple.npy', mmap_mode='r')[f]
        if os.path.exists(HERE + '/rain-cloud/ripple.npy')
        else waves()[f]
    )
    n, m = 120, 300
    q = np.linspace(0, 1, n) ** 0.85
    a = np.arange(m) * 2 * np.pi / m
    R = RW + 0.12
    r = q * R
    x = np.outer(r, np.cos(a))
    y = np.outer(r, np.sin(a))
    h = nd.map_coordinates(
        np.asarray(H, np.float32), [(y + 32) / DX - 0.5, (x + 32) / DX - 0.5], order=3, mode='nearest'
    )
    z = WL + h * np.clip((R - r) / 1.5, 0, 1)[:, None] + 1.7 * np.exp(-(R - r) / 1.2)[:, None]
    zz = np.linspace(WL - 0.6, 1.2, 40)
    side = [(float(rin(k)) + 0.12, k) for k in zz] + [(27.4, 0.9), (25.2, 0.2), (21.5, -0.2), (12.0, -0.25)]
    S_ = np.array([[p * np.cos(a), p * np.sin(a), 0 * a + k] for p, k in side]).transpose(0, 2, 1)
    V = np.concatenate([np.stack([x, y, z], 2), S_])
    k = len(V)
    V = np.concatenate([V.reshape(-1, 3), [[0, 0, -0.25]]])
    i, j = np.meshgrid(np.arange(k - 1), np.arange(m), indexing='ij')
    j2 = (j + 1) % m
    Q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], 2).reshape(-1, 4)
    e = np.arange(m) + (k - 1) * m
    return Mesh(
        V,
        np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], np.stack([e, np.full(m, len(V) - 1), np.roll(e, -1)], 1)]),
    ).smooth(60)


def falling(sec):
    """drops in the air, and the little ones thrown up where they land. positions, radii, speeds"""
    r = rain()
    a = sec - r['t']
    k = (a > 0) & (sec < r['hit'])
    P = np.stack([r['x'], r['y'], r['z0'] - 0.5 * GR * a * a], 1)[k]
    V = np.stack([0 * a, 0 * a, -GR * a], 1)[k]
    R = r['R'][k]
    b = sec - r['hit']
    j = np.nonzero((b >= 0) & (b < 1.1))[0]
    A = [P]
    B = [R]
    C = [V]
    for i in j:
        rg = np.random.default_rng(int(i) + 900)
        m = 5 if r['ing'][i] else 7
        u = rg.uniform(0, 2 * np.pi, m)
        sp = rg.uniform(45, 150, m) * (0.8 if r['ing'][i] else 1.0)
        up = rg.uniform(60, 215, m) * (1.0 if r['ing'][i] else 0.62)
        q = b[i]
        p = np.stack(
            [
                r['x'][i] + np.cos(u) * (1 + sp * q),
                r['y'][i] + np.sin(u) * (1 + sp * q),
                r['zl'][i] + 0.4 + up * q - 0.5 * GR * q * q,
            ],
            1,
        )
        ok = (p[:, 2] > r['zl'][i] + 0.1) & ((np.hypot(p[:, 0], p[:, 1]) < RW - 1) if r['ing'][i] else True)
        A.append(p[ok])
        B.append(rg.uniform(0.10, 0.34, m)[ok] * r['R'][i] / 0.7)
        C.append(np.stack([np.cos(u) * sp, np.sin(u) * sp, up - GR * q], 1)[ok])
        if (
            r['ing'][i] and r['R'][i] > 0.88 and 0.10 < q < 0.62
        ):  # the column that springs back under the bigger drops, breaking into beads
            hh = 7.5 * r['R'][i] * math.sin(math.pi * (q - 0.10) / 0.52)
            z = np.linspace(0, 1, 9)
            A.append(np.stack([0 * z + r['x'][i], 0 * z + r['y'][i], UP + WL + z * hh], 1))
            B.append(r['R'][i] * (1.15 - 0.55 * z + 0.25 * (z > 0.95)))
            C.append(np.zeros((9, 3)))
    return np.concatenate(A), np.concatenate(B), np.concatenate(C)


IC = trimesh.creation.icosphere(subdivisions=2)


def drops(sec):
    P, R, V = falling(sec)
    n = len(IC.vertices)
    W = (P[:, None] + IC.vertices[None] * R[:, None, None]).reshape(-1, 3)
    m = Mesh(
        W, (IC.faces[None] + np.arange(len(P))[:, None, None] * n).reshape(-1, 3), np.tile(IC.vertices, (len(P), 1))
    )
    m.keys = [W, W + np.repeat(V / FPS, n, 0)]
    m.N = [m.N, m.N]
    return m


def wet(sec):
    """what has landed on the table"""
    r = rain()
    k = (r['zl'] == 0) & (r['hit'] < sec)
    n0 = int(k.sum())
    if not n0:
        return None
    rg = np.random.default_rng(8)
    al = rg.uniform(1.5, 2.3, len(k))
    L = []
    X_ = np.stack([r['x'], r['y'], r['R'] * al], 1)[k]
    e = []
    for x, y, R in X_:
        q = np.random.default_rng(int((x + 90) * 1000))
        m = 6
        u = q.uniform(0, 6.28, m)
        d = R * q.uniform(1.8, 6.5, m)
        e.append(np.stack([x + d * np.cos(u), y + d * np.sin(u), R * q.uniform(0.07, 0.26, m)], 1))
    P = np.concatenate([X_] + e)
    t = np.linspace(0, 1, 6)
    ca = math.radians(42)
    rs = 1 / math.sin(ca)
    a = np.arange(22) * 2 * np.pi / 22
    ring = np.concatenate(
        [
            np.stack(
                [
                    np.outer(np.sin(ca * t) * rs, np.cos(a)),
                    np.outer(np.sin(ca * t) * rs, np.sin(a)),
                    np.repeat(((np.cos(ca * t) - math.cos(ca)) * rs)[:, None], 22, 1),
                ],
                2,
            ).reshape(-1, 3),
            [[0, 0, -0.05]],
        ]
    )
    i, j = np.meshgrid(np.arange(5), np.arange(22), indexing='ij')
    j2 = (j + 1) % 22
    Q = np.stack([i * 22 + j, (i + 1) * 22 + j, (i + 1) * 22 + j2, i * 22 + j2], -1).reshape(-1, 4)
    T3 = np.concatenate(
        [
            Q[:, [0, 1, 2]],
            Q[:, [0, 2, 3]],
            np.stack([5 * 22 + (np.arange(22) + 1) % 22, 5 * 22 + np.arange(22), np.full(22, 132)], 1),
        ]
    )
    V = ring[None] * np.stack([P[:, 2]] * 3, 1)[:, None]
    V[..., 2] = np.where(ring[None, :, 2] < 0, -0.05, V[..., 2])
    V = V + np.concatenate([P[:, :2], 0 * P[:, :1]], 1)[:, None]
    return Mesh(V.reshape(-1, 3), (T3[None] + np.arange(len(P))[:, None, None] * 133).reshape(-1, 3)).smooth(60)


def camera(sec):
    u = ss(0, 10, sec)
    a = math.radians(-96 + 11 * u)
    e = math.radians(7.0)
    L = 1250.0
    w = 288 - 22 * u
    to = np.array([-2, 0, 127.0])
    ey = to + L * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    return dict(M=look(ey, to), fov=math.degrees(2 * math.atan(w / 2 / L)), focus=L - 20.0, ap=6.0)


KEYC, RIMC, BACKC, SKYC = [float(x) for x in os.environ.get('CLL', '150,30,.3,.08').split(',')]
VD = int(os.environ.get('VD', '30'))


def bolt(sec):
    return sum(
        a * math.exp(-(((sec - t) / w) ** 2))
        for t, w, a in (
            (4.55, 0.035, 1.0),
            (4.70, 0.05, 0.55),
            (4.86, 0.03, 0.9),
            (7.80, 0.04, 0.7),
            (7.93, 0.035, 1.0),
        )
    )


def scene(f, cam=None):
    sec = f / FPS
    S = Scene()
    studio.materials(S)
    studio.table(S)
    m = S.mat
    up = T(0, 0, UP)
    D, h, o = puff.grid(sec, 0.62)
    S.add('cloudv', Vol(D, h, o, h * 1.5), 'cloud')
    S.add('glass', gl.glass(), 'glass', up, opaque=False)
    S.add('water', water(f), 'water', up, opaque=False)
    S.add('rain', drops(sec), 'rain', opaque=False)
    w = wet(sec)
    if w:
        S.add('wet', w, 'rain', opaque=False)
    m['glass'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        transmission_color=(0.985, 0.995, 0.99),
        transmission_depth=12.0,
        specular_ior=1.52,
        specular_roughness=0.0,
        dielectric_priority=6,
    )
    m['water'] = dict(
        base_weight=0.0, transmission_weight=1.0, specular_ior=1.333, specular_roughness=0.0, dielectric_priority=2
    )
    m['rain'] = dict(
        base_weight=0.0, transmission_weight=1.0, specular_ior=1.333, specular_roughness=0.0, dielectric_priority=2
    )
    m['cloud'] = dict(
        kind='standard_volume',
        density=0.55,
        scatter=1.0,
        scatter_color=(0.999, 0.998, 0.996),
        scatter_anisotropy=0.45,
    )
    m['table'] = dict(base_color=(0.80, 0.80, 0.79), specular_weight=0.7, specular_roughness=0.28, specular_ior=1.48)
    Q = studio.quad
    S.lights += [
        Q('key', (-600, 300, 720), (0, 0, 190), 150, 150, KEYC, (1.0, 0.94, 0.84), samples=1),
        Q('rim', (520, 560, 300), (0, 0, 150), 160, 460, RIMC, (0.78, 0.89, 1.0), samples=1),
        Q('top', (40, -40, 1000), (0, 0, 100), 800, 600, 0.8, (0.86, 0.93, 1.0), samples=1),
        Q('back', (0, 900, 60), (0, 1600, 700), 2600, 260, BACKC, (0.50, 0.66, 0.92), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.66, 0.80, 1.0), intensity=SKYC, samples=1, camera=0.0),
    ]
    b = bolt(sec)
    if b > 0.004:
        S.lights += [
            dict(
                kind='point_light',
                name='bolt%d' % k,
                position=p,
                radius=5.0,
                color=(0.72, 0.82, 1.0),
                intensity=float(b * a),
                normalize=False,
                samples=1,
            )
            for k, (p, a) in enumerate((((-16.0, 0.0, BASE + 30), 5200.0), ((24.0, 4.0, BASE + 34), 3000.0)))
        ]
    S.cam = cam or camera(sec)
    S.opt.update(GI_transmission_depth=12, GI_volume_depth=VD, GI_volume_samples=1, light_samples=1)
    return S


if __name__ == '__main__':
    import time

    if sys.argv[1] == 'ripple':
        t = time.time()
        H = waves()
        np.save(HERE + '/rain-cloud/ripple.npy', H.astype(np.float16))
        print(H.shape, H.std(), abs(H).max(), round(time.time() - t, 1))
        sys.exit()
    for f in map(int, sys.argv[1:]):
        t = time.time()
        S = scene(f)
        print(
            f,
            round(time.time() - t, 1),
            's',
            [(o['name'], o['mesh'].v.shape if isinstance(o['mesh'], Vol) else len(o['mesh'].V)) for o in S.obj],
            len(falling(f / FPS)[0]),
            'drops',
            flush=True,
        )
        ass(S, '/tmp/c.ass', 'x.exr', aa=3)
