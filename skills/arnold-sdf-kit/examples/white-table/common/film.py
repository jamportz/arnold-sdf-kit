# film.py : what a lens and film do to a clean render. Glow, a little colour fringing, falloff to the corners, grain, and a film curve whose bright colours fade towards white.
import numpy as np, cv2

_IN = np.array(
    [
        [0.842479062253094, 0.0784335999999992, 0.0792237451477643],
        [0.0423282422610123, 0.878468636469772, 0.0791661274605434],
        [0.0423756549057051, 0.0784336, 0.879142973793104],
    ],
    np.float32,
)
_OUT = np.linalg.inv(_IN).astype(np.float32)


def curve(x, con=1.22, sat=1.18):
    """AgX-style: mix the channels a little, take logs, bend, mix back"""
    v = np.maximum(x, 1e-10) @ _IN.T
    v = np.clip((np.log2(np.maximum(v, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1)
    a = v * v
    b = a * a
    y = 15.5 * b * a - 40.14 * b * v + 31.96 * b - 6.868 * a * v + 0.4298 * a + 0.1191 * v - 0.00232
    y = np.maximum(y, 0) ** con * (1.035 if con > 1 else 1.0)
    l = (y * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(2, keepdims=True)
    y = l + (y - l) * sat
    y = y @ _OUT.T
    return np.clip(y, 0, 1)


def lens(x, glow=0.032, hal=0.010, ca=0.0007, vig=0.26):
    h, w = x.shape[:2]
    x = np.minimum(x.astype(np.float32), 60.0)
    if ca:
        X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        cx, cy = (w - 1) / 2, (h - 1) / 2
        o = []
        for k, s in ((0, 1 + ca), (1, 1.0), (2, 1 - ca)):
            o.append(
                x[..., k]
                if s == 1.0
                else cv2.remap(
                    x[..., k], (X - cx) / s + cx, (Y - cy) / s + cy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
                )
            )
        x = np.maximum(np.stack(o, 2), 0)
    q = cv2.resize(x, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    k = w / 1080.0
    g = sum(a * cv2.GaussianBlur(q, (0, 0), s * k / 4) for a, s in ((0.52, 7.0), (0.30, 26.0), (0.18, 95.0)))
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
    r = cv2.resize(
        cv2.GaussianBlur(np.maximum(q - 1.1, 0), (0, 0), 13 * k / 4), (w, h), interpolation=cv2.INTER_CUBIC
    )
    x = x * (1 - glow) + g * glow + r * np.array([1.0, 0.32, 0.10], np.float32) * hal * 3
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((X / w - 0.5) ** 2 + (Y / h - 0.5) ** 2) * 2
    return x * (1 - vig * d**1.15)[..., None]


def grain(y, seed, amt=0.013):
    r = np.random.default_rng(seed)
    h, w = y.shape[:2]
    n = cv2.GaussianBlur(r.standard_normal((h, w), np.float32), (0, 0), 0.62) * 1.75
    c = cv2.GaussianBlur(r.standard_normal((h, w, 3), np.float32), (0, 0), 0.7) * 1.2
    l = y.mean(2, keepdims=True)
    return y + (n[..., None] * 0.85 + c * 0.30) * amt * (0.35 + 1.5 * np.sqrt(np.maximum(l * (1 - l), 0)))


def film(x, ev=0.0, con=1.22, sat=1.18, seed=1, g=0.013, wb=(1.0, 1.0, 1.0), **k):
    y = curve(lens(x * 2**ev * np.array(wb, np.float32), **k), con, sat)
    return np.clip(grain(y, seed, g), 0, 1)


def bytes_(y, seed):
    r = np.random.default_rng(seed + 77).random(y.shape, np.float32)
    return np.clip(y * 255 + r, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    import sys
    from see import load

    a = load(sys.argv[1])
    cv2.imwrite(sys.argv[2], bytes_(film(a, float(sys.argv[3]) if len(sys.argv) > 3 else 0.0), 1)[..., ::-1], [1, 94])
