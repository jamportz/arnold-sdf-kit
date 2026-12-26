# Five-bar pen arm driven by two edge cams. Works the cams out from the pen path, then runs the finished cams forward to check them.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np, sys
import hand


def ik(P, p, a, b, side):
    """angle of the arm at pivot p that puts the pen at P; side +1 bends the elbow to the right of the line pivot->pen"""
    d = P - p
    L = np.hypot(d[:, 0], d[:, 1])
    g = np.arccos(np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1))
    bad = (L > a + b - 0.5) | (L < abs(a - b) + 0.5)
    return np.unwrap(np.arctan2(d[:, 1], d[:, 0]) + side * g), bad


def pitch(th, p, C, f, al, t, turn=1):
    """roller centre in the cam's own frame, for shaft turn t in revolutions"""
    q = p + f * np.c_[np.cos(th + al), np.sin(th + al)] - C
    w = -turn * 2 * np.pi * t
    return np.c_[q[:, 0] * np.cos(w) - q[:, 1] * np.sin(w), q[:, 0] * np.sin(w) + q[:, 1] * np.cos(w)]


def kappa(c):
    d = (np.roll(c, -1, 0) - np.roll(c, 1, 0)) / 2
    e = np.roll(c, -1, 0) - 2 * c + np.roll(c, 1, 0)
    return (d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]) / np.maximum(np.hypot(d[:, 0], d[:, 1]) ** 3, 1e-12), d


def solve(D, xh=6.0, n=2400, path=None):
    t, P, dn, S, st = path if path is not None else hand.timed(xh, n=n)
    out = []
    for s in (-1, 1):
        p = np.array([s * D['px'], D['py']])
        C = np.array([0, D['cy']])
        th, bad = ik(P, p, D['a'], D['b'], s)
        mid = (th.max() + th.min()) / 2
        L = np.linalg.norm(p - C)
        Rm = D['Rm']
        f = D['f']
        v = C - p
        g = np.arccos(np.clip((f * f + L * L - Rm * Rm) / (2 * f * L), -1, 1))
        al = np.arctan2(v[1], v[0]) - s * g * D.get('sg', 1) - mid
        c = pitch(th, p, C, f, al, t)
        k, d = kappa(c)
        q = p + f * np.c_[np.cos(th + al), np.sin(th + al)]
        # pressure angle: between the push direction (cam normal) and the way the roller can move
        w = 2 * np.pi * t
        nx = unit(np.c_[-d[:, 1], d[:, 0]])
        nw = np.c_[nx[:, 0] * np.cos(w) - nx[:, 1] * np.sin(w), nx[:, 0] * np.sin(w) + nx[:, 1] * np.cos(w)]
        mv = np.c_[-np.sin(th + al), np.cos(th + al)]
        pa = np.degrees(np.arccos(np.clip(abs((nw * mv).sum(1)), 0, 1)))
        out.append(dict(p=p, C=C, th=th, al=al, c=c, k=k, pa=pa, bad=bad.any(), f=f, s=s, roller=q))
    return out, (t, P, dn, S, st)


unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-20)
TIP = 1.8


def word(xh=6.0, n=3600, sm=4.5):
    from scipy.ndimage import gaussian_filter1d as g

    p = list(hand.timed(xh, n=n))
    p[1] = g(p[1], sm * n / 3600, axis=0, mode='wrap')
    return tuple(p)


def cam_outline(q):
    from shapely.geometry import Polygon

    g = Polygon(q['c']).buffer(0)
    g = max(g.geoms, key=lambda h: h.area) if g.geom_type != 'Polygon' else g
    e = g.buffer(-TIP, quad_segs=16)
    return max(e.geoms, key=lambda h: h.area) if e.geom_type != 'Polygon' else e


def forward(D, q, poly, ts, span=0.09):
    """lever angle at each shaft turn, found only from the cut cam and the finger resting on it"""
    from shapely.geometry import Point
    import shapely

    n = len(q['th'])
    th = np.empty(len(ts))
    sg = None
    for i, t in enumerate(ts):
        w = 2 * np.pi * t
        g0 = np.interp(t * n, np.arange(n + 1), np.r_[q['th'], q['th'][0]])
        a = np.linspace(g0 - span, g0 + span, 61)

        def dist(a):
            x = q['p'] + q['f'] * np.c_[np.cos(a + q['al']), np.sin(a + q['al'])] - q['C']
            x = np.c_[x[:, 0] * np.cos(w) + x[:, 1] * np.sin(w), -x[:, 0] * np.sin(w) + x[:, 1] * np.cos(w)]
            return shapely.distance(poly, shapely.points(x)) - TIP

        d = dist(a)
        out = np.nonzero((d[:-1] > 0) != (d[1:] > 0))[0]
        k = out[np.argmin(abs(a[out] - g0))]
        l, h = a[k], a[k + 1]
        dl = d[k]
        for _ in range(4):
            m = np.linspace(l, h, 9)
            dm = dist(m)
            k = np.nonzero((dm[:-1] > 0) != (dm[1:] > 0))[0][0]
            l, h = m[k], m[k + 1]
        th[i] = (l + h) / 2
    return th


def fk(D, ta, tb):
    A = np.array([-D['px'], D['py']]) + D['a'] * np.c_[np.cos(ta), np.sin(ta)]
    B = np.array([D['px'], D['py']]) + D['a'] * np.c_[np.cos(tb), np.sin(tb)]
    m = (A + B) / 2
    d = B - A
    L = np.hypot(*d.T)
    h = np.sqrt(np.maximum(D['b'] ** 2 - L * L / 4, 0))
    nrm = np.c_[d[:, 1], -d[:, 0]] / L[:, None]
    return m + nrm * h[:, None], A, B


if __name__ == '__main__':
    rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    path = word()
    best = (1e9, None)
    lo = dict(px=22, py=70, a=55, b=60, f=19, Rm=38, cy=0, sg=-1)
    hi = dict(px=46, py=104, a=88, b=104, f=44, Rm=56, cy=0, sg=1)
    for it in range(6000):
        if it < 2200 or best[1] is None:
            D = {k: rng.uniform(lo[k], hi[k]) for k in lo}
            D['cy'] = D['py'] + rng.uniform(25, 75)
            D['sg'] = 1 if D['sg'] > 0 else -1
        else:
            D = {k: (v if k == 'sg' else v + rng.normal() * 2.2 * (1 - it / 6000)) for k, v in best[1].items()}
        if any(D[k] < lo[k] or D[k] > hi[k] for k in lo if k != 'cy' and k != 'sg'):
            continue
        try:
            o, _ = solve(D, path=path)
        except Exception:
            continue
        c = 0
        for q in o:
            r = np.hypot(*q['c'].T)
            if q['bad'] or not np.isfinite(q['c']).all():
                c += 1e3
                continue
            c += (
                np.percentile(q['pa'], 99)
                + max(0, q['pa'].max() - 46) * 6
                + 60 * max(0, q['k'].max() * 2.9 - 1)
                + 60 * max(0, -q['k'].min() * 2.6 - 1)
                + max(0, 24 - r.min()) * 8
                + max(0, r.max() - 58) * 4
            )
            c += max(0, 30 - np.linalg.norm(q['p'] - q['C']) + D['Rm'] - 22) * 2
        if c < best[0]:
            best = (c, D)
    import json

    print(best)
    o, _ = solve(best[1], path=path)
    for q in o:
        r = np.hypot(*q['c'].T)
        print(
            'r',
            r.min().round(1),
            r.max().round(1),
            'pa',
            q['pa'].max().round(1),
            np.percentile(q['pa'], 95).round(1),
            'min curv radius',
            (1 / q['k'].max()).round(2),
            'concave',
            (1 / abs(q['k'].min())).round(2),
            'swing',
            np.degrees(np.ptp(q['th'])).round(1),
        )

    json.dump(
        [best[0], best[1]], open(HERE + '/writer/link_%s.json' % (sys.argv[1] if len(sys.argv) > 1 else 1), 'w')
    )
    if len(sys.argv) > 2:
        sys.exit()
    cams = [cam_outline(q) for q in o]
    t, P, dn, S, st = path
    ts = t[::6]
    a = [forward(best[1], q, c, ts) for q, c in zip(o, cams)]
    W, _, _ = fk(best[1], *a)
    e = np.linalg.norm(W - P[::6], axis=1)
    print(
        'pen error from the finished cams, mm: median %.4f  worst while writing %.4f'
        % (np.median(e), e[dn[::6] > 0].max())
    )
    import matplotlib

    matplotlib.use('Agg')
    import matplotlib.pyplot as p

    f, x = p.subplots(1, 2, figsize=(12, 6))
    for c, k in zip(cams, ('#b8860b', '#444')):
        x[0].plot(*np.array(c.exterior.coords).T, k)
    x[0].set_aspect('equal')
    m = dn[::6] > 0
    x[1].plot(P[:, 0], P[:, 1], '#ccc', lw=4)
    x[1].scatter(W[m, 0], W[m, 1], s=3, c='r')
    x[1].set_aspect('equal')
    f.savefig('/tmp/link.png', dpi=70)
