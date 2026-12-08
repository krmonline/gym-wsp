"""Decision threshold: why 0? Sweep it, and show that labels 0/2 with threshold 1 give identical decisions."""
import common  # noqa: F401  (sets sys.path)
import numpy as np

import cartpole_wsp as c
from common import N_TRAIN, data, load

tok, model, t0, t1, dev = load()
_, teach, H = data(tok, model, dev)
tr, va = slice(0, N_TRAIN), slice(N_TRAIN, None)

y = np.where(teach, 1.0, -1.0)
a, b = c.ridge(H[tr], y[tr], 1e-3)
s = H @ a + b
print(f"right-share in data: {teach.mean():.1%}")
print(f"mean a·h+b  teacher right {s[teach == 1].mean():+.2f}   teacher left {s[teach == 0].mean():+.2f}")
for th in [-1, -0.5, -0.25, -0.1, 0, 0.1, 0.25, 0.5, 1]:
    print(f"threshold {th:+5.2f}: held-out {np.mean((s[va] > th) == teach[va]):.1%}")

y2 = np.where(teach, 2.0, 0.0)
a2, b2 = c.ridge(H[tr], y2[tr], 1e-3)
s2 = H @ a2 + b2
print(f"\nlabels 0/2, threshold 1: held-out {np.mean((s2[va] > 1) == teach[va]):.1%}")
print("decisions identical to ±1/threshold 0:", np.array_equal(s2 > 1, s > 0),
      "  a unchanged:", np.allclose(a2, a), "  b shift:", round(b2 - b, 3))
