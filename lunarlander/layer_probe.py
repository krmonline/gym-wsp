"""How well can each layer's hidden state be read back into the game state? (no edits, just measuring)

For every layer, fit a ridge readout from h (last token, ':') to the 8 state values and to the
teacher's two internal scores (angle_todo, hover_todo), and report held-out R². Also the held-out
accuracy of a one-hot readout of the teacher's action.

Usage (from lunarlander/): python layer_probe.py [--samples 10000]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import lunarlander_wsp as ll  # noqa: E402


def todo(q):
    """The two scores the teacher compares (see gymnasium's heuristic), on the rounded state."""
    s = np.array(q[:6], float) / ll.SCALE
    at = np.clip(s[0] * 0.5 + s[2], -0.4, 0.4)
    ang = (at - s[4]) * 0.5 - s[5]
    hov = (0.55 * abs(s[0]) - s[1]) * 0.5 - s[3] * 0.5
    if q[6] or q[7]:
        ang, hov = 0.0, -s[3] * 0.5
    return ang, hov


p = argparse.ArgumentParser()
p.add_argument("--samples", type=int, default=10000)
args = p.parse_args()

name = "HuggingFaceTB/SmolLM2-135M-Instruct"
device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = ll.HFTok(name)
base = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()

states = ll.collect_states(2 * args.samples, seed=0)
pick = np.random.default_rng(0).permutation(len(states))[:args.samples]
S = np.array(states)[pick]
y = np.array([ll.expert(list(q)) for q in S])
T = np.column_stack([S[:, :6].astype(float), [todo(list(q)) for q in S]])
texts = [ll.prompt(list(q)) for q in S]

Hs = None
with torch.no_grad():
    for i in range(0, len(texts), 128):
        out = ll.fwd(base, tok, texts[i:i + 128], device, hidden=True)
        hs = [h[:, -1].float().cpu() for h in out.hidden_states]
        Hs = [[h] for h in hs] if Hs is None else [a + [h] for a, h in zip(Hs, hs)]

n = int(0.8 * len(S))
Y = np.eye(4)[y] * 2 - 1
names = ["x", "y", "vx", "vy", "angle", "spin", "ang_todo", "hov_todo"]
print("layer " + " ".join(f"{c:>8}" for c in names) + "  teacher-acc")
for k in range(1, len(Hs)):          # layer 0 is the embedding of ':' - the same for every prompt
    H = torch.cat(Hs[k]).double().numpy()
    best = None
    for lam in [1e-4, 1e-3, 1e-2]:
        C, e = ll.fit(H[:n], T[:n], None, lam, 1)
        P = H[n:] @ C + e
        r2 = 1 - ((P - T[n:]) ** 2).sum(0) / ((T[n:] - T[n:].mean(0)) ** 2).sum(0)
        C2, e2 = ll.fit(H[:n], Y[:n], None, lam, 1)
        acc = np.mean((H[n:] @ C2 + e2).argmax(1) == y[n:])
        if best is None or r2[6] > best[0][6]:
            best = (r2, acc)
    print(f"{k:5} " + " ".join(f"{v:8.2f}" for v in best[0]) + f"  {best[1]:.3f}", flush=True)
