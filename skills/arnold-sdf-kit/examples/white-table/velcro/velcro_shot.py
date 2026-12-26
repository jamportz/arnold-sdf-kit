# Shot 15: how Velcro works. Nylon hooks and clear fibre loops from velcro/sim.py, drawn as solid clear plastic, a few millimetres across the frame.
# x along the tape (it peels from the left), y away from us, z up. The tape is cut just in front of the first row of hooks.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
from oslib import osl
import studio, functools
from scipy.interpolate import CubicSpline

Z_ = (
    np.load(HERE + '/velcro/velcro.npz')
    if os.path.exists(HERE + '/velcro/velcro.npz')
    else np.load(HERE + '/velcro/run.npz')
)
D = {k: Z_[k] for k in Z_.files}
D['X'] = D['X'].astype(np.float32) / (2600.0 if D['X'].dtype == np.int16 else 1.0)
RH, RF, RB, AM = 0.095, 0.019, 3.2, 1.25
PER = 13.14
FPS = 24
DUR = 12.5
NF = int(DUR * FPS)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def at(key, f):
    i = min(int(f), len(D[key]) - 1)
    j = min(i + 1, len(D[key]) - 1)
    w = f - int(f) if j > i else 0.0
    return D[key][i] * (1 - w) + D[key][j] * w


def tubes(P, r, m=10, k=0, flat=None):
    """many round strands in one mesh. P (n,s,3), r (n,s); k = points to redraw each strand with"""
    P = np.asarray(P, float)
    n, s = P.shape[:2]
    if k:
        u = np.linspace(0, 1, s)
        q = np.linspace(0, 1, k)
        P = CubicSpline(u, P, axis=1)(q)
        r = np.stack([np.interp(q, u, x) for x in np.broadcast_to(r, (n, s))]) if np.ndim(r) else r
        s = k
    r = np.broadcast_to(r, (n, s)).astype(float)
    t = unit(np.gradient(P, axis=1))
    a = np.where(np.abs(t[:, 0, 2:]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])
    U = np.zeros_like(P)
    U[:, 0] = unit(a - t[:, 0] * np.sum(a * t[:, 0], 1, keepdims=True))
    for i in range(1, s):
        w = U[:, i - 1] - t[:, i] * np.sum(U[:, i - 1] * t[:, i], 1, keepdims=True)
        U[:, i] = unit(w)
    W = np.cross(t, U)
    c = np.arange(m) * 2 * np.pi / m
    e = 1.0 if flat is None else flat
    N = U[:, :, None] * np.cos(c)[:, None] + W[:, :, None] * np.sin(c)[:, None]
    V = P[:, :, None] + r[:, :, None, None] * (
        U[:, :, None] * np.cos(c)[:, None] * e + W[:, :, None] * np.sin(c)[:, None] / e
    )
    i, j, g = np.meshgrid(np.arange(s - 1), np.arange(m), np.arange(n), indexing='ij')
    b = g * s * m
    j2 = (j + 1) % m
    Q = np.stack([b + i * m + j, b + i * m + j2, b + (i + 1) * m + j2, b + (i + 1) * m + j], -1).reshape(-1, 4)
    C = np.concatenate([P[:, 0], P[:, -1]])
    c0 = n * s * m
    g = np.repeat(np.arange(n), m)
    j = np.tile(np.arange(m), n)
    j2 = (j + 1) % m
    e0 = np.stack([c0 + g, g * s * m + j2, g * s * m + j, g * s * m + j], 1)
    l = (s - 1) * m
    e1 = np.stack([c0 + n + g, g * s * m + l + j, g * s * m + l + j2, g * s * m + l + j2], 1)
    u = np.tile(np.repeat(np.linspace(0, 1, s), m), n)
    A = {
        'along': np.r_[u, np.zeros(n), np.ones(n)],
        'each': np.r_[
            np.repeat(np.arange(n) * 0.6180339 % 1, s * m), np.arange(n) * 0.6180339 % 1, np.arange(n) * 0.6180339 % 1
        ],
    }
    return Mesh(
        np.concatenate([V.reshape(-1, 3), C]),
        np.concatenate([Q, e0, e1]),
        np.concatenate([N.reshape(-1, 3), -t[:, 0], t[:, -1]]),
        None,
        A,
    )


def tape(u, H, xf):
    """middle line of the upper tape and its direction, for points u along it"""
    d = np.maximum(xf - u, 0)
    a = np.minimum(d / RB, AM)
    s = d - RB * a
    return np.where(d <= 0, u, xf - RB * np.sin(a) - s * np.cos(a)), H + RB * (1 - np.cos(a)) + s * np.sin(a), a


def bend(P, H, xf):
    """points given as (u along, y, w above the tape's underside) carried on to the bent tape"""
    x, z, a = tape(P[..., 0], H, xf)
    return np.stack([x + np.sin(a) * P[..., 2], P[..., 1], z + np.cos(a) * P[..., 2]], -1)


@functools.lru_cache(None)
def weave(seed, x0=-7.5, x1=8.5, y0=-0.62, y1=7.6, p=0.31, nf=22, rf=0.0145, amp=0.085, zc=0.17):
    """a woven tape: every yarn is a loose twist of fine fibres"""
    rg = np.random.default_rng(seed)
    out = []

    def yarn(C, side):
        n = len(C)
        t = unit(np.gradient(C, axis=0))
        w = unit(np.cross(t, [0, 0, 1.0]))
        v = np.cross(w, t)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
        for k in range(nf):
            r = 0.105 * math.sqrt((k + 0.5) / nf)
            a = k * 2.399 + s * 3.2 + rg.normal(0, 0.25) + 0.35 * np.sin(s * rg.uniform(1, 3) + rg.uniform(0, 6))
            q = 1 + 0.10 * np.sin(s * rg.uniform(2, 5) + rg.uniform(0, 6))
            out.append(C + w * (np.cos(a) * r * 1.22 * q)[:, None] + v * (np.sin(a) * r * 0.78 * q)[:, None])

    ys = np.arange(y0 + 0.13, y1, p)
    xs = np.arange(x0, x1, p)
    L = []
    n = int((x1 - x0) / 0.075)
    for i, y in enumerate(ys):
        x = np.linspace(x0, x1, n)
        yarn(
            np.stack(
                [x, y + 0.012 * np.sin(x * 2.1 + i * 5) + 0 * x, zc + amp * np.sin(np.pi * (x - x0) / p + np.pi * i)],
                1,
            ),
            0,
        )
    a = np.array(out)
    out.clear()
    n = int((y1 - y0) / 0.075)
    for i, x in enumerate(xs):
        y = np.linspace(y0 - 0.05 * rg.random(), y1, n)
        yarn(
            np.stack(
                [
                    x + p * 0.5 + 0.012 * np.sin(y * 2.3 + i * 3),
                    y,
                    zc - amp * np.sin(np.pi * (y - y0 - 0.13) / p + np.pi * i + np.pi * 0.5 * 0),
                ],
                1,
            ),
            1,
        )
    b = np.array(out)
    out.clear()
    # a few fibres that have come loose, and the fray along the cut
    m = 420
    q = np.linspace(0, 1, 12)
    o = np.stack(
        [rg.uniform(x0, x1, m), rg.uniform(y0, y0 + 2.2, m) ** 1.0, np.where(rg.random(m) < 0.5, 0.03, 0.31)], 1
    )
    d = rg.uniform(0, 2 * np.pi, m)
    l = rg.uniform(0.2, 0.9, m)
    h = rg.uniform(0.02, 0.13, m) * np.where(o[:, 2] > 0.1, 1, -1)
    c = o[:, None] + np.stack([np.cos(d) * l, np.sin(d) * l * 0.6, 0 * d], 1)[:, None] * q[None, :, None]
    c[..., 2] += h[:, None] * np.sin(np.pi * q)[None]
    c[..., 0] += (rg.normal(0, 0.10, m))[:, None] * q**2
    k = 520
    o = np.stack([rg.uniform(x0, x1, k), np.full(k, y0 + 0.05), rg.uniform(0.05, 0.29, k)], 1)
    l = rg.uniform(0.04, 0.34, k) ** 1.2
    e = (
        o[:, None]
        + np.stack([rg.normal(0, 0.35, k) * l, -l, rg.normal(-0.05, 0.45, k) * l], 1)[:, None] * q[None, :, None]
    )
    e[..., 2] -= (l * 0.25)[:, None] * q**2
    return a, b, c, e, rf


def strands(seed, fn):
    a, b, c, e, rf = weave(seed)
    return [
        ('warp', Curves(fn(a), rf)),
        ('weft', Curves(fn(b), rf)),
        ('loose', Curves(fn(c), rf * 0.8)),
        ('fray', Curves(fn(e), rf * 0.95)),
    ]


@functools.lru_cache(None)
def stubs():
    rg = np.random.default_rng(4)
    P = []
    for x, y, h in D['St']:
        z = np.linspace(-0.3, h, 14)
        l = rg.normal(0, 0.05, 2)
        P.append(np.stack([x + l[0] * np.maximum(z, 0), y + l[1] * np.maximum(z, 0), z], 1))
    return tubes(np.array(P), RH * np.r_[np.ones(12), 1.02, 1.06], 28)


def marks(n, k, seed, amt):
    """faint rings left when the nylon was drawn"""
    rg = np.random.default_rng(seed)
    q = np.linspace(0, 1, k)
    return (
        1
        + amt
        * sum(
            rg.normal(0, 1, (n, 1)) * np.sin(2 * np.pi * q[None] * f + rg.uniform(0, 6.3, (n, 1)))
            for f in (5.3, 11.7, 23.1, 37.9)
        )
        / 2
    )


def hooks(f, near, k=150):
    sel = HN if near else ~HN
    H = at('H', f)[sel]
    n = len(H)
    root = H[:, :1] - [0, 0, 0.35]
    P = np.concatenate([root, H[:, :1] - [0, 0, 0.12], H], 1)
    u = np.r_[
        -0.35,
        -0.12,
        np.linspace(0, 1, H.shape[1]) * float(np.linalg.norm(np.diff(D['rest'][0], axis=0), axis=1).sum()),
    ]
    q = np.linspace(u[0], u[-1], k)
    C = CubicSpline(u, P, axis=1)(q)
    r = RH * marks(n, k, 3, 0.010)
    r[:, -3:] *= [1.02, 1.05, 1.07]
    r[:, -9:-3] *= np.linspace(1, 1.01, 6)
    return tubes(C, r, 30, flat=1.04)


NEAR = D['X'][0, :, :, 1].mean(1) < 0.80
HN = D['B'][:, 2] < 1.5


def loops(f, k=190):
    X = at('X', f)
    n = len(X)
    rg = np.random.default_rng(6)
    r = RF * (1 + 0.10 * rg.normal(size=(n, 1))) * marks(n, k, 9, 0.022)
    u = np.linspace(0, 1, X.shape[1])
    P = CubicSpline(u, X, axis=1)(np.linspace(0, 1, k))
    return tubes(P[NEAR], r[NEAR], 10, flat=1.10), Curves(P[~NEAR][:, ::2], r[~NEAR][:, ::2])


def camera(sec):
    """in from the whole strip to one row of hooks, then along with the peel"""
    a = ss(0, 1, ss(-0.6, 2.9, sec))
    w = math.exp(math.log(27.0) * (1 - a) + math.log(5.35) * a)
    w *= 1 - 0.16 * ss(5.2, 9.0, sec)
    x = -0.25 * a + 1.75 * ss(6.6, 12.4, sec)
    z = 1.60 * a + 1.9 * (1 - a) + 0.40 * ss(5.0, 8.6, sec)
    to = np.array([x, 0.0, z])
    el = math.radians(17 * (1 - a) + 3.2 * a + 2.2 * ss(6, 11, sec))
    az = math.radians(-90 - 9 * (1 - a) + 5.0 * ss(3, 13, sec))
    L = 70.0
    ey = to + L * np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
    return dict(
        M=look(ey, to), fov=math.degrees(2 * math.atan(w / 2 / L)), focus=L - 0.02, ap=2.6 * a + 1.5 * (1 - a)
    )


MATT = '''shader threadc(color tint=color(1), output color result=0){ point p=transform("object",P); float n=(float)noise("snoise",p*.9)*.5+(float)noise("snoise",p*4.1)*.3; result=tint*mix(.86,1.,smoothstep(-.5,.5,n)); }'''


def scene(sec, cam=None):
    S = Scene()
    f = sec * FPS + 4
    H, xf = at('tape', f)
    m = S.mat
    Z0 = 0.02
    wide = sec < 3.2
    studio.materials(S)
    studio.table(S, mat='card')
    S.obj[-1]['M'] = T(0, 0, -0.40)
    tiles = (0, -1, 1) if wide else (0,)
    hk, hb, st = hooks(f, True), hooks(f, False), stubs()
    lp, lb = loops(f)
    up = strands(21, lambda P: bend(P, H, xf))
    lo = strands(22, lambda P: P * [1, 1, 1] - [0, 0, 0.34])
    for t in tiles:
        M = T(t * PER, 0, 0)
        s = '' if t == 0 else 'ab'[t > 0]
        S.add('hooks' + s, hk, 'hook', M)
        S.add('hookb' + s, hb, 'hookb', M)
        S.add('loopb' + s, lb, 'strand', M)
        S.add('stubs' + s, st, 'hook', M)
        S.add('loops' + s, lp, 'fibre', M)
        for n, c in up:
            S.add('up_' + n + s, c, 'yarn', M)
        for n, c in lo:
            S.add('lo_' + n + s, c, 'yarnh', M)
    osl_ = lambda n, c, **k: osl(n, c, **k)
    m['card'] = dict(base_color=(0.62, 0.63, 0.65), specular_weight=0.0, specular_roughness=0.6)
    m['hook'] = dict(
        base_weight=0.0,
        transmission_weight=0.80,
        transmission_color=(1.0, 0.36, 0.11),
        transmission_depth=0.30,
        subsurface_weight=1.0,
        subsurface_color=(1.0, 0.31, 0.08),
        subsurface_radius=0.12,
        subsurface_radius_scale=(1.0, 0.6, 0.4),
        specular_ior=1.53,
        specular_roughness=0.11,
        dielectric_priority=4,
    )
    m['hookb'] = dict(
        base_weight=0.0,
        transmission_weight=0.62,
        transmission_color=(1.0, 0.36, 0.11),
        transmission_depth=0.30,
        geometry_thin_walled=False,
        subsurface_weight=1.0,
        subsurface_color=(1.0, 0.25, 0.055),
        subsurface_radius=0.16,
        subsurface_radius_scale=(1.0, 0.6, 0.4),
        specular_ior=1.53,
        specular_roughness=0.16,
        dielectric_priority=4,
    )
    m['strand'] = dict(
        kind='standard_hair',
        base=1.0,
        base_color=(0.97, 0.985, 1.0),
        melanin=0.0,
        ior=1.53,
        roughness=0.10,
        diffuse=0.06,
        diffuse_color=(0.9, 0.93, 0.96),
    )
    m['fibre'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        transmission_color=(0.97, 0.985, 1.0),
        transmission_depth=0.4,
        specular_ior=1.53,
        specular_roughness=0.02,
        dielectric_priority=2,
    )
    m['yarn'] = dict(
        base_color=(0.88, 0.885, 0.89),
        specular_weight=0.6,
        specular_roughness=0.32,
        specular_ior=1.5,
        subsurface_weight=0.0,
    )
    m['yarnh'] = dict(base_color=(0.86, 0.25, 0.075), specular_weight=0.6, specular_roughness=0.34, specular_ior=1.5)
    dim = float(ss(0.5, 2.7, sec))
    Q = studio.quad
    S.lights += [
        Q('rimL', (-46, 58, 26), (0, 0, 1.6), 26, 60, 16.0, (1.0, 0.97, 0.93), samples=1),
        Q('rimR', (54, 46, 20), (0, 0, 1.6), 16, 60, 15.0, (0.93, 0.97, 1.0), samples=1),
        Q('top', (8, 14, 80), (0, 2, 1), 60, 50, 3.2, (1.0, 1.0, 1.0), samples=1),
        Q('keyf', (-60, -70, 60), (0, 0, 1.5), 36, 36, 3.0, (1.0, 0.98, 0.95), samples=1),
        Q('back', (0, 260, 150), (0, 900, 120), 500, 260, 3.4 * (1 - dim) + 0.42 * dim, (0.90, 0.96, 1.0), samples=1),
        dict(
            kind='skydome_light',
            name='sky',
            color=(0.95, 0.98, 1.0),
            intensity=0.16 * (1 - dim) + 0.05 * dim,
            samples=1,
            camera=0.0,
        ),
    ]
    S.cam = cam or camera(sec)
    S.opt.update(GI_transmission_depth=7, GI_sss_samples=1, light_samples=1)
    return S
