#!/usr/bin/env python3
"""Type prompts to SmolLM2 and see what it answers, before and/or after the lm_head edit.

  python ask.py              # original model
  python ask.py --edit       # apply the same CartPole edit as cartpole_wsp.py first

At the prompt:
  0 3 2 10        a CartPole state (x*10, v*10, theta*100, w*10): shows the 0/1 decision
  any text        free text: shows the top-5 next tokens and a short greedy continuation
  q               quit
"""
import argparse

import numpy as np
import torch
from transformers import AutoModelForCausalLM

import cartpole_wsp as c


def build(name, edit, device):
    tok = c.HFTok(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()
    t0, t1 = tok.encode("0")[-1], tok.encode("1")[-1]
    if edit:
        print("fitting the edit on 3,000 teacher states ...")
        states = c.collect_states(3000, seed=0)
        y = np.array([1.0 if c.expert(q) else -1.0 for q in states])
        H = c.hidden_states(model, tok, [c.prompt(q) for q in states], device)
        a, b = c.ridge(H, y, 1e-3)
        W = model.get_output_embeddings().weight.detach().float().cpu().numpy()
        L = H @ W.T
        mask = np.ones(L.shape[1], bool)
        mask[[t0, t1]] = False
        gap = L[:, mask].max(1) - np.maximum(L[:, t0], L[:, t1])
        gain = 6.0
        c.edit_lm_head(model, t0, t1, a, b, gain, float(np.percentile(gap, 99)) + 2.0 + gain)
        model.to(device).eval()
    return tok, model, t0, t1


@torch.no_grad()
def answer(tok, model, t0, t1, device, line):
    parts = line.split()
    if len(parts) == 4 and all(p.lstrip("-").isdigit() for p in parts):
        q = [int(p) for p in parts]
        lg = c.fwd(model, tok, [c.prompt(q)], device).logits[0, -1]
        a = int(lg[t1] > lg[t0])
        print(f"  prompt {c.prompt(q)!r}  logit'0'={lg[t0]:.2f}  logit'1'={lg[t1]:.2f}"
              f"  -> {'1 push right' if a else '0 push left'}   (teacher says {c.expert(q)})")
        text = c.prompt(q)
    else:
        text = line
    lg = c.fwd(model, tok, [text], device).logits[0, -1]
    top = torch.topk(lg.softmax(-1), 5)
    print("  top-5 next tokens:", ", ".join(f"{tok.t.decode([int(i)])!r} {p:.0%}"
                                           for p, i in zip(top.values.tolist(), top.indices.tolist())))
    ids, mask = tok.batch([text], device)
    out = model.generate(input_ids=ids, attention_mask=mask, max_new_tokens=20, do_sample=False,
                         pad_token_id=tok.t.pad_token_id)
    print("  continuation:", repr(tok.t.decode(out[0, ids.shape[1]:], skip_special_tokens=True)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--edit", action="store_true", help="apply the CartPole lm_head edit first")
    args = p.parse_args()
    torch.manual_seed(0)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok, model, t0, t1 = build(args.model, args.edit, device)
    print(f"ready ({'edited' if args.edit else 'original'} model on {device}). Type a state like '0 3 2 10', any text, or q.")
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        if line in ("q", "quit", "exit"):
            break
        if line:
            answer(tok, model, t0, t1, device, line)


if __name__ == "__main__":
    main()
