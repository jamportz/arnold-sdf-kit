# Shot 1: the writing machine. Everything is placed from the linkage and the cams; only the crank angle is chosen.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys, json
from core import *
import studio, linkage as L, hand, functools

D = json.load(open((HERE + '/writer/link.json')))[1]
CY = D['cy']
C = np.array([0, CY])
PA = np.array([-D['px'], D['py']])
PB = np.array([D['px'], D['py']])
a_, b_, f_ = D['a'], D['b'], D['f']
Z = dict(
    base=(3.5, 19.0),
    plate=(19.0, 21.6),
    wheel=(28.5, 35.5),
    la=(37.5, 40.3),
    ca=(42.5, 46.7),
    cb=(51.0, 55.2),
    lb=(57.5, 60.3),
    br=(65.0, 68.0),
    fa=(42.4, 44.7),
    fb=(45.4, 47.9),
    paper=25.5,
)


@functools.lru_cache(None)
def sol():
    path = L.word()
    o, _ = L.solve(D, path=path)
    cams = [L.cam_outline(q) for q in o]
    return o, cams, path


@functools.lru_cache(None)
def track(n=720):
    """lever angles from the finished cams at n+1 shaft turns"""
    o, cams, path = sol()
    ts = np.linspace(0, 1, n + 1)
    th = [L.forward(D, q, c, ts % 1.0) for q, c in zip(o, cams)]
    return ts, th


def state(t):
    o, cams, path = sol()
    ts, th = track(2880)
    ta, tb = (np.interp(t % 1, ts, x) for x in th)
    W, A, B = L.fk(D, np.array([ta]), np.array([tb]))
    return ta, tb, W[0], A[0], B[0]


def down(t):
    """1 when the third cam holds the desk up against the pen"""
    global _dn
    try:
        d = _dn
    except (
        NameError
    ):  # degrees of shaft from the nearest moment the pen is writing; the ramps are 5.5 degrees long so the roller can climb them
        from scipy.ndimage import distance_transform_edt as dt

        w = sol()[2][2] > 0
        n = len(w)
        q = dt(~np.r_[w, w, w])[n : 2 * n] * 360.0 / n
        u = np.clip((q - 0.9) / 5.5, 0, 1)
        _dn = d = 1 - u * u * (3 - 2 * u)
    n = len(d)
    x = (t % 1) * n
    i = int(x) % n
    return float(d[i] + (d[(i + 1) % n] - d[i]) * (x % 1))


def cambody(c, hub=13.0, rim=8.2, sp=5, w=6.4):
    win = c.buffer(-rim).difference(disc(hub))
    for i in range(sp):
        win = win.difference(affinity.rotate(sbox(0, -w / 2, 90, w / 2), i * 360 / sp + 8, origin=(0, 0)))
    win = unary_union([fillet(g, 1.6) for g in (win.geoms if hasattr(win, 'geoms') else [win]) if g.area > 40])
    return c.difference(win).difference(disc(4.0, 48))


def build(S):
    """parts that never change shape. returns moving groups: name -> function of time giving a matrix"""
    o, cams, path = sol()
    rng = np.random.default_rng(4)
    add = S.add
    G = {}

    def put(n, m, mat, g=None, M=None):
        b = add(n, m, mat, M)
        b['g'] = g
        return b

    sc = screw(2.5, 1.4, 0.6)
    sc2 = screw(1.8, 1.1, 0.5)
    k = [0]

    def scr(x, y, z, big=True, g=None, mat='blued', s=1.0):
        k[0] += 1
        put(f'screw{k[0]}', sc if big else sc2, mat, g, T(x, y, z) @ R('z', rng.uniform(0, 180)) @ S3(s))

    # base: walnut with a moulded edge, brass feet
    X0, X1, Y0, Y1 = -93, 93, -37, 214
    bp = at(rrect(X1 - X0, Y1 - Y0, 11, 16), 0, (Y0 + Y1) / 2)
    h = Z['base'][1] - Z['base'][0]
    pr = (
        [(1.2, 0), (0.35, 0.35), (0, 1.2), (0, 5.2), (0.3, 5.9), (1.4, 6.3), (1.7, 6.8)]
        + [(1.7 + 3.1 * (1 - math.cos(x)), 6.8 + (h - 8.6) * math.sin(x)) for x in np.linspace(0, np.pi / 2, 9)[1:]]
        + [(5.0, h - 1.5), (5.1, h - 0.45), (5.6, h)]
    )
    put('base', extrude(bp, z0=Z['base'][0], pr=pr, ang=28), 'walnut')
    ft = lathe([(0, 0), (5.4, 0), (6.2, 0.5), (6.4, 1.4), (5.8, 2.6), (5.2, 3.6), (0, 3.6)], 56)
    for x in (X0 + 14, X1 - 14):
        for y in (Y0 + 14, Y1 - 14):
            put(f'foot{x}{y}', ft, 'brass', None, T(x, y))
    # main plate, slotted for the lift lever
    P = at(rrect(158, 146, 9, 12), 0, 136)
    P = P.difference(at(rrect(11, 72, 3), 0, 92))
    for x in (-1, 1):
        P = P.difference(at(rrect(38, 18, 5), x * 52, 83))
    put('plate', extrude(P, Z['plate'][1] - Z['plate'][0], 0.4, 3, Z['plate'][0]), 'perlage')
    zt = Z['plate'][1]
    for x in (-72, 72):
        for y in (70, 136, 202):
            scr(x, y, zt)
    # pillars and bridge
    pil = [(63, 108), (-61, 177), (61, 177)]
    hb = Z['br'][0] - zt
    pp = [
        (0, 0),
        (5.6, 0),
        (5.9, 0.5),
        (5.9, 2.0),
        (5.2, 2.7),
        (4.0, 3.3),
        (3.7, 4.5),
        (3.3, hb * 0.3),
        (3.15, hb * 0.5),
        (3.3, hb * 0.7),
        (3.7, hb - 4.5),
        (4.0, hb - 3.3),
        (5.2, hb - 2.7),
        (5.9, hb - 2.0),
        (5.9, hb - 0.5),
        (5.6, hb),
        (0, hb),
    ]
    pm = lathe(pp, 64, 24)
    B = [Point(*C).buffer(15, quad_segs=24), Point(*PB).buffer(7.4, quad_segs=16)]
    for x, y in pil:
        B += [Point(x, y).buffer(7.6, quad_segs=16), taper(C, (x, y), 6.4, 4.2)]
        put(f'pillar{x}{y}', pm, 'brass', None, T(x, y, zt))
        scr(x, y, Z['br'][1], s=1.25)
    B += [taper(C, PB, 6.4, 4.4)]
    br = fillet(unary_union(B), 4.5)
    br = br.buffer(4.5, quad_segs=10).buffer(-4.5, quad_segs=10)
    br = br.difference(Point(*C).buffer(6.2, quad_segs=20))
    put('bridge', extrude(br, Z['br'][1] - Z['br'][0], 0.45, 3, Z['br'][0]), 'geneva')
    zb = Z['br'][1]
    # jewelled top bearing
    put(
        'chaton',
        lathe([(3.9, -2.6), (6.15, -2.6), (6.15, 0.25), (5.7, 0.55), (4.4, 0.55), (3.9, 0.1), (3.9, -2.6)], 72),
        'gold',
        None,
        T(*C, zb),
    )
    put(
        'jewel',
        lathe([(1.75, -1.8), (3.88, -1.8), (3.88, -0.05), (3.2, 0.25), (2.4, 0.05), (1.75, -0.5), (1.75, -1.8)], 72),
        'ruby',
        None,
        T(*C, zb),
    )
    for i in range(3):
        a = 2 * np.pi * i / 3 + 0.5
        scr(C[0] + 10.3 * math.cos(a), C[1] + 10.3 * math.sin(a), zb, False)
    # camshaft and everything on it
    sh = 'shaft'
    cc = T(*C)
    put(
        'arbor',
        lathe(
            [
                (0, 18),
                (3.0, 18),
                (3.0, 23),
                (4, 23),
                (4, 64),
                (2.6, 64),
                (1.72, 64.6),
                (1.72, 69.4),
                (1.4, 70.0),
                (0, 70.2),
            ],
            56,
        ),
        'steel',
        sh,
        cc,
    )
    for z0, z1, r in ((36.0, 42.4, 7.2), (46.8, 50.9, 7.2), (55.3, 63.6, 6.0)):
        put(
            f'collar{z0}',
            lathe(
                [
                    (4, z0),
                    (r - 0.4, z0),
                    (r, z0 + 0.4),
                    (r, (z0 + z1) / 2 - 1.2),
                    (r - 0.9, (z0 + z1) / 2 - 0.6),
                    (r - 0.9, (z0 + z1) / 2 + 0.6),
                    (r, (z0 + z1) / 2 + 1.2),
                    (r, z1 - 0.4),
                    (r - 0.4, z1),
                    (4, z1),
                ],
                64,
            ),
            'brass',
            sh,
            cc,
        )
    for nm, c, z in (('camA', cams[0], Z['ca']), ('camB', cams[1], Z['cb'])):
        put(nm, extrude(cambody(c), z[1] - z[0], 0.22, 2, z[0], ang=24), 'cam', sh, cc)
    for i in range(3):
        a = 2 * np.pi * i / 3 + 0.2
        M = cc @ T(9.6 * math.cos(a), 9.6 * math.sin(a), Z['cb'][1])
        q = put(f'cs{i}', sc2, 'blued', sh, M @ R('z', 40 * i))
    # letters engraved round the top cam, each over the stretch of edge that draws it
    ro = o[1]['roller'] - C
    tl = letters()
    for ch, t in tl.items():
        n = len(path[0])
        i = int(t * n)
        ang = np.arctan2(ro[i, 1], ro[i, 0]) - 2 * np.pi * t
        r = np.hypot(*ro[i]) - L.TIP - 4.4
        g = text(ch, 6.2, weight='normal', style='italic')
        put(
            'let' + ch,
            extrude(g, 0.05, 0),
            'engrave',
            sh,
            cc @ R('z', np.degrees(ang) - 90 + 180) @ T(0, -r, Z['cb'][1] - 0.022),
        )
    G[sh] = lambda t: R('z', 360 * t)
    N = 60
    rp = 46.0
    mt = 2 * rp / N
    w = involute(N, mt, 20, 0.95, 1.15, 8, 0.2)
    wh = helical(w, Z['wheel'][1] - Z['wheel'][0], 0.575 * (Z['wheel'][1] - Z['wheel'][0]) / rp, 10, 0.35)
    put('wheel', wh, 'brass_satin', sh, cc @ T(0, 0, Z['wheel'][0]))
    # the third cam: a raised track under the wheel that works the desk
    n = 1440
    ph = np.arange(n) * 2 * np.pi / n
    rr = 30.0
    hgt = np.array([0.4 + 2.0 * down((-np.pi / 2 - p) / (2 * np.pi)) for p in ph])
    V = []
    for r, k0 in ((rr - 2.4, 0), (rr - 2.1, 1), (rr + 2.1, 1), (rr + 2.4, 0)):
        V.append(
            np.c_[
                r * np.cos(ph), r * np.sin(ph), Z['wheel'][0] + 0.05 - (hgt if k0 else np.maximum(hgt - 0.3, 0) * 1.0)
            ]
        )
    V.insert(0, np.c_[V[0][:, :2], np.full(n, Z['wheel'][0] + 0.05)])
    V.append(np.c_[V[-1][:, :2], np.full(n, Z['wheel'][0] + 0.05)])
    V = np.concatenate(V)
    i, j = np.meshgrid(np.arange(5), np.arange(n), indexing='ij')
    j2 = (j + 1) % n
    Q = np.stack([i * n + j, (i + 1) * n + j, (i + 1) * n + j2, i * n + j2], 2).reshape(-1, 4)
    put('track', Mesh(V, Q).smooth(30), 'steel', sh, cc)
    # worm, its bearings and the crank
    lead = 6 * np.pi * mt
    yw = CY + rp + 8.0
    zw = (Z['wheel'][0] + Z['wheel'][1]) / 2
    W = T(0, yw, zw) @ align((1, 0, 0))
    cr = 'crank'
    put('worm', worm(8.0, 1.45, 1.75, lead, 6, 34), 'steel', cr, W)
    put('wshaft', rod(3.0, 150, 0.4, 40, -110), 'steel', cr, W)
    for x in (-80, -27, 27):
        q = unary_union(
            [at(rrect(15, 10, 1.5), 0, -6.4), Point(0, 0).buffer(6.6, quad_segs=20), sbox(-6.6, -8, 6.6, 0)]
        )
        q = q.difference(Point(0, 0).buffer(3.05))
        zz = Z['base'][1] if x < -74 else zt
        hh = zw - zz
        q = unary_union(
            [Point(0, 0).buffer(6.8, quad_segs=20), sbox(-6.8, -hh, 6.8, 0), sbox(-10.5, -hh, 10.5, -hh + 3.2)]
        )
        q = fillet(q, 1.2).difference(Point(0, 0).buffer(3.02, quad_segs=16))
        put(f'block{x}', extrude(q, 8, 0.35, 3, -4), 'brass', None, T(x, yw, zw) @ R('z', 90) @ R('x', 90))
        for s in (-1, 1):
            scr(x, yw + s * 8.5, zz + 3.2, False)
        put(
            f'thrust{x}',
            lathe([(3, -1.4), (5.2, -1.4), (5.6, -1.0), (5.6, 1.0), (5.2, 1.4), (3, 1.4)], 48),
            'steel',
            cr,
            W @ T(0, 0, x + (6.0 if x < 0 else -6.0)),
        )
    FL = R('x', 180)
    arm = fillet(
        unary_union(
            [
                Point(0, 0).buffer(7.0, quad_segs=20),
                Point(27, 0).buffer(5.2, quad_segs=20),
                taper((0, 0), (27, 0), 4.6, 3.6),
            ]
        ),
        3.0,
    )
    arm = arm.buffer(3).buffer(-3)
    put('arm', extrude(arm, 3.6, 0.5, 3, 0), 'brass', cr, W @ FL @ T(0, 0, 102))
    put(
        'armnut',
        lathe([(0, 0), (4.4, 0), (4.8, 0.4), (4.8, 2.2), (4.0, 3.2), (2.0, 3.9), (0, 4.1)], 56),
        'blued',
        cr,
        W @ FL @ T(0, 0, 105.6),
    )
    hp = [
        (0, 0),
        (3.1, 0),
        (3.5, 0.4),
        (3.5, 1.2),
        (3.0, 1.8),
        (3.4, 3.0),
        (4.6, 6.0),
        (5.3, 10.0),
        (5.3, 14.0),
        (4.5, 18.6),
        (3.4, 21.4),
        (3.5, 22.6),
        (4.4, 24.6),
        (4.5, 26.2),
        (3.6, 28.0),
        (1.9, 29.0),
        (0, 29.2),
    ]
    put('handle', lathe(hp, 72, 32), 'black', cr, W @ FL @ T(27, 0, 107.0))
    put(
        'hferrule',
        lathe([(3.55, 0), (3.95, 0), (4.05, 0.4), (3.95, 1.3), (3.4, 1.6)], 56),
        'brass',
        cr,
        W @ FL @ T(27, 0, 107.0),
    )
    put('hpin', rod(2.2, 30, 0.4, 32), 'steel', cr, W @ FL @ T(27, 0, 105.4))
    A0 = np.pi - 0.5 * 2 * np.pi / 6
    G[cr] = lambda t: ('pre', W, R('z', 3600 * t + math.degrees(np.pi + 0.5 * 2 * np.pi / 6)))

    # levers: blued steel, pierced
    def lever(al, rev):
        g = [
            Point(0, 0).buffer(7.0, quad_segs=20),
            Point(a_, 0).buffer(5.4, quad_segs=20),
            taper((0, 0), (a_, 0), 4.8, 3.3),
            Point(f_ * math.cos(al), f_ * math.sin(al)).buffer(4.2, quad_segs=20),
            taper((0, 0), (f_ * math.cos(al), f_ * math.sin(al)), 4.6, 3.2),
            Point(35, 0).buffer(5.0, quad_segs=20),
        ]
        q = unary_union(g).buffer(3.2, quad_segs=10).buffer(-3.2, quad_segs=10)
        q = q.difference(fillet(taper((44, 0), (a_ - 11, 0), 2.6, 1.7), 0.8))
        q = q.difference(taper((13, 0), (26, 0), 2.4, 2.6))
        return q

    for nm, o1, z, p, up in (('A', o[0], Z['la'], PA, 1), ('B', o[1], Z['lb'], PB, -1)):
        g = 'lev' + nm
        G[g] = (lambda i, p: lambda t: T(*p) @ R('z', math.degrees(state(t)[i])))(0 if nm == 'A' else 1, p)
        al = o1['al']
        put('lever' + nm, extrude(lever(al, 0), z[1] - z[0], 0.38, 3, z[0]), 'blued', g)
        rx, ry = f_ * math.cos(al), f_ * math.sin(al)
        zc = Z['ca'] if nm == 'A' else Z['cb']
        put(
            'roller' + nm,
            lathe(
                [
                    (0.8, zc[0] + 0.1),
                    (L.TIP - 0.12, zc[0] + 0.1),
                    (L.TIP, zc[0] + 0.3),
                    (L.TIP, zc[1] - 0.3),
                    (L.TIP - 0.12, zc[1] - 0.1),
                    (0.8, zc[1] - 0.1),
                ],
                48,
            ),
            'steel',
            g,
            T(rx, ry),
        )
        zz = (z[1], zc[1] + 0.5) if up > 0 else (zc[0] - 0.5, z[0])
        put('rpin' + nm, rod(0.95, zz[1] - zz[0], 0.2, 28, zz[0]), 'steel', g, T(rx, ry))
        fz = z[1] if up > 0 else z[0]
        flip = np.eye(4) if up > 0 else R('x', 180)
        # pivot, elbow pin, spring post
        if up > 0:
            put(
                'post' + nm,
                lathe(
                    [
                        (0, zt),
                        (6.4, zt),
                        (6.8, zt + 0.5),
                        (6.8, zt + 3),
                        (5.6, zt + 4),
                        (4.6, zt + 5),
                        (4.6, z[0] - 1.6),
                        (6.0, z[0] - 1.2),
                        (6.0, z[0] - 0.1),
                        (0, z[0] - 0.1),
                    ],
                    56,
                ),
                'brass',
                None,
                T(*p),
            )
            put('pvs' + nm, sc, 'steel', g, T(0, 0, z[1]))
        else:
            put(
                'post' + nm,
                lathe(
                    [
                        (0, z[1] + 0.1),
                        (6.0, z[1] + 0.1),
                        (6.0, z[1] + 1.2),
                        (4.6, z[1] + 1.6),
                        (4.6, Z['br'][0]),
                        (0, Z['br'][0]),
                    ],
                    56,
                ),
                'brass',
                None,
                T(*p),
            )
            put('pvs' + nm, sc, 'steel', g, T(0, 0, z[0]) @ flip)
            scr(p[0], p[1], zb, s=1.2)
        fzr = Z['fa'] if up > 0 else Z['fb']
        q = (z[1], fzr[1]) if up > 0 else (fzr[0], z[0])
        put('elb' + nm, rod(2.6, q[1] - q[0] + 0.1, 0.2, 36, q[0]), 'steel', g, T(a_, 0))
        put(
            'elc' + nm,
            lathe([(0, 0), (4.2, 0), (4.5, 0.3), (4.5, 1.0), (3.9, 1.7), (0, 2.0)], 48),
            'brass',
            g,
            T(a_, 0, fzr[1] if up > 0 else z[1]),
        )
        put(
            'eld' + nm,
            lathe([(0, 0), (4.2, 0), (4.5, -0.3), (4.5, -1.0), (3.9, -1.6), (0, -1.8)], 48),
            'brass',
            g,
            T(a_, 0, z[0] if up > 0 else fzr[0]),
        )
        q = (z[1], 50.6) if up > 0 else (48.4, z[0])
        put(
            'sp' + nm,
            lathe(
                (
                    [
                        (0, q[0]),
                        (1.5, q[0]),
                        (1.5, 49.0),
                        (1.1, 49.3),
                        (1.1, 49.8),
                        (1.5, 50.1),
                        (1.5, q[1]),
                        (0, q[1]),
                    ]
                    if up > 0
                    else [
                        (0, q[0]),
                        (1.5, q[0]),
                        (1.5, 49.0),
                        (1.1, 49.3),
                        (1.1, 49.8),
                        (1.5, 50.1),
                        (1.5, q[1]),
                        (0, q[1]),
                    ]
                ),
                32,
            ),
            'steel',
            g,
            T(35, 0),
        )
        scr2 = (
            put('spn' + nm, sc2, 'blued', g, T(35, 0, z[0]) @ R('x', 180))
            if up > 0
            else put('spn' + nm, sc2, 'blued', g, T(35, 0, z[1]))
        )
    # forearms and pen
    fa = (
        unary_union(
            [
                Point(0, 0).buffer(4.8, quad_segs=20),
                Point(b_, 0).buffer(5.0, quad_segs=20),
                taper((0, 0), (b_, 0), 3.4, 2.7),
            ]
        )
        .buffer(2.6)
        .buffer(-2.6)
    )
    put('foreA', extrude(fa, Z['fa'][1] - Z['fa'][0], 0.32, 3, Z['fa'][0]), 'brass', 'foreA')
    eye = b_ - 15.6
    fb = (
        unary_union(
            [
                Point(0, 0).buffer(4.8, quad_segs=20),
                Point(b_, 0).buffer(4.8, quad_segs=20),
                taper((0, 0), (b_, 0), 3.4, 2.9),
                affinity.scale(Point(eye, 0).buffer(1, quad_segs=24), 8.2, 7.2),
            ]
        )
        .buffer(2.4)
        .buffer(-2.4)
        .difference(affinity.scale(Point(eye, 0).buffer(1, quad_segs=24), 5.4, 4.3))
    )
    put('foreB', extrude(fb, Z['fb'][1] - Z['fb'][0], 0.32, 3, Z['fb'][0]), 'brass', 'foreB')
    G['foreA'] = lambda t: (lambda s: T(*s[3]) @ R('z', math.degrees(math.atan2(*(s[2] - s[3])[::-1]))))(state(t))
    G['foreB'] = lambda t: (lambda s: T(*s[4]) @ R('z', math.degrees(math.atan2(*(s[2] - s[4])[::-1]))))(state(t))
    put(
        'wpin',
        lathe(
            [
                (0, 41.2),
                (3.2, 41.2),
                (3.6, 41.6),
                (3.6, 42.2),
                (2.1, 42.3),
                (2.1, 48.0),
                (3.9, 48.05),
                (4.2, 48.4),
                (4.2, 49.3),
                (3.6, 50.0),
                (0, 50.3),
            ],
            48,
        ),
        'steel',
        'foreB',
        T(b_, 0),
    )
    # pen leans along the forearm; its point sits exactly under the joint
    zp = Z['paper']
    u = np.array([-15.6, 0, 46.65 - zp])
    Pn = T(b_, 0, zp) @ align(u, (0, 1, 0))
    pen(put, Pn, 'foreB')
    ln = np.linalg.norm(u)
    put(
        'sleeve',
        lathe(
            [
                (3.65, -4.6),
                (4.6, -4.6),
                (4.9, -4.2),
                (4.9, -2.6),
                (4.35, -2.1),
                (4.35, 2.1),
                (4.9, 2.6),
                (4.9, 4.2),
                (4.6, 4.6),
                (3.65, 4.6),
                (3.65, -4.6),
            ],
            56,
        ),
        'brass_satin',
        'foreB',
        Pn @ T(0, 0, ln + 0.3),
    )
    put(
        'thumb',
        lathe([(0, 0), (1.4, 0), (1.4, 2.0), (2.9, 2.2), (3.1, 2.6), (3.1, 4.8), (2.7, 5.2), (0, 5.3)], 40),
        'blued',
        'foreB',
        Pn @ T(0, 0, ln + 0.3) @ R('x', -90) @ T(0, 0, 4.2),
    )
    # desk, clips and paper
    dz = zp - 0.45
    dk = rrect(104, 58, 5, 12)
    put('desk', extrude(dk, 2.2, 0.4, 3, dz - 2.2), 'brass_satin', 'desk', T(0, -1))
    G['desk'] = lambda t: T(0, 0, -2.9 * (1 - down(t)))
    put('paper', paper(86, 48), 'paper', 'desk', T(0, -1, dz))
    for s in (-1, 1):
        cl = unary_union([sbox(-3.6, -9, 3.6, 9)]).buffer(1.2)
        put(
            f'clip{s}',
            extrude(
                fillet(
                    unary_union([at(rrect(15, 7, 3.4), -1.0 * s * 1.5, 0), at(rrect(5.5, 21, 2.4), -s * 5.5, 0)]), 1.0
                ),
                1.0,
                0.3,
                2,
                dz + 0.5,
            ),
            'brass',
            'desk',
            T(s * 46.3, -1),
        )
        put(
            f'clipn{s}',
            lathe([(0, 0), (3.6, 0), (3.9, 0.3), (3.9, 2.8), (3.5, 3.2), (2.4, 3.5), (0, 3.7)], 40),
            'blued',
            'desk',
            T(s * 47.4, -1, dz + 1.5),
        )
        gh = max(min(3.8, dz - 3.1 - Z['base'][1]), 1.9)
        put(
            f'guide{s}',
            lathe([(0, 0), (3.6, 0), (3.6, 1.2), (2.0, 1.6), (2.0, gh), (0, gh)], 36),
            'steel',
            None,
            T(s * 30, -1, Z['base'][1] - 0.05),
        )
    # lift lever under the machine
    y0, z0 = 74.0, 23.0
    q = Polygon(
        [
            (114.5, z0 - 1.1),
            (114.5, z0 + 0.9),
            (y0 + 6, z0 + 1.6),
            (y0 - 6, z0 + 1.6),
            (24, z0 - 0.4),
            (17, z0 - 0.1),
            (17, z0 - 1.6),
            (24, z0 - 2.4),
            (y0 - 6, z0 - 1.6),
            (y0 + 6, z0 - 1.6),
        ]
    ).buffer(0.4)
    m = extrude(affinity.translate(q, -y0, -z0), 5, 0.3, 2, -2.5)
    M0 = np.array([[0, 0, 1, 0], [1, 0, 0, y0], [0, 1, 0, z0], [0, 0, 0, 1.0]])
    put('lift', m, 'blued', 'lift', M0)
    G['lift'] = lambda t: ('pre', M0, R('z', math.degrees(math.atan(2.0 * (1 - down(t)) / 39.5))))
    put('liftr', rod(1.55, 4.2, 0.2, 32, -2.1), 'steel', 'lift', M0 @ T(113.3 - y0, 1.0) @ R('y', 90))
    for s in (-1, 1):
        put(
            f'liftb{s}',
            extrude(
                fillet(unary_union([Point(0, 0).buffer(3.4, quad_segs=12), sbox(-3.4, -1.6, 3.4, 0)]), 0.5),
                2.4,
                0.25,
                2,
                -1.2,
            ),
            'brass',
            None,
            T(s * 4.6, y0, z0 + 0.2) @ R('z', 90) @ R('x', 90),
        )
    return G


def S3(s):
    return np.diag([s, s, s, 1.0])


def paper(w, h):
    """cotton card, edges slightly torn"""
    rng = np.random.default_rng(8)
    p = rrect(w, h, 0.6, 4)
    r = np.array(p.exterior.segmentize(0.35).coords)[:-1]
    from scipy.ndimage import gaussian_filter1d as g

    e = g(rng.normal(size=len(r)), 1.2, mode='wrap') * 0.10 + g(rng.normal(size=len(r)), 7, mode='wrap') * 0.30
    return extrude(Polygon(r + offs(r) * (0.1 + e)[:, None]), 0.45, 0.13, 2)


def pen(put, M, g):
    """steel nib and lacquered holder; origin is the point, z runs up the pen"""
    n, m = 70, 40
    s = np.linspace(0, 1, n)
    Ln = 27.0
    hw = np.interp(s, [0, 0.04, 0.32, 0.55, 0.75, 1], [0.10, 0.30, 2.0, 3.05, 3.3, 3.3])
    R0 = np.interp(s, [0, 0.35, 0.7, 1], [2.6, 3.0, 3.15, 3.15])
    hw = np.interp(
        s,
        np.linspace(0, 1, 200),
        __import__('scipy.ndimage').ndimage.gaussian_filter1d(
            np.interp(np.linspace(0, 1, 200), s, hw), 5, mode='nearest'
        ),
    )
    hw[0] = 0.09
    a = np.linspace(-1, 1, m)
    ang = np.minimum(hw / R0, 1.9)[:, None] * a[None] * 1.35
    off = np.interp(s, [0, 0.3, 0.7, 1], [0, 0, 0, 0])
    V = []
    for th in (0, -0.24):
        x = (R0[:, None] + th * np.minimum(1, s * 8 + 0.25)[:, None]) * np.sin(ang)
        y = (R0[:, None] + th * np.minimum(1, s * 8 + 0.25)[:, None]) * np.cos(ang) - R0[0] + 0 * (1 - s)[:, None]
        y = y - (R0 - R0[0])[:, None]
        V.append(np.stack([x, -y * 1.0, np.repeat((s * Ln)[:, None], m, 1)], 2).reshape(-1, 3))
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    Q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], 2).reshape(-1, 4)
    o = n * m
    e = []
    for k in range(n - 1):
        e += [
            (k * m, (k + 1) * m, o + (k + 1) * m, o + k * m),
            (k * m + m - 1, o + k * m + m - 1, o + (k + 1) * m + m - 1, (k + 1) * m + m - 1),
        ]
    for k in range(m - 1):
        e += [(k, o + k, o + k + 1, k + 1)]
    nib = Mesh(np.concatenate(V), np.concatenate([Q[:, ::-1], Q + o, np.array(e)])).smooth(40)
    put('nib', nib, 'steel', g, M)
    # slit, breather hole and the ink film near the point
    t = np.linspace(0.03, 0.50, 30)
    y = lambda q: np.interp(q, s, R0) * 0 + np.interp(q, s, R0) - R0[0] - (np.interp(q, s, R0) - R0[0])
    sl = np.concatenate(
        [np.c_[np.full(30, -0.045), -(y(t) + 0.012), t * Ln], np.c_[np.full(30, 0.045), -(y(t) + 0.012), t * Ln]]
    )
    i = np.arange(29)
    put('slit', Mesh(sl, np.stack([i, i + 30, i + 31, i + 1], 1)).smooth(), 'black', g, M)
    d = disc(0.75, 40)
    hv = np.array(d.exterior.coords)[:-1]
    put('hole', extrude(d, 0.03, 0), 'black', g, M @ T(0, -0.005, 0.53 * Ln) @ R('x', 90))
    k = int(n * 0.30)
    I = []
    w = (1 - (s[:k] / s[k - 1]) ** 3)[:, None] * np.minimum(1, (1 - np.abs(a)) * 4)[None]
    x = (R0[:k, None] + 0.05 * w) * np.sin(ang[:k] * 0.97)
    y = (R0[:k, None] + 0.05 * w) * np.cos(ang[:k] * 0.97) - R0[:k, None]
    I = np.stack([x, -y - 0.012 * w, np.repeat((s[:k] * Ln)[:, None], m, 1)], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(k - 1), np.arange(m - 1), indexing='ij')
    put(
        'nibink',
        Mesh(I, np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 2).reshape(-1, 4)).smooth(
            60
        ),
        'ink',
        g,
        M,
    )
    hp = [(2.75, 22.0), (3.45, 22.0), (3.6, 22.4), (3.6, 25.4), (3.35, 25.9), (3.35, 26.3), (3.6, 26.8), (3.6, 33.0)]
    put('ferrule', lathe(hp + [(3.55, 33.4), (3.3, 33.6)], 56), 'gold', g, M)
    q = np.linspace(0, 1, 30)
    hr = np.interp(q, [0, 0.12, 0.35, 0.7, 1], [3.45, 3.6, 3.35, 2.6, 1.7])
    put(
        'holder',
        lathe(
            [(3.2, 33.3)] + [(r, 33.4 + 88 * x) for r, x in zip(hr, q)] + [(1.2, 122.2), (0.6, 122.6), (0, 122.7)], 64
        ),
        'black',
        g,
        M,
    )


def letters():
    """middle time of each letter in the first stroke"""
    p = sol()[2]
    t, P, dn, St = p[0], p[1], p[2], p[3]
    m = St == 0
    xs = np.concatenate(hand.STROKES)[:, 0]
    from math import tan, radians

    cen = dict(A=1.0, r=2.5, n=3.6, o=4.8, l=5.85, d=6.9)
    q = np.concatenate(p[4])
    raw = [np.c_[(lambda z: z)(hand.resample(hand.smooth(S_), 0.01))] for S_ in hand.STROKES]
    s0 = raw[0]
    x0 = s0[:, 0]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[4][0], axis=0), axis=1))]
    out = {}
    from scipy.spatial import cKDTree

    tr = cKDTree(P[m])
    tm = t[m]
    lo, hi = dict(A=0, r=2.05, n=3.0, o=4.35, l=5.5, d=6.2), dict(A=2.0, r=3.0, n=4.3, o=5.5, l=6.15, d=7.9)
    for c in cen:
        k = (x0 >= lo[c]) & (x0 <= hi[c])
        i = np.nonzero(k)[0]
        j = tr.query(p[4][0][i])[1]
        out[c] = float(np.median(tm[j]))
    return out


def ink(t0, wet=0.05, fine=0.12):
    """raised film of ink laid so far; wet falls from 1 to 0 as it dries"""
    p = sol()[2]
    t, P, dn, St = p[:4]
    Vs = []
    Fs = []
    Wt = []
    o = 0
    rng = np.random.default_rng(3)
    from scipy.ndimage import gaussian_filter1d as g

    ts, th = track(2880)
    Wp, _, _ = L.fk(D, np.interp(t, ts, th[0]), np.interp(t, ts, th[1]))
    for k in range(3):
        m = np.nonzero((St == k) & (t <= t0) & (t < 1))[0]
        if len(m) < 3:
            continue
        q = Wp[m]
        tt = t[m]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        n = max(int(s[-1] / fine), 3)
        u = np.linspace(0, s[-1], n)
        q = np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]
        tq = np.interp(u, s, tt)
        q = g(q, 2, axis=0, mode='nearest')
        d = unit(np.gradient(q, axis=0))
        nn = np.c_[-d[:, 1], d[:, 0]]
        dnw = np.clip(-d[:, 1], 0, 1)
        w = 0.20 + 0.36 * dnw**1.5 + 0.05 * np.abs(d[:, 0])
        w = g(w, 6, mode='nearest')
        e = np.minimum(np.minimum(u, 1.0) / 0.5 + 0.25, 1)
        w = w * np.minimum(1, e)
        rn = lambda s_: g(np.random.default_rng(100 + k).normal(size=int(260 / fine)), s_)[:n]
        w = w * (1 + 0.10 * rn(3.0) * 3)
        if (t0 < tt[-1] + 0.004) and u[-1] > 0.6:
            w *= np.clip((u[-1] - u) / 0.25 + 0.35, 0.35, 1.0) * 1.0
        c = np.linspace(-1, 1, 9)
        hh = 0.030 * (1 - c**2) ** 0.8
        V = np.zeros((n, 9, 3))
        V[:, :, :2] = q[:, None] + nn[:, None] * (w[:, None] * c[None])[:, :, None]
        W = np.clip(1 - (t0 - tq) / wet, 0, 1)
        V[:, :, 2] = (
            hh[None] * (0.25 + 0.75 * W[:, None]) * np.minimum(1, w / 0.25)[:, None]
            + 0.004
            + 0.0000022 * np.arange(n)[:, None] * (fine / 0.12)
            + 0.012 * k
        )
        i, j = np.meshgrid(np.arange(n - 1), np.arange(8), indexing='ij')
        Vs.append(V.reshape(-1, 3))
        Fs.append(np.stack([i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j], 2).reshape(-1, 4) + o)
        Wt.append(np.repeat(W, 9))
        o += n * 9
    if not Vs:
        return None
    m = Mesh(np.concatenate(Vs), np.concatenate(Fs)[:, ::-1]).smooth(80)
    from scipy.spatial import cKDTree

    m.A = {'wet': np.concatenate(Wt)[cKDTree(np.concatenate(Vs)).query(m.V)[1]]}
    return m


def scene(t, cam=None, shutter=None, stat=[None]):
    S = Scene()
    studio.materials(S)
    S.mat['engrave'] = dict(base_color=(0.03, 0.022, 0.015), specular_roughness=0.5)
    if stat[0] is None:
        Q = Scene()
        G = build(Q)
        stat[0] = (Q.obj, G)
    objs, G = stat[0]
    ts = [t] if shutter is None else [t, t + shutter]
    studio.table(S)
    cache = {}
    for b in objs:
        b = dict(b)
        g = b.pop('g')
        if g:
            Ms = []
            for q in ts:
                if (g, q) not in cache:
                    cache[g, q] = G[g](q)
                x = cache[g, q]
                if isinstance(x, tuple):
                    W = x[1]
                    Ms.append(W @ x[2] @ np.linalg.inv(W) @ b['M'])
                elif g == 'shaft':
                    Ms.append(T(*C) @ x @ T(-C[0], -C[1]) @ b['M'])
                else:
                    Ms.append(x @ b['M'])
            b['M'] = Ms if len(Ms) > 1 else Ms[0]
        S.obj.append(b)
    dkM = [G['desk'](q) @ T(0, 0, Z['paper']) for q in ts]
    m = ink(t)
    if m is not None:
        S.add('ink', m, 'ink_line', dkM if len(dkM) > 1 else dkM[0])
    S.mat['ink_line'] = dict(S.mat['ink'])

    def ends(q):
        s = state(q)
        a = PA + 35 * np.array([math.cos(s[0]), math.sin(s[0])])
        b = PB + 35 * np.array([math.cos(s[1]), math.sin(s[1])])
        u = (b - a) / np.linalg.norm(b - a)
        return (*(a + u * 1.1), 49.55), (*(b - u * 1.1), 49.55)

    m = coil(*ends(ts[0]), 2.5, 0.36, 44)
    if len(ts) > 1:
        m = moved(m, coil(*ends(ts[1]), 2.5, 0.36, 44, ang=None).V)  # same point order at both ends of the shutter
    S.add('spring', m, 'steel')
    studio.studio(S)
    S.cam = cam or camera(t)
    return S


def camera(t):
    e = np.array([-196.0, -262.0, 232.0])
    to = np.array([-4.0, 76.0, 27.0])
    return dict(M=look(e, to), fov=36.0, focus=float(np.linalg.norm(e - to)), ap=0.0)
