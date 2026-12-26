"""Velcro in slow motion: press a loop tape on to a hook tape, lift it a little so the loops catch, then peel it off. Units mm."""

import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np, ctypes, sys, time

L = ctypes.CDLL((HERE + '/velcro/rods.so'))
fp = ctypes.POINTER(ctypes.c_float)
P = lambda a: a.ctypes.data_as(fp)
fl = ctypes.c_float
RH, RF = 0.095, 0.019


def frames(p):
    "unit directions carried along a line without twist, as quaternions turning z on to each segment. p (n,m,3)"
    d = np.diff(p, axis=1)
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    n, k, _ = d.shape
    q = np.zeros((n, k, 4))

    def between(a, b):
        c = np.cross(a, b)
        w = 1 + np.einsum('ij,ij->i', a, b)
        r = np.concatenate([c, w[:, None]], 1)
        bad = w < 1e-5
        r[bad] = [1, 0, 0, 0]
        return r / np.linalg.norm(r, axis=1, keepdims=True)

    def mul(a, b):
        x1, y1, z1, w1 = a.T
        x2, y2, z2, w2 = b.T
        return np.stack(
            [
                w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
                w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            ],
            1,
        )

    q[:, 0] = between(np.tile([0, 0, 1.0], (n, 1)), d[:, 0])
    for i in range(1, k):
        q[:, i] = mul(between(d[:, i - 1], d[:, i]), q[:, i - 1])
    return q


def omega(q):  # rest bend between neighbours
    a = q[:, :-1] * np.array([-1, -1, -1, 1.0])
    b = q[:, 1:]
    x1, y1, z1, w1 = np.moveaxis(a, -1, 0)
    x2, y2, z2, w2 = np.moveaxis(b, -1, 0)
    return np.stack(
        [
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        ],
        -1,
    )


def hook_shape(mh=30):
    "a nylon hook standing at 0,0 and bending over towards +x. evenly spaced points"
    z0, r = 1.02, 0.36
    t = np.linspace(0, 1, 400)
    a = np.linspace(0, np.pi * 1.09, 300)
    s = np.linspace(0, 1, 60)[1:]
    st = np.stack([0.0 + 0.05 * np.sin(np.pi * t) * 0, 0 * t, z0 * t], 1)
    ar = np.stack([r * (1 - np.cos(a)), 0 * a, z0 + r * 1.05 * np.sin(a)], 1)
    d = np.array([np.sin(a[-1]), 0, 1.05 * np.cos(a[-1])])
    d /= np.linalg.norm(d)
    en = ar[-1] + s[:, None] * d * 0.17
    c = np.concatenate([st, ar[1:], en])
    L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    u = np.linspace(0, L_[-1], mh)
    return np.stack([np.interp(u, L_, c[:, k]) for k in range(3)], 1)


def resample(p, m):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.linspace(0, d[-1], m)
    return np.stack([np.interp(u, d, p[:, k]) for k in range(3)], 1)


def hooks(rg, x0=-5.4, x1=6.4, dx=1.46, rows=(0.0, 1.15, 2.3, 3.45, 4.6), mh=30):
    base = hook_shape(mh)
    H = []
    B = []
    for j, y in enumerate(rows):
        off = (j % 2) * dx * 0.5 + rg.uniform(-0.1, 0.1)
        for x in np.arange(x0 + off, x1, dx):
            hero = j == 0
            a = (0 if rg.random() < 0.5 else np.pi) + rg.normal(0, 0.10 if hero else 0.45)
            s = rg.uniform(0.95, 1.06)
            t = rg.normal(0, 0.03 if hero else 0.06, 2)
            p = base * s
            ca, sa = np.cos(a), np.sin(a)
            q = np.stack([p[:, 0] * ca - p[:, 1] * sa, p[:, 0] * sa + p[:, 1] * ca, p[:, 2]], 1)
            q[:, 0] += t[0] * p[:, 2]
            q[:, 1] += t[1] * p[:, 2]
            o = np.array([x + rg.normal(0, 0.08) - 0.36 * ca, y + rg.normal(0, 0.03 if hero else 0.1) - 0.36 * sa, 0])
            H.append(q + o)
            B.append((a, s, j, o[0], o[1]))
    return np.array(H), np.array(B)


def loops(rg, n, B, m=56, x0=-6.0, x1=7.0, y0=-0.55, y1=5.4):
    "bent fibres hanging from the upper tape, z measured down from it"
    out = []
    An = []
    hero = B[B[:, 2] == 0]

    def one(u, v, a, w, h, lean, wd, amp):
        t = np.linspace(0, 1, 200)
        s = np.sin(np.pi * t)
        x = w * (t - 0.5) - wd * np.sin(2 * np.pi * t) * 0.75
        z = -h * s**0.8
        y = np.zeros_like(t)
        for k in range(2, 6):
            z += amp * rg.normal(0, 0.10 / k) * np.sin(k * np.pi * t) * s
            y += amp * rg.normal(0, 0.42 / k) * np.sin(k * np.pi * t) * s
            x += amp * rg.normal(0, 0.20 / k) * np.sin(k * np.pi * t) * s
        c, sn = np.cos(a), np.sin(a)
        p = np.stack([x * c - y * sn + lean[0] * s * h * 0.5, x * sn + y * c + lean[1] * s * h * 0.5, z], 1)
        out.append(resample(p, m) + [u, v, 0])
        An.append([u + (-w / 2) * c, v + (-w / 2) * sn, u + w / 2 * c, v + w / 2 * sn, 0, 0])

    # loops that meet the front hooks just past the top of the bend, on the side of the tip
    for a, s_, j, x, y in hero:
        for i in range(rg.integers(2, 5)):
            one(
                x + np.cos(a) * rg.uniform(0.46, 0.66),
                y + rg.normal(0, 0.12),
                np.pi / 2 + rg.normal(0, 0.30),
                rg.uniform(0.55, 1.0),
                rg.uniform(1.15, 1.55),
                rg.normal(0, 0.08, 2),
                rg.uniform(0.10, 0.30),
                0.45,
            )
    nh = len(out)
    while len(out) < n:
        u = rg.uniform(x0, x1)
        v = y0 + (y1 - y0) * rg.random() ** 0.8
        if v < 0.75 and rg.random() < 0.62:
            continue  # keep the front open enough to see through
        one(
            u,
            v,
            rg.uniform(0, 2 * np.pi),
            rg.uniform(0.35, 1.5),
            rg.uniform(1.15, 2.05),
            rg.normal(0, 0.42, 2),
            rg.uniform(0.35, 0.75),
            1.0,
        )
        continue
    return np.array(out), np.array(An)


class Sim:
    def __init__(s, seed=3, n=330, **k):
        rg = np.random.default_rng(seed)
        s.Xh, s.B = hooks(rg)
        q = np.random.default_rng(seed + 50)
        s.St = np.ascontiguousarray(
            np.stack(
                [
                    s.B[:, 3] + np.cos(s.B[:, 0]) * (0.80 * s.B[:, 1] + q.uniform(-0.03, 0.05, len(s.B))),
                    s.B[:, 4] + np.sin(s.B[:, 0]) * 0.80 * s.B[:, 1] + q.normal(0, 0.03, len(s.B)),
                    q.uniform(0.40, 0.56, len(s.B)),
                ],
                1,
            ),
            np.float32,
        )
        s.X0, s.An = loops(rg, n, s.B)
        s.nh, s.mh = s.Xh.shape[:2]
        s.nf, s.m = s.X0.shape[:2]
        s.H, s.xf = k.get('H', 4.2), k.get('xf', -9.0)
        X = s.X0.copy()
        X[:, :, 2] += s.H
        s.Qh = frames(s.Xh)
        s.Oh = omega(s.Qh)
        s.Qf = frames(X)
        s.Of = omega(s.Qf)
        s.Lh = np.linalg.norm(np.diff(s.Xh[:1], axis=1), axis=2)[0]
        s.Lf = np.linalg.norm(np.diff(X, axis=1), axis=2).mean(1)
        for a in ('Xh', 'Qh', 'Oh', 'Lh', 'Qf', 'Of', 'Lf', 'An'):
            setattr(s, a, np.ascontiguousarray(getattr(s, a), np.float32))
        s.X = np.ascontiguousarray(X, np.float32)
        s.Vf = np.zeros_like(s.X)
        s.Vh = np.zeros_like(s.Xh)
        s.rest = s.Xh.copy()
        s.pull = np.zeros(s.nh, np.float32)
        s.k = dict(
            kbf=0.10, kbh=0.9, ith=10, mu=0.30, wh=0.02, damp=0.985, damph=0.985, Rb=3.2, amax=1.25, grav=-2e-6
        )
        s.k.update(k.get('par', {}))

    def step(s, H, xf, sub):
        k = s.k
        s.pull[:] = 0
        L.run(
            P(s.X),
            P(s.Vf),
            P(s.Qf),
            P(s.Of),
            P(s.Lf),
            s.nf,
            s.m,
            P(s.An),
            P(s.Xh),
            P(s.Vh),
            P(s.Qh),
            P(s.Oh),
            P(s.Lh),
            s.nh,
            s.mh,
            fl(RF),
            fl(RH),
            fl(k['kbf']),
            fl(k['kbh']),
            k['ith'],
            fl(k['mu']),
            fl(k['wh']),
            fl(k['damp']),
            fl(k['damph']),
            fl(s.H),
            fl(s.xf),
            fl(H),
            fl(xf),
            fl(k['Rb']),
            fl(k['amax']),
            sub,
            fl(k['grav']),
            P(s.pull),
            P(s.St),
            len(s.St),
        )
        s.H, s.xf = H, xf


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def plan(t):
    "height of the upper tape and place of the peel, by time in seconds"
    H_ = 4.1 - 2.42 * ss(0, 2.6, t) + 0.98 * ss(2.95, 5.0, t)
    q = np.linspace(0, max(t, 1e-6), 400)
    v = 2.3 * ss(4.2, 4.6, q) * (1 - ss(5.3, 6.1, q)) + 1.15 * ss(5.3, 6.1, q)
    xf = -6.2 + float(np.trapezoid(v, q))
    H = H_
    return H, xf


def run(T=18.0, fps=24, sub=160, out='run.npz', **k):
    s = Sim(**k)
    n = int(T * fps)
    A = []
    B = []
    C = []
    D = []
    t0 = time.time()
    for f in range(n + 1):
        H, xf = plan(f / fps)
        s.step(H, xf, sub if f else 1)
        A.append(s.X.astype(np.float32).copy())
        B.append(s.Xh.copy())
        C.append((H, xf))
        D.append(s.pull.copy())
        if f in (2,):
            print('s per frame', round((time.time() - t0) / 3, 2), s.nf, s.nh, flush=True)
        if not np.isfinite(s.X).all():
            print('blew up at', f)
            break
    np.savez(
        (HERE + '/velcro/') + out,
        X=np.array(A),
        H=np.array(B),
        tape=np.array(C),
        pull=np.array(D),
        rest=s.rest,
        An=s.An,
        B=s.B,
        L=s.Lf,
        St=s.St,
    )
    print('done', len(A), round(time.time() - t0, 1), 's')
    return s


if __name__ == '__main__':
    kw = {a.split('=')[0]: eval(a.split('=')[1]) for a in sys.argv[1:]}
    run(**kw)
