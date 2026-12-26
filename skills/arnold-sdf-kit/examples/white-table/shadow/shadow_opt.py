import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import sys, json
import numpy as np, shapes, shadow_hull as H

ims = [shapes.horse(), shapes.raster(shapes.face()), shapes.word('hello')]
k = int(sys.argv[1])
N = int(sys.argv[2])
rng = np.random.default_rng(k)
# a2,a3, dx*3, dz2,dz3, h*3, w*3
lo = np.array([15, 40, -9, -9, -9, -8, -8, 0.90, 0.86, 0.80, 0.92, 0.90, 0.64])
hi = np.array([170, 320, 9, 9, 9, 8, 8, 1.02, 1.10, 1.0, 1.06, 1.12, 0.86])
sg = np.array([7, 7, 3, 3, 3, 2.5, 2.5, 0.03, 0.04, 0.03, 0.03, 0.04, 0.03])


def sils(q, f):
    I = [ims[0][:, ::-1] if f[0] else ims[0], ims[1][:, ::-1] if f[1] else ims[1], ims[2]]
    return [
        H.Sil(np.ascontiguousarray(im), 100 * h, w, dx, dz)
        for im, h, w, dx, dz in zip(I, q[7:10], q[10:13], q[2:5], [0, q[5], q[6]])
    ]


if __name__ == '__main__':
    best = (0, None, None)
    seed = None
    if len(sys.argv) > 3:
        p = json.load(open(sys.argv[3]))
        seed = (
            (np.array(p[0]), p[1])
            if len(p) == 2
            else (
                np.array([p[0], p[1], p[2], p[3], p[4], 0, 0, p[5], p[6], p[7], p[8], p[9], p[10]]),
                [int(p[11]), int(p[12])],
            )
        )
    for it in range(N):
        t = it / N
        if seed and it == 0:
            q, f = seed
        elif best[1] is None or (it < N * 0.3 and not seed):
            q = rng.uniform(lo, hi)
            f = [int(rng.integers(0, 2)), int(rng.integers(0, 2))]
        else:
            q = best[1] + rng.normal(size=13) * sg * (1 - t + 0.05) * (rng.random(13) < 0.5)
            f = best[2]
        q = np.clip(q, lo, hi)
        q[0] = H.STEP
        q[1] = 2 * H.STEP
        if q[1] < q[0] + 22:
            continue
        c = H.cover(sils(q, f), [0, q[0], q[1]], 2.0, step=2.2)
        sc = min(c) * 2 + sum(c) / 3
        if sc > best[0]:
            best = (sc, q, f)
            print(it, [round(float(x), 3) for x in c], np.round(q, 2).tolist(), f, flush=True)
            json.dump([q.tolist(), f], open(HERE + f'/shadow/opt_{k}.json', 'w'))
