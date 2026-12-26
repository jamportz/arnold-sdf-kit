# Which points in space fall inside all three shadows at once?
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
import numpy as np, cv2, shapes, math, json

STEP = 42.0
LAMP = np.array([-math.sin(math.radians(STEP)) * 950, -math.cos(math.radians(STEP)) * 950, 62.0])
ZC = 62.0
CARD = 150.0


def cast(P, ang):
    """where points of the sculpture, turned by ang degrees, throw their shadow on the card: (across, up) in mm"""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    x = P[:, 0] * c - P[:, 1] * s
    y = P[:, 0] * s + P[:, 1] * c
    k = (CARD - LAMP[1]) / (y - LAMP[1])
    return np.c_[LAMP[0] + (x - LAMP[0]) * k, LAMP[2] + (P[:, 2] - LAMP[2]) * k]


C0 = cast(np.array([[0, 0, ZC]]), 0)[0]
import numba as nb


@nb.njit(cache=True, fastmath=True)
def bil(im, u, v):
    H, W = im.shape
    o = np.zeros(len(u), np.float32)
    for i in range(len(u)):
        x = u[i]
        y = v[i]
        if x >= 0 and y >= 0 and x < W - 1 and y < H - 1:
            a = int(x)
            b = int(y)
            f = x - a
            g = y - b
            o[i] = (im[b, a] * (1 - f) + im[b, a + 1] * f) * (1 - g) + (
                im[b + 1, a] * (1 - f) + im[b + 1, a + 1] * f
            ) * g
    return o


class Sil:
    def __init__(s, im, h, w=None, dx=0.0, dz=0.0):
        s.im = im.astype(np.float32) / 255
        s.h = h
        s.px = h / (im.shape[0] / 1.16) * 1.0
        s.pxx = s.px * (1 if w is None else w)
        s.dx = dx
        s.dz = dz

    def at(s, q):  # card position to picture value
        H, W = s.im.shape
        u = (q[:, 0] - C0[0] - s.dx) / s.pxx + W / 2
        v = H / 2 - (q[:, 1] - C0[1] - s.dz) / s.px
        return bil(s.im, u, v)

    def grid(s, step=1.0):
        H, W = s.im.shape
        x = np.arange(-W / 2 * s.pxx, W / 2 * s.pxx, step)
        z = np.arange(-H / 2 * s.px, H / 2 * s.px, step)
        X, Z = np.meshgrid(x, z)
        return np.c_[X.ravel() + C0[0] + s.dx, Z.ravel() + C0[1] + s.dz], X.shape


def cover(sils, angs, vox=1.3, R=56, H=52, full=False, step=1.6):
    g = np.arange(-R, R + 0.1, vox)
    z = np.arange(-H, H + 0.1, vox)
    X, Y, Z = np.meshgrid(g, g, z, indexing='ij')
    P = np.c_[X.ravel(), Y.ravel(), Z.ravel() + ZC]
    P = P[X.ravel() ** 2 + Y.ravel() ** 2 < R * R]
    m = np.ones(len(P), bool)
    for s, a in zip(sils, angs):
        i = np.nonzero(m)[0]
        m[i] = s.at(cast(P[i], a)) > 0.5
    P = P[m]
    out = []
    for s, a in zip(sils, angs):
        G, sh = s.grid(step)
        t = (s.at(G) > 0.5).reshape(sh)
        q = cast(P, a)
        ix = np.floor((q[:, 0] - G[0, 0]) / step + 0.5).astype(int)
        iz = np.floor((q[:, 1] - G[0, 1]) / step + 0.5).astype(int)
        c = np.zeros(sh, np.uint8)
        ok = (ix >= 0) & (iz >= 0) & (ix < sh[1]) & (iz < sh[0])
        c[iz[ok], ix[ok]] = 1
        out.append((c & t).sum() / t.sum())
    return (out, P) if full else out
