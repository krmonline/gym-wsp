#!/usr/bin/env python3
"""LunarLander: grow a teacher with a genetic algorithm, from the game score alone (no hand-written heuristic).

The policy is a small MLP 8 -> H -> 4 that reads the same rounded numbers the LLM sees (ll.quant / SCALE),
so it can replace ll.expert as the DAgger teacher.

GA: a population of weight vectors; each generation every one flies the same --episodes games (new seeds
every generation, so no one fits a fixed set), the top --elite survive unchanged and the rest are mutated
copies (Gaussian noise) of parents picked from the top --parents. Runs on CPU, all cores.

  python ga_teacher.py --save ga_teacher.npz              # then: final test on seed 9000 x 50, vs the heuristic
"""
import argparse
import os
import time
from multiprocessing import Pool

import gymnasium as gym
import numpy as np

import lunarlander_wsp as ll

H = 16
SIZES = [(8, H), (H,), (H, 4), (4,)]
NP = sum(int(np.prod(s)) for s in SIZES)


def unpack(w):
    out, i = [], 0
    for s in SIZES:
        n = int(np.prod(s))
        out.append(w[i:i + n].reshape(s))
        i += n
    return out


def act(w, q):
    W1, b1, W2, b2 = unpack(w)
    x = np.array(q, dtype=np.float64)
    x[:6] /= ll.SCALE
    return int(np.argmax(np.tanh(x @ W1 + b1) @ W2 + b2))


def episode(args):
    w, seed = args
    env = gym.make("LunarLander-v3")
    o, total = env.reset(seed=int(seed))[0], 0.0
    while True:
        o, r, term, trunc, _ = env.step(act(w, ll.quant(o)))
        total += r
        if term or trunc:
            return total


def scores(pool, ws, seeds):
    jobs = [(w, s) for w in ws for s in seeds]
    return np.array(pool.map(episode, jobs, chunksize=4)).reshape(len(ws), len(seeds))


class Teacher:
    """Load a saved GA teacher; call it like ll.expert: teacher(q) -> action."""

    def __init__(self, path):
        self.w = np.load(path)["w"]

    def __call__(self, q):
        return act(self.w, q)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pop", type=int, default=96)
    p.add_argument("--elite", type=int, default=4)
    p.add_argument("--parents", type=int, default=16)
    p.add_argument("--episodes", type=int, default=8, help="games per individual per generation")
    p.add_argument("--gens", type=int, default=200)
    p.add_argument("--sigma", type=float, default=0.1, help="mutation size, decays to sigma/5")
    p.add_argument("--eval-games", type=int, default=50)
    p.add_argument("--eval-seed", type=int, default=9000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--save")
    args = p.parse_args()

    rng = np.random.default_rng(args.seed)
    pop = rng.normal(size=(args.pop, NP)) * 0.5
    t0, best = time.time(), (-1e9, None)
    with Pool(os.cpu_count()) as pool:
        for g in range(args.gens):
            seeds = 100000 + g * args.episodes + np.arange(args.episodes)
            fit = scores(pool, pop, seeds).mean(1)
            order = np.argsort(-fit)
            pop, fit = pop[order], fit[order]
            if g % 10 == 9 or g == args.gens - 1:
                # re-check the current leaders on 32 fixed validation games, keep the best ever
                val = scores(pool, pop[:args.elite], 7000 + np.arange(32))
                k = int(np.argmax(val.mean(1)))
                if val[k].mean() > best[0]:
                    best = (val[k].mean(), pop[k].copy())
                print(f"gen {g + 1:4}: best {fit[0]:6.1f}  top-{args.parents} mean {fit[:args.parents].mean():6.1f}"
                      f"  val {val[k].mean():6.1f} solved {(val[k] >= 200).sum():2}/32  ({time.time() - t0:.0f}s)", flush=True)
            sigma = args.sigma * (1 - 0.8 * g / max(1, args.gens - 1))
            kids = pop[rng.integers(args.parents, size=args.pop - args.elite)]
            pop = np.vstack([pop[:args.elite], kids + rng.normal(size=kids.shape) * sigma])

        w = best[1]
        test = scores(pool, [w], args.eval_seed + np.arange(args.eval_games))[0]
    heur = []
    for i in range(args.eval_games):
        env = gym.make("LunarLander-v3")
        o, tot = env.reset(seed=args.eval_seed + i)[0], 0.0
        while True:
            o, r, te, tr, _ = env.step(ll.expert(ll.quant(o)))
            tot += r
            if te or tr:
                break
        heur.append(tot)
    heur = np.array(heur)
    print(f"[GA teacher  ] score mean {test.mean():7.1f}  solved (>=200) {(test >= 200).sum()}/{len(test)}  crashed {(test < 0).sum()}")
    print(f"[heuristic   ] score mean {heur.mean():7.1f}  solved (>=200) {(heur >= 200).sum()}/{len(heur)}  crashed {(heur < 0).sum()}")
    print(f"total {time.time() - t0:.0f}s")
    if args.save:
        np.savez(args.save, w=w, hidden=H, scale=ll.SCALE, test=test)
        print("saved", args.save)


if __name__ == "__main__":
    main()
