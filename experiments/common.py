"""Shared setup for the experiments: load SmolLM2, collect 3,000 teacher states, fit the probe.

Run any experiment from the repo root, e.g. `python experiments/gain.py`.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import cartpole_wsp as c  # noqa: E402

NAME = "HuggingFaceTB/SmolLM2-135M-Instruct"
N_TRAIN = 2400  # of 3,000 states; the rest is held out


def device():
    return "mps" if torch.backends.mps.is_available() else "cpu"


def load(dev=None):
    dev = dev or device()
    torch.manual_seed(0)
    tok = c.HFTok(NAME)
    model = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32).to(dev).eval()
    t0, t1 = tok.encode("0")[-1], tok.encode("1")[-1]
    return tok, model, t0, t1, dev


def data(tok, model, dev, n=3000):
    """Teacher states, their 0/1 labels, and final hidden states H (n x 576)."""
    states = c.collect_states(n, seed=0)
    teach = np.array([c.expert(q) for q in states])
    H = c.hidden_states(model, tok, [c.prompt(q) for q in states], dev)
    return states, teach, H


def lift_for(model, H, t0, t1, gain):
    W = model.get_output_embeddings().weight.detach().float().cpu().numpy()
    L = H @ W.T
    mask = np.ones(L.shape[1], bool)
    mask[[t0, t1]] = False
    gap = L[:, mask].max(1) - np.maximum(L[:, t0], L[:, t1])
    return float(np.percentile(gap, 99)) + 2.0 + gain
