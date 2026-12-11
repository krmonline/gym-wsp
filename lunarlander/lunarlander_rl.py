#!/usr/bin/env python3
"""LunarLander, reinforcement learning by fitted Q-iteration: the game's reward teaches, not the teacher.

Start from a teacher-trained edit (frozen), then learn a correction at layer 30 from reward alone.

  Q(s, a) = (logit_a(s) - M(s)) / c          the 4 action-token logits, in reward units
          = base(s, a) + m_s * F(x_s) . V_a     base = the frozen model, V = what RL learns

x_s is the input of layer 30's MLP at the last token. Neurons appended to that MLP do not change it, so
every stored x stays valid while V changes: each fitted-Q iteration is numpy only (no model call):

  target(s, a) = r + gamma * max_a' Q(s', a')      (0 future after a crash or landing)
  V_a          = ridge fit of m_s * F(x_s) . V_a  ~  c * target - (logit_a - M)   on the steps that took a

Outer rounds: the current model flies (epsilon-greedy), its steps join the buffer, fitted-Q runs again.
The best round is picked on validation games (seeds 7000+); the final test is on fresh seeds.

  python lunarlander_rl.py                                 # base: game_L20_K256.npz, 6 rounds
  python lunarlander_rl.py --base-edit game_L30_K256.npz --c 0.03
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
def collect(model, tok, device, ids, games, seed, eps, rng):
    """Play `games` episodes side by side (epsilon-greedy). Returns episodes: states (T+1), actions, rewards, terminated."""
    envs = [gym.make("LunarLander-v3") for _ in range(games)]
    obs = [env.reset(seed=seed + i)[0] for i, env in enumerate(envs)]
    eps_ = [{"q": [ll.quant(o)], "a": [], "r": [], "term": False} for o in obs]
    done = np.zeros(games, bool)
    while not done.all():
        live = np.flatnonzero(~done)
        lgt = ll.fwd(model, tok, [ll.prompt(eps_[i]["q"][-1]) for i in live], device).logits[:, -1]
        greedy = lgt[:, ids].argmax(-1).tolist()
        for i, a in zip(live, greedy):
            if rng.random() < eps:
                a = int(rng.integers(4))
            o, r, term, trunc, _ = envs[i].step(a)
            e = eps_[i]
            e["a"].append(a)
            e["r"].append(r)
            e["q"].append(ll.quant(o))
            if term or trunc:
                done[i], e["term"] = True, bool(term)
    return eps_


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--base-edit", default="game_L20_K256.npz", help="teacher-trained edit, frozen")
    p.add_argument("--neurons", type=int, default=256)
    p.add_argument("--c", type=float, default=0.05, help="logit units per reward point")
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--lam", type=float, default=1e-2)
    p.add_argument("--iters", type=int, default=40, help="fitted-Q iterations per round")
    p.add_argument("--rounds", type=int, default=6)
    p.add_argument("--games", type=int, default=48, help="episodes collected per round")
    p.add_argument("--eps", type=float, default=0.15)
    p.add_argument("--val-games", type=int, default=16)
    p.add_argument("--eval-games", type=int, default=50)
    p.add_argument("--eval-seed", type=int, default=9000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--mode", choices=["fqi", "mc"], default="fqi",
                   help="fqi: fitted Q-iteration (max over next actions). mc: one-step policy improvement - Q of the"
                        " current policy from discounted returns, then logits += beta * c * advantage")
    p.add_argument("--betas", default="0.25,0.5,1,2", help="mc: step sizes tried on the validation games")
    p.add_argument("--fresh", action="store_true", help="mc: fit on this round's games only (on-policy)")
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

    # Fixed pieces: gate direction, write directions W, random neurons (from the first states seen).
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

    def feats(X, J):
        F = np.hstack([lg.silu(X @ g)[:, None] * X, lg.silu(X @ gate_rows.T) * (X @ g / 8.0)[:, None]])
        return F * (np.einsum("sai,ia->s", J, W) / 4)[:, None]

    def build(Vall):
        m = copy.deepcopy(base)
        U, V = Vall[:X0.shape[1]], Vall[X0.shape[1]:]
        return lgm.append_neurons(m, k, np.vstack([np.tile(g, (4, 1)), gate_rows]), np.vstack([U.T, up_rows]),
                                  np.hstack([W, W @ V.T])).eval()

    nf = X0.shape[1] + K
    Vall = np.zeros((nf, 4))
    buf = {"G": [], "B": [], "a": [], "r": [], "nxt": [], "term": []}  # B = (logits - M) of the frozen base
    log, best = [], (-1e9, Vall.copy(), -1)
    model = base
    for rnd in range(args.rounds + 1):
        vs, _, _ = ll.play(model, tok, device, ids, args.val_games, seed=7000)
        print(f"round {rnd}: val solved {(vs >= 200).sum():2}/{len(vs)} score {vs.mean():6.1f}  ({time.time() - t0:.0f}s)", flush=True)
        log.append({"round": rnd, "val_solved": int((vs >= 200).sum()), "val_score": float(vs.mean())})
        if vs.mean() > best[0]:
            best = (vs.mean(), Vall.copy(), rnd)
        if rnd == args.rounds:
            break

        # 1. fly and store
        episodes = collect(model, tok, device, ids, args.games, seed=10000 + 1000 * rnd, eps=args.eps, rng=rng)
        sc = np.array([sum(e["r"]) for e in episodes])
        states = [q for e in episodes for q in e["q"]]
        X, A, M, J = lgm.measure(base, hooks, tok, device, ids, [ll.prompt(q) for q in states], jac=True)
        G, B = feats(X, J), A - M[:, None]
        off = sum(len(x) for x in buf["G"])
        pos = off
        for e in episodes:
            T = len(e["a"])
            buf["a"].append(np.array(e["a"]))
            buf["r"].append(np.array(e["r"]))
            buf["nxt"].append(np.arange(pos + 1, pos + T + 1))           # s' of each step (index into all states)
            buf["term"].append(np.r_[np.zeros(T - 1), float(e["term"])])  # truncated: bootstrap
            pos += T + 1
        cur = np.arange(off, pos)
        is_state = np.ones(len(cur), bool)
        is_state[np.cumsum([len(e["a"]) + 1 for e in episodes]) - 1] = False  # the last state of an episode takes no action
        buf["G"].append(G)
        buf["B"].append(B)
        buf.setdefault("acts_at", []).append(cur[is_state])
        Gs, Bs = np.vstack(buf["G"]), np.vstack(buf["B"])
        at, a_, r_ = np.concatenate(buf["acts_at"]), np.concatenate(buf["a"]), np.concatenate(buf["r"])
        nx, tm = np.concatenate(buf["nxt"]), np.concatenate(buf["term"])
        print(f"  collected {len(episodes)} games (eps {args.eps}): solved {(sc >= 200).sum()}/{len(sc)}, mean {sc.mean():.1f};"
              f" buffer {len(at)} steps", flush=True)

        if args.mode == "mc":
            # 2'. policy evaluation by discounted returns (no bootstrapping), then a small step along the advantage
            Gc, ac = G[is_state], np.concatenate([np.array(e["a"]) for e in episodes])
            ret = np.concatenate([np.array([sum(args.gamma ** j * x for j, x in enumerate(e["r"][i:]))
                                            for i in range(len(e["r"]))]) for e in episodes])
            if args.fresh:
                Gf, af, rf = Gc, ac, ret
            else:
                buf.setdefault("mc", []).append((Gc, ac, ret))
                Gf, af, rf = (np.vstack([x[0] for x in buf["mc"]]), np.concatenate([x[1] for x in buf["mc"]]),
                              np.concatenate([x[2] for x in buf["mc"]]))
            Vq = np.zeros((nf, 4))
            for a in range(4):
                Ga = Gf[af == a]
                A_ = Ga.T @ Ga
                Vq[:, a] = np.linalg.solve(A_ + args.lam * np.trace(A_) / nf * np.eye(nf), Ga.T @ rf[af == a])
            Qc = Gc @ Vq
            fit = np.abs(Qc[np.arange(len(ac)), ac] - ret).mean()
            adv = Vq - Vq.mean(1, keepdims=True)                 # Q - mean_a Q, as weights
            print(f"  return fit |Q - G| {fit:.1f}  (returns mean {ret.mean():.1f}, sd {ret.std():.1f});"
                  f" advantage spread {np.abs(Gc @ adv).mean():.1f} reward", flush=True)
            tries = []
            for beta in [float(x) for x in args.betas.split(",")]:
                cand = Vall + beta * args.c * adv
                v2, _, _ = ll.play(build(cand), tok, device, ids, args.val_games, seed=7000)
                tries.append((v2.mean(), beta, cand))
                print(f"    beta {beta:5.2f}: val solved {(v2 >= 200).sum():2}/{len(v2)} score {v2.mean():6.1f}", flush=True)
            sc_best, beta, cand = max(tries, key=lambda z: z[0])
            if sc_best > vs.mean():
                Vall = cand
                print(f"  step beta {beta}", flush=True)
            else:
                print("  no beta beats the current model: keep it", flush=True)
            model = build(Vall)
            log[-1].update({"collected_solved": int((sc >= 200).sum()), "beta": beta if sc_best > vs.mean() else 0})
            continue

        # 2. fitted-Q iterations: numpy only
        solve = []
        for a in range(4):
            Ga = Gs[at[a_ == a]]
            A_ = Ga.T @ Ga
            solve.append(np.linalg.inv(A_ + args.lam * np.trace(A_) / nf * np.eye(nf)) @ Ga.T)
        for it in range(args.iters):
            Q = (Bs + Gs @ Vall) / args.c                        # every stored state, in reward units
            y = r_ + args.gamma * (1 - tm) * Q[nx].max(1)
            Qsa = Q[at, a_]
            for a in range(4):
                sel = a_ == a
                Vall[:, a] = solve[a] @ (args.c * y[sel] - Bs[at[sel], a])
            if it % 10 == 9 or it == args.iters - 1:
                print(f"  iter {it + 1:3}: Q(s,a) mean {Qsa.mean():7.1f}  target mean {y.mean():7.1f}"
                      f"  |target - Q| {np.abs(y - Qsa).mean():6.2f}  logit shift {np.abs(Gs @ Vall).mean():.2f}", flush=True)
        model = build(Vall)
        log[-1].update({"collected_solved": int((sc >= 200).sum()), "buffer": int(len(at))})

    m = build(best[1])
    final = ll.play(m, tok, device, ids, args.eval_games, seed=args.eval_seed)
    ll.report(f"RL r{best[2]}", *final)
    print(f"total {time.time() - t0:.0f}s")
    if args.save:
        Vb = best[1]
        np.savez(args.save, layer=k + 1, base_edit=args.base_edit or "", g=g, U=Vb[:X0.shape[1]], V=Vb[X0.shape[1]:], W=W,
                 gate_rows=gate_rows, up_rows=up_rows, c=args.c, gamma=args.gamma, log=json.dumps(log),
                 best_round=best[2], eval=final[0], eval_seed=args.eval_seed)
        print("saved", args.save)


if __name__ == "__main__":
    main()
