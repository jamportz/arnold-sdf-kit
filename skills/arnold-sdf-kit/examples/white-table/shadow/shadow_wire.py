# Bend one wire through the space that all three shadows share, until each shadow is filled in.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys, json

sys.argv = sys.argv[:1] + ['0', '0'] if len(sys.argv) < 3 else sys.argv

import numpy as np, cv2, shapes, shadow_hull as H, numba as nb, math
from scipy import ndimage as nd
import shadow_opt as O

q_, f_ = json.load(open((HERE + '/shadow/hull.json')))
S = O.sils(np.array(q_), f_)
A = [0, q_[0], q_[1]]
VOX = 0.8
R = 58.4
HH = 56
PX = 0.9


def hull():
    n = int(2 * R / VOX) + 1
    m = int(2 * HH / VOX) + 1
    g = (np.arange(n) - n // 2) * VOX
    z = (np.arange(m) - m // 2) * VOX
    X, Y, Z = np.meshgrid(g, g, z, indexing='ij')
    P = np.c_[X.ravel(), Y.ravel(), Z.ravel() + H.ZC]
    k = np.ones(len(P), bool)
    pix = []
    T = []
    for s, a in zip(S, A):
        q = H.cast(P, a)
        k &= s.at(q) > 0.5
        G, sh = s.grid(PX)
        t = (s.at(G) > 0.5).reshape(sh)
        ix = np.clip(np.floor((q[:, 0] - G[0, 0]) / PX + 0.5), 0, sh[1] - 1).astype(np.int64)
        iz = np.clip(np.floor((q[:, 1] - G[0, 1]) / PX + 0.5), 0, sh[0] - 1).astype(np.int64)
        pix.append(np.stack([iz, ix], 1).reshape(n, n, m, 2).astype(np.int32))
        T.append(t)
    return k.reshape(n, n, m), pix, T, g, z


def route(hl, a, targets):
    """shortest way through the shared space from a to any target voxel"""
    from collections import deque

    D = -np.ones(hl.shape, np.int32)
    q = deque([tuple(a)])
    D[tuple(a)] = 0
    prev = {}
    nbr = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)]
    while q:
        c = q.popleft()
        if targets[c]:
            P = [c]
            while c != tuple(a):
                c = prev[c]
                P.append(c)
            return P[::-1]
        for d in nbr:
            e = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if all(0 <= e[i] < hl.shape[i] for i in range(3)) and hl[e] and D[e] < 0:
                D[e] = D[c] + 1
                prev[e] = c
                q.append(e)
    return None


THR = 0.26
LMAX = 8200
