#!/usr/bin/env python3
"""LunarLander, two players: model 1 flies, a memory (model 2) keeps what worked, and model 1 learns from it.

No teacher. Only the game's score decides what is kept.

  memory (model 2)  every step of every game that scored >= --keep (a landing), as (state, action)
  playing           at each step model 1 first asks the memory: the --k nearest remembered states within
                    --radius; if enough of them agree on one action, play it ("I know"); otherwise model 1
                    plays its own answer, random with probability --eps ("I don't know: explore")
  learning          every round the memory is written into model 1's weights: neurons at layer 30, one ridge
                    solve, targets M +/- margin on the remembered action (self-imitation), anchored on
                    model 1's own answers elsewhere so that what the memory does not cover stays as it was

Measured each round: the pair (model 1 + memory) and model 1 alone. The weights are the goal.

  python lunarlander_memory.py                       # base: game_L20_K256.npz frozen, 6 rounds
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

LEG = 5.0  # leg contact is 0/1, the other values are x20: weight it so that touching down counts in the distance


class Memory:
    def __init__(self):
        self.S, self.a, self.n_games = np.zeros((0, 8)), np.zeros(0, int), 0

    def add(self, qs, acts):
        self.S = np.vstack([self.S, np.array(qs, float) * [1, 1, 1, 1, 1, 1, LEG, LEG]])
        self.a = np.concatenate([self.a, np.array(acts, int)])

    def ask(self, qs, k, radius, agree):
        """For each state: the action the memory is sure of, or -1 ("don't know")."""
        out = -np.ones(len(qs), int)
        if len(self.a) < k:
            return out
        Q = np.array(qs, float) * [1, 1, 1, 1, 1, 1, LEG, LEG]
        d2 = (Q * Q).sum(1)[:, None] - 2 * Q @ self.S.T + (self.S * self.S).sum(1)[None]
        nn = np.argpartition(d2, k - 1, axis=1)[:, :k]
        for i in range(len(qs)):
            close = nn[i][d2[i, nn[i]] <= radius * radius]
            if len(close) >= k // 2:
                votes = np.bincount(self.a[close], minlength=4)
                if votes.max() >= agree * len(close):
                    out[i] = int(votes.argmax())
        return out


@torch.no_grad()
def play(model, tok, device, ids, seeds, memory=None, eps=0.0, rng=None, k=8, radius=3.0, agree=0.6):
    envs = [gym.make("LunarLander-v3") for _ in seeds]
    obs = [env.reset(seed=s)[0] for env, s in zip(envs, seeds)]
    games = [{"q": [], "a": [], "R": 0.0} for _ in seeds]
    done = np.zeros(len(seeds), bool)
    asked = known = 0
    while not done.all():
        live = np.flatnonzero(~done)
        qs = [ll.quant(obs[i]) for i in live]
        own = ll.fwd(model, tok, [ll.prompt(q) for q in qs], device).logits[:, -1, ids].argmax(-1).tolist()
        mem = memory.ask(qs, k, radius, agree) if memory is not None else -np.ones(len(qs), int)
        asked += len(qs)
        known += int((mem >= 0).sum())
        for j, i in enumerate(live):
            a = int(mem[j]) if mem[j] >= 0 else (int(rng.integers(4)) if eps and rng.random() < eps else own[j])
            games[i]["q"].append(qs[j])
            games[i]["a"].append(a)
            obs[i], r, term, trunc, _ = envs[i].step(a)
            games[i]["R"] += r
            done[i] = term or trunc
    return games, known / max(asked, 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--base-edit", default="game_L20_K256.npz")
    p.add_argument("--neurons", type=int, default=256)
    p.add_argument("--rounds", type=int, default=6)
    p.add_argument("--games", type=int, default=64, help="games played by the pair per round")
    p.add_argument("--keep", type=float, default=200.0, help="a game this good goes into the memory")
    p.add_argument("--eps", type=float, default=0.1, help="random action when the memory doesn't know")
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--radius", type=float, default=3.0, help="in quantised units (1 = 0.05 of a game value)")
    p.add_argument("--agree", type=float, default=0.6)
    p.add_argument("--anchor", type=int, default=6000, help="states labelled with model 1's own answer")
    p.add_argument("--mem-weight", type=float, default=1.0)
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

    # Anchor: states on the usual flight paths, labelled with model 1's own answer (keep what memory doesn't cover).
    anchor_q = ll.collect_states(args.anchor, seed=0)
    Xa, Aa, Ma, Ja = lgm.measure(base, hooks, tok, device, ids, [ll.prompt(q) for q in anchor_q], jac=True)
    g = lg.gate_direction(Xa, lgm.text_x(base, hooks, tok, device, ll.SEEDS[:48]))
    Jbar = Ja.mean(0)
    W = Jbar.T @ np.linalg.inv(Jbar @ Jbar.T)
    mu = Xa.mean(0)
    Rr = rng.normal(size=(Xa.shape[1], K)) / np.sqrt(Xa.shape[1])
    sd = ((Xa - mu) @ Rr).std(0) + 1e-9
    b = rng.normal(size=K)
    gate_rows = (Rr / sd).T + (b - (mu @ Rr) / sd)[:, None] * g[None, :] / 8.0
    up_rows = np.tile(g / 8.0, (K, 1))
    nx = Xa.shape[1]

    def feats(X, J):
        F = np.hstack([lg.silu(X @ g)[:, None] * X, lg.silu(X @ gate_rows.T) * (X @ g / 8.0)[:, None]])
        return F * (np.einsum("sai,ia->s", J, W) / 4)[:, None]

    def needed(A, M, y):
        t = np.repeat((M - args.margin)[:, None], 4, 1)
        t[np.arange(len(y)), y] = M + args.margin
        return t - A

    def build(Vall):
        m = copy.deepcopy(base)
        return lgm.append_neurons(m, k, np.vstack([np.tile(g, (4, 1)), gate_rows]), np.vstack([Vall[:nx].T, up_rows]),
                                  np.hstack([W, W @ Vall[nx:].T])).eval()

    Fa, Da = feats(Xa, Ja), needed(Aa, Ma, Aa.argmax(1))
    memory, Fm, Dm = Memory(), [], []
    model, Vall, log = base, np.zeros((nx + K, 4)), []

    def val(m):
        gs, _ = play(m, tok, device, ids, list(range(7000, 7000 + args.val_games)))
        return np.array([x["R"] for x in gs])

    v = val(model)
    best = (v.mean(), Vall.copy(), 0)
    print(f"round 0: model 1 alone val solved {(v >= 200).sum()}/{len(v)} score {v.mean():.1f}  ({time.time() - t0:.0f}s)", flush=True)
    log.append({"round": 0, "alone_val_solved": int((v >= 200).sum()), "alone_val_score": float(v.mean())})
    for rnd in range(1, args.rounds + 1):
        seeds = list(range(30000 + 1000 * rnd, 30000 + 1000 * rnd + args.games))
        games, known = play(model, tok, device, ids, seeds, memory, args.eps, rng, args.k, args.radius, args.agree)
        R = np.array([x["R"] for x in games])
        good = [x for x in games if x["R"] >= args.keep]
        for x in good:
            memory.add(x["q"], x["a"])
        memory.n_games += len(good)
        if good:
            qs = [q for x in good for q in x["q"]]
            acts = np.array([a for x in good for a in x["a"]])
            X, A, M, J = lgm.measure(base, hooks, tok, device, ids, [ll.prompt(q) for q in qs], jac=True)
            Fm.append(feats(X, J) * np.sqrt(args.mem_weight))
            Dm.append(needed(A, M, acts) * np.sqrt(args.mem_weight))
        print(f"round {rnd}: pair played {len(games)} games, solved {(R >= 200).sum()}, mean {R.mean():.1f};"
              f" memory knew {known:.0%} of steps; memory now {memory.n_games} games / {len(memory.a)} steps"
              f"  ({time.time() - t0:.0f}s)", flush=True)

        F, D = np.vstack([Fa] + Fm), np.vstack([Da] + Dm)
        A_ = F.T @ F
        Vall = np.linalg.solve(A_ + args.lam * np.trace(A_) / A_.shape[0] * np.eye(A_.shape[0]), F.T @ D)
        model = build(Vall)
        v = val(model)
        print(f"  model 1 alone (memory written into layer 30): val solved {(v >= 200).sum()}/{len(v)} score {v.mean():.1f}"
              f"  ({time.time() - t0:.0f}s)", flush=True)
        log.append({"round": rnd, "pair_solved": int((R >= 200).sum()), "pair_games": len(games), "memory_knew": known,
                    "memory_games": memory.n_games, "memory_steps": int(len(memory.a)),
                    "alone_val_solved": int((v >= 200).sum()), "alone_val_score": float(v.mean())})
        if v.mean() > best[0]:
            best = (v.mean(), Vall.copy(), rnd)

    m = build(best[1])
    final = ll.play(m, tok, device, ids, args.eval_games, seed=args.eval_seed)
    ll.report(f"memory r{best[2]}", *final)
    pair, _ = play(m, tok, device, ids, list(range(args.eval_seed, args.eval_seed + args.eval_games)), memory, 0.0, rng,
                   args.k, args.radius, args.agree)
    Rp = np.array([x["R"] for x in pair])
    print(f"pair (model 1 r{best[2]} + memory) on the same games: solved {(Rp >= 200).sum()}/{len(Rp)} mean {Rp.mean():.1f}")
    print(f"total {time.time() - t0:.0f}s")
    if args.save:
        Vb = best[1]
        np.savez(args.save, layer=k + 1, base_edit=args.base_edit or "", g=g, U=Vb[:nx], V=Vb[nx:], W=W, gate_rows=gate_rows,
                 up_rows=up_rows, log=json.dumps(log), best_round=best[2], eval=final[0], eval_seed=args.eval_seed,
                 memory_S=memory.S, memory_a=memory.a)
        print("saved", args.save)


if __name__ == "__main__":
    main()
