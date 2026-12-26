# Shot 14, third version, after four photographs of real fried eggs: hot fat all round, foam, spatter, burnt bits, a thin pitted lacy rim, and a white you can see into.
# The white is a clear body (egg_white makes its shape) holding a grid of cloud: raw it is empty, set it scatters. Bubbles in the fat are thin films floating on it.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools, trimesh
from oslib import *
import egg_white as e2
from egg_white import (
    HP,
    NX,
    NY,
    GX,
    GY,
    X,
    Y,
    YC,
    YR,
    YH,
    ylobe,
    field,
    fixed,
    body,
    setting,
    state,
    sheet,
    pockets,
    joined,
    yolk,
    pan,
    quad_,
    ease,
    ss,
    nd,
    nb,
    old,
)

DUR = 10.0
H2 = 0.25
M2 = 840
CX = (np.arange(M2) - M2 / 2 + 0.5) * H2
X2, Y2 = np.meshgrid(CX, CX)
RP = np.hypot(X2, Y2)


def cf(seed, mm):
    return field(seed, mm * HP / H2, (M2, M2))


inner = lambda x, y: np.minimum(
    NX * HP / 2 - np.abs(x), NY * HP / 2 - np.abs(y)
)  # how far inside the fine grid a place is


@functools.lru_cache(None)
def pocks():
    """pin holes and pits in the thin white, and the fine blisters that turn its rim to lace: x y radius when depth kind"""
    F = fixed()
    d, h, r = body(9.0)
    _, t1 = setting()
    rng = np.random.default_rng(501)
    L = []
    thin = (r > YR + 3.5) & (F['mound'] < 0.45)

    def put(n, mask, lo, hi, pw, dep, late, kind):
        P = np.argwhere(mask)
        P = P[rng.integers(len(P), size=n)]
        j, i = P.T
        L.append(
            np.stack(
                [
                    GX[i] + rng.uniform(-0.05, 0.05, n),
                    GY[j] + rng.uniform(-0.05, 0.05, n),
                    lo * (hi / lo) ** (rng.random(n) ** pw),
                    t1[j, i] * 0.9 + rng.uniform(0, late, n),
                    dep * rng.uniform(0.55, 1.25, n),
                    np.full(n, kind),
                ],
                1,
            )
        )

    for a, b, R, t0 in e2.PUFF:
        thin &= np.hypot(X - a, Y - b) > R * 1.30
    pf_ = np.ones(d.shape, bool)
    for a, b, R, t0 in e2.PUFF:
        pf_ &= np.hypot(X - a, Y - b) > R * 1.22
    clump = F['n1'] + 0.7 * F['n5']
    put(3300, thin & (d > 0.4) & (d < 21) & (clump > -0.5), 0.10, 0.46, 1.9, 0.70, 45, 0)
    put(150, thin & (d > 0.9) & (d < 17), 0.40, 1.05, 1.6, 0.95, 60, 0)
    put(3000, pf_ & (d > 0.10) & (d < 6.0), 0.15, 0.62, 1.9, 0.40, 50, 1)
    put(1100, thin & (d > 4) & (d < 20), 0.20, 0.80, 1.8, 0.26, 60, 1)
    return np.concatenate(L)


@nb.njit(cache=True)
def prick(h, L, tc, x0, y0, hp):
    ny, nx = h.shape
    h0 = h.copy()
    hole = np.zeros_like(h)
    for q in range(len(L)):
        x, y, R, t, dep, kind = L[q]
        a = (tc - t) / 7.0
        if a <= 0:
            continue
        a = min(a, 1.0)
        w = int(R * 1.7 / hp) + 2
        ci = int((x - x0) / hp)
        cj = int((y - y0) / hp)
        p1 = x * 5.1 + y * 2.3
        for j in range(max(0, cj - w), min(ny, cj + w + 1)):
            for i in range(max(0, ci - w), min(nx, ci + w + 1)):
                dx = x0 + i * hp - x
                dy = y0 + j * hp - y
                r = math.sqrt(dx * dx + dy * dy) / R * (1 + 0.16 * math.cos(2 * math.atan2(dy, dx) + p1))
                if kind < 0.5:
                    if r < 1.0:
                        s = 1 - r * r
                        s = s * s * (3 - 2 * s) * dep * a
                        h[j, i] = min(h[j, i], h0[j, i] * (1 - s))
                        hole[j, i] = max(hole[j, i], s)
                    elif r < 1.7:
                        h[j, i] += a * R * 0.10 * (1 - abs(r - 1.25) / 0.45 if abs(r - 1.25) < 0.45 else 0.0)
                elif r < 1.0:
                    h[j, i] = max(h[j, i], h0[j, i] + a * dep * R * (1 - r * r) ** 0.6)
    return hole


@functools.lru_cache(None)
def basin():
    """where fat lies: a ragged pool round the egg and puddles further off. fine grid and whole-pan grid"""
    d = fixed()['d']
    W = np.maximum(16.5 + 8.0 * field(40, 15.0) + 3.0 * field(41, 5.0), 3.0)
    p = (W + np.minimum(d, 0)) / 2.8
    lim = (inner(X, Y) - 3.5 + 2.6 * field(43, 6.0) + 1.1 * field(44, 2.2)) / 2.6
    p = np.minimum(p, lim)
    q = np.minimum((1.05 * field(16, 7.0) + 0.45 * field(17, 2.6) - 0.85) / 0.5, lim)
    e = np.clip(np.maximum(p, q), 0, 1) * ss(0.2, 3.5, inner(X, Y))
    q2 = (1.0 * cf(60, 8.0) + 0.45 * cf(61, 2.8) - 0.80) / 0.5
    e2_ = np.clip(q2, 0, 1) * ss(0.2, 3.5, -inner(X2, Y2)) * ss(103.0, 98.0, RP)
    return e, e2_


def fat(sec, d, tc):
    e, far = basin()
    z = 0.62 * np.sqrt(np.maximum(1 - (1 - e) ** 2, 0)) + 0.45 * np.exp(-np.abs(d + 0.35) / 0.85) * ss(0, 0.3, e)
    hot = ss(3, 40, tc)
    w = sum(
        (0.055, 0.050, 0.050, 0.022)[i]
        * np.sin(5.0 * field(42 + i if i < 3 else 47, (2.6, 1.7, 3.6, 1.05)[i]) + (8.0, 11.0, 6.0, 15.0)[i] * sec)
        for i in range(4)
    ) * (0.45 + 0.9 * np.exp(np.minimum(d, 0) / 7.0))
    return (
        z + w * hot * e,
        0.50 * np.sqrt(np.maximum(1 - (1 - far) ** 2, 0)) + 0.03 * np.sin(5 * cf(63, 3.0) + 7 * sec) * far,
        e,
        far,
    )


@nb.njit(cache=True)
def darts(P, x0, y0, cell, nx, ny, close):
    """keep the bubbles that fit, biggest first"""
    head = -np.ones((ny, nx), np.int64)
    nxt = -np.ones(len(P), np.int64)
    keep = np.zeros(len(P), np.bool_)
    for q in range(len(P)):
        i = int((P[q, 0] - x0) / cell)
        j = int((P[q, 1] - y0) / cell)
        ok = 0 <= i < nx and 0 <= j < ny
        if not ok:
            continue
        for b in range(max(0, j - 1), min(ny, j + 2)):
            for a in range(max(0, i - 1), min(nx, i + 2)):
                k = head[b, a]
                while k >= 0 and ok:
                    m = close * (P[q, 2] + P[k, 2])
                    ok = (P[q, 0] - P[k, 0]) ** 2 + (P[q, 1] - P[k, 1]) ** 2 > m * m
                    k = nxt[k]
        if ok:
            keep[q] = True
            nxt[q] = head[j, i]
            head[j, i] = q
    return keep


@functools.lru_cache(None)
def raft():
    """bubbles on the fat: big glassy ones at the rim of the egg, a fringe of fine froth, and drifting islands of foam. x y R phase period when kind"""
    F = fixed()
    d = F['d']
    e, far = basin()
    rng = np.random.default_rng(909)
    L = []

    def put(
        xy, lo, hi, pw, per, when, kind, few=1.0
    ):  # mostly fine, and only a few of the big ones, or they take all the room
        n = len(xy)
        q = np.where(
            rng.random(n) < few, lo * (hi / lo) ** (rng.random(n) ** pw), lo * (1 + 1.15 * rng.random(n) ** 1.4)
        )
        L.append(
            np.concatenate([xy, np.stack([q, rng.random(n), rng.uniform(*per, n), when, np.full(n, kind)], 1)], 1)
        )

    def spots(mask, n):
        P = np.argwhere(mask)
        P = P[rng.integers(len(P), size=n)]
        j, i = P.T
        return np.stack([GX[i] + rng.uniform(-0.05, 0.05, n), GY[j] + rng.uniform(-0.05, 0.05, n)], 1), j, i

    xy, j, i = spots((d < 0.05) & (d > -3.4) & (field(54, 5.0) + 0.5 * field(55, 1.8) > -0.75), 330)
    put(xy, 0.30, 2.5, 2.3, (0.7, 2.2), 8 + 30 * rng.random(330), 0)
    wf = np.clip(1.6 + 4.2 * np.maximum(field(50, 9.0), -0.35) + 1.2 * field(51, 3.0), 0.5, 9.0)
    xy, j, i = spots((d < 0.25) & (d > -wf) & (e > 0.03), 90000)
    put(xy, 0.078, 0.75, 0.8, (1.4, 5.0), 9 + 34 * np.clip(-d[j, i] / 6.0, 0, 1) + 8 * rng.random(90000), 1, 0.007)
    c = [
        (-57, -22, 5.5),
        (-61, 12, 5.0),
        (-24, -46, 5.0),
        (41, -44, 7.0),
        (63, -14, 4.0),
        (-48, 36, 6.0),
        (20, 51, 6.0),
        (56, 37, 7.0),
        (12, -51, 3.5),
    ]
    m = np.zeros(d.shape, bool)
    for a, b, R in c:
        m |= np.hypot(X - a, (Y - b) * 1.25) / R + 0.46 * field(52, 2.4) + 0.42 * field(53, 6.0) < 0.95
    m &= d < -1.2
    m &= e > 0.02
    xy, j, i = spots(m, 80000)
    put(xy, 0.078, 0.95, 0.8, (2.0, 7.0), -1.0 + 0 * xy[:, 0], 2, 0.005)
    k = (1.1 * cf(64, 5.0) + 0.5 * cf(65, 2.0) > 2.05) & (RP < 100) & (inner(X2, Y2) < -0.5)
    P = np.argwhere(k)
    P = P[rng.integers(len(P), size=30000)]
    xy = np.stack([CX[P[:, 1]], CX[P[:, 0]]], 1) + rng.uniform(-0.12, 0.12, (30000, 2))
    put(xy, 0.11, 0.95, 0.8, (2.0, 7.0), -1.0 + 0 * xy[:, 0], 3, 0.006)
    P = np.concatenate(L)
    P = P[np.argsort(-P[:, 2])]
    return P[darts(P, -106.0, -106.0, 4.7, 46, 46, 0.80)]


def level(z, z2, x, y):
    i = np.clip(((x - GX[0]) / HP + 0.5).astype(int), 0, NX - 1)
    j = np.clip(((y - GY[0]) / HP + 0.5).astype(int), 0, NY - 1)
    a = np.clip(((x - CX[0]) / H2 + 0.5).astype(int), 0, M2 - 1)
    b = np.clip(((y - CX[0]) / H2 + 0.5).astype(int), 0, M2 - 1)
    return np.where(inner(x, y) > 0, z[j, i], z2[b, a])


IC = [trimesh.creation.icosphere(subdivisions=k) for k in range(4)]


def balls(c, r, flat=0.92, lev=None):
    """many little spheres in one mesh, finer when bigger"""
    V = []
    N = []
    Fc = []
    E = []
    o = 0
    lv = (
        np.where(r < 0.11, 0, np.where(r < 0.32, 1, np.where(r < 0.85, 2, 3)))
        if lev is None
        else np.full(len(r), lev)
    )
    for k in range(4):
        m = lv == k
        n = int(m.sum())
        if not n:
            continue
        s = IC[k]
        nv = len(s.vertices)
        V.append((c[m][:, None] + s.vertices[None] * r[m][:, None, None] * [1, 1, flat]).reshape(-1, 3))
        N.append(np.tile(unit(s.vertices / [1, 1, flat]), (n, 1)))
        Fc.append((s.faces[None] + np.arange(n)[:, None, None] * nv).reshape(-1, 3) + o)
        E.append(np.repeat(np.random.default_rng(k).random(n), nv))
        o += n * nv
    return Mesh(np.concatenate(V), np.concatenate(Fc), np.concatenate(N), None, {'each': np.concatenate(E)})


def foam(sec, tc, z, z2, d):
    P = raft()
    u = (sec / P[:, 4] + P[:, 3]) % 1
    g = np.where(u < 0.93, np.minimum((u / 0.22), 1.0) ** 0.5, 0.0) * np.clip((tc - P[:, 5]) / 6.0, 0, 1) ** 0.5
    r = P[:, 2] * g * (1 + 0.03 * np.sin(sec * 9 + P[:, 3] * 40))
    k = r > 0.05
    k &= ~((P[:, 6] < 1.5) & (level(d, 0 * z2 - 5, P[:, 0], P[:, 1]) > 0.35))
    P, r = P[k], r[k]
    c = np.stack([P[:, 0], P[:, 1], np.maximum(level(z, z2, P[:, 0], P[:, 1]), 0.02) + r * 0.22], 1)
    return balls(c, r)


@functools.lru_cache(None)
def flecks():
    """spatter and burnt crumbs on the pan. drops: x y R long turn born | crumbs: x y R born"""
    d = fixed()['d']
    e, far = basin()
    rng = np.random.default_rng(77)
    n = 26000
    a = rng.uniform(0, 2 * np.pi, n)
    q = 101 * np.sqrt(rng.random(n))
    x, y = q * np.cos(a), q * np.sin(a)
    dd = level(d, 0 * X2 - 60.0, x, y)
    pool = level(e, far, x, y)
    den = (0.10 + 0.9 * np.exp(np.minimum(dd, 0) / 26.0)) * np.clip(
        0.55 + 0.55 * level(field(70, 6.0), cf(71, 6.0), x, y), 0.03, 1.4
    )
    k = (dd < -0.6) & (pool < 0.01) & (rng.random(n) < den * 0.42)
    D = np.stack(
        [
            x,
            y,
            0.055 * (0.95 / 0.055) ** (rng.random(n) ** 3.1),
            1 + 0.9 * rng.random(n) ** 3,
            a * 7,
            np.where(rng.random(n) < 0.5, -1.0, rng.uniform(0.6, 9.6, n)),
        ],
        1,
    )[k]
    n = 5200
    a = rng.uniform(0, 2 * np.pi, n)
    q = 98 * np.sqrt(rng.random(n))
    x, y = q * np.cos(a), q * np.sin(a)
    dd = level(d, 0 * X2 - 60.0, x, y)
    pool = level(e, far, x, y)
    edge = np.exp(-(((pool - 0.25) / 0.28) ** 2)) + 0.9 * np.exp(-(((dd + 0.4) / 1.0) ** 2)) + 0.07
    k = (dd < 0.5) & (rng.random(n) < edge * 0.42)
    B = np.stack(
        [
            x,
            y,
            0.06 * (0.62 / 0.06) ** (rng.random(n) ** 2.4),
            np.where(rng.random(n) < 0.6, -1.0, rng.uniform(1.0, 8.0, n)),
        ],
        1,
    )[k]
    return D[np.argsort(-D[:, 2])], B


def spatter(sec):
    D, _ = flecks()
    D = D[D[:, 5] <= sec]
    D = D[darts(np.ascontiguousarray(D[:, :3]), -106.0, -106.0, 2.4, 90, 90, 1.15)]
    t = np.linspace(0, 1, 5)
    ca = math.radians(38)
    rs = 1 / math.sin(ca)
    a = np.arange(14) * 2 * np.pi / 14
    al = ca * t
    ring = np.stack(
        [
            np.outer(np.sin(al) * rs, np.cos(a)),
            np.outer(np.sin(al) * rs, np.sin(a)),
            np.repeat(((np.cos(al) - math.cos(ca)) * rs)[:, None], 14, 1),
        ],
        2,
    ).reshape(-1, 3)
    nr = np.stack(
        [np.outer(np.sin(al), np.cos(a)), np.outer(np.sin(al), np.sin(a)), np.repeat(np.cos(al)[:, None], 14, 1)], 2
    ).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(4), np.arange(14), indexing='ij')
    j2 = (j + 1) % 14
    Q = np.stack([i * 14 + j, (i + 1) * 14 + j, (i + 1) * 14 + j2, i * 14 + j2], -1).reshape(-1, 4)
    Q = np.concatenate(
        [
            Q,
            np.stack(
                [4 * 14 + (np.arange(14) + 1) % 14, 4 * 14 + np.arange(14), np.full(14, 70), np.full(14, 70)], 1
            ),
        ]
    )
    ring = np.concatenate([ring, [[0, 0, -0.06]]])
    nr = np.concatenate([nr, [[0, 0, -1.0]]])
    n = len(D)
    c, s = np.cos(D[:, 4]), np.sin(D[:, 4])
    S = (
        ring[None]
        * D[:, 2][:, None, None]
        * np.stack([D[:, 3], 1 / np.sqrt(D[:, 3]), 1 / np.sqrt(D[:, 3])], 1)[:, None]
    )
    V = np.stack(
        [
            S[..., 0] * c[:, None] - S[..., 1] * s[:, None] + D[:, :1],
            S[..., 0] * s[:, None] + S[..., 1] * c[:, None] + D[:, 1:2],
            S[..., 2],
        ],
        2,
    )
    N = np.stack(
        [
            nr[None, :, 0] * c[:, None] - nr[None, :, 1] * s[:, None],
            nr[None, :, 0] * s[:, None] + nr[None, :, 1] * c[:, None],
            np.repeat(nr[None, :, 2], n, 0),
        ],
        2,
    )
    Q = Q[:, [0, 1, 2, 3]]
    T3 = np.concatenate([Q[:, [0, 1, 2]], Q[:56, [0, 2, 3]]])
    return Mesh(V.reshape(-1, 3), (T3[None] + np.arange(n)[:, None, None] * 71).reshape(-1, 3), N.reshape(-1, 3))


def crumbs(sec, z, z2):
    _, B = flecks()
    B = B[B[:, 3] <= sec]
    s = IC[1]
    rg = np.random.default_rng(3)
    n = len(B)
    k = 1 + 0.42 * rg.normal(size=(n, len(s.vertices))).clip(-1.3, 1.6)
    q = rg.uniform(0.55, 1.35, (n, 1, 3))
    V = s.vertices[None] * k[..., None] * q * B[:, 2][:, None, None]
    V[..., 2] *= 0.7
    zc = np.maximum(level(z, z2, B[:, 0], B[:, 1]), 0) + B[:, 2] * 0.18
    V += np.stack([B[:, 0], B[:, 1], zc], 1)[:, None]
    m = Mesh(V.reshape(-1, 3), (s.faces[None] + np.arange(n)[:, None, None] * len(s.vertices)).reshape(-1, 3)).smooth(
        40
    )
    e = np.repeat(rg.random(n), len(s.vertices))
    m.A = {'each': e[m.vi] if hasattr(m, 'vi') else e}
    return m


def cloud(sec, d, h, zf, veil, B, tc):
    """how set the white is, all the way through: 0 clear, 1 fully set. A soft uneven front climbs from the pan; a film gathers at the foot of the yolk; steam pockets stay empty"""
    F = fixed()
    st = 2
    dz = HP * st
    q = (slice(None, None, st),) * 2
    h_, zf_, ve, d_ = [a[q].astype(np.float32) for a in (h, zf, veil, d)]
    Xs, Ys = X[q], Y[q]
    r = np.hypot(Xs - YC[0], Ys - YC[1]) / ylobe(np.arctan2(Ys - YC[1], Xs - YC[0]))
    nz = int(math.ceil((float(h.max()) + 0.2) / dz))
    out = np.zeros((nz,) + h_.shape, np.float32)
    na, nb_, nc = [field(k, mm)[q].astype(np.float32) for k, mm in ((80, 1.1), (81, 2.6), (82, 0.55))]
    film = ss(55, 200, tc) * (0.05 + 0.50 * np.exp(-np.maximum(YR - r, 0) / 1.7)) * (1 + 0.35 * nb_)
    low = ss(0, 1.2, zf_)
    for k in range(nz):
        z = (k + 0.5) * dz
        n = (
            0.55 * np.roll(nb_, (3 * k, -2 * k), (0, 1))
            + 0.35 * np.roll(na, (-4 * k, 3 * k), (0, 1))
            + 0.18 * np.roll(nc, (5 * k, 2 * k), (0, 1))
        )
        a = ss(-0.55, 0.60, zf_ - z + 0.42 * n) * low
        a = np.maximum(a, ve)
        a *= 0.80 + 0.20 * np.clip(n, -1.6, 1.0)
        a = np.where(r < YR, np.clip(film, 0, 0.75) * (0.9 + 0.2 * n), a)
        out[k] = np.clip(a, 0, 1) * np.clip((h_ - z) / dz + 0.35, 0, 1) * (d_ > 0)
    for x, y, R, f, op in B:  # steam is empty
        if op > 0.5 or R < 0.3:
            continue
        i0 = int((x - R - GX[0]) / dz)
        i1 = int((x + R - GX[0]) / dz) + 2
        j0 = int((y - R - GY[0]) / dz)
        j1 = int((y + R - GY[0]) / dz) + 2
        i0, j0 = max(i0, 0), max(j0, 0)
        kk = min(int(1.25 * R / dz) + 2, nz)
        w = out[:kk, j0:j1, i0:i1]
        K, J, I = np.ogrid[: w.shape[0], : w.shape[1], : w.shape[2]]
        w[
            ((GX[0] + (i0 + I) * dz - x) ** 2 + (GY[0] + (j0 + J) * dz - y) ** 2 + ((K + 0.5) * dz - 0.24 * R) ** 2)
            < (R * 0.98) ** 2
        ] = 0
    return Vol(out, dz, (GX[0] - dz / 2, GY[0] - dz / 2, 0.0), dz)


CRUST = '''shader crust(float brown=0, output color result=0){ point p=transform("object",P); float n=(float)noise("snoise",p*1.6)*.5+(float)noise("snoise",p*4.7)*.35; color b0=color(.90,.72,.40), b1=color(.66,.32,.075), b2=color(.17,.050,.012); float b=clamp(brown*(1+.40*n),0,1.1); color c=mix(b0,b1,smoothstep(.18,.52,b)); result=mix(c,b2,smoothstep(.62,1.02,b)); }'''
SKIN = '''shader skinn(float veil=0, output vector result=0){ point p=transform("object",P); vector g=vector((float)noise("snoise",p*1.9),(float)noise("snoise",p*1.9+vector(9,1,4)),(float)noise("snoise",p*1.9+vector(3,8,6)))*.075+vector((float)noise("snoise",p*5.3),(float)noise("snoise",p*5.3+vector(9,1,4)),(float)noise("snoise",p*5.3+vector(3,8,6)))*.085; vector w=transform("object","common",g*(.20+.80*veil)); result=normalize(N+w-N*dot(w,N)); }'''
# a used pan: near-black coating, brown stains where fat has baked on, a film of grease wiped about in arcs
PANB = '''point p=transform("object",P); float r=hypot(p[0],p[1]); float a=(float)noise("snoise",p*.045+vector(3,1,2))*.6+(float)noise("snoise",p*.16)*.4+(float)noise("snoise",p*.7)*.22; float st=smoothstep(-.10,.75,a); float sp=smoothstep(.62,.80,(float)noise("perlin",p*1.35))*.7; color k=mix(color(.0088,.0082,.0080),color(.0200,.0090,.0038),st*.8); k=mix(k,color(.038,.0155,.0052),sp*smoothstep(-.1,.7,a)*.8); float c=(float)cellnoise(p*3.1); float f=step(.990,c)*step(length(p*3.1-floor(p*3.1)-vector(.5,.5,.5)),.33); color kk=mix(k,color(.20,.18,.16),f*.8); float th=atan2(p[1]+60,p[0]-20)*38, q=hypot(p[1]+60,p[0]-20); float s=(float)noise("snoise",point(th*.05,q*.42,2))*.6+(float)noise("snoise",point(th*.16,q*1.7,5))*.4; float b=(float)noise("snoise",p*.055+vector(8,8,1)); float gr=clamp(smoothstep(-.6,.8,s*.30+b*.9+.35*(float)noise("snoise",p*.21))*.44+.05,0,1); float ro=.13+.10*smoothstep(-.7,.8,(float)noise("snoise",p*.32)+.25*s); '''
PANC = 'shader panc(output color result=0){ ' + PANB + ' result=kk; }'
PANG = 'shader pang(output float result=0){ ' + PANB + ' result=gr; }'
PANR = 'shader panr(output float result=0){ ' + PANB + ' result=ro; }'
PANN = '''shader pann(float a=1, output vector result=0){ point p=transform("object",P); vector g=vector((float)noise("snoise",p*1.7),(float)noise("snoise",p*1.7+vector(9,1,4)),0)*.022+vector((float)noise("snoise",p*4.7),(float)noise("snoise",p*4.7+vector(9,1,4)),0)*.034+vector((float)noise("snoise",p*.6),(float)noise("snoise",p*.6+vector(4,4,4)),0)*.020; vector w=transform("object","common",g*a); result=normalize(N+w-N*dot(w,N)); }'''
SUN = tuple(float(x) for x in os.environ.get('SUN', '-318,618,392').split(','))


def scene(sec, cam=None, vol=os.environ.get('EGGVOL', '0') == '1'):
    S = Scene()
    studio.materials(S)
    studio.table(S)
    m = S.mat
    up = T(0, 0, 12.0)
    d, h, base, zf, veil, brown, pit, B, tc = state(sec)
    F = fixed()
    r = np.hypot(X - YC[0], Y - YC[1])
    hole = prick(h, pocks(), tc, GX[0], GY[0], HP)
    tm = tc * setting()[0]
    rim = ss(75, 215, tm * (1 + 0.16 * F['n1'])) * np.exp(
        -np.maximum(d - 0.05, 0) / np.maximum(2.3 + 1.3 * F['n5'] + 0.5 * F['n3'], 0.5)
    )
    spots = ss(110, 250, tc) * ss(0.9, 2.0, F['n1'] + 0.6 * F['n3'] + 0.5 * F['n5']) * ss(16, 4, d) * 0.75
    brown = np.clip(np.maximum(np.maximum(brown, rim), spots) + 0.35 * rim * hole, 0, 1.15)
    S.add('pan', pan(), 'pan', up)
    zz, z2, e, far = fat(sec, d, tc)
    S.add(
        'white',
        joined(
            sheet(np.where(d > 0, h, d * 0.4), d > -0.12, dict(veil=veil, brown=brown), sm=0.55), pockets(B, veil)
        ),
        'white',
        up,
        opaque=False,
    )
    S.add('yolk', yolk(sec), 'yolk', up)
    if vol:
        S.add('milkv', cloud(sec, d, h, zf, veil, B, tc), 'milk', up)
    else:  # the same cloud as one body just under the clear skin, thin where the white is only half set
        rr = r / ylobe(np.arctan2(Y - YC[1], X - YC[0]))
        n1, n2, n3 = [nd.gaussian_filter(field(k_, mm), 1.0) for k_, mm in ((80, 1.1), (81, 2.6), (82, 0.55))]
        ve = ss(0.15, 0.85, nd.gaussian_filter(veil, 3.0))
        low = nd.gaussian_filter(zf, 3.0)
        film = ss(55, 200, tc) * (0.04 + 0.62 * np.exp(-np.maximum(YR - rr, 0) / 1.5)) * (1 + 0.35 * n2)
        zt = (
            low * (1 - ve)
            + (h - 0.13) * ve
            - (0.16 + 0.10 * n1 + 0.09 * n2 + 0.05 * n3).clip(0) * (0.35 + 0.65 * (1 - ve))
        )
        yk = ss(YR + 0.9, YR - 0.5, rr)
        zt = zt * (1 - yk) + (h - 0.15) * yk
        gap = h - 0.10
        zt = gap - 0.5 * ((gap - zt) + np.sqrt((gap - zt) ** 2 + 0.012))
        zt = nd.gaussian_filter(zt, 2.2)
        zt = np.minimum(zt, h - 0.07)
        dens = film * yk + ss(0.05, 1.5, low) * (
            0.86 + 0.17 * ss(80, 190, tc) + (0.10 * n2 + 0.07 * n1) * (1 - 0.6 * ss(80, 190, tc))
        ) * (1 - yk)
        dens = np.clip(nd.gaussian_filter(dens, 2.2), 0, 1) * ss(0.05, 0.55, d)
        k = (dens > 0.004) & (d > 0.04)
        if k.sum() > 900:
            k = nd.binary_dilation(k, iterations=3) & (d > 0.02)
            S.add(
                'inner',
                sheet(
                    np.maximum(zt, -0.10),
                    k,
                    dict(
                        dens=dens,
                        warm=np.exp(-np.maximum(rr - YR, 0) / 2.4) * 0.8
                        + 0.18 * np.exp(-np.maximum(rr - YR, 0) / 8.0),
                    ),
                    sm=1.1,
                    step=1,
                ),
                'inner',
                up,
                opaque=False,
            )
    k = (e > 0.004) & (d < 0.9)
    S.add('fat', sheet(np.where(e > 0.012, zz, -0.10), k, {}, sm=1.6), 'fat', up, opaque=False)
    if far.max() > 0.02:  # puddles outside the fine grid
        k = far > 0.004
        q = e2.sheet
        g = dict(X=e2.X, Y=e2.Y, HP=e2.HP)
        e2.X, e2.Y, e2.HP = X2, Y2, H2
        try:
            S.add('fat2', q(np.where(far > 0.012, z2, -0.10), k, {}, sm=1.0), 'fat', up, opaque=False)
        finally:
            e2.X, e2.Y, e2.HP = g['X'], g['Y'], g['HP']
    S.add('foam', foam(sec, tc, zz, z2, d), 'foam', up, opaque=False)
    S.add('spatter', spatter(sec), 'drop', up, opaque=False)
    S.add('crumbs', crumbs(sec, zz, z2), 'crumb', up)
    ud = lambda a: node('user_data_float', 'ud_' + a, attribute='"%s"' % a, default=0.0)
    lk = lambda n, c, **q: osl(n, c)[:-2] + ''.join(f' param_{k} {v}\n' for k, v in q.items()) + '}\n'
    m['white'] = dict(
        pre=ud('veil')
        + ud('brown')
        + lk('crust', CRUST, brown='ud_brown')
        + lk('skinn', SKIN, veil='ud_veil')
        + lk(
            'eggt',
            'shader eggt(float b=0, output float result=0){ result=1-.93*smoothstep(.10,.55,b); }',
            b='ud_brown',
        )
        + lk(
            'eggr',
            'shader eggr(float ve=0, float b=0, output float result=0){ point p=transform("object",P); result=mix(.012,.085+.05*(float)noise("snoise",p*.9),ve)+.26*clamp(b,0,1); }',
            ve='ud_veil',
            b='ud_brown',
        ),
        transmission_weight='@eggt',
        transmission_color=(0.965, 0.935, 0.62),
        transmission_depth=7.0,
        specular_ior=1.36,
        specular_roughness='@eggr',
        geometry_normal='@skinn',
        subsurface_weight=0.6,
        subsurface_color='@crust',
        base_color='@crust',
        subsurface_radius=0.5,
        subsurface_radius_scale=(1.0, 0.6, 0.35),
        dielectric_priority=3,
        coat_weight=0.45,
        coat_roughness=0.02,
        coat_ior=1.46,
    )
    m['inner'] = dict(
        pre=ud('dens')
        + ud('warm')
        + lk(
            'innc',
            'shader innc(float wa=0, output color result=0){ point p=transform("object",P); float n=(float)noise("snoise",p*.55)*.5+(float)noise("snoise",p*1.7)*.35; result=mix(color(.975,.922,.70),color(.962,.920,.775),smoothstep(-.5,.5,n))*mix(color(1),color(1.,.50,.13),clamp(wa,0,1)); }',
            wa='ud_warm',
        )
        + lk(
            'innt', 'shader innt(float de=0, output float result=0){ result=1-smoothstep(.0,1.,de); }', de='ud_dens'
        ),
        transmission_weight='@innt',
        subsurface_weight=1.0,
        subsurface_color='@innc',
        base_color='@innc',
        subsurface_radius=2.5,
        subsurface_radius_scale=(1.0, 0.90, 0.66),
        specular_weight=0.0,
        specular_ior=1.36,
        dielectric_priority=4,
    )
    m['milk'] = dict(
        kind='standard_volume', density=2.3, scatter=1.0, scatter_color=(0.996, 0.990, 0.955), scatter_anisotropy=0.25
    )
    m['yolk'] = dict(
        pre=osl(
            'yoc',
            'shader yoc(output color result=0){ point p=transform("object",P); float n=(float)noise("snoise",p*.07+vector(3,1,2))*.6+(float)noise("snoise",p*.21)*.3; result=mix(color(.935,.150,.002),color(.955,.205,.004),smoothstep(-.5,.5,n)); }',
        ),
        subsurface_weight=1.0,
        subsurface_color='@yoc',
        base_color='@yoc',
        subsurface_radius=4.0,
        subsurface_radius_scale=(1.0, 0.45, 0.08),
        specular_weight=0.0,
        specular_ior=1.36,
    )
    m['fat'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        specular_ior=1.465,
        specular_roughness=0.0,
        transmission_color=(0.95, 0.77, 0.42),
        transmission_depth=1.3,
        dielectric_priority=1,
    )
    m['drop'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        specular_ior=1.465,
        specular_roughness=0.0,
        transmission_color=(0.95, 0.76, 0.42),
        transmission_depth=1.3,
        dielectric_priority=1,
    )
    m['foam'] = dict(
        base_weight=1.0,
        base_color=(0.90, 0.78, 0.56),
        transmission_weight=0.955,
        transmission_color=(1.0, 0.965, 0.88),
        specular_ior=1.46,
        specular_roughness=0.0,
        geometry_thin_walled=True,
    )
    m['crumb'] = dict(
        pre=ud('each')
        + lk(
            'crc',
            'shader crc(float e=0, output color result=0){ result=mix(color(.012,.006,.004),color(.17,.072,.026),e*e*e); }',
            e='ud_each',
        ),
        base_color='@crc',
        specular_roughness=0.35,
        specular_ior=1.48,
        coat_weight=0.5,
        coat_roughness=0.08,
    )
    m['pan'] = dict(
        pre=osl('panc', PANC) + osl('pang', PANG) + osl('panr', PANR) + osl('pann', PANN) + osl('panw', PANN, a=1.15),
        base_color='@panc',
        specular_roughness=0.34,
        specular_ior=1.42,
        specular_weight=0.22,
        geometry_normal='@pann',
        coat_weight='@pang',
        coat_roughness='@panr',
        coat_ior=1.46,
        geometry_coat_normal='@panw',
    )
    S.extra.append(osl('pane', e2_pane))
    w = quad_('win', (-350, 400, 470), (0, 0, 20), 270, 380, 8.5, (1, 1, 1), 1)
    w['color'] = '@pane'
    S.lights += [
        quad_('sun', SUN, (0, 0, 16), 46, 46, 4300.0, (1.0, 0.80, 0.55), 1),
        w,
        {**quad_('side', (460, -40, 330), (0, 0, 20), 200, 320, 2.6, (0.97, 0.98, 1.0), 1), 'specular': 0.4},
        {**quad_('front', (160, -640, 560), (0, 0, 10), 700, 300, 0.34, (1.0, 0.96, 0.90), 1), 'specular': 0.0},
        studio.quad('wash', (0, 700, 900), (0, 1500, 350), 1800, 500, 1.0, (0.95, 0.97, 1.0), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.92, 0.95, 1.0), intensity=0.06, samples=1, camera=0.0),
    ]
    S.cam = cam or camera(sec)
    S.opt.update(GI_transmission_depth=10, GI_sss_samples=1, GI_volume_samples=1, GI_volume_depth=8, light_samples=1)
    return S


e2_pane = 'shader pane(output color result=0){ float a=mod(u*2,1), b=mod(v*3,1); float k=smoothstep(.02,.05,a)*(1-smoothstep(.95,.98,a))*smoothstep(.015,.04,b)*(1-smoothstep(.96,.985,b)); result=color(.86,.93,1.)*k*(.72+.42*v)*(1+.10*(float)noise("snoise",u*3.,v*4.)); }'


def camera(sec):
    c = dict(e2.camera(sec))
    c['ap'] = 4.6
    c['focus'] -= 5.0
    return c
