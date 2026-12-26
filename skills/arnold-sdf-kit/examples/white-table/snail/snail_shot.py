# Shot 17: a garden snail crosses the table. Shell from the growth formula, body carved as a distance field and moved by smooth warps.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio, functools
from oslib import *
from studio import quad
from scipy import ndimage as nd
from skimage import measure
from scipy.spatial import cKDTree

DUR = 9.0
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def seg(X, Y, Z, a, b, ra, rb):
    a = np.asarray(a, float)
    d = np.asarray(b, float) - a
    t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / (d @ d), 0, 1)
    return np.sqrt((X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2 + (Z - a[2] - t * d[2]) ** 2) - (
        ra + (rb - ra) * t
    )


# tentacles: base, tip, radius at base and near the tip
TEN = [
    ((26.0, 2.0, 11.2), (36.5, 6.6, 21.5), 1.05, 0.62, 1.0),
    ((26.0, -2.0, 11.2), (37.2, -6.0, 20.6), 1.05, 0.62, 1.0),
    ((28.6, 1.6, 5.6), (32.2, 3.0, 3.3), 0.72, 0.52, 0.62),
    ((28.6, -1.6, 5.6), (32.4, -2.8, 3.2), 0.72, 0.52, 0.62),
]


def body_sdf(X, Y, Z):
    # foot: a long flat sole with a thin skirt, pointed tail behind
    t = np.clip((X + 34) / 62.0, 0, 1)
    w = 7.4 * np.maximum(np.sin(np.pi * np.clip(t**0.62, 0, 1)), 0) ** 0.42 * (1 - 0.28 * t) + 0.25
    w = np.where(X < -34, 0.25, w)
    top = 0.7 + 4.4 * np.maximum(np.sin(np.pi * np.clip(t * 0.93 + 0.03, 0, 1)), 0) ** 0.8
    w = np.where(X > 8, 5.17 * np.sqrt(np.maximum(1 - (np.clip(X - 8, 0, None) / 18.4) ** 2.6, 0.004)), w)
    pf = np.sqrt(np.maximum(1 - (np.clip(X - 16.5, 0, None) / 9.9) ** 2.2, 0.01))
    top = top * (0.25 + 0.75 * pf)  # the front of the sole is rounded, in plan and from the side
    yy = np.abs(Y) / w
    ex = np.maximum(np.maximum(-34 - X, X - 26.2), 0)
    foot = np.sqrt(np.maximum(yy - 0, 0) ** 2.2 * 0 + (Y / w) ** 2 + (np.maximum(Z, 0) / top) ** 2)
    foot = (foot - 1) * np.minimum(w, top) * 0.72
    foot = np.sqrt(np.maximum(foot, 0) ** 2 + ex**2) + np.minimum(foot, 0)
    skirt = np.maximum(
        np.sqrt(np.maximum(np.abs(Y) - w * 0.93, 0) ** 2 + ex**2) - 0.55,
        Z - 0.78 * (0.3 + 0.7 * pf) - 0.20 * pf * np.sin(X * 0.9),
    )
    d = smin(foot, skirt, 1.2)
    back = smin(
        seg(X, Y * 0.86, Z, (-6, 0, 5.0), (9, 0, 6.6), 5.0, 5.7),
        seg(X, Y * 0.84, Z, (-17, 0, 2.4), (-5, 0, 4.9), 2.2, 4.9),
        2.0,
    )
    chin = seg(X, Y * 0.80, Z, (19, 0, 4.6), (25.6, 0, 3.6), 2.5, 1.2)
    neck = seg(X, Y * 0.97, Z, (6, 0, 6.4), (20.5, 0, 7.6), 5.0, 3.45)
    head = seg(X, Y, Z, (20, 0, 7.8), (26.6, 0, 8.5), 3.6, 2.65)
    lip = seg(X, Y * 0.74, Z, (25.8, 0, 5.7), (28.9, 0, 3.9), 2.4, 1.35)
    brow = seg(X, Y, Z, (24.5, 0, 10.0), (26.6, 0, 9.9), 2.1, 1.5)
    d = smin(d, back, 3.2)
    d = smin(d, neck, 2.6)
    d = smin(d, head, 2.0)
    d = smin(d, smin(lip, chin, 1.2), 1.7)
    d = smin(d, brow, 1.5)
    for a, b, ra, rb, bulb in TEN:
        t_ = seg(X, Y, Z, a, b, ra, rb)
        e = np.asarray(b, float)
        u = unit(e - np.asarray(a))
        q = np.sqrt((X - e[0]) ** 2 + (Y - e[1]) ** 2 + (Z - e[2]) ** 2) - bulb * 0.98
        d = smin(d, smin(t_, q, 0.5), 1.0)
    return np.maximum(d, 0.0 - Z)


def worley(P, scale, seed=0):
    """distance to nearest and second nearest of jittered cells"""
    q = P / scale
    lo = np.floor(q.min(0)).astype(int) - 1
    hi = np.floor(q.max(0)).astype(int) + 2
    g = np.stack(np.meshgrid(*[np.arange(l, h) for l, h in zip(lo, hi)], indexing='ij'), -1).reshape(-1, 3)
    t = cKDTree(q)
    rng = np.random.default_rng(seed)
    pts = g + rng.random(g.shape)
    near = cKDTree(pts)
    d, i = near.query(q, k=2)
    return d[:, 0], d[:, 1], i[:, 0]


H = 0.23


@functools.lru_cache(None)
def body():
    lo = np.array([-36.5, -10.5, -0.6])
    n = np.ceil((np.array([40.5, 10.5, 24.5]) - lo) / H).astype(int)
    g = [(lo[i] + np.arange(n[i]) * H).astype(np.float32) for i in range(3)]
    X, Y, Z = np.meshgrid(*g, indexing='ij')
    v = body_sdf(X, Y, Z).astype(np.float32)
    V, F, _, _ = measure.marching_cubes(v, 0.0, spacing=(H,) * 3)
    G = np.gradient(v, H)
    N = unit(np.stack([nd.map_coordinates(k, (V / H).T, order=1, mode='nearest') for k in G], 1))
    V = V + lo
    # skin: rows of soft tubercles with dark grooves between, finer on the head and the foot's edge
    ang = np.arctan2(V[:, 1], V[:, 2] - 3.0)
    fine = 1 + 0.38 * ss(8, 24, V[:, 0])[:, None] * 0
    s = np.stack([V[:, 0] * 0.74 + 0.38 * np.abs(V[:, 1]), V[:, 1] * 1.25, V[:, 2] * 1.15], 1) * fine
    f1, f2, i = worley(s, 1.0, 3)
    a1, a2, _ = worley(s + 7, 0.62, 5)
    groove = ss(0.02, 0.34, f2 - f1)
    dome = np.clip(1 - f1 * 1.15, 0, 1)
    rnd = np.modf(np.sin(i * 12.9898) * 43758.5453)[0] % 1
    amp = ss(0.2, 1.6, V[:, 2]) * ss(41, 24, V[:, 0] + 0.0 * V[:, 2])
    ten = np.zeros(len(V))
    for a, b, ra, rb, bu in TEN:
        a_ = np.asarray(a, float)
        d = np.asarray(b) - a_
        t = np.clip((V - a_) @ d / (d @ d), 0, 1.2)
        r = np.linalg.norm(V - a_ - t[:, None] * d, axis=1)
        ten = np.maximum(ten, ss(0.10, 0.24, t) * (r < 2.4))
    amp = amp * (1 - 0.88 * ten)
    hgt = (0.29 * groove * (0.50 + 0.50 * dome) * (0.75 + 0.5 * rnd) - 0.13) * amp + 0.05 * ss(0.02, 0.3, a2 - a1) * (
        0.35 + 0.65 * amp
    ) * (1 - 0.5 * ten)
    V2 = V + N * hgt[:, None]
    m = Mesh(V2, F).smooth(75)
    tr = cKDTree(V2)
    k = tr.query(m.V)[1]
    m.A = {'groove': (groove * amp + 1 * (1 - amp))[k], 'rnd': rnd[k], 'pref': V[k]}
    m.rest = V[k]
    m.ten = ten[k]
    return m


def heading(sec):
    return -13.0 + 2.55 * sec + 0.22 * math.sin(sec * 2.1)


def path(x):
    return 1.6 * np.sin(x * 0.035 + 0.4)  # the way it wanders across the table


def warp(V, sec, rest=None):
    """rest shape to the shape right now, before it is placed on the path"""
    P = V.copy()
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    w = 2 * np.pi * (x / 5.2 - sec * 1.15)
    edge = ss(3.0, 6.5, np.abs(y)) * ss(1.7, 0.4, z)
    P[:, 0] += 0.16 * np.sin(w) * ss(6.0, 0.2, z)
    P[:, 2] += np.maximum(0, 0.24 * np.sin(w + 1.0)) * edge * ss(-34, -22, x)
    P[:, 1] += np.sign(y) * 0.26 * np.sin(w + 0.5) * edge
    st = 0.030 * math.sin(sec * 2.1 + 0.8)
    f = ss(-6, 26, x)
    P[:, 0] += st * 18 * f  # neck stretches and eases
    # tentacles: each bends, and one is drawn in and put out again
    for k, (a, b, ra, rb, bu) in enumerate(TEN):
        a_ = np.asarray(a, float)
        d = np.asarray(b, float) - a_
        L = np.linalg.norm(d)
        u = d / L
        t = ((V - a_) @ u) / L
        r = np.linalg.norm(V - a_ - np.clip(t, 0, 1.15)[:, None] * d, axis=1)
        m = (r < (2.1 if k < 2 else 1.5)) & (t > 0.02)
        if not m.any():
            continue
        wt = ss(0.02, 0.30, t[m])
        side = unit(np.cross(u, (0, 0, 1.0)))
        up = np.cross(side, u)
        A = 0.34 * math.sin(sec * (0.9 + 0.17 * k) + k * 1.9) + 0.12 * math.sin(sec * 2.7 + k)
        B = 0.26 * math.sin(sec * (0.7 + 0.2 * k) + k * 2.3 + 1.0) + (0.10 if k < 2 else -0.05)
        pull = (1 - 0.72 * math.exp(-(((sec - 4.7) / 0.62) ** 2)) if k == 1 else 1.0) * (
            1 + 0.05 * math.sin(sec * 1.7 + k)
        )
        q = V[m] - a_
        tt = np.clip(t[m], 0, 1.2)
        along = tt * L
        rad = q - np.outer(q @ u, u)
        off = q @ u - along
        c = (
            a_
            + u * (along * pull)[:, None]
            + side * (A * L * 0.42 * tt**2 * pull)[:, None]
            + up * (B * L * 0.42 * tt**2 * pull)[:, None]
        )
        fat = 1 + 0.42 * (1 - pull) * np.sin(np.pi * np.clip(tt, 0, 1))
        new = c + rad * fat[:, None] + u * off[:, None]
        P[m] += (new - V[m]) * wt[:, None]
    yaw = 0.10 * math.sin(sec * 0.8 + 0.5) + 0.05 * math.sin(sec * 1.9)
    f = ss(8, 30, x)
    P[:, 1] += yaw * (x - 8) * f * 0.9 * (x > 8)
    P[:, 2] += (0.55 * math.sin(sec * 1.3)) * ss(12, 27, x) * ss(1.0, 6.0, z)
    return P


def place(P, sec):  # lay the body along its path
    hx = heading(sec)
    X = P[:, 0] + hx
    c = path(X)
    e = 0.05
    s = (path(X + e) - path(X - e)) / (2 * e)
    n = 1 / np.sqrt(1 + s * s)
    return np.c_[X - P[:, 1] * s * n, c + P[:, 1] * n, P[:, 2]]


# where the shell sits: spire direction, direction from the spire's axis to the mouth, the way the mouth faces, centre of the mouth
AXIS = unit(np.array([-0.26, -0.86, 0.44]))
TOX = np.array([0.70, 0, -0.71])
TOX = unit(TOX - AXIS * (TOX @ AXIS))
FACE = unit(np.array([0.27, 0.02, -1.0]))
MOUTH = np.array([4.6, 0.4, 10.2])
W = 2.02
RS = 17.2
C0 = (0.545, -0.80)


def frame():
    B = np.eye(4)
    B[:3, 0] = TOX
    B[:3, 1] = np.cross(AXIS, TOX)
    B[:3, 2] = AXIS
    c = np.array([C0[0] * RS, 0, C0[1] * RS])
    B[:3, 3] = MOUTH - B[:3, :3] @ c
    return B


def helico(th, a, k=1.0):
    """right-handed coil: the tube's section grows by W every turn while it turns about the axis and slides down it"""
    s = W ** (th / (2 * np.pi))
    r = 1 + 0.045 * np.cos(2 * a + 0.6)
    x = C0[0] + 0.470 * r * np.cos(a) * k
    z = C0[1] + 0.455 * r * np.sin(a) * k + 0.05 * np.cos(a) * k
    return np.stack([RS * s * x * np.cos(th), -RS * s * x * np.sin(th), RS * s * z], -1)


SH = {}


@functools.lru_cache(None)
def shell_():
    T_ = 4.75 * 2 * np.pi
    nt, na = 1700, 170
    a = np.arange(na) * 2 * np.pi / na
    B = frame()
    n = B[:3, :3].T @ FACE
    c = np.array([C0[0] * RS, 0, C0[1] * RS])
    g = np.linspace(-1.5, 1.7, 1600)
    f = (helico(g[:, None], a[None]) - c) @ n  # the mouth is a slanting cut across the tube
    g = g[(g > -1.05) & (g < 1.05)]
    f = (helico(g[:, None], a[None]) - c) @ n
    end = g[np.argmin(np.abs(f) + 0.35 * np.abs(g[:, None]), 0)]
    end = nd.gaussian_filter1d(
        end, 4.0, mode='wrap'
    )  # nearest the spire's axis the wall hardly moves, so it just comes as close as it can
    u = np.linspace(0, 1, nt)
    age = -(1 - u) * T_
    blend = np.exp(-((age / -2.6) ** 2))[:, None]
    th = age[:, None] + end[None] * blend
    ag = np.repeat(age[:, None], na, 1)
    s = W ** (th / (2 * np.pi))
    A_ = np.repeat(a[None], nt, 0)
    line = (
        lambda q: np.sin(q * 47) + 0.6 * np.sin(q * 88 + 1) + 0.55 * np.sin(q * 21 + 2) + 0.35 * np.sin(q * 163 + 0.5)
    )
    rng = np.random.default_rng(2)
    ns = nd.gaussian_filter1d(rng.normal(size=nt), 1.6)
    ns /= ns.std()
    k = (
        1
        + 0.0030 * line(ag)
        + 0.0022 * ns[:, None]
        + 0.045 * np.exp(-((ag / 0.07) ** 2))
        - 0.02 * np.exp(-(((ag + 0.19) / 0.08) ** 2))
    )
    V = helico(th, A_, k)
    SH['V'] = V
    m = 260
    inn = np.arange(nt - m, nt)
    IN = helico(th[inn], A_[inn], k[inn] * (0.955 + 0.022 * np.exp(-((ag[inn] / 0.05) ** 2))))
    i, j = np.meshgrid(np.arange(nt - 1), np.arange(na), indexing='ij')
    j2 = (j + 1) % na
    Q = np.stack([i * na + j, i * na + j2, (i + 1) * na + j2, (i + 1) * na + j], 2).reshape(-1, 4)
    o = nt * na
    i, j = np.meshgrid(np.arange(m - 1), np.arange(na), indexing='ij')
    j2 = (j + 1) % na
    Q2 = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + j2, i * na + j2], 2).reshape(-1, 4) + o
    q = np.arange(na)
    q2 = (q + 1) % na
    rim = np.stack([(nt - 1) * na + q, (nt - 1) * na + q2, o + (m - 1) * na + q2, o + (m - 1) * na + q], 1)
    U = np.stack([ag, A_, s], 2).reshape(-1, 3)
    U2 = np.stack([ag[inn], A_[inn], -np.ones((m, na))], 2).reshape(-1, 3)
    F = np.concatenate([Q, Q2, rim])
    M = Mesh(np.concatenate([V.reshape(-1, 3), IN.reshape(-1, 3)]), F)
    cen = V[nt - 40].mean(0)
    f0 = facen(M.V, F[(nt - 40) * na : (nt - 40) * na + na])
    if ((M.V[F[(nt - 40) * na : (nt - 40) * na + na, 0]] - cen) * f0).sum() < 0:
        M.F = F[:, ::-1]
    M.A = {'grow': np.concatenate([U, U2])}
    return M.smooth(70)


@functools.lru_cache(None)
def mantle():
    """the fleshy ring that fills the shell's mouth"""
    shell_()
    V = SH['V'][-1]
    na = len(V)
    a = np.arange(na) * 2 * np.pi / na
    c = V.mean(0)
    ax = frame()[:3, :3].T @ FACE
    wob = 1 + 0.010 * np.sin(9 * a) + 0.010 * np.sin(14 * a + 1)
    prof = [
        (0.80, -0.9),
        (0.865, -0.55),
        (0.895, -0.15),
        (0.895, 0.25),
        (0.865, 0.60),
        (0.82, 0.55),
        (0.78, 0.15),
        (0.745, -0.45),
        (0.72, -1.1),
        (0.66, -1.7),
        (0.45, -2.0),
        (0.02, -2.0),
    ]
    P = np.concatenate([c + (V - c) * (k * (wob[:, None] if 0.74 < k < 0.92 else 1)) + ax * z for k, z in prof])
    n = len(prof)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(na), indexing='ij')
    j2 = (j + 1) % na
    Q = np.stack([i * na + j, i * na + j2, (i + 1) * na + j2, (i + 1) * na + j], 2).reshape(-1, 4)
    m = Mesh(P, Q).smooth(80)
    if (m.N @ ax).mean() < 0:
        m = Mesh(P, Q[:, ::-1]).smooth(80)
    m.A = {'groove': np.full(len(m.V), 0.95), 'rnd': np.full(len(m.V), 0.6), 'pref': np.full((len(m.V), 3), 5.0)}
    return m


def shell_M(sec):
    """carried on the back, leaning with each pull"""
    return (
        T(0.35 * math.sin(sec * 2.1 + 0.2), 0, 0)
        @ T(*MOUTH)
        @ R('y', 1.9 * math.sin(sec * 2.1 + 0.4))
        @ R('x', 2.4 * math.sin(sec * 1.4))
        @ T(*-MOUTH)
        @ frame()
    )


SHELL = '''shader shell_c(color g=0, int what=0, output color result=0){ float th=g[0], a=g[1], s=g[2]; float w=.10*(float)noise("snoise",point(th*3.,a*2.,1.)); float b=0; float uu=mod(a+w+.35,2*M_PI); b=max(b,1-smoothstep(.12,.22,abs(uu-1.02))); b=max(b,.9*(1-smoothstep(.10,.18,abs(uu-1.62)))); b=max(b,1-smoothstep(.14,.24,abs(uu-2.25))); b=max(b,.85*(1-smoothstep(.16,.28,abs(uu-3.05)))); b=max(b,.55*(1-smoothstep(.10,.3,abs(uu-.35))));
 float fl=(float)noise("snoise",point(th*8.5,a*2.4+.6*sin(th*7.),5.)); float fl2=(float)noise("snoise",point(th*30.,a*1.2,9.)); float br=smoothstep(.05,.42,fl+.35*fl2); color base=mix(color(.62,.40,.17),color(.74,.56,.30),.5+.5*(float)noise("snoise",point(th*2.,a*3.,2.))); color dk=mix(color(.115,.040,.014),color(.20,.075,.022),.5+.5*fl2); color c=mix(base,dk,b*(1-.80*br)); float ln=.5+.5*(float)noise("snoise",point(th*60.,a*.5,3.)); c*=mix(.80,1.08,ln); c=mix(c,color(.80,.66,.50),smoothstep(-.10,-.015,th)); if(s<0) c=color(.80,.70,.62); float old=1-smoothstep(.03,.30,s); if(s>0) c=mix(c,color(.52,.40,.27),old*.7); result=(what==0)?c:color(mix(.30,.18,ln)+.12*old); }'''
SKIN = 'shader skin_c(float groove=1, float rnd=0, color p=0, output color result=0){ color hi=mix(color(.27,.215,.140),color(.45,.375,.265),rnd); color lo=color(.105,.078,.050); float d=smoothstep(2.,14.,p[2])*.35; color c=mix(lo,hi,smoothstep(.05,.85,groove)); c*=1-.45*d*smoothstep(-20.,20.,p[0]); float stripe=exp(-pow(abs(p[1])/1.1,2))*smoothstep(6.,12.,p[0])*smoothstep(7.,11.,p[2]); c=mix(c,color(.55,.47,.35),stripe*.5); c=mix(c,color(.42,.35,.245),1-smoothstep(.3,1.6,p[2])); result=c*(1+.18*(float)noise("snoise",p*.7)); }'


def trail(sec):
    x1 = heading(sec) - 28.0
    x0 = -190.0
    n = int((x1 - x0) / 0.35)
    m = 46
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(-1, 1, m)
    rng = np.random.default_rng(4)
    r1 = nd.gaussian_filter1d(rng.normal(size=1200), 14) * 9
    ix = np.clip(((xs + 190) / 0.35).astype(int), 0, 1199)
    w = 5.2 + r1[ix] * 0.55
    E = 1 - np.abs(ys) ** 5
    bump = nd.gaussian_filter(np.random.default_rng(9).normal(size=(1200, m)), (5.0, 2.2))
    bump /= bump.std()
    rip = 0.5 + 0.5 * np.sin(xs * 2 * np.pi / 5.2)[:, None]
    z = (0.035 + 0.020 * bump[ix] + 0.022 * rip * (np.abs(ys)[None] ** 2)) * np.maximum(E, 0)[None] ** 0.5
    z[:, 0] = z[:, -1] = -0.02
    s = (path(xs + 0.05) - path(xs - 0.05)) / 0.1
    V = np.stack(
        [
            np.repeat(xs[:, None], m, 1) - ys[None] * w[:, None] * s[:, None],
            path(xs)[:, None] + ys[None] * w[:, None],
            z,
        ],
        2,
    ).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    return Mesh(
        V, np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], 2).reshape(-1, 4)
    ).smooth(80)


def scene(sec, cam=None):
    S = Scene()
    studio.materials(S)
    studio.table(S)
    m = S.mat
    b = body()
    V = place(warp(b.rest + (b.V - b.rest), sec), sec)
    B = Mesh(V, b.F).smooth(180) if False else Mesh(V, b.F, normals(V, b.F))
    B.A = b.A
    S.add('body', B, 'skin')
    hx = heading(sec)
    e = 0.5
    sl = math.degrees(math.atan2(path(hx + e) - path(hx - e), 2 * e))
    S.add('shell', shell_(), 'shellm', T(hx, float(path(hx)), 0) @ R('z', sl) @ shell_M(sec))
    S.add('mantle', mantle(), 'skin', S.obj[-1]['M'])
    S.add('trail', trail(sec), 'slime')
    for k in (0, 1):  # eyes sit in the ends of the long tentacles
        q = np.asarray(TEN[k][1], float)
        u = unit(q - np.asarray(TEN[k][0]))
        p = place(warp(np.vstack([q + u * 0.42 + np.array([0.10, 0, 0.12])]), sec), sec)[0]
        S.add(f'eye{k}', ball(0.60, 40), 'black', T(*p))
    ud = lambda a, t='float': node(
        f'user_data_{t}', 'ud_' + a, attribute='"%s"' % a, default=0.0 if t == 'float' else (0, 0, 0)
    )
    lk = lambda x, **k: x[:-2] + ''.join(f' param_{a} {v}\n' for a, v in k.items()) + '}\n'
    m['skin'] = dict(
        pre=ud('groove')
        + ud('rnd')
        + ud('pref', 'rgb')
        + lk(osl('skin_c', SKIN), groove='ud_groove', rnd='ud_rnd', p='ud_pref'),
        base_color='@skin_c',
        subsurface_color='@skin_c',
        subsurface_weight=0.72,
        subsurface_radius=1.5,
        subsurface_radius_scale=(1.0, 0.62, 0.42),
        specular_roughness=0.32,
        coat_weight=1.0,
        coat_roughness=0.07,
        coat_ior=1.38,
        coat_darkening=0.4,
    )
    m['shellm'] = dict(
        pre=ud('grow', 'rgb')
        + lk(osl('sh_c', SHELL, what=0), g='ud_grow')
        + lk(osl('sh_r', SHELL, what=1), g='ud_grow'),
        base_color='@sh_c',
        subsurface_color='@sh_c',
        subsurface_weight=0.30,
        subsurface_radius=0.8,
        specular_roughness='@sh_r.r',
        specular_ior=1.55,
        coat_weight=0.35,
        coat_roughness=0.12,
    )
    m['slime'] = dict(
        base_color=(0.74, 0.745, 0.735),
        base_diffuse_roughness=0.3,
        specular_weight=0.4,
        specular_roughness=0.4,
        coat_weight=1.0,
        coat_ior=1.36,
        coat_roughness=0.035,
        coat_darkening=0.6,
    )
    studio.studio(S, scale=0.8, key=2.7, top=0.95, sky=0.24, wash=4.4)
    S.lights.append(quad('glint', (235, 325, 92), (0, 0, 6), 430, 105, 10.0, (1.0, 0.975, 0.94), samples=2))
    S.opt.update(GI_sss_samples=1)
    S.cam = cam or camera(sec)
    return S


def normals(V, F):
    fn = facen(V, F)
    n = np.zeros_like(V)
    for k in range(F.shape[1]):
        np.add.at(n, F[:, k], fn)
    return unit(n)


def camera(sec):
    """low and close, sliding from the shell to the face as it comes past"""
    u = ss(-0.8, DUR + 0.3, sec)
    hx = heading(sec)
    to = np.array([hx - 13.0 + 30.5 * u, -1.0 + 1.0 * u, 8.0 + 3.1 * u])
    a, e, d = math.radians(-124 + 73 * u), math.radians(17.5 - 9 * u), 128 - 41 * u
    e_ = to + d * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    return dict(M=look(e_, to), fov=36.0, focus=d - 7 - 1.0 * u, ap=0.42)
