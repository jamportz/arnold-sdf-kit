# The three pictures the wire has to throw, as filled outlines about 1 unit tall
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np, cv2
from scipy.interpolate import splprep, splev


def face(n=600):
    """head in profile, drawn by hand, facing left"""
    P = [
        (-0.02, 0.0),
        (-0.01, 0.035),
        (0.10, 0.075),
        (0.24, 0.105),
        (0.335, 0.125),
        (0.355, 0.145),
        (0.30, 0.165),
        (0.225, 0.160),
        (0.165, 0.150),
        (0.125, 0.165),
        (0.112, 0.200),
        (0.128, 0.232),
        (0.118, 0.250),
        (0.092, 0.268),
        (0.098, 0.288),
        (0.118, 0.300),
        (0.095, 0.318),
        (0.090, 0.345),
        (0.112, 0.372),
        (0.105, 0.392),
        (0.060, 0.405),
        (0.022, 0.425),
        (0.028, 0.455),
        (0.070, 0.525),
        (0.105, 0.585),
        (0.112, 0.625),
        (0.092, 0.660),
        (0.090, 0.720),
        (0.110, 0.800),
        (0.160, 0.880),
        (0.240, 0.950),
        (0.350, 0.990),
        (0.470, 1.0),
        (0.590, 0.975),
        (0.690, 0.905),
        (0.755, 0.800),
        (0.775, 0.690),
        (0.760, 0.590),
        (0.800, 0.560),
        (0.875, 0.600),
        (0.925, 0.560),
        (0.915, 0.480),
        (0.850, 0.455),
        (0.775, 0.470),
        (0.715, 0.430),
        (0.665, 0.350),
        (0.640, 0.270),
        (0.660, 0.190),
        (0.745, 0.135),
        (0.90, 0.100),
        (1.03, 0.060),
        (1.08, 0.030),
        (1.09, 0.0),
    ]
    P = np.array(P)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** 0.7)]
    t, _ = splprep(P.T, s=0.00006, u=d / d[-1])
    q = np.array(splev(np.linspace(0, 1, n), t)).T
    return q


def raster(poly, res=400, pad=0.08):
    q = np.asarray(poly)
    lo = q.min(0)
    s = q[:, 1].max() - lo[1]
    q = (q - lo) / s
    w = q[:, 0].max()
    W = int((w + 2 * pad) * res)
    H = int((1 + 2 * pad) * res)
    im = np.zeros((H, W), np.uint8)
    cv2.fillPoly(
        im,
        [np.round(np.c_[(q[:, 0] + pad) * res, H - (q[:, 1] + pad) * res] * 16).astype(np.int32)],
        255,
        cv2.LINE_AA,
        4,
    )
    return im


def word(s='light', font=(HERE + '/common/fonts/pacifico.ttf'), res=400, pad=0.08):
    from PIL import Image, ImageDraw, ImageFont

    f = ImageFont.truetype(font, 600)
    b = f.getbbox(s)
    im = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40))
    ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), s, font=f, fill=255)
    a = np.array(im)
    y, x = np.nonzero(a > 99)
    a = a[y.min() : y.max() + 1, x.min() : x.max() + 1]
    k = res / a.shape[0]
    a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    p = int(pad * res)
    return np.pad(a, p)


def horse(res=400, pad=0.08):
    from skimage import data

    a = (~data.horse().astype(bool)).astype(np.uint8) * 255
    y, x = np.nonzero(a)
    a = a[y.min() : y.max() + 1, x.min() : x.max() + 1]
    k = res / a.shape[0]
    a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    a = cv2.GaussianBlur(a, (0, 0), 2.2)
    return np.pad(((a > 127) * 255).astype(np.uint8), int(pad * res))
