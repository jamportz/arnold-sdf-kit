# Shot 6: a seven-spot ladybird walks up a pencil, opens its wing cases, unfolds its wings and goes.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools
from oslib import *
from scipy import ndimage as nd
from skimage import measure

SCL = S
DUR = 9.0
FPS = 24
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
sq = lambda a, b, x: (lambda t: t * t * t * (10 - 15 * t + 6 * t * t))(np.clip((x - a) / (b - a), 0, 1))
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
smax = lambda a, b, k: -smin(-a, -b, k)


def sdf_mesh(f, lo, hi, h):
    lo = np.asarray(lo, float)
    n = np.ceil((np.asarray(hi) - lo) / h).astype(int) + 1
    g = [lo[i] + np.arange(n[i]) * h for i in range(3)]
    X, Y, Z = np.meshgrid(*g, indexing='ij')
    v = f(X, Y, Z).astype(np.float32)
    V, F, _, _ = measure.marching_cubes(v, 0.0, spacing=(h,) * 3)
    G = np.gradient(v, h)
    p = V / h
    N = unit(np.stack([nd.map_coordinates(k, p.T, order=1, mode='nearest') for k in G], 1))
    m = Mesh(V + lo, F, N)
    m.A = {'pref': m.V.copy()}
    return m


ell = lambda X, Y, Z, c, r: (lambda k0, k1: k0 * (k0 - 1) / np.maximum(k1, 1e-9))(
    np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2),
    np.sqrt(((X - c[0]) / r[0] ** 2) ** 2 + ((Y - c[1]) / r[1] ** 2) ** 2 + ((Z - c[2]) / r[2] ** 2) ** 2),
)
# ---------------------------------------------------------------- body
CX = -1.05
ZM = 1.18
HD = 2.86


def plan(ph):
    """outline of the closed wing cases seen from above, distance from the middle"""
    c, s = np.cos(ph), np.sin(ph)
    fr = c > 0
    a = np.where(fr, 2.78, 2.92)
    b = 2.84
    n = np.where(fr, 2.45, 2.12)
    return (np.abs(c / a) ** n + np.abs(s / b) ** n) ** (-1 / n)


def dome(r):
    return HD * np.maximum(1 - np.maximum(r, 0) ** 2.25, 0) ** 0.56


@functools.lru_cache(None)
def elytron():
    """left wing case: half a dome with a thickness, edges rolled in"""
    nr, nf = 110, 170
    q = np.linspace(0, 1, nr)
    r = np.sin(q * np.pi / 2) ** 0.92
    r = np.r_[r[:-1], 0.9995]
    ph = np.linspace(0, np.pi, nf)
    R_ = plan(ph)

    def P(k):  # k: how far inside the outer surface
        rr = np.minimum(r, 1 - k * 0.022)
        x = CX + rr[:, None] * (R_ - k * 0.055)[None] * np.cos(ph)[None]
        y = rr[:, None] * (R_ - k * 0.055)[None] * np.sin(ph)[None]
        z = ZM + dome(rr)[:, None] * np.ones(nf)[None] - k * 0.075
        z = z - 0.045 * np.exp(-((y / 0.055) ** 2)) * (1 - k)
        y = y + 0.012 + k * 0.05 * np.exp(-((y / 0.12) ** 2))
        return np.stack([x, y, z], 2)

    A, B = P(0.0), P(1.0)
    V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)])
    i, j = np.meshgrid(np.arange(nr - 1), np.arange(nf - 1), indexing='ij')
    Q = np.stack([i * nf + j, (i + 1) * nf + j, (i + 1) * nf + j + 1, i * nf + j + 1], 2).reshape(-1, 4)
    o = nr * nf
    k = np.arange(nf - 1)
    l = np.arange(nr - 1)
    E = [
        np.stack([(nr - 1) * nf + k, o + (nr - 1) * nf + k, o + (nr - 1) * nf + k + 1, (nr - 1) * nf + k + 1], 1),
        np.stack([l * nf, o + l * nf, o + (l + 1) * nf, (l + 1) * nf], 1),
        np.stack([l * nf + nf - 1, (l + 1) * nf + nf - 1, o + (l + 1) * nf + nf - 1, o + l * nf + nf - 1], 1),
    ]
    m = Mesh(V, np.concatenate([Q, Q[:, ::-1] + o] + E))
    m.A = {
        'pref': np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3) * [1, 1, 1]]),
        'inner': np.r_[np.zeros(o), np.ones(o)],
    }
    return m.smooth(60)


def mir(m):
    q = Mesh(m.V * [1, -1, 1], m.F[:, ::-1], None if m.N is None else m.N * [1, -1, 1], m.UV, dict(m.A))
    return q


@functools.lru_cache(None)
def parts():
    """shield, head, eyes, underside"""

    def pron(X, Y, Z):
        d = ell(X, Y, Z, (1.62, 0, 1.62), (1.36, 2.12, 1.55))
        rear = (1.50 - 0.10 * np.abs(Y) ** 1.6) - X
        d = smax(d, rear * 0.95, 0.10)
        d = smax(d, (1.30 + 0.10 * (X - 1.5)) - Z, 0.12)
        notch = ell(X, Y, Z, (3.42, 0, 1.7), (0.98, 1.30, 1.35))
        d = smax(d, -notch, 0.10)
        return d

    def head(X, Y, Z):
        d = ell(X, Y, Z, (2.72, 0, 1.72), (0.88, 1.02, 0.74))
        d = smin(d, ell(X, Y, Z, (3.36, 0, 1.46), (0.36, 0.60, 0.36)), 0.16)
        lab = ell(X, Y, Z, (3.62, 0, 1.32), (0.20, 0.40, 0.16))
        d = smin(d, lab, 0.05)
        for s in (-1, 1):
            d = smin(d, ell(X, Y, Z, (3.42, 0.46 * s, 1.62), (0.15, 0.15, 0.14)), 0.06)
        return d

    def under(X, Y, Z):
        ab = ell(X, Y, Z, (-1.0, 0, 1.62), (2.78, 2.52, 1.06))
        seg_ = np.abs(((X + 4.0) * 1.75) % 1 - 0.5) * 2
        ab = smax(ab, Z - 2.30 - 0.012 * (X + 1.0) ** 2 * 0, 0.42)
        ab = ab + 0.045 * ss(0.80, 1.0, seg_) * ss(0.9, -0.2, X)
        th = ell(X, Y, Z, (1.05, 0, 1.62), (1.55, 1.95, 1.02))
        d = smin(ab, th, 0.35)
        d = smax(d, -(ell(X, Y, Z, (1.55, 0, 3.35), (1.0, 1.5, 0.55))), 0.1)
        return d

    P = sdf_mesh(pron, (1.2, -2.3, 1.1), (3.2, 2.3, 3.4), 0.032)
    H = sdf_mesh(head, (1.7, -1.25, 0.8), (3.95, 1.25, 2.6), 0.026)
    U = sdf_mesh(under, (-4.0, -2.7, 0.4), (2.8, 2.7, 3.0), 0.045)
    sc = sdf_mesh(
        lambda X, Y, Z: smax(
            smax(
                np.abs(Z - 3.06 + 0.28 * (X - 1.5)) - 0.06, np.abs(Y) - 0.34 * np.clip((X - 0.98) / 0.55, 0, 1), 0.05
            ),
            X - 1.62,
            0.05,
        ),
        (0.8, -0.5, 2.7),
        (1.8, 0.5, 3.4),
        0.022,
    )
    return P, H, U, sc


def eye():
    m = ball(1.0, 40).xf(SCL(0.34, 0.21, 0.33))
    return m


def seg(L, pr, sy=1.0, n=20):
    """leg part along +z from (fraction, radius) pairs"""
    t = np.linspace(0, 1, 34)
    a, b = zip(*pr)
    r = np.interp(t, a, b)
    r = nd.gaussian_filter1d(r, 1.6, mode='nearest')
    e = np.sqrt(np.maximum(1 - ((np.abs(t - 0.5) - 0.5 + 0.035) / 0.035).clip(0, 1) ** 2, 0))
    return lathe(np.c_[r * e, t * L], n, 60).xf(SCL(1.0, sy, 1.0))


LEG = {1: (1.55, 1.40, 0.86), 2: (1.72, 1.58, 0.95), 3: (1.85, 1.75, 1.02)}


@functools.lru_cache(None)
def leg(k):
    f, t, a = LEG[k]
    fe = seg(f, [(0, 0.12), (0.3, 0.235), (0.6, 0.225), (0.92, 0.135), (1, 0.11)], 0.72)
    ti = seg(t, [(0, 0.075), (0.12, 0.088), (0.7, 0.105), (0.93, 0.13), (1, 0.10)], 0.85)
    ta = [
        seg(a * 0.40, [(0, 0.050), (0.75, 0.088), (1, 0.07)], 0.8),
        seg(a * 0.30, [(0, 0.045), (0.7, 0.098), (1, 0.07)], 0.8).xf(T(0, 0, a * 0.36)),
        seg(a * 0.42, [(0, 0.038), (0.6, 0.050), (1, 0.052)]).xf(T(0, 0, a * 0.60)),
    ]
    for s in (-1, 1):
        u = np.linspace(0, 1, 12)
        ta.append(
            tube(
                np.c_[0.03 * s + 0.085 * s * u, -0.10 * u**1.8, a * 0.98 + 0.17 * u - 0.03 * u * u],
                0.026 * (1 - 0.86 * u) + 0.003,
                8,
            )
        )
    return fe, ti, join(ta)


def setae(m, n, L, seed, r=0.0052, lean=0.55, zup=None):
    """short hairs standing on a mesh"""
    t = m.tri()
    a = np.linalg.norm(facen(m.V, t), axis=1)
    rng = np.random.default_rng(seed)
    i = rng.choice(len(t), n, p=a / a.sum())
    u = rng.random((n, 2))
    f = u.sum(1) > 1
    u[f] = 1 - u[f]
    w = np.c_[1 - u.sum(1), u]
    p = (m.V[t[i]] * w[:, :, None]).sum(1)
    N = unit((m.N[t[i]] * w[:, :, None]).sum(1))
    d = np.array([0, 0, 1.0]) if zup is None else np.asarray(zup, float)
    d = d - N * (N @ d)[:, None]
    d = unit(d + rng.normal(size=(n, 3)) * 0.25)
    l = L * (0.6 + 0.7 * rng.random(n))[:, None]
    q = np.linspace(0, 1, 5)[None, :, None]
    P = p[:, None] + (N[:, None] * (1 - lean * q * 0.5) + d[:, None] * lean * q) * q * l[:, None]
    return Curves(P, np.repeat((r * (1 - 0.8 * np.linspace(0, 1, 5)))[None], n, 0))


# ---------------------------------------------------------------- folding wings
LW = 10.6
C0_ = 1.30
S1, S2 = 3.70, 7.20
K_ = -0.20  # length, long crease, where the two cross folds sit, their slant


def lead(s):
    u = np.clip(s / LW, 0, 1)
    return -0.42 * np.sin(np.pi * u**0.9) ** 0.9 * (1 - 0.25 * u)


def trail_(s):
    u = np.clip(s / LW, 0, 1)
    w = np.interp(
        u,
        [0, 0.04, 0.12, 0.25, 0.38, 0.5, 0.62, 0.75, 0.86, 0.94, 0.98, 1.0],
        [0.55, 0.85, 1.9, 3.05, 3.45, 3.55, 3.62, 3.45, 2.85, 1.85, 1.05, 0.30],
    )
    return w - 0.42 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.9) ** 0.9 * (1 - 0.25 * u)


@functools.lru_cache(None)
def flat():
    """grid over the opened wing: s along the span, c back from the leading edge"""
    ns, nc = 300, 96
    u = np.linspace(0, 1, ns)
    u = np.where(u > 0.9, 0.9 + 0.1 * np.sin((u - 0.9) / 0.1 * np.pi / 2), u)
    u = u / u.max()
    s = u * (LW - 0.02)
    w = np.linspace(0, 1, nc)
    a, b = lead(s), nd.gaussian_filter1d(trail_(s), 3.0)
    a = nd.gaussian_filter1d(a, 3.0)
    q = a[:, None] + (b - a)[:, None] * w[None]
    return np.stack([np.repeat(s[:, None], nc, 1), q], 2)


def rotv(ax, ang):
    return R(ax, math.degrees(ang))[:3, :3]


SH_ = np.array([1.0, 0, 0])
EL = unit(np.array([K_, -1.0, 0]))
ET = unit(np.array([K_, 1.0, 0]))


def _root(r1):
    D = rotv(SH_, r1) @ ET
    f = lambda x: (rotv(EL, x) @ SH_) @ D - SH_ @ ET
    g = np.linspace(-3.139, 3.139, 2513)
    v = np.array([f(x) for x in g])
    z = []
    for i in np.nonzero(np.diff(np.sign(v)))[0]:
        a, b = g[i], g[i + 1]
        fa = f(a)
        for _ in range(60):
            m = (a + b) / 2
            fm = f(m)
            if fm * fa > 0:
                a, fa = m, fm
            else:
                b = m
        if abs(a) > 0.02:
            z.append(a)
    return z


RATIO = [math.tan(x / 2) / math.tan(0.5) for x in _root(1.0)][
    0
]  # flat-folding vertex: the half-angle tangents keep one fixed ratio


def panels(r1):
    """rigid placements of the six panels when the long crease is folded by r1"""

    def vert(RA, OA, V, r):  # RA,OA place the leading inner panel; V is the vertex in the flat wing
        p = RA @ V + OA
        r2 = 2 * math.atan(RATIO * math.tan(r / 2)) if abs(r) < math.pi - 1e-6 else math.copysign(math.pi, RATIO * r)
        D = RA @ rotv(SH_, r)
        B = RA @ rotv(EL, r2)
        a, b = B @ SH_, D @ ET
        a0, b0 = SH_, ET
        F = lambda a, b: np.stack([a, unit(np.cross(a, b)), np.cross(a, unit(np.cross(a, b)))], 1)
        C = F(a, b) @ F(a0, b0).T
        return (D, p - D @ V), (B, p - B @ V), (C, p - C @ V)

    A = (np.eye(3), np.zeros(3))
    V1 = np.array([S1, C0_, 0])
    V2 = np.array([S2, C0_, 0])
    D1, B1, C1 = vert(*A, V1, r1)
    rel = B1[0].T @ C1[0]
    r3 = math.atan2(rel[2, 1], rel[1, 1])
    D2, B2, C2 = vert(*B1, V2, r3)
    return (A, D1), (B1, C1), (B2, C2)


OFFS = np.array(
    [(0, 0)]
    + [(0.55 * math.cos(a), 0.55 * math.sin(a)) for a in np.arange(6) * np.pi / 3]
    + [(math.cos(a), math.sin(a)) for a in np.arange(12) * np.pi / 6]
)
WTS = np.r_[0.12, np.full(6, 0.07), np.full(12, 0.46 / 12)]
WTS /= WTS.sum()


def fold(Q, r1, soft=0.17):
    """flat wing points to space; creases rounded by averaging the fold over a small disc"""
    Pn = panels(r1)
    out = np.zeros((len(Q), 3))
    for o, w in zip(OFFS * soft, WTS):
        q = Q + o
        h = np.abs(q[:, 1] - C0_) * K_
        c = (q[:, 0] > S1 + h).astype(int) + (q[:, 0] > S2 + h)
        r = (q[:, 1] > C0_).astype(int)
        X = np.c_[q, np.zeros(len(q))]
        for a in range(3):
            for b in range(2):
                m = (c == a) & (r == b)
                if m.any():
                    M, O = Pn[a][b]
                    out[m] += w * (X[m] @ M.T + O)
    return out


VEINS = [
    (0.075, [(0, 0.10), (1.5, -0.12), (3.2, -0.26), (4.9, -0.34), (6.2, -0.36), (7.6, -0.27), (8.8, -0.1)]),
    (0.060, [(0, 0.30), (1.4, 0.12), (3.0, -0.02), (4.3, -0.10), (4.95, -0.2)]),
    (0.050, [(0, 0.45), (1.3, 0.62), (2.8, 0.92), (4.4, 1.16), (5.6, 1.5), (6.9, 2.1), (7.7, 2.75)]),
    (0.040, [(0.1, 0.62), (1.2, 1.1), (2.4, 1.75), (3.7, 2.35), (4.6, 2.95)]),
    (0.034, [(0.1, 0.72), (0.9, 1.45), (1.8, 2.25), (2.6, 2.85)]),
    (0.030, [(0.1, 0.78), (0.6, 1.4), (1.05, 1.75)]),
    (0.032, [(3.2, 1.0), (3.3, 1.5), (3.05, 2.05)]),
    (0.030, [(4.6, -0.12), (5.4, 0.35), (6.6, 0.62), (8.2, 0.85), (9.4, 0.9)]),
    (0.026, [(5.5, 0.38), (6.6, 1.1), (8.0, 1.6), (9.2, 1.75)]),
]


@functools.lru_cache(None)
def vein_attr():
    from scipy.interpolate import CubicSpline

    Q = flat().reshape(-1, 2)
    v = np.zeros(len(Q))
    L = []
    for w, p in VEINS:
        p = np.array(p, float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        c = CubicSpline(t, p)(np.linspace(0, t[-1], 140))
        d = np.min(np.linalg.norm(Q[:, None] - c[None], axis=2), 1)
        f = ss(1.0, 0.25, d / (w * 1.6))
        v = np.maximum(v, f * (1.0 if w > 0.045 else 0.75))
        L.append((c, w))
    return v, L


SP = lambda s: ss(0.0, 0.5, s)


def wing_pts(Q, r1, flex=0.0, twist=0.0):
    """fold, then bend as air loads it: flex lifts the tip, twist trails the hind edge"""
    P = fold(Q, r1)
    s, c = Q[:, 0] / LW, Q[:, 1]
    o = 1 - np.clip(abs(r1) / 0.9, 0, 1)
    P[:, 2] += o * (
        flex * LW * 0.30 * s**2.2
        + twist * np.maximum(c - 0.2, 0) ** 1.35 * (0.25 + 0.9 * s) * 0.30
        + 0.05 * np.sin(c * 4.2 - s * 2.0) * s**0.5 * ss(0.0, 0.5, c)
        + 0.16 * np.sin(np.pi * np.clip(c / 3.6, 0, 1)) * (1 - 0.6 * s)
    )
    return P


def wing_mesh(st):
    """st: list of (fold, flex, twist, placement) one per motion key"""
    G = flat()
    ns, nc = G.shape[:2]
    Q = G.reshape(-1, 2)
    K = []
    for r1, fl, tw, M in st:
        K.append(wing_pts(Q, r1, fl, tw) @ M[:3, :3].T + M[:3, 3])
    i, j = np.meshgrid(np.arange(ns - 1), np.arange(nc - 1), indexing='ij')
    F = np.stack([i * nc + j, (i + 1) * nc + j, (i + 1) * nc + j + 1, i * nc + j + 1], 2).reshape(-1, 4)
    N = [vn(k, F) for k in K]
    m = Mesh(
        K[0],
        F,
        N if len(K) > 1 else N[0],
        None,
        {'vein': vein_attr()[0], 'pref': np.c_[Q, np.zeros(len(Q))]},
        K if len(K) > 1 else None,
    )
    m.stat = None
    V = []
    for c, w in vein_attr()[1]:
        k = []
        for r1, fl, tw, M in st:
            p = wing_pts(c, r1, fl, tw)
            k.append(
                tube(
                    p @ M[:3, :3].T + M[:3, 3],
                    np.interp(np.linspace(0, 1, len(c)), [0, 0.08, 0.5, 1], [w * 0.5, w * 0.62, w * 0.42, w * 0.12]),
                    8,
                    ang=None,
                )
            )
        V.append(k)
    vk = [join([v[a] for v in V]) for a in range(len(st))]
    vm = vk[0].smooth(70)
    vm = (
        moved(vm, vk[1].V) if len(vk) > 1 else vm
    )  # smoothed once, so both ends of the shutter keep the same point order
    return m, vm


def vn(V, F):
    f = facen(V, F)
    n = np.zeros_like(V)
    for k in range(F.shape[1]):
        np.add.at(n, F[:, k], f)
    return unit(n)


# ---------------------------------------------------------------- pencil
AL = math.radians(11.5)
TA = math.tan(AL)
AP = 3.45
RC = 0.9
ELEV = 47.0
TIP = np.array([10.0, 0.0, 62.0])
AX = np.array([math.cos(math.radians(ELEV)), 0, math.sin(math.radians(ELEV))])
NU = np.array([-AX[2], 0, AX[0]])
SD = np.cross(NU, AX)  # along to the tip, top face, left of a beetle walking up
PF = np.eye(4)
PF[:3, 0] = AX
PF[:3, 1] = SD
PF[:3, 2] = NU
PF[:3, 3] = TIP


def hexd(y, z):
    """rounded hexagon, one flat facing +z"""
    x = np.abs(y)
    q = np.abs(z)
    kx, ky, kz = -0.8660254, 0.5, 0.5773503
    r = AP - RC
    d = 2 * np.minimum(kx * x + ky * q, 0)
    x = x - d * kx
    q = q - d * ky
    x = x - np.clip(x, -kz * r, kz * r)
    q = q - r
    return np.sqrt(x * x + q * q) * np.where(q > 0, 1.0, -1.0) - RC


def pen_sdf(p):  # local: tip at the origin, body of the pencil along -x
    r = np.hypot(p[..., 1], p[..., 2])
    c = (r + p[..., 0] * TA) * math.cos(AL)
    return np.maximum(hexd(p[..., 1], p[..., 2]), np.maximum(c, p[..., 0] + 0.55))


def snap(p, n=14):
    """nearest point on the pencil, and the way the surface faces there"""
    p = np.array(p, float)
    e = 1e-3
    for _ in range(n):
        d = pen_sdf(p)
        g = np.array([(pen_sdf(p + e * v) - pen_sdf(p - e * v)) / (2 * e) for v in np.eye(3)])
        g = g / (np.linalg.norm(g) + 1e-9)
        p = p - g * d * 0.9
    return p, g


def pencil_mesh():
    import pencil_shot as q

    na = 720
    th = np.arange(na) * 2 * np.pi / na
    xs = np.r_[np.linspace(0.35, 24, 320), np.linspace(24.3, 95, 30)]
    r = np.minimum(
        xs[:, None] * TA + 0.045 * np.sin(xs * 9.0)[:, None] * np.maximum(np.sin(th * 2 + xs[:, None] * 0.9), 0) * 0,
        q.rhex(th)[None],
    )
    rim = 0.35 * TA
    cap = np.array([0.0, 0.25, 0.6, 0.85, 1.0])
    xc = 0.35 - 0.10 * np.sqrt(1 - cap**2)
    X = np.r_[xc[:-1], xs]
    Rr = np.concatenate([np.repeat((cap[:-1] * rim)[:, None], na, 1) + 1e-4, r])
    V = np.stack([-np.repeat(X[:, None], na, 1), Rr * np.sin(th)[None], Rr * np.cos(th)[None]], 2)
    n = len(X)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(na), indexing='ij')
    j2 = (j + 1) % na
    Q = np.stack([i * na + j, i * na + j2, (i + 1) * na + j2, (i + 1) * na + j], 2).reshape(-1, 4)
    m = Mesh(V.reshape(-1, 3), Q)
    c = m.V.mean(0)
    f = facen(m.V, m.F)
    a = ((m.V[m.F[:, 0]] - c * [1, 0, 0] * 0)[:, 1:] * f[:, 1:]).sum()
    m.F = m.F if a > 0 else m.F[:, ::-1]
    m.A = {
        'pref': np.stack([np.repeat(X[:, None], na, 1), Rr * np.cos(th)[None], Rr * np.sin(th)[None]], 2).reshape(
            -1, 3
        )
    }
    return m.smooth(24)


# ---------------------------------------------------------------- timing
T_TIP, T_EL, T_WG, T_FL, T_GO = 2.75, 3.35, 3.95, 6.15, 6.95
D0, D1 = 20.5, 4.35


def dist(t):
    """how far from the tip the middle of the body is"""
    u = np.clip(t / T_TIP, 0, 1)
    w = u + 0.11 * np.sin(np.pi * 2 * u) * 0
    w = 1.12 * u - 0.12 * u**1
    e = np.where(u < 0.8, u * 1.111, 1 - 0.111 * 0 - (1 - u) ** 2 / 0.04 * 0.111)
    e = np.where(u < 0.8, u / 0.9, 1 - (1 - u) ** 2 * (1 / 0.9) / (2 * 0.2))
    return D0 + (D1 - D0) * e


def stance(d, t=0.0):
    """body placement on the pencil at distance d, in pencil space"""
    q = lambda x: min(x * TA, AP)
    w = np.exp(-0.5 * (np.linspace(-2, 2, 9)) ** 2)
    w /= w.sum()
    xs = d + np.linspace(-2, 2, 9) * 1.7
    z = sum(a * q(max(x, 0)) for a, x in zip(w, xs))
    e = 0.4
    z1 = sum(a * q(max(x - e, 0)) for a, x in zip(w, xs))
    z2 = sum(a * q(max(x + e, 0)) for a, x in zip(w, xs))
    pit = math.atan2(z2 - z1, 2 * e)
    return T(-d, 0, z) @ R('y', math.degrees(pit))


CYC = 0.40
DUTY = 0.60
HIP = {1: (1.72, 0.72, 1.02), 2: (0.55, 1.00, 0.95), 3: (-0.70, 0.95, 0.98)}
FOOT = {1: (3.05, 2.05), 2: (0.45, 3.05), 3: (-2.15, 2.65)}
GR = {(1, 1): 0.0, (2, -1): 0.0, (3, 1): 0.0, (1, -1): 0.5, (2, 1): 0.5, (3, -1): 0.5}


def body(t):
    """body placement in the world"""
    d = float(dist(t))
    M = stance(d)
    w = 1 - ss(T_TIP - 0.25, T_TIP + 0.1, t)
    f = 2 * np.pi * t / CYC
    bob = (
        T(0, 0.07 * math.sin(f) * w, 0.045 * math.sin(2 * f + 0.6) * w)
        @ R('z', 2.6 * math.sin(f) * w)
        @ R('x', 1.8 * math.sin(f + 1.0) * w)
    )
    crouch = -0.26 * ss(9.0, 4.5, d)
    lift = ss(T_EL - 0.2, T_WG + 0.3, t)
    M = (
        M
        @ T(0, 0, crouch + 0.18 * lift)
        @ bob
        @ T(-2, 0, 0)
        @ R('y', -7.0 * lift + 3.5 * math.exp(-(((t - T_GO + 0.10) / 0.09) ** 2)))
        @ T(2, 0, 0)
    )
    if t > T_GO:  # away
        u = t - T_GO
        W = PF @ M
        g = 1.0
        dr = np.array([0.60, -0.30, 0.90])
        k = 6.2 * u * u + 3.2 * u
        pos = (
            W[:3, 3]
            + dr * k
            + np.array([1.4 * u**2.4, -1.0 * u**2.4, 0.35 * math.sin(u * 2 * np.pi * FB) * ss(0, 0.4, u)])
        )
        M2 = np.eye(4)
        M2[:3, :3] = W[:3, :3]
        pt = lambda a: ss(0, 1.1, u) * a
        Q = (
            T(*pos)
            @ R('z', pt(-20.0))
            @ M2
            @ R('y', pt(24.0) + 1.8 * math.sin(u * 2 * np.pi * FB))
            @ R('x', pt(-9.0))
        )
        return Q
    return PF @ M


def foothold(k, s, n):
    """where foot (k,s) is planted during its n-th step, in the world"""
    tm = (n + GR[(k, s)] + DUTY / 2) * CYC
    q = stance(float(dist(max(tm, 0.0) if tm < T_TIP + 0.2 else T_TIP + 0.2)))
    x, y = FOOT[k]
    p = q @ np.array([x, s * y, 0, 1.0])
    p, g = snap(p[:3])
    return p, g


_fh = functools.lru_cache(None)(foothold)
NLAST = int(T_TIP / CYC)


def foot(k, s, t):
    """foot tip, surface normal and how loaded it is"""
    ph = t / CYC - GR[(k, s)]
    n = math.floor(ph)
    u = ph - n
    n_ = min(n, NLAST)
    if n > NLAST:
        u = 0.0
    a, ga = _fh(k, s, n_)
    if u <= DUTY or n_ >= NLAST:
        p, g, l = a, ga, 1.0
    else:
        b, gb = _fh(k, s, n_ + 1)
        w = (u - DUTY) / (1 - DUTY)
        e = w * w * (3 - 2 * w)
        g = unit(ga * (1 - e) + gb * e)
        p = a * (1 - e) + b * e + g * 0.62 * math.sin(np.pi * w) ** 0.9
        l = 0.0
    return PF[:3, :3] @ p + PF[:3, 3], PF[:3, :3] @ g, l


DANG = {1: ((3.1, 1.9, 0.55), 0.02), 2: ((0.2, 3.0, -0.25), 0.10), 3: ((-2.6, 2.3, -0.75), 0.17)}


def limb(k, s, t, B):
    """placements of the three leg parts"""
    f, ti, ta = LEG[k]
    h = (B @ np.array([*(np.array(HIP[k]) * [1, s, 1]), 1.0]))[:3]
    p, g, _ = foot(k, s, t)
    up = B[:3, 2]
    if t > T_GO:
        d, lag = DANG[k]
        w = float(ss(0, 0.34, t - T_GO - lag * 0.6))
        q = (B @ np.array([d[0], d[1] * s, d[2] + 0.10 * math.sin((t - T_GO) * 11 + k * 2 + s), 1.0]))[:3]
        p = p * (1 - w) + q * w
        g = unit(g * (1 - w) + unit(up * 0.6 + B[:3, 0] * (-0.2)) * w)
    if t <= T_GO and k == 1 and T_TIP + 0.1 < t:
        p = p + PF[:3, :3] @ np.array([0.0, 0, 0])
    o = p - h
    o = o - g * (o @ g)
    o = unit(o)
    an = p - o * ta * 0.80 + g * ta * 0.50
    v = an - h
    L = np.linalg.norm(v)
    m = (f + ti) * 0.985
    if L > m:
        an = h + v * m / L
        v = an - h
        L = m
    pole = unit(up * 1.0 + unit(o) * 0.55)
    x = v / L
    pz = unit(pole - x * (pole @ x))
    ca = (f * f + L * L - ti * ti) / (2 * f * L)
    ca = np.clip(ca, -1, 1)
    kn = h + x * f * ca + pz * f * math.sqrt(1 - ca * ca)
    q = p - an
    lt = np.linalg.norm(q)
    sd = np.cross(x, pz)
    return [T(*h) @ align(kn - h, sd), T(*kn) @ align(an - kn, sd), T(*an) @ align(q, -g) @ SCL(1, 1, lt / ta)]


FS = -1.0
UP = 28.0  # which way the hind half tucks, and how far the wing lifts as it swings out
FB = 3.05  # wing beats per second of film
HE = np.array([1.45, 1.30, 2.72])
HW = np.array([0.42, 1.18, 2.70])


def case(t, s):
    """left (1) or right (-1) wing case in body space"""
    a = float(sq(T_EL, T_EL + 0.75, t))
    b = float(sq(T_EL + 0.22, T_EL + 1.25, t))
    q = 0.02 * math.sin(t * 2 * np.pi * FB + 0.8) * ss(T_FL, T_FL + 0.3, t)
    M = T(*HE) @ R('x', (20 * a + 38 * b) + q * 57) @ R('z', -88 * b) @ R('y', 19 * a - 8 * b) @ T(*-HE)
    if s < 0:
        F = np.diag([1.0, -1, 1, 1])
        M = F @ M @ F
    return M


def wing_state(t, s):
    """fold angle, flex, twist and placement (body space) of a wing"""
    lag = 0.05 if s < 0 else 0.0
    tt = t - lag
    sw = float(sq(T_WG, T_WG + 1.15, tt))
    u = tt - (T_WG + 0.30)
    op = float(sq(0, 1.60, u))
    r = 3.112 * (1 - op)
    # r is the cross folds; the long crease follows from it
    if u > 1.60:
        r = -0.30 * math.exp(-(u - 1.60) * 4.2) * math.sin((u - 1.60) * 13.0)
    r1 = 2 * math.atan(math.tan(r / 2) / abs(RATIO))
    r1 = FS * (r1 if abs(r1) > 0.004 else 0.004 * (1 if r1 >= 0 else -1))
    w = 2 * np.pi * FB * (t - T_FL)
    am = float(ss(T_FL, T_FL + 0.35, t))
    st = am * math.sin(w)
    flap = 9.0 * sw + (42.0 * st - 5 * am)
    tw = am * math.cos(w)
    span = R('z', -4.0 + 94.0 * (1 - sw))  # folded it points back along the body, opened it points out
    F = np.eye(4)
    F[:3, 0] = (0, 1, 0)
    F[:3, 1] = (-1, 0, 0)
    F[:3, 2] = (0, 0, 1)  # wing axes: span, back, up
    rest = 1 - sw
    M = (
        T(HW[0], HW[1], HW[2] + (0.30 if s > 0 else -0.04) * rest)
        @ R('x', flap * sw - 3 * rest)
        @ R('y', -7.0 * rest)
        @ R('z', -0.0 + 0.0)
        @ R('z', (8.0 + 4 * tw) * sw)
        @ span
        @ F
        @ R('y', -UP * 4 * sw * rest)
        @ R('x', (-20.0 * tw - 6.0 * am) * sw)
        @ T(0, -0.25, 0)
    )
    fl = -0.42 * tw * am - 0.10 * st * am + 0.10 * math.exp(-max(u - 1.2, 0) * 3) * math.sin(max(u - 1.2, 0) * 12)
    twi = 0.9 * tw * am
    if s < 0:
        Q = np.diag([1.0, -1, 1, 1])
        M = Q @ M
    return r1, fl, twi, M


def antenna(t, s):
    a = 0.35 * math.sin(t * 5.1 + s) + 0.22 * math.sin(t * 8.3 + 2 * s)
    b = 0.30 * math.sin(t * 4.3 + 1.5 * s + 0.5)
    u = np.linspace(0, 1, 34)
    d = unit(np.array([0.72 + 0.18 * a, s * (0.72 - 0.15 * a), 0.16 + 0.4 * b]))
    e = unit(np.array([0.90, s * (0.30 + 0.25 * a), -0.30 + 0.5 * b]))
    P = np.array([3.28, s * 0.66, 1.70]) + np.outer(u * 1.55, d) * (1 - u * 0.5)[:, None] + np.outer(u**2 * 0.9, e)
    r = np.interp(u, [0, 0.08, 0.6, 0.72, 0.86, 0.97, 1], [0.055, 0.036, 0.032, 0.045, 0.078, 0.070, 0.02]) * (
        1 + 0.10 * np.cos(u * 11 * 2 * np.pi)
    )
    return tube(P, r, 12)


def palp(t, s):
    a = 0.12 * math.sin(t * 9 + s * 2)
    u = np.linspace(0, 1, 18)
    P = np.c_[3.45 + 0.42 * u, s * (0.30 + 0.22 * u + 0.05 * a), 1.30 - 0.34 * u + a * u * 0.3]
    return tube(P, np.interp(u, [0, 0.55, 0.75, 0.95, 1], [0.045, 0.05, 0.085, 0.10, 0.03]), 12)


ELY = '''shader ely(color p=0, float inner=0, int what=0, output color result=0){ float y=abs(p[1]); float w=.045*(float)noise("snoise",p*2.3)+.02*(float)noise("snoise",p*7.); float d=length(vector(p[0]-1.28,p[1]*.86,0))-.66; d=min(d,length(vector(p[0]-.30,(y-2.02)*1.15,(p[2]-2.6)*.6))-.52); d=min(d,length(vector(p[0]+1.02,y-1.12,0))-.60); d=min(d,length(vector(p[0]+2.62,(y-1.20)*1.05,0))-.50); float sp=1-smoothstep(-.035,.035,d+w); float wh=1-smoothstep(-.05,.05,length(vector((p[0]-1.66)*1.3,y-.80,0))-.21+w); float n=.5+.5*(float)noise("snoise",p*.8); float pit=(float)noise("snoise",p*16.);
 color red=mix(color(.52,.018,.004),color(.62,.050,.006),n); red*=1+.05*pit; color c=mix(red,color(.0075,.0065,.006),sp); c=mix(c,color(.62,.55,.42),wh*(1-sp)); if(inner>.5) c=mix(color(.36,.075,.018),color(.05,.018,.010),sp*.75); if(what==1) c=color((inner>.5)?.38:mix(.20,.16,sp)); if(what==2) c=color((inner>.5)?.15:1); result=c; }'''
ELN = '''shader eln(color p=0, float inner=0, output vector result=0){ float e=.012; float f0=0, fx=0, fy=0, fz=0; for(int k=0;k<4;k++){ point q=point(p[0],p[1],p[2])+((k==1)?vector(e,0,0):(k==2)?vector(0,e,0):(k==3)?vector(0,0,e):vector(0,0,0)); float f=(float)noise("cell",floor(q*7.)); point c=floor(q*7.); float best=9; for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) for(int l=-1;l<=1;l++){ point g=c+vector(i,j,l); vector h=(vector)noise("cell",g); best=min(best,length(vector(g+h-q*7.))); } float vv=smoothstep(.0,.34,best); vv+=.10*(float)noise("snoise",q*3.); if(k==0) f0=vv; else if(k==1) fx=vv; else if(k==2) fy=vv; else fz=vv; } vector g=vector(fx-f0,fy-f0,fz-f0)/e*((inner>.5)?.004:.0016); vector w=transform("object","common",g); result=normalize(N+w-N*dot(w,N)); }'''
PRO = '''shader pro(color p=0, output color result=0){ float y=abs(p[1]); float w=.05*(float)noise("snoise",p*3.); float d=max(max(1.30-y+.55*(p[0]-2.3),1.72-p[0]),-9.); float a=1-smoothstep(-.04,.04,d+w); result=mix(color(.0075,.0065,.006),color(.70,.64,.52),a); }'''
HEA = '''shader hea(color p=0, output color result=0){ float y=abs(p[1]); float d=length(vector((p[0]-3.18)*.9,y-.44,(p[2]-2.12)*.8))-.155+.02*(float)noise("snoise",p*6.); float a=1-smoothstep(-.02,.02,d); float m=smoothstep(3.42,3.6,p[0])*(1-smoothstep(1.3,1.5,p[2])); result=mix(mix(color(.0075,.0065,.006),color(.10,.035,.012),m),color(.68,.62,.50),a); }'''
WIN = '''shader win(float vein=0, color p=0, int what=0, output color result=0){ float s=p[0], c=p[1]; float n=.5+.5*(float)noise("snoise",p*1.4); float base=exp(-s*.55)*.5+.25*smoothstep(.9,-.3,c)*(1-smoothstep(4.5,7.,s)); color t=mix(color(.80,.71,.56),color(.46,.27,.11),clamp(base+.16*n-.04,0,1)); color vc=color(.16,.065,.022); if(what==0) result=mix(t,vc,vein); else if(what==1) result=color(mix(.90,.08,vein)); else if(what==2) result=color(.34+.20*n+.10*(float)noise("snoise",p*4.+7.)+.018*s); }'''


def mats(S):
    m = S.mat
    ud = lambda a, t='float': node(
        f'user_data_{t}', 'ud_' + a, attribute='"%s"' % a, default=0.0 if t == 'float' else (0, 0, 0)
    )
    lk = lambda x, **k: x[:-2] + ''.join(f' param_{a} {v}\n' for a, v in k.items()) + '}\n'
    P = dict(p='ud_pref')
    m['ely'] = dict(
        pre=ud('pref', 'rgb')
        + ud('inner')
        + lk(osl('el_c', ELY, what=0), inner='ud_inner', **P)
        + lk(osl('el_r', ELY, what=1), inner='ud_inner', **P)
        + lk(osl('el_k', ELY, what=2), inner='ud_inner', **P)
        + lk(osl('el_n', ELN), inner='ud_inner', **P),
        base_color='@el_c',
        specular_roughness='@el_r.r',
        geometry_normal='@el_n',
        coat_weight='@el_k.r',
        coat_roughness=0.045,
        coat_ior=1.52,
        coat_darkening=0.5,
        base_diffuse_roughness=0.2,
    )
    blk = dict(specular_roughness=0.24, specular_ior=1.55, coat_weight=0.55, coat_roughness=0.10)
    pn = lk(osl('pr_n', ELN, inner=0.0), **P)
    m['shield'] = dict(blk, pre=pn + lk(osl('pr_c', PRO), **P), base_color='@pr_c', geometry_normal='@pr_n')
    m['headm'] = dict(blk, pre=lk(osl('he_c', HEA), **P), base_color='@he_c', geometry_normal='@pr_n')
    m['chitin'] = dict(blk, base_color=(0.0085, 0.0070, 0.0062))
    m['belly'] = dict(
        base_color=(0.013, 0.009, 0.007),
        specular_roughness=0.34,
        specular_ior=1.5,
        coat_weight=0.25,
        coat_roughness=0.2,
    )
    m['horn'] = dict(base_color=(0.17, 0.065, 0.020), specular_roughness=0.3, subsurface_weight=0.0, coat_weight=0.3)
    m['eyem'] = dict(base_color=(0.010, 0.009, 0.010), specular_roughness=0.12, coat_weight=1.0, coat_roughness=0.03)
    m['hair'] = dict(base_color=(0.42, 0.36, 0.27), specular_roughness=0.35, specular_weight=0.7)
    m['wing'] = dict(
        pre=ud('vein')
        + lk(osl('wi_c', WIN, what=0), vein='ud_vein', **P)
        + lk(osl('wi_t', WIN, what=1), vein='ud_vein', **P)
        + lk(osl('wi_f', WIN, what=2), vein='ud_vein', **P),
        base_color='@wi_c',
        transmission_weight='@wi_t.r',
        transmission_color='@wi_c',
        geometry_thin_walled=True,
        specular_roughness=0.09,
        specular_ior=1.56,
        thin_film_weight=1.0,
        thin_film_thickness='@wi_f.r',
        thin_film_ior=1.38,
    )
    m['vein'] = dict(base_color=(0.115, 0.045, 0.016), specular_roughness=0.28, coat_weight=0.4, coat_roughness=0.1)
    import pencil_shot as q

    o = []
    for k, w in (('pc', 0), ('pr', 1), ('pp', 2)):
        o.append(
            osl(k, q.PEN, what=w, paint=(0.012, 0.105, 0.060)).replace(
                '\n param_what', '\n param_p ud_pref\n param_what'
            )
        )
    m['pencil'] = dict(
        pre=''.join(o),
        base_color='@pc',
        specular_roughness='@pr.r',
        coat_weight='@pp.r',
        coat_roughness=0.05,
        base_diffuse_roughness=0.3,
    )


_pm = functools.lru_cache(None)(pencil_mesh)
_ey = functools.lru_cache(None)(eye)


@functools.lru_cache(None)
def hairs():
    P, H, U, sc = parts()
    o = {
        'hu': setae(U, 1500, 0.20, 1, zup=(-1, 0, -0.3)),
        'hh': setae(H, 420, 0.15, 2, zup=(1, 0, 0.2)),
        'hp': setae(P, 260, 0.07, 3, r=0.004, zup=(1, 0, 0.2)),
    }
    for k in (1, 2, 3):
        f, t, a = leg(k)
        o[f'f{k}'] = setae(f, 170, 0.16, 10 + k)
        o[f't{k}'] = setae(t, 260, 0.19, 20 + k)
        o[f'a{k}'] = setae(a, 170, 0.13, 30 + k)
    return o


def scene(sec, cam=None, shutter=1 / 24.0):
    S = Scene()
    studio.materials(S)
    studio.table(S)
    mats(S)
    ts = [sec] if not shutter else [sec, sec + shutter]
    pk = lambda L: L if len(L) > 1 else L[0]
    Bs = [body(t) for t in ts]
    P, H, U, sc = parts()
    hr = hairs()
    sway = lambda t: 0.0
    S.add('pencil', _pm(), 'pencil', PF)
    B = pk(Bs)
    S.add('shield', P, 'shield', B)
    S.add('head', H, 'headm', B)
    S.add('under', U, 'belly', B)
    S.add('scut', sc, 'chitin', B)
    for n, k in (('hu', 'under'), ('hh', 'head'), ('hp', 'shield')):
        S.add('h_' + n, hr[n], 'hair', B)
    for s in (1, -1):
        n = 'l' if s > 0 else 'r'
        S.add('eye' + n, _ey(), 'eyem', pk([b @ T(2.92, 0.90 * s, 1.84) @ R('z', 12 * s) for b in Bs]))
        S.add('case' + n, elytron() if s > 0 else mir(elytron()), 'ely', pk([b @ case(t, s) for b, t in zip(Bs, ts)]))
        S.add('ant' + n, antenna(sec, s), 'horn', B)
        S.add('palp' + n, palp(sec, s), 'horn', B)
        for k in (1, 2, 3):
            L = [limb(k, s, t, b) for t, b in zip(ts, Bs)]
            g = leg(k)
            for a, (nm, h) in enumerate((('fe', 'f'), ('ti', 't'), ('ta', 'a'))):
                M = pk([l[a] for l in L])
                S.add(f'{nm}{k}{n}', g[a], 'chitin', M)
                S.add(f'h{nm}{k}{n}', hr[f'{h}{k}'], 'hair', M)
        st = []
        for t, b in zip(ts, Bs):
            r1, fl, tw, M = wing_state(t, s)
            st.append((r1, fl, tw, b @ M))
        if sec > T_EL - 0.1:
            w, v = wing_mesh(st)
            S.add('wing' + n, w, 'wing')
            S.add('vein' + n, v, 'vein')
    studio.studio(S, scale=0.45, key=3.1, top=1.3, sky=0.32, wash=4.2)
    S.cam = cam or camera(sec)
    return S


def camera(sec):
    c = (PF @ stance(float(dist(sec))) @ np.array([-0.2, 0, 1.5, 1.0]))[:3]
    end = (PF @ stance(D1) @ np.array([-0.6, 0, 3.0, 1.0]))[:3]
    w = float(sq(2.0, 4.9, sec))
    to = c * (1 - w) + end * w
    rise = float(ss(T_GO + 0.15, DUR + 0.3, sec))
    to = to + np.array([1.5, -1.5, 4.2]) * rise
    dst = 47.0 + 19.0 * w + 14 * rise
    az = math.radians(-98 - 50 * w - 5 * sec / DUR)
    el = math.radians(11 + 21 * w - 6 * rise)
    e = to + dst * np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
    return dict(M=look(e, to), fov=21.0, focus=float(np.linalg.norm(e - to)) - 1.5, ap=1.0)
