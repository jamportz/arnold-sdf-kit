# Shot 14: an egg cooks. Heat climbs from the pan through the white; wherever it passes the setting point the white turns opaque.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools
from oslib import *
from scipy import ndimage as nd

N = 520
HP = 0.262
DUR = 9.0
G_ = (np.arange(N) - N / 2 + 0.5) * HP
X, Y = np.meshgrid(G_, G_)
YC = np.array([-5.0, 4.0])
YR, YH = 17.2, 14.2
ZP = 0.0
ease = lambda u: (lambda u: u * u * u * (10 - 15 * u + 6 * u * u))(np.clip(u, 0, 1))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


import numba as nb


@nb.njit(cache=True)
def column(h, nt, A):
    """one column of white heated from below, second by second: temperature history of its hottest so far"""
    nz = 26
    dz = h / (nz - 1)
    n = int(1.0 / (0.30 * dz * dz / A)) + 1
    dt = 1.0 / n
    T = np.full(nz, 14.0)
    pk = T.copy()
    out = np.empty((nt, nz))
    out[0] = pk
    for k in range(1, nt):
        for _ in range(n):
            T[0] = 40.0 + 64.0 * (1 - math.exp(-(k - 1 + _ * dt) / 21.0))
            N_ = T.copy()  # the pan is still heating when the egg goes in
            for i in range(1, nz - 1):
                N_[i] = T[i] + A * dt / dz**2 * (T[i - 1] - 2 * T[i] + T[i + 1])
            N_[nz - 1] = T[nz - 1] + A * dt / dz**2 * (
                2 * (T[nz - 2] - T[nz - 1]) - 2 * dz * 0.0105 * (T[nz - 1] - 30)
            )
            T = N_
        pk = np.maximum(pk, T)
        out[k] = pk
    return out


@functools.lru_cache(None)
def table():
    """how high the set part has reached, for each depth and time"""
    H = np.r_[0.25, np.linspace(0.5, 12, 32)]
    nt = 301
    out = np.zeros((len(H), nt))
    top = np.zeros_like(out)
    for i, h in enumerate(H):
        P = column(float(h), nt, 0.142)
        z = np.linspace(0, h, P.shape[1])
        s = ss(60, 71, P)
        top[i] = s[:, -1]
        for k in range(nt):
            out[i, k] = np.interp(0.5, s[k][::-1], z[::-1]) if s[k, -1] < 0.5 else h
    return H, np.arange(nt), out, top


from scipy.interpolate import PchipInterpolator

_ck = PchipInterpolator(
    [0, 0.7, 1.8, 2.8, 3.8, 4.8, 5.8, 6.8, 7.8, 8.7, 9.2],
    [0, 0, 5.5, 12.0, 21.0, 36.0, 64.0, 112.0, 180.0, 262.0, 262.0],
)


def cook_time(sec):
    return float(_ck(min(max(sec, 0.0), 9.1)))


def spread(sec):
    u = np.clip((sec + 0.12) / 1.7, 0, 1)
    return 1 - (1 - u) ** 2.6


def wobble(sec):
    return math.exp(-sec / 1.0) * math.cos(2 * np.pi * 3.1 * sec + 0.6) + 0.10 * math.sin(sec * 9.0) * math.exp(
        -sec / 5
    )


EGG = 'shader egg_c(float brown=0, float veil=0, output color result=0){ point p=transform("object",P); float n=(float)noise("snoise",p*1.3)*.5+(float)noise("snoise",p*4.)*.3; color w=color(.93,.925,.89); color b1=color(.80,.50,.16), b2=color(.30,.115,.03); float b=clamp(brown*(1+.5*n),0,1); color c=mix(w,b1,smoothstep(.10,.50,b)); result=mix(c,b2,smoothstep(.52,1.,b)); }'
