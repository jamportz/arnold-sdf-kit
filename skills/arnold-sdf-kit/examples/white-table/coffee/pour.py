"""Milk poured into iced coffee. python pour.py CELL [folder] : z up from the inside floor of the glass, mm"""

import numpy as np, ctypes, sys, os, time, zlib, math

HERE = os.path.dirname(os.path.abspath(__file__))
fp = ctypes.POINTER(ctypes.c_float)
fl = ctypes.c_float
LEVEL = 88.0
FPS, DUR = 24, 10.0
SLOW = 3.4  # the film runs 3.4 times slower than life


def rin(z):
    return 28.6 + 2.6 * np.clip(z, 0, 120) / 110.0  # inside radius of the glass


def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return (
        np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1.0]])
        @ np.array([[cb, 0, sb], [0, 1.0, 0], [-sb, 0, cb]])
        @ np.array([[1.0, 0, 0], [0, ca, -sa], [0, sa, ca]])
    )


# ice: middle, half sizes, turn
ICE = [
    ((-12.5, 3.5, 79.5), (11.6, 11.2, 10.6), (0.22, -0.30, 0.35)),
    ((13.4, 2.5, 77.5), (11.2, 11.8, 11.0), (-0.28, 0.24, -0.42)),
    ((0.5, 16.0, 58.0), (11.4, 10.4, 11.2), (0.35, 0.42, 0.8)),
    ((-13.0, 6.0, 51.5), (10.6, 11.4, 11.0), (-0.45, 0.20, 0.15)),
    ((13.2, 3.5, 49.0), (11.4, 10.6, 10.8), (0.30, -0.42, 0.55)),
]


def dice(P):
    """distance to the nearest ice cube"""
    d = np.full(P.shape[:-1], 1e3)
    for c, h, r in ICE:
        q = np.abs((P - np.array(c)) @ rot(*r)) - (np.array(h) - 2.6)
        d = np.minimum(d, np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - 2.6)
    return d


def masks(h):
    n = int(64 / h), int(64 / h), int(LEVEL / h) + 4

    def m(f):
        s = h / f
        x = (np.arange(n[0] * f) + 0.5) * s - 32
        z = (np.arange(n[2] * f) + 0.5) * s
        Z, Y, X = np.meshgrid(z, x, x, indexing='ij')
        P = np.stack([X, Y, Z], -1).astype(np.float32)
        r = np.hypot(X, Y)
        o = np.zeros(Z.shape, np.uint8)
        o[Z > LEVEL] = 2
        o[(r > rin(Z))] = 1
        o[dice(P) < 0] = 1
        return np.ascontiguousarray(o)

    return n, m(1), m(2)


JX, JY, JR, JS = 1.5, -17.5, 1.9, 430.0  # where the stream goes in, how thick, how fast (mm/s)


def pouring(t):
    return 1.0 if 0.10 < t < 2.15 else 0.0


def run(h, out=None, frames=int(DUR * FPS) + 1):
    so = os.environ.get('MILKSO', HERE + '/milk.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(HERE + '/milk.c'):
        os.system(
            f'gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o {so} {HERE}/milk.c -lm || x86_64-conda-linux-gnu-gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o {so} {HERE}/milk.c -lm'
        )
    L = ctypes.CDLL(so)
    [setattr(getattr(L, k), 'restype', fp) for k in ('milk', 'uu', 'vv', 'ww')]
    n, S, F = masks(h)
    up = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte))
    L.init(*n, fl(h), up(S), up(F))
    N = n[0] * n[1] * n[2]
    t = 0.0
    t0 = time.time()
    k = 0
    print('cells', n, 'liquid', int((S == 0).sum()), flush=True)
    fr = 1 / FPS / SLOW
    C = np.ctypeslib.as_array(L.milk(), (n[2] * 2, n[1] * 2, n[0] * 2))
    it = 0
    for f in range(frames):
        if f:
            w = [np.abs(np.ctypeslib.as_array(getattr(L, q)(), (N,))).max() for q in ('uu', 'vv', 'ww')]
            vm = max(max(w), JS * pouring(t), 60.0)
            m = max(1, math.ceil(fr * vm / (2.6 * h)))
            for _ in range(m):
                wx = 0.55 * math.sin(8.3 * t) + 0.32 * math.sin(21.7 * t + 1) + 0.16 * math.sin(47 * t)
                wy = 0.45 * math.sin(9.9 * t + 2) + 0.26 * math.sin(26.1 * t)
                js = JS * (1 + 0.10 * math.sin(33 * t) + 0.07 * math.sin(71 * t + 1))
                it = L.step(
                    fl(fr / m),
                    fl(170.0),
                    fl(1.1),
                    fl((JX + wx + 32) / h),
                    fl((JY + wy + 32) / h),
                    fl(JR * (1 + 0.10 * math.sin(39 * t)) / h),
                    fl(js),
                    fl(pouring(t)),
                    k,
                )
                t += fr / m
                k += 1
                C = np.ctypeslib.as_array(L.milk(), (n[2] * 2, n[1] * 2, n[0] * 2))
        if f % 12 == 0:
            print(
                f,
                't %.2f s' % t,
                'milk %.0f mm3' % (C.sum() * (h / 2) ** 3),
                'steps',
                k,
                'turns',
                it,
                '| %.0f s' % (time.time() - t0),
                flush=True,
            )
        if out:
            out(f, C, h, n)


def store(dst):
    os.makedirs(dst, exist_ok=True)

    def out(f, C, h, n):
        q = np.clip(np.round(np.sqrt(np.clip(C, 0, 1)) * 255), 0, 255).astype(np.uint8)
        open(f'{dst}/{f:04d}.m', 'wb').write(
            np.array(q.shape, np.int32).tobytes() + np.float32(h / 2).tobytes() + zlib.compress(q.tobytes(), 4)
        )

    return out


def load(p):
    b = open(p, 'rb').read()
    n = np.frombuffer(b, np.int32, 3)
    return (np.frombuffer(zlib.decompress(b[16:]), np.uint8).reshape(n).astype(np.float32) / 255) ** 2, float(
        np.frombuffer(b, np.float32, 1, 12)[0]
    )


if __name__ == '__main__':
    h = float(sys.argv[1])
    if len(sys.argv) > 2:
        run(h, store(sys.argv[2]))
        sys.exit()
    import cv2

    I = []

    def pic(f, C, h, n):
        if f % 24 == 12:  # light soaks through from the front
            a = np.zeros((n[2] * 2, n[0] * 2), np.float32)
            T = np.ones_like(a)
            for j in range(n[1] * 2):
                d = 1 - np.exp(-C[:, j] * h * 1.2)
                a += T * d * np.exp(-j * h / 2 / 22.0)
                T *= 1 - d
            I.append(cv2.resize(a[::-1], (480, int(480 * n[2] / n[0])), interpolation=cv2.INTER_CUBIC))

    run(h, pic)
    cv2.imwrite(
        '/tmp/mk.jpg',
        (np.clip(np.vstack([np.hstack(I[:5]), np.hstack(I[5:10])]), 0, 1) ** 0.6 * 255).astype(np.uint8),
        [1, 90],
    )
