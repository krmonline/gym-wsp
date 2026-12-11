#!/usr/bin/env python3
"""Which prompt format does the LLM read best? For each format: the MLP input x of a layer at the last token,
then ridge on held-out states: R2 of each of the 8 values, and how often a linear readout agrees with the teacher.

  python prompt_probe.py                 # layer 30, all formats
"""
import argparse

import numpy as np
import torch
from transformers import AutoModelForCausalLM

import lunarlander_game as lgm
import lunarlander_wsp as ll
from prompt_formats import FORMATS, NAMES


def ridge(Xtr, Ytr, Xte, lam=1e-2):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    A, B = np.hstack([A, np.ones((len(A), 1))]), np.hstack([B, np.ones((len(B), 1))])
    G = A.T @ A
    return B @ np.linalg.solve(G + lam * np.trace(G) / len(G) * np.eye(len(G)), A.T @ Ytr)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--layer", type=int, default=30)
    p.add_argument("--formats", default=",".join(FORMATS))
    p.add_argument("--states", type=int, default=6000)
    args = p.parse_args()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device).eval()
    hooks = lgm.Hooks(model, args.layer - 1)
    ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
    qs = ll.collect_states(args.states, seed=0)
    Y = np.array(qs, float)
    y = np.array([ll.expert(q) for q in qs])
    n = int(len(qs) * 0.75)
    print(f"layer {args.layer}, {len(qs)} states (train {n}, test {len(qs) - n})")
    print(f"{'format':13} {'example':44} " + " ".join(f"{nm:>6}" for nm in NAMES) + "  teacher")
    for name in args.formats.split(","):
        f = FORMATS[name]
        X, _, _, _ = lgm.measure(model, hooks, tok, device, ids, [f(q) for q in qs])
        P = ridge(X[:n], Y[:n], X[n:])
        r2 = 1 - ((P - Y[n:]) ** 2).sum(0) / ((Y[n:] - Y[n:].mean(0)) ** 2).sum(0)
        T = -np.ones((n, 4)); T[np.arange(n), y[:n]] = 1
        acc = (ridge(X[:n], T, X[n:]).argmax(1) == y[n:]).mean()
        ex = f(qs[100]).replace("\n", " | ")
        print(f"{name:13} {ex[:44]:44} " + " ".join(f"{v:6.2f}" for v in r2) + f"  {acc:6.1%}", flush=True)


if __name__ == "__main__":
    main()
