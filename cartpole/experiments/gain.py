"""Gain: how large must it be for the probe to outvote the model's original 0/1 preference?"""
import common  # noqa: F401  (sets sys.path)
import numpy as np

import cartpole_wsp as c
from common import N_TRAIN, data, load

tok, model, t0, t1, dev = load()
_, teach, H = data(tok, model, dev)
tr, va = slice(0, N_TRAIN), slice(N_TRAIN, None)
y = np.where(teach, 1.0, -1.0)
a, b = c.ridge(H[tr], y[tr], 1e-3)
W = model.get_output_embeddings().weight.detach().float().cpu().numpy()
orig = H @ (W[t1] - W[t0])  # the model's own logit("1") - logit("0")
s = H @ a + b
print(f"original (W1-W0)·h: {orig.min():+.2f}..{orig.max():+.2f}    a·h+b: {s.min():+.2f}..{s.max():+.2f}")

# Minimum gain, from training data only: where the probe is right but the model disagrees, g*|s| must exceed |orig|.
ok = np.sign(s[tr]) == np.sign(y[tr])
need = np.where(np.sign(s[tr]) != np.sign(orig[tr]), np.abs(orig[tr]) / np.maximum(np.abs(s[tr]), 1e-9), 0)[ok]
need = need[need > 0]
print(f"states where the probe is right but the model disagrees: {len(need)}")
for p in [50, 90, 95, 99, 100]:
    print(f"  gain needed to win in {p:>3}%: {np.percentile(need, p):.2f}")

print("\n gain | train | held-out | median confidence")
for g in [0, 0.5, 1, 2, 3, 4, 6, 20]:
    d = orig + g * s
    conf = np.median(1 / (1 + np.exp(-np.abs(d[va]))))
    print(f"{g:5} | {np.mean((d[tr] > 0) == teach[tr]):5.1%} | {np.mean((d[va] > 0) == teach[va]):8.1%} | {conf:.0%}")
