# Shot 14, second version, matched to photographs of a real egg on a black non-stick pan.
# The white is one closed skin with real air pockets under it. Clear where it is raw, scattering where it has set; what has set under a clear layer is a body of its own inside it.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools
from oslib import *
from scipy import ndimage as nd
import numba as nb
import egg_heat as old

HP = 0.105
NX, NY = 1360, 1120
GX = (np.arange(NX) - NX / 2 + 0.5) * HP
GY = (np.arange(NY) - NY / 2 + 0.5) * HP
X, Y = np.meshgrid(GX, GY)
YC = np.array([-13.0, 1.0])
YR, YH = 19.6, 12.9
DUR = 10.0
ease = old.ease
ss = old.ss


def field(seed, mm, shape=(NY, NX)):
    k = max(1, int(mm / HP / 5))
    s = (shape[0] // k + 8, shape[1] // k + 8)
    r = nd.gaussian_filter(np.random.default_rng(seed).normal(size=s), mm / HP / k, mode='wrap')
    r = nd.zoom(r, k, order=1 if k == 1 else 3)[: shape[0], : shape[1]] if k > 1 else r[: shape[0], : shape[1]]
    return (r - r.mean()) / r.std()


@functools.lru_cache(None)
def fixed():
    cx, cy = 5.0, -1.0
    th = np.arctan2((Y - cy) * 1.12, X - cx)
    R = (
        50.5
        + sum(
            a * np.cos(k * th + p)
            for k, a, p in (
                (1, 1.6, 0.3),
                (2, 4.8, 0.15),
                (3, 1.9, 2.2),
                (4, 1.2, 1.9),
                (5, 0.9, 0.6),
                (7, 0.75, 5.0),
                (9, 0.6, 1.9),
                (13, 0.45, 3.3),
                (19, 0.30, 0.7),
            )
        )
        + 0.55 * field(1, 2.4)
        + 0.25 * field(12, 0.9)
    )
    d = R - np.hypot(X - cx, (Y - cy) * 1.12)
    a = math.radians(-9)
    u = (X - 4) * math.cos(a) + (Y - 1.5) * math.sin(a)
    v = -(X - 4) * math.sin(a) + (Y - 1.5) * math.cos(a)
    q = (
        np.hypot(u / 39.5, v / 27.0)
        + 0.045 * np.cos(3 * np.arctan2(v, u) + 1.0)
        + 0.028 * np.cos(5 * np.arctan2(v, u) + 0.4)
        + 0.018 * field(2, 5.0)
    )
    mound = np.maximum(1 - np.maximum(q, 0) ** 2.1, 0) ** 0.78
    c_, s_ = math.cos(math.radians(-7)), math.sin(math.radians(-7))
    xu, yu = X - 13.0, Y - 10.5
    pool = np.clip(
        1.12 - np.hypot((xu * c_ + yu * s_) / 31.0, (-xu * s_ + yu * c_) / 14.5) ** 2 + 0.16 * field(18, 6.0), 0, 1
    )
    pool = pool * pool * (3 - 2 * pool)
    return dict(
        d=d,
        mound=mound,
        pool=pool,
        n1=field(3, 3.2),
        n2=field(4, 8.0),
        n3=field(5, 1.0),
        n4=field(7, 0.45),
        n5=field(8, 5.0),
        n6=field(9, 15.0),
    )


def ylobe(a):
    return 1 + 0.016 * np.cos(2 * a + 0.6) + 0.008 * np.cos(3 * a)


def body(sec):
    """the raw shape, still settling at the start"""
    F = fixed()
    s = old.spread(sec)
    d = F['d'] - (1 - s) * 13
    thin = 2.05 * (1 + 0.5 * (1 - s)) * (1 - np.exp(-np.maximum(d, 0) / 1.25)) * (1 + 0.10 * F['n2'])
    r = np.hypot(X - YC[0], Y - YC[1])
    m = (
        F['mound'] * (4.6 + 1.2 * (1 - s))
        + 3.1 * np.exp(-((np.maximum(r - YR + 2.0, 0) / 7.5) ** 1.6)) * (1 + 0.16 * F['n5'])
    ) * ss(0, 6, d)
    h = 0.5 * (thin + m + np.sqrt((thin - m) ** 2 + 2.6)) - 0.5 * np.sqrt(2.6) * np.exp(-np.maximum(d, 0) / 1.6)
    h = np.where(d > 0, np.maximum(h, 0), 0)
    w = old.wobble(sec)
    q = np.clip(r / (YR * (1 + 0.05 * w) * ylobe(np.arctan2(Y - YC[1], X - YC[0])) + 0.30), 0, 1)
    hy = np.where(q < 1, YH * (1 - 0.09 * w) * np.maximum(1 - q**2.174, 0) ** 0.42 + 0.62, -3.0)
    k = 5.4
    e = np.maximum(k - np.abs(h - hy), 0) / k
    h = np.where(d > 0, np.maximum(h, hy) + e**3 * k / 6.0, h)
    return d, h, r


@functools.lru_cache(None)
def setting():
    """second at which each spot has set to the top, and a local clock that runs a little fast or slow"""
    F = fixed()
    d, h, r = body(9.0)
    H, ts, out, top = old.table()
    q = 1 + 0.13 * F['n2'] + 0.07 * F['n1'] + 0.10 * F['n6'] + 0.42 * ss(16, 0, d)
    hh = np.clip(h, 0.26, 11.9)
    iy = np.interp(hh, H, np.arange(len(H)))
    full = np.array([np.interp(0.5, top[i], ts) if top[i].max() > 0.5 else 400.0 for i in range(len(H))])
    t1 = np.interp(iy, np.arange(len(H)), full) / np.maximum(q, 0.3)
    return q, t1


@functools.lru_cache(None)
def sites():
    """where steam gathers under the white"""
    F = fixed()
    d, h, r = body(9.0)
    _, t1 = setting()
    rng = np.random.default_rng(77)
    L = []

    def scatter(n, mask, lo, hi, pw, on, per, tag):
        P = np.argwhere(mask)
        P = P[rng.integers(len(P), size=n)]
        R = lo * (hi / lo) ** (rng.random(n) ** pw)
        t0 = rng.uniform(*on, n)
        pe = rng.uniform(*per, n) * (R / 1.2) ** 0.5
        for (j, i), r_, a, b in zip(P, R, t0, pe):
            L.append(
                (
                    GX[i] + rng.uniform(-0.05, 0.05),
                    GY[j] + rng.uniform(-0.05, 0.05),
                    r_,
                    a,
                    b,
                    t1[j, i],
                    rng.random(),
                    rng.random(),
                    tag,
                )
            )

    out = r > YR + 1.2
    scatter(1300, out & (d > 0.35) & (d < 5.5), 0.20, 0.80, 1.7, (5, 20), (1.6, 5.0), 0)
    scatter(760, out & (d > 1.6) & (d < 17) & (F['mound'] < 0.30), 0.5, 2.5, 1.5, (7, 28), (2.6, 8.0), 1)
    scatter(26, (r > YR + 7) & (d > 3.5) & (d < 15) & (F['mound'] < 0.16), 1.9, 3.7, 1.2, (12, 50), (9.0, 24.0), 2)
    scatter(90, (r > YR + 4) & (F['mound'] > 0.45) & (F['pool'] < 0.3), 0.30, 1.25, 1.7, (20, 90), (7.0, 20.0), 3)
    return np.array(L)


PUFF = [
    (-27.0, 24.0, 8.2, 92.0),
    (-38.0, 10.0, 5.4, 124.0),
    (-9.0, 31.5, 5.2, 150.0),
    (16.0, 36.0, 6.4, 112.0),
    (36.0, 24.0, 7.2, 138.0),
    (-41.0, -9.0, 4.2, 165.0),
    (48.0, 5.0, 4.6, 175.0),
]


def puffs(h, d, tc, sec):
    '''steam under the set rim lifts it in soft pillows, away from the camera'''
    F = fixed()
    for x, y, R, t0 in PUFF:
        g = 1 - math.exp(-max(tc - t0, 0) / 26.0)
        if g <= 0:
            continue
        th = np.arctan2(Y - y, X - x)
        r = np.hypot(X - x, Y - y) * (1 + 0.13 * np.cos(2 * th + x) + 0.07 * np.cos(3 * th + y)) / (R * 1.25)
        h = np.maximum(h, 0) + (d > 0) * ss(-0.2, 2.6, d) * ss(
            YR + 0.3, YR + 5.5, np.hypot(X - YC[0], Y - YC[1])
        ) * R * 0.60 * g * (1 + 0.035 * math.sin(sec * 8.0 + x)) * np.maximum(
            1 - np.minimum(r, 1) ** 2.5, 0
        ) ** 1.3 * (
            1 + 0.05 * F['n1']
        )
    return h


@functools.lru_cache(None)
def clock():
    t = np.linspace(0, DUR, 2001)
    return t, np.array([old.cook_time(x * 0.9) for x in t])


def steam(tc, sec):
    """every pocket of steam at this moment: x, y, radius, film left over it, open or not"""
    O = []
    S_ = sites()
    tv, cv = clock()
    when = lambda c: float(np.interp(c, cv, tv))
    for i, (x, y, R, t0, pe, ts, a, b, tag) in enumerate(S_):
        if tc < t0:
            continue
        te = min(tc, ts * (0.80 + 0.35 * a))
        if te <= t0:
            continue
        pv = (0.34 + 0.30 * R) * (0.8 + 0.5 * a)
        c = (when(te) - when(t0)) / pv
        k = int(c)
        u = c - k
        hsh = np.random.default_rng(i * 9973 + k)
        jx, jy = hsh.normal(size=2) * R * 0.35 * (tag != 2)
        rr = R * (0.80 + 0.55 * hsh.random()) * (1.12 if tag == 1 else 1.0)
        g = min(1.0, (u / 0.80)) ** 0.55
        warm = min(1.0, (te - t0) / 12.0 + 0.35)
        if tc <= ts * (0.80 + 0.35 * a):  # still runny: swells, breaks and starts again
            if u > 0.86:
                continue
            O.append((x + jx, y + jy, rr * g * warm, 0.10 + 0.12 * rr, 0))
            continue
        # caught in the setting white: it stays, swells a little, or splits open
        late = tc - ts * (0.80 + 0.35 * a)
        ls = sec - when(ts * (0.80 + 0.35 * a))
        keep_ = 0.70 if tag == 2 else 0.50
        if hsh.random() > keep_:  # the last bubble closes up again
            g2 = 1 - ls / 0.22
            if g2 > 0 and u < 0.86:
                O.append((x + jx, y + jy, rr * g * warm * g2**0.5, 0.10 + 0.12 * rr, 0))
            continue
        rr = (
            rr
            * max(g, 0.55)
            * (1 + 0.38 * (1 - math.exp(-late / 26.0)))
            * warm
            * (
                1
                + (0.05 + 0.13 * math.exp(-ls / 1.6)) * math.sin(2 * math.pi * (ls * (1.9 - 0.45 * min(R, 2.4)) + b))
            )
        )
        if b < (0.06 if tag == 1 else 0.05 if tag == 0 else 0.03) and late > 4 + 60 * b:
            O.append((x + jx, y + jy, min(rr * 0.8, 1.5), 0.0, 1))
        else:
            sf = 1 - math.exp(-late / 9.0)
            O.append((x + jx, y + jy, rr * (1 - 0.20 * sf), 0.12 + 0.13 * rr + (0.18 + 0.32 * rr) * sf, 0.49 * sf))
    return np.array(O) if O else np.zeros((0, 5))


@nb.njit(cache=True)
def press(h, B, x0, y0, hp, lift):
    """raise the skin over every pocket; open the split ones down to the pan"""
    ny, nx = h.shape
    pit = np.zeros_like(h)
    for q in range(len(B)):
        x, y, R, f, op = B[q]
        zc = (0.24 - 0.9 * op * (op < 0.5)) * R
        Ro = R + f
        k = (0.55 + 1.9 * op * (op < 0.5)) * R + 0.16 + 0.9 * op * (op < 0.5)
        w = int((Ro * 1.35 + k * 1.1 + 0.6) / hp) + 2
        p1 = x * 7.13 + y * 3.7
        p2 = x * 2.9 - y * 5.3
        ci = int((x - x0) / hp)
        cj = int((y - y0) / hp)
        for j in range(max(0, cj - w), min(ny, cj + w + 1)):
            for i in range(max(0, ci - w), min(nx, ci + w + 1)):
                dx = x0 + i * hp - x
                dy = y0 + j * hp - y
                th = math.atan2(dy, dx)
                r = math.sqrt(dx * dx + dy * dy) * (1 + 0.17 * math.cos(2 * th + p1) + 0.09 * math.cos(3 * th + p2))
                if op < 0.5:
                    t = Ro * Ro - r * r
                    a = zc + (math.sqrt(t) if t > 0 else -(math.sqrt(-t) * 1.6))
                    b = h[j, i]
                    e = max(k - abs(a - b), 0.0) / k
                    m = max(a, b) + e * e * e * k / 6.0
                    if m > h[j, i]:
                        h[j, i] = m
                else:
                    e = math.exp(-(((r - R * 1.05) / (0.42 * R + 0.10)) ** 2)) * 0.07 * R
                    h[j, i] += e
                    if r < R:
                        v = 0.04 + 0.10 * R * (r / R) ** 4
                        s = min(max((R - r) / (0.22 * R + 0.05), 0.0), 1.0)
                        s = s * s * (3 - 2 * s)
                        h[j, i] = h[j, i] * (1 - s) + v * s
                        pit[j, i] = max(pit[j, i], s)
    return pit


def state(sec):
    F = fixed()
    tc = old.cook_time(sec * 0.9)
    d, h, r = body(sec)
    q, t1 = setting()
    H, ts, out, top = old.table()
    tm = tc * q
    tt = (
        tm
        * (0.30 + 0.70 * ss(YR - 1.0, YR + 7.0, r + 1.6 * F['n1']))
        * (1 - 0.22 * F['mound'])
        * (1 - 0.74 * F['pool'])
    )
    hh = np.clip(h, 0.26, 11.9)
    iy = np.interp(hh, H, np.arange(len(H)))
    it = np.clip(tm, 0, 299)
    zf = nd.map_coordinates(out, [iy, it], order=1)
    tp = nd.map_coordinates(top, [iy, np.clip(tt, 0, 299)], order=1)
    # setting from the bottom comes in soft clumps, not as an even layer
    clump = 0.5 + 0.32 * F['n5'] + 0.20 * F['n1'] + 0.10 * F['n3']
    zf = zf * np.clip(1.15 * ss(-0.15, 1.1, clump + 1.1 * (tm / 36.0) - 0.55) + tp, 0, 1)
    zf = np.where(tp > 0.5, np.maximum(zf, h * tp), zf)
    tw = nd.gaussian_filter(tp, 17.0)
    zf = zf + (h - zf) * ss(0.06, 0.80, tw)
    w_ = old.wobble(sec)
    q_ = np.clip(r / (YR * (1 + 0.05 * w_) * ylobe(np.arctan2(Y - YC[1], X - YC[0]))), 0, 1)
    cap = np.maximum(YH * (1 - 0.09 * w_) * np.maximum(1 - (q_ * 0.985) ** 2.174, 0) ** 0.42 - 0.55, 0.05)
    zf = nd.gaussian_filter(np.where(r < YR * 1.002, np.minimum(zf, cap), zf), 3.2)
    B = steam(tc, sec)
    base = h.copy()
    pit = press(h, B, GX[0], GY[0], HP, 0.0)
    h = puffs(h, d, tc, sec)
    foot = ss(YR - 0.25, YR + 0.95, r / ylobe(np.arctan2(Y - YC[1], X - YC[0])) + 0.35 * F['n1'] * ss(60, 150, tc))
    set_ = np.clip(nd.gaussian_filter(tp, 5.0) * 1.05, 0, 1) * foot
    lift = ss(0.03, 0.97, tw)
    h = h + lift * ss(0.2, 3.0, d) * ss(YR - 1.0, YR + 7, r) * (
        0.026 * F['n3']
        + 0.010 * F['n4']
        + (0.30 * F['n1'] + 0.12 * field(15, 1.9) + 0.22 * F['n5']) * ss(12, 70, tc) * (1 - 0.35 * F['mound'])
    )
    curl = 0.55 * ss(90, 230, tc) * np.exp(-np.maximum(d, 0) / 1.5) * (1 + 0.7 * F['n3'])
    h = np.where(d > 0, h + curl, h)
    brown = ss(90, 250, tm * (1 + 0.10 * F['n1'])) * np.exp(
        -np.maximum(d - 0.05, 0) / np.maximum(0.85 + 0.38 * F['n3'] + 0.25 * F['n4'], 0.22)
    )
    return (
        d,
        h,
        base,
        np.minimum(zf + (h - base) * (zf / np.maximum(base, 0.1)), h),
        set_,
        np.clip(brown, 0, 1.2),
        pit,
        B,
        tc,
    )


def sheet(z, keep, A, low=None, sm=0.8, step=1):
    """closed body: the surface z, and a floor just under the pan"""
    if step > 1:
        z = z[::step, ::step]
        keep = keep[::step, ::step]
        A = {k: a[::step, ::step] for k, a in A.items()}
    ny, nx = z.shape
    hp = HP * step
    Xs, Ys = X[::step, ::step], Y[::step, ::step]
    q = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]
    j, i = np.nonzero(q)
    a = j * nx + i
    F = np.stack([a, a + 1, a + nx + 1, a + nx], 1)
    u = np.unique(F)
    mp = np.zeros(nx * ny, int)
    mp[u] = np.arange(len(u))
    gy, gx = np.gradient(nd.gaussian_filter(z, sm), hp)
    Nn = unit(np.stack([-gx, -gy, np.ones_like(gx)], 2)).reshape(-1, 3)
    V = np.stack([Xs, Ys, z], 2).reshape(-1, 3)[u]
    F = mp[F]
    n = len(u)
    Vb = V.copy()
    Vb[:, 2] = -0.12
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])
    key = np.sort(E, 1)
    kk = key[:, 0].astype(np.int64) * n + key[:, 1]
    _, ix, ct = np.unique(kk, return_index=True, return_counts=True)
    e = E[ix[ct == 1]]
    side = np.stack([e[:, 1], e[:, 0], e[:, 0] + n, e[:, 1] + n], 1)
    Nb = np.tile([0, 0, -1.0], (n, 1))
    m = Mesh(np.concatenate([V, Vb]), np.concatenate([F, F[:, ::-1] + n, side]), np.concatenate([Nn[u], Nb]))
    m.A = {k_: np.tile(a_.reshape(-1)[u], 2) for k_, a_ in A.items()}
    return m


def pockets(B, setmap):
    """the air under the skin, as one mesh facing inwards"""
    import trimesh

    ic = [trimesh.creation.icosphere(subdivisions=k) for k in (1, 2, 3)]
    V = []
    F = []
    S_ = []
    o = 0
    for x, y, R, f, op in B:
        if op > 0.5 or R < 0.14:
            continue
        s = ic[0 if R < 0.32 else 1 if R < 1.3 else 2]
        u = s.vertices
        th = np.arctan2(u[:, 1], u[:, 0])
        g = 1 / (1 + 0.17 * np.cos(2 * th + x * 7.13 + y * 3.7) + 0.09 * np.cos(3 * th + x * 2.9 - y * 5.3))
        v = np.stack([u[:, 0] * g, u[:, 1] * g, u[:, 2] * 0.97], 1) * R + np.array([x, y, 0.24 * R])
        i = int(np.clip((x - GX[0]) / HP, 0, NX - 1))
        j = int(np.clip((y - GY[0]) / HP, 0, NY - 1))
        V.append(v)
        F.append(s.faces[:, ::-1] + o)
        S_.append(np.full(len(v), setmap[j, i]))
        o += len(v)
    if not V:
        return None
    V = np.concatenate(V)
    m = Mesh(V, np.concatenate(F)).smooth(80)
    m.A = {'veil': np.concatenate(S_)[m.vi]}
    return m


def joined(a, b):
    """one mesh from a quad sheet and a triangle mesh, keeping their arrays"""
    if b is None:
        return a
    n = len(a.V)
    T_ = a.tri()
    ks = a.A.keys()
    return Mesh(
        np.concatenate([a.V, b.V]),
        np.concatenate([T_, b.tri() + n]),
        np.concatenate([a.N, b.N]),
        None,
        {k: np.concatenate([a.A[k], b.A.get(k, np.zeros(len(b.V)))]) for k in ks},
    )


def yolk(sec):
    n, m = 130, 220
    q = np.linspace(0, 1, n)
    a = np.arange(m) * 2 * np.pi / m
    w = old.wobble(sec)
    r = YR * (1 + 0.05 * w) * np.sin(q * np.pi / 2) ** 0.92
    z = (YH * (1 - 0.09 * w)) * np.cos(q * np.pi / 2) ** 0.84
    Xr = r[:, None] * np.cos(a) * ylobe(a)
    Yr = r[:, None] * np.sin(a) * ylobe(a)
    Z = np.repeat(z[:, None], m, 1) * (1 + 0.03 * w * np.cos(2 * a)[None] * q[:, None])
    V = np.stack([Xr + YC[0], Yr + YC[1], Z + 0.30], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    j2 = (j + 1) % m
    k = np.concatenate([V, [[YC[0], YC[1], -0.1]]])
    e = np.arange(m) + (n - 1) * m
    F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], 2).reshape(-1, 4)
    return Mesh(
        k, np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]], np.stack([e, np.full(m, len(V)), np.roll(e, -1)], 1)])
    ).smooth(70)


@functools.lru_cache(None)
def pan():
    p = [
        (0, -3.6),
        (104, -3.6),
        (110, -2.6),
        (115, 1.0),
        (131, 34.0),
        (132.5, 38.0),
        (131.5, 39.6),
        (129.8, 39.8),
        (128.6, 38.4),
        (127.6, 35.5),
        (113.5, 5.0),
        (110, 1.6),
        (105, 0.15),
        (98, 0.0),
        (60, 0),
        (30, 0),
        (0, 0),
    ]
    return lathe(p, 720, 40)


def cap(R, ca, n=40, m=10):
    """a drop sitting on the pan"""
    rs = R / math.sin(ca)
    t = np.linspace(0, ca, m)
    return lathe(np.c_[rs * np.sin(t[::-1]), rs * (np.cos(t[::-1]) - math.cos(ca))], n, 60)


R_ = R
S_ = studio.S_


EGG = '''shader eggc(float brown=0, float veil=0, float warm=0, output color result=0){ point p=transform("object",P); float n=(float)noise("snoise",p*1.1)*.5+(float)noise("snoise",p*3.6)*.35; color w=mix(color(.955,.918,.81),color(.94,.92,.855),smoothstep(-.4,.5,n)); w*=mix(color(1),color(1.,.47,.11),clamp(warm,0,1)); color b0=color(.93,.80,.50), b1=color(.72,.38,.085), b2=color(.22,.075,.018); float b=clamp(brown*(1+.45*n),0,1); color c=mix(w,b0,smoothstep(.06,.26,b)); c=mix(c,b1,smoothstep(.24,.55,b)); result=mix(c,b2,smoothstep(.55,.95,b)); }'''
SKIN = '''shader skinn(float veil=0, output vector result=0){ point p=transform("object",P); vector g=vector((float)noise("snoise",p*2.3),(float)noise("snoise",p*2.3+vector(9,1,4)),(float)noise("snoise",p*2.3+vector(3,8,6)))*.055+vector((float)noise("snoise",p*6.1),(float)noise("snoise",p*6.1+vector(9,1,4)),(float)noise("snoise",p*6.1+vector(3,8,6)))*.045; vector w=transform("object","common",g*veil); result=normalize(N+w-N*dot(w,N)); }'''
PTFE = '''shader ptfec(output color result=0){ point p=transform("object",P); float c=(float)cellnoise(p*3.1); float f=step(.988,c)*step(length(p*3.1-floor(p*3.1)-vector(.5,.5,.5)),.33); result=mix(color(.0105,.0105,.0112),color(.23,.225,.215),f); }'''
PTFN = '''shader ptfen(output vector result=0){ point p=transform("object",P); vector g=vector((float)noise("snoise",p*1.7),(float)noise("snoise",p*1.7+vector(9,1,4)),0)*.018+vector((float)noise("snoise",p*4.7),(float)noise("snoise",p*4.7+vector(9,1,4)),0)*.030+vector((float)noise("snoise",p*.13),(float)noise("snoise",p*.13+vector(4,4,4)),0)*.003; vector w=transform("object","common",g); result=normalize(N+w-N*dot(w,N)); }'''


def quad_(n, pos, to, w, h, p, c, s):
    return studio.quad(n, pos, to, w, h, p, c, samples=s)


def camera(sec):
    u = ease(sec / DUR)
    a, e = math.radians(-99 + 11 * u), math.radians(31.0 - 2 * u)
    D = 330.0
    to = np.array([2.5, 1.0, 15.0])
    ey = to + D * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    w = 112.0 - 14 * u
    return dict(M=look(ey, to), fov=math.degrees(2 * math.atan(w / 2 / D)), focus=D - 6.0, ap=3.6)
