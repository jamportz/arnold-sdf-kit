# runs the light pass in a process of its own: python runphot.py in.npz out.npy
import sys, os, ctypes, numpy as np

H = os.path.dirname(os.path.abspath(__file__))
so = os.environ.get('PHOTSO', H + '/photon.so')
src = H + '/photon.c'
if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
    t = so + '.%d' % os.getpid()
    f = '-O3 -march=native -ffast-math -fopenmp -shared -fPIC'
    os.system(f'(gcc {f} -o {t} {src} -lm || x86_64-conda-linux-gnu-gcc {f} -o {t} {src} -lm) 2>/dev/null')
    os.replace(t, so)
L = ctypes.CDLL(so)
z = np.load(sys.argv[1])
fp = ctypes.POINTER(ctypes.c_float)
fl = ctypes.c_float
K = [np.ascontiguousarray(z[k], np.float32) for k in ('A', 'far', 'C', 'D0')]
p = lambda x: x.ctypes.data_as(fp)
A, far, C, D0 = K
m = int(z['m'])
hr, lx, ly, lz, half, top, rad, bare = [float(q) for q in z['q']]
out = []
for k in range(int(z['nl'])):
    c, u, v = [np.ascontiguousarray(q, np.float32) for q in z[f'l{k}']]
    o = np.zeros((m, m, 2), np.float32)
    L.photons(
        p(A),
        A.shape[2],
        A.shape[1],
        A.shape[0],
        fl(hr),
        fl(lx),
        fl(ly),
        fl(lz),
        p(c),
        p(u),
        p(v),
        ctypes.c_long(int(z['n'][k])),
        p(o),
        m,
        fl(-half),
        fl(-half),
        fl(2 * half / m),
        fl(top),
        fl(rad),
        ctypes.c_uint64(11 + k),
        fl(1.333),
        p(C),
        p(D0),
        fl(bare),
        p(far),
        far.shape[2],
        far.shape[1],
        far.shape[0],
    )
    out.append(o)
np.save(sys.argv[2], np.stack(out))
