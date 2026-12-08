#!/usr/bin/env python3
"""CartPole with weight-space programming (no gradient training).

An LM reads the CartPole state as a very short text (4 small integers) and
must answer 0 (push left) or 1 (push right). Instead of training, we:

  1. collect final hidden states (the vector that enters lm_head) for many
     states labelled by a simple expert controller,
  2. solve a closed-form ridge regression  a.h + b  ~ +1 (push right) / -1 (left),
  3. write that direction into two rows of lm_head ("0" and "1") plus a bias,
     and lift both tokens above the rest of the vocabulary.

Every other weight in the model stays untouched.

  python cartpole_wsp.py                          # SmolLM2-135M-Instruct
  python cartpole_wsp.py --model Qwen/Qwen2.5-0.5B-Instruct
  python cartpole_wsp.py --selftest               # offline, random tiny model
"""
import argparse
import time

import gymnasium as gym
import numpy as np
import torch

# Expert controller on the quantised integer state (x*10, v*10, theta*100, w*10).
K = np.array([0.1 / 10, 0.5 / 10, 5 / 100, 1 / 10])


def quant(o):
    return [int(round(o[0] * 10)), int(round(o[1] * 10)),
            int(round(o[2] * 100)), int(round(o[3] * 10))]


def prompt(q):
    return f"{q[0]} {q[1]} {q[2]} {q[3]}:"          # ~10 tokens, nothing else


def expert(q):
    return int(np.dot(K, q) > 0)


class CharTok:
    """Tiny char-level tokenizer used only by --selftest."""
    chars = "0123456789 -:"
    pad_token_id = 0

    def __init__(self):
        self.m = {c: i for i, c in enumerate(self.chars)}

    def encode(self, s, add_special_tokens=False):
        return [self.m[c] for c in s]

    def batch(self, texts, device):
        ids = [self.encode(t) for t in texts]
        L = max(map(len, ids))
        x = torch.zeros(len(ids), L, dtype=torch.long)
        m = torch.zeros(len(ids), L, dtype=torch.long)
        for i, s in enumerate(ids):
            x[i, L - len(s):] = torch.tensor(s)
            m[i, L - len(s):] = 1
        return x.to(device), m.to(device)


class HFTok:
    def __init__(self, name):
        from transformers import AutoTokenizer
        self.t = AutoTokenizer.from_pretrained(name)
        self.t.padding_side = "left"
        if self.t.pad_token is None:
            self.t.pad_token = self.t.eos_token

    def encode(self, s, add_special_tokens=False):
        return self.t.encode(s, add_special_tokens=add_special_tokens)

    def batch(self, texts, device):
        b = self.t(texts, return_tensors="pt", padding=True)
        return b["input_ids"].to(device), b["attention_mask"].to(device)


def fwd(model, tok, texts, device, hidden=False):
    ids, mask = tok.batch(texts, device)
    pos = (mask.cumsum(-1) - 1).clamp(min=0)        # same positions with or without padding
    out = model(input_ids=ids, attention_mask=mask, position_ids=pos,
                output_hidden_states=hidden)
    return out


@torch.no_grad()
def hidden_states(model, tok, texts, device, bs=64):
    hs = []
    for i in range(0, len(texts), bs):
        out = fwd(model, tok, texts[i:i + bs], device, hidden=True)
        hs.append(out.hidden_states[-1][:, -1].float().cpu())   # input of lm_head
    return torch.cat(hs).numpy().astype(np.float64)


def collect_states(n, seed, eps_noise=0.25):
    env = gym.make("CartPole-v1")
    rng = np.random.default_rng(seed)
    out, o = [], env.reset(seed=seed)[0]
    while len(out) < n:
        q = quant(o)
        out.append(q)
        a = expert(q) if rng.random() > eps_noise else int(rng.integers(2))
        o, _, term, trunc, _ = env.step(a)
        if term or trunc:
            o = env.reset(seed=int(rng.integers(1 << 30)))[0]
    return out


def ridge(H, y, lam):
    mu = H.mean(0)
    Hc = H - mu
    d = H.shape[1]
    A = Hc.T @ Hc
    A += lam * np.trace(A) / d * np.eye(d)
    a = np.linalg.solve(A, Hc.T @ (y - y.mean()))
    b = y.mean() - mu @ a
    return a, b


def edit_lm_head(model, t0, t1, a, b, gain, lift):
    W = model.get_output_embeddings().weight
    new = torch.nn.Linear(W.shape[1], W.shape[0], bias=True,
                          device=W.device, dtype=W.dtype)
    new.weight.data.copy_(W.data)                    # untie from the embedding matrix
    new.bias.data.zero_()
    delta = torch.tensor(a * gain / 2, dtype=W.dtype, device=W.device)
    new.weight.data[t1] += delta
    new.weight.data[t0] -= delta
    new.bias.data[t1] += gain * b / 2 + lift
    new.bias.data[t0] += -gain * b / 2 + lift
    model.set_output_embeddings(new)
    model.config.tie_word_embeddings = False


@torch.no_grad()
def play(model, tok, device, t0, t1, episodes, max_steps, seed=1000):
    env = gym.make("CartPole-v1")
    lens, invalid, steps = [], 0, 0
    for e in range(episodes):
        o, n = env.reset(seed=seed + e)[0], 0
        while n < max_steps:
            lg = fwd(model, tok, [prompt(quant(o))], device).logits[0, -1]
            top = int(lg.argmax())
            if top not in (t0, t1):
                invalid += 1
            a = int(lg[t1] > lg[t0])                 # compare the two answer logits
            o, _, term, trunc, _ = env.step(a)
            n += 1
            steps += 1
            if term or trunc:
                break
        lens.append(n)
    return float(np.mean(lens)), lens, invalid / max(steps, 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--samples", type=int, default=3000)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--gain", type=float, default=6.0)
    p.add_argument("--episodes", type=int, default=5)
    p.add_argument("--max-steps", type=int, default=500)
    p.add_argument("--save", default=None)
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args()

    torch.manual_seed(0)
    if args.selftest:
        from transformers import GPT2Config, GPT2LMHeadModel
        tok = CharTok()
        model = GPT2LMHeadModel(GPT2Config(vocab_size=len(tok.chars), n_embd=64,
                                           n_layer=2, n_head=2, n_positions=64))
        device = "cpu"
        args.samples = min(args.samples, 1500)
    else:
        from transformers import AutoModelForCausalLM
        device = ("cuda" if torch.cuda.is_available()
                  else "mps" if torch.backends.mps.is_available() else "cpu")
        tok = HFTok(args.model)
        model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32)
    model.to(device).eval()

    t0, t1 = tok.encode("0")[-1], tok.encode("1")[-1]
    assert len(tok.encode("0")) == 1 and len(tok.encode("1")) == 1, "digits must be single tokens"
    print(f"device={device}  tokens: '0'={t0} '1'={t1}  prompt example: {prompt([0, 3, 2, 10])!r} "
          f"= {len(tok.encode(prompt([0, 3, 2, 10])))} tokens")

    t = time.time()
    base_mean, base_lens, base_inv = play(model, tok, device, t0, t1, args.episodes, args.max_steps)
    print(f"[before] mean steps {base_mean:.1f}  {base_lens}  top-token-not-0/1 rate {base_inv:.0%}")

    states = collect_states(args.samples, seed=0)
    y = np.array([1.0 if expert(q) else -1.0 for q in states])
    H = hidden_states(model, tok, [prompt(q) for q in states], device)
    n_tr = int(0.8 * len(H))
    a, b = ridge(H[:n_tr], y[:n_tr], args.lam)
    acc_tr = np.mean(np.sign(H[:n_tr] @ a + b) == y[:n_tr])
    acc_va = np.mean(np.sign(H[n_tr:] @ a + b) == y[n_tr:])
    print(f"ridge probe agreement with expert: train {acc_tr:.1%}  held-out {acc_va:.1%}")
    a, b = ridge(H, y, args.lam)                     # refit on everything

    # how far must '0'/'1' be lifted so they beat every other token?
    W = model.get_output_embeddings().weight.detach().float().cpu().numpy()
    L = H @ W.T
    mask = np.ones(L.shape[1], bool)
    mask[[t0, t1]] = False
    gap = L[:, mask].max(1) - np.maximum(L[:, t0], L[:, t1])
    lift = float(np.percentile(gap, 99)) + 2.0 + args.gain
    edit_lm_head(model, t0, t1, a, b, args.gain, lift)
    model.to(device).eval()

    mean, lens, inv = play(model, tok, device, t0, t1, args.episodes, args.max_steps)
    print(f"[after ] mean steps {mean:.1f}  {lens}  top-token-not-0/1 rate {inv:.0%}")
    print(f"done in {time.time() - t:.0f}s  (500 steps = solved)")
    if args.save:
        model.save_pretrained(args.save)
        print("saved edited model to", args.save)


if __name__ == "__main__":
    main()
