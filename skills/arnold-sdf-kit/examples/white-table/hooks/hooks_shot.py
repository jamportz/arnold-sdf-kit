# Shot 23: hook-and-loop tape peels apart. Every hook is a little elastic rod; every caught loop pulls on it until it opens and lets go.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools

DUR = 9.0
GAP = 2.05
ELL = 6.2
PSI = math.radians(104.0)
X0, X1, Y0, Y1 = -24.0, 27.0, -9.6, 9.6


def front(sec):
    """where the peel has got to: steady pull with small catches"""
    s = np.asarray(sec, float)
    return (
        -19.5
        + 4.35 * s
        + 0.30 * np.sin(s * 5.1)
        + 0.16 * np.sin(s * 11.7 + 1.0)
        - 0.30 * np.sin(0)
        - 0.16 * np.sin(1.0)
    )


_d = np.linspace(0, 60, 3001)
_p = PSI * (1 - np.exp(-((_d / ELL) ** 1.55)))
_cx = np.r_[0, np.cumsum(np.cos((_p[1:] + _p[:-1]) / 2)) * (_d[1])]
_cz = np.r_[0, np.cumsum(np.sin((_p[1:] + _p[:-1]) / 2)) * (_d[1])]


def tape(u, sec):
    """upper tape: material position u -> x, z of its loop face, and the angle it has turned through"""
    d = np.maximum(front(sec) - u, 0)
    return np.where(d > 0, front(sec) - np.interp(d, _d, _cx), u), GAP + np.interp(d, _d, _cz), np.interp(d, _d, _p)


NS = 34


@functools.lru_cache(None)
def hooks():
    rng = np.random.default_rng(2)
    L = []
    px, py = 1.16, 1.04
    for r, y in enumerate(np.arange(Y0 + 0.9, Y1 - 0.8, py)):
        for x in np.arange(X0 + 1.0, X1 - 1.0, px) + (r % 2) * px * 0.5:
            L.append(
                (
                    x + rng.normal() * 0.05,
                    y + rng.normal() * 0.05,
                    (0 if (r // 1) % 2 == 0 else np.pi) + rng.normal() * 0.13,
                    1 + rng.normal() * 0.045,
                    rng.normal() * 0.05,
                    rng.random(),
                )
            )
    return np.array(L)


def rest_curv():
    s = np.linspace(0, 1, NS) * 3.02
    k = np.where(s > 1.02, 1 / 0.415, 0.0)
    from scipy.ndimage import gaussian_filter1d as g

    return s, -g(k, 1.1, mode='nearest')


S_, K0 = rest_curv()
DS = S_[1]


def shape(F, ic):
    """planar rod clamped at the base; F (n,2) pulls at sample ic. returns (n,NS,2)"""
    n = len(F)
    K = np.repeat(K0[None], n, 0)
    EI = 1.0
    for it in range(12):
        a = np.pi / 2 + np.cumsum(K, 1) * DS - K[:, :1] * DS * 0.5
        P = np.stack([np.cumsum(np.cos(a), 1) * DS, np.cumsum(np.sin(a), 1) * DS], 2)
        P -= P[:, :1]
        C = P[np.arange(n), ic]
        r = C[:, None] - P
        M = r[:, :, 0] * F[:, None, 1] - r[:, :, 1] * F[:, None, 0]
        M *= np.arange(NS)[None] < ic[:, None]
        K = 0.6 * K + 0.4 * (K0[None] + np.clip(M / EI, -2.6, 3.6))  # settles to within a thousandth of a millimetre
    return P, a


@functools.lru_cache(None)
def pairs():
    H = hooks()
    rng = np.random.default_rng(7)
    k = np.nonzero(rng.random(len(H)) < 0.80)[0]
    n = len(k)
    return dict(
        k=k,
        ic=rng.integers(18, 22, n),
        ua=H[k, 0] + rng.normal(size=n) * 0.30 + 0.15,
        ya=H[k, 1] + rng.normal(size=n) * 0.35,
        l0=1.75 + rng.random(n) * 1.0,
        kf=0.62 + rng.random(n) * 0.3,
        Tc=0.95 + rng.random(n) ** 1.4 * 1.25,
        seed=rng.random(n),
    )


@functools.lru_cache(None)
def history(fps=96):
    """walk through time: pull on each caught loop, and the moment each one slips off"""
    H = hooks()
    p = pairs()
    n = len(p['k'])
    h = H[p['k']]
    N = int(DUR * fps) + 1
    T = np.zeros((N, n, 2))
    rel = np.full(n, 1e9)
    Fr = np.zeros((n, 2))
    live = np.ones(n, bool)
    ca, sa = np.cos(h[:, 2]), np.sin(h[:, 2])
    C = np.zeros((n, 2))
    P, _ = shape(np.zeros((n, 2)), p['ic'])
    C = P[np.arange(n), p['ic']]
    F = np.zeros((n, 2))
    for i in range(N):
        t = i / fps
        x, z, ps = tape(p['ua'], t)
        dx = (x - h[:, 0]) * ca + (p['ya'] - h[:, 1]) * sa
        dz = z
        for _ in range(3):
            d = np.c_[dx, dz] - C * h[:, 3:4]
            L = np.linalg.norm(d, axis=1) + 1e-9
            f = p['kf'] * np.maximum(L - p['l0'], 0)
            f = np.where(live, f, 0)
            nf = d / L[:, None] * f[:, None]
            F = 0.5 * F + 0.5 * nf
            P, a = shape(F, p['ic'])
            C = P[np.arange(n), p['ic']]
        gone = live & (np.linalg.norm(F, axis=1) > p['Tc'])
        rel[gone] = t
        Fr[gone] = F[gone]
        live &= ~gone
        T[i] = np.where(live[:, None], F, 0)
    return T, rel, Fr, fps


def forces(sec):
    T, rel, Fr, fps = history()
    i = min(max(sec * fps, 0), len(T) - 1.001)
    a = int(i)
    F = T[a] + (T[a + 1] - T[a]) * (i - a)
    dt = sec - rel
    on = dt < 0
    rng = pairs()['seed']
    ring = (
        Fr * (np.exp(-np.maximum(dt, 0) / 0.13) * np.cos(2 * np.pi * (6.5 + 2.5 * rng) * np.maximum(dt, 0)))[:, None]
    )
    return np.where(on[:, None], F, ring * (dt >= 0)[:, None]), on, dt


def place(P, h):  # rod plane to world
    c, s = np.cos(h[:, 2]), np.sin(h[:, 2])
    X = P[:, :, 0] * h[:, 3:4]
    Z = P[:, :, 1] * h[:, 3:4]
    lean = h[:, 4:5] * Z
    return np.stack(
        [h[:, 0:1] + X * c[:, None] - lean * s[:, None], h[:, 1:2] + X * s[:, None] + lean * c[:, None], Z - 0.12], 2
    )


def bundles():
    rng = np.random.default_rng(11)
    L = []
    for r, y in enumerate(np.arange(Y0 + 0.5, Y1 - 0.4, 0.80)):
        for x in np.arange(X0 + 0.5, X1 - 0.4, 0.86) + (r % 2) * 0.43:
            L.append((x + rng.normal() * 0.12, y + rng.normal() * 0.12))
    return np.array(L)


@functools.lru_cache(None)
def pile(nf=11, m=16):
    """loops nobody has caught, in the tape's own frame: u, y, distance off the face"""
    B = bundles()
    rng = np.random.default_rng(13)
    n = len(B) * nf
    b = np.repeat(B, nf, 0) + rng.normal(size=(n, 2)) * 0.10
    a = rng.normal(size=n) * 0.9 + np.where(rng.random(n) < 0.5, 0, np.pi)
    w = 0.35 + rng.random(n) * 0.85
    h = 1.05 + rng.random(n) ** 1.3 * 1.25
    t = np.linspace(0, 1, m)
    lx = rng.normal(size=n) * 0.45
    ly = rng.normal(size=n) * 0.45
    q1 = rng.random((n, 3)) * 6.28
    am = 0.05 + 0.15 * rng.random((n, 1))
    ux = np.cos(a), np.sin(a)
    s = (t - 0.5) * 2
    px = (
        b[:, 0:1]
        + ux[0][:, None] * w[:, None] * s * (1.35 - 0.7 * s**2)
        + lx[:, None] * np.sin(np.pi * t)
        + am * np.sin(9 * t + q1[:, 0:1]) * np.sin(np.pi * t)
    )
    py = (
        b[:, 1:2]
        + ux[1][:, None] * w[:, None] * s * (1.35 - 0.7 * s**2)
        + ly[:, None] * np.sin(np.pi * t)
        + am * np.sin(8 * t + q1[:, 1:2]) * np.sin(np.pi * t)
    )
    pz = h[:, None] * np.sin(np.pi * t) ** 0.72 + am * 0.7 * np.sin(11 * t + q1[:, 2:3]) * np.sin(np.pi * t)
    return np.stack([px, py, pz - 0.05], 2)


def on_tape(Q, sec):
    x, z, p = tape(Q[:, :, 0].reshape(-1), sec)
    x, z, p = [a.reshape(Q.shape[:2]) for a in (x, z, p)]
    # face normal points down when flat, and turns with the tape
    return np.stack([x - np.sin(p) * Q[:, :, 2] * 1.0, Q[:, :, 1], z - np.cos(p) * Q[:, :, 2]], 2)


@functools.lru_cache(None)
def caught_rest(nf=9):
    p = pairs()
    n = len(p['k'])
    rng = np.random.default_rng(17)
    a = rng.random((n, nf)) * 6.28
    r = 0.10 + 0.22 * rng.random((n, nf))
    a2 = a + np.pi + rng.normal(size=(n, nf)) * 0.5
    o = np.stack([r * np.cos(a), r * np.sin(a), r * np.cos(a2), r * np.sin(a2)], 2)
    apex = np.stack(
        [rng.normal(size=(n, nf)) * 0.45, rng.normal(size=(n, nf)) * 0.45, 1.1 + 0.9 * rng.random((n, nf))], 2
    )
    return o, apex, rng.random((n, nf, 4))


def scene(sec, cam=None, shutter=0.0):
    S = Scene()
    studio.materials(S)
    studio.table(S)
    H = hooks()
    p = pairs()
    n = len(p['k'])
    F, on, dt = forces(sec)
    allF = np.zeros((len(H), 2))
    allF[p['k']] = F
    ic = np.full(len(H), 20)
    ic[p['k']] = p['ic']
    P, a = shape(allF, ic)
    W = place(P, H)
    r = np.full(W.shape[:2], 0.098)
    r[:, -1] = 0.090
    S.add('hooks', Curves(W, r), 'nylon')
    # the cut-off other leg of each hook
    hs = H.copy()
    m = 7
    z = np.linspace(-0.12, 0.80, m)
    off = 0.82
    c, s = np.cos(H[:, 2]), np.sin(H[:, 2])
    sz = 0.72 + 0.5 * H[:, 5]
    St = np.stack(
        [
            H[:, 0:1] + c[:, None] * (off - 0.10 * z / 0.8),
            H[:, 1:2] + s[:, None] * (off - 0.10 * z / 0.8),
            z * sz[:, None],
        ],
        2,
    )
    S.add('stubs', Curves(St, np.where(np.arange(m) == m - 1, 0.108, 0.098)[None].repeat(len(H), 0)), 'nylon')
    # caught loops: base on the tape, over the hook, back to the tape
    o, apex, rr = caught_rest()
    nf = o.shape[1]
    h = H[p['k']]
    C = W[p['k'], p['ic']]
    Cb = place(shape(np.zeros((n, 2)), p['ic'])[0], h)[np.arange(n), p['ic']]
    A1 = np.stack([p['ua'][:, None] + o[:, :, 0], p['ya'][:, None] + o[:, :, 1], np.full((n, nf), -0.05)], 2)
    A2 = np.stack([p['ua'][:, None] + o[:, :, 2], p['ya'][:, None] + o[:, :, 3], np.full((n, nf), -0.05)], 2)
    Ap = np.stack([p['ua'][:, None] + apex[:, :, 0], p['ya'][:, None] + apex[:, :, 1], apex[:, :, 2]], 2)
    a1, a2, ap = [on_tape(q.reshape(n * nf, 1, 3), sec).reshape(n, nf, 3) for q in (A1, A2, Ap)]
    # after letting go the loop snaps back to its own resting curl
    T_, rel, Fr, fps = history()
    tr = np.where(rel < 1e8, rel, 0)
    Hr = np.zeros((len(H), 2))
    Hr[p['k']] = Fr
    Cr = place(shape(Hr[p['k']], p['ic'])[0], h)[np.arange(n), p['ic']]
    d = np.maximum(dt, 0)[:, None]
    k = np.exp(-d / (0.085 + 0.05 * rr[:, :, 0])) * np.cos(2 * np.pi * (4.2 + 2 * rr[:, :, 1]) * d)
    top = np.where(
        on[:, None, None],
        C[:, None]
        + np.stack([0.05 * (rr[:, :, 2] - 0.5), 0.05 * (rr[:, :, 3] - 0.5), -0.10 - 0.03 * rr[:, :, 0]], 2),
        ap + (Cr[:, None] - ap) * k[:, :, None],
    )
    m = 17
    t = np.linspace(0, 1, m)
    base = (a1 + a2) / 2
    L = np.linalg.norm(top - base, axis=2)
    l0 = p['l0'][:, None] * (1.0 + 0.10 * (rr[:, :, 3]))
    sl = np.sqrt(np.maximum(l0**2 - L**2, 0)) * 0.62
    u = 1 - np.abs(2 * t - 1) ** 1.0
    e = u**0.85
    lin = np.where(
        (t < 0.5)[None, None, :, None],
        a1[:, :, None] + (top - a1)[:, :, None] * (2 * t)[None, None, :, None],
        top[:, :, None] + (a2 - top)[:, :, None] * (2 * t - 1)[None, None, :, None],
    )
    q = rr * 6.28
    bul = np.sin(np.pi * u)[None, None] * sl[:, :, None]
    sgn = np.where(t < 0.5, 1.0, -1.0)[None, None]
    wig = np.stack(
        [
            bul * (np.cos(q[:, :, 0:1]) * 0.8 + sgn * 0.55 * np.cos(q[:, :, 1:2])),
            bul * (np.sin(q[:, :, 0:1]) * 0.8 + sgn * 0.55 * np.sin(q[:, :, 1:2])),
            bul * 0.25 * np.sin(q[:, :, 2:3] + 5 * t[None, None]),
        ],
        3,
    )
    Q = lin + wig
    Q[:, :, m // 2, :] = top
    S.add('caught', Curves(Q.reshape(n * nf, m, 3), 0.0185), 'fibre')
    S.add('pile', Curves(on_tape(pile(), sec), 0.0175), 'fibre')

    # the woven backs
    def weave(z0, side, mat, name, mapf=None, p1=0.46):
        xs = np.arange(X0, X1, p1)
        ys = np.arange(Y0, Y1, p1)
        m = int((X1 - X0) / p1 * 3)
        t = np.linspace(X0, X1, m)
        A = np.stack(
            [
                np.repeat(t[None], len(ys), 0),
                np.repeat(ys[:, None], m, 1),
                z0 + 0.105 * np.sin(np.pi * t[None] / p1 + np.pi * np.arange(len(ys))[:, None]),
            ],
            2,
        )
        m2 = int((Y1 - Y0) / p1 * 3)
        t2 = np.linspace(Y0, Y1, m2)
        B = np.stack(
            [
                np.repeat(xs[:, None], m2, 1),
                np.repeat(t2[None], len(xs), 0),
                z0 - 0.105 * np.sin(np.pi * t2[None] / p1 + np.pi * np.arange(len(xs))[:, None]),
            ],
            2,
        )
        if mapf:
            A, B = mapf(A), mapf(B)
        S.add(name + 'a', Curves(A, 0.185), mat)
        S.add(name + 'b', Curves(B, 0.185), mat)

    weave(-0.16, 1, 'yarnw', 'back')
    weave(-0.16, 1, 'yarno', 'top', lambda q: on_tape(q, sec))
    S.obj[-1]
    for b in S.obj:
        if b['name'][:4] in ('hook', 'stub', 'caug', 'pile', 'back', 'topa', 'topb'):
            b['M'] = T(0, 0, 0.42)
    m = S.mat
    m['nylon'] = dict(
        base_color=(0.70, 0.76, 0.82),
        specular_roughness=0.16,
        specular_ior=1.53,
        transmission_weight=0.45,
        transmission_color=(0.90, 0.95, 0.98),
        transmission_depth=2.5,
    )
    OR = (1.0, 0.20, 0.015)
    m['fibre'] = dict(base_color=(0.90, 0.155, 0.012), specular_roughness=0.30, specular_ior=1.5, specular_weight=0.8)
    m['yarno'] = dict(
        base_color=(0.74, 0.11, 0.008),
        specular_roughness=0.5,
        fuzz_weight=0.35,
        fuzz_color=(1.0, 0.45, 0.2),
        fuzz_roughness=0.5,
    )
    m['yarnw'] = dict(base_color=(0.82, 0.82, 0.81), specular_roughness=0.5, fuzz_weight=0.3, fuzz_roughness=0.5)
    studio.studio(S, scale=0.75, key=3.1, top=1.1)
    S.cam = cam or camera(sec)
    return S


def camera(sec):
    f = float(front(sec))
    x = -6.5 + 0.62 * (f + 6.0)
    to = np.array([x - 0.5, 0.0, 3.4])
    e = to + np.array([-7.0, -41.0, 9.5])
    return dict(M=look(e, to), fov=30.0, focus=float(np.linalg.norm(e - to)) - 6.5, ap=0.55)
