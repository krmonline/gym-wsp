#!/usr/bin/env python3
"""LunarLander with gate neurons: the game logic switches itself off on ordinary text. No training.

lunarlander_wsp.py edits lm_head, which is linear: whatever it adds, it adds to every input, so the
game and ordinary text trade off. Here lm_head is left alone. Instead four neurons are appended to
the MLP of the last layer (1536 -> 1540), one per action token:

    neuron a = SiLU(g . x) * (u_a . x)        x = the MLP's input at the last token

  - g, the gate: a ridge direction that separates game prompts (g.x ~ 6 to 8) from ordinary text
    (g.x < 0). SiLU passes the game through and gives ~0 for text, so the neurons are silent there.
  - u_a: the readout, fit by ridge so that the neurons produce the logit change each action needs
    (teacher's token M+margin, the others M-margin, as in lunarlander_wsp.py), then refit by DAgger.
  - down_proj column d_a: a direction the 4 action rows of lm_head read as +1 for token a and 0
    for the other three (through the final RMSNorm, so the change is divided by rms of the residual).

  python lunarlander_gate.py                       # 14 DAgger rounds, eval on 20 games (~4 min)
  python lunarlander_gate.py --eval-games 50 --eval-seed 2000 --save gate_edit.npz
"""
import argparse
import copy
import json
import time

import numpy as np
import torch
from transformers import AutoModelForCausalLM

import lunarlander_wsp as ll

LAYER = 29


def silu(z):
    return z / (1 + np.exp(-z))


class Probe:
    """Hooks that capture the last layer's MLP input x and the final residual r (input of the final norm)."""

    def __init__(self, model):
        self.x = self.r = None
        model.model.layers[LAYER].mlp.register_forward_hook(lambda m, i, o: setattr(self, "x", i[0].detach()))
        model.model.norm.register_forward_hook(lambda m, i, o: setattr(self, "r", i[0].detach()))


@torch.no_grad()
def info(model, probe, tok, device, ids, texts, bs=64):
    """Per prompt, at the last token: x, r, the action-token logits and the best non-action logit."""
    X, R, A, M = [], [], [], []
    for i in range(0, len(texts), bs):
        lg = ll.fwd(model, tok, texts[i:i + bs], device).logits[:, -1].float()
        X.append(probe.x[:, -1].float().cpu())
        R.append(probe.r[:, -1].float().cpu())
        A.append(lg[:, ids].cpu())
        lg[:, ids] = -1e9
        M.append(lg.max(-1).values.cpu())
    f = lambda z: torch.cat(z).double().numpy()  # noqa: E731
    return f(X), f(R), f(A), f(M)


@torch.no_grad()
def text_x(model, probe, tok, device, seeds):
    """x at every position of the model's own continuation of each seed prompt."""
    X = []
    for s in seeds:
        ids_, mask = tok.batch([s], device)
        seq = model.generate(input_ids=ids_, attention_mask=mask, max_new_tokens=32, do_sample=False,
                             pad_token_id=tok.t.pad_token_id)
        model(input_ids=seq)
        X.append(probe.x[0].float().cpu())
    return torch.cat(X).double().numpy()


def rms(r):
    return np.sqrt((r ** 2).mean(1) + 1e-5)


def gate_direction(Xg, Xt, level=8.0):
    """Ridge without intercept (the MLP has no bias): game -> +1, text -> -1, scaled so the median game is `level`."""
    Z = np.vstack([Xg, Xt])
    lab = np.concatenate([np.ones(len(Xg)), -np.ones(len(Xt))])
    A = Z.T @ Z
    w = np.linalg.solve(A + 1e-2 * np.trace(A) / A.shape[0] * np.eye(A.shape[0]), Z.T @ lab)
    return w * level / np.median(Xg @ w)


def write_directions(model, ids):
    """576 x 4: column a moves the action logits by (1 if token a else 0) per unit of activation / rms."""
    Wl = model.lm_head.weight.detach().cpu().double().numpy()
    gam = model.model.norm.weight.detach().cpu().double().numpy()
    Wa = Wl[ids] * gam
    return Wa.T @ np.linalg.inv(Wa @ Wa.T)


def fit_up(X, R, D_needed, g, lam):
    """Logit change of action a = SiLU(g.x) (u_a.x) / rms(r). Linear in u: ridge on SiLU(g.x) x."""
    F = silu(X @ g)[:, None] * X
    Y = D_needed * rms(R)[:, None]
    A = F.T @ F
    return np.linalg.solve(A + lam * np.trace(A) / A.shape[0] * np.eye(A.shape[0]), F.T @ Y)


def build(base, g, U, D):
    """A copy of the model with 4 neurons appended to the last MLP (gate rows g, up rows U.T, down columns D)."""
    m = copy.deepcopy(base)
    mlp = m.model.layers[LAYER].mlp
    k = U.shape[1]

    def rows(lin, extra):
        W = lin.weight.data
        new = torch.nn.Linear(W.shape[1], W.shape[0] + k, bias=False).to(W.device, W.dtype)
        new.weight.data[:W.shape[0]] = W
        new.weight.data[W.shape[0]:] = torch.tensor(extra, dtype=W.dtype, device=W.device)
        return new

    W = mlp.down_proj.weight.data
    down = torch.nn.Linear(W.shape[1] + k, W.shape[0], bias=False).to(W.device, W.dtype)
    down.weight.data[:, :W.shape[1]] = W
    down.weight.data[:, W.shape[1]:] = torch.tensor(D, dtype=W.dtype, device=W.device)
    mlp.gate_proj = rows(mlp.gate_proj, np.tile(g, (k, 1)))
    mlp.up_proj = rows(mlp.up_proj, U.T)
    mlp.down_proj = down
    m.config.intermediate_size = mlp.gate_proj.out_features
    return m.eval()


def load(path, base):
    E = np.load(path)
    return build(base, E["g"], E["U"], E["D"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--samples", type=int, default=10000)
    p.add_argument("--margin", type=float, default=4.0)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--rounds", type=int, default=14)
    p.add_argument("--train-episodes", type=int, default=16)
    p.add_argument("--eval-games", type=int, default=20)
    p.add_argument("--eval-seed", type=int, default=1000)
    p.add_argument("--save", help="write g, U, D and the DAgger log to this .npz")
    args = p.parse_args()

    torch.manual_seed(0)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(args.model)
    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device).eval()
    probe = Probe(base)
    ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
    t = time.time()

    def needed(A, M, y):
        target = np.repeat((M - args.margin)[:, None], 4, 1)
        target[np.arange(len(y)), y] = M + args.margin
        return target - A

    states = ll.collect_states(args.samples, seed=0)
    y = np.array([ll.expert(q) for q in states])
    X, R, A, M = info(base, probe, tok, device, ids, [ll.prompt(q) for q in states])
    Xt = text_x(base, probe, tok, device, ll.SEEDS[:48])
    Xv = text_x(base, probe, tok, device, ll.SEEDS[48:])
    g = gate_direction(X, Xt)
    D = write_directions(base, ids)
    print(f"gate: game g.x min {np.min(X @ g):.2f} median {np.median(X @ g):.2f} | text (fit) max {np.max(Xt @ g):.2f}"
          f" | held-out text max {np.max(Xv @ g):.2f}, open (>0) {np.mean(Xv @ g > 0):.1%}")
    Dn = needed(A, M, y)

    log = []
    for rnd in range(args.rounds + 1):
        U = fit_up(X, R, Dn, g, args.lam)
        m = build(base, g, U, D)
        seen = []
        score, steps, off = ll.play(m, tok, device, ids, args.train_episodes, seed=5000 + 100 * rnd, visited=seen)
        yn = np.array([ll.expert(q) for q in seen])
        Xn, Rn, An, Mn = info(base, probe, tok, device, ids, [ll.prompt(q) for q in seen])
        agree = np.mean((An + silu(Xn @ g)[:, None] * (Xn @ U) / rms(Rn)[:, None]).argmax(1) == yn)
        ll.report(f"round {rnd}", score, steps, off)
        print(f"{'':16}data {len(X)} states, on its own flight it agrees with the teacher {agree:.1%}")
        log.append({"round": rnd, "data": len(X), "agree": float(agree), "solved": int((score >= 200).sum()),
                    "games": len(score), "score": float(score.mean())})
        if rnd == args.rounds:
            break
        X, R, Dn = np.vstack([X, Xn]), np.vstack([R, Rn]), np.vstack([Dn, needed(An, Mn, yn)])

    final = ll.play(m, tok, device, ids, args.eval_games, seed=args.eval_seed)
    ll.report("final (eval)", *final)

    # ordinary text: held-out seeds, every position of the base model's own continuation
    with torch.no_grad():
        agree, kl, n = 0, 0.0, 0
        for s in ll.SEEDS[48:]:
            ids_b, mask = tok.batch([s], device)
            seq = base.generate(input_ids=ids_b, attention_mask=mask, max_new_tokens=32, do_sample=False,
                                pad_token_id=tok.t.pad_token_id)
            lb, le = base(input_ids=seq).logits[0].float(), m(input_ids=seq).logits[0].float()
            agree += int((lb.argmax(-1) == le.argmax(-1)).sum())
            pb, pe = torch.log_softmax(lb, -1), torch.log_softmax(le, -1)
            kl += float((pb.exp() * (pb - pe)).sum())
            n += len(lb)
    print(f"held-out ordinary text: same top-1 token {agree / n:.1%}, mean KL {kl / n:.4f}")
    for q in ["The capital of Thailand is", "1 + 1 =", "There are 10"]:
        with torch.no_grad():
            a0 = tok.t.decode([int(ll.fwd(base, tok, [q], device).logits[0, -1].argmax())])
            a1 = tok.t.decode([int(ll.fwd(m, tok, [q], device).logits[0, -1].argmax())])
        print(f"      {q!r:30} base {a0!r:8} edited {a1!r}")
    if args.save:
        np.savez(args.save, g=g, U=U, D=D, log=json.dumps(log), eval=final[0], eval_seed=args.eval_seed,
                 text_kept=agree / n)
        print("saved", args.save)
    print(f"done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
