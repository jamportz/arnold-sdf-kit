# Shot 16: a water balloon pricked with a pin, thousands of times slower than life. balloon/water.py moves the water; here it gets its skin, the rubber, the pin and the light.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
from oslib import osl
import studio, functools, water as wa

FPS, DUR = 24, 10.0
NF = 240
ss = wa.ss
when = wa.when
C = np.array([0, 0, 33.0])
PROF, TOP, LEVEL, POLE = wa.PROF, wa.TOP, wa.LEVEL, wa.POLE
az = math.radians(-24)
D0 = unit(np.array([math.cos(az), math.sin(az), 0.06]))
E1 = unit(np.cross([0, 0, 1.0], D0))
E2 = np.cross(D0, E1)  # where the pin goes in, and two directions round it
CW, SH = (
    62.0,
    1 / 3.4,
)  # the slack runs round the balloon at 62 mm a millisecond; let go, the rubber shrinks to 1/3.4 of its stretched length
RUN = os.environ.get('WATER', HERE + '/balloon/run')
_a = np.arctan2(PROF[:, 0], PROF[:, 1] - C[2])
_r = np.hypot(PROF[:, 0], PROF[:, 1] - C[2])
_o = np.argsort(_a)  # the outline seen from the middle: angle from straight up, distance


def reach(U):
    return np.interp(np.arccos(np.clip(U[..., 2], -1, 1)), _a[_o], _r[_o])


def skin(U):
    """point of the balloon in direction U, and the way it faces"""
    R = reach(U)
    e = 1e-3
    al = np.arccos(np.clip(U[..., 2], -1, 1))
    dR = (np.interp(al + e, _a[_o], _r[_o]) - np.interp(al - e, _a[_o], _r[_o])) / (2 * e)
    h = np.stack([U[..., 0], U[..., 1], 0 * al], -1)
    h /= np.maximum(np.linalg.norm(h, axis=-1, keepdims=True), 1e-6)
    T_ = h * np.cos(al)[..., None] - np.array([0, 0, 1.0]) * np.sin(al)[..., None]
    return C + U * R[..., None], unit(U - T_ * (dR / R)[..., None])


_b = np.arctan2(wa.BASE[:, 0], wa.BASE[:, 1] - C[2])
_rb = np.hypot(wa.BASE[:, 0], wa.BASE[:, 1] - C[2])
_ob = np.argsort(_b)
NECKR = 15.0
NECKA = float(
    np.interp(
        NECKR,
        PROF[: np.argmax(PROF[:, 0]), 0],
        np.arctan2(PROF[: np.argmax(PROF[:, 0]), 0], PROF[: np.argmax(PROF[:, 0]), 1] - C[2]),
    )
)  # the thick rubber near the knot is a piece of its own: how wide, and the angle it covers


def direc(th, ps):
    return np.cos(th)[..., None] * D0 + np.sin(th)[..., None] * (
        np.cos(ps)[..., None] * E1 + np.sin(ps)[..., None] * E2
    )


def polar(U):
    return np.arccos(np.clip(U @ D0, -1, 1)), np.arctan2(U @ E2, U @ E1)


def edge(tau):
    return CW * tau / 45.0 * (1 - SH)  # how far round the bare patch has reached, in radians


def passed(th):
    return th * 45.0 / (CW * (1 - SH))  # when the rim of the rubber went over a place


def noise3(seed, k, n=14):
    """smooth noise as a sum of waves; k waves to the millimetre (or radian)"""
    rg = np.random.default_rng(seed)
    d = unit(rg.normal(size=(n, 3))) * k * 2 * np.pi * rg.uniform(0.6, 1.4, (n, 1))
    p = rg.uniform(0, 6.28, n)
    a = rg.uniform(0.5, 1, n)
    a /= np.sqrt((a * a).sum() / 2)
    return lambda X: (np.sin(X @ d.T + p) @ a)


def shell(P, N, t, Q):
    """a sheet with thickness from a grid of points"""
    u = np.unique(Q)
    mp = np.zeros(len(P), int)
    mp[u] = np.arange(len(u))
    P, N, t, Q = P[u], N[u], t[u], mp[Q]
    n = len(P)
    E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
    k = np.sort(E, 1)
    kk = k[:, 0].astype(np.int64) * n + k[:, 1]
    _, ix, ct = np.unique(kk, return_index=True, return_counts=True)
    e = E[ix[ct == 1]]
    m = Mesh(
        np.concatenate([P + N * t[:, None], P - N * t[:, None]]),
        np.concatenate([Q, Q[:, ::-1] + n, np.stack([e[:, 1], e[:, 0], e[:, 0] + n, e[:, 1] + n], 1)]),
    )
    m = m.smooth(75)
    return m, u, (m.vi if hasattr(m, 'vi') else np.arange(len(m.V)))


NT, NP = 300, 640
T0 = np.linspace(0.012, np.pi - 0.004, NT)
PS = np.arange(NP) * 2 * np.pi / NP
_T, _P = np.meshgrid(T0, PS, indexing='ij')
CUTS = np.array([-2.35, -0.55, 0.95, 2.5])
wob = noise3(3, 0.9)


def pose(tau):
    U0 = direc(_T, _P)
    R = 45.0
    tw = CW * tau / R
    w = wob(U0 * 2.2).reshape(NT, NP)
    jag = wob(U0 * 7 + 5).reshape(NT, NP) * 0.35 + w * 0.6
    ph = (_P + np.pi) % (2 * np.pi) - np.pi
    k = np.searchsorted(CUTS, ph) % 4
    lo = CUTS[(k - 1) % 4]
    hi = CUTS[k]
    lo = np.where(k == 0, np.where(ph > CUTS[3], CUTS[3], CUTS[3] - 2 * np.pi), lo)
    hi = np.where((k == 0) & (ph > CUTS[3]), CUTS[0] + 2 * np.pi, hi)
    mid = (lo + hi) / 2
    wav = 0.10 * np.sin(_T * 3.1 + k * 2.0) + 0.05 * np.sin(_T * 7.3 + k)
    slack = np.clip((tw - _T) / 0.10, 0, 1)
    slack = slack * slack * (3 - 2 * slack)
    on = tau > 0
    hole = 0.05 * on
    th = np.where(_T < tw, np.minimum(tw, np.pi + 0.0) - (np.minimum(tw, np.pi) - _T) * SH, _T) if on else _T.copy()
    th = np.where(_T < tw, _T * (1 - slack) + th * slack, _T) if on else th
    q = np.clip(SH * np.sin(_T) / np.maximum(np.sin(np.minimum(th, np.pi - 0.02)), 0.02), 0.1, 1.0)
    q = 1 - (1 - q) * slack
    ps = _P + (mid + wav - ph) * (1 - q)
    U = direc(th, ps)
    P, N = skin(U)
    f = 0.5 + 0.5 * np.cos(_P * 13 + w * 1.6 + _T * 2.2)
    g = wob(U0 * 4.5).reshape(NT, NP)
    up = slack * (0.35 + 1.5 * f**1.5 + 0.8 * g) * np.clip((tw - _T) / 0.6, 0, 1) + 0.02
    curl = (
        slack
        * (4.2 * np.exp(-(((_T - hole) / 0.25) ** 2)) + 2.2 * np.exp(-((np.minimum(ph - lo, hi - ph) / 0.16) ** 2)))
        * (1 + 0.35 * w)
    )
    t = 0.030 * (1 - slack) + slack * 0.030 / SH**2 * (0.8 + 0.25 * f)
    P = P + N * (up + curl + t - 0.05)[..., None]
    # once the slack has met itself on the far side the strips sail on
    fly = max(tau - np.pi * R / CW, 0.0)
    if fly > 0:
        for s in range(4):
            m = k == s
            c = P[m].mean(0)
            v = (
                -D0 * (15 + 3 * s)
                + np.array([0, 0, (3, 9, 6, 1)[s]])
                + unit(np.cross(D0, [0, 0, 1.0])) * (5, -3, 2, -6)[s]
            )
            a = fly * (0.16, -0.11, 0.09, 0.2)[s]
            Rm = R_(unit(np.array([0.3 + s, 1.0, 0.4 * s - 0.5])), a)
            g_ = 1 - 0.35 * min(fly / 6, 1)
            P[m] = (P[m] - c) @ Rm.T * g_ + c + v * fly * (1 - 0.012 * min(fly, 30))
            N[m] = N[m] @ Rm.T
    return P, N, t, k, hole, tw, on, slack


UP0 = np.maximum(direc(_T + 0.5 * (T0[1] - T0[0]), _P + np.pi / NP)[..., 2], -1)


@functools.lru_cache(None)
def swell():
    """how the skin thickens and gathers towards the knot: extra half thickness, gathers, how thin it still is, and which places are under the knot"""
    U0 = direc(_T, _P)
    P0, _ = skin(U0)
    r = np.hypot(P0[..., 0], P0[..., 1])
    u = np.where(U0[..., 2] > 0, np.clip((NECKR - r) / (NECKR - NR_), 0, 1.05), 0.0) * (P0[..., 2] > POLE - 14)
    A = np.arctan2(P0[..., 1], P0[..., 0])
    return (
        0.42 * ss(0.25, 1.0, u),
        r * 0.11 * ss(0.45, 0.95, u) * (np.cos(7 * A) + 0.45 * np.cos(13 * A + 1.0)),
        1 - ss(0.0, 0.75, u),
        (r < NR_ * 0.97) & (P0[..., 2] > POLE),
    )


def whole(tau, tau2):
    return letgo(max(tau, tau2 if tau2 is not None else tau)) <= 0


def rubber(tau, tau2=None):
    """the skin: whole at first, then torn into four strips that shrink back round the far side and fly off"""
    P, N, t, k, hole, tw, on, slack = pose(tau)
    wh = whole(tau, tau2)
    dt, ga, thin, under = swell()
    if wh:
        P = P + N * (dt + ga)[..., None]
        t = t + dt  # until the neck lets go, skin and neck are one piece
    i, j = np.meshgrid(np.arange(NT - 1), np.arange(NP), indexing='ij')
    j2 = (j + 1) % NP
    a, b, c, d = i * NP + j, i * NP + j2, (i + 1) * NP + j2, (i + 1) * NP + j
    torn = (k[i, j] != k[i, j2]) | (k[i + 1, j] != k[i + 1, j2]) | (k[i, j] != k[i + 1, j])
    tip = min(tw * 1.25 + 0.15, 2.75)
    keep = ~(torn & (T0[i] < tip) & on) & ((T0[i] > hole) | (not on))
    keep &= ~(under[i, j] | under[i, j2] | under[i + 1, j] | under[i + 1, j2]) if wh else UP0[i, j] < math.cos(NECKA)
    Q = np.stack([a, d, c, b], -1)[keep]
    m, u, vi = shell(P.reshape(-1, 3), N.reshape(-1, 3), t.ravel(), Q)
    if tau2 is not None and tau2 > tau and tau > 0:
        P2, N2, t2 = pose(tau2)[:3]
        P2, t2 = (P2 + N2 * (dt + ga)[..., None], t2 + dt) if wh else (P2, t2)
        P2, N2, t2 = P2.reshape(-1, 3)[u], N2.reshape(-1, 3)[u], t2.ravel()[u]
        V2 = np.concatenate([P2 + N2 * t2[:, None], P2 - N2 * t2[:, None]])[vi]
        m.keys = [m.V, V2]
        m.N = [m.N, m.N]
    m.A = {'thin': np.tile(thin.reshape(-1)[u], 2)[vi]} if wh else {}
    return m


def R_(ax, a):
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


@functools.lru_cache(None)
def knot():
    """knot, tail and lip, standing on the balloon's pole at the origin"""
    q = np.linspace(0, 2 * np.pi, 150)
    k1 = tube(
        np.stack([3.6 * np.cos(q), 3.3 * np.sin(q), 14.6 + 1.5 * np.sin(q + 0.6)], 1),
        2.35 + 0.25 * np.cos(3 * q),
        28,
        closed=False,
    )
    k2 = tube(
        np.stack([3.1 * np.cos(q + 1), 2.9 * np.sin(q + 1), 17.6 - 1.3 * np.sin(q)], 1), 2.0 + 0.2 * np.cos(2 * q), 28
    )
    t = np.linspace(0, 1, 50)
    c = np.stack([-1.5 * t - 9 * t**2, 0.8 * t, 17 + 13.5 * t - 2.5 * t**2], 1)
    tl = tube(c, 2.5 + 5.2 * t**1.3, 64, cap=False, ang=None)
    n0 = len(t)
    V = tl.V.reshape(n0, 64, 3)
    V -= c[:, None]
    V[..., 1] *= (1.0 - 0.10 * t)[:, None]
    ax = unit(np.gradient(c, axis=0))
    sd = np.cross(ax, [0, 1.0, 0])
    V -= sd[:, None] * (np.sum(V * sd[:, None], 2) * (0.62 * np.minimum(t * 3, 1)[:, None]))[..., None]
    V += c[:, None]
    rim = V[-1]
    tl.V = V.reshape(-1, 3)
    lip = tube(rim, 0.85, 14, closed=True)
    return join([k1, k2, tl.smooth(80), lip])


NU, NW = 90, 220


def neckpose(tau):
    """the flared neck in the knot's own frame"""
    s = letgo(tau)
    k = np.argmax(PROF[:, 0])
    r = np.interp(np.linspace(0, 1, NU) ** 0.8, np.linspace(0, 1, k), PROF[:k, 0][::-1]) * 0 + np.linspace(
        NECKR + 3.4, NR_, NU
    )
    z = np.interp(r, PROF[:k, 0], PROF[:k, 1]) - POLE
    u = np.linspace(0, 1, NU)
    a = np.arange(NW) * 2 * np.pi / NW
    e = 1e-3
    gz = (np.interp(r + e, PROF[:k, 0], PROF[:k, 1]) - np.interp(r - e, PROF[:k, 0], PROF[:k, 1])) / (2 * e)
    n = unit(np.stack([-gz, np.ones(NU)], 1))
    th = 0.012 + 0.036 * ss(0.02, 0.19, u) + 0.40 * ss(0.25, 1.0, u) + 0.10 * s
    zt = z[-1]
    R = NR_ + (r - NR_) * (1 - 0.62 * s)
    Z = zt + (z - zt) * (1 - 0.52 * s)
    A, U_ = np.meshgrid(a, u)
    gath = 0.11 * ss(0.45, 0.95, U_) * (np.cos(7 * A) + 0.45 * np.cos(13 * A + 1.0))
    fr = (
        s
        * (1 - U_) ** 0.7
        * (1.9 * np.sin(5 * A + 1.3 + 2 * U_) + 1.2 * np.sin(9 * A + 4.0 * U_) + 0.8 * np.sin(17 * A - 3 * U_))
    )
    rr = R[:, None] * (1 + gath) + 0.45 * fr
    zz = Z[:, None] + 0.9 * fr - s * 2.2 * (1 - U_) ** 1.5
    P = np.stack([rr * np.cos(A), rr * np.sin(A), zz], 2)
    N = np.stack([n[:, :1] * np.cos(A), n[:, :1] * np.sin(A), np.repeat(n[:, 1:], NW, 1)], 2)
    if s > 0:
        du = np.gradient(P, axis=0)
        da = np.roll(P, -1, 1) - np.roll(P, 1, 1)
        M_ = unit(np.cross(da, du))
        M_ *= np.sign(np.sum(M_ * N, 2).mean())
        N = unit(N * (1 - s) + M_ * s)
    return P, N, th


NR_ = wa.NR


def letgo(tau):
    th, _ = polar(np.array([0, 0, 1.0]))
    tw = CW * tau / 45.0
    s = float(np.clip((tw - th + 0.18) / 0.42, 0, 1)) if tau > 0 else 0.0
    return s * s * (3 - 2 * s)


def neck(tau, tau2=None):
    i, j = np.meshgrid(np.arange(NU - 1), np.arange(NW), indexing='ij')
    j2 = (j + 1) % NW
    Q = np.stack([i * NW + j, i * NW + j2, (i + 1) * NW + j2, (i + 1) * NW + j], -1).reshape(-1, 4)
    P, N, t = neckpose(tau)
    tt = np.repeat(t, NW)
    m, u, vi = shell(
        P.reshape(-1, 3) + N.reshape(-1, 3) * np.maximum(tt - 0.045, 0)[:, None], N.reshape(-1, 3), tt, Q
    )
    th = np.tile(np.repeat(1 - ss(0.0, 0.75, np.linspace(0, 1, NU)), NW), 2)[vi] * (1 - 0.6 * letgo(tau))
    if tau2 is not None and tau2 > tau:
        P2, N2, t2 = neckpose(tau2)
        t2 = np.repeat(t2, NW)
        a = P2.reshape(-1, 3) + N2.reshape(-1, 3) * np.maximum(t2 - 0.045, 0)[:, None]
        b = N2.reshape(-1, 3) * t2[:, None]
        m.keys = [m.V, np.concatenate([a + b, a - b])[vi]]
        m.N = [m.N, m.N]
    m.A = {'thin': th}
    return m


def necks(tau):
    """where the knot is: it sits still until the rubber under it lets go, then lifts off the tip of the water and flies with the rest"""
    U = np.array([0, 0, 1.0])
    th, ps = polar(U)
    R = 45.0
    tw = CW * tau / R
    s = letgo(tau)
    t1 = min(tw, np.pi) - (min(tw, np.pi) - th) * SH if tw > th else th
    t1 = th * (1 - s) + t1 * s
    q = direc(np.array([t1]), np.array([ps]))[0]
    al = math.acos(max(min(q[2], 1), -1))
    rb = float(np.interp(al, _b[_ob], _rb[_ob]))
    P = C + q * rb
    hz = np.array([q[0], q[1], 0])
    hz /= max(np.linalg.norm(hz), 1e-6)
    f = min(al * 1.05, 2.2)
    z = np.array([0, 0, 1.0]) * math.cos(f) + hz * math.sin(f) if al > 1e-4 else np.array([0, 0, 1.0])
    z = unit(z)
    lift = 15.0 * s * math.exp(-max(tw - th - 0.5, 0) / 0.9)
    fly = max(tau - np.pi * R / CW, 0.0)
    x = unit(np.cross([0, 1.0, 0], z))
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, np.cross(z, x), z
    M[:3, :3] = M[:3, :3] @ R_(unit(np.array([0.2, 1.0, 0.1])), -fly * 0.10 - 0.5 * s) * (1 - 0.12 * s)
    M[:3, 3] = (
        P + z * 0.0 + np.array([0, 0, lift]) + (-D0 * 17 + np.array([0, 0, 10.0])) * fly * (1 - 0.012 * min(fly, 30))
    )
    return M


@functools.lru_cache(None)
def pin():
    p = [(0, 0), (0.05, 0.12), (0.42, 6.5), (0.55, 11), (0.55, 170)]
    return lathe(p, 40, 40)


def ripples(X, tau, back):
    """what the flying rubber leaves on the water: fine ripples of real water waves, each with its own speed. X where the water started, back how long ago the rim went by, in ms"""
    rg = np.random.default_rng(12)
    n = 54
    L = 2.0 * (9.0 / 2.0) ** rg.random(n)
    k = 2 * np.pi / L
    d = unit(rg.normal(size=(n, 3)) + 0 * D0)
    w = np.sqrt(9.81e-3 * k + 7.2e-2 * k**3)  # rad per ms, millimetres
    ph = rg.uniform(0, 6.28, n)
    a = (L / 4.0) ** 1.1 * rg.uniform(0.6, 1.0, n)
    a /= np.sqrt((a * a).sum() / 2)
    damp = 2 * 1.0e-3 * k**2
    b = np.maximum(back, 0)[:, None]
    o = np.zeros(len(X))
    for i in range(0, len(X), 60000):
        x = X[i : i + 60000]
        o[i : i + 60000] = (
            (np.sin(x @ (d * k[:, None]).T + ph - w * b[i : i + 60000])) * np.exp(-damp * b[i : i + 60000])
        ) @ a
    return (
        o
        * ss(0, 0.35, back)
        * (0.055 + 0.075 * np.exp(-np.maximum(back, 0) / 22.0))
        * np.exp(-np.maximum(back, 0) / 40.0)
    )


def still(P):
    """nearest place on the resting water, seen from its middle"""
    v = P - C
    r = np.maximum(np.linalg.norm(v, axis=1), 1e-6)
    U = v / r[:, None]
    R = reach(U)
    lim = np.where(U[:, 2] > 1e-3, (LEVEL - C[2]) / np.maximum(U[:, 2], 1e-3), 1e9)
    lb = np.where(U[:, 2] < -1e-3, -C[2] / np.minimum(U[:, 2], -1e-3), 1e9)
    return C + U * np.minimum(np.minimum(R, lim), lb)[:, None], U, lim < R


def field(f, hr=0.55):
    """the water at film frame f as distances on a fine grid (in cells of hr), with ripples, plus its speeds"""
    from scipy import ndimage as nd

    phi, vel, x0, D, h, o = wa.load(f'{RUN}/{max(f,24):04d}.w')
    tau = when(f / FPS)
    ij = np.nonzero(phi < 0.6)
    b = [(max(int(q.min()) - 4, 0), min(int(q.max()) + 5, n)) for q, n in zip(ij, phi.shape)]
    a = phi[b[0][0] : b[0][1], b[1][0] : b[1][1], b[2][0] : b[2][1]]
    a = np.concatenate([a[:1]] * 3 + [a], 0)
    a = nd.gaussian_filter(a, 0.62)
    lo = (
        o + np.array([b[2][0], b[1][0], b[0][0] - 3]) * h
    )  # three copies of the lowest layer: the water reaches through the table, so no air is caught under it
    n = [int(math.floor(q * h / hr)) for q in a.shape]
    z, y, x = [(np.arange(k) + 0.5) * hr for k in n]
    g = nd.spline_filter(a, 2, output=np.float32)
    c = np.meshgrid(z / h - 0.5, y / h - 0.5, x / h - 0.5, indexing='ij')
    A = np.empty(n, np.float32)
    for k in range(0, n[0], 16):
        A[k : k + 16] = nd.map_coordinates(g, [q[k : k + 16] for q in c], order=2, prefilter=False, mode='nearest')
    A *= h / hr
    del c
    near = np.nonzero(np.abs(A) < 5.2 if tau < 11 else np.abs(A) < 2.6)
    P = np.stack([lo[0] + x[near[2]], lo[1] + y[near[1]], lo[2] + z[near[0]]], 1).astype(np.float32)
    w = float(1 - ss(3.0, 11.0, tau))
    v = A[near]
    if w > 0:
        q = P - C
        r = np.maximum(np.linalg.norm(q, axis=1), 1e-6)
        U = q / r[:, None]
        R1 = reach(U)
        d1 = (r - R1) / hr * 0.97
        d2 = (P[:, 2] - LEVEL) / hr
        e = np.maximum(3.0 - np.abs(d1 - d2), 0) / 3.0
        d = np.maximum(d1, d2) + e**3 * 3 / 6 * 0
        v = v * (1 - w) + np.maximum(d, -5.0) * w
    gi = np.stack([(P[:, k] - o[k]) / (2 * h) - 0.5 for k in (2, 1, 0)])
    occ = (np.abs(x0).sum(0) > 0).astype(np.float32)
    s_ = lambda M, q: nd.map_coordinates(M, q, order=1, mode='nearest')
    wt = np.maximum(s_(occ, gi), 0.05)
    X = np.stack([s_(x0[k].astype(np.float32), gi) / wt for k in range(3)], 1) if w < 1 else P
    if w > 0 and w < 1:
        X = X * (1 - w) + P * w
    if tau > 0:
        S0, U, flat = still(X)
        th, _ = polar(U)
        v = v - ripples(X, tau, tau - passed(th)) * ss(0.1, 1.4, P[:, 2]) * np.where(flat, 0.3, 1.0) / hr
    A[near] = v
    A[:, [0, -1]] = np.maximum(A[:, [0, -1]], 1.0)
    A[:, :, [0, -1]] = np.maximum(A[:, :, [0, -1]], 1.0)
    if len(D):
        k = D[:, 2] > 0.3 * h
        D = D[k]
    sp = lambda V: (
        lambda q: np.stack([s_(vel[k].astype(np.float32), q) / np.maximum(s_(occ, q), 0.05) for k in range(3)], 1)
    )(np.stack([(V[:, k] - o[k]) / (2 * h) - 0.5 for k in (2, 1, 0)]))
    return A, hr, lo, sp, D, tau


def surface(fd):
    from skimage.measure import marching_cubes
    from scipy import ndimage as nd

    A, hr, lo, sp, D, tau = fd
    a = np.concatenate([np.full_like(A[:1], 1.0), A], 0)
    V, F, _, _ = marching_cubes(a, 0.0)
    G = (
        np.stack([nd.map_coordinates(np.gradient(a, axis=k), V.T, order=1) for k in (2, 1, 0)], 1)
        if a.size < 4e6
        else None
    )
    if G is None:
        q = V.T
        e = 0.75
        G = np.stack(
            [
                nd.map_coordinates(a, q + np.eye(3)[:, k : k + 1] * e, order=1, mode='nearest')
                - nd.map_coordinates(a, q - np.eye(3)[:, k : k + 1] * e, order=1, mode='nearest')
                for k in (2, 1, 0)
            ],
            1,
        )
    V = (V[:, ::-1] + [0.5, 0.5, -0.5]) * hr + lo
    F = F[:, ::-1]
    e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fl = np.sum(e * G[F[:, 0]], 1).sum() < 0
    F = F[:, ::-1] if fl else F
    return V, F, unit(G), sp(V)


def glow(fd, lamps, path, m=1400, half=190.0, n=14_000_000):
    """how much light each lamp sends through the water on to every bit of the table, written as a picture"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import OpenEXR, subprocess, tempfile
    from scipy import ndimage as nd

    A, hr, lo, sp, D, tau = fd
    T_ = np.zeros((m, m, 3), np.float32)
    A = np.ascontiguousarray(A)
    top = lo[2] + A.shape[0] * hr
    ij = np.nonzero((A < 0).any(0))
    rad = float(np.hypot(np.abs(lo[0] + ij[1] * hr), np.abs(lo[1] + ij[0] * hr)).max()) + 3.0
    rad = min(math.hypot(rad, 0) + 0.0, 185.0)
    bare = math.cos(min(edge(tau), np.pi)) if tau > 0 else 1.1
    q = [(-k) % 4 for k in A.shape]
    B = np.pad(A, [(0, k) for k in q], mode='edge')
    B = B.reshape(B.shape[0] // 4, 4, B.shape[1] // 4, 4, B.shape[2] // 4, 4)
    lo_, hi_ = B.min((1, 3, 5)), B.max((1, 3, 5))
    mixed = (lo_ < 1.25) & (hi_ > -1.25)
    far = np.ascontiguousarray(((nd.distance_transform_edt(~mixed) - 1.8) * 4 * hr).clip(0), np.float32)
    with tempfile.TemporaryDirectory() as tmp:  # a process of its own: the threads it uses do not survive being forked
        np.savez(
            tmp + '/i.npz',
            A=A,
            far=far,
            C=C,
            D0=D0,
            m=m,
            q=np.array([hr, *lo, half, top, rad, bare]),
            nl=len(lamps),
            n=np.array([n] + [n // 6] * (len(lamps) - 1)),
            **{f'l{k}': np.stack(l[:3]) for k, l in enumerate(lamps)},
        )
        subprocess.run([sys.executable, HERE + '/balloon/photon_run.py', tmp + '/i.npz', tmp + '/o.npy'], check=True)
        O = np.load(tmp + '/o.npy')
    for k, (c, u, v, E, col) in enumerate(lamps):
        o = O[k]
        s = 0.9 if k == 0 else 5.0
        o = np.stack([nd.gaussian_filter(o[..., q], s) for q in (0, 1)], 2)
        T_ += E * np.asarray(col, np.float32) * (o[..., :1] + o[..., 1:] * np.array([0.50, 0.006, 0.012], np.float32))
    OpenEXR.File(
        {'compression': OpenEXR.ZIPS_COMPRESSION, 'type': OpenEXR.scanlineimage},
        {'RGB': T_[::-1].astype(np.float16).copy()},
    ).write(path)
    return T_


@functools.lru_cache(4)
def spray(n=9000):
    """the mist the rubber throws off as it goes"""
    rg = np.random.default_rng(31)
    th = np.arccos(rg.uniform(-0.97, 1.0, n))
    ps = rg.uniform(-np.pi, np.pi, n)
    U = direc(th, ps)
    P, N = skin(U)
    ok = (P[:, 2] > 4) & (P[:, 2] < LEVEL - 1)
    P, N, U, th = P[ok], N[ok], U[ok], th[ok]
    t = -D0 + U * (U @ D0)[:, None]
    t = unit(t - N * np.sum(t * N, 1)[:, None])
    k = len(P)
    r = 0.045 * (0.30 / 0.045) ** (rg.random(k) ** 2.6)
    v = t * rg.gamma(2.0, 2.3, k)[:, None] + N * rg.gamma(1.7, 0.75, k)[:, None] + rg.normal(0, 0.55, (k, 3))
    return P, v, r, passed(th)


def drops(tau, D, h, dt=0.0):
    import trimesh

    P, v, r, t0 = spray()
    a = tau - t0
    on = a > 0
    P, v, r, a = P[on], v[on], r[on], a[on]
    life = 95.0 * (r / 0.1) ** 1.3 + 7
    s = life * (1 - np.exp(-a / life))
    Q = P + v * s[:, None]
    Q[:, 2] -= np.minimum(0.00981 * a * a / 2, 0.00981 * life * a)
    q = v * np.exp(-a / life)[:, None]
    q[:, 2] -= np.minimum(0.00981 * a, 0.00981 * life)
    k = (Q[:, 2] > r) & (np.abs(Q[:, 0]) < 170) & (np.abs(Q[:, 1]) < 160)
    Q, r, q = Q[k], r[k], q[k]
    if len(D):
        rr = h * 0.31 * np.random.default_rng(5).uniform(0.7, 1.25, len(D))
        Q = np.concatenate([Q, D[:, :3]])
        r = np.concatenate([r, rr])
        q = np.concatenate([q, D[:, 3:] / 1000.0])
    if not len(Q):
        return None
    ic = trimesh.creation.icosphere(subdivisions=1)
    n = len(ic.vertices)
    V = (Q[:, None] + ic.vertices[None] * r[:, None, None]).reshape(-1, 3)
    F = (ic.faces[None] + np.arange(len(Q))[:, None, None] * n).reshape(-1, 3)
    m = Mesh(V, F, np.tile(ic.vertices, (len(Q), 1)))
    if dt > 0:
        m.keys = [V, V + np.repeat(q * dt, n, 0)]
        m.N = [m.N, m.N]
    return m


def camera(sec):
    u = ss(0, 10, sec)
    a = math.radians(-90 - 5 + 9 * u)
    e = math.radians(11.5 + 5.5 * ss(4.2, 9.0, sec))
    L = 640.0
    w = 150 + 72 * ss(4.0, 8.5, sec)
    to = np.array([2 - 2 * u, 0, 36.0 - 19 * ss(4.2, 8.6, sec)])
    ey = to + L * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    return dict(M=look(ey, to), fov=math.degrees(2 * math.atan(w / 2 / L)), focus=L - 30.0, ap=5.0)


LAMPS = dict(
    key=((-300, 560, 300), (8, 0, 30), 85, 85, 250.0, (1.0, 0.94, 0.86)),
    side=((430, 300, 240), (0, 0, 30), 120, 330, 9.0, (0.86, 0.94, 1.0)),
    top=((40, 60, 760), (0, 20, 0), 520, 330, 1.5, (0.95, 0.98, 1.0)),
)


def scene(f, cam=None, n=14_000_000):
    sec = f / FPS
    S = Scene()
    studio.materials(S)
    studio.table(S)
    m = S.mat
    fd = field(f)
    V, F, Nw, vl = surface(fd)
    D, tau = fd[4], fd[5]
    W = Mesh(V, F, Nw)
    nx = when((f + 1) / FPS) - tau
    if nx > 0:
        W.keys = [W.V, W.V + vl * (nx / 1000.0)]
        W.N = [W.N, W.N]
    S.add('water', W, 'water')
    d = drops(tau, D, 0.75, max(nx, 0.0))
    if d:
        S.add('drops', d, 'water')
    if tau < 9.5:
        wh = whole(tau, tau + nx)
        S.add('rubber', rubber(tau, tau + nx), 'rubber2' if wh else 'rubber')
        MN = [necks(tau), necks(tau + nx)] if nx > 0 else necks(tau)
        None if wh else S.add('neck', neck(tau, tau + nx), 'rubber2', MN)
        S.add('knot', knot(), 'rubber3', MN)
    s = (
        62.0 * (1 - float(np.clip(sec / 0.95, 0, 1))) ** 1.6
        if sec < 0.95
        else -2.6 * float(1 - math.exp(-(sec - 0.95) / 0.5))
    )
    s += 70 * float(ss(3.4, 6.0, sec))
    P0, _ = skin(D0[None])
    M = np.eye(4)
    M[:3, :3] = align(D0)[:3, :3]
    M[:3, 3] = P0[0] + D0 * (s + 0.05)
    S.add('pin', pin(), 'steel', M)
    Q = studio.quad
    Ls = []
    for nm, (pos, to, w, h, p, c) in LAMPS.items():
        q = Q(nm, pos, to, w, h, p, c, samples=1)
        S.lights.append(q)
        G = np.asarray(q['matrix'])
        D_ = np.linalg.norm(np.asarray(pos) - np.array([0, 0, 20.0]))
        Ls.append((G[:3, 3], G[:3, 0], G[:3, 1], p * w * h / D_**2, c))
    tx = f'cache/glow_{f:04d}.exr'
    glow(fd, Ls, HERE + '/' + tx, n=int(n * (1 + 1.2 * ss(60, 110, tau))))
    S.lights += [
        Q('back', (0, 900, 30), (0, 1500, 900), 2600, 200, 1.0, (0.55, 0.72, 1.0), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.85, 0.93, 1.0), intensity=0.035, samples=1, camera=0.0),
    ]
    m['water'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        specular_ior=1.333,
        specular_roughness=0.0,
        transmission_color=(0.985, 0.995, 1.0),
        transmission_depth=60.0,
        dielectric_priority=2,
    )
    red = dict(
        transmission_weight=0.93,
        transmission_color=(0.80, 0.012, 0.022),
        transmission_depth=0.10,
        subsurface_weight=1.0,
        subsurface_color=(0.80, 0.02, 0.03),
        base_color=(0.80, 0.02, 0.03),
        subsurface_radius=0.25,
        subsurface_radius_scale=(1.0, 0.25, 0.2),
        specular_ior=1.52,
        specular_roughness=0.09,
        dielectric_priority=5,
    )
    m['rubber'] = red
    m['rubber2'] = dict(
        red,
        pre=node('user_data_float', 'ud_thin', attribute='"thin"', default=0.0)
        + osl('nkt', 'shader nkt(float a=0, output float result=0){ result=mix(.22,.93,a); }')[:-2]
        + ' param_a ud_thin\n}\n',
        transmission_weight='@nkt',
    )
    m['rubber3'] = dict(red, transmission_weight=0.18)
    m['steel'] = dict(base_metalness=1.0, base_color=(0.62, 0.62, 0.63), specular_roughness=0.13)
    # the table: white laminate, plus the light the water throws on it
    m['table'] = dict(
        kind='standard_surface',
        pre=osl(
            'glowt',
            'shader glowt(string file="", output color result=0){ point p=transform("object",P); float s=(p[0]+190)/380, t=1-(p[1]+190)/380; if(s>0&&s<1&&t>0&&t<1) result=(color)texture(file,s,t,"wrap","black"); }',
        )[:-2]
        + f' param_file "{tx}"\n}}\n',
        base=0.80,
        base_color=(0.93, 0.925, 0.915),
        specular=0.55,
        specular_roughness=0.30,
        specular_IOR=1.48,
        emission=0.80 / math.pi,
        emission_color='@glowt',
    )
    S.cam = cam or camera(sec)
    S.opt.update(GI_transmission_depth=9, GI_sss_samples=1, light_samples=1)
    return S


from core import R as core_R
