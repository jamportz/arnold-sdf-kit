# Shot 9: how a sewing machine makes a stitch, cut open along the seam. The main shaft turns once a stitch, the hook twice.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools
from scipy.ndimage import gaussian_filter1d as gf

# x along the seam (cloth moves towards -x), y away from us, z up
ZT, ZB = 46.0, 44.2
RH = 13.2
HC = np.array([0.0, 0.0, 27.2])
ST = 3.6
CUT = 0.32
PT0 = 33.6
EYE = 3.4
DUR = 9.0
ease = lambda u: (lambda u: u * u * u * (10 - 15 * u + 6 * u * u))(np.clip(u, 0, 1))


CATCH = 0.560


HOLE = 0.282


def fm(M, ang=30):
    q = M.to_mesh()
    return Mesh(q.vert_properties[:, :3], q.tri_verts).smooth(ang)


XZ = np.array(
    [[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]]
)  # drawn in x-y, stands up in x-z, thickness runs back along y


def plate_xz(p, y0, y1, ch=0.2, seg=2, ang=26):
    m = extrude(p, y1 - y0, ch, seg, y0, ang=0)
    return Mesh(m.V @ XZ[:3, :3].T, m.F[:, ::-1]).smooth(ang)


def slab(p, y0, y1, c=0.22):
    """solid from a side-view outline, corners eased by stacking three slices"""
    import manifold3d as mf

    pts = lambda q: ringof(q.exterior) if signed(ringof(q.exterior)) > 0 else ringof(q.exterior)[::-1]
    ex = lambda q, a, b: mf.Manifold.extrude(mf.CrossSection([pts(q)]), b - a).translate([0, 0, a])
    m = ex(p.buffer(-c * 0.9), y0, y1) + ex(p.buffer(-c * 0.27), y0 + c * 0.27, y1 - c * 0.27) + ex(p, y0 + c, y1 - c)
    return m.rotate([90, 0, 0]).mirror([0, 1, 0])


@functools.lru_cache(None)
def parts():
    import manifold3d as mf

    o = {}
    # needle, point at the origin
    nd = mf.Manifold.revolve(
        mf.CrossSection(
            [
                np.array(
                    [
                        [0, 0],
                        [0.05, 0.02],
                        [0.30, 1.3],
                        [0.44, 2.5],
                        [0.46, 3.2],
                        [0.46, 26.0],
                        [0.52, 27.0],
                        [1.0, 29.2],
                        [1.02, 29.6],
                        [1.02, 44.0],
                        [0, 44.0],
                    ]
                )
            ]
        ),
        72,
    )
    eye = mf.Manifold.cylinder(3, 0.21, 0.21, 28).rotate([90, 0, 0]).translate([0, 1.5, 0])
    eye = mf.Manifold.hull(eye.translate([0, 0, EYE - 0.42]) + eye.translate([0, 0, EYE + 0.42]))
    gr = mf.Manifold.hull(mf.Manifold.cylinder(26.5, 0.17, 0.17, 20).translate([0, -0.50, EYE]))
    sc = mf.Manifold.cylinder(4, 3.2, 3.2, 96).rotate([0, 90, 0]).translate([-2, 3.42, EYE + 2.6])
    nd = nd - eye - gr - sc
    o['needle'] = (fm(nd, 24), 'steel')
    o['clamp'] = (
        lathe([(1.03, 34.6), (2.9, 34.6), (3.3, 35.0), (3.3, 41.6), (3.0, 42.0), (3.0, 90), (0, 90)], 72),
        'steel',
    )
    o['clampscrew'] = (
        lathe([(0, 0), (1.6, 0), (1.6, 2.6), (2.3, 2.8), (2.5, 3.1), (2.5, 5.6), (2.2, 5.9), (0, 6.0)], 48).xf(
            T(3.0, 0, 38.3) @ R('y', 90)
        ),
        'blued',
    )
    # hook: a sharp blade on the rim of a cup that turns round the bobbin case
    a = np.linspace(0, np.radians(228), 120)
    ro = np.full_like(a, RH)
    ri = RH - np.interp(a, [0, 0.03, 0.12, 0.42, 1.1, 3.0, 4.0], [0.03, 0.26, 0.70, 1.55, 2.1, 2.1, 0.8])
    ro = RH - np.interp(a, [0, 0.25, 0.6], [0.22, 0.03, 0])
    w = np.r_[np.c_[ro * np.sin(-a), ro * np.cos(-a)], np.c_[ri * np.sin(-a), ri * np.cos(-a)][::-1]]
    o['blade'] = (plate_xz(Polygon(w).buffer(0), 0.62, 1.62, 0.10, 2), 'steel')
    pr = lathe(
        [
            (11.9, 1.62),
            (13.0, 1.62),
            (13.15, 1.8),
            (13.15, 10.9),
            (12.6, 11.6),
            (3.2, 12.2),
            (3.2, 14.0),
            (2.6, 14.2),
            (2.6, 40.0),
            (0, 40.0),
            (0, 11.0),
            (11.4, 10.6),
            (11.9, 10.1),
            (11.9, 1.62),
        ],
        120,
    )
    cup = mf.Manifold.revolve(
        mf.CrossSection(
            [
                np.array(
                    [
                        (11.9, 1.62),
                        (13.0, 1.62),
                        (13.15, 1.8),
                        (13.15, 10.9),
                        (12.6, 11.6),
                        (3.2, 12.2),
                        (3.2, 14.0),
                        (2.6, 14.2),
                        (2.6, 40.0),
                        (0, 40.0),
                        (0, 11.0),
                        (11.4, 10.6),
                        (11.9, 10.1),
                    ]
                )[::1]
            ]
        ),
        160,
    )
    for b in (58, 148, 238):
        cup = cup - mf.Manifold.hull(
            mf.Manifold.cylinder(9, 1.9, 1.9, 32).rotate([0, 90, 0]).translate([8, 0, 4.6])
            + mf.Manifold.cylinder(9, 1.9, 1.9, 32).rotate([0, 90, 0]).translate([8, 0, 7.6])
            + mf.Manifold.cylinder(9, 1.9, 1.9, 32).rotate([0, 90, 0]).rotate([0, 0, 26]).translate([0, 0, 6.1])
        ).rotate([0, 0, b])
    wedge = mf.CrossSection(
        [
            np.array(
                [[0, 0]]
                + [[20 * math.sin(b), 20 * math.cos(b)] for b in np.linspace(np.radians(-14), np.radians(78), 24)][
                    ::-1
                ]
            )
        ]
    )
    cup = cup - mf.Manifold.extrude(wedge, 8.2).translate([0, 0, 1.0])
    Q = fm(cup, 26)
    o['cup'] = (Mesh(Q.V @ XZ[:3, :3].T, Q.F[:, ::-1], Q.N @ XZ[:3, :3].T), 'steel')
    # bobbin case, held still, open at the front to show the bobbin
    c = mf.Manifold.revolve(
        mf.CrossSection(
            [np.array([(8.55, 1.0), (9.1, 1.0), (9.3, 1.2), (9.3, 8.3), (9.1, 8.5), (0, 8.5), (0, 7.7), (8.55, 7.7)])]
        ),
        160,
    ) - mf.Manifold.cube([0.5, 5, 20]).translate([6.0, 3.0, 0]).rotate([0, 0, 18])
    Q = fm(c, 26)
    o['case'] = (Mesh(Q.V @ XZ[:3, :3].T, Q.F[:, ::-1], Q.N @ XZ[:3, :3].T), 'brass')
    fl = disc(8.3, 120)
    for i in range(6):
        fl = fl.difference(
            at(disc(1.55, 40), 5.35 * math.cos(i * np.pi / 3 + 0.3), 5.35 * math.sin(i * np.pi / 3 + 0.3))
        )
    fl = fl.difference(disc(2.2, 48))
    o['fl1'] = (plate_xz(fl, 1.25, 1.85, 0.14, 2), 'steel')
    o['fl2'] = (plate_xz(fl, 6.9, 7.5, 0.14, 2), 'steel')
    o['hub'] = (
        lathe([(2.2, 1.2), (3.0, 1.2), (3.0, 7.5), (2.2, 7.5), (2.2, 1.2)], 64).xf(XZ @ np.diag([1, -1, 1, 1.0])),
        'steel',
    )
    o['pin'] = (
        lathe([(0, 0.8), (1.6, 0.8), (1.9, 1.1), (1.9, 8.5), (0, 8.5)], 48).xf(XZ @ np.diag([1, -1, 1, 1.0])),
        'steel',
    )
    # needle plate, feed teeth, foot, stand
    pl = (
        mf.Manifold.cube([64, 22, 1.7]).translate([-32, CUT, ZB - 1.7])
        - mf.Manifold.cylinder(6, 1.15, 1.15, 40).translate([0, 0.0, ZB - 3])
        - mf.Manifold.cube([17.0, 2.6, 6]).translate([-13.5, -0.2, ZB - 3]).translate([-1.6, 0, 0])
    )
    o['plate'] = (fm(pl, 20), 'steel')
    tx = np.arange(-12.4, -2.2, 1.15)
    tooth = []
    for x in tx:
        tooth += [(x, 0), (x + 0.95, 0.62), (x + 1.15, 0)]
    o['dog'] = (
        plate_xz(
            Polygon(tooth + [(-1.8, 0), (-1.8, -2.4), (-12.6, -2.4), (-12.6, 0)]).buffer(0),
            CUT + 0.1,
            CUT + 1.9,
            0.05,
            1,
        ),
        'steel',
    )
    sole = Polygon(
        [
            (-8.2, 0),
            (7.0, 0),
            (8.6, 0.35),
            (10.0, 1.3),
            (10.9, 2.7),
            (10.2, 3.1),
            (9.2, 1.9),
            (8.0, 1.35),
            (6.6, 1.15),
            (-7.4, 1.15),
            (-8.2, 0.7),
        ]
    ).buffer(0.12)
    sl = slab(sole, CUT + 0.35, 7.6)
    slot = mf.Manifold.hull(
        mf.Manifold.cylinder(6, 1.25, 1.25, 40).translate([0, 0.2, -2])
        + mf.Manifold.cylinder(6, 1.25, 1.25, 40).translate([2.4, 0.2, -2])
    )
    sl = sl - slot
    ank = slab(
        fillet(
            Polygon(
                [
                    (-7.0, 0.9),
                    (-1.9, 0.9),
                    (-1.9, 3.2),
                    (-2.6, 5.2),
                    (-2.6, 9.4),
                    (-6.2, 9.4),
                    (-6.2, 5.2),
                    (-7.0, 3.2),
                ]
            ),
            0.5,
        ),
        3.0,
        6.8,
        0.35,
    )
    o['foot'] = (fm(sl + ank, 24), 'steel')
    o['footbar'] = (
        lathe([(0, 9.0), (2.6, 9.0), (3.0, 9.4), (3.0, 14.4), (2.6, 14.8), (1.9, 15.0), (1.9, 70), (0, 70)], 56).xf(
            T(-4.4, 4.9)
        ),
        'steel',
    )
    o['footscrew'] = (
        lathe([(0, 0), (1.3, 0), (1.3, 0.6), (2.3, 0.8), (2.5, 1.1), (2.5, 2.6), (2.2, 2.9), (0, 3.0)], 48).xf(
            T(-4.4, 2.0, 11.9) @ R('x', 90)
        ),
        'blued',
    )
    o['base'] = (extrude(at(rrect(70, 46, 4, 10), 0, 26), 7.0, 0.9, 4, 0), 'walnut')
    for i, x in enumerate((-24, 24)):
        o[f'col{i}'] = (
            lathe(
                [
                    (0, 7),
                    (3.6, 7),
                    (3.6, 8),
                    (2.3, 8.8),
                    (2.3, ZB - 3.2),
                    (3.4, ZB - 2.4),
                    (3.4, ZB - 1.7),
                    (0, ZB - 1.7),
                ],
                56,
            ).xf(T(x, 17.5)),
            'brass',
        )
    bk = unary_union([Point(0, HC[2]).buffer(6.2, quad_segs=20), sbox(-6.2, 7, 6.2, HC[2]), sbox(-10, 7, 10, 10.5)])
    bk = fillet(bk, 1.4).difference(Point(0, HC[2]).buffer(2.62, quad_segs=20))
    o['bearing'] = (plate_xz(bk, 17.5, 27, 0.4, 3), 'brass')
    fg = Polygon([(-1.5, HC[2] + 8.9), (1.5, HC[2] + 8.9), (1.5, HC[2] + 10.4), (-1.5, HC[2] + 10.4)])
    return o


def camera(sec):
    u = ease(sec / DUR)
    e = np.array([-31.0 + 9 * u, -92.0, 53.0])
    to = np.array([-0.6, 3.0, 36.0])
    return dict(M=look(e, to), fov=32.0, focus=float(np.linalg.norm(e - to)) - 3, ap=0.7)
