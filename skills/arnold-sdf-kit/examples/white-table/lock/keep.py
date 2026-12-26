# Keeps the simulated threads for the shot: smoothed a little in time, and with the loop pulled up at an even pace.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf

z = np.load((HERE + '/lock/two_raw.npz'))
c = np.load((HERE + '/lock/clasp.npz'))
ph = z['ph']
g = lambda A: gf(A.astype(float), 4, axis=0, mode='nearest')
P, Q, Q2 = g(z['P']), g(z['Q']), g(z['Q2'])
S = gf(P, 2.2, axis=1, mode='nearest')
S[:, 0], S[:, -1] = P[:, 0], P[:, -1]
P = S
L = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)
# small kinks along the thread go first, or they count as length
a, b = np.searchsorted(ph, (0.889, 1.034))
i = np.arange(a, b)
w = np.minimum(1, np.minimum((ph[i] - ph[a]) / 0.012, (ph[b] - ph[i]) / 0.012))
Ls = L[i] * (1 - w) + gf(L, 17)[i] * w
Lm = np.minimum.accumulate(L[a - 60 : b + 30])
t = np.interp(-Ls, -Lm - np.arange(len(Lm)) * -1e-7, np.arange(a - 60, b + 30))
t = np.maximum.accumulate(t)
k = t.astype(int)
f = t - k
print('largest shift in time %.4f of a turn' % (np.abs(t - i).max() * (ph[1] - ph[0])))
for X in (P, Q):
    X[i] = X[k] * (1 - f)[:, None, None] + X[np.minimum(k + 1, len(X) - 1)] * f[:, None, None]
np.savez_compressed(
    (HERE + '/lock/two.npz'),
    ph=ph[::2],
    P=P[::2].astype(np.float32),
    Q=Q[::2].astype(np.float32),
    ph2=z['ph2'][::2],
    Q2=Q2[::2].astype(np.float32),
    U=c['U'].astype(np.float32),
    L=c['L'].astype(np.float32),
)
