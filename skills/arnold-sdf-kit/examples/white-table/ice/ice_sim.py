# Runs the melt and the puddle, and turns both into surfaces frame by frame.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys, os, subprocess
from core import *
from scipy import ndimage as nd

D = HERE + '/ice/'
H = 0.32
NP = 460
HP = 0.38


def melt(frames, tend=100.0, h=H):
    os.makedirs(D + 'f', exist_ok=True)
    subprocess.run(
        [D + 'melt', str(h), str(frames), D + 'f/c', str(tend), '0.0', '3.2', '3.0'],
        check=True,
        stderr=subprocess.DEVNULL,
    )
    return np.loadtxt(D + 'f/c')


def field(i):
    f = open(D + f'f/c_{i:04d}.f16', 'rb')
    nx, ny, nz, _ = np.fromfile(f, np.int32, 4)
    h, s = np.fromfile(f, np.float32, 2)
    a = np.fromfile(f, np.int16).reshape(nz, ny, nx).astype(np.float32) * (6 * h) / 32000
    return a, h


def puddle(frames, log, ang=1.12, rough=0.30):
    v = []
    f = open(D + 'f/foot.bin', 'wb')
    g = (np.arange(NP) - NP // 2) * HP
    X, Y = np.meshgrid(g, g)
    for i in range(frames):
        a, h = field(i)
        k = min(int(1.0 / h), a.shape[0] - 1)
        s = np.minimum(a[1], a[k])
        n = a.shape[1]
        q = nd.map_coordinates(s, [Y / h + n / 2 - 0.5, X / h + n / 2 - 0.5], order=1, cval=6 * h)
        b = q >= 5.7 * h
        if (q < 0).any():
            d = nd.distance_transform_edt(q > 0) * HP
            q = np.where(b, np.maximum(d - 0.2, 5.7 * h), q)
        else:
            q = np.full_like(q, 50.0)
        q.astype(np.float32).tofile(f)
        v.append(30.0 + (1 - log[i, 2]) * float(log[0, 4]) * 0.917)
    np.full((NP, NP), 50.0, np.float32).tofile(f)
    v.append(v[-1])  # and once more with the ice lifted out
    f.close()
    np.savetxt(D + 'f/vol', v)
    subprocess.run(
        [
            D + 'puddle',
            D + 'f/foot.bin',
            D + 'f/vol',
            D + 'f/pud.bin',
            str(NP),
            str(HP),
            str(frames + 1),
            str(ang),
            str(rough),
        ],
        check=True,
    )


def pud(i):
    f = open(D + 'f/pud.bin', 'rb')
    f.seek(i * NP * NP * 8)
    a = np.fromfile(f, np.float32, NP * NP * 2).reshape(2, NP, NP)
    return a[0], a[1]


if __name__ == '__main__':
    n = int(sys.argv[1])
    L = melt(n, tend=float(sys.argv[2]) if len(sys.argv) > 2 else 100.0)
    a, h = field(0)
    V0 = float((np.clip(0.5 - a / h, 0, 1)).sum() * h**3)
    L = np.c_[L, np.full(len(L), V0)]
    np.savetxt(D + 'f/log', L)
    print('ice', round(V0), 'mm3, left at the end', L[-1, 2])
    puddle(n, L)
