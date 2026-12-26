# Shot 26: a tangle of copper wire turns in front of a white card; at three angles its shadow is a picture.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys

ARG = sys.argv[1:]
sys.argv = sys.argv[:1] + ['0', '0']
from core import *
import studio, shadow_hull as H, shadow_wire as W
from scipy.ndimage import gaussian_filter1d as gf

UP = 14.0
DUR = 9.0
ANG = [W.A[0], W.A[1], W.A[2]]
KEYS = [(0, -62), (1.9, ANG[0]), (3.0, ANG[0]), (4.5, ANG[1]), (5.6, ANG[1]), (7.1, ANG[2]), (9.0, ANG[2])]


def angle(sec):
    for (a, x), (b, y) in zip(KEYS, KEYS[1:]):
        if sec <= b:
            u = (sec - a) / (b - a)
            w = u * u * u * (10 - 15 * u + 6 * u * u)
            return x + (y - x) * w
    return KEYS[-1][1]


def wire():
    ps = np.load((HERE + '/shadow/wire.npy'), allow_pickle=True)
    ms = []
    for p in ps:
        p = np.array(list(p), float)
        if len(p) < 4:
            continue
        q = gf(p, 1.6, axis=0, mode='nearest')
        q[0], q[-1] = p[0], p[-1]
        ms.append(tube(q, 0.47, 10, ang=80))
    return join(ms)


def scene(sec, cam=None, shutter=None):
    S = Scene()
    studio.materials(S)
    studio.table(S)
    a = angle(sec)
    Ms = [T(0, 0, UP) @ R('z', angle(q)) for q in ([sec] if not shutter else [sec, sec + shutter])]
    Ms = Ms if len(Ms) > 1 else Ms[0]
    S.mat['copper'] = dict(
        base_color=(0.93, 0.50, 0.36), base_metalness=1.0, specular_color=(1.0, 0.86, 0.80), specular_roughness=0.22
    )
    S.mat['card'] = dict(
        base_color=(0.82, 0.82, 0.815), base_diffuse_roughness=0.5, specular_weight=0.15, specular_roughness=0.6
    )
    S.mat['ash'] = dict(S.mat['walnut'])
    S.add('wire', _w(), 'copper', Ms)
    low = 8.0
    # stand: a turning post on a small round base
    S.add(
        'base',
        lathe(
            [
                (0, 0),
                (21, 0),
                (21.6, 0.5),
                (21.8, 1.6),
                (21.4, 3.6),
                (20.6, 4.8),
                (19, 5.6),
                (6, 6.4),
                (5, 7.0),
                (4.6, 8.2),
                (0, 8.2),
            ],
            128,
        ),
        'brass',
    )
    S.add(
        'post',
        lathe(
            [
                (0, 8),
                (3.0, 8.0),
                (3.0, 10.4),
                (2.5, 11.2),
                (1.1, 12.0),
                (0.8, 14.0),
                (0.8, UP + low + 30),
                (0, UP + low + 30.4),
            ],
            40,
        ),
        'brass',
        [T(0, 0, 0) @ R('z', angle(q)) for q in ([sec] if not shutter else [sec, sec + shutter])][0],
    )
    cx = C[0] - 4
    S.add('card', rbox(222, 176, 1.6, 2.5, 0.25, 2).xf(T(cx - 6, H.CARD + 1.6, 88 + 4.0) @ R('x', 90)), 'card')
    for s in (-1, 1):
        S.add('foot%d' % s, extrude(rrect(16, 34, 3), 9, 0.8, 3), 'walnut', T(cx - 6 + s * 80, H.CARD + 2, 0))
    L = H.LAMP.copy()
    L[2] += UP
    S.lights += [
        dict(
            kind='spot_light',
            name='lamp',
            matrix=look(L, (cx * 0.62, H.CARD * 0.6, 82.0)),
            radius=2.2,
            cone_angle=26.0,
            penumbra_angle=9.0,
            intensity=1.0,
            exposure=22.95,
            color=(1.0, 0.95, 0.87),
            samples=2,
            normalize=True,
        )
    ]
    studio.studio(S, key=0.0, top=0.24, fill=0.2, sky=0.115, wash=2.7)
    S.lights = [l for l in S.lights if l['name'] != 'key']
    S.cam = cam or camera(sec)
    return S


C = H.C0
import functools

_w = functools.lru_cache(None)(wire)


def camera(sec):
    e = np.array([4.0, -520.0, 128.0])
    to = np.array([68.0, 70.0, 76.0])
    return dict(M=look(e, to), fov=32.0, focus=float(np.linalg.norm(e - to)), ap=0.0)
