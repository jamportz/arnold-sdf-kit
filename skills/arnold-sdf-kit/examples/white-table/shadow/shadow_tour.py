# Pick the fewest points that between them darken every part of all three shadows, then thread one wire through them.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys

sys.argv = sys.argv[:1] + ['0', '0']
import numpy as np, numba as nb, math, shadow_wire as W, shadow_hull as H, cv2
from scipy import ndimage as nd

CELL = 2.3
STRAY = 34.0


@nb.njit(cache=True)
def cover(items, n_items, order, w):
    cov = np.zeros(n_items, np.bool_)
    pick = []
    for lev in (3, 2, 1):
        for i in order:
            c = 0
            a, b, d = items[i, 0], items[i, 1], items[i, 2]
            c = (a >= 0 and not cov[a]) + (b >= 0 and not cov[b]) + (d >= 0 and not cov[d])
            if c >= lev:
                pick.append(i)
                if a >= 0:
                    cov[a] = True
                if b >= 0:
                    cov[b] = True
                if d >= 0:
                    cov[d] = True
    return pick, cov


@nb.njit(cache=True)
def inside(hl, a, b):
    d0 = b[0] - a[0]
    d1 = b[1] - a[1]
    d2 = b[2] - a[2]
    L = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2)
    n = int(L * 1.4) + 1
    out = 0
    for i in range(1, n):
        t = i / n
        if not hl[int(round(a[0] + d0 * t)), int(round(a[1] + d1 * t)), int(round(a[2] + d2 * t))]:
            out += 1
    return out / 1.4


@nb.njit(cache=True)
def cost(hl, a, b):
    d = math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)
    return d + (7.0 * inside(hl, a, b) if d < 60 else 7.0 * d * 0.6)


@nb.njit(cache=True)
def tour(hl, P, start):
    n = len(P)
    used = np.zeros(n, np.bool_)
    T = np.empty(n, np.int64)
    c = start
    for i in range(n):
        T[i] = c
        used[c] = True
        best = 1e18
        bj = -1
        for j in range(n):
            if used[j]:
                continue
            d = (P[c, 0] - P[j, 0]) ** 2 + (P[c, 1] - P[j, 1]) ** 2 + (P[c, 2] - P[j, 2]) ** 2
            if d < best * best:
                e = cost(hl, P[c], P[j])
                if e < best:
                    best = e
                    bj = j
        c = bj
    return T


@nb.njit(cache=True)
def improve(hl, P, T, passes):
    n = len(T)
    pos = np.empty(n, np.int64)
    K = 22
    nbr = np.empty((n, K), np.int64)
    for i in range(n):
        d = ((P - P[i]) ** 2).sum(1)
        d[i] = 1e18
        nbr[i] = np.argsort(d)[:K]
    for ps in range(passes):
        ch = 0
        for i in range(n):
            pos[T[i]] = i
        for i in range(1, n - 2):
            a = T[i - 1]
            b = T[i]
            cab = cost(hl, P[a], P[b])
            for q in range(K):
                c = nbr[a, q]
                j = pos[c]  # 2-opt: join a-c
                if j > i and j < n - 1:
                    d = T[j + 1]
                    g = cab + cost(hl, P[c], P[d]) - cost(hl, P[a], P[c]) - cost(hl, P[b], P[d])
                    if g > 1e-6:
                        lo = i
                        hi = j
                        while lo < hi:
                            x = T[lo]
                            T[lo] = T[hi]
                            T[hi] = x
                            lo += 1
                            hi -= 1
                        for z in range(i, j + 1):
                            pos[T[z]] = z
                        ch += 1
                        b = T[i]
                        cab = cost(hl, P[a], P[b])
        # move single points
        for i in range(1, n - 1):
            a, b, c = T[i - 1], T[i], T[i + 1]
            save = cost(hl, P[a], P[b]) + cost(hl, P[b], P[c]) - cost(hl, P[a], P[c])
            if save < 1e-6:
                continue
            for q in range(K):
                e = nbr[b, q]
                j = pos[e]
                if j < 1 or j >= n - 1 or abs(j - i) <= 1:
                    continue
                f = T[j + 1]
                g = save - (cost(hl, P[e], P[b]) + cost(hl, P[b], P[f]) - cost(hl, P[e], P[f]))
                if g > 1e-6:
                    if j > i:
                        for z in range(i, j):
                            T[z] = T[z + 1]
                        T[j] = b
                    else:
                        for z in range(i, j + 1, -1):
                            T[z] = T[z - 1]
                        T[j + 1] = b
                    for z in range(n):
                        pos[T[z]] = z
                    ch += 1
                    break
        if ch == 0:
            break
    return T


if __name__ == '__main__':
    hl, pix, Tm, g, z = W.hull()
    lab, n = nd.label(hl, np.ones((3, 3, 3)))
    sz = nd.sum(hl, lab, range(1, n + 1))
    keep = np.isin(lab, 1 + np.nonzero(sz > 150)[0])
    hl = hl & keep
    vx = np.argwhere(hl)
    items = np.empty((len(vx), 3), np.int64)
    off = 0
    tot = []
    for v in range(3):
        q = pix[v][vx[:, 0], vx[:, 1], vx[:, 2]]
        m = Tm[v]
        d = nd.distance_transform_edt(m) * W.PX
        f = max(int(round(CELL / W.PX)), 1)
        # cells: a finer band along the outline, coarser inside
        band = (d > 0.45) & (d < 2.0)
        ids = -np.ones(m.shape, np.int64)
        r, c = np.nonzero(m & ~band & (d >= 2.0))
        ids[r, c] = (r // f) * 10000 + c // f
        r, c = np.nonzero(band)
        fb = 2
        ids[r, c] = 10**9 + (r // fb) * 10000 + c // fb
        u, inv = np.unique(ids[ids >= 0], return_inverse=True)
        ids[ids >= 0] = inv
        items[:, v] = np.where(ids[q[:, 0], q[:, 1]] >= 0, ids[q[:, 0], q[:, 1]] + off, -1)
        off += len(u)
        tot.append(len(u))
    best = None
    for s in range(24):
        o = np.random.default_rng(s).permutation(len(vx))
        pk, cov = cover(items, off, o, 1.0)
        if best is None or len(pk) < len(best[0]):
            best = (pk, cov)
    pk, cov = best
    P = vx[np.array(pk)].astype(float)
    o = np.cumsum([0] + tot)
    print('cells', tot, 'covered', [round(float(cov[o[i] : o[i + 1]].mean()), 3) for i in range(3)], 'points', len(P))
    # corners no shared point can reach: use the point that strays least outside the other pictures, along outlines only
    miss = [np.zeros(m.shape, bool) for m in Tm]
    for v in range(3):
        q = pix[v][vx[:, 0], vx[:, 1], vx[:, 2]]
        c = np.zeros(Tm[v].shape, bool)
        c[q[:, 0], q[:, 1]] = 1
        c = nd.binary_dilation(c, iterations=2)
        d = nd.distance_transform_edt(Tm[v]) * W.PX
        miss[v] = (~c) & (d > 0.45) & (d < 1.9)
    out_ = [nd.distance_transform_edt(~m) * W.PX for m in Tm]
    X = [o_[pix[v][..., 0], pix[v][..., 1]] for v, o_ in enumerate(out_)]
    extra = []
    for v in range(3):
        a, b = [k for k in range(3) if k != v]
        r, c = np.nonzero(miss[v])
        if len(r) == 0:
            continue
        cell = (r // 3) * 10000 + c // 3
        near = -np.ones(Tm[v].shape, np.int64)
        near[r, c] = cell
        pv = near[pix[v][..., 0], pix[v][..., 1]]
        ii = np.argwhere(pv >= 0)
        co = (
            X[a][tuple(ii.T)]
            + X[b][tuple(ii.T)]
            + 1.2 * np.minimum(X[a][tuple(ii.T)], X[b][tuple(ii.T)])
            + 0.02 * np.hypot(ii[:, 0] - hl.shape[0] / 2, ii[:, 1] - hl.shape[1] / 2)
        )
        id_ = pv[tuple(ii.T)]
        o = np.lexsort((co, id_))
        f = np.r_[True, id_[o][1:] != id_[o][:-1]]
        sel = o[f]
        ok = co[sel] < STRAY
        extra.append(ii[sel][ok])
        print('view', v, 'outline cells added', int(ok.sum()), 'of', len(sel))
    extra = np.concatenate(extra).astype(float) if extra else np.zeros((0, 3))
    P = np.concatenate([P, extra])
    soft = np.zeros(hl.shape, bool)
    e = extra.astype(int)
    soft[e[:, 0], e[:, 1], e[:, 2]] = 1
    hl = hl | nd.binary_dilation(soft, iterations=2)
    st = int(np.argmin(P[:, 2] + 0.6 * np.hypot(P[:, 0] - hl.shape[0] / 2, P[:, 1] - hl.shape[1] / 2)))
    T = tour(hl, P, st)
    L = lambda T: sum(cost(hl, P[T[i]], P[T[i + 1]]) for i in range(len(T) - 1))
    a = L(T)
    T = improve(hl, P, T, 60)
    print('tour', round(a * W.VOX), '->', round(L(T) * W.VOX), 'mm')
    out = [P[T[0]]]
    br = 0
    strands = []
    for i in range(1, len(T)):
        a, b = P[T[i - 1]], P[T[i]]
        if inside(hl, a, b) > 1.5:
            tg = np.zeros(hl.shape, bool)
            tg[tuple(b.astype(int))] = 1
            r = W.route(hl, a.astype(int), tg)
            d = np.linalg.norm(a - b)
            if r is not None and len(r) < d * 2.6 + 12:
                out += [np.array(x, float) for x in r[3:-2:4]]
            else:
                br += 1
                strands.append(out)
                out = []
        out.append(b)
    strands.append(out)
    strands = [x for x in strands if len(x) >= 4]
    print('strands', len(strands), [len(x) for x in strands])
    np.save(
        (HERE + '/shadow/wire_raw.npy'),
        np.array([np.c_[np.array(x), np.zeros(len(x))] for x in strands] + [np.zeros((1, 4))], dtype=object),
        allow_pickle=True,
    )
