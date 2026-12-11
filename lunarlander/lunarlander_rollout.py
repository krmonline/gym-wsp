#!/usr/bin/env python3
"""LunarLander, policy iteration by rollouts: the game's reward picks the answer, not the teacher.

The game is deterministic given its seed and the actions taken, so any state the model reaches can be
rebuilt by replaying its actions. From such a state, try each of the 4 actions, then let the current model
fly on, and add up the discounted reward: that is Q(s, a) of the current policy, measured, not guessed.
The best action becomes the label (only where it beats the model's own choice by a clear margin), and
the labels are fitted exactly as the teacher's were (targets M +/- margin, one ridge solve at layer 30).

Round: fly -> pick states -> 4 rollouts each -> labels join the data -> ridge -> new model.

  python lunarlander_rollout.py                         # base: game_L20_K256.npz, 3 rounds
"""
import argparse
import copy
import json
import time

import gymnasium as gym
import numpy as np
import torch
from transformers import AutoModelForCausalLM

import lunarlander_game as lgm
import lunarlander_gate as lg
import lunarlander_wsp as ll


@torch.no_grad()
def policy(model, tok, device, ids, qs, bs=256):
    out = []
    for i in range(0, len(qs), bs):
        lgt = ll.fwd(model, tok, [ll.prompt(q) for q in qs[i:i + bs]], device).logits[:, -1, ids]
        out += lgt.argmax(-1).tolist()
    return out


def fly(model, tok, device, ids, seeds):
    """Greedy games. Returns per game: seed, actions, states (before each action), total reward."""
    envs = [gym.make("LunarLander-v3") for _ in seeds]
    obs = [env.reset(seed=s)[0] for env, s in zip(envs, seeds)]
    games = [{"seed": s, "a": [], "q": [], "R": 0.0} for s in seeds]
    done = np.zeros(len(seeds), bool)
    while not done.all():
        live = np.flatnonzero(~done)
        qs = [ll.quant(obs[i]) for i in live]
        for i, q, a in zip(live, qs, policy(model, tok, device, ids, qs)):
            games[i]["q"].append(q)
            games[i]["a"].append(a)
            obs[i], r, term, trunc, _ = envs[i].step(a)
            games[i]["R"] += r
            done[i] = term or trunc
    return games


def rollouts(model, tok, device, ids, branches, gamma, horizon):
    """branches: (seed, prefix actions, first action). Rebuild the state, take the action, then the model flies."""
    envs, obs, ret, disc = [], [], np.zeros(len(branches)), np.ones(len(branches))
    done = np.zeros(len(branches), bool)
    for j, (seed, prefix, a) in enumerate(branches):
        env = gym.make("LunarLander-v3")
        env.reset(seed=seed)
        for b in prefix:
            env.step(b)
        o, r, term, trunc, _ = env.step(a)
        envs.append(env), obs.append(o)
        ret[j], disc[j] = r, gamma
        done[j] = term or trunc
    for _ in range(horizon):
        live = np.flatnonzero(~done)
        if not len(live):
            break
        qs = [ll.quant(obs[i]) for i in live]
        for i, a in zip(live, policy(model, tok, device, ids, qs)):
            obs[i], r, term, trunc, _ = envs[i].step(a)
            ret[i] += disc[i] * r
            disc[i] *= gamma
            done[i] = term or trunc
    return ret


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--base-edit", default="game_L20_K256.npz")
    p.add_argument("--neurons", type=int, default=256)
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--games", type=int, default=24, help="greedy games per round to pick states from")
    p.add_argument("--every", type=int, default=8, help="take one state every N steps of a game")
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--horizon", type=int, default=300)
    p.add_argument("--gap", type=float, default=5.0, help="relabel only if the best action beats the model's by this")
    p.add_argument("--margin", type=float, default=4.0)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--val-games", type=int, default=50)
    p.add_argument("--eval-games", type=int, default=50)
    p.add_argument("--eval-seed", type=int, default=9000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--save")
    args = p.parse_args()

    torch.manual_seed(0)
    rng = np.random.default_rng(args.seed)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(args.model)
    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device)
    if args.base_edit:
        base, bl = lgm.apply_edit(base, args.base_edit)
        print(f"base: {args.base_edit} (layer {bl}) frozen")
    base.eval()
    k, K = base.config.num_hidden_layers - 1, args.neurons
    hooks = lgm.Hooks(base, k)
    ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
    t0 = time.time()

    X0, _, _, J0 = lgm.measure(base, hooks, tok, device, ids, [ll.prompt(q) for q in ll.collect_states(3000, seed=0)], jac=True)
    g = lg.gate_direction(X0, lgm.text_x(base, hooks, tok, device, ll.SEEDS[:48]))
    Jbar = J0.mean(0)
    W = Jbar.T @ np.linalg.inv(Jbar @ Jbar.T)
    mu = X0.mean(0)
    Rr = rng.normal(size=(X0.shape[1], K)) / np.sqrt(X0.shape[1])
    sd = ((X0 - mu) @ Rr).std(0) + 1e-9
    b = rng.normal(size=K)
    gate_rows = (Rr / sd).T + (b - (mu @ Rr) / sd)[:, None] * g[None, :] / 8.0
    up_rows = np.tile(g / 8.0, (K, 1))
    nx = X0.shape[1]

    def feats(X, J):
        F = np.hstack([lg.silu(X @ g)[:, None] * X, lg.silu(X @ gate_rows.T) * (X @ g / 8.0)[:, None]])
        return F * (np.einsum("sai,ia->s", J, W) / 4)[:, None]

    def build(Vall):
        m = copy.deepcopy(base)
        return lgm.append_neurons(m, k, np.vstack([np.tile(g, (4, 1)), gate_rows]), np.vstack([Vall[:nx].T, up_rows]),
                                  np.hstack([W, W @ Vall[nx:].T])).eval()

    def score(m, seed, n):
        s, _, _ = ll.play(m, tok, device, ids, n, seed=seed)
        return s

    Vall = np.zeros((nx + K, 4))
    Fd, Dd = [], []
    model, log = base, []
    vs = score(model, 7000, args.val_games)
    best = (vs.mean(), Vall.copy(), 0)
    print(f"round 0: val solved {(vs >= 200).sum()}/{len(vs)} score {vs.mean():.1f}  ({time.time() - t0:.0f}s)", flush=True)
    log.append({"round": 0, "val_solved": int((vs >= 200).sum()), "val_score": float(vs.mean())})
    for rnd in range(1, args.rounds + 1):
        games = fly(model, tok, device, ids, list(range(20000 + 1000 * rnd, 20000 + 1000 * rnd + args.games)))
        picks = []
        for gm in games:
            T = len(gm["a"])
            for t in range(int(rng.integers(args.every)), T, args.every):
                picks.append((gm["seed"], gm["a"][:t], gm["q"][t], gm["a"][t]))
        branches = [(s, pre, a) for s, pre, _, _ in picks for a in range(4)]
        Q = rollouts(model, tok, device, ids, branches, args.gamma, args.horizon).reshape(-1, 4)
        own = np.array([pk[3] for pk in picks])
        bestA = Q.argmax(1)
        gain = Q.max(1) - Q[np.arange(len(own)), own]
        label = np.where(gain > args.gap, bestA, own)
        print(f"round {rnd}: {len(games)} games (mean {np.mean([gm['R'] for gm in games]):.1f}), {len(picks)} states,"
              f" {len(branches)} rollouts; relabelled {(label != own).mean():.0%}, mean gain where relabelled"
              f" {gain[label != own].mean() if (label != own).any() else 0:.1f}  ({time.time() - t0:.0f}s)", flush=True)

        X, A, M, J = lgm.measure(base, hooks, tok, device, ids, [ll.prompt(pk[2]) for pk in picks], jac=True)
        target = np.repeat((M - args.margin)[:, None], 4, 1)
        target[np.arange(len(label)), label] = M + args.margin
        Fd.append(feats(X, J))
        Dd.append(target - A)
        F, D = np.vstack(Fd), np.vstack(Dd)
        A_ = F.T @ F
        cand = np.linalg.solve(A_ + args.lam * np.trace(A_) / A_.shape[0] * np.eye(A_.shape[0]), F.T @ D)
        cm = build(cand)
        vs = score(cm, 7000, args.val_games)
        print(f"  fit on {len(F)} states: val solved {(vs >= 200).sum()}/{len(vs)} score {vs.mean():.1f}  ({time.time() - t0:.0f}s)", flush=True)
        log.append({"round": rnd, "states": int(len(F)), "relabelled": float((label != own).mean()),
                    "val_solved": int((vs >= 200).sum()), "val_score": float(vs.mean())})
        model, Vall = cm, cand
        if vs.mean() > best[0]:
            best = (vs.mean(), cand.copy(), rnd)

    final = ll.play(build(best[1]), tok, device, ids, args.eval_games, seed=args.eval_seed)
    ll.report(f"rollout r{best[2]}", *final)
    print(f"total {time.time() - t0:.0f}s")
    if args.save:
        Vb = best[1]
        np.savez(args.save, layer=k + 1, base_edit=args.base_edit or "", g=g, U=Vb[:nx], V=Vb[nx:], W=W, gate_rows=gate_rows,
                 up_rows=up_rows, log=json.dumps(log), best_round=best[2], eval=final[0], eval_seed=args.eval_seed)
        print("saved", args.save)


if __name__ == "__main__":
    main()
