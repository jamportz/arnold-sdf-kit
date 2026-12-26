# The stitch, close in. Both threads below the cloth come from lock/sim2.py; here they get their fibres, and the hook, bobbin case and cloth round them.
# x along the seam (cloth moves towards -x), y away from us, z up. The cloth and plate are cut away just in front of the seam.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
from oslib import osl, TANG, NORM, ROUGH
import studio, functools
from scipy.ndimage import gaussian_filter1d as gf
import stitch_shot as old

ZT, ZB = 46.0, 44.2
ZM = 45.1
HZ = 27.2
ST = 3.6
CUT = 0.32
PT0 = 33.6
EYE = 3.4
CATCH = 0.580
H0 = 0.2815
RH, SH, SE, RB, Y0, Y1 = 13.2, 0.42, 4.0, 9.6, 0.88, 1.88
CR, CD = 9.3, 4.8
NR, NP, MOD = 61, 14, 0.45
EX = np.array([9.0 * math.sin(-0.5), 0.60, HZ + 9.0 * math.cos(-0.5)])
DAT = np.load(HERE + '/lock/two.npz')
DAT = {k: DAT[k] for k in DAT.files}


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (10 - 15 * u + 6 * u * u)


sm = lambda u: (lambda u: u * u * (3 - 2 * u))(np.clip(u, 0, 1))
point = lambda ph: PT0 + 15.6 * (1 + math.cos(2 * np.pi * ph))
hook = lambda ph: 4 * np.pi * (ph - CATCH)


def drawn(tau):
    n = math.floor(tau - 0.05)
    return ST * (
        n + float(ease((tau - 0.05 - n) / 0.15))
    )  # how far the cloth has gone: it moves from .05 to .20 of each turn


def where(tau):
    k = math.floor(tau - H0)
    return k, tau - k


at_ = lambda j, tau: drawn(j + 0.28) - drawn(tau)  # where stitch j is now


def look_up(ph, key, t):
    i = np.clip((ph - t[0]) / (t[1] - t[0]), 0, len(t) - 1)
    a = int(i)
    b = min(a + 1, len(t) - 1)
    f = i - a
    return DAT[key][a] * (1 - f) + DAT[key][b] * f


ULOCK, LLOCK = DAT['U'].astype(float), DAT['L'].astype(float)
IA, IB = [int(k + np.argmin(np.abs(ULOCK[k : k + 60, 2] - (ZM + 0.42)))) for k in (0, 61)]


def fine(P, ds=0.05, k=2.0):
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    ok = np.r_[True, np.diff(s) > 1e-6]
    s, P = s[ok], P[ok]
    n = int(s[-1] / ds) + 1
    u = np.arange(n) * ds
    q = np.stack([np.interp(u, s, P[:, i]) for i in range(3)], 1)
    r = gf(q, k, axis=0, mode='nearest')
    r[0], r[-1] = q[0], q[-1]
    return r


def even(P, n):
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, P[:, i]) for i in range(3)], 1)


def meet(P, i, Q, j, w):
    """blend two paths, matching point i of one to point j of the other"""
    if w <= 0:
        return P
    a = max(i, 2)
    b = max(len(P) - i, 2)
    return np.concatenate(
        [even(P[: i + 1], a) * (1 - w) + even(Q[: j + 1], a) * w, even(P[i:], b) * (1 - w) + even(Q[j:], b) * w]
    )


def groove(e):
    return np.array(
        [
            (0, 0.02, e),
            (0, -0.30, e + 0.14),
            (0, -0.47, e + 0.9),
            (0, -0.47, e + 20),
            (0.12, -0.62, e + 31),
            (0.9, -1.75, e + 36.5),
            (1.6, -1.9, e + 62),
        ]
    )


def fall(z, e):
    """the thread behind the needle, carried down by the eye at height e"""
    a = 1 - sm((ZT + 0.24 - z) / 0.6)
    b = 1 - sm((z - e) / 1.1)
    return np.stack([-0.12 * (1 - b) - 0.22 * a, 0.66 - 0.30 * a - 0.44 * b + 0.38 * a * b, z], 1)


def orange(tau, j0=-9):
    k, ph = where(tau)
    live = ph < 1.05
    last = k - 1 if live else k
    xl = at_(last, tau)
    e = point(ph) + EYE
    back = np.array([[0, 0.24, e - 0.03]])
    path = []
    for j in range(j0, last + 1):
        L = ULOCK + [at_(j, tau), 0, 0]
        path.append(L)
        path.append(L[-1:] + [ST / 2 - 0.66, 0.05, 0.04]) if j < last else None
    ex = ULOCK[-1:] + [xl, 0, 0]
    if ph < 0.5 or not live:
        p2 = ph if ph >= 1.05 else ph + 1
        w = float(ease((9 - (e - ZT)) / 8))
        sag = 0.8 * float(ease((p2 - 1.07) / 0.14) * (1 - ease((p2 - 1.27) / 0.06)))
        t = np.array([0.3, 0.6, 0.85])[:, None]
        line = ex + (back - ex) * t + np.array([0.35, 0, -0.8]) * sag * 4 * t * (1 - t)
        lie = np.array([(xl + 1.8, 0, ZT + 0.24), (-0.8, 0.14, ZT + 0.24), (-0.34, 0.36, ZT + 0.24)])
        q = line * (1 - w) + lie * w
        q[:, 2] = np.maximum(q[:, 2], ZT + 0.23)
        path.append(q)
        if e < ZT + 0.25:
            z = np.linspace(ZT + 0.2, e + 0.02, max(3, int((ZT + 0.2 - e) / 0.12)))
            path.append(fall(z, e))
        path += [back, groove(e)]
    else:
        w = float(ease((point(ph) + 1.6 - ZB) / 2.6))
        path.append([(xl + 1.8, 0, ZT + 0.24), (-0.8 - 0.2 * w, 0.14 - 0.12 * w, ZT + 0.24)])
        up = float(ease((ph - 0.985) / 0.06))
        c = (np.array([-0.34, 0.36, ZT + 0.24]) * (1 - w) + np.array([-0.36, 0.10, ZT + 0.20]) * w) * (
            1 - up
        ) + ULOCK[0] * up
        P = look_up(ph, 'P', DAT['ph']).astype(float)
        m = 1 - float(ease((ph - 0.5) / 0.03))
        if m > 0:
            P = P * (1 - m) + fall(P[:, 2], e) * m
        A = P[0]
        mid = (
            np.array([A[0] - 0.02 * (1 - w), A[1] - 0.02 * (1 - w), ZT - 0.30]) * (1 - up)
            + ULOCK[int(IA * 0.55)] * up
        )
        path.append([c, mid])
        f = float(ease((ph - 1.022) / 0.026))
        if f > 0:
            Z = ULOCK[IA : IB + 1]
            P = meet(P, int(np.argmin(P[:, 2])), Z, int(np.argmin(Z[:, 2])), f)
        path.append(P)
        if e > ZT + 0.02:
            v = float(ease((e - ZT) / 3))
            path.append([np.array([0.25 * v, 0.22 - 0.335 * v, ZT + 0.02]) * (1 - up) + ULOCK[-1] * up])
        path += [back, groove(e)]
    return fine(np.concatenate([np.asarray(q, float).reshape(-1, 3) for q in path]))


TAIL = np.array(
    [
        [r * math.sin(a), y, HZ + r * math.cos(a)]
        for a, r, y in [
            (-0.515, 8.72, 0.62),
            (-0.53, 8.42, 0.78),
            (-0.58, 7.95, 1.15),
            (-0.68, 7.2, 1.9),
            (-0.85, 6.86, 2.4),
        ]
        + [(-1.1 - 0.15 * i, 6.82, 2.5) for i in range(9)]
    ]
)
arc = lambda P: float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
LST = arc(LLOCK) + 2 * float(np.linalg.norm([ST / 2 - 0.66, 0.05, 0.04]))


def teal(tau, j0=-9):
    k, ph = where(tau)
    live = ph < 1.05
    last = k - 1 if live else k
    path = []
    for j in range(j0, last + 1):
        L = LLOCK + [at_(j, tau), 0, 0]
        path.append(L)
        path.append(L[-1:] + [ST / 2 - 0.66, -0.05, -0.04]) if j < last else None
    if not live:
        Q = look_up(ph, 'Q2', DAT['ph2'])
    elif ph < 0.515:
        w = float(ease((ph - H0) / 0.19))
        Q = DAT['Q2'][-1] * (1 - w) + look_up(0.515, 'Q', DAT['ph']) * w
    else:
        Q = look_up(ph, 'Q', DAT['ph'])
        f = float(ease((ph - 1.022) / 0.026))
        if f > 0:
            Z = np.concatenate([Q[:1], LLOCK, DAT['Q2'][0]])
            Z = even(Z, 600)
            Q = meet(Q, int(np.argmax(Q[:, 2] - 0.02 * np.abs(Q[:, 0]))), Z, int(np.argmax(Z[:, 2])), f)
    path.append(Q[1:])
    out = float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum()) + last * LST
    return fine(np.concatenate(path + [TAIL])), out


def frames(P):
    t = unit(np.gradient(P, axis=0))
    u = np.zeros_like(P)
    a = np.array([0, 1.0, 0])
    u[0] = unit(a - t[0] * (a @ t[0]))
    for i in range(1, len(P)):
        w = u[i - 1] - t[i] * (u[i - 1] @ t[i])
        u[i] = unit(w)
    return u, np.cross(t, u)


def spun(P, seed, off=0.112, rp=0.102, pitch=1.5, nf=15, rf=0.0235, stray=320):
    """three-ply thread: each ply a core and a skin of fibres, wound the other way round, with a few loose ends"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u, v = frames(P)
    rng = np.random.default_rng(seed)
    core = []
    fib = []
    for k in range(3):
        g = 2 * np.pi * s / pitch + 2 * np.pi * k / 3
        c = P + off * (u * np.cos(g)[:, None] + v * np.sin(g)[:, None])
        core.append(c)
        for j in range(nf):
            b = 2 * np.pi * (j + 0.5 * rng.random()) / nf - 2 * np.pi * s / 2.3
            q = rp - rf * 0.9 - 0.012 * rng.random() + 0.006 * np.sin(s * rng.uniform(2, 5) + rng.random() * 6)
            fib.append(c + q[:, None] * (u * np.cos(b)[:, None] + v * np.sin(b)[:, None]))
    L = rng.uniform(0.4, 1.5, stray)
    F = []
    at0 = rng.random(stray) * 170
    for j in range(stray):
        q = np.linspace(0, 1, 9)
        i = np.interp(np.clip(min(at0[j], s[-1]) + q * L[j], 0, s[-1]), s, np.arange(len(P)))
        b = np.stack([np.interp(i, np.arange(len(P)), P[:, m]) for m in range(3)], 1)
        ii = np.clip(i.astype(int), 0, len(P) - 1)
        g = rng.random() * 6.28 + q * rng.normal() * 1.5
        rr = 0.18 + (q**1.6) * rng.uniform(0.04, 0.34)
        F.append(b + rr[:, None] * (u[ii] * np.cos(g)[:, None] + v[ii] * np.sin(g)[:, None]))
    return np.stack(core), np.stack(fib), np.stack(F)


# ---- the hook: an open ring with a point at one end, drawn as one swept shape; teeth on its rim, turned by two small gears so that one always has hold of it
S1 = 0.62 + np.pi / NR  # middle of the first tooth, behind the point


def outline():
    pol = lambda s, r: np.stack([-r * np.sin(s), r * np.cos(s)], 1)
    u = lambda s: np.clip(s / SH, 0, 1)
    sb = np.linspace(0, 1, 44) ** 1.35 * (SH - 0.028)
    ro = lambda s: RH - 0.22 * (1 - np.clip(s / 0.25, 0, 1))
    ri = ro(sb) - (0.036 + 0.714 * u(sb) ** 0.8)
    # inner edge: under the point, round the crook, down the shoulder, then along the bobbin case
    a = np.linspace(0, np.pi / 2, 9)[1:]
    cr = 0.34
    r1 = ri[-1]
    crook = pol(sb[-1] + cr * np.sin(a) / r1, r1 - cr * (1 - np.cos(a)))
    s2 = sb[-1] + cr / r1
    sh = pol(np.full(14, s2), np.linspace(r1 - cr, RB + 0.25, 15)[1:])
    b = np.linspace(0, np.pi / 2, 7)[1:]
    low = pol(s2 + 0.25 * (1 - np.cos(b)) / RB, RB + 0.25 - 0.25 * np.sin(b))
    rest = np.linspace(s2 + 0.03, SE, 420)
    inn = np.concatenate([pol(sb, ri), crook, sh, low, pol(rest, np.full(420, RB))])
    si = np.concatenate(
        [
            sb,
            sb[-1] + np.linspace(0.002, 0.02, 8),
            np.linspace(sb[-1] + 0.022, sb[-1] + 0.045, 14),
            np.linspace(sb[-1] + 0.047, sb[-1] + 0.06, 6),
            np.linspace(sb[-1] + 0.066, SE, 420),
        ]
    )
    # outer edge with its teeth
    pt = 2 * np.pi / NR
    m = int((SE - 0.06 - S1) / pt)
    prof = [
        (-0.40, 13.16),
        (-0.375, 13.22),
        (-0.14, 14.10),
        (-0.115, 14.16),
        (0.115, 14.16),
        (0.14, 14.10),
        (0.375, 13.22),
        (0.40, 13.16),
    ]
    so = [0.0, 0.05, 0.1, 0.17, 0.25, 0.35, 0.45, 0.52, 0.56]
    rr = [float(ro(np.array(x))) for x in so[:-1]] + [13.17]
    for i in range(m):
        so += [S1 + (i + f) * pt for f, _ in prof]
        rr += [r for _, r in prof]
    so += [SE - 0.02, SE]
    rr += [13.16, 12.9]
    so, rr = np.array(so), np.array(rr)
    q = np.sort(np.unique(np.r_[si, so]))
    inn = np.stack([np.interp(q, si, inn[:, k]) for k in range(2)], 1)
    return q, inn, pol(q, np.interp(q, so, rr))


def ring():
    q, A, B = outline()
    n = len(q)
    nm = lambda C, sg: (lambda t: sg * np.stack([-t[:, 1], t[:, 0]], 1))(unit(np.gradient(C, axis=0)))
    a = nm(A, 1.0)
    b = nm(B, 1.0)
    a *= np.sign(np.sum(a * (B - A), 1, keepdims=True) + 1e-9)
    b *= np.sign(np.sum(b * (A - B), 1, keepdims=True) + 1e-9)
    a[56:72] = a[60] * 0 + a[56:72]
    u = np.clip(q / SH, 0, 1)
    yc = 0.80 + (0.5 * (Y0 + Y1) - 0.80) * u
    h = 0.045 + (0.5 * (Y1 - Y0) - 0.045) * u**0.7
    d = np.linalg.norm(A - B, axis=1)
    c = np.minimum(0.11, 0.28 * np.minimum(d, 2 * h))
    c1 = c[:, None]
    P3 = lambda C, y: np.stack([C[:, 0], y, C[:, 1]], 1)
    y0, y1 = yc - h, yc + h
    R_ = [
        P3(B, y0 + c),
        P3(B, y1 - c),
        P3(B + b * c1, y1),
        P3(A + a * c1, y1),
        P3(A, y1 - c),
        P3(A, y0 + c),
        P3(A + a * c1, y0),
        P3(B + b * c1, y0),
    ]
    V = np.stack(R_, 1).reshape(-1, 3)
    m = 8
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij')
    j2 = (j + 1) % m
    Q = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j2, i * m + j2], 2).reshape(-1, 4)
    F = [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
    w = np.arange(m)
    F += [
        np.stack([np.zeros(m - 2, int), w[1:-1], w[2:]], 1),
        np.stack([np.full(m - 2, (n - 1) * m), (n - 1) * m + w[2:], (n - 1) * m + w[1:-1]], 1),
    ]
    M = Mesh(V, np.concatenate(F))
    v = M.V[M.F]
    vol = np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])).sum()
    M.F = M.F if vol > 0 else M.F[:, ::-1]
    return M.smooth(24)


BETA = (math.radians(91), math.radians(269))
RP = (NR + NP) * MOD / 2


@functools.lru_cache(None)
def parts():
    O = {
        k: v
        for k, v in old.parts().items()
        if k
        in ('needle', 'clamp', 'clampscrew', 'plate', 'dog', 'foot', 'footbar', 'footscrew', 'base', 'col0', 'col1')
    }
    Z = XZ @ np.diag([1, 1, 1, 1.0])
    O['ring'] = (ring(), 'gun')
    g = involute(NP, MOD, fil=0.3)
    O['pin0'] = (
        join(
            [
                old.plate_xz(g.difference(disc(1.2, 40)), 0.83, 1.93, 0.07, 2, 24),
                lathe([(0, 0.55), (1.2, 0.55), (1.3, 0.65), (1.3, 9), (0, 9)], 40).xf(XZ),
            ]
        ),
        'steel',
    )
    O['pin1'] = O['pin0']
    for i, b in enumerate(BETA):
        x, z = RP * math.sin(b), HZ + RP * math.cos(b)
        q = unary_union(
            [Point(x, z).buffer(2.7, quad_segs=16), sbox(x - 1.7, 7, x + 1.7, z), sbox(x - 3.4, 7, x + 3.4, 9.6)]
        )
        O[f'post{i}'] = (
            old.plate_xz(fillet(q, 0.9).difference(Point(x, z).buffer(1.32, quad_segs=16)), 3.0, 8.4, 0.35, 3),
            'brass_satin',
        )
    a = np.linspace(0, np.pi / 2, 40)
    O['caserim'] = (
        lathe(
            [
                (8.55, 1.12),
                (8.67, 1.0),
                (9.18, 1.0),
                (9.3, 1.12),
                (9.3, 1.80),
                (9.2, 1.92),
                (8.67, 1.92),
                (8.55, 1.80),
                (8.55, 1.12),
            ],
            200,
        ).xf(XZ),
        'acryl',
    )
    O['dome'] = (lathe(np.c_[9.24 * np.cos(a), 1.86 + (CD + 0.02) * np.sin(a)], 200, 60).xf(XZ), 'film')
    for i, (y0, y1) in enumerate(((1.22, 1.50), (3.72, 4.0))):
        O[f'fl{i}'] = (
            lathe(
                [(2.6, y0), (7.12, y0), (7.2, y0 + 0.08), (7.2, y1 - 0.08), (7.12, y1), (2.6, y1), (2.6, y0)], 160
            ).xf(XZ),
            'acryl',
        )
    O['hub'] = (
        lathe([(1.95, 1.15), (2.95, 1.15), (3.05, 1.25), (3.05, 4.0), (1.95, 4.0), (1.95, 1.15)], 96).xf(XZ),
        'white',
    )
    O['stud'] = (lathe([(0, 0.92), (1.45, 0.92), (1.85, 1.3), (1.85, 6.4), (0, 6.4)], 64).xf(XZ), 'brass_satin')
    return O


XZ = old.XZ
SW = (
    lambda t: t.replace(
        'point p=transform("object",P);', 'point p0=transform("object",P); point p=point(p0[0],p0[2],p0[1]);'
    )
    .replace('transform("object","common",t)', 'transform("object","common",vector(t[0],t[2],t[1]))')
    .replace('transform("object","common",d)', 'transform("object","common",vector(d[0],d[2],d[1]))')
)  # the same marks, but turned about y
FLAG = '''
shader flagged(color c=color(.62,.60,.57), float lo=.05, output color result=0){ vector R1=I-2*dot(I,N)*N; float a=atan2(-I[1],-I[0]), b=atan2(R1[1],R1[0]); float d=abs(mod(b-a+3*M_PI,2*M_PI)-M_PI)*180/M_PI; float m=smoothstep(66,78,d)*(1-smoothstep(98,112,d)); result=c*mix(1.,lo,m); }
'''  # what two black cards beside the lens would do to polished steel, but for the needle alone


def wound():
    """thread on the bobbin: layers laid side to side"""
    nl, nt = 12, 6
    n = nl * nt * 60
    q = np.linspace(0, 1, n)
    w = q * nl
    lay = np.floor(np.minimum(w, nl - 1e-6))
    y = 1.72 + 1.78 * np.abs(((w) % 2) - 1)
    r = 3.25 + lay * 0.305 + 0.305 * sm((w - lay - 0.9) / 0.1)
    an = w * nt * 2 * np.pi
    return np.stack([r * np.cos(an), y, r * np.sin(an)], 1)


# ---- cloth: two layers of plain weave, spun from fibres where the camera is close
def bundle(C, seed, n=11, r=0.178, rf=0.046, pitch=1.25):
    """fibres wound round each centre line in C (yarns, points, 3)"""
    t = unit(np.gradient(C, axis=1))
    a = np.where(np.abs(t[..., 2:3]) < 0.9, np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))
    u = unit(np.cross(t, a))
    v = np.cross(t, u)
    s = np.concatenate([np.zeros((len(C), 1)), np.cumsum(np.linalg.norm(np.diff(C, axis=1), axis=2), 1)], 1)
    rng = np.random.default_rng(seed)
    O = []
    for j in range(n):
        g = 2 * np.pi * (j + rng.random((len(C), 1)) * 0.6) / n + 2 * np.pi * s / pitch + rng.random((len(C), 1)) * 0
        q = (r - rf * 0.7) * (1 - 0.10 * rng.random((len(C), 1))) + 0.008 * np.sin(
            s * rng.uniform(2, 4) + 6 * rng.random((len(C), 1))
        )
        O.append(C + q[..., None] * (u * np.cos(g)[..., None] + v * np.sin(g)[..., None]))
    return np.concatenate(O)


def cloth(tau):
    p = 0.47
    out = []
    x0 = -drawn(tau)
    k, ph = where(tau)
    hs = []
    for j in range(k - 9, k + 1):
        x = at_(j, tau)
        if j < k or ph >= 1.05:
            amp = 0.16
        else:
            dep = ZT - point(ph) if ph < 0.5 else ZB - point(ph)
            rn = float(np.interp(ZM - point(ph), [-1.0, 0, 1.3, 3.2], [0, 0, 0.30, 0.46]))
            amp = max(rn, 0.0 if ph < 0.5 else 0.16 * float(ease((ph - 0.6) / 0.1)))
        hs.append((x, amp))
    xm = np.arange(-46 / p * 8, 46 / p * 8 + 1) * p / 8  # points fixed in the cloth
    for nm, zc in (('c1', ZT - 0.45), ('c2', ZB + 0.45)):
        ys = np.arange(CUT + 0.22, 17.5, p)
        xs = xm + x0
        z = zc + 0.17 * np.sin(np.pi * xm / p + np.pi * np.arange(len(ys))[:, None])
        Y = np.repeat(ys[:, None], len(xs), 1)
        for h, am in hs:
            g = np.exp(-(((xs - h) / 0.62) ** 2)) * am
            Y[0] += g * 0.95
            Y[1] += g * 0.40
        A = np.stack([np.repeat(xs[None], len(ys), 0), Y, z], 2)
        kk = np.arange(math.ceil(-46 / p), math.floor(46 / p))
        xw = kk * p + x0
        yy = np.arange(CUT, 17.5, p / 8)
        B = np.stack(
            [
                np.repeat(xw[:, None], len(yy), 1),
                np.repeat(yy[None], len(kk), 0),
                zc - 0.17 * np.sin(np.pi * (yy[None] - CUT - 0.22) / p + np.pi * kk[:, None]),
            ],
            2,
        )
        for h, am in hs:
            d = xw - h
            B[:, :, 0] += (np.where(d >= 0, 1, -1) * am * 1.05 * np.exp(-((d / 0.62) ** 2)))[:, None] * np.exp(
                -(((yy - 0.3) / 0.7) ** 2)
            )[None]
        out.append((nm, A, B, kk))
    return out


def fluff(A, B, seed, n=1500):
    """loose fibres standing off the yarns, and a little fraying where the cloth is cut"""
    rng = np.random.default_rng(seed)
    q = np.linspace(0, 1, 7)
    i = rng.integers(0, 5, n)
    j = rng.integers(4, A.shape[1] - 16, n)
    th = rng.uniform(-0.4, 3.5, n)
    L = rng.uniform(0.25, 0.9, n)
    up = rng.uniform(0.03, 0.24, n)
    bw = rng.normal(0, 0.08, n)
    d = rng.choice([-1, 1], n)
    c = A[i, j]
    s = np.array([1.0, 0, 0])
    nn = np.stack([0 * th, -np.cos(th), np.sin(th)], 1)
    P = (
        c[:, None]
        + s * (d * L)[:, None, None] * q[None, :, None]
        + nn[:, None] * (0.165 + up[:, None] * np.sin(q * np.pi * 0.62)[None])[..., None]
    )
    P[..., 1] += bw[:, None] * q**2
    k = len(B)
    m = 5
    e = B[:, 0]
    g = rng.uniform(0.10, 0.34, (k, m))
    a = rng.normal(0, 0.09, (k, m, 2))
    o = rng.uniform(-0.11, 0.11, (k, m, 2))
    F = e[:, None, None] + np.stack(
        [o[..., :1] + a[..., :1] * q**1.5, 0.12 - (0.12 + g[..., None]) * q, o[..., 1:] + a[..., 1:] * q**1.5], 3
    )
    return np.concatenate([P, F.reshape(-1, 7, 3)])


def scene(tau, cam, close=True):
    S = Scene()
    studio.materials(S)
    studio.table(S)
    k, ph = where(tau)
    O = parts()
    H = T(0, 0, HZ)
    a = hook(ph)
    m = S.mat
    Tl, out = teal(tau)
    BB = R('y', math.degrees(out / 6.8))
    for q, (me, mat) in O.items():
        M = np.eye(4)
        if q in ('needle', 'clamp', 'clampscrew'):
            M = T(0, 0, point(ph))
        elif q == 'ring':
            M = H @ R('y', math.degrees(a))
        elif q[:3] == 'pin':
            b = BETA[int(q[3])]
            ga = math.atan2(-math.cos(b), -math.sin(b))
            rho = ga + np.pi / NP + (a + 4 * np.pi * k - (b + S1)) * NR / NP
            M = T(RP * math.sin(b), 0, HZ + RP * math.cos(b)) @ R('y', -math.degrees(rho))
        elif q in ('fl0', 'fl1', 'hub'):
            M = H @ BB
        elif q in ('caserim', 'dome', 'stud'):
            M = H
        elif q[:4] == 'foot':
            M = T(0, 0, ZT + 0.12)
        elif q == 'dog':
            w = (tau - 0.05 + 0.5) % 1 - 0.5
            up = float(ease((w + 0.07) / 0.06) * (1 - ease((w - 0.155) / 0.06)))
            M = T(1.2 - ST * float(ease(w / 0.15)) * (1 - float(ease((w - 0.22) / 0.26))), 0, ZB - 0.75 + 0.45 * up)
        S.add('m_' + q, me, mat, M)
    for nm, P, mat, sd in (('up', orange(tau), 'th_o', 1), ('lo', Tl, 'th_b', 2)):
        c, f, x = spun(P, sd, nf=15 if close else 9)
        S.add(nm, Curves(c, 0.086), mat)
        S.add(nm + 'f', Curves(f, 0.0235 if close else 0.03), mat)
        S.add(nm + 'x', Curves(x, 0.0075), mat)
    S.add('wound', Curves(wound()[None], 0.172), 'th_b', H @ BB)
    c0 = ST  # the closely modelled stretch of cloth stays the same all through the slow clip
    for nm, A, B, kk in cloth(tau):
        if close:
            i0, i1 = [
                int(np.searchsorted(np.arange(-46 / 0.47 * 8, 46 / 0.47 * 8 + 1) * 0.47 / 8, c0 + d))
                for d in (-19.0, 15.0)
            ]
            nr = 15
            na = (kk * 0.47 > c0 - 19.0) & (kk * 0.47 < c0 + 15.0)
            nb_ = int(7.3 / 0.47 * 8)
            S.add(nm + 'an', Curves(bundle(A[:nr, i0:i1], 3), 0.046), nm)
            S.add(nm + 'ac', Curves(A[:nr, i0:i1], 0.115), nm)
            S.add(nm + 'bn', Curves(bundle(B[na][:, :nb_], 4), 0.046), nm)
            S.add(nm + 'bc', Curves(B[na][:, :nb_], 0.115), nm)
            S.add(nm + 'fl', Curves(fluff(A[:nr, i0:i1], B[na], 5), 0.0075), nm)
            S.add(nm + 'a0', Curves(A[:nr, : i0 + 1], 0.205), nm)
            S.add(nm + 'a1', Curves(A[:nr, i1 - 1 :], 0.205), nm)
            S.add(nm + 'a2', Curves(A[nr:], 0.205), nm)
            S.add(nm + 'b0', Curves(B[na][:, nb_ - 1 :], 0.2), nm)
            S.add(nm + 'b1', Curves(B[~na], 0.2), nm)
        else:
            S.add(nm + 'a', Curves(A[:, ::2], 0.21), nm)
            S.add(nm + 'b', Curves(B[:, ::2], 0.205), nm)
    m['th_o'] = dict(
        base_color=(0.88, 0.15, 0.018),
        specular_roughness=0.42,
        specular_weight=0.6,
        fuzz_weight=0.25,
        fuzz_color=(1, 0.55, 0.3),
        fuzz_roughness=0.4,
    )
    m['th_b'] = dict(
        base_color=(0.010, 0.25, 0.31),
        specular_roughness=0.42,
        specular_weight=0.6,
        fuzz_weight=0.25,
        fuzz_color=(0.4, 0.8, 0.9),
        fuzz_roughness=0.4,
    )
    m['c1'] = dict(
        base_color=(0.82, 0.80, 0.74),
        specular_roughness=0.6,
        specular_weight=0.4,
        fuzz_weight=0.4,
        fuzz_roughness=0.5,
    )
    m['c2'] = dict(
        base_color=(0.29, 0.39, 0.50),
        specular_roughness=0.6,
        specular_weight=0.4,
        fuzz_weight=0.4,
        fuzz_roughness=0.5,
    )
    m['needle'] = dict(
        {q: v for q, v in m['steel'].items() if q != 'pre'},
        pre=osl('nd_c', FLAG),
        base_color='@nd_c',
        specular_color='@nd_c',
    )
    [o.update(mat='needle') for o in S.obj if o['name'] == 'm_needle']
    m['gun'] = dict(
        {q: v for q, v in m['steel'].items() if q != 'pre'},
        base_color=(0.30, 0.31, 0.33),
        specular_color=(0.8, 0.82, 0.86),
    )
    turned = lambda n, c, sp, lo, hi, an, fine, **k: m.update(
        {
            n: dict(
                pre=osl(n + '_t', SW(TANG), mode=1)
                + osl(n + '_n', SW(NORM), mode=1, fine=fine, wave=0.010, ws=0.35)
                + osl(n + '_r', ROUGH, lo=lo, hi=hi, s=0.22, smudge=0.45),
                base_color=c,
                base_metalness=1.0,
                specular_color=sp,
                geometry_tangent='@' + n + '_t',
                geometry_normal='@' + n + '_n',
                specular_roughness='@' + n + '_r',
                specular_roughness_anisotropy=an,
                **k,
            )
        }
    )
    turned(
        'gun',
        (0.44, 0.445, 0.46),
        (0.93, 0.94, 0.96),
        0.15,
        0.29,
        0.80,
        0.045,
        coat_weight=0.30,
        coat_roughness=0.07,
        coat_ior=1.47,
    )
    turned('pinst', (0.62, 0.60, 0.57), (0.95, 0.95, 0.95), 0.13, 0.25, 0.72, 0.035)
    [o.update(mat='pinst') for o in S.obj if o['name'] in ('m_pin0', 'm_pin1')]
    m['steel'] = dict(
        m['steel'],
        pre=osl('steel_t', TANG, mode=0, a=0.0)
        + osl('steel_n', NORM, mode=0, a=0.0, fine=0.030, wave=0.008, ws=0.3)
        + osl('steel_r', ROUGH, lo=0.14, hi=0.27, s=0.25, smudge=0.4),
        specular_roughness_anisotropy=0.62,
    )
    m['white'] = dict(base_color=(0.80, 0.80, 0.78), specular_roughness=0.3)
    m['acryl'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        specular_ior=1.47,
        specular_roughness=0.0,
        transmission_color=(0.955, 0.985, 0.985),
        transmission_depth=0.0,
    )
    m['film'] = dict(
        base_weight=0.0,
        transmission_weight=1.0,
        specular_ior=1.47,
        specular_roughness=0.0,
        geometry_thin_walled=True,
        transmission_color=(0.985, 0.995, 0.995),
    )
    studio.studio(S, scale=0.8, key=2.9)
    S.cam = cam
    S.opt.update(GI_transmission_depth=12)
    return S


# ---- the slow clip: which part of the stitch is shown when, and from where
DUR = 18.5
KEYS = [  # seconds, part of the turn, bearing, height angle, width of view, what the camera looks at
    (0.0, 0.175, 24, 9, 23, (-0.2, 0.2, 46.6)),
    (2.6, 0.40, 46, 7, 17, (0, 0.4, 43.0)),
    (4.0, 0.497, 62, 6, 12.6, (0, 0.7, 40.3)),
    (6.3, 0.586, 63, 6, 11.8, (0.25, 0.8, 40.3)),
    (8.0, 0.634, 57, 6, 15.5, (1.3, 0.9, 39.6)),
    (9.7, 0.72, 42, 8, 32, (0.2, 1.6, 34.0)),
    (11.3, 0.815, 26, 8, 36.5, (0, 1.8, 32.4)),
    (12.9, 0.905, -6, 8, 35, (-0.6, 1.8, 33.0)),
    (14.1, 0.962, -38, 9, 21, (-2.6, 0.7, 38.6)),
    (15.2, 1.018, -40, 8, 11.5, (-0.5, 0.4, 43.5)),
    (16.2, 1.05, -24, 7, 10.5, (-0.1, 0.3, 44.7)),
    (18.5, 1.24, -10, 7, 14.5, (-1.8, 0.3, 44.9)),
]


def keyed(sec):
    from scipy.interpolate import PchipInterpolator as pc

    t = [k[0] for k in KEYS]
    v = np.array([[k[1], k[2], k[3], math.log(k[4]), *k[5]] for k in KEYS])
    s = min(max(sec, t[0]), t[-1])
    q = pc(t, v, axis=0)
    w = np.array([-0.24, -0.12, 0, 0.12, 0.24])
    g = np.exp(-0.5 * (w / 0.14) ** 2)
    g /= g.sum()
    r = sum(gi * q(min(max(s + wi, t[0]), t[-1])) for gi, wi in zip(g, w))
    r[0] = q(s)[0]
    return r  # eased a little more than the curve through the keys


def slow(sec, ap=0.85, D=105.0):
    r = keyed(sec)
    a, e = math.radians(r[1]), math.radians(r[2])
    to = r[4:7]
    w = math.exp(r[3])
    ey = to + D * np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    return float(r[0]), dict(
        M=look(ey, to),
        fov=math.degrees(2 * math.atan(w / 2 / D)),
        ap=ap * float(np.clip(w / 24, 0.55, 1.0)),
        focus=D - 0.2,
    )
