# Round the bends, stop the wire passing through itself, and measure the three shadows it really throws.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
import numpy as np, cv2, shadow_wire as W, shadow_hull as H
from scipy.spatial import cKDTree

RW = 0.42


def chaikin(P, n=3):
    for _ in range(n):
        Q = np.empty((2 * len(P), 3))
        Q[0::2] = np.r_[P[:1], 0.76 * P[:-1] + 0.24 * P[1:]]
        Q[1::2] = np.r_[0.24 * P[:-1] + 0.76 * P[1:], P[-1:]]
        P = Q
    return P


def resample(P, ds):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    k = np.r_[True, np.diff(s) > 1e-9]
    s, P = s[k], P[k]
    n = int(s[-1] / ds)
    u = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(u, s, P[:, i]) for i in range(3)], 1)


def shadow(P, r, k, px=0.4):
    """area of the card in shade at view k, from the wire itself"""
    G, sh = W.S[k].grid(px)
    im = np.zeros(sh, np.uint8)
    for p in P:
        q = H.cast(p, W.A[k])
        c = np.c_[(q[:, 0] - G[0, 0]) / px, (q[:, 1] - G[0, 1]) / px]
        cv2.polylines(
            im, [np.round(c * 16).astype(np.int32)], False, 255, int(round(2 * r * 1.17 / px)), cv2.LINE_8, 4
        )
    return im > 0, (W.S[k].at(G) > 0.5).reshape(sh)


if __name__ == '__main__':
    raw = np.load((HERE + '/shadow/wire_raw.npy'), allow_pickle=True)
    off = np.array([int(2 * W.R / W.VOX) + 1, int(2 * W.R / W.VOX) + 1, int(2 * W.HH / W.VOX) + 1]) // 2
    ps = [np.array(list(w), float)[:, :3] for w in raw if len(w) > 3]
    ps = [resample(chaikin((p - off) * W.VOX + np.array([0, 0, H.ZC]), 3), 0.6) for p in ps]
    P = np.concatenate(ps)
    sid = np.concatenate([np.full(len(p), i) for i, p in enumerate(ps)])
    P0 = P.copy()
    n = len(P)
    join = np.r_[sid[1:] == sid[:-1], False]
    mid = np.r_[False, join[:-1]] & join
    for it in range(90):
        t = cKDTree(P)
        pr = t.query_pairs(2 * RW * 1.04, output_type='ndarray')
        pr = pr[(np.abs(pr[:, 0] - pr[:, 1]) > 4) | (sid[pr[:, 0]] != sid[pr[:, 1]])]
        if len(pr) == 0:
            break
        d = P[pr[:, 0]] - P[pr[:, 1]]
        L = np.linalg.norm(d, axis=1) + 1e-9
        w = (2 * RW * 1.06 - L) / 2
        dd = d / L[:, None] * w[:, None] * 0.9
        mv = np.zeros_like(P)
        ct = np.zeros(n)
        np.add.at(mv, pr[:, 0], dd)
        np.add.at(mv, pr[:, 1], -dd)
        np.add.at(ct, pr[:, 0], 1)
        np.add.at(ct, pr[:, 1], 1)
        P += mv / np.maximum(ct, 1)[:, None] * 1.0
        lap = np.zeros_like(P)
        lap[1:-1] = (P[:-2] + P[2:]) / 2 - P[1:-1]
        lap[~mid] = 0
        P += 0.35 * lap
        e = P - P0
        l = np.linalg.norm(e, axis=1, keepdims=True)
        P = P0 + e * np.minimum(1, 1.3 / np.maximum(l, 1e-9))
        if it % 20 == 0:
            print(it, len(pr), end=' | ')
    ps = [resample(P[sid == i], 0.6) for i in range(sid.max() + 1)]
    np.save((HERE + '/shadow/wire.npy'), np.array(ps + [np.zeros((1, 3))], dtype=object), allow_pickle=True)
    print(
        '\nlength',
        round(sum(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() for p in ps) / 1000, 2),
        'm in',
        len(ps),
        'strands',
    )
    r = []
    for k in range(3):
        s, t = shadow(ps, RW, k)
        c = cv2.morphologyEx(s.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7)))
        print('view', k, 'filled', round((s & t).sum() / t.sum(), 3), 'spill', round((s & ~t).sum() / t.sum(), 3))
        im = np.full(t.shape, 255, np.uint8)
        im[t] = 225
        im[s] = 30
        r.append(np.pad(im[::-1], ((0, max(0, 300 - im.shape[0])), (0, 12)), constant_values=255)[:320])
    h = max(x.shape[0] for x in r)
    cv2.imwrite('/tmp/w26.png', np.hstack([np.pad(x, ((0, h - x.shape[0]), (0, 0)), constant_values=255) for x in r]))
