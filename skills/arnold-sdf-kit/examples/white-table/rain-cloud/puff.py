"""the little cloud, frame by frame"""

import numpy as np, ctypes, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
fp = ctypes.POINTER(ctypes.c_float)
fl = ctypes.c_float
BASE = 170.0


def lib():
    so = os.environ.get('CLOUDSO', HERE + '/cloud.so')
    src = HERE + '/cloud.c'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        t = so + '.%d' % os.getpid()
        f = '-O3 -march=native -ffast-math -fopenmp -shared -fPIC'
        os.system(f'(gcc {f} -o {t} {src} -lm || x86_64-conda-linux-gnu-gcc {f} -o {t} {src} -lm) 2>/dev/null')
        os.replace(t, so)
    return ctypes.CDLL(so)


def balls(sec):
    rg = np.random.default_rng(12)
    L = []
    for x, y, z, r in (
        (-34, 2, 16, 23),
        (-8, -4, 24, 31),
        (24, 3, 20, 27),
        (48, -2, 12, 17),
        (-55, -3, 10, 15),
        (6, 12, 38, 22),
        (-20, 8, 36, 18),
        (33, 8, 34, 15),
    ):
        L.append((x, y, z, r, 0))
    for k in range(46):
        b = L[rg.integers(8)]
        a = rg.uniform(0, 2 * np.pi)
        e = rg.uniform(-0.1, 1.35)
        r = b[3] * rg.uniform(0.28, 0.52)
        q = b[3] * 0.86
        L.append(
            (
                b[0] + q * math.cos(a) * math.cos(e),
                b[1] + q * math.sin(a) * math.cos(e) * 0.9,
                b[2] + q * math.sin(e),
                r,
                rg.uniform(0, 6.28),
            )
        )
    return np.array(
        [
            (x, y, z + BASE + 1.1 * math.sin(0.8 * sec + p), r * (1 + 0.05 * math.sin(0.9 * sec + p * 2) * (p > 0)))
            for x, y, z, r, p in L
        ],
        np.float32,
    )


def grid(sec, h=0.8):
    B = np.ascontiguousarray(balls(sec))
    n = (int(196 / h), int(128 / h), int(118 / h))
    o = (-94.0, -62.0, BASE - 10.0)
    D = np.zeros(n[::-1], np.float32)
    lib().cloud(
        B.ctypes.data_as(fp),
        len(B),
        D.ctypes.data_as(fp),
        *n,
        fl(h),
        *[fl(q) for q in o],
        fl(0.55 * sec),
        fl(2.6 * sec),
        fl(BASE),
    )
    return D, h, o


if __name__ == '__main__':
    import cv2, time

    I = []
    for s in (0.0, 3.0, 6.0, 9.0):
        t = time.time()
        D, h, o = grid(s, 1.0)
        print(D.shape, round(time.time() - t, 1), D.mean())
        T = np.ones(D.shape[::2])
        L = np.zeros_like(T)
        lit = np.exp(-np.cumsum(D[::-1], 0)[::-1] * h * 0.10) * 0.75 + 0.25
        for j in range(D.shape[1]):
            a = 1 - np.exp(-D[:, j] * h * 0.5)
            L += T * a * lit[:, j]
            T *= 1 - a
        I.append(cv2.resize((L + T * 0.22)[::-1], (760, int(760 * D.shape[0] / D.shape[2]))))
    cv2.imwrite(
        '/tmp/cloud.png',
        (np.clip(np.vstack([np.hstack(I[:2]), np.hstack(I[2:])]), 0, 1) ** 0.8 * 255).astype(np.uint8),
    )
