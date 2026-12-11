#!/usr/bin/env python3
"""LunarLander, game only: neurons appended to the MLP of any one layer, DAgger, no training.

Built for finding where to edit (the "teacher phase"): the same recipe at any layer, measured the
same way. Ordinary text is measured but not protected (the random neurons have no gate).

Appended to the MLP of layer L (1-based; 30 is the last):
  - 4 gated linear neurons, as in lunarlander_gate.py:  SiLU(g.x) * (u_a . x)
  - K random SiLU neurons:  SiLU(r_j.(x - mu)/s_j + b_j) * (g.x / 8)   (g.x ~ 8 on game prompts,
    so the second factor is ~1 there and the constant b_j is built from it; the MLP has no bias)
Every neuron writes along the 4 columns of W (576 x 4), chosen so that a unit write moves the
4 action logits by the identity. At the last layer that map is exact (final RMSNorm then lm_head).
At an earlier layer the write passes through the remaining layers, so the map is measured instead:
the Jacobian of the 4 action logits with respect to the residual stream after layer L at the last
token (4 backward passes per batch - a measurement, no weight is updated). W comes from the mean
Jacobian, and each state's own scale m_s = trace(J_s W)/4 enters the fit as a feature weight.
The readouts (u, and V for the random neurons) are one ridge solve per DAgger round.

  python lunarlander_game.py                         # layer 30, K=256, 12 DAgger rounds (~8 min)
  python lunarlander_game.py --layer 10 --neurons 256
  python lunarlander_game.py --base-edit L20.npz       # two layers: L20 edit frozen, layer 30 learns on top
"""
import argparse
import copy
import json
import time

import numpy as np
import torch
from transformers import AutoModelForCausalLM

import lunarlander_gate as lg
import lunarlander_wsp as ll
from prompt_formats import FORMATS


class Hooks:
    """At layer k: capture the MLP input x (last token); optionally add a delta to the layer output there."""

    def __init__(self, model, k):
        self.x, self.delta = None, None
        layer = model.model.layers[k]
        layer.mlp.register_forward_hook(lambda m, i, o: setattr(self, "x", i[0].detach()))
        layer.register_forward_hook(self._add)

    def _add(self, mod, inp, out):
        if self.delta is None:
            return out
        h = out[0] if isinstance(out, tuple) else out
        h = h.clone()
        h[:, -1] = h[:, -1] + self.delta
        return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h


def measure(model, hooks, tok, device, ids, texts, jac=False, bs=64):
    """x, action logits A, best other logit M; with jac=True also J (n x 4 x 576) at the layer's output."""
    X, A, M, J = [], [], [], []
    for i in range(0, len(texts), bs):
        chunk = texts[i:i + bs]
        if jac:
            hooks.delta = torch.zeros(len(chunk), model.config.hidden_size, device=device, requires_grad=True)
            with torch.enable_grad():
                lg_ = ll.fwd(model, tok, chunk, device).logits[:, -1].float()
                rows = []
                for a in range(len(ids)):
                    g, = torch.autograd.grad(lg_[:, ids[a]].sum(), hooks.delta, retain_graph=a < len(ids) - 1)
                    rows.append(g.detach().cpu())
            J.append(torch.stack(rows, 1))
            hooks.delta = None
            lg_ = lg_.detach()
        else:
            with torch.no_grad():
                lg_ = ll.fwd(model, tok, chunk, device).logits[:, -1].float()
        X.append(hooks.x[:, -1].float().cpu())
        A.append(lg_[:, ids].cpu())
        lg_[:, ids] = -1e9
        M.append(lg_.max(-1).values.cpu())
    f = lambda z: torch.cat(z).double().numpy()  # noqa: E731
    return f(X), f(A), f(M), (f(J) if jac else None)


@torch.no_grad()
def text_x(model, hooks, tok, device, seeds):
    X = []
    for s in seeds:
        i_, m_ = tok.batch([s], device)
        seq = model.generate(input_ids=i_, attention_mask=m_, max_new_tokens=32, do_sample=False,
                             pad_token_id=tok.t.pad_token_id)
        model(input_ids=seq)
        X.append(hooks.x[0].float().cpu())
    return torch.cat(X).double().numpy()


def append_neurons(model, k, gate_rows, up_rows, down_cols):
    mlp = model.model.layers[k].mlp
    n = gate_rows.shape[0]

    def rows(lin, extra):
        W = lin.weight.data
        new = torch.nn.Linear(W.shape[1], W.shape[0] + n, bias=False).to(W.device, W.dtype)
        new.weight.data[:W.shape[0]] = W
        new.weight.data[W.shape[0]:] = torch.tensor(extra, dtype=W.dtype, device=W.device)
        return new

    W = mlp.down_proj.weight.data
    down = torch.nn.Linear(W.shape[1] + n, W.shape[0], bias=False).to(W.device, W.dtype)
    down.weight.data[:, :W.shape[1]] = W
    down.weight.data[:, W.shape[1]:] = torch.tensor(down_cols, dtype=W.dtype, device=W.device)
    mlp.gate_proj, mlp.up_proj, mlp.down_proj = rows(mlp.gate_proj, gate_rows), rows(mlp.up_proj, up_rows), down
    return model


def apply_edit(model, path):
    """Rebuild a saved edit (from --save) on the model, so another layer can be fitted on top of it."""
    e = np.load(path)
    if "fmt" in e.files:                               # the edit only works with the prompt format it was fitted on
        ll.prompt = FORMATS[str(e["fmt"])]
    g, U, V, W = e["g"], e["U"], e["V"], e["W"]
    gr = np.vstack([np.tile(g, (4, 1)), e["gate_rows"]])
    ur = np.vstack([U.T, e["up_rows"]])
    dc = np.hstack([W, W @ V.T])
    return append_neurons(model, int(e["layer"]) - 1, gr, ur, dc), int(e["layer"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--layer", type=int, default=30, help="1-based; 30 is the last layer")
    p.add_argument("--neurons", type=int, default=256, help="random SiLU neurons K (0 = linear gated readout only)")
    p.add_argument("--samples", type=int, default=10000)
    p.add_argument("--margin", type=float, default=4.0)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--rounds", type=int, default=12)
    p.add_argument("--train-games", type=int, default=32)
    p.add_argument("--val-games", type=int, default=16, help="seeds 7000+, used to pick the best round")
    p.add_argument("--eval-games", type=int, default=50)
    p.add_argument("--eval-seed", type=int, default=2000)
    p.add_argument("--seed", type=int, default=1, help="seed of the random neurons")
    p.add_argument("--teacher", help="ga_teacher.py --save file to teach with, in place of gymnasium's heuristic")
    p.add_argument("--fmt", default="plain", choices=list(FORMATS), help="how the numbers are written (prompt_formats.py)")
    p.add_argument("--base-edit", help="a saved edit (.npz) applied and frozen first; this run fits on top of it")
    p.add_argument("--save", help="write the edit and the log to this .npz")
    args = p.parse_args()

    ll.prompt = FORMATS[args.fmt]                       # every prompt below goes through ll.prompt
    if args.teacher:                                    # ll.expert is looked up at call time, here and in ll
        from ga_teacher import Teacher
        ll.expert = Teacher(args.teacher)
    torch.manual_seed(0)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(args.model)
    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device).eval()
    if args.base_edit:
        base, bl = apply_edit(base, args.base_edit)
        base.eval()
        print(f"base: edit from {args.base_edit} (layer {bl}) frozen")
    k, K, last = args.layer - 1, args.neurons, args.layer == base.config.num_hidden_layers
    hooks = Hooks(base, k)
    ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
    t0 = time.time()

    def needed(A, M, y):
        target = np.repeat((M - args.margin)[:, None], 4, 1)
        target[np.arange(len(y)), y] = M + args.margin
        return target - A

    def data(states):
        y = np.array([ll.expert(q) for q in states])
        X, A, M, J = measure(base, hooks, tok, device, ids, [ll.prompt(q) for q in states], jac=True)
        return X, needed(A, M, y), J

    X, Dn, J = data(ll.collect_states(args.samples, seed=0))
    Xt = text_x(base, hooks, tok, device, ll.SEEDS[:48])
    g = lg.gate_direction(X, Xt)
    Jbar = J.mean(0)                                    # 4 x 576
    W = Jbar.T @ np.linalg.inv(Jbar @ Jbar.T)           # 576 x 4: unit write -> identity on the mean Jacobian
    scale = lambda J: np.einsum("sai,ia->s", J, W) / 4  # noqa: E731  per-state gain m_s
    MJ = np.einsum("sai,ib->sab", J, W)
    off = np.abs(MJ - np.eye(4)[None] * scale(J)[:, None, None]).mean() / np.abs(scale(J)).mean()
    print(f"layer {args.layer}: Jacobian gain m_s mean {scale(J).mean():.4f} (cv {scale(J).std() / scale(J).mean():.2f}),"
          f" off-diagonal leak {off:.1%}{'  (last layer: exact up to the rms)' if last else ''}")
    print(f"gate: game g.x median {np.median(X @ g):.2f} min {np.min(X @ g):.2f} | text max {np.max(Xt @ g):.2f}")

    rng = np.random.default_rng(args.seed)
    mu = X.mean(0)
    Rr = rng.normal(size=(X.shape[1], K)) / np.sqrt(X.shape[1])
    sd = ((X - mu) @ Rr).std(0) + 1e-9
    b = rng.normal(size=K)
    gate_rows = (Rr / sd).T + (b - (mu @ Rr) / sd)[:, None] * g[None, :] / 8.0
    up_rows = np.tile(g / 8.0, (K, 1))

    def feats(X, J):
        F = lg.silu(X @ g)[:, None] * X
        if K:
            F = np.hstack([F, lg.silu(X @ gate_rows.T) * (X @ g / 8.0)[:, None]])
        return F * scale(J)[:, None]

    def fit(X, J, Dn):
        F = feats(X, J)
        A_ = F.T @ F
        Wt = np.linalg.solve(A_ + args.lam * np.trace(A_) / A_.shape[0] * np.eye(A_.shape[0]), F.T @ Dn)
        return Wt[:X.shape[1]], Wt[X.shape[1]:]          # U (576 x 4), V (K x 4)

    def build(U, V):
        m = copy.deepcopy(base)
        gr = np.vstack([np.tile(g, (4, 1)), gate_rows]) if K else np.tile(g, (4, 1))
        ur = np.vstack([U.T, up_rows]) if K else U.T
        dc = np.hstack([W, W @ V.T]) if K else W
        return append_neurons(m, k, gr, ur, dc).eval()

    log, best = [], (-1e9, None, -1)
    for rnd in range(args.rounds + 1):
        U, V = fit(X, J, Dn)
        m = build(U, V)
        seen = []
        sc, _, _ = ll.play(m, tok, device, ids, args.train_games, seed=5000 + 100 * rnd, visited=seen)
        vs, _, _ = ll.play(m, tok, device, ids, args.val_games, seed=7000)
        log.append({"round": rnd, "data": len(X), "train_solved": int((sc >= 200).sum()), "train_games": len(sc),
                    "val_solved": int((vs >= 200).sum()), "val_games": len(vs), "val_score": float(vs.mean())})
        print(f"round {rnd:2}: data {len(X):6}  train solved {(sc >= 200).sum():2}/{len(sc)}  val solved"
              f" {(vs >= 200).sum():2}/{len(vs)} score {vs.mean():6.1f}  ({time.time() - t0:.0f}s)", flush=True)
        if vs.mean() > best[0]:
            best = (vs.mean(), (U, V), rnd)
        if rnd == args.rounds:
            break
        Xn, Dnn, Jn = data(seen)
        X, Dn, J = np.vstack([X, Xn]), np.vstack([Dn, Dnn]), np.concatenate([J, Jn])

    m = build(*best[1])
    final = ll.play(m, tok, device, ids, args.eval_games, seed=args.eval_seed)
    ll.report(f"L{args.layer} K{K} r{best[2]}", *final)
    with torch.no_grad():
        agree = n = 0
        for s in ll.SEEDS[48:]:
            i_, m_ = tok.batch([s], device)
            seq = base.generate(input_ids=i_, attention_mask=m_, max_new_tokens=32, do_sample=False,
                                pad_token_id=tok.t.pad_token_id)
            agree += int((base(input_ids=seq).logits[0].argmax(-1) == m(input_ids=seq).logits[0].argmax(-1)).sum())
            n += seq.shape[1]
    print(f"ordinary text: same top-1 token {agree / n:.1%}   total {time.time() - t0:.0f}s")
    if args.save:
        U, V = best[1]
        np.savez(args.save, layer=args.layer, fmt=args.fmt, teacher=args.teacher or "", base_edit=args.base_edit or "", g=g, U=U, V=V, W=W, gate_rows=gate_rows, up_rows=up_rows,
                 log=json.dumps(log), best_round=best[2], eval=final[0], eval_seed=args.eval_seed, text_kept=agree / n)
        print("saved", args.save)


if __name__ == "__main__":
    main()
