# The finished clips: how many frames each has, and what each frame looks like.
from where import HERE
import sys
from core import *

FPS = 24
qe = lambda u: (lambda u: u * u * u * (10 - 15 * u + 6 * u * u))(min(max(u, 0.0), 1.0))


def cams(K, sec):
    """camera through keys (seconds, eye, target, field of view, aperture, focus shift): smooth between, no stops"""
    from scipy.interpolate import PchipInterpolator as pc

    t = [k[0] for k in K]
    f = lambda i: np.array([np.ravel(k[i]) for k in K], float)
    g = lambda i: pc(t, f(i), axis=0)(min(max(sec, t[0]), t[-1]))
    e, to, fov, ap, fo = g(1), g(2), float(g(3)[0]), float(g(4)[0]), float(g(5)[0])
    return dict(M=look(e, to), fov=fov, ap=ap, focus=float(np.linalg.norm(e - to)) + fo)


def orbit(K, sec):
    """the same, with the eye given as bearing, height angle and distance round the target"""

    def ey(k):
        a, e, d = math.radians(k[1]), math.radians(k[2]), k[3]
        return np.array(k[4]) + d * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])

    from scipy.interpolate import PchipInterpolator as pc

    t = [k[0] for k in K]
    g = lambda i: pc(t, np.array([np.ravel(k[i]) for k in K], float), axis=0)(min(max(sec, t[0]), t[-1]))
    k = [0, *(float(g(i)[0]) for i in (1, 2, 3)), g(4)]
    e = ey(k)
    return dict(M=look(e, k[4]), fov=float(g(5)[0]), ap=float(g(6)[0]), focus=k[3] + float(g(7)[0]))


STD = dict(
    aa=4, gi=(1, 1, 1), depth=(3, 5, 10)
)  # one bounce sample each way and two light samples: a third of the time of 2/2/3, and no visible difference after denoising
FINE = dict(
    STD, aa=3
)  # nine camera samples: compared with a clean 81-sample patch these clips look the same as with sixteen


def std(S, **k):
    S.opt.update(light_samples=2, **k)
    return S


def pencil(i):
    import pencil_shot as p

    u = i / 215.0
    s = i / FPS
    c = lambda s: orbit(
        [
            (0, -97, 27, 84, (11, 0, 9.5), 36, 0.45, -5),
            (2.5, -86, 30, 78, (11, 0, 11.0), 36, 0.45, -5),
            (9, -36, 37, 66, (10.6, -0.5, 14.6), 36, 0.45, -5),
        ],
        s,
    )
    S = p.scene(0.03 + 0.97 * u, c(s), dt=0.97 / 215)
    S.cam = dict(S.cam, M=[S.cam['M'], c(s + 1 / FPS)['M']])
    return std(S), FINE


def lock(i):
    import lock_shot as m

    a, b = m.slow(i / FPS), m.slow((i + 1) / FPS)
    return std(blur(m.scene(*a), m.scene(*b))), FINE


def stitch(
    i,
):  # the first clip again with the lower thread on the right side of the bobbin: two stitches, one slowly, one quicker
    import lock_shot as m
    import stitch_shot as o

    f = lambda s: m.scene(0.06 + 1.05 * (s / 9) + 0.99 * (s / 9) ** 2, o.camera(s), close=False)
    return std(blur(f(i / FPS), f((i + 1) / FPS))), FINE


def hooks(i):
    import hooks_shot as m

    s = i / FPS

    def c(s):
        f = float(m.front(s))
        u = qe((s - 0.6) / 7.6)
        to = np.array([f - 3.0 - 1.0 * u, -1.5 * u, 4.8 - 1.5 * u])
        a, e, d = math.radians(-101 - 22 * u), math.radians(15 - 5.5 * u), 52 - 17 * u
        return dict(
            M=look(to + d * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]), to),
            fov=30.0,
            ap=0.34,
            focus=d - 6.5 + 1.5 * u,
        )

    S = blur(m.scene(s, c(s)), m.scene(s + 1 / FPS, c(s + 1 / FPS)))
    return std(S), STD


def writer(i):
    import writer_shot as m

    s = i / FPS
    c = lambda s: cams(
        [
            (0, (-112, 36, 142), (4, 128, 46), 34, 1.1, -4),
            (2.2, (-138, -6, 150), (0, 121, 45), 35, 1.0, -4),
            (4.9, (-212, -282, 238), (-12, 74, 26), 36, 0.7, -10),
            (7.3, (-108, -190, 152), (-9, 38, 26), 34, 0.9, -6),
            (10.0, (-66, -112, 104), (-3, 25, 25.5), 34, 1.0, -3),
        ],
        s,
    )
    S = m.scene(i / 240.0, c(s), shutter=1 / 240.0)
    S.cam = dict(S.cam, M=[S.cam['M'], c(s + 1 / FPS)['M']])
    return std(S), STD


def shadow(i):
    import shadow_shot as m

    s = i / FPS
    c = lambda s: orbit(
        [(0, -97, 8, 565, (66, 45, 80), 27.6, 0.8, -30), (9, -88, 9.5, 545, (66, 45, 80), 27.6, 0.8, -30)], s
    )
    S = m.scene(s, c(s), shutter=1 / FPS)
    S.cam = dict(S.cam, M=[S.cam['M'], c(s + 1 / FPS)['M']])
    return std(S), STD


def ladybird(i):
    import ladybird_shot as m

    s = i / FPS
    S = m.scene(s)
    S.cam = dict(S.cam, M=[S.cam['M'], m.camera(s + 1 / FPS)['M']])
    return std(S), STD


def snail(i):
    import snail_shot as m

    s = i / FPS
    return std(m.scene(s)), STD


def ice(i):
    import ice_shot as m

    return std(m.clip(i)), dict(aa=4, depth=(2, 6, 20), gi=(2, 1, 1))


def velcro(i):
    import velcro_shot as m

    return blur(m.scene(i / FPS), m.scene((i + 1) / FPS)), dict(aa=3, gi=(1, 1, 1), depth=(1, 2, 7))


def balloon(i):
    import balloon_shot as m

    return m.scene(i), dict(aa=3, gi=(1, 1, 1), depth=(1, 2, 9))


def egg(i):
    import egg_shot as m

    return m.scene(i / FPS), dict(aa=3, gi=(1, 1, 1), depth=(2, 2, 9))


def coffee(i):
    import coffee_shot as m

    return m.scene(i), dict(aa=3, gi=(1, 1, 1), depth=(1, 2, 11))


def rain_cloud(i):
    import cloud_shot as m

    return m.scene(i), dict(aa=3, gi=(1, 1, 1), depth=(3, 4, 12))


# name: (frames, function from frame number to scene and render settings)
CLIPS = {
    'egg': (240, egg),
    'balloon': (240, balloon),
    'coffee': (240, coffee),
    'rain-cloud': (240, rain_cloud),
    'velcro': (300, velcro),
    'stitch': (216, stitch),
    'lock': (444, lock),
    'writer': (240, writer),
    'ladybird': (216, ladybird),
    'ice': (216, ice),
    'snail': (216, snail),
    'pencil': (216, pencil),
    'hooks': (216, hooks),
    'shadow': (216, shadow),
}
