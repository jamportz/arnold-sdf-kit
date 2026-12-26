# Shot 20: a shaving leaves the sharpener. The strip is the pencil's own skin: unrolled from the cone, re-rolled as another cone, never stretched.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys
from core import *
import studio
from oslib import *

AL = math.radians(11.5)
SA, CA, TA = math.sin(AL), math.cos(AL), math.tan(AL)
AP = 3.45
RC = 0.9
PAINT = 0.13
LEAD = 1.05
ZC = 7.0
THK = 0.17
REVS = 5.2
X0 = 0.0
K00 = 1 / math.tan(math.radians(33.0))
KGR = 0.30
LIFT = math.radians(26.0)


def rhex(th):
    """outside radius of the pencil at angle th: flats at AP from the axis, corners rounded"""
    d = (np.asarray(th) + np.pi / 6) % (np.pi / 3) - np.pi / 6
    c = AP - RC
    # flat centred on d=0
    cor = (AP - RC) / math.cos(np.pi / 6)
    u = np.pi / 6 - np.abs(d)
    r1 = AP / np.cos(d)
    r2 = cor * np.cos(u) + np.sqrt(np.maximum(RC**2 - (cor * np.sin(u)) ** 2, 0))
    y = AP * np.tan(np.abs(d))
    return np.where(y < (AP - RC) * math.tan(np.pi / 6), r1, r2)


def turn(t):
    return 2 * np.pi * REVS * t  # angle the pencil has turned


FEED = THK / SA  # how far it moves in per turn
GEN = np.array([CA, 0, SA])
APEX = np.array([X0, 0, ZC])


def frame(kg, n, ds, d0, t0):
    """unit-speed curve on the sphere with geodesic curvature kg: the ruling directions of an unstretched strip"""
    D = np.empty((n, 3))
    T_ = np.empty((n, 3))
    d = d0 / np.linalg.norm(d0)
    t = t0 - d * (t0 @ d)
    t /= np.linalg.norm(t)
    for i in range(n):
        D[i] = d
        T_[i] = t
        b = np.cross(d, t)
        a = -d + kg[i] * b
        dm = d + t * ds * 0.5
        tm = t + a * ds * 0.5
        dm /= np.linalg.norm(dm)
        tm -= dm * (tm @ dm)
        tm /= np.linalg.norm(tm)
        a = -dm + kg[i] * np.cross(dm, tm)
        d = d + tm * ds
        t = t + a * ds
        d /= np.linalg.norm(d)
        t -= d * (t @ d)
        t /= np.linalg.norm(t)
    return D, T_


def noise1(x, s):  # smooth value noise
    x = np.asarray(x, float)
    i = np.floor(x).astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    h = lambda k: np.modf(np.sin((k + s) * 127.1) * 43758.5453)[0]
    return h(i) * (1 - f) + h(i + 1) * f


def shaving(t, nr=30, dth=0.028, ref=None):
    A = turn(t)
    n = max(int((A if ref is None else ref) / dth), 4)
    th = np.linspace(A, 0, n)
    age = A - th
    psi = age * SA
    ds = psi[1] - psi[0]  # th: pencil angle where each ruling was cut
    # curl tightens steadily with age. Where curvature only ever grows, each turn lies inside the one before (Kneser), so the strip can never cut into itself or the metal.
    q = np.linspace(0, A, max(int(A / dth), 4) * 2 + 2)
    g = np.maximum(1 + 0.85 * noise1(q * 0.9, 3) + 0.45 * noise1(q * 2.7, 9), 0.05)
    G = np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * np.diff(q))] * SA
    grow = G[-1] - np.interp(th, q, G)
    kg = -(K00 + KGR * grow) * np.clip(psi / 0.10, 0.12, 1)
    t0 = np.array([0, -math.cos(LIFT), math.sin(LIFT)])
    D, T_ = frame(kg, n, ds, GEN, t0)
    s1 = rhex(th) / SA
    edge = noise1(th * 7.0, 5) * 0.5 + noise1(th * 21.0, 6) * 0.22
    s0 = 5.0 + 0.55 * edge + 0.35 * noise1(th * 1.7, 11)
    first = np.clip((th) / 0.9, 0, 1) ** 0.7
    s1 = s0 + (s1 - s0) * np.maximum(first, 0.03)
    w = np.linspace(0, 1, nr)
    w = np.where(w > 0.86, 0.86 + (w - 0.86) * 1.0, w)
    s = s0[:, None] + (s1 - s0)[:, None] * w[None]
    X = APEX + D[:, None] * s[:, :, None]
    N = np.cross(D, T_)
    rip = (
        0.10 * np.sin(th * 6 + 1.0)[:, None] * w[None] ** 3
        + 0.05 * np.sin(th * 17)[:, None] * w[None] ** 4
        + 0.04 * (noise1(th * 9, 2)[:, None]) * (1 - w[None]) ** 3
    ) * np.minimum(age / 0.5, 1)[:, None]
    X = X + N[:, None] * rip[:, :, None]
    r = s * SA
    xm = s * CA + FEED * (th / (2 * np.pi))[:, None]
    pr = np.stack([xm, r * np.cos(th)[:, None], r * np.sin(th)[:, None]], 2)
    return X, N, pr, th


def shell(X, N, pr, h, raw=False):
    n, m = X.shape[:2]
    P = np.concatenate([(X + N[:, None] * h / 2).reshape(-1, 3), (X - N[:, None] * h / 2).reshape(-1, 3)])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    Q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], 2).reshape(-1, 4)
    o = n * m
    k = np.arange(n - 1)
    q = np.arange(m - 1)
    E = [
        np.stack([k * m, (k + 1) * m, o + (k + 1) * m, o + k * m], 1),
        np.stack([k * m + m - 1, o + k * m + m - 1, o + (k + 1) * m + m - 1, (k + 1) * m + m - 1], 1),
        np.stack([q, o + q, o + q + 1, q + 1], 1),
        np.stack([(n - 1) * m + q, (n - 1) * m + q + 1, o + (n - 1) * m + q + 1, o + (n - 1) * m + q], 1),
    ]
    M = Mesh(P, np.concatenate([Q[:, ::-1], Q + o] + E))
    M.A = {'pref': np.concatenate([pr.reshape(-1, 3)] * 2)}
    return M if raw else M.smooth(50)


def pencil(t, L=120.0, na=720, ref=None):
    """the pencil as it stands in the sharpener now; every point remembers where it is in the wood"""
    A = turn(t)
    ph = np.arange(na) * 2 * np.pi / na - (0 if ref is None else A - ref)
    th = ph - np.pi / 2 + A  # blade sits at the top (phi=90 deg)
    lag = ((ph - np.pi / 2) % (2 * np.pi)) / (2 * np.pi)
    xs = np.concatenate([np.linspace(0, 14, 60)[:-1], np.linspace(14, 22.5, 150)[:-1], np.linspace(22.5, L, 40)])
    rc = (
        np.maximum((xs[:, None] - X0 + FEED * 0 * lag[None]), 0) * TA
        + THK * (lag[None] - 1) * 1.0 * 0
        + THK * (lag[None]) * (xs[:, None] > 0)
    )
    rh = rhex(th)[None]
    r = np.minimum(np.maximum(rc, 0.05), rh)
    V = np.stack([np.repeat(xs[:, None], na, 1), r * np.cos(ph)[None], r * np.sin(ph)[None] + ZC], 2)
    xm = xs[:, None] + FEED * (A / (2 * np.pi))
    pr = np.stack([np.repeat(xm, na, 1), r * np.cos(th)[None], r * np.sin(th)[None]], 2)
    n = len(xs)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(na), indexing='ij')
    j2 = (j + 1) % na
    Q = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + j2, i * na + j2], 2).reshape(-1, 4)
    M = Mesh(V.reshape(-1, 3), Q)
    M.A = {'pref': pr.reshape(-1, 3)}
    return M if ref is not None else M.smooth(24)


def sharpener():
    import manifold3d as mf

    def tom(m):
        return mf.Manifold(
            mf.Mesh(vert_properties=np.asarray(m.V, np.float32), tri_verts=np.asarray(m.tri(), np.uint32))
        )

    # side view outline (x,z), top face follows the blade
    top = lambda x: ZC + (x - X0) * TA + 1.25
    prof = (
        Polygon([(-3.2, 0), (25.0, 0), (25.0, top(25.0)), (-3.2, top(-3.2))])
        .buffer(-1.0, join_style=1)
        .buffer(1.0, quad_segs=8)
    )
    W = 15.4
    b = extrude(prof, W, 0.55, 4, -W / 2, ang=0)
    b.V = np.c_[b.V[:, 0], -b.V[:, 2], b.V[:, 1]]
    body = tom(Mesh(b.V, b.F))
    if body.volume() < 0:
        body = tom(Mesh(b.V, b.F[:, ::-1]))
    cone = (
        mf.Manifold.revolve(
            mf.CrossSection(
                [
                    np.array(
                        [
                            [0, -6.0],
                            [0.55, -6.0],
                            [0.55, 0.6],
                            [24.6 * TA + 0.55, 24.6],
                            [27 * TA + 0.95, 27.2],
                            [0, 27.2],
                        ]
                    )
                ]
            ),
            160,
        )
        .rotate([0, 90, 0])
        .translate([X0, 0, ZC])
    )
    body = body - cone
    # opening beside the blade: everything above the ruling on the far side, plus the seat the blade lies in
    a = math.degrees(AL)
    sl = mf.Manifold.cube([21.0, 6.4, 9]).translate([1.6, -0.02, -0.9]).rotate([0, -a, 0]).translate([X0, 0, ZC])
    sl2 = mf.Manifold.cylinder(30, 3.0, 3.0, 64).rotate([90, 0, 0]).translate([0, 15, 0])
    body = body - sl
    seat = mf.Manifold.cube([24.4, 20, 6]).translate([0.2, -20.0, 0.0]).rotate([0, -a, 0]).translate([X0, 0, ZC])
    body = body - seat
    # finger grips
    for x in (4.0, 8.2, 12.4, 16.6, 20.8):
        for s in (-1, 1):
            body = body - mf.Manifold.cylinder(40, 1.25, 1.25, 40).translate([x, s * (W / 2 + 0.62), -5])
    m = body.to_mesh()
    B = Mesh(m.vert_properties[:, :3], m.tri_verts).smooth(28)
    # blade: 23 by 8 mm, ground edge along the ruling, one screw
    bl = [(-8.0, 0.0), (-1.7, 0.0), (0.0, 0.02), (-1.7, 0.62), (-8.0, 0.62)]
    q = Polygon(bl)
    Bl = extrude(q, 22.4, 0.04, 1, 0, ang=0)
    Bl.V = np.c_[Bl.V[:, 2] + 0.9, Bl.V[:, 0], Bl.V[:, 1]]
    Bl = Mesh(Bl.V, Bl.F)
    hole = mf.Manifold.cylinder(9, 1.7, 1.7, 48).translate([12.0, -4.8, -3])
    MB = tom(Bl)
    MB = tom(Mesh(Bl.V, Bl.F[:, ::-1])) if MB.volume() < 0 else MB
    mm = (MB - hole).to_mesh()
    Bl = Mesh(mm.vert_properties[:, :3], mm.tri_verts).smooth(20)
    Mt = T(X0, 0, ZC) @ R('y', -a)
    return B, Bl, Mt


PEN = '''
float depth_in(point p, float a, float rc){ float x=abs(p[2]), y=abs(p[1]); float kx=-0.8660254, ky=0.5, kz=0.5773503; float r=a-rc; float d=2*min(kx*x+ky*y,0.); x-=d*kx; y-=d*ky; x-=clamp(x,-kz*r,kz*r); y-=r; return rc-sqrt(x*x+y*y)*((y>0)?1.:-1.); }
shader pen_c(color p=0, color paint=color(.60,.020,.012), color w0=color(.70,.47,.31), color w1=color(.45,.25,.14), int what=0, output color result=0){
  float r=sqrt(p[1]*p[1]+p[2]*p[2]); float dp=depth_in(point(p[0],p[1],p[2]),3.45,.9);
  point q=point(p[0]*.10,p[1]*5.5,p[2]*5.5); float g=.5+.5*(float)noise("snoise",q); float g2=.5+.5*(float)noise("snoise",point(p[0]*.35,p[1]*17,p[2]*17)); float ring=p[1]*.72+p[2]*.69+.25*(float)noise("snoise",point(p[0]*.03,p[1]*.4,p[2]*.4)); ring=ring*1.15-floor(ring*1.15); float late=smoothstep(.55,.93,ring)*(1-smoothstep(.95,1.,ring));
  color w=mix(w0,w1,clamp(.34*g+.24*g2+.55*late-.10,0,1)); float smud=1-smoothstep(1.05,1.75,r+.18*(float)noise("snoise",p*4.)); w=mix(w,color(.10,.095,.095),smud*.75);
  float isl=1-smoothstep(1.03,1.07,r); float isp=1-smoothstep(.125,.135,dp); float prim=smoothstep(.095,.105,dp)*isp;
  if(what==0){ color c=mix(w,color(.045,.045,.048),isl); result=mix(mix(c,paint,isp),color(.78,.70,.60),prim); }
  else if(what==1){ float ro=mix(.62-.1*g2,.34,isl); result=color(mix(ro,.16,isp)); }
  else if(what==2) result=color(isp*(1-prim)); else result=color(isl); }
'''


def mats(S):
    m = S.mat
    ud = node('user_data_rgb', 'ud_pref', attribute='"pref"', default=(0, 0, 0))
    o = [ud]
    for k, w in (('pc', 0), ('pr', 1), ('pp', 2)):
        o.append(osl(k, PEN, what=w).replace('\n param_what', '\n param_p ud_pref\n param_what'))
    m['pencil'] = dict(
        pre=''.join(o),
        base_color='@pc',
        specular_roughness='@pr.r',
        coat_weight='@pp.r',
        coat_roughness=0.05,
        base_diffuse_roughness=0.3,
        pv=None,
    )
    m['shave'] = dict(
        base_color='@pc',
        subsurface_color='@pc',
        subsurface_weight=0.62,
        geometry_thin_walled=True,
        specular_roughness=0.55,
        specular_weight=0.5,
        subsurface_scatter_anisotropy=0.0,
        base_diffuse_roughness=0.5,
    )


def scene(t, cam=None, dt=1 / 216.0):
    S = Scene()
    studio.materials(S)
    mats(S)
    studio.table(S)
    B, Bl, Mt = _sh()
    S.add('body', B, 'brass_satin')
    S.add('blade', Bl, 'steel', Mt)
    sc = lathe(
        [(0, 1.22), (1.7, 1.18), (2.25, 1.08), (2.5, 0.88), (2.55, 0.66), (1.6, 0.62), (1.6, -2.0), (0, -2.0)][::-1],
        64,
    )
    S.add('scr', sc, 'brass', Mt @ T(12.0, -4.8, 0))
    sl = rbox(4.3, 0.56, 0.5, 0.1, 0.05, 1)
    S.add('scrs', sl, 'black', Mt @ T(12.0, -4.8, 0.83) @ R('z', 38))
    A = turn(t)
    pm = pencil(t)
    X, N, pr, th = shaving(t)
    sm = shell(X, N, pr, THK)
    if dt:
        moved(pm, pencil(t + dt, ref=A).V)
        moved(sm, shell(*shaving(t + dt, ref=A)[:3], THK, raw=True).V)
    S.add('pencil', pm, 'pencil')
    S.add('shave', sm, 'shave')
    studio.studio(S, scale=0.8)
    S.cam = cam or camera(t)
    return S


import functools

_sh = functools.lru_cache(None)(sharpener)


def camera(t):
    e = np.array([-19.0, -64.0, 37.0])
    to = np.array([12.5, 0.0, 12.5])
    return dict(M=look(e, to), fov=36.0, focus=float(np.linalg.norm(e - to)) - 6, ap=0.55)
