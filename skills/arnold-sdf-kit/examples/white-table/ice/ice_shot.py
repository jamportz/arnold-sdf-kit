# Shot 5: an ice cube with an old key frozen inside melts on the table.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, ice_sim as I, functools
from studio import quad
from oslib import *
from scipy import ndimage as nd
from skimage import measure

L0 = 32.0


def sdf_mesh(f, lo, hi, h, ang=None):
    lo = np.asarray(lo, float)
    n = np.ceil((np.asarray(hi) - lo) / h).astype(int) + 1
    g = [lo[i] + np.arange(n[i]) * h for i in range(3)]
    X, Y, Z = np.meshgrid(*g, indexing='ij')
    v = f(X, Y, Z)
    return iso(v, lo, h)


def iso(v, lo, h):
    V, F, _, _ = measure.marching_cubes(v.astype(np.float32), 0.0, spacing=(h, h, h))
    G = np.gradient(v, h)
    p = V / h
    N = unit(np.stack([nd.map_coordinates(g, p.T, order=1, mode='nearest') for g in G], 1))
    return Mesh(V + np.asarray(lo), F, N)


smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
smax = lambda a, b, k: -smin(-a, -b, k)


def key_sdf(X, Y, Z, rough=True):
    """old lever key, 37 mm, lying along z with the bit at the bottom, flat in x-z"""
    if True:
        r = np.hypot(X, Y)
        zz = Z - 30.8
        ro = np.hypot(X / 1.12, zz)
        ring = np.sqrt((np.hypot(ro - 5.0, 0)) ** 2 + (Y * 1.05) ** 2) - 1.28
        ring = np.sqrt(np.maximum(np.abs(ro - 5.0) - 0.55, 0) ** 2 + np.maximum(np.abs(Y) - 0.55, 0) ** 2) - 0.72
        cusp = np.minimum(
            np.hypot(np.hypot(X, zz + 3.9), Y) - 1.15,
            np.minimum(
                np.hypot(np.hypot(X - 3.6, zz - 1.6), Y) - 1.0, np.hypot(np.hypot(X + 3.6, zz - 1.6), Y) - 1.0
            ),
        )
        d = smin(ring, cusp, 0.9)
        sh = np.maximum(r - (1.42 + 0.16 * np.clip((Z - 2) / 22, 0, 1)), np.maximum(Z - 25.6, -Z))
        col = np.full_like(X, 9.0)
        for z0, rr, t in ((24.9, 2.35, 0.62), (23.2, 1.95, 0.42), (21.9, 2.2, 0.5), (6.9, 1.85, 0.34)):
            col = np.minimum(
                col, np.hypot(np.maximum(r - rr + 0.35, 0), np.maximum(np.abs(Z - z0) - t + 0.3, 0)) - 0.33
            )
        tip = np.sqrt(X**2 + Y**2 + (Z - 0.3) ** 2) - 1.42
        d = smin(smin(d, sh, 0.8), col, 0.35)
        d = smin(d, tip, 0.3)
        bit = np.maximum(np.maximum(np.abs(Y) - 0.62, np.abs(X - 4.4) - 3.6), np.abs(Z - 3.9) - 2.55)
        cut = np.minimum(
            np.maximum(np.abs(Z - 3.9) - 0.42, 4.6 - X),
            np.minimum(
                np.maximum(np.abs(Z - 5.75) - 0.5, 5.6 - X),
                np.maximum(np.maximum(np.abs(X - 4.0) - 0.42, np.abs(Z - 1.6) - 1.05), -9.0),
            ),
        )
        bit = smax(bit, -cut, 0.18)
        d = smin(d, bit, 0.35)
        if not rough:
            return d
        h = nd.gaussian_filter(np.random.default_rng(5).normal(size=X.shape), 4.0)
        return d + h / h.std() * 0.022


@functools.lru_cache(None)
def key():
    m = sdf_mesh(key_sdf, (-8.6, -3.2, -1.9), (9.0, 3.2, 38.4), 0.11)
    return Mesh(m.V * KS, m.F, m.N)


KS = 0.88
TILT = 40.0
AZ = -42.0
KP = np.array(
    [-6.0 * math.cos(math.radians(42.0)), 6.0 * math.sin(math.radians(42.0)), 1.86]
)  # size, lean, direction, where the bottom end stands


def key_pose(u=0.0):
    return T(*KP) @ R('z', AZ) @ R('y', TILT) @ R('z', 135.0)


def bubbles():
    rng = np.random.default_rng(12)
    c = np.array([0.6, -0.4, 13.5])
    out = []
    d = unit(rng.normal(size=(2600, 3)))
    r = 9.5 * rng.random(2600) ** 0.62
    p = c + d * r[:, None] * np.array([1.0, 1.0, 1.12])
    out += [(q, s, None, 1.0) for q, s in zip(p, 0.05 + 0.16 * rng.random(2600) ** 3 + 0.05 * rng.random(2600))]
    d = unit(rng.normal(size=(420, 3)))
    r = 4.5 + 8.0 * rng.random(420)
    p = c + d * r[:, None]
    out += [(q, 0.055 + 0.07 * rng.random(), v, 4 + 16 * rng.random()) for q, v in zip(p, d)]
    p = np.c_[rng.uniform(-12, 12, 26), rng.uniform(-12, 12, 26), rng.uniform(4, 27, 26)]
    out += [(q, 0.22 + 0.42 * rng.random() ** 2, None, 1.0) for q in p]
    return out


@functools.lru_cache(None)
def _bub():
    return bubbles()


def ico(n):
    import trimesh

    m = trimesh.creation.icosphere(subdivisions=n)
    return m.vertices, m.faces


_ic = [ico(1), ico(2), ico(3)]


def bubble_mesh(phi, h):
    B = _bub()
    P = np.array([b[0] for b in B])
    n = phi.shape
    q = np.stack([P[:, 2] / h - 0.5, P[:, 1] / h + n[1] / 2 - 0.5, P[:, 0] / h + n[2] / 2 - 0.5])
    d = nd.map_coordinates(phi, q, order=1, mode='nearest')
    V = []
    F = []
    o = 0
    NN = []
    K = _kd()
    for (c, r, ax, el), di in zip(B, d):
        if di > -r * (1.0 if ax is None else 2.2) - 0.03 or K.query(c)[0] < r + 0.25:
            continue
        v, f = _ic[0 if r < 0.12 else 1 if r < 0.3 else 2]
        nn = v
        if ax is not None:
            M = align(ax)[:3, :3]
            w = v * np.array([1, 1, el])
            nn = unit(v / np.array([1, 1, el])) @ M.T
            w = w @ M.T
        else:
            w = v
        V.append(c + w * r)
        NN.append(nn)
        F.append(f + o)
        o += len(v)
    return Mesh(np.concatenate(V), np.concatenate(F), np.concatenate(NN)) if V else None


@functools.lru_cache(None)
def _kd():
    from scipy.spatial import cKDTree

    k = key()
    return cKDTree(k.xf(key_pose(0)).V[::7])


def cracks(phi, h):
    rng = np.random.default_rng(3)
    out = []
    for c, nrm, R_ in (((9.0, 5.0, 17.0), (1, 0.75, 0.15), 5.5), ((-9.0, 4.0, 9.0), (0.9, 0.5, 0.4), 4.2)):
        n, m = 26, 64
        a = np.arange(m) * 2 * np.pi / m
        r = np.linspace(0, 1, n)
        e = 1 + 0.22 * np.sin(3 * a + rng.random() * 6) + 0.12 * np.sin(7 * a + rng.random() * 6)
        X = r[:, None] * np.cos(a) * e * R_
        Y = r[:, None] * np.sin(a) * e * R_
        bow = 0.09 * (X**2 - 0.4 * Y**2) / R_ + 0.35 * np.sin(X * 0.5 + 1) * np.sin(Y * 0.4)
        M = align(nrm)[:3, :3]
        th = 0.022 * np.sqrt(np.maximum(1 - r**2, 0))[:, None] + 0.0005
        P = []
        for s in (1, -1):
            P.append((np.stack([X, Y, bow + s * th], 2) @ M.T + np.array(c)).reshape(-1, 3))
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
        j2 = (j + 1) % m
        Q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], 2).reshape(-1, 4)
        P = np.concatenate(P)
        q = np.stack([P[:, 2] / h - 0.5, P[:, 1] / h + phi.shape[1] / 2 - 0.5, P[:, 0] / h + phi.shape[2] / 2 - 0.5])
        d = nd.map_coordinates(phi, q, order=1, mode='nearest')
        F = np.concatenate([Q, Q[:, ::-1] + n * m])
        ok = (d[F] < -0.35).all(1)
        if ok.sum() > 40:
            out.append(Mesh(P, F[ok]).smooth(60))
    return out


def film(f):
    """one film frame of the melt, saved small"""
    z = np.load(I.D + f'film/f_{f:03d}.npz')
    a = np.full(tuple(z['shape']), float(z['h']) * 6, np.float32)
    i, j, k = z['at']
    b = z['phi'].astype(np.float32) * (6 * float(z['h']) / 32000)
    a[i : i + b.shape[0], j : j + b.shape[1], k : k + b.shape[2]] = b
    return (a, float(z['h'])), (z['H'].astype(np.float32), z['psi'].astype(np.float32))


def ice_field(i, keyfree=False):
    if isinstance(i, tuple):
        return i
    k = int(i)
    phi, h = I.field(k)
    w = i - k
    if w > 1e-3:
        phi = phi * (1 - w) + I.field(k + 1)[0] * w
    n = phi.shape
    X = (np.arange(n[2]) + 0.5 - n[2] / 2) * h
    Y = (np.arange(n[1]) + 0.5 - n[1] / 2) * h
    Z = (np.arange(n[0]) + 0.5) * h
    return phi, h


def ice_mesh(phi, h):
    n = phi.shape
    v = np.concatenate([np.full((1,) + n[1:], 3 * h, np.float32), phi]).transpose(2, 1, 0)
    v = np.maximum(v, (0.04 - (np.arange(v.shape[2]) - 0.5) * h)[None, None])
    s = np.nonzero((v < h).any(axis=(1, 2)))[0]
    a, b = max(s[0] - 3, 0), s[-1] + 4
    w = v[a:b, a:b]
    m = iso(nd.gaussian_filter(w, 0.6), ((a + 0.5 - n[2] / 2) * h, (a + 0.5 - n[1] / 2) * h, -0.5 * h), h)
    return m


def pud(i):
    k = int(i)
    a, b = I.pud(k)
    w = i - k
    if w > 1e-3:
        c, d = I.pud(k + 1)
        a, b = a * (1 - w) + c * w, b * (1 - w) + d * w
    return a, b


def water_mesh(H_, psi):
    n = I.NP
    hp = I.HP
    g = (np.arange(n) - n // 2) * hp
    X, Y = np.meshgrid(g, g)
    keep = psi < 2.2 * hp
    Hs = np.where(psi < 0, nd.gaussian_filter(H_, 0.7) * 0.0 + H_, H_)
    V = np.stack([X, Y, Hs], 2).reshape(-1, 3)
    q = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]
    j, i_ = np.nonzero(q)
    a = j * n + i_
    F = np.stack([a, a + 1, a + n + 1, a + n], 1)
    used = np.unique(F)
    mp = np.zeros(n * n, int)
    mp[used] = np.arange(len(used))
    gy, gx = np.gradient(nd.gaussian_filter(Hs, 0.8), hp)
    N = unit(np.stack([-gx, -gy, np.ones_like(gx)], 2)).reshape(-1, 3)
    return Mesh(V[used], mp[F], N[used])


def materials(S):
    m = S.mat
    studio.materials(S)
    air = dict(base_weight=0.0, transmission_weight=1.0, specular_roughness=0.0, caustics=True)
    m['ice'] = dict(
        air,
        specular_ior=1.31,
        transmission_color=(0.70, 0.875, 0.935),
        transmission_depth=52.0,
        dielectric_priority=4,
        specular_roughness=0.012,
        pv=None,
    )
    m['water'] = dict(
        air, specular_ior=1.333, transmission_color=(0.93, 0.97, 0.98), transmission_depth=60.0, dielectric_priority=2
    )
    m['air'] = dict(air, specular_ior=1.0, dielectric_priority=8)
    for k, s in enumerate((0.012, 0.045, 0.14)):
        m[f'core{k}'] = dict(
            air,
            specular_ior=1.31,
            transmission_color=(0.86, 0.93, 0.955),
            transmission_depth=70.0,
            transmission_scatter=(s * 70 * 0.9,) * 3,
            transmission_scatter_anisotropy=0.35,
            dielectric_priority=5 + k,
        )
    PAT = 'shader pat(int what=0, output color result=0){ point p=transform("object",P); float n=.5+.5*(float)noise("snoise",p*.55)+.3*(float)noise("snoise",p*2.1)+.18*(float)noise("snoise",p*6.5); float a=smoothstep(.45,1.0,n); float dk=smoothstep(.62,.9,(float)noise("perlin",p*3.3+vector(4,7,1))); if(what==0) result=mix(mix(color(.62,.42,.18),color(.27,.16,.075),a),color(.05,.034,.022),dk*.8); else result=color(mix(mix(.24,.46,a),.62,dk)); }'
    m['oldbrass'] = dict(
        pre=osl('kc', PAT, what=0) + osl('kr', PAT, what=1),
        base_color='@kc',
        base_metalness=0.92,
        specular_roughness='@kr.r',
        specular_color=(0.95, 0.88, 0.75),
    )


def emit(S, name, pos, to, w, h, L, col=(1, 1, 1)):
    S.mat['m_' + name] = dict(
        kind='standard_surface', base=0.0, specular=0.0, emission=1.0, emission_color=tuple(L * c for c in col)
    )
    M = look(pos, to, (0, 0, 1) if abs(unit(np.asarray(to, float) - np.asarray(pos, float))[2]) < 0.98 else (0, 1, 0))
    S.add(
        'e_' + name,
        Mesh(
            np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]]), [[0, 3, 2, 1]]
        ),
        'm_' + name,
        M,
    )


ICK = float(os.environ.get('ICK', '48'))
ICB, ICL, ICW, ICS = [float(x) for x in os.environ.get('ICEL', '4.2,3.5,1.5,.06').split(',')]


def scene(i, M=None, water=None, cam=None):
    """i: which moment of the melt; M: how far ice and key have tipped; water: height map and edge"""
    M = np.eye(4) if M is None else M
    water = pud(i) if water is None else water
    S = Scene()
    materials(S)
    studio.table(S)
    phi, h = ice_field(i)
    S.add('ice', ice_mesh(phi, h), 'ice', M)
    S.add('water', water_mesh(*water), 'water')
    b = bubble_mesh(phi, h)
    if b:
        S.add('bub', b, 'air', M)
    for k, c in enumerate(cracks(phi, h)):
        S.add(f'crack{k}', c, 'air', M)
    S.add('key', key(), 'oldbrass', M @ key_pose())
    emit(S, 'back', (60, 560, 330), (0, 0, 20), 760, 250, ICB, (0.90, 0.96, 1.0))
    emit(S, 'left', (-470, 150, 300), (0, 0, 10), 170, 300, ICL, (1.0, 0.90, 0.76))
    emit(S, 'rim', (420, 190, 150), (0, 0, 16), 60, 300, 4.6, (0.80, 0.90, 1.0))
    S.mat['flag'] = dict(base_color=(0.01, 0.01, 0.01), specular_weight=0.0)
    for nm, pos, w, hh in (('fr', (230, -150, 130), 150, 260), ('ff', (-60, -420, 330), 520, 200)):
        S.add(
            'flag_' + nm,
            Mesh(
                np.array([[-w / 2, -hh / 2, 0], [w / 2, -hh / 2, 0], [w / 2, hh / 2, 0], [-w / 2, hh / 2, 0]]),
                [[0, 3, 2, 1]],
            ),
            'flag',
            look(pos, (0, 0, 16)),
        )
    S.lights += [
        quad('wash', (0, 900, 1500), (0, 2300, 700), 2600, 500, ICW, (0.85, 0.92, 1.0), samples=1),
        dict(kind='skydome_light', name='sky', color=(0.84, 0.92, 1.0), intensity=ICS, samples=2, camera=0.0),
    ]
    k_ = 0.62
    (
        S.lights.append(
            quad(
                'key',
                (-560 * k_, 360 * k_, 470 * k_),
                (0, 0, 8),
                150 * k_,
                190 * k_,
                ICK,
                (1.0, 0.90, 0.76),
                samples=2,
            )
        )
        if ICK > 0
        else None
    )
    S.cam = cam or camera(0.0)
    S.opt.update(GI_transmission_depth=26, GI_specular_depth=8)
    return S


NA, NB = 150, 66  # frames of melting, then frames of the fall


@functools.lru_cache(None)
def plan(small=I.D + 'film/plan.npz'):
    """when the pair lets go, how it falls, and the ripples; worked out once and kept"""
    import topple as tp, os

    f = small if os.path.exists(small) else I.D + 'f/plan.npz'
    if not os.path.exists(f):
        n = len(np.loadtxt(I.D + 'f/log'))
        i, g = tp.when(n, AZ)
        F = tp.fall(i, AZ)
        rp, H1, psi = tp.ripples(F, i, NB)
        np.savez_compressed(
            f,
            i=i,
            T=F['T'][::20],
            A=F['A'][::20],
            piv=F['piv'],
            ax=F['ax'],
            rest=F['rest'],
            hit=F['hit'],
            left=F['left'],
            com=F['com'],
            rp=rp.astype(np.float16),
            H1=H1,
            psi=psi,
        )
    return dict(np.load(f))


def melt_at(f):
    """film frame to melt step: steady, then time slows as the key lets go"""
    u = min(f / NA, 1.0)
    k = 0.72
    return (u if u < k else k + (1 - k) * (1 - (1 - (u - k) / (1 - k)) ** 2) / 2) / (k + (1 - k) / 2)


def clip(f):
    import topple as tp

    p = plan()
    it = int(p['i'])
    q = dict(p, T=p['T'], A=p['A'])
    if f <= NA:
        a, w = film(f)
        return scene(a, None, w, camera(f))
    t = (f - NA) / 24.0 / tp.SLOW
    k = f - NA
    a, (H0, ps0) = film(NA)
    w = float(1 - ss(0.0, 1.0, t / float(p['hit'])))
    return scene(
        a,
        tp.pose(q, t),
        (
            p['H1'] * (1 - w) + H0 * w + p['rp'][min(k, len(p['rp']) - 1)].astype(np.float32),
            p['psi'] * (1 - w) + ps0 * w,
        ),
        camera(f),
    )


def camera(f):
    s = f / 24.0
    u = s / 9.0
    w = ss(5.2, 8.6, s)
    a, e, d = math.radians(-119 + 9 * u + 5 * w), math.radians(21.5 + 2.0 * w), 149 - 26 * w - 7 * u
    to = np.array([0.0, -1.0, 12.5]) * (1 - w) + np.array([7.0, -6.0, 7.5]) * w
    e_ = to + d * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    return dict(M=look(e_, to), fov=36.0, focus=d - 9, ap=0.9)


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
if __name__ == '__main__' and sys.argv[1:] == ['film']:  # save what the farm needs
    import os

    os.makedirs(I.D + 'film', exist_ok=True)
    p = plan(I.D + 'f/none')
    it = int(p['i'])
    np.savez_compressed(I.D + 'film/plan.npz', **p)
    tot = 0
    for f in range(NA + 1):
        x = it * melt_at(f)
        a, h = ice_field(x)
        H_, psi = pud(x)
        q = np.argwhere(a < 5.9 * h)
        lo, hi = q.min(0), q.max(0) + 1
        b = np.clip(
            np.round(a[lo[0] : hi[0], lo[1] : hi[1], lo[2] : hi[2]] / (6 * h) * 32000 / 16) * 16, -32000, 32000
        ).astype(np.int16)
        np.savez_compressed(
            I.D + f'film/f_{f:03d}.npz',
            shape=a.shape,
            h=h,
            at=lo,
            phi=b,
            H=(np.round(H_ * 1024) / 1024).astype(np.float32),
            psi=(np.round(psi * 128) / 128).astype(np.float32),
        )
        tot += os.path.getsize(I.D + f'film/f_{f:03d}.npz')
    print('film frames', NA + 1, round(tot / 1e6), 'MB')
