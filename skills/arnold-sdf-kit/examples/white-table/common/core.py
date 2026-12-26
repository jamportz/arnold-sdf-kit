# Shared geometry and scene code for the white-table tests. Units: millimetres, z up.
import numpy as np, hashlib, os, math, numba as nb
import mapbox_earcut as earcut
from shapely.geometry import Polygon, MultiPolygon, Point, box as sbox, LineString
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = HERE + '/cache'
f32 = lambda a: np.ascontiguousarray(a, np.float32)


class Mesh:
    def __init__(s, V, F, N=None, UV=None, A=None, keys=None):
        s.V = np.asarray(V, np.float64)
        s.F = np.asarray(F, np.int32)
        s.N = N
        s.UV = UV
        s.A = A or {}
        s.keys = keys

    def tri(s):
        if s.F.shape[1] == 3:
            return s.F
        return np.concatenate([s.F[:, [0, 1, 2]], s.F[:, [0, 2, 3]]])

    def xf(s, M):
        M = np.asarray(M)
        n = None if s.N is None else unit(s.N @ np.linalg.inv(M[:3, :3]))
        m = Mesh(s.V @ M[:3, :3].T + M[:3, 3], s.F if np.linalg.det(M[:3, :3]) > 0 else s.F[:, ::-1], n, s.UV, s.A)
        return m

    def smooth(s, ang=35):
        """normals split where faces meet at more than ang degrees"""
        T = s.F
        V = f32(s.V)
        c = T.shape[1]
        fn = facen(V.astype(np.float64), T)
        cn = corner(len(V), T.astype(np.int64), fn, math.cos(math.radians(ang)))
        key = np.concatenate(
            [T.reshape(-1, 1).astype(np.int64), np.round(cn.reshape(-1, 3) * 2000).astype(np.int64)], 1
        )
        h = key[:, 0] * 73856093 ^ key[:, 1] * 19349663 ^ key[:, 2] * 83492791 ^ key[:, 3] * 49979687
        _, ix, inv = np.unique(h, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        vi = T.reshape(-1)[ix]
        q = Mesh(
            s.V[vi],
            inv.reshape(-1, c).astype(np.int32),
            cn.reshape(-1, 3)[ix],
            None if s.UV is None else s.UV[vi],
            {k: a[vi] for k, a in s.A.items()},
        )
        q.vi = vi
        return q


def moved(m, V1):
    """give a smoothed mesh a second position from the unsmoothed points it came from"""
    m.keys = [m.V, np.asarray(V1, np.float64)[m.vi]]
    return m


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-20)


def facen(V, F):
    if F.shape[1] == 3:
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    else:
        n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    return n


@nb.njit(cache=True)
def corner(nv, F, fn, ca):
    c = F.shape[1]
    cnt = np.zeros(nv + 1, np.int64)
    for i in range(F.shape[0]):
        for k in range(c):
            cnt[F[i, k] + 1] += 1
    for i in range(nv):
        cnt[i + 1] += cnt[i]
    lst = np.zeros(cnt[-1], np.int64)
    pos = cnt[:-1].copy()
    for i in range(F.shape[0]):
        for k in range(c):
            lst[pos[F[i, k]]] = i
            pos[F[i, k]] += 1
    ln = np.sqrt((fn**2).sum(1)) + 1e-30
    out = np.zeros((F.shape[0], c, 3))
    for i in range(F.shape[0]):
        a = fn[i] / ln[i]
        for k in range(c):
            v = F[i, k]
            sx = 0.0
            sy = 0.0
            sz = 0.0
            for q in range(cnt[v], cnt[v + 1]):
                j = lst[q]
                if (a[0] * fn[j, 0] + a[1] * fn[j, 1] + a[2] * fn[j, 2]) / ln[j] >= ca:
                    sx += fn[j, 0]
                    sy += fn[j, 1]
                    sz += fn[j, 2]
            l = math.sqrt(sx * sx + sy * sy + sz * sz) + 1e-30
            out[i, k, 0] = sx / l
            out[i, k, 1] = sy / l
            out[i, k, 2] = sz / l
    return out


def join(ms):
    V = []
    F = []
    o = 0
    ms = [m for m in ms if m is not None]
    q = all(m.F.shape[1] == 4 for m in ms)
    for m in ms:
        V.append(m.V)
        F.append((m.F if q else m.tri()) + o)
        o += len(m.V)
    N = np.concatenate([m.N for m in ms]) if all(m.N is not None for m in ms) else None
    UV = np.concatenate([m.UV for m in ms]) if all(m.UV is not None for m in ms) else None
    ks = set.intersection(*[set(m.A) for m in ms]) if ms else []
    return Mesh(np.concatenate(V), np.concatenate(F), N, UV, {k: np.concatenate([m.A[k] for m in ms]) for k in ks})


# ---- transforms
def T(x=0, y=0, z=0):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def S(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def R(axis, deg):
    a = unit(
        np.asarray({'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis] if isinstance(axis, str) else axis, float)
    )
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4)
    M[:3, :3] = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
    return M


def align(z, x=None):
    """rotation taking +z to z"""
    z = unit(np.asarray(z, float))
    a = np.array([1.0, 0, 0]) if x is None else np.asarray(x, float)
    a = a - z * (a @ z)
    if np.linalg.norm(a) < 1e-6:
        a = np.array([0, 1.0, 0])
        a = a - z * (a @ z)
    a = unit(a)
    M = np.eye(4)
    M[:3, 0] = a
    M[:3, 1] = np.cross(z, a)
    M[:3, 2] = z
    return M


# ---- solids
def ringof(c):
    c = np.asarray(c.coords if hasattr(c, 'coords') else c, float)[:, :2]
    if np.allclose(c[0], c[-1]):
        c = c[:-1]
    return c


def offs(r):
    """inward direction at each corner of a ring, scaled so walls move by one unit"""
    a = np.roll(r, 1, 0)
    b = np.roll(r, -1, 0)
    d0 = unit(r - a)
    d1 = unit(b - r)
    n0 = np.stack([-d0[:, 1], d0[:, 0]], 1)
    n1 = np.stack([-d1[:, 1], d1[:, 0]], 1)
    m = n0 + n1
    return m / np.maximum((1 + (n0 * n1).sum(1, keepdims=True)), 0.35)


def extrude(p, h=0, ch=0.3, seg=2, z0=0.0, bottom=True, ang=30, pr=None):
    """plate from a 2-D outline, edges rounded by ch"""
    if isinstance(p, MultiPolygon):
        return join([extrude(q, h, ch, seg, z0, bottom, ang, pr) for q in p.geoms])
    ext = ringof(p.exterior)
    if signed(ext) < 0:
        ext = ext[::-1]
    rs = [ext] + [(lambda q: q[::-1] if signed(q) > 0 else q)(ringof(i)) for i in p.interiors]
    ch = min(ch, h * 0.49) if pr is None else 0.1
    t = np.linspace(0, np.pi / 2, seg + 1)
    prof = [
        (
            (ch * (1 - math.sin(a)), h - ch + ch * math.sin(a))
            if 0
            else (ch - ch * math.cos(a), h - ch + ch * math.sin(a))
        )
        for a in t
    ]
    if ch <= 0:
        prof = [(0, h)]
    low = [(o, h - z) for o, z in prof[::-1]] if bottom else [(0, 0)]
    pr = pr or low + prof
    V = []
    F = []
    o = 0
    caps = ([], [])
    for r in rs:
        d = offs(r)
        n = len(r)
        for off, z in pr:
            V.append(np.c_[r + d * off, np.full(n, z + z0)])
        i = np.arange(n)
        j = (i + 1) % n
        for k in range(len(pr) - 1):
            F.append(np.stack([o + k * n + i, o + k * n + j, o + (k + 1) * n + j, o + (k + 1) * n + i], 1))
        caps[0].append((o, n))
        caps[1].append((o + (len(pr) - 1) * n, n))
        o += len(pr) * n
    V = np.concatenate(V)
    Q = np.concatenate(F)
    T3 = [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
    for w, cap in enumerate(caps):
        if w == 0 and not bottom:
            continue
        ids = np.concatenate([np.arange(a, a + n) for a, n in cap])
        ends = np.cumsum([n for _, n in cap]).astype(np.uint32)
        t3 = earcut.triangulate_float64(V[ids, :2], ends).reshape(-1, 3).astype(np.int64)
        t3 = ids[t3]
        n = facen(V, t3)[:, 2]
        flip = (n < 0) if w == 1 else (n > 0)
        t3[flip] = t3[flip][:, ::-1]
        T3.append(t3)
    m = Mesh(V, np.concatenate(T3))
    return m.smooth(ang) if ang else m


def signed(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def lathe(prof, n=96, ang=30, close=False):
    """turned part from (radius, z) points running up the outside"""
    p = np.asarray(prof, float)
    a = np.arange(n) * 2 * np.pi / n
    V = np.stack([p[:, 0:1] * np.cos(a), p[:, 0:1] * np.sin(a), np.repeat(p[:, 1:2], n, 1)], 2).reshape(-1, 3)
    k = len(p)
    i, j = np.meshgrid(np.arange(k if close else k - 1), np.arange(n), indexing='ij')
    j2 = (j + 1) % n
    i2 = (i + 1) % k
    Q = np.stack([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j], 2).reshape(-1, 4)
    m = Mesh(V, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]))
    a = np.linalg.norm(facen(m.V, m.F), axis=1)
    m.F = m.F[a > 1e-12]
    return m.smooth(ang) if ang else m


def rod(r, h, ch=0.2, n=48, z0=0.0, ang=30):
    ch = min(ch, r * 0.6, h * 0.45)
    c = ch * (1 - 0.7071)
    return lathe(
        [
            (0, z0),
            (r - ch, z0),
            (r - c, z0 + c),
            (r, z0 + ch),
            (r, z0 + h - ch),
            (r - c, z0 + h - c),
            (r - ch, z0 + h),
            (0, z0 + h),
        ],
        n,
        ang,
    )


def ball(r, n=48):
    t = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1)
    return lathe(np.c_[r * np.cos(t), r * np.sin(t)], n, 60)


def tube(P, r, n=16, cap=True, closed=False, ang=50):
    P = np.asarray(P, float)
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    t = unit(np.gradient(P, axis=0)) if not closed else unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    u = np.zeros_like(P)
    a = np.array([0, 0, 1.0]) if abs(t[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    u[0] = unit(a - t[0] * (a @ t[0]))
    for i in range(1, len(P)):
        w = u[i - 1] - t[i] * (u[i - 1] @ t[i])
        u[i] = unit(w)
    v = np.cross(t, u)
    s = np.arange(n) * 2 * np.pi / n
    V = (
        P[:, None]
        + r[:, None, None] * (u[:, None] * np.cos(s)[None, :, None] + v[:, None] * np.sin(s)[None, :, None])
    ).reshape(-1, 3)
    k = len(P)
    i, j = np.meshgrid(np.arange(k if closed else k - 1), np.arange(n), indexing='ij')
    j2 = (j + 1) % n
    i2 = (i + 1) % k
    Q = np.stack([i * n + j, i * n + j2, i2 * n + j2, i2 * n + j], 2).reshape(-1, 4)
    F = [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
    if cap and not closed:
        V = np.concatenate([V, P[:1], P[-1:]])
        c = len(V) - 2
        q = np.arange(n)
        F += [
            np.stack([np.full(n, c), (q + 1) % n, q], 1),
            np.stack([np.full(n, c + 1), (k - 1) * n + q, (k - 1) * n + (q + 1) % n], 1),
        ]
    m = Mesh(V, np.concatenate(F))
    return m.smooth(ang) if ang else m


def rrect(w, d, r, n=8):
    r = min(r, w * 0.499, d * 0.499)
    return sbox(-w / 2 + r, -d / 2 + r, w / 2 - r, d / 2 - r).buffer(r, quad_segs=n)


def rbox(w, d, h, r=1.0, ch=0.4, seg=3, z0=0.0):
    return extrude(rrect(w, d, r), h, ch, seg, z0)


def disc(r, n=96):
    a = np.arange(n) * 2 * np.pi / n
    return Polygon(np.c_[r * np.cos(a), r * np.sin(a)])


def at(p, x, y, rot=0, origin=(0, 0)):
    return affinity.translate(affinity.rotate(p, rot, origin=origin), x, y)


def involute(N, m, pa=20.0, add=1.0, ded=1.25, k=10, fil=0.38, back=0.0):
    """outline of a spur gear"""
    rp = N * m / 2
    rb = rp * math.cos(math.radians(pa))
    ra = rp + add * m
    rf = max(rp - ded * m, rb * 0.2)
    inv = lambda a: math.tan(a) - a
    ip = inv(math.radians(pa))
    half = np.pi / (2 * N) - back / (2 * rp)
    rs = np.linspace(max(rb, rf), ra, k)
    ang = [half + ip - inv(math.acos(min(1, rb / r))) for r in rs]
    pts = []
    for i in range(N):
        c = 2 * np.pi * i / N
        L = [(r, c - a) for r, a in zip(rs, ang)]
        U = [(r, c + a) for r, a in zip(rs[::-1], ang[::-1])]
        if rb > rf:
            L = [(rf, c - ang[0] - 0.0)] + L
            U = U + [(rf, c + ang[0])]
        pts += L + U
    p = np.array([(r * math.cos(a), r * math.sin(a)) for r, a in pts])
    g = Polygon(p).buffer(0)
    if fil:
        g = (
            g.buffer(fil * m, quad_segs=5)
            .buffer(-fil * m, quad_segs=5)
            .buffer(-0.06 * m, quad_segs=4)
            .buffer(0.06 * m, quad_segs=4)
        )
    return g.simplify(m * 0.002)


# ---- scenes
class Scene:
    def __init__(s):
        s.obj = []
        s.mat = {}
        s.lights = []
        s.cam = None
        s.extra = []
        s.opt = {}

    def add(s, name, mesh, mat, M=None, **kw):
        s.obj.append(dict(name=name, mesh=mesh, mat=mat, M=np.eye(4) if M is None else M, **kw))
        return s.obj[-1]


def wtm(m):
    os.makedirs(CACHE, exist_ok=True)
    V = f32(m.V if m.keys is None else np.stack(m.keys))
    nk = 1 if m.keys is None else len(m.keys)
    parts = [np.ascontiguousarray(m.F, np.uint32).tobytes(), V.tobytes()]
    if m.N is not None:
        parts.append(f32(m.N if np.ndim(m.N) == 3 or nk == 1 else np.stack([m.N] * nk)).tobytes())
    if m.UV is not None:
        parts.append(f32(m.UV).tobytes())
    for k, a in m.A.items():
        a = f32(a)
        d = 1 if a.ndim == 1 else a.shape[1]
        parts.append(k.encode().ljust(32, b'\0') + np.int32(d).tobytes() + a.tobytes())
    b = np.array(
        [0x314D5457, len(m.V), len(m.F), m.F.shape[1], nk, m.N is not None, m.UV is not None, len(m.A)], np.int32
    ).tobytes() + b''.join(parts)
    fn = 'cache/' + hashlib.md5(b).hexdigest()[:16] + '.wtm'
    p = HERE + '/' + fn
    if not os.path.exists(p):
        open(p, 'wb').write(b)
    return fn


class Vol:
    """a density grid for wt_volume: v (z,y,x) between 0 and 1, cell size, lower corner"""

    def __init__(s, v, h, corner, step=0.0):
        s.v = v
        s.h = h
        s.c = corner
        s.step = step
        s.keys = None

    def write(s):
        q = np.clip(np.round(np.sqrt(np.clip(s.v, 0, 1)) * 255), 0, 255).astype(np.uint8)
        b = (
            np.array([0x4C4F5457, q.shape[2], q.shape[1], q.shape[0]], np.int32).tobytes()
            + np.array([s.h, *s.c], np.float32).tobytes()
            + q.tobytes()
        )
        fn = 'cache/' + hashlib.md5(b).hexdigest()[:16] + '.wtv'
        p = HERE + '/' + fn
        os.makedirs(HERE + '/cache', exist_ok=True)
        if not os.path.exists(p):
            open(p, 'wb').write(b)
        return fn


class Curves:
    """many thin fibres: P is (curves, points, 3), or a list of keys; r per point; A one value per curve"""

    def __init__(s, P, r, A=None, keys=None):
        s.P = np.asarray(P, np.float32)
        s.r = np.broadcast_to(
            np.asarray(r, np.float32) if np.ndim(r) != 1 else np.asarray(r, np.float32)[:, None], s.P.shape[:2]
        )
        s.A = A or {}
        s.keys = keys


def wtc(c):
    n, k = c.P.shape[:2]
    K = [c.P] if c.keys is None else c.keys
    ext = lambda P: np.concatenate([2 * P[:, :1] - P[:, 1:2], P, 2 * P[:, -1:] - P[:, -2:-1]], 1).astype(np.float32)
    r = np.concatenate([c.r[:, :1], c.r, c.r[:, -1:]], 1).astype(np.float32)
    b = (
        np.array([0x31435457, n, n * (k + 2), len(K), 0, 0, 0, len(c.A)], np.int32).tobytes()
        + np.full(n, k + 2, np.uint32).tobytes()
        + b''.join(ext(np.asarray(P)).tobytes() for P in K)
        + r.tobytes()
    )
    for nm, a in c.A.items():
        a = f32(a)
        d = 1 if a.ndim == 1 else a.shape[1]
        b += nm.encode().ljust(32, b'\0') + np.int32(d).tobytes() + a.tobytes()
    fn = 'cache/' + hashlib.md5(b).hexdigest()[:16] + '.wtc'
    p = HERE + '/' + fn
    if not os.path.exists(p):
        open(p, 'wb').write(b)
    return fn


num = lambda x: ('%.7g' % x)


def val(v):
    if isinstance(v, bool):
        return 'on' if v else 'off'
    if isinstance(v, (int, np.integer)):
        return str(v)
    if isinstance(v, (float, np.floating)):
        return num(v)
    if isinstance(v, str):
        return v if v.startswith('=') is False and v.startswith('@') is False else v[1:]
    return ' '.join(num(x) for x in np.ravel(v))


def mats(M):
    Ms = M if isinstance(M, (list, tuple)) else [M]
    return (
        f"matrix 1 {len(Ms)} MATRIX\n" + '\n'.join(' '.join(num(x) for x in np.asarray(m).T.ravel()) for m in Ms)
        if len(Ms) > 1
        else 'matrix\n' + ' '.join(num(x) for x in np.asarray(Ms[0]).T.ravel())
    )


def look(eye, to, up=(0, 0, 1)):
    eye = np.asarray(eye, float)
    z = unit(eye - np.asarray(to, float))
    x = unit(np.cross(up, z))
    M = np.eye(4)
    M[:3, 0] = x
    M[:3, 1] = np.cross(z, x)
    M[:3, 2] = z
    M[:3, 3] = eye
    return M


def node(kind, name, **p):
    s = [kind, '{', f' name {name}']
    for k, v in p.items():
        if k == 'matrix':
            s.append(' ' + mats(v))
            continue
        if k == 'raw':
            s.append(v)
            continue
        s.append(f' {k} {val(v)}')
    return '\n'.join(s) + '\n}\n'


def ass(
    sc,
    path,
    out,
    res=(1080, 1080),
    aa=5,
    depth=(3, 6, 12),
    region=None,
    shutter=(0.0, 0.5),
    denoise=True,
    threads=0,
    gi=(3, 2, 2),
    aovs=(),
    extra='',
):
    o = []
    c = sc.cam
    w, h = res
    op = dict(
        AA_samples=aa,
        GI_diffuse_samples=gi[0],
        GI_specular_samples=gi[1],
        GI_transmission_samples=gi[2],
        GI_total_depth=max(depth) + 2,
        GI_diffuse_depth=depth[0],
        GI_specular_depth=depth[1],
        GI_transmission_depth=depth[2],
        xres=w,
        yres=h,
        pixel_aspect_ratio=1.0,
        camera='shotcam',
        meters_per_unit=0.001,
        texture_max_memory_MB=8192.0,
        ignore_motion=False,
        threads=threads,
        abort_on_license_fail=True,
        abort_on_error=True,
        AA_sample_clamp=20.0,
        indirect_specular_blur=1.0,
    )
    op.update(sc.opt)
    if region:
        op.update(region_min_x=region[0], region_min_y=region[1], region_max_x=region[2], region_max_y=region[3])
    outs = ['"RGBA RGBA flt drv"'] + [f'"{a} {t} {f} drv"' for a, t, f in aovs]
    o.append(
        'options\n{\n name options\n outputs %d 1 STRING\n  %s\n%s\n}\n'
        % (len(outs), '\n  '.join(outs), '\n'.join(f' {k} {val(v)}' for k, v in op.items()))
    )
    o.append(node('gaussian_filter', 'flt', width=2.0))
    o.append(
        node(
            'driver_exr',
            'drv',
            filename='"%s"' % out,
            compression='zips',
            half_precision=False,
            color_space='""',
            **({'input': 'oidn'} if denoise else {}),
        )
    )
    if denoise:
        o.append(node('imager_denoiser_oidn', 'oidn'))
    o.append(
        node(
            'persp_camera',
            'shotcam',
            matrix=c['M'],
            fov=c['fov'],
            near_clip=c.get('near', 0.01),
            far_clip=1e6,
            focus_distance=c.get('focus', 500.0),
            aperture_size=c.get('ap', 0.0),
            aperture_blades=c.get('blades', 9),
            aperture_rotation=12.0,
            shutter_start=shutter[0],
            shutter_end=shutter[1],
            shutter_type='box',
            motion_start=0.0,
            motion_end=1.0,
        )
    )
    for L in sc.lights:
        L = dict(L)
        o.append(node(L.pop('kind'), L.pop('name'), **L))
    for k, m in sc.mat.items():
        m = dict(m)
        pre = m.pop('pre', '')
        pv = m.pop('pv', None)
        o.append(pre)
        o.append(node(m.pop('kind', 'openpbr_surface'), k, **m))
    for e in sc.extra:
        o.append(e)
    for b in sc.obj:
        b = dict(b)
        m = b.pop('mesh')
        if isinstance(m, Vol):
            q = dict(filename='"%s"' % m.write(), matrix=b.pop('M'), shader=b.pop('mat'), step=float(m.step))
            n = b.pop('name')
            b.pop('pv', None)
            q.update(b)
            o.append(node('wt_volume', n, **q))
            continue
        cu = isinstance(m, Curves)
        q = dict(
            filename='"%s"' % (m if isinstance(m, str) else wtc(m) if cu else wtm(m)),
            matrix=b.pop('M'),
            shader=b.pop('mat'),
        )
        n = b.pop('name').replace('.', '_').replace('-', 'm')
        b.pop('pv', None)
        q.update(b)
        o.append(node('wt_curves' if cu else 'wt_mesh', n, **q))
    o.append(extra)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write('\n'.join(o))


def blur(a, b):
    """scene a with motion towards scene b, one frame later: the camera shutter is open for the first half of that"""
    B = {o['name']: o for o in b.obj}
    for o in a.obj:
        q = B.get(o['name'])
        if q is None:
            continue
        m, n = o['mesh'], q['mesh']
        Mo, Mn = [x[0] if isinstance(x, (list, tuple)) else x for x in (o['M'], q['M'])]
        if not np.allclose(Mo, Mn, atol=1e-9):
            o['M'] = [Mo, Mn]
        if isinstance(m, Curves) and isinstance(n, Curves) and m is not n and m.keys is None and len(m.P) == len(n.P):
            P = n.P
            k = m.P.shape[1]
            P = (
                P[:, :k] if P.shape[1] >= k else np.concatenate([P, np.repeat(P[:, -1:], k - P.shape[1], 1)], 1)
            )  # points are counted from the fixed end
            if not np.array_equal(P, m.P):
                c = Curves(m.P, m.r, m.A, [m.P, P])
                o['mesh'] = c
        elif (
            isinstance(m, Mesh)
            and isinstance(n, Mesh)
            and m is not n
            and m.keys is None
            and m.V.shape == n.V.shape
            and m.F.shape == n.F.shape
            and not np.array_equal(m.V, n.V)
        ):
            o['mesh'] = Mesh(m.V, m.F, [m.N, n.N] if m.N is not None else None, m.UV, m.A, [m.V, n.V])
    if a.cam and b.cam and not np.allclose(a.cam['M'], b.cam['M']):
        a.cam = dict(a.cam, M=[a.cam['M'], b.cam['M']])
    return a


# ---- small hardware
def screw(r=2.4, h=1.5, slot=0.55, dome=0.35, n=56):
    """slotted head sitting on z=0, axis up"""
    c = disc(r, n)
    sl = sbox(-r * 1.2, -slot / 2, r * 1.2, slot / 2)
    top = c.difference(sl)
    g = [extrude(top, h, 0.18, 2, 0, True)]
    g.append(extrude(c.buffer(-0.02), h * 0.55, 0, 1, 0, False))
    return join([m if m.N is not None else m.smooth() for m in g])


def taper(a, b, ra, rb, n=40):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return unary_union(
        [Point(*a).buffer(ra, quad_segs=n // 4)] + [Point(*b).buffer(rb, quad_segs=n // 4)]
    ).convex_hull


def fillet(p, r):
    return p.buffer(-r, quad_segs=8).buffer(2 * r, quad_segs=8).buffer(-r, quad_segs=8)


def coil(a, b, R, wire, turns, n=22, hook=True, m=8, ang=50):
    """tension spring between two points, hooks at both ends"""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    L = np.linalg.norm(b - a)
    M = T(*a) @ align(b - a)
    e = min(R * 1.6, L * 0.12)
    k = int(turns * n)
    t = np.linspace(0, 1, k)
    q = np.c_[R * np.cos(2 * np.pi * turns * t), R * np.sin(2 * np.pi * turns * t), e + (L - 2 * e) * t]
    h = np.linspace(0, 1, 14)[:-1]
    s = np.c_[R * h**0.7, 0 * h, e * h]
    f = np.c_[
        R * np.cos(2 * np.pi * turns) * (1 - h[::-1]) * 0 + q[-1, 0] * (1 - np.linspace(0, 1, 14)[1:] ** 1.4),
        q[-1, 1] * (1 - np.linspace(0, 1, 14)[1:] ** 1.4),
        L - e + e * np.linspace(0, 1, 14)[1:],
    ]
    P = np.concatenate([s, q, f])
    return tube(P @ M[:3, :3].T + M[:3, 3], wire, m, ang=ang)


def text(s, size, font='DejaVu Serif', weight='normal', style='normal'):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties

    ps = [
        Polygon(q)
        for q in TextPath(
            (0, 0), s, size=size, prop=FontProperties(family=font, weight=weight, style=style)
        ).to_polygons()
        if len(q) > 3
    ]
    out = None
    for q in sorted(ps, key=lambda q: -q.area):
        q = q.buffer(0)
        out = q if out is None else (out.difference(q) if out.contains(q.representative_point()) else out.union(q))
    b = out.bounds
    return affinity.translate(out, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)


def helical(poly, h, twist, n=12, ch=0.3):
    """gear outline extruded with a twist, twist in radians over the height"""
    ext = ringof(poly.exterior)
    ext = ext[::-1] if signed(ext) < 0 else ext
    d = offs(ext)
    zs = np.r_[0, np.linspace(ch, h - ch, n), h]
    of = np.r_[ch, np.zeros(n), ch]
    V = []
    m = len(ext)
    for z, o in zip(zs, of):
        a = twist * (z / h - 0.5)
        q = ext + d * o
        V.append(
            np.c_[q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a), q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a), np.full(m, z)]
        )
    V = np.concatenate(V)
    i = np.arange(m)
    j = (i + 1) % m
    F = [np.stack([k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i], 1) for k in range(len(zs) - 1)]
    Q = np.concatenate(F)
    F = [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
    inner = []
    t = earcut.triangulate_float64(ext, np.array([m], np.uint32)).reshape(-1, 3).astype(np.int64)
    n0 = facen(np.c_[ext, np.zeros(m)], t)[:, 2]
    t[n0 < 0] = t[n0 < 0][:, ::-1]
    F += [t[:, ::-1], t + (len(zs) - 1) * m]
    return Mesh(V, np.concatenate(F)).smooth(30)


def worm(r, add, ded, lead, starts, L, n=160, m=420):
    z = np.linspace(-L / 2, L / 2, m)
    a = np.arange(n) * 2 * np.pi / n
    A, Z = np.meshgrid(a, z)
    ph = (Z / lead * starts - A * starts / (2 * np.pi)) % 1
    x = np.abs(ph - 0.5) * 2
    w = np.clip((x - 0.30) / 0.40, 0, 1)
    w = w * w * (3 - 2 * w)
    e = np.clip((L / 2 - np.abs(Z)) / 1.2, 0, 1)
    rr = (r - ded) + (add + ded) * w * e
    V = np.stack([rr * np.cos(A), rr * np.sin(A), Z], 2).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing='ij')
    j2 = (j + 1) % n
    Q = np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], 2).reshape(-1, 4)
    q = np.arange(n)
    V = np.concatenate([V, [[0, 0, -L / 2], [0, 0, L / 2]]])
    c = len(V) - 2
    F = np.concatenate(
        [
            Q[:, [0, 1, 2]],
            Q[:, [0, 2, 3]],
            np.stack([np.full(n, c), (q + 1) % n, q], 1),
            np.stack([np.full(n, c + 1), (m - 1) * n + q, (m - 1) * n + (q + 1) % n], 1),
        ]
    )
    return Mesh(V, F).smooth(40)
