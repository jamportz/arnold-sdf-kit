# The word as pen strokes: hand-placed points in letter space (x-height 1), smoothed, slanted, and re-timed like a hand writes.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np
from scipy.interpolate import CubicSpline

A1 = [
    (-0.35, 0.42),
    (-0.22, 0.12),
    (0.02, 0.0),
    (0.32, 0.32),
    (0.72, 1.15),
    (1.10, 1.95),
    (1.30, 2.22),
    (1.36, 2.02),
    (1.30, 1.30),
    (1.30, 0.55),
    (1.42, 0.10),
    (1.66, 0.02),
    (1.95, 0.35),
]
r = [(2.16, 0.86), (2.24, 1.10), (2.36, 0.98), (2.62, 0.94), (2.66, 0.70), (2.60, 0.28), (2.70, 0.03), (2.92, 0.12)]
n = [
    (3.10, 0.55),
    (3.24, 0.97),
    (3.33, 0.85),
    (3.29, 0.40),
    (3.27, 0.03),
    (3.36, 0.42),
    (3.60, 0.86),
    (3.84, 0.98),
    (3.95, 0.78),
    (3.90, 0.32),
    (4.00, 0.03),
    (4.22, 0.14),
]
o = [
    (4.46, 0.55),
    (4.74, 0.94),
    (4.98, 0.99),
    (4.70, 0.90),
    (4.50, 0.46),
    (4.66, 0.06),
    (4.98, 0.04),
    (5.22, 0.44),
    (5.14, 0.88),
    (4.98, 0.97),
    (5.08, 0.80),
    (5.40, 0.80),
]
l = [(5.66, 1.15), (5.92, 1.85), (5.98, 2.24), (5.84, 2.20), (5.72, 1.60), (5.70, 0.60), (5.80, 0.06), (6.04, 0.10)]
d = [
    (6.30, 0.50),
    (6.66, 0.92),
    (6.94, 0.98),
    (6.70, 0.92),
    (6.44, 0.50),
    (6.54, 0.06),
    (6.80, 0.06),
    (7.04, 0.50),
    (7.20, 1.30),
    (7.34, 2.26),
    (7.26, 1.60),
    (7.16, 0.60),
    (7.26, 0.05),
    (7.52, 0.10),
    (7.86, 0.44),
]
bar = [(0.30, 0.86), (0.62, 0.74), (1.02, 0.76), (1.52, 0.92), (1.70, 1.00)]
tail = [
    (7.60, -0.42),
    (6.2, -0.60),
    (4.2, -0.66),
    (2.2, -0.60),
    (0.9, -0.46),
    (0.55, -0.60),
    (1.1, -0.82),
    (2.6, -0.92),
    (4.6, -0.90),
    (6.2, -0.80),
]
STROKES = [A1 + r + n + o + l + d, bar, tail]


def smooth(P, n=1600):
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** 0.62)]
    c = CubicSpline(s, P, bc_type='natural')
    return c(np.linspace(0, s[-1], n))


def resample(p, ds):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    m = max(int(s[-1] / ds), 2)
    q = np.linspace(0, s[-1], m + 1)
    return np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]


def strokes(xh=9.0, slant=17.0, centre=(0, 0)):
    out = []
    for P in STROKES:
        q = resample(smooth(P), 0.01)
        q = np.c_[q[:, 0] + np.tan(np.radians(slant)) * q[:, 1], q[:, 1]] * xh
        out.append(q)
    a = np.concatenate(out)
    c = (a.min(0) + a.max(0)) / 2
    return [q - c + np.asarray(centre) for q in out]


def timed(xh=9.0, centre=(0, 0), n=7200, first=0.045, last=0.055, **k):
    """pen position and pen-down flag for n equal steps of the camshaft; speed follows the two-thirds power law of handwriting"""
    st = strokes(xh, centre=centre, **k)
    seg = []
    for q in st:
        d = np.linalg.norm(np.diff(q, axis=0), axis=1)
        t = np.gradient(q, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        kap = np.linalg.norm(np.gradient(t, axis=0), axis=1) / np.r_[d, d[-1]]
        from scipy.ndimage import gaussian_filter1d as g

        v = g(np.clip((kap + 0.03 * 9 / xh) ** (-1 / 3.0), 0, 2.2), 25)
        w = np.ones(len(q))
        e = min(len(q) // 6, 60)
        w[:e] = np.linspace(0.45, 1, e)
        w[-e:] = np.linspace(1, 0.5, e)
        v = v * w
        seg.append(np.r_[0, np.cumsum(d / (0.5 * (v[1:] + v[:-1])))])
    hop = [0.55 * np.linalg.norm(st[i + 1][0] - st[i][-1]) ** 0.75 + 5.0 for i in range(len(st) - 1)]
    tot = sum(s[-1] for s in seg) + sum(hop)
    u = (1 - first - last) / tot
    t = np.linspace(0, 1, n, endpoint=False)
    P = np.zeros((n, 2))
    D = np.zeros(n)
    S = -np.ones(n, int)
    a = first
    ks = [(0.0, st[0][0])]
    for i, (q, s) in enumerate(zip(st, seg)):
        b = a + s[-1] * u
        m = (t >= a) & (t < b)
        x = (t[m] - a) / u
        P[m] = np.c_[np.interp(x, s, q[:, 0]), np.interp(x, s, q[:, 1])]
        D[m] = 1
        S[m] = i
        e = b + (hop[i] * u if i < len(hop) else 1 - b + first)
        nx = st[(i + 1) % len(st)][0]
        m = (t >= b) & (t < e)
        x = (t[m] - b) / (e - b)
        w = x * x * x * (10 - 15 * x + 6 * x * x)
        P[m] = q[-1] + (nx - q[-1]) * w[:, None]
        if i == len(st) - 1:
            m = t < first
            x = (t[m] + 1 - b) / (e - b)
            w = x * x * x * (10 - 15 * x + 6 * x * x)
            P[m] = q[-1] + (nx - q[-1]) * w[:, None]
        a = e
    return t, P, D, S, st
