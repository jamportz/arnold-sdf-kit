# When the ice can no longer hold the key up: find the moment, let both fall as one body, and send the ripples out.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import ice_sim as I, numba as nb, functools
from scipy import ndimage as nd

D = I.D
SLOW = 5.0
G = 9810.0


def lean(AZ):
    a = math.radians(AZ)
    return np.array([math.cos(a), math.sin(a), 0.0])


def masses(i):
    import ice_shot as s, trimesh

    a, h = I.field(i)
    n = a.shape
    w = np.clip(0.5 - a / h, 0, 1)
    Z, Y, X = np.meshgrid(
        (np.arange(n[0]) + 0.5) * h,
        (np.arange(n[1]) + 0.5 - n[1] / 2) * h,
        (np.arange(n[2]) + 0.5 - n[2] / 2) * h,
        indexing='ij',
    )
    k = w > 0
    P = np.c_[X[k], Y[k], Z[k]]
    m = w[k] * h**3 * 0.917e-3
    K = s.key()
    t = trimesh.Trimesh(K.V, K.F, process=False)
    mk = abs(t.volume) * 8.5e-3
    kc = (s.key_pose() @ np.r_[t.center_mass, 1.0])[:3]
    b = a[0] < 0
    base = np.c_[X[0][b], Y[0][b], 0 * X[0][b]]
    return P, m, kc, mk, base


def when(n, AZ):
    """first moment the weight hangs past the edge of the ice's foot"""
    d = lean(AZ)
    lo, hi = n // 2, n - 1
    f = lambda i: (
        lambda P, m, kc, mk, b: (
            ((P * m[:, None]).sum(0) + kc * mk) @ d / (m.sum() + mk) - (b @ d).max() if len(b) else 1.0
        )
    )(*masses(i))
    if f(hi) < 0:
        return hi, f(hi)
    while hi - lo > 1:
        c = (lo + hi) // 2
        if f(c) > 0:
            hi = c
        else:
            lo = c
    return hi, f(hi)


def fall(i, AZ):
    import ice_shot as s

    d = lean(AZ)
    P, m, kc, mk, base = masses(i)
    reach = (base @ d).max()
    piv = d * reach
    ax = np.cross([0, 0, 1.0], d)
    M = m.sum() + mk
    cm = ((P * m[:, None]).sum(0) + kc * mk) / M - piv
    u = lambda Q: np.stack([(Q - piv) @ d, (Q - piv)[:, 2]], 1)
    q = u(P)
    J = (m * (q**2).sum(1)).sum()
    K = s.key().xf(s.key_pose()).V
    k = u(K)
    J += mk * (k**2).sum(1).mean()
    phi, h = I.field(i)
    ic = s.ice_mesh(phi, h).V
    allp = np.concatenate([u(ic), k])
    front = allp[allp[:, 0] > 0.6]
    ang = np.radians(np.linspace(0, 95, 1901))
    low = np.array([(-front[:, 0] * math.sin(a) + front[:, 1] * math.cos(a)).min() for a in ang])
    rest = ang[np.nonzero(low <= 0)[0][0]] if (low <= 0).any() else ang[-1]
    s0 = cm @ d
    z0 = cm[2]
    a, w, t, dt = 0.004, 0.06, 0.0, 2e-5
    T = [0.0]
    A = [0.0]
    hit = None
    while t < 0.9:
        arm = s0 * math.cos(a) + z0 * math.sin(a)
        w += M * G * max(arm, 0.02) / J * dt * 0.86
        a += w * dt
        t += dt  # .86: water drags a little
        if a >= rest:
            a = rest
            hit = hit or t
            w = -0.24 * w
            if abs(w) < 0.35:
                w = 0.0
        T.append(t)
        A.append(a)
        if hit and w == 0.0 and t > hit + 0.02:
            break
    return dict(
        piv=piv, ax=ax, rest=rest, T=np.array(T), A=np.array(A), hit=hit, com=(s0, z0), M=M, left=m.sum() / 0.917e-3
    )


def pose(f, t):
    a = float(np.interp(t, f['T'], f['A'])) if t > 0 else 0.0
    return T(*f['piv']) @ R(f['ax'], math.degrees(a)) @ T(*-f['piv'])


@nb.njit(cache=True, parallel=True, fastmath=True)
def step(e, v, src, mask, h, dt, n, c2, cb, gam, nu):
    """shallow water with gravity and surface tension, drag from the table, and viscosity on the short waves"""
    N = e.shape[0]
    L = np.zeros_like(e)
    W = np.zeros_like(e)
    for s in range(n):
        for j in nb.prange(1, N - 1):
            for i in range(1, N - 1):
                if mask[j, i]:
                    x = e[j, i]
                    L[j, i] = (
                        (e[j, i - 1] if mask[j, i - 1] else 0.0)
                        + (e[j, i + 1] if mask[j, i + 1] else 0.0)
                        + (e[j - 1, i] if mask[j - 1, i] else 0.0)
                        + (e[j + 1, i] if mask[j + 1, i] else 0.0)
                        - 4 * x
                    ) / (h * h)
                    W[j, i] = (v[j, i - 1] + v[j, i + 1] + v[j - 1, i] + v[j + 1, i] - 4 * v[j, i]) / (h * h)
        for j in nb.prange(2, N - 2):
            for i in range(2, N - 2):
                if mask[j, i]:
                    v[j, i] += dt * (
                        c2 * L[j, i]
                        - cb * (L[j, i - 1] + L[j, i + 1] + L[j - 1, i] + L[j + 1, i] - 4 * L[j, i]) / (h * h)
                        - gam * v[j, i]
                        + nu * W[j, i]
                    )
        for j in nb.prange(2, N - 2):
            for i in range(2, N - 2):
                if mask[j, i]:
                    e[j, i] += dt * (v[j, i] + src[j, i])


def ripples(f, i, nfilm, fps=24.0):
    """water height added to the resting puddle, one map per film frame of the slowed-down fall; driven by the water that ice and key push aside"""
    import ice_shot as s

    N, hp = I.NP, I.HP
    n = len(np.loadtxt(D + 'f/log'))
    H1, psi = I.pud(n)
    mask = psi < -0.2
    lvl = float(np.median(H1[psi < psi.min() * 0.97]))
    g = (np.arange(N) - N // 2) * hp
    phi, h = I.field(i)
    nz, ny, nx = phi.shape
    R0 = 42
    k0 = N // 2 - int(R0 / hp)
    k1 = N // 2 + int(R0 / hp)
    gx = g[k0:k1]
    X, Y = np.meshgrid(gx, gx)
    lev = (np.arange(10) + 0.5) * lvl / 10
    Q = np.stack(
        [
            np.repeat(X[None], 10, 0),
            np.repeat(Y[None], 10, 0),
            np.repeat(lev[:, None, None], len(gx), 1).repeat(len(gx), 2),
            np.ones((10,) + X.shape),
        ],
        3,
    )
    Ki = np.linalg.inv(s.key_pose())

    def depth(t):  # how much of each column of water the falling pieces fill
        q = Q @ np.linalg.inv(pose(f, t)).T
        a = nd.map_coordinates(
            phi,
            [q[..., 2] / h - 0.5, q[..., 1] / h + ny / 2 - 0.5, q[..., 0] / h + nx / 2 - 0.5],
            order=1,
            cval=6 * h,
            mode='constant',
        )
        a = np.where(q[..., 2] < 0.0, np.maximum(a, -q[..., 2]), a)
        k = (q @ Ki.T)[..., :3] / s.KS
        b = s.key_sdf(k[..., 0], k[..., 1], k[..., 2], rough=False) * s.KS
        d = np.minimum(a, b)
        return np.clip(0.5 - d / 0.8, 0, 1).sum(0) * lvl / 10

    dep = lvl
    c2 = G * dep
    cb = 72.8e3 * dep
    nu = 14.0
    dt = 0.2 * hp * hp / math.sqrt(8 * cb)
    fr = 1 / fps / SLOW
    sub = 6
    k = max(int(math.ceil(fr / sub / dt)), 1)
    dt = fr / sub / k
    e = np.zeros((N, N))
    v = np.zeros((N, N))
    out = [e.astype(np.float32).copy()]
    d0 = depth(0.0)
    print('level %.2f mm, step %.1f us, %d steps a frame' % (lvl, dt * 1e6, k * sub))
    for a in range(nfilm):
        for b in range(sub):
            t1 = (a + (b + 1) / sub) * fr
            if t1 < f['T'][-1] + fr:
                d1 = depth(t1)
                S = np.zeros((N, N))
                S[k0:k1, k0:k1] = (d1 - d0) / (fr / sub)
                S = nd.gaussian_filter(S, 1.9 / hp) * 0.8
                d0 = d1
            else:
                S = np.zeros((N, N))
            step(e, v, S, mask, hp, dt, k, c2, cb, 7.0, nu)
            e = np.clip(e, -0.62 * lvl, 0.9 * lvl)
        out.append(e.astype(np.float32).copy())
    return np.array(out), H1, psi
