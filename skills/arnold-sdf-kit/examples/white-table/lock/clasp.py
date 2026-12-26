# The shape of one finished lock: two threads hooked round each other in the middle of the cloth, pulled tight against each other.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np
from thread_sim import *


def relax(D=0.375, n=121, it=60000):
    U = np.array(
        [
            (-0.66, 0.05, ZT + 0.20),
            (-0.36, 0.20, ZM + 0.45),
            (0, 0, ZM - 0.24),
            (0.36, -0.20, ZM + 0.45),
            (0.66, -0.05, ZT + 0.20),
        ]
    )
    L = np.array(
        [
            (-0.66, -0.05, ZB - 0.20),
            (-0.36, -0.20, ZM - 0.45),
            (0, 0, ZM + 0.24),
            (0.36, 0.20, ZM - 0.45),
            (0.66, 0.05, ZB - 0.20),
        ]
    )

    def dense(P):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        q = np.linspace(0, s[-1], n)
        return np.stack([np.interp(q, s, P[:, k]) for k in range(3)], 1)

    P, Q = dense(U), dense(L)
    for i in range(it):
        g = 0.02 if i < it * 0.7 else 0.006
        for X in (P, Q):
            X[1:-1] += g * (0.5 * (X[:-2] + X[2:]) - X[1:-1]) * 4
            m = 9
            X[m:-m] += g * 0.6 * (0.5 * (X[: -2 * m] + X[2 * m :]) - X[m:-m])
            X[:, 1] *= 0.9999
        touch(P, Q, D, 0.5)
        if i % 50 == 0:
            P[:] = even(P)
            Q[:] = even(Q)
    return P, Q


if __name__ == '__main__':
    P, Q = relax()
    f = np.linspace(0, 1, 8, endpoint=False)
    up = lambda A: np.concatenate([A[:-1] + (A[1:] - A[:-1]) * t for t in f])
    a, b = up(P), up(Q)
    print(
        'gap %.3f' % np.sqrt(((a[:, None] - b[None]) ** 2).sum(2)).min(),
        'orange low',
        P[P[:, 2].argmin()].round(3),
        'teal high',
        Q[Q[:, 2].argmax()].round(3),
    )
    np.savez((HERE + '/lock/clasp.npz'), U=P, L=Q)
    for z in (ZM + 0.42, ZM + 0.3):
        i = np.argmin(abs(P[:60, 2] - z))
        j = 60 + np.argmin(abs(P[60:, 2] - z))
        print('orange at height', round(z, 2), P[i].round(3), P[j].round(3))
    import matplotlib

    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fg, ax = plt.subplots(1, 3, figsize=(12, 4.6))
    for x, (u, v) in zip(ax, ((0, 2), (1, 2), (0, 1))):
        x.plot(Q[:, u], Q[:, v], c='teal', lw=30, alpha=0.6, solid_capstyle='butt')
        x.plot(P[:, u], P[:, v], c='orangered', lw=30, alpha=0.6, solid_capstyle='butt')
        x.set_aspect('equal')
        x.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig('/tmp/c.png', dpi=70)
