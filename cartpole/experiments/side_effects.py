"""Side effects: does the 2-row lm_head edit change unrelated text? With and without the lift bias."""
import common  # noqa: F401  (sets sys.path)
import copy

import numpy as np
import torch

import cartpole_wsp as c
from common import data, lift_for, load

tok, base, t0, t1, dev = load()
_, teach, H = data(tok, base, dev)
y = np.where(teach, 1.0, -1.0)
a, b = c.ridge(H, y, 1e-3)
gain = 6.0
lift = lift_for(base, H, t0, t1, gain)

GENERAL = ["The capital of Thailand is", "1 + 1 =", "There are 10",
           "def add(a, b):\n    return", "My phone number ends in"]


@torch.no_grad()
def top(m, text):
    return tok.t.decode([int(c.fwd(m, tok, [text], dev).logits[0, -1].argmax())])


@torch.no_grad()
def kl(m, text):
    p = torch.log_softmax(c.fwd(base, tok, [text], dev).logits[0, -1], -1)
    q = torch.log_softmax(c.fwd(m, tok, [text], dev).logits[0, -1], -1)
    return float((p.exp() * (p - q)).sum())


emb = base.get_input_embeddings().weight.detach().clone()
for label, lv in [("with lift (as in cartpole_wsp.py)", lift), ("no lift", 0.0)]:
    m = copy.deepcopy(base)
    c.edit_lm_head(m, t0, t1, a, b, gain, lv)
    m.to(dev).eval()
    rows = int((m.get_output_embeddings().weight.detach().cpu() != base.get_output_embeddings().weight.detach().cpu()).any(1).sum())
    print(f"--- {label}: lm_head rows changed {rows}/{m.config.vocab_size}, "
          f"input embeddings unchanged {torch.equal(emb, m.get_input_embeddings().weight.detach())}")
    for s in GENERAL:
        print(f"   {s!r:32} base→{top(base, s)!r:8} edited→{top(m, s)!r:8} KL={kl(m, s):.2f}")
    mean, _, _ = c.play(m, tok, dev, t0, t1, 3, 500)
    print(f"   CartPole, 3 episodes: {mean:.0f} steps")
