"""python3 develop.py IN.exr OUT.jpg [stops] [layer]: turns an Arnold EXR into a picture to look at.

The view is ACES 2.0 (SDR), from OpenColorIO's own config. VIEW=agx uses AgX instead: Troy Sobotka's, in the fit by Benjamin Wrensch,
which rolls bright colours off more softly. VIEW=plain leaves the colours alone, for line drawings. The denoised layer, RGBA_dn, is used if there is one."""
import os, sys
import cv2, numpy as np, OpenEXR

AGX_IN = np.array([[0.842479062253094, 0.0423282422610123, 0.0423756549057051], [0.0784335999999992, 0.878468636469772, 0.0784336], [0.0792237451477643, 0.0791661274605434, 0.879142973793104]])
AGX_OUT = np.array([[1.19687900512017, -0.0528968517574562, -0.0529716355144438], [-0.0980208811401368, 1.15190312990417, -0.0980434501171241], [-0.0990297440797205, -0.0989611768448433, 1.15107367264116]])

def agx(c):
    e = (np.clip(np.log2(np.maximum(c @ AGX_IN, 1e-10)), -12.47393, 4.026069) + 12.47393) / 16.499999; x2 = e * e; x4 = x2 * x2
    s = np.maximum(15.5 * x4 * x2 - 40.14 * x4 * e + 31.96 * x4 - 6.868 * x2 * e + 0.4298 * x2 + 0.1191 * e - 0.00232, 0)
    grey = (s @ [0.2126, 0.7152, 0.0722])[..., None]; return np.clip((grey + 1.4 * (s ** 1.35 - grey)) @ AGX_OUT, 0, 1)

def aces(c):
    import PyOpenColorIO as ocio
    cfg = ocio.Config.CreateFromBuiltinConfig('cg-config-v4.0.0_aces-v2.0_ocio-v2.5')
    p = cfg.getProcessor(ocio.DisplayViewTransform('Linear Rec.709 (sRGB)', 'sRGB - Display', 'ACES 2.0 - SDR 100 nits (Rec.709)')).getDefaultCPUProcessor()
    c = np.ascontiguousarray(c, np.float32).copy(); p.applyRGB(c); return np.clip(c, 0, 1)

def plain(c): c = np.clip(c, 0, 1); return np.where(c < 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)      # for drawings: white stays white

def view(c): return dict(agx=agx, plain=plain).get(os.environ.get('VIEW'), aces)(c)

def layers(path): return {k: np.asarray(v.pixels) for k, v in OpenEXR.File(path).channels().items()}

def rgb(L, name):
    """A layer by name: the denoised one if there is one."""
    for n in (name + '_dn', name):
        if n in L: return L[n][..., :3].astype(np.float32)
        if n + '.R' in L: return np.dstack([L[f'{n}.{c}'] for c in 'RGB']).astype(np.float32)
    raise SystemExit(f'no layer {name}. There are: {", ".join(sorted(L))}')

def save(img, path): cv2.imwrite(path, (np.clip(img, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])

if __name__ == '__main__':
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    c = rgb(layers(sys.argv[1]), sys.argv[4] if len(sys.argv) > 4 else 'RGBA'); stops = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    print(f'{c.shape[1]} x {c.shape[0]}, mean {c.mean():.3f}, brightest {c.max():.1f}, not a number: {int(np.isnan(c).sum())}'); save(view(np.nan_to_num(c) * 2 ** stops), sys.argv[2])
