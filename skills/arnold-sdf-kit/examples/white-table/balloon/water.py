"""The water of a burst balloon. python water.py CELL [frames] : runs the fall and saves the distance field and speeds of every film frame"""

from scipy.ndimage import uniform_filter
import numpy as np, ctypes, sys, os, time, zlib, math

HERE = os.path.dirname(os.path.abspath(__file__))
fp = ctypes.POINTER(ctypes.c_float)
ip = lambda a: a.ctypes.data_as(fp)
fl = ctypes.c_float
G = 9810.0
SIG = 72.0
DUR, FPS = 10.0, 24


def lib():
    so = os.environ.get('FLIPSO', HERE + '/flip.so')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(HERE + '/flip.c'):
        os.system(f"gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -o {so} {HERE}/flip.c -lm")
    L = ctypes.CDLL(so)
    L.step.restype = ctypes.c_int
    return L


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def profile(b=48.0, lc2=5709.0):
    """outline of a heavy water balloon standing on a table: the rubber pulls evenly, the pressure grows with depth. (r,z) from the top down to where it meets the table"""
    r, z, th = 1e-6, 0.0, 0.0
    ds = 0.05
    P = [(0.0, 0.0)]
    while th < math.pi * 0.999 and len(P) < 9000:
        k = 2 / b + z / lc2 - (math.sin(th) / r if r > 1e-3 else 1 / b)
        r += math.cos(th) * ds
        z += math.sin(th) * ds
        th += k * ds
        P.append((r, z))
    P = np.array(P)
    P[:, 1] = P[-1, 1] - P[:, 1]
    return P  # z up, table at 0


BASE = profile()
POLE = float(BASE[0, 1])
NR, NH = 3.5, 13.5  # the round part alone, how high it stands, and the neck: how wide at the knot and how tall


def necked():
    """the round part drawn up into a neck that ends at the knot"""
    r, z = BASE[:, 0], BASE[:, 1]
    up = np.arange(len(r)) < np.argmax(r)
    k = ~up | (r > NR)
    z = z + np.where(up, NH * np.exp(-((np.maximum(r - NR, 0) / 3.6) ** 1.15)), 0.0)
    top = float(z[k][0])
    q = np.linspace(0, NR, 14)[:-1]
    return np.concatenate(
        [np.stack([q + 1e-6, np.full(13, top) + 0.25 * (1 - (q / NR) ** 2)], 1), np.stack([r[k], z[k]], 1)]
    )


PROF = necked()
TOP = float(PROF[0, 1])
LEVEL = TOP - 0.6  # filled right up into the neck


def when(sec):
    """milliseconds since the pin went in, for a moment of the film"""
    q = np.linspace(0, max(sec, 1e-6), 800)
    v = 2.3 * ss(0.95, 1.05, q) * (1 - ss(2.9, 3.8, q)) + 25.0 * ss(2.9, 5.0, q)
    return float(np.trapezoid(v, q))


def seed(h, rg):
    """two by two by two points to a cell, inside the outline"""
    s = h / 2
    R = PROF[:, 0].max() + h
    a = np.arange(-R, R, s) + s / 2
    zz = np.arange(0, LEVEL, s) + s / 2
    o = np.argsort(PROF[:, 1])
    out = []
    for z in zz:
        r = np.interp(z, PROF[o, 1], PROF[o, 0])
        X, Y = np.meshgrid(a, a)
        m = X * X + Y * Y < (r - 0.1 * h) ** 2
        out.append(np.stack([X[m], Y[m], np.full(m.sum(), z)], 1))
    P = np.concatenate(out).astype(np.float32)
    P += rg.uniform(-0.24, 0.24, P.shape).astype(np.float32) * s
    P[:, 2] = np.maximum(P[:, 2], 0.02 * h)
    return P


def push(P, rg):
    """the skin drags the outermost water with it as it flies off, away from the pin (which comes from +x)"""
    zz = np.linspace(0, TOP, 900)
    o = np.argsort(PROF[:, 1])
    rr = np.interp(zz, PROF[o, 1], PROF[o, 0])
    gg = np.clip(np.gradient(rr, zz), -6, 6)
    r = np.hypot(P[:, 0], P[:, 1])
    R = np.interp(P[:, 2], zz, rr)
    g = np.interp(P[:, 2], zz, gg)
    dep = (R - r) / np.sqrt(1 + g * g)
    n = np.stack([P[:, 0] / np.maximum(r, 1e-3), P[:, 1] / np.maximum(r, 1e-3), -g], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    d = np.array([-1.0, 0, 0.12])
    t = d - n * (n @ d)[:, None]
    w = np.exp(-np.maximum(dep, 0) / 1.3) * (P[:, 2] > 2.0)
    return (t * (w * 420.0)[:, None] * (1 + 0.6 * rg.normal(size=len(P)))[:, None]).astype(np.float32)


def run(h, frames=None, out=None, half=(168.0, 150.0, 96.0), ppsub=2.2):
    L = lib()
    rg = np.random.default_rng(1)
    n = [
        int(math.ceil(2 * half[0] / h / 8) * 8),
        int(math.ceil(2 * half[1] / h / 8) * 8),
        int(math.ceil(half[2] / h / 8) * 8),
    ]
    o = (-n[0] * h / 2, -n[1] * h / 2, 0.0)
    L.init(*n, fl(h), fl(o[0]), fl(o[1]), fl(o[2]))
    P = np.ascontiguousarray(seed(h, rg))
    Q = np.ascontiguousarray(push(P, rg))
    X0 = P.copy()
    m = len(P)
    F = range(int(DUR * FPS) + 1) if frames is None else frames
    info = (ctypes.c_double * 8)()
    T = 0.0
    t0 = time.time()
    keep = []
    vm = 500.0
    N = n[0] * n[1] * n[2]
    print('cells', n, 'points', m, flush=True)
    for f in F:
        goal = when(f / FPS) / 1000.0
        while T < goal - 1e-7:
            dt = min(
                goal - T, ppsub * h / max(vm, 300.0), 0.9 * math.sqrt(1.0 * h**3 / (4 * math.pi * SIG * 1000)) * 2.2
            )
            if goal - T < 1.5 * dt and goal - T > dt:
                dt = (goal - T) / 2
            it = L.step(
                ip(P),
                ip(Q),
                ip(X0),
                ctypes.c_long(m),
                fl(dt),
                fl(0.985),
                fl(-G),
                fl(SIG * 1000.0 * 1e0),
                fl(4.0),
                fl(0.62),
                2,
                info,
            )
            T += dt
            vm = max(info[1], 300.0)
        if f % 12 == 0:
            print(
                f,
                't %.1f ms' % (T * 1e3),
                'fastest %.2f m/s' % (vm / 1e3),
                'spread %.0f mm' % np.percentile(np.hypot(P[:, 0], P[:, 1]), 99.5),
                'top %.0f mm' % np.percentile(P[:, 2], 99.9),
                'loose',
                int(info[5]),
                'left over %.1e' % info[0],
                '| %.1f s' % (time.time() - t0),
                flush=True,
            )
        if out:
            out(f, L, P, Q, X0, n, h, o)
        if f % 4 == 0:  # what has left the stage is dropped
            k = (
                (np.abs(P[:, 0]) < half[0] - 4 * h)
                & (np.abs(P[:, 1]) < half[1] - 4 * h)
                & (P[:, 2] < half[2] - 3 * h)
            )
            if not k.all():
                P, Q, X0 = [np.ascontiguousarray(a[k]) for a in (P, Q, X0)]
                m = len(P)
    return P, Q


def store(dst):
    '''distance (one byte a cell), speed near the surface and where that water started, on a grid twice as coarse, and the drops flying on their own'''
    os.makedirs(dst, exist_ok=True)

    def out(f, L, P, Q, X0, n, h, o):
        N = n[0] * n[1] * n[2]
        phi = np.zeros(N, np.float32)
        L.getphi(ip(phi))
        phi = phi.reshape(n[2], n[1], n[0])
        top = min(int(np.nonzero((phi < 1.5).any(axis=(1, 2)))[0].max()) + 4, n[2]) if (phi < 1.5).any() else 4
        a = np.clip(np.round(phi[:top] * 70) + 128, 0, 255).astype(np.uint8)
        c = 2 * h
        g = ((P - np.array(o, np.float32)) / c).astype(np.int32)
        sh = (n[2] // 2, n[1] // 2, n[0] // 2)
        g = np.clip(g, 0, np.array(sh[::-1]) - 1)
        id_ = (g[:, 2] * sh[1] + g[:, 1]) * sh[0 + 2] + g[:, 0]
        w = np.bincount(id_, minlength=sh[0] * sh[1] * sh[2]).astype(np.float32)
        F = []
        for A, sc in ((Q, 0.004), (X0, 200.0)):
            for d in range(3):
                q = np.bincount(id_, A[:, d], minlength=len(w)) / np.maximum(w, 1)
                F.append(np.clip(np.round(q * (4.0 if A is Q else 200.0)), -32767, 32767).astype(np.int16))
        # drops: points far outside the surface
        k = ((P - np.array(o, np.float32)) / h).astype(np.int32)
        k = np.clip(k, 0, np.array(n) - 1)
        c_ = (
            np.bincount((k[:, 2].astype(np.int64) * n[1] + k[:, 1]) * n[0] + k[:, 0], minlength=N)
            .reshape(n[2], n[1], n[0])
            .astype(np.float32)
        )
        nb = uniform_filter(c_, 3, mode='constant') * 27
        lone = (nb[k[:, 2], k[:, 1], k[:, 0]] < 8.5) & (phi[k[:, 2], k[:, 1], k[:, 0]] > -0.35)
        D = np.concatenate([P[lone], Q[lone]], 1).astype(np.float32)
        open(f'{dst}/{f:04d}.w', 'wb').write(
            np.array([n[0], n[1], top, sh[0], sh[1], sh[2], len(D)], np.int32).tobytes()
            + np.array([h, *o], np.float32).tobytes()
            + b''.join(
                np.int64(len(z)).tobytes() + z
                for z in [
                    zlib.compress(a.tobytes(), 4),
                    zlib.compress(np.stack(F).tobytes(), 4),
                    zlib.compress(D.tobytes(), 4),
                ]
            )
        )

    return out


def load(path):
    b = open(path, 'rb').read()
    n = np.frombuffer(b, np.int32, 7)
    h, *o = np.frombuffer(b, np.float32, 4, 28)
    p = 44
    Z = []
    for _ in range(3):
        k = int(np.frombuffer(b, np.int64, 1, p)[0])
        Z.append(zlib.decompress(b[p + 8 : p + 8 + k]))
        p += 8 + k
    phi = (np.frombuffer(Z[0], np.uint8).reshape(n[2], n[1], n[0]).astype(np.float32) - 128) / 70
    F = np.frombuffer(Z[1], np.int16).reshape(6, n[3], n[4], n[5])
    D = np.frombuffer(Z[2], np.float32).reshape(-1, 6)
    return phi, F[:3] * 0.25, F[3:] / 200.0, D, float(h), np.array(o, float)


if __name__ == '__main__':
    h = float(sys.argv[1])
    import cv2

    S = []
    if len(sys.argv) > 2:
        run(h, out=store(sys.argv[2]))
        sys.exit()

    def pic(f, L, P, Q, X0, n, h, o):
        if f % 15 or f < 60:
            return
        phi = np.zeros(n[0] * n[1] * n[2], np.float32)
        L.getphi(ip(phi))
        phi = phi.reshape(n[2], n[1], n[0])
        m = phi < 0
        d = np.argmax(m, axis=1)
        hit = m.any(axis=1)
        g = phi[:, :, :]
        k, i = np.nonzero(hit)
        j = d[k, i]
        gx = g[k, j, np.minimum(i + 1, n[0] - 1)] - g[k, j, np.maximum(i - 1, 0)]
        gz = g[np.minimum(k + 1, n[2] - 1), j, i] - g[np.maximum(k - 1, 0), j, i]
        gy = g[k, np.minimum(j + 1, n[1] - 1), i] - g[k, np.maximum(j - 1, 0), i]
        q = np.sqrt(gx**2 + gy**2 + gz**2) + 1e-6
        im = np.full((n[2], n[0]), 0.08, np.float32)
        im[k, i] = 0.15 + 0.85 * np.clip((-0.4 * gx - 0.5 * gy + 0.7 * gz) / q, 0, 1)
        S.append(cv2.resize(im[::-1], (800, int(800 * n[2] / n[0])), interpolation=cv2.INTER_CUBIC))

    run(h, out=pic)
    S = S[:12]
    cv2.imwrite(
        '/tmp/fl.jpg',
        (np.clip(np.vstack([np.hstack(S[i : i + 3]) for i in range(0, len(S) // 3 * 3, 3)]), 0, 1) * 255).astype(
            np.uint8
        ),
        [1, 90],
    )
